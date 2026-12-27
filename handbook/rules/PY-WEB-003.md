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
applicability_zh = "对外 HTTP 接口的错误响应；内部服务间可多带诊断字段，但秘密和堆栈原文哪都不许带。"
applicability_en = "Error responses of external HTTP APIs; internal service-to-service calls may carry more diagnostics but never secrets or raw tracebacks."
summary_en = "Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出 message 里拼的变量会不会带出 SQL、路径或内网地址，错误码划分合不合理也得人审。",
]
not_covered_en = [
  "Tools cannot tell whether a variable in the message leaks SQL, paths, or internal hosts, nor whether error codes are carved sensibly.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "error_envelope"
description_zh = "error_envelope 只回 code、安全的 message 和 request_id，内部细节留在服务端日志里靠关联 ID 对照。"
description_en = "error_envelope returns only code, a safe message, and request_id; internals stay in server logs, linked by the correlation id."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "http_error"
description_zh = "状态码表大类、code 表细分，不发明私有状态码。"
description_en = "Status code for the class, ``code`` for the detail."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "validation_error_response"
description_zh = "校验错误逐字段返回位置与原因。"
description_en = "Per-field validation errors the client can point at."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "unknown_error_response"
description_zh = "未知异常统一 500 兜底文案，细节只进服务端日志。"
description_en = "Unknown failures get one generic 500 body."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "error_envelope_unsafe"
description_zh = "error_envelope_unsafe 把异常类型和原文直接回给客户端，内网地址之类的细节全暴露了。"
description_en = "error_envelope_unsafe echoes the exception type and text to the client, exposing details like internal addresses."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "http_error_unsafe"
description_zh = "发明 599 状态码，还把内部异常原文带出去。"
description_en = "Counterexample for PY-WEB-003: invented status, internal text leaked."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_003_error_envelope_is_safe"
description_zh = "结构化错误体只有 code/message/request_id，状态码与业务码分工、校验错误逐字段、未知异常 500 兜底；反例发明 599 还带出内网 IP。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：状态码管大类、业务 code 管细分，堆栈只进日志，这套分工是本手册定的。"
[agent]
priority = 2
trigger_terms = ["第21章 Web API 与框架实践", "PY-WEB-003", "错误响应应结构化且不泄露内部细节，状态码与错误码分工明确", "错误响应", "错误码", "error response", "接口报错格式", "500 泄露", "堆栈返回给前端", "错误信息格式", "统一错误格式", "状态码怎么选", "报错泄露内部", "接口错误格式"]
preflight_zh = ["先列这个接口可能失败的方式，逐个定状态码和业务 code，校验错误要能定位到字段。", "确认未知异常的兜底文案和开发环境详细错误开关，生产必须关且开关有人审计。"]
required_evidence_zh = ["测试里逐个触发主要错误路径，响应都是统一结构且搜不到堆栈、SQL、文件路径和内部主机名。", "拿响应里的 request_id 能在服务端日志找到对应堆栈，排障链路是通的。"]
stop_conditions_zh = ["客户端要求把内部异常原文透传方便联调、且要带上生产时停下，先定联调开关和关闭时限。"]
human_decision_zh = ["业务错误码的命名与粒度、校验错误细到什么程度，由负责人结合客户端需求定。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#http_error_unsafe -->
```python
def http_error_unsafe(kind: str, exc: Exception) -> tuple[int, dict[str, str]]:
    """Counterexample for PY-WEB-003: invented status, internal text leaked."""
    return 599, {"error": f"{kind}: {exc}"}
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

<!-- sync-code: examples/patterns/extended_rules.py#http_error -->
```python
def http_error(kind: str, request_id: str) -> tuple[int, dict[str, str]]:
    """Status code for the class, ``code`` for the detail. Ref: PY-WEB-003."""
    status = _ERROR_STATUS.get(kind)
    if status is None:
        raise ValueError(f"unknown error kind: {kind!r}")
    messages = {
        400: "请求不合法",
        401: "未登录",
        403: "无权访问",
        404: "资源不存在",
        409: "状态冲突",
        422: "校验未通过",
        500: "服务内部错误",
    }
    code = kind.upper()
    return status, error_envelope(code, messages[status], request_id)
```

<!-- sync-code: examples/patterns/extended_rules.py#validation_error_response -->
```python
def validation_error_response(
    field_errors: dict[str, str], request_id: str
) -> tuple[int, dict[str, object]]:
    """Per-field validation errors the client can point at. Ref: PY-WEB-003."""
    body: dict[str, object] = {
        "code": "VALIDATION",
        "message": "校验未通过",
        "request_id": request_id,
        "fields": dict(field_errors),
    }
    return 422, body
```

<!-- sync-code: examples/patterns/extended_rules.py#unknown_error_response -->
```python
def unknown_error_response(request_id: str) -> tuple[int, dict[str, str]]:
    """Unknown failures get one generic 500 body. Ref: PY-WEB-003.

    The exception itself belongs in the server log, not in here.
    """
    return http_error("internal", request_id)
```

---

## 适用边界与例外

1. 内部服务间接口可带更多诊断字段，但仍不带秘密与堆栈原文。
2. 开发环境可开详细错误，生产必须关闭并有开关审计。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出 message 里拼的变量会不会带出 SQL、路径或内网地址，错误码划分合不合理也得人审。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_003_error_envelope_is_safe`：结构化错误体只有 code/message/request_id，状态码与业务码分工、校验错误逐字段、未知异常 500 兜底；反例发明 599 还带出内网 IP。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
