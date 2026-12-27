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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Create one client/session per service with pool limits and timeouts; do not create a client per request."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "ClientPoolConfig"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "pool_config_unbounded_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_net_002_pool_limits"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-NET-002", "HTTP 客户端应复用会话与连接池并显式配置池上限", "第15章 网络请求与外部调用", "连接池", "httpx Client 复用", "session 复用", "http 连接复用", "每次新建连接", "反复创建连接", "requests.Session", "connection pool", "max_connections", "客户端复用"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** HTTP 客户端应复用会话与连接池并显式配置池上限。

1. HTTP 客户端/会话按服务单例复用，连接池与 TLS 会话靠复用摊薄成本，复用也避免反复做 DNS 解析（主流客户端本身不缓存 DNS）；禁止每请求新建客户端。
2. 池上限、连接超时、读取超时显式配置（超时总则见 PY-NET-001），池打满行为（等待/报错）写明。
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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `ClientPoolConfig`）。

<!-- sync-code: examples/patterns/extended_rules.py#ClientPoolConfig -->
```python
class ClientPoolConfig:
    """Explicit pool limits for a shared HTTP client. Ref: PY-NET-002."""

    def __init__(self, max_connections: int = 50) -> None:
        if max_connections <= 0:
            raise ValueError("max_connections must be a positive explicit bound")
        self.max_connections = max_connections
```

---

## 适用边界与例外

1. 一次性脚本可单请求单客户端。
2. 多租户隔离要求分池时按租户建池并设总上限。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_net_002_pool_limits` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
