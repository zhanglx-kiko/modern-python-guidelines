# PY-WEB-003 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确

## 规则元数据

```toml
id = "PY-WEB-003"
title_zh = "错误响应应结构化且不泄露内部细节，状态码与错误码分工明确"
title_en = "Error Responses Must Be Structured Without Leaking Internals; Separate Status Codes from Error Codes"
level = "recommended"
level_zh = "推荐"
chapter_number = 21
chapter_zh = "第21章 Web API 与框架实践"
chapter_en = "Chapter 21 · Web APIs and Framework Practices"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id."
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
symbol = "error_envelope"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "error_envelope_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_003_error_envelope_is_safe"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-WEB-003", "错误响应应结构化且不泄露内部细节，状态码与错误码分工明确", "第21章 Web API 与框架实践", "错误响应", "错误码", "error response", "接口报错格式", "500 泄露", "堆栈返回给前端", "错误信息格式", "统一错误格式", "状态码怎么选", "报错泄露内部", "接口错误格式"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确。

1. 错误响应统一结构：机器可读 `code`、安全的人读 `message`、关联 ID；堆栈、SQL、文件路径、内部主机名只进服务端日志。
2. HTTP 状态码表达大类（400/401/403/404/409/422/500），业务细分用 `code`，不发明私有状态码。
3. 校验错误逐字段返回位置与原因，方便客户端定位；未知异常统一 500 兜底文案。

---

## 设计理由

1. 泄露内部细节给攻击者送地图；结构不统一让客户端只能字符串匹配。
2. 状态码与业务码分工后，监控按状态码、客户端按业务码各取所需。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `error_envelope_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#error_envelope_unsafe -->
```python
def error_envelope_unsafe(exc: Exception) -> dict[str, str]:
    """Counterexample for PY-WEB-003: leaks internal exception text."""
    return {"error": f"{type(exc).__name__}: {exc}"}
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `error_envelope`）。

<!-- sync-code: examples/patterns/extended_rules.py#error_envelope -->
```python
def error_envelope(code: str, message: str, request_id: str) -> dict[str, str]:
    """Build a safe structured error body. Ref: PY-WEB-003."""
    return {"code": code, "message": message, "request_id": request_id}
```

---

## 适用边界与例外

1. 内部服务间接口可带更多诊断字段，但仍不带秘密与堆栈原文。
2. 开发环境可开详细错误，生产必须关闭并有开关审计。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_003_error_envelope_is_safe` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
