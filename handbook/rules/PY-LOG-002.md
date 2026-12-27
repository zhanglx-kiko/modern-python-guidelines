# PY-LOG-002 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志

## 规则元数据

```toml
id = "PY-LOG-002"
title_zh = "异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志"
title_en = "Log Exceptions with Tracebacks and Redaction; Never Log Secrets or Personal Data"
level = "mandatory"
level_zh = "强制"
chapter_number = 10
chapter_zh = "第10章 日志、上下文与资源生命周期"
chapter_en = "Chapter 10 · Logging, Context, and Resource Lifecycles"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "凡是会把异常和用户数据写进日志的地方，尤其是处理异常的边界层；本地调试的临时日志合入前要删掉。"
applicability_en = "Anywhere exceptions and user data reach logs, above all the boundary that handles the exception; local debug logs must go before merge."
summary_en = "Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了某个变量里装的是不是令牌证件号，也看不出同一异常被记了几遍。",
]
not_covered_en = [
  "Tools cannot tell whether a variable holds a token or ID number, nor whether the same exception got logged repeatedly.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "mask_secret"
description_zh = "mask_secret 只留长度信息（*** 加长度），定位够用，日志里搜不到原值任何一段。"
description_en = "mask_secret keeps only the length (*** plus length) — enough to locate, with no fragment of the original in the log."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "log_failure_once"
description_zh = "处理边界记一次，logger.exception 保留堆栈，秘密只记掩码。"
description_en = "Log at the handling boundary, with stack, secret masked."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "describe_secret_unsafe"
description_zh = "describe_secret_unsafe 把 token 原值拼进字符串，一旦进日志就等于把秘密抄给了所有能看日志的人。"
description_en = "describe_secret_unsafe formats the raw token into the string; once logged, the secret is copied to everyone with log access."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "log_failure_unsafe"
description_zh = "只记 str(exc) 丢堆栈，秘密还明文进了日志。"
description_en = "Counterexample for PY-LOG-002: no stack, secret in plain text."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_002_masking_hides_secret"
description_zh = "掩码结果里搜不到原令牌的任何片段，反例字符串里则完整带着明文。"

[[sources]]
title = "Python Standard Library — logging"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "logging 文档的 exc_info 与 exception() 用法：堆栈要在处理边界保留，脱敏则靠记录前先处理。"
[agent]
priority = 1
trigger_terms = ["第10章 日志、上下文与资源生命周期", "PY-LOG-002", "异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志", "异常日志", "logger.exception", "日志脱敏", "日志泄露", "敏感日志", "日志里有密码", "日志打印 token", "exc_info", "堆栈没打出来", "日志打了个人信息", "log redaction", "敏感信息进日志"]
preflight_zh = ["先列清这条链路里哪些字段是秘密或个人数据：令牌、证件号、支付信息，逐个定掩码方式。", "确认异常在哪一层被真正处理掉，堆栈只在那一层记一次，上抛的层不重复记。"]
required_evidence_zh = ["运行异常路径后拿日志样本，在里面搜令牌和证件号明文，搜不到；堆栈是完整的。", "同一故障在日志里只出现一条带堆栈的记录，告警计数不会被重复记录撑大。"]
stop_conditions_zh = ["排障方要求日志里必须带完整证件号或令牌才能定位时停下，先谈掩码或指纹方案，别直接放行明文。"]
human_decision_zh = ["掩码留不留长度、日志留存多久谁能看，由负责人结合合规要求拍板；原值片段一律不留。"]
```

---

## 规则正文

**【强制】** 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志。

1. 在真正处理/吞掉异常的边界用 `logger.exception(...)` 或 `exc_info=True` 保留堆栈，只记 `str(exc)` 会丢掉定位信息。
2. 口令、令牌、完整证件号、支付信息等不得进入日志；确需定位时只记固定占位和长度，不留原值任何一段——前几位、后几位都不留，留了就能拼、能猜。
3. 同一异常只在处理边界记一次，逐层重复记录会淹没信号；上抛层不记、处理层记。

---

## 设计理由

1. 没有堆栈的异常日志在生产环境几乎不可定位；秘密进日志等于扩大泄露面且日志常被多方留存。
2. 重复记录让告警计数失真，掩盖真正的首次故障点。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `describe_secret_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#describe_secret_unsafe -->
```python
def describe_secret_unsafe(value: str) -> str:
    """Counterexample for PY-LOG-002: full secret would enter the log."""
    return f"token={value}"
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#log_failure_unsafe -->
```python
def log_failure_unsafe(logger: logging.Logger, exc: Exception, secret: str) -> None:
    """Counterexample for PY-LOG-002: no stack, secret in plain text."""
    logger.error("request failed: %s token=%s", exc, secret)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `mask_secret`）。

<!-- sync-code: examples/patterns/extended_rules.py#mask_secret -->
```python
def mask_secret(value: str) -> str:
    """Mask a secret for logging: keep length only, no prefix. Ref: PY-LOG-002."""
    if len(value) <= 4:
        return "***"
    return f"***({len(value)})"
```

<!-- sync-code: examples/patterns/extended_rules.py#log_failure_once -->
```python
def log_failure_once(logger: logging.Logger, exc: Exception, secret: str) -> None:
    """Log at the handling boundary, with stack, secret masked.

    Ref: PY-LOG-002. ``logger.exception`` keeps the traceback; only the
    masked form of the secret is allowed anywhere near the record.
    """
    logger.exception("request failed token=%s", mask_secret(secret), exc_info=exc)
```

---

## 适用边界与例外

1. 预期内的业务拒绝（如校验失败）记结构化原因即可，不必堆栈。
2. 本地调试临时日志在合入前移除，不进生产。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了某个变量里装的是不是令牌证件号，也看不出同一异常被记了几遍。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_002_masking_hides_secret`：掩码结果里搜不到原令牌的任何片段，反例字符串里则完整带着明文。

---

## 权威来源

- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
