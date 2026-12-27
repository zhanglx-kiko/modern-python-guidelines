# 第15章 网络请求与外部调用

> **本章关联正式规则**：[PY-NET-001 外部网络调用必须受端到端单调超时预算约束且仅允许在显式幂等契约下对可恢复错误有限重试](../rules/PY-NET-001.md)（【强制】，已配套离线网关正反例与自动化行为测试；不连接任何真实外部网络服务）。

## 1. 本章解决什么工程问题

跨网络调用（HTTP API、RPC、消息中间件、对象存储、第三方支付与模型接口）是分布式系统中最不可靠的边界。最常见的生产事故来源于四个天真假设：

1. **未设超时或只设了局部超时**：一次无超时的 HTTP 请求永久挂死工作线程或占满连接池，迅速把上游雪崩成全站 503。
2. **对所有失败无脑重试 3 次**：在“创建订单”或“扣款”请求发生**读取超时**后盲目重试，而服务端其实已经执行成功只是回包慢了一步，最终导致重复扣款或双倍下单！
3. **每次请求新建客户端连接**：在循环里反复新建 `httpx.Client` / `requests.Session` / `aiohttp.ClientSession`，不复用 TCP/TLS 连接池，既拖慢延迟又耗尽本地临时端口（ephemeral ports）。
4. **同步风暴与重试放大**：下游短暂抖动时，成千上万个客户端同时按固定间隔重试，制造“重试风暴”把刚恢复的下游再次打趴。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 中所有发起外部 HTTP/HTTPS、RPC 或其他网络请求的同步与异步服务。
- **生态说明**：Python 标准库提供 `urllib.request` / `http.client`，但中大型业务工程通常使用 `httpx`、`requests`、`urllib3` 或 `aiohttp` 等成熟客户端；本章不强制绑定特定第三方客户端库，也不将其加入本仓库根依赖，重点规范跨客户端通用的超时、连接生命周期、错误分类与幂等重试原则。

---

## 3. 核心工程决策

### 3.1 分阶段超时与整体超时预算

绝不允许发起无超时的外部网络调用，且应区分两类超时：

1. **分阶段单次调用超时**：
   - **连接超时（connect timeout）**：通常较短（如 1–5 秒），快速发现目标不可达或 SYN 丢包；
   - **读取超时（read timeout）**：按接口 P99 响应 SLA 设定，防止对端建立连接后长期不回包；
   - **写入与连接池获取超时（write / pool timeout）**：防止慢消费或连接池耗尽导致请求无限排队。
2. **端到端整体超时预算（Deadline Budget）**：
   - 当一次上游请求需要经历多次重试或串行调用多个下游时，应在入口记录单调截止时刻 `deadline = time.monotonic() + total_budget_seconds`；
   - 每次调用或重试前计算 `remaining = deadline - time.monotonic()`，剩余时间不足就停止发送。有未决写入时保留待对账状态，不能报告确定失败。

### 3.2 客户端生命周期与连接池复用

- **复用客户端/会话对象，不在内层循环重复创建**：在服务启动阶段（或受控 `with` / `async with` 作用域内）创建客户端实例，复用 TCP Keep-Alive 与 TLS 会话，并在服务关闭或任务结束时确定调用 `close()` / `await aclose()` 释放连接池。
- **显式限制最大连接数与保活上限**：按下游承载能力与本机文件描述符上限配置连接池上限，防止突发流量把本地端口或下游连接数打满。
- **异步客户端严禁跨事件循环复用**：`httpx.AsyncClient`、`aiohttp.ClientSession` 等绑定到特定事件循环的异步客户端，必须在对应事件循环生命周期内创建与关闭。

### 3.3 外部错误分类：可重试、不可重试与结果未知

把所有外部调用失败统一 `except Exception: retry()` 是极其危险的。至少应按三类严格区分：

