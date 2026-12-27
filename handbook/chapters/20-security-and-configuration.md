# 第20章 安全编码及配置管理

> **本章关联正式规则**：
> - [PY-SEC-001 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值](../rules/PY-SEC-001.md)（【强制】）
> - [PY-SEC-002 SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本](../rules/PY-SEC-002.md)（【强制】）
> - [PY-SEC-003 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串](../rules/PY-SEC-003.md)（【强制】）
> - [PY-SEC-004 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入](../rules/PY-SEC-004.md)（【强制】）
> - [PY-SEC-005 外部路径必须规范化后校验仍在允许根目录内，防路径穿越](../rules/PY-SEC-005.md)（【强制】）
> - [PY-SEC-006 口令与令牌应使用专用哈希与密码学随机源，比较秘密用恒定时间比较](../rules/PY-SEC-006.md)（【强制】）

## 1. 本章解决什么工程问题

安全事故很少来自高深密码学漏洞，绝大多数源于日常配置管理松懈与信任边界失守：

1. **硬编码真实凭据并提交进仓库**：把 API Key、数据库口令、签名密钥直接写进源码、测试夹具或 `.env` 文件并推送到 Git，一旦入库就必须紧急轮换。
2. **缺少配置时静默退化为不安全默认值**：环境变量未设置时默默回退到 `SECRET_KEY = "dev-secret"`、`DEBUG = True` 或默认管理员密码，最终被带进生产环境。
3. **对不可信输入执行危险反序列化或命令拼接**：把外部字节喂给 `pickle.loads`、`yaml.load(..., Loader=UnsafeLoader)`、`eval()`，或在 `subprocess.run(..., shell=True)` 中拼接用户输入引发远程命令注入。
4. **错误日志、调试堆栈与拒绝信息泄露敏感内容**：把含令牌的环境变量值、完整内部路径或原始数据库报错直接打印给日志聚合平台或客户端响应。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 服务端、批处理脚本、CLI、工具链与 AI 应用。
- **标准库安全原语**：`secrets`（加密安全随机数，取代 `random` 生成令牌/验证码）、`hmac.compare_digest`（避免按内容提前结束，类型和长度仍可能暴露）、`hashlib`、`subprocess`（列表参数模式）、`tomllib`（Python 3.11+ 只读标准 TOML 解析）。

---

## 3. 核心工程决策

### 3.1 配置来源、优先级与启动期 Fail-Fast

建立清晰、可预测的配置分层与单向优先级（从高到低）：

1. **显式命令行参数**（仅限非敏感运行参数，避免把密钥直接写在命令行——命令行参数会暴露在操作系统进程列表 `ps` 中！）；
2. **受控环境变量 / 密钥管理服务挂载文件**（容器 Secret 挂载文件优先于明文环境变量，适合凭据轮换）；
3. **版本化的非敏感默认配置文件**（如 TOML/JSON，仅含超时、批大小、功能开关等非秘密参数）。

**配置校验铁律**：
- 在应用**启动入口**将所有配置一次性解析并校验为强类型不可变 `AppConfig`（`dataclass(frozen=True, slots=True)`）；
- 必需配置缺失、类型非法或值越界时**立即快速失败（Fail-Fast）并明确报出缺失的配置项名称**，不要静默回退到硬编码默认秘密或允许带病运行；
- 提供提交入库的 `.env.example` / 配置模板时，仅使用明显占位符（如 `APP_API_KEY=<replace-with-runtime-secret>`），把真实本地 `.env` 加入 `.gitignore`。

### 3.2 敏感信息保护、日志与错误脱敏

