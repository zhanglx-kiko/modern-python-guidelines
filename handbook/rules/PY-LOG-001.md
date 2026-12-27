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
applicability_zh = "长期运行的服务和批处理里打日志的地方；一次性脚本用 print 不归这条管。"
applicability_en = "Logging in long-running services and batch jobs; one-off scripts using print are out of scope."
summary_en = "Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能挑出 f-string 拼日志的写法，但字段名有没有全项目统一、关联 ID 在异步链路里丢没丢，查不出来。",
]
not_covered_en = [
  "Tools can spot f-string log calls, but not whether field names are consistent project-wide or correlation IDs survive async hops.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "log_order_done"
description_zh = "log_order_done 消息只写 order completed，order_id 和 duration_ms 走 extra 结构化字段，方便按字段检索聚合。"
description_en = "log_order_done keeps the message as 'order completed' and puts order_id/duration_ms in extra fields for search and aggregation."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "bind_request_id"
description_zh = "关联 ID 用 contextvars 加 Filter 注入，不靠每条手写前缀。"
description_en = "Attach a correlation id once, not per log line."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "log_order_template"
description_zh = "模板与参数分离，级别关闭时不白拼字符串。"
description_en = "Template + lazy args, not a pre-built string."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "log_order_done_unsafe"
description_zh = "log_order_done_unsafe 先用 f-string 把订单号拼进整串再记，级别关着也白拼，事后只能全文搜。"
description_en = "log_order_done_unsafe pre-formats the order id into the string — wasted work when disabled, and only full-text search afterwards."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "log_prefixed_unsafe"
description_zh = "手写前缀加 f-string 拼整串，聚合检索没法用。"
description_en = "Counterexample for PY-LOG-001: hand-written prefix, pre-built string."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_001_template_keeps_fields"
description_zh = "捕获日志记录后断言 order_id、duration_ms 字段都在记录上，反例那条则没有这些字段。"

[[sources]]
title = "Python Standard Library — logging"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "logging 文档的模板加参数与 extra 机制：字段分离是日志系统能聚合的前提。"
[agent]
priority = 2
trigger_terms = ["第10章 日志、上下文与资源生命周期", "PY-LOG-001", "日志应带结构化上下文与关联 ID，消息模板与参数分离", "结构化日志", "日志上下文", "关联 ID", "logging extra", "日志没上下文", "日志查不到是哪次请求", "request_id 日志", "trace_id 日志", "structured logging", "logger.bind", "日志拼字符串"]
preflight_zh = ["先看项目现有的字段词表：订单号叫 order_id 还是 oid、耗时单位是 ms 还是 s，别新造一套叫法。", "关联 ID 从哪来、怎么进每条日志先定好：LoggerAdapter、extra 还是 contextvars 加 Filter，别靠手写前缀。"]
required_evidence_zh = ["测试中实际抓一条日志记录，能看到模板消息和结构化字段分开，关联 ID 在跨函数调用后还在。", "同一事件在日志平台能按字段过滤计数，而不是靠全文匹配拼出来的句子。"]
stop_conditions_zh = ["日志平台的字段规范还没定、或者关联 ID 的来源（网关头还是自生成）没谈拢时停下，先定词表再改代码。"]
human_decision_zh = ["字段词表和关联 ID 的生成规则由谁维护、改名怎么过渡，由负责人定。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#log_prefixed_unsafe -->
```python
def log_prefixed_unsafe(logger: logging.Logger, request_id: str, order_id: str) -> None:
    """Counterexample for PY-LOG-001: hand-written prefix, pre-built string."""
    logger.info(f"[{request_id}] order {order_id} completed")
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

<!-- sync-code: examples/patterns/extended_rules.py#bind_request_id -->
```python
def bind_request_id(
    logger: logging.Logger, request_id: str
) -> logging.LoggerAdapter[logging.Logger]:
    """Attach a correlation id once, not per log line. Ref: PY-LOG-001.

    ``contextvars`` alone does not reach log records; the filter is
    what writes the value in. The adapter carries it for this logger.
    """
    _REQUEST_ID.set(request_id)
    if not any(isinstance(f, _RequestIdFilter) for f in logger.filters):
        logger.addFilter(_RequestIdFilter())
    return logging.LoggerAdapter(logger, {"request_id": request_id})
```

<!-- sync-code: examples/patterns/extended_rules.py#log_order_template -->
```python
def log_order_template(logger: logging.Logger, order_id: str) -> None:
    """Template + lazy args, not a pre-built string. Ref: PY-LOG-001."""
    logger.info("order %s completed", order_id)
```

---

## 适用边界与例外

1. 一次性脚本可用 `print`；但进入服务或长期运行的批处理应切换到 logging。
2. 极高频热路径可先判 `isEnabledFor` 再构造昂贵参数。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能挑出 f-string 拼日志的写法，但字段名有没有全项目统一、关联 ID 在异步链路里丢没丢，查不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_001_template_keeps_fields`：捕获日志记录后断言 order_id、duration_ms 字段都在记录上，反例那条则没有这些字段。

---

## 权威来源

- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