| 错误类型 | 典型信号 | 默认处理决策 |
| --- | --- | --- |
| **明确不可重试（永久/客户端错误）** | HTTP `400`、`401`、`403`、`404`、`422`、TLS 证书校验失败、本方请求参数序列化错误 | 立即失败并转换领域异常，**不重试** |
| **确认本次未生效** | 尚未发送载荷就建连失败，或服务端协议确认拒绝执行 | 瞬时故障可按剩余预算退避。仅凭 `429` 或 `503` 不能证明未执行，`Retry-After` 也不提供幂等保证 |
| **状态未知（最危险边界）** | 请求已发出后发生的**读取超时（ReadTimeout）**、连接中途重置（`ConnectionResetError`）、HTTP `500`/`502`/`504` | **严禁默认重试非幂等写操作**；先按幂等键或查单协议确认状态 |

### 3.4 有条件重试、指数退避与抖动（Jitter）

**重要红线：禁止将“固定重试 3 次”包装为放之四海而皆准的通用强制标准。** 是否允许重试、最大尝试次数、退避上限必须同时满足四个前提：

1. **确认可重试**：能够证明本次及此前尝试均未生效，或操作具有可靠幂等语义。对结果未知的订单写入，必须由服务端在重试窗口内保证同一作用域、同一有效键和同一载荷可安全重放。
2. **只重试可恢复错误类别**，绝不重试 `400`/`401`/`403`/`422`；
3. **有限退避与抖动**：生产策略可选有上限的指数退避并加入抖动。只有允许重试且剩余预算足够时才等待，尊重服务端的 `Retry-After`。
4. **受端到端总超时预算与熔断/重试配额约束**：剩余预算不足以完成退避和下一次调用时立刻放弃，避免下游雪崩期间持续放大流量。

### 3.5 外部服务异常隔离与依赖边界

- **适配器隔离**：把第三方 HTTP 客户端异常（如 `httpx.TimeoutException`、`urllib.error.URLError`）与外部响应 JSON 解析封装在专门的网关/客户端适配模块中，向核心业务层暴露清晰的领域结果或领域异常（遵守 [PY-EXC-001](../rules/PY-EXC-001.md) 保留原始原因链，同时对外返回脱敏错误）；
- **响应体同样属于不可信外部输入**：来自外部 HTTP 服务的 JSON 响应必须按 [PY-VAL-001](../rules/PY-VAL-001.md) 校验状态码、必需字段与类型契约，不能因为是“内部微服务”就跳过校验；
- **严禁关闭 TLS 证书校验（`verify=False`）**：测试环境自签名证书应配置受控私有 CA 证书路径，不得在代码中硬编码禁用校验。

---

## 4. 实战案例：订单提交请求发生读取超时后如何判断是否允许重试（关联 `PY-NET-001`）

离线网关使用单调时钟。总预算与单次上限必须有限且为正，次数为正整数。每次发送前取单次上限与剩余预算的较小值。样例等待固定基数加可注入抖动，睡醒后重算预算，实际超时由网关执行。键限定为非空可见 ASCII（不含空格）。读超时后，缺少有效键或服务端保证就停止发送。即使随后超预算、未发出或收到拒绝，前次未知结果仍须待对账，只有确认回执才能解除。首次明确永久拒绝直接失败。下方查询接口仅作教学。