1. **不要硬编码真实凭据与生产连接信息**：源码、测试、示例与文档只允许使用明确虚构占位符（如 `https://api.example.invalid`、`TEST_PLACEHOLDER_TOKEN`）。
2. **日志与拒绝信息脱敏（关联 [PY-SEC-001](../rules/PY-SEC-001.md)）**：
   - 打印配置加载或参数拒绝错误时，**只输出配置键名/可信选项名称与安全拒绝原因，不要回显原始环境变量值、令牌片段、完整宿主机路径或任意不可信选项值**（本仓库 `tools/_common.py`、`tools/_pytest_audit_plugin.py` 与 `examples/patterns/security_and_web.py` 均配有虚构敏感标记负向回归测试）；
   - **区分四个边界**：内部排障（仅受控访问）、对外/公共响应（只暴露错误码与安全文案）、日志展示（脱敏结构化字段）与异常对象内存留存；
   - **`from None` 的准确边界**：解析配置值失败（如 `float(raw_timeout)` 抛出 `ValueError("could not convert string to float: '<raw>'")`）时，如果写成 `raise ConfigValidationError(...) from exc`，虽然外层 `str(err)` 不含原值，但**标准格式化异常链（`traceback.format_exception` / `logger.exception`）依然会完整打印出原始配置值！** 必须使用 `from None` 抑制默认上下文展示；同时必须明白 **`from None` 只设置 `__suppress_context__ = True`，并不会清除异常对象上的 `__context__` 属性**，因此服务端也不应将未过滤的 `err.__context__` 序列化给日志或外部响应；
   - **`field(repr=False)` 的准确边界**：在含敏感字段的 `dataclass` 上标注 `api_token: str = field(repr=False)` 仅控制自动生成的 `__repr__` 表示，**不会**阻止直接属性读取、`dataclasses.asdict(cfg)` 或 存在 `__dict__` 时的 `vars(cfg)` 暴露敏感值，对象序列化仍须走显式白名单。
3. **安全令牌生成与比对**：
   - 生成会话令牌、CSRF Token、临时口令或验证码使用标准库 `secrets.token_urlsafe()` / `secrets.randbelow()`，**不要**使用非加密伪随机数模块 `random`；
   - 比较签名、HMAC 摘要或共享密钥时使用 `hmac.compare_digest(a, b)`，避免普通 `==` 短路比较泄露时序信息。

### 3.3 不可信数据处理红线

所有来自用户、网络、上传文件、消息队列或第三方的输入均默认不可信：

| 高危场景 | 禁止写法 | 安全防御替代 |
| --- | --- | --- |
| 反序列化不可信数据 | `pickle.loads(data)`、`marshal.loads`、`yaml.load(data)`、`eval()`/`exec()` | 使用严格约束的 JSON（见 [PY-VAL-001](../rules/PY-VAL-001.md)）、`tomllib.loads` 或 `yaml.safe_load` |
| 启动外部子进程 | `subprocess.run(f"tool {user_arg}", shell=True)` | 始终传入参数列表 `["tool", "--", validated_arg]` 且 `shell=False`；先按白名单校验参数，不向子进程透传无关敏感环境变量 |
| 文件路径与归档解压 | 直接采用外部文件名或未经校验批量解压 | 限制目录、条目类型和展开体积。tar 的 `data_filter` 已回移至部分 3.11 补丁版，先以 `hasattr(tarfile, "data_filter")` 判断，缺少安全处理能力时拒绝不可信归档 |
| SQL 查询 | `f"SELECT * FROM orders WHERE sku = '{sku}'"` | 全部动态值使用参数化查询占位符 |
| 外部 HTTP 请求（SSRF 防护） | 直接请求用户提交的任意 URL | 校验协议白名单（仅 `https`）、解析目标域名并拦截内网/回环/云元数据地址（如 `169.254.169.254`），禁用危险跨主机重定向 |
| 正则表达式（ReDoS） | 对不可信长文本跑含嵌套量词的回溯型正则（如 `(a+)+$`） | 限制输入长度、重写为线性无回溯模式或拆分为简单字符串方法 |

### 3.4 最小权限与依赖供应链治理

