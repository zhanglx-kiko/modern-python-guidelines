# PY-LOG-002 异常日志应保留堆栈且脱敏，禁止把秘密与个人数据写进日志

## 规则元数据

```toml
id = "PY-LOG-002"
title_zh = "异常日志应保留堆栈且脱敏，禁止把秘密与个人数据写进日志"
title_en = "Log Exceptions with Tracebacks and Redaction; Never Log Secrets or Personal Data"
level = "mandatory"
level_zh = "强制"
chapter_number = 10
chapter_zh = "第10章 日志、上下文与资源生命周期"
chapter_en = "Chapter 10 · Logging, Context, and Resource Lifecycles"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging."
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
symbol = "mask_secret"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "describe_secret_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_002_masking_hides_secret"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — logging"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 1
trigger_terms = ["PY-LOG-002", "异常日志应保留堆栈且脱敏，禁止把秘密与个人数据写进日志", "第10章 日志、上下文与资源生命周期", "异常日志", "logger.exception", "日志脱敏", "日志泄露", "敏感日志", "日志里有密码", "日志打印 token", "exc_info", "堆栈没打出来", "日志打了个人信息", "log redaction", "敏感信息进日志"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 异常日志应保留堆栈且脱敏，禁止把秘密与个人数据写进日志。

1. 在真正处理/吞掉异常的边界用 `logger.exception(...)` 或 `exc_info=True` 保留堆栈，只记 `str(exc)` 会丢掉定位信息。
2. 口令、令牌、完整证件号、支付信息等不得进入日志；确需定位时记掩码或哈希指纹（如前 4 位 + 长度）。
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

---

## 适用边界与例外

1. 预期内的业务拒绝（如校验失败）记结构化原因即可，不必堆栈。
2. 本地调试临时日志在合入前移除，不进生产。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_002_masking_hides_secret` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
