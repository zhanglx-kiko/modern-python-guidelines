# PY-LOG-001 日志应带结构化上下文与关联 ID，消息模板与参数分离

## 规则元数据

```toml
id = "PY-LOG-001"
title_zh = "日志应带结构化上下文与关联 ID，消息模板与参数分离"
title_en = "Log with Structured Context and Correlation IDs; Keep Message Templates Separate from Arguments"
level = "recommended"
level_zh = "推荐"
chapter_number = 10
chapter_zh = "第10章 日志、上下文与资源生命周期"
chapter_en = "Chapter 10 · Logging, Context, and Resource Lifecycles"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation."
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
symbol = "log_order_done"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "log_order_done_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_001_template_keeps_fields"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — logging"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-LOG-001", "日志应带结构化上下文与关联 ID，消息模板与参数分离", "第10章 日志、上下文与资源生命周期", "结构化日志", "日志上下文", "关联 ID", "logging extra", "日志没上下文", "日志查不到是哪次请求", "request_id 日志", "trace_id 日志", "structured logging", "logger.bind", "日志拼字符串"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 日志应带结构化上下文与关联 ID，消息模板与参数分离。

1. 日志调用传模板与参数（`logger.info("order %s done", oid)`）或结构化字段，禁止先用 f-string 拼好整串再记录——级别关闭时也白拼，且破坏聚合检索。
2. 请求/任务级关联 ID、用户/租户标识等上下文通过 `LoggerAdapter` 或 `extra` 注入；用 `contextvars` 存上下文时须配 `logging.Filter` 把值写进日志记录，它本身不会自动注入，不靠每条日志手写前缀。
3. 字段名在全项目保持稳定词表（如 `order_id`、`duration_ms`），同一概念不换名，方便检索与告警。

---

## 设计理由

1. 模板与参数分离让日志系统能按事件类型聚合计数，拼好的字符串只能全文搜索。
2. 关联 ID 是跨服务排障的主线，靠手写必然漏记。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `log_order_done_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#log_order_done_unsafe -->
```python
def log_order_done_unsafe(logger: logging.Logger, order_id: str) -> None:
    """Counterexample for PY-LOG-001: pre-formatted string, no fields."""
    logger.info(f"order {order_id} completed somehow")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `log_order_done`）。

<!-- sync-code: examples/patterns/extended_rules.py#log_order_done -->
```python
def log_order_done(logger: logging.Logger, order_id: str, duration_ms: int) -> None:
    """Log with template + structured fields. Ref: PY-LOG-001."""
    logger.info(
        "order completed",
        extra={"order_id": order_id, "duration_ms": duration_ms},
    )
```

---

## 适用边界与例外

1. 一次性脚本可用 `print`；但进入服务或长期运行的批处理应切换到 logging。
2. 极高频热路径可先判 `isEnabledFor` 再构造昂贵参数。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_001_template_keeps_fields` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