1. **最小权限原则**：服务进程、数据库账号、云对象存储凭证与只读验收工具均仅授予完成当前职责所需的最小权限（例如报表只读任务使用只读数据库账号，验收工具以只读模式运行并阻断写入配置）。
2. **依赖来源、锁定与许可治理**：
   - 仅从受信任源安装依赖，通过 `uv.lock` 等锁文件固定精确版本与 SHA-256 哈希；
   - 引入新第三方依赖前核对来源可靠性、维护活跃度、许可证兼容性（避免与项目 Apache-2.0 协议冲突）与最小依赖面；
   - 定期结合安全通告/漏洞扫描工具（如 `pip-audit` 等，本阶段未纳入根依赖）复核已知 CVE，**没有完整依赖树与扫描证据时，不要宣称“零漏洞”或“绝对安全”**。


### 3.5 口令慢哈希与令牌存储（关联 `PY-SEC-006`）

用户口令不能明文存，也不能用普通快速哈希（SHA-256 之类）存——库一旦泄露，攻击者拿 GPU 每秒能试几十亿个候选口令，快速哈希等于没设防。口令要用专门的慢哈希：优先 Argon2id，其次 bcrypt、scrypt，标准库里能直接用的是 `hashlib.pbkdf2_hmac`（迭代次数按当前硬件调到单次校验约几百毫秒，并随硬件进步上调）。每个口令单独生成随机盐，盐和成本参数跟哈希一起存；用户下次登录成功时，若发现参数低于现行标准，顺手用新参数重算一遍存回去，这样不用等全员改密码就能升级。

令牌是另一回事。会话令牌、API Key 这类由系统用 `secrets` 生成的高熵随机串，本身猜不出来，存的时候用快速哈希（如 SHA-256）即可，目的是库泄露时不能直接拿去用；比较时用 `hmac.compare_digest`（见 §3.2）。分清这两类：人想出来的口令熵低，靠慢哈希拖时间；机器生成的令牌熵高，靠随机性和不存明文。还有个现实约束：慢哈希成本调太高，登录接口本身会被当成拒绝服务的放大器，成本参数要在安全和可用之间实测平衡，登录入口也要有限流。

---

## 4. 实战案例：启动期强类型配置加载与脱敏报错（关联 `PY-SEC-001`）

下列配置测试使用虚构标记，检查对外错误消息及异常链。禁止将含敏感输入的原始异常交给日志。

> **实测依据** [PY-SEC-001](../rules/PY-SEC-001.md) · [`load_service_config`](../../examples/patterns/security_and_web.py) · [`load_service_config_leaking_cause`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_sec_001_a2_config_redaction_and_from_none_boundary`](../../tests/test_stage3_security_web_data_ai.py)

```python
# 教学简例，简化异常类与构造参数。正式实现另检查有限值并提供公开错误格式化函数。
from collections.abc import Mapping
from dataclasses import dataclass, field


class ConfigValidationError(ValueError):
    """配置校验失败异常：只承载配置键名与安全拒绝原因，不承载配置原值。"""


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    api_base_url: str
    api_token: str = field(repr=False)
    timeout_seconds: float = 5.0


def load_service_config(env: Mapping[str, str]) -> ServiceConfig:
    base_url = env.get("APP_API_BASE_URL", "").strip()
    if not base_url.startswith("https://"):
        raise ConfigValidationError(
            "Invalid configuration for APP_API_BASE_URL (must use https://)"
        )

    token = env.get("APP_API_TOKEN", "").strip()
    if not token:
        raise ConfigValidationError(
            "Missing required secret configuration: APP_API_TOKEN"
        )

    raw_timeout = env.get("APP_TIMEOUT_SECONDS", "5.0").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError:
        raise ConfigValidationError(
            "Invalid float configuration for APP_TIMEOUT_SECONDS"
        ) from None
    if not (0.1 <= timeout <= 60.0):
        raise ConfigValidationError("APP_TIMEOUT_SECONDS must be between 0.1 and 60.0")

    return ServiceConfig(
        api_base_url=base_url,
        api_token=token,
        timeout_seconds=timeout,
    )
```

把一个虚构敏感标记塞进 `APP_TIMEOUT_SECONDS` 试试：反例用 `from exc` 时，外层 `str(err)` 看着干净，但 `traceback.format_exception(err)` 一格式化异常链，原值就露出来了。合规写法用 `from None`，错误消息、格式化后的 Traceback、对外日志三处都不带原值，只留配置键名和拒绝原因（[`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)）。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 仓库只读验收环境变量与文件输出防覆盖 | 本仓库 `tools.verify` 预检 + 脱敏负向回归测试 | 业务系统自身权限模型（RBAC/租户隔离）、SSRF 策略、密钥轮换流程与生产 IAM 配置 |
| 常见危险调用（`shell=True`、`pickle`、`yaml.load`） | Ruff `S`（Bandit 移植规则，当前未在根配置启用）可提供静态线索 | 复杂业务越权、间接路径穿越、日志间接泄露敏感业务字段 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-SEC-001](../rules/PY-SEC-001.md) · [PY-SEC-002](../rules/PY-SEC-002.md) · [PY-SEC-003](../rules/PY-SEC-003.md) · [PY-SEC-004](../rules/PY-SEC-004.md) · [PY-SEC-005](../rules/PY-SEC-005.md) · [PY-SEC-006](../rules/PY-SEC-006.md)
- **相关规则**：[PY-VAL-001](../rules/PY-VAL-001.md)、[PY-EXC-001](../rules/PY-EXC-001.md)
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：日志脱敏与错误边界。
- [第11章 文件、路径、编码与序列化](./11-files-encoding-and-serialization.md)：路径穿越防护与只读文本处理。
- [第18章 环境、包管理与构建发布](./18-environments-packaging-and-release.md)：锁文件哈希与私有索引安全。