> **实测依据** [PY-NET-001](../rules/PY-NET-001.md) · [`submit_order_with_policy`](../../examples/patterns/concurrency_and_net.py) · [`blind_retry_on_read_timeout_bug`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_net_001_uncertainty_survives_later_failures`](../../tests/test_stage3_concurrency_and_net.py)

```python
# 教学说明示例：超时后不能盲目对无幂等保护的写接口重试
import time
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SubmitOrderRequest:
    order_no: str
    idempotency_key: str  # 由调用方在首次提交前生成并持久化，重试必须复用同一键
    boxes: int


class OrderGateway(Protocol):
    def submit(self, req: SubmitOrderRequest, *, timeout_seconds: float) -> str: ...
    def query_by_idempotency_key(
        self, key: str, *, timeout_seconds: float
    ) -> str | None: ...
```

**当 `gateway.submit(req, timeout_seconds=3.0)` 抛出 `ReadTimeout` 时的正确判断树**：

1. **服务端保证显式幂等且复用同一有效键、作用域和载荷**：
   - 在整体 `deadline` 预算仍有余量时，允许经退避抖动后携带**原 `idempotency_key`** 重试或先调 `query_by_idempotency_key` 查询结果；服务端保证同键同参只生效一次并返回原回执。
2. **缺少上述任一保证**：
   - **严禁自动重试**！必须向上游返回“状态未知 / 待对账（Unknown / Pending）”或转入异步查单补偿队列，由人工或对账任务确认后再决定是否补单。
3. **无论哪种情况，若当前已在数据库事务内部**：
   - 严禁在持有数据库长事务锁期间等待外部网络调用与重试（详见 [第16章](./16-databases-transactions-and-cache.md)）。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 请求/响应契约类型与适配层接口 | mypy `strict = true` 静态校验 | 是否遗漏超时参数、是否误对非幂等写接口重试、客户端是否泄漏未关闭、是否缺少整体超时预算 |
| 外部超时与失败隔离行为 | 需通过本地可控模拟桩（Fake Gateway / 假超时注入）编写离线单元测试验证 | 真实网络抖动、TLS 链路与下游幂等语义需在集成/预发环境验证 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-NET-001](../rules/PY-NET-001.md) · [PY-VAL-001](../rules/PY-VAL-001.md) · [PY-EXC-001](../rules/PY-EXC-001.md)
- [第12章 时间、数值与精度](./12-time-numbers-and-precision.md)：用 `time.monotonic()` 管理截止时间。
- [第14章 异步编程与结构化并发](./14-async-and-structured-concurrency.md)：`asyncio.timeout()` 与异步客户端生命周期。
- [第16章 数据库、事务与缓存一致性](./16-databases-transactions-and-cache.md)：外部网络调用严禁放在数据库事务内部。

---

## 7. 权威来源

- [Python 3.15 Standard Library — urllib.request & http.client](https://docs.python.org/3.15/library/urllib.request.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — time.monotonic](https://docs.python.org/3.15/library/time.html#time.monotonic)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [RFC 9110 — HTTP Semantics (Safe & Idempotent Methods, Section 9.2)](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2)（标准参考，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 所有外部 HTTP / RPC 调用是否都显式设置了连接、读取与端到端整体超时预算？
2. 是否复用了客户端/连接池对象，并在退出路径可靠关闭（尤其是异步客户端 `aclose()`）？
3. 重试逻辑是否严格排除了 `4xx` 永久错误与无幂等键保护的写操作超时？
4. 重试退避是否带有随机抖动并受整体截止时间约束？
5. 外部调用是否已与本地数据库事务解耦，且未关闭 TLS 证书验证？

---

## 补充：常用写法与取舍

每请求新建一个 HTTP 客户端，等于每请求把 TCP 连接、TLS 握手全套重来一遍，几次往返的延迟先不说，高并发时本机临时端口被 TIME_WAIT 占满，新连接直接建不起来，报错还长得像对方服务挂了。客户端按服务复用，连接池上限、超时都显式配置，池打满时是等还是报错提前定好；生命周期跟应用走，关停时显式关闭。

复用也有它的坑。所有接口共用一个池，某个慢接口把池占满，其他接口跟着排队——重要的下游值得单独一个客户端、单独的池。把鉴权头设在客户端上再多租户共用，串号就是一瞬间的事，租户信息应该逐请求带。异步客户端绑在创建时的事件循环上，测试里跨循环复用会报莫名其妙的错。一次性脚本不用讲究这些，服务代码必须讲究。

相关正式规则：[PY-NET-002](../rules/PY-NET-002.md)。
