# PY-NET-002 HTTP 客户端应复用会话与连接池并显式配置池上限

## 规则元数据

```toml
id = "PY-NET-002"
title_zh = "HTTP 客户端应复用会话与连接池并显式配置池上限"
title_en = "Reuse HTTP Sessions and Connection Pools with Explicit Limits"
level = "recommended"
level_zh = "推荐"
chapter_number = 15
chapter_zh = "第15章 网络请求与外部调用"
chapter_en = "Chapter 15 · Networking and External Calls"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "长期运行服务里调 HTTP 的地方；一次性脚本可单请求单客户端，多租户隔离分池要设总上限。"
applicability_en = "HTTP calls from long-running services; one-off scripts may use a client per request, and per-tenant pools need a total cap."
summary_en = "Create one client/session per service with pool limits and timeouts; do not create a client per request."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出客户端是不是被每请求新建、池上限和下游容量对不对得上。",
]
not_covered_en = [
  "Tools cannot tell whether clients are recreated per request or whether pool limits match downstream capacity.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "ClientPoolConfig"
description_zh = "ClientPoolConfig 把 max_connections 显式定为正数上限，池大小不再是没人管的默认值。"
description_en = "ClientPoolConfig makes max_connections an explicit positive bound instead of an unmanaged default."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "SharedHttpClient"
description_zh = "客户端按服务单例复用、池满按策略报错、关停显式关闭。"
description_en = "One client reused for the application's life."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "PoolExhaustedError"
description_zh = "池满是明确的异常，不是无限排队。"
description_en = "Pool is full and the configured policy is to error."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "pool_config_unbounded_unsafe"
description_zh = "pool_config_unbounded_unsafe 池上限留空等于无界，下游一慢连接数就堆到失控。"
description_en = "pool_config_unbounded_unsafe leaves the pool bound unset — effectively unbounded, so a slow downstream piles up connections."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "new_client_per_request_unsafe"
description_zh = "每请求新建客户端，每次全套握手。"
description_en = "Counterexample for PY-NET-002: fresh client (and handshake) per call."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_net_002_pool_limits"
description_zh = "默认配置有明确正数上限与连接/读取超时、池满策略；共享客户端复用、池满报错、关停后拒绝使用，反例每请求新建且上限无界。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：会话复用加显式池上限、池满行为写明，是本手册对 HTTP 客户端的默认配置。"
[agent]
priority = 2
trigger_terms = ["第15章 网络请求与外部调用", "PY-NET-002", "HTTP 客户端应复用会话与连接池并显式配置池上限", "连接池", "httpx Client 复用", "session 复用", "http 连接复用", "每次新建连接", "反复创建连接", "requests.Session", "connection pool", "max_connections", "客户端复用"]
preflight_zh = ["先确认客户端生命周期跟应用一致、按服务单例复用，关停时谁负责显式关闭释放连接。", "池上限、连接超时、读取超时和池满行为（等待还是报错）先定数值依据，别全用默认。"]
required_evidence_zh = ["压测运行下连接数封顶在配置值，复用率看得见，没有每请求新建客户端的握手开销。", "关停时连接被显式释放，没有悬挂的会话警告。"]
stop_conditions_zh = ["下游容量和限流额度没人说得清、池上限只能拍脑袋时停下，先查配额或压测再定。"]
human_decision_zh = ["池上限与超时数值、多租户分池粒度，由负责人在吞吐与下游压力之间拍板。"]
```

---

## 规则正文

**【推荐】** HTTP 客户端应复用会话与连接池并显式配置池上限。

1. HTTP 客户端/会话按服务单例复用，连接池与 TLS 会话靠复用摊薄成本，复用也避免反复做 DNS 解析（主流客户端本身不缓存 DNS）；禁止每请求新建客户端。
2. 池上限、连接超时、读取超时显式配置（超时总则见 PY-NET-001），池打满行为（等待/报错）写明。上限须是正整数，`True` 这类 bool 冒充的 1 直接拒绝。
3. 客户端生命周期与应用一致，关停时显式关闭释放连接。

---

## 设计理由

1. 每请求新建客户端等于每请求全套握手，高并发下端口与延迟一起爆。
2. 池无上限时下游慢会把连接数堆到失控，限流形同虚设。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `pool_config_unbounded_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#pool_config_unbounded_unsafe -->
```python
def pool_config_unbounded_unsafe() -> dict[str, int | None]:
    """Counterexample for PY-NET-002: pool bound left unset (unbounded)."""
    return {"max_connections": None}  # None = no bound in httpx-style limits
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#new_client_per_request_unsafe -->
```python
def new_client_per_request_unsafe() -> dict[str, object]:
    """Counterexample for PY-NET-002: fresh client (and handshake) per call."""
    return {"max_connections": None, "closed": False}
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `ClientPoolConfig`）。

<!-- sync-code: examples/patterns/extended_rules.py#ClientPoolConfig -->
```python
class ClientPoolConfig:
    """Explicit pool limits for a shared HTTP client. Ref: PY-NET-002.

    Pool bound, connect/read timeouts and the pool-full behaviour are
    all stated up front instead of inherited from library defaults.
    """

    def __init__(
        self,
        max_connections: int = 50,
        *,
        connect_timeout: float = 5.0,
        read_timeout: float = 30.0,
        pool_full: Literal["wait", "error"] = "error",
    ) -> None:
        if type(max_connections) is not int or max_connections <= 0:
            raise ValueError("max_connections must be a positive explicit bound")
        for name, value in (
            ("connect_timeout", connect_timeout),
            ("read_timeout", read_timeout),
        ):
            if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        if pool_full not in ("wait", "error"):
            raise ValueError("pool_full must be 'wait' or 'error'")
        self.max_connections = max_connections
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.pool_full = pool_full
```

<!-- sync-code: examples/patterns/extended_rules.py#SharedHttpClient -->
```python
class SharedHttpClient:
    """One client reused for the application's life. Ref: PY-NET-002.

    Stands in for an httpx/requests client: constructed once with an
    explicit :class:`ClientPoolConfig`, reused per request (no new
    handshake each time), and closed explicitly at shutdown. A full
    pool follows the configured policy instead of queueing forever
    behind the caller's back.
    """

    def __init__(self, config: ClientPoolConfig | None = None) -> None:
        self.config = config or ClientPoolConfig()
        self._in_use = 0
        self._closed = False
        self.requests_served = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def acquire(self) -> None:
        if self._closed:
            raise ValueError("client is closed")
        if self._in_use >= self.config.max_connections:
            raise PoolExhaustedError(
                f"pool full at {self.config.max_connections} connections"
            )
        self._in_use += 1

    def release(self) -> None:
        if self._in_use <= 0:
            raise ValueError("release without acquire")
        self._in_use -= 1
        self.requests_served += 1

    @property
    def in_use(self) -> int:
        return self._in_use

    def close(self) -> None:
        self._closed = True

    @property
    def closed(self) -> bool:
        return self._closed
```

<!-- sync-code: examples/patterns/extended_rules.py#PoolExhaustedError -->
```python
class PoolExhaustedError(RuntimeError):
    """Pool is full and the configured policy is to error. Ref: PY-NET-002."""
```

---

## 适用边界与例外

1. 一次性脚本可单请求单客户端。
2. 多租户隔离要求分池时按租户建池并设总上限。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出客户端是不是被每请求新建、池上限和下游容量对不对得上。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_net_002_pool_limits`：默认配置有明确正数上限与连接/读取超时、池满策略；共享客户端复用、池满报错、关停后拒绝使用，反例每请求新建且上限无界。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