---

## 7. 权威来源

- [hmac.compare_digest](https://docs.python.org/3.11/library/hmac.html#hmac.compare_digest) · [vars](https://docs.python.org/3.11/library/functions.html#vars) · [supporting-older-python-versions](https://docs.python.org/3.11/library/tarfile.html#supporting-older-python-versions)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — secrets & hmac](https://docs.python.org/3.15/library/secrets.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — subprocess (Security Considerations)](https://docs.python.org/3.15/library/subprocess.html#security-considerations)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — pickle (Warning against untrusted data)](https://docs.python.org/3.15/library/pickle.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — tarfile Extraction filters](https://docs.python.org/3.15/library/tarfile.html#tarfile-extraction-filter)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 源码、测试与文档中是否存在任何真实密码、API Key、私钥或内部敏感地址？
2. 必需安全配置缺失时，程序是否明确快速失败，而非回退到硬编码默认密钥或调试模式？
3. 所有外部子进程调用是否禁用 `shell=True` 并校验参数与环境？
4. 不可信数据有没有被 `pickle`/`eval`/`yaml.load`（非 safe）直接加载，SQL 有没有字符串拼接？
5. 错误消息、标准格式化异常链、对外日志与 `dataclass` 序列化是否均经过脱敏，不回显敏感配置值或不可信输入原串？

---

## 补充：常用写法与取舍

安全问题很少出在「不知道」，多出在「这儿是内部接口，应该没事」。搜索框把输入拼进 SQL，一个引号就能把整张表拖走；文件名没校验，`../../` 就读到了配置目录外；从共享缓存里 `pickle.loads` 反序列化，等于谁能写缓存谁就能执行代码。这些入口平时风平浪静，一旦被扫到就是数据泄露或远程执行，没有「先上线再补」的余地。评审看到拼接、看到 `shell=True`、看到对外部输入 `pickle.loads`，直接打回。

几条边界要心里有数。参数化绑不了表名、列名和排序方向，那些只能走白名单映射，别以为占位符万能；路径校验防不住符号链接绕出去，校验与打开之间还有竞态。安全写法大多不贵，贵的是出事之后。

相关正式规则：[PY-SEC-002](../rules/PY-SEC-002.md)、[PY-SEC-003](../rules/PY-SEC-003.md)、[PY-SEC-004](../rules/PY-SEC-004.md)、[PY-SEC-005](../rules/PY-SEC-005.md)、[PY-SEC-006](../rules/PY-SEC-006.md)。
