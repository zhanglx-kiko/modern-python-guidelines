# PY-EXC-001 在异常边界转换为领域异常时必须显式保留或裁决原始原因链

## 规则元数据

```toml
id = "PY-EXC-001"
title_zh = "在异常边界转换为领域异常时必须显式保留或裁决原始原因链"
title_en = "Explicitly Preserve or Decide Exception Chaining When Translating to Domain Errors"
level = "mandatory"
level_zh = "强制"
chapter_number = 9
chapter_zh = "第9章 异常处理与错误模型"
chapter_en = "Chapter 9 · Exception Handling and Error Models"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有在 `except` 处理器内将底层异常转换为领域异常或公共接口异常的边界模块。"
applicability_en = "Applies across Python 3.11–3.15 at every exception boundary translating low-level exceptions into domain or public API exceptions inside `except` blocks."
summary_en = "When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`."
verified_date = "2026-12-26"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "静态工具只能检测语法上是否缺少 `from` 子句，无法判断业务边界应选 `from exc` 还是脱敏用的 `from None`，也无法验证领域异常携带的上下文是否准确且无凭据泄漏。",
]
not_covered_en = [
  "Static checks only verify presence of a `from` clause and cannot judge whether a boundary requires `from exc` versus redacting via `from None`, nor whether domain context is accurate and secret-free.",
]

[[automation.tools]]
tool = "ruff"
codes = ["B904"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/exception_chain.py"
diagnostic_symbol = "parse_order_payload_loses_cause"
diagnostic_location = "raise_without_from"
expected_count = 2
scope_note_zh = "Ruff 0.17.7 B904 分别核对两个异常处理器中未写 from 的异常转换，排除普通业务分支。"
scope_note_en = "Ruff 0.17.7 B904 Checks each translation without an explicit cause in the two exception handlers."

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "parse_order_payload_strict"
description_zh = "在 `except` 中将底层 `json.JSONDecodeError` 与 `ValueError` 通过 `raise ReplenishmentParseError(...) from exc` 转换为领域异常，显式保留 `__cause__`。"
description_en = "Translates `json.JSONDecodeError` and `ValueError` into `ReplenishmentParseError` via `raise ... from exc`, preserving explicit `__cause__`."

[[examples.violations]]
path = "fixtures/violations/exception_chain.py"
symbol = "parse_order_payload_loses_cause"
description_zh = "在 `except` 块内直接 `raise ReplenishmentParseError(...)` 而省略 `from exc`，导致领域异常的 `__cause__` 为 `None`。"
description_en = "Raises `ReplenishmentParseError(...)` inside `except` without `from exc`, leaving `__cause__` as `None`."

[[tests]]
path = "tests/test_rule_py_exc_001.py"
symbol = "test_compliant_parse_order_payload_succeeds_for_valid_input"
description_zh = "验证合规解析器在合法 JSON 载荷下正常返回强类型结果。"

[[tests]]
path = "tests/test_rule_py_exc_001.py"
symbol = "test_compliant_translation_preserves_explicit_json_and_validation_causes"
description_zh = "验证合规异常转换同时保留领域异常属性、精确 `__cause__` 类型及 `__suppress_context__ == True`。"

[[tests]]
path = "tests/test_rule_py_exc_001.py"
symbol = "test_counterexample_omits_from_clause_and_leaves_cause_none"
description_zh = "对比验证省略 `from` 子句的反例将 `__cause__` 置为 `None`，仅留隐式 `__context__`。"

[[tests]]
path = "tests/test_rule_py_exc_001.py"
symbol = "test_compliant_parser_reuses_strict_json_contract_for_duplicate_keys_and_nan"
description_zh = "验证 `parse_order_payload_strict` 复用与补货单主导入器一致的严格 JSON 契约，拒绝重复键与 NaN 并保留 `__cause__`。"

[[sources]]
title = "Python 3.15 Language Reference — The `raise` statement (Exception Chaining)"
url = "https://docs.python.org/3.15/reference/simple_stmts.html#the-raise-statement"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "官方语言参考定义 `raise ... from exc` 设置 `__cause__` 与 `raise ... from None` 抑制默认 `__context__` 展示的语义（不删除 `__context__` 属性）。"

[[sources]]
title = "Python 3.15 Standard Library — Built-in Exceptions (Exception context)"
url = "https://docs.python.org/3.15/builtins/exceptions.html#exception-context"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方说明隐式异常链（`__context__`）仅表示在处理一个异常期间抛出了另一个异常；显式裁决 `from exc` / `from None` 属于凌霄版工程约定。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Explicit Exception Chaining Adjudication"
ref = "examples/patterns/core_patterns.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程决定：在异常转换边界强制显式裁决 `from exc` 或 `from None`，避免与隐式上下文混淆。"

[[sources]]
title = "PEP 409 — Suppressing exception context"
url = "https://peps.python.org/pep-0409/"
kind = "pep"
verified_date = "2026-12-18"
note_zh = "Final，3.3。保留 from None 语法，原实现方案由 PEP 415 替代。"

[[sources]]
title = "PEP 415 — Implement context suppression with exception attributes"
url = "https://peps.python.org/pep-0415/"
kind = "pep"
verified_date = "2026-12-18"
note_zh = "Final，3.3。通过 __suppress_context__ 控制默认展示，保留 __context__。"

[[sources]]
title = "Ruff Rule B904 — raise-without-from-inside-except"
url = "https://docs.astral.sh/ruff/rules/raise-without-from-inside-except/"
kind = "tool-docs"
verified_date = "2026-12-26"
note_zh = "结合 Ruff 0.17.7 CLI (`ruff rule B904`) 核实静态检查覆盖范围。"
[agent]
priority = 1
trigger_terms = ["第9章 异常处理与错误模型", "PY-EXC-001", "在异常边界转换为领域异常时必须显式保留或裁决原始原因链", "异常链", "raise from", "__cause__", "__context__", "领域异常", "异常转换", "原始异常丢了", "包装异常丢原因", "exception chaining", "原因链断了", "根因看不到", "chained exception", "转换异常丢根因"]
preflight_zh = ["列出边界异常、对外异常类型和需要保留的根因信息。", "确认日志、调试和对外响应各自允许展示的异常内容。"]
required_evidence_zh = ["运行隔离验证，验证异常类型、__cause__、__context__、字符串和标准回溯输出。", "覆盖正常错误、底层失败和边界转换后的对照。"]
stop_conditions_zh = ["公共错误契约或敏感信息展示边界不清时停止。", "只看异常类型而未核对原因链和日志时不得宣称保留正确。"]
human_decision_zh = ["需要改变对外错误码、根因保留或隐私边界时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 在 `except` 代码块内将底层技术异常（如 JSON 解码、文件 I/O、数据库驱动或第三方 SDK 异常）转换为新的领域异常或公共接口异常时，**必须**显式使用 `from` 子句明确异常链语义（此项显式裁决属于凌霄版工程约定，Python 语言本身允许省略 `from`），**禁止**省略 `from` 裸抛新异常：

1. **默认显式保留原因链**：使用 `raise DomainError(...) from exc`，将原始异常绑定到 `__cause__`，使调用方、测试和排障堆栈能准确区分“有意转译的直接原因”与“处理异常期间隐式串联的上下文”；
2. **仅在有明确边界脱敏或语义替换理由时使用 `from None`**：当底层异常消息包含敏感输入（如含密钥或配置原值的解析报错）且不希望在默认异常回溯展示中串联该上下文时，显式写 `raise PublicError(...) from None`。需注意 `from None` 只是将 `__suppress_context__` 设为 `True` 以抑制默认 traceback 展示，**并不会清除对象上的 `__context__` 属性**，对外边界仍严禁直接序列化异常对象或自动采集含敏感局部变量的帧；
3. **不转换异常类型时原地重抛**：仅需记录或释放资源后继续传播原异常，直接写 `raise`（或借助 Python 3.11+ 的 `exc.add_note(...)` 附加上下文后 `raise`），而非新建包装异常。

---

## 设计理由

1. **`__cause__` 与 `__context__` 语义不同**：根据 Python 官方语言参考与内置异常文档，隐式异常链（`__context__`）仅说明“在处理前一个异常的过程中又抛出了另一个异常”，它本身并不等于程序一定存在 Bug；但在工程排查中，省略 `from` 时 `__cause__` 为 `None`、Traceback 打印 `During handling of the above exception, another exception occurred:`，容易使排障者难以立刻区分“有意的领域转译”与“异常处理代码块内部意外抛出的次生异常”。显式 `from exc` 会设置 `__cause__ = exc` 并打印 `The above exception was the direct cause of the following exception:`，这是本手册作出显式裁决要求的工程依据（`lingxiao-decision`）。
2. **便于程序化消费与自动化排障**：监控、日志聚合与调用方恢复逻辑经常通过检查 `exc.__cause__` 判断底层根因（例如区分 JSON 语法损坏与字段校验失败）；省略 `from` 会让 `exc.__cause__` 保持为 `None`。
3. **为何不能要求所有异常转换一律采用同一种方式**：绝大多数内部与服务层转换应使用 `from exc` 保留完整根因；但在面向外部不可信用户的安全边界或敏感配置解析边界（参见 [PY-SEC-001](./PY-SEC-001.md)）时，使用 `from exc` 反而会导致完整格式化异常链泄露底层原值，此时应显式使用 `from None` 抑制默认回溯链并在受控日志边界做好脱敏。规则强制的是**显式裁决**而非机械一刀切。

---

## 违规反例

源码位置：[`fixtures/violations/exception_chain.py`](../../fixtures/violations/exception_chain.py)（函数 `parse_order_payload_loses_cause`）。捕获 `JSONDecodeError` 和 `ValueError` 后直接抛出 `ReplenishmentParseError` 而未写 `from exc`，消费者检查 `err.__cause__` 得到 `None`。

<!-- sync-code: fixtures/violations/exception_chain.py#parse_order_payload_loses_cause -->
```python
def parse_order_payload_loses_cause(line_number: int, raw_json: str) -> tuple[str, int]:
    """Counterexample for PY-EXC-001: omits ``from exc`` when raising domain error.

    Reuses ``parse_strict_json_value`` so the JSON parsing contract matches the
    compliant parser, while omitting an explicit ``from`` clause leaves
    ``__cause__`` as ``None``.
    """
    try:
        payload: object = parse_strict_json_value(raw_json)
    except (json.JSONDecodeError, ValueError):
        raise ReplenishmentParseError(line_number, "invalid JSON payload")

    if not isinstance(payload, dict):
        raise ReplenishmentParseError(line_number, "payload must be a JSON object")

    try:
        sku = validate_sku(payload.get("sku"))
        boxes = validate_boxes(payload.get("boxes"))
    except ValueError:
        raise ReplenishmentParseError(line_number, "invalid replenishment fields")

    return sku, boxes
```

---

## 合规正例

源码位置：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（函数 `parse_order_payload_strict`）。复用与主补货单导入器一致的 `parse_strict_json_value`（拒绝重复键与非标准 `NaN`/`Infinity`），所有在 `except` 内转换出的领域异常均显式附带 `from exc`，既提供稳定的领域属性（`line_number`、`reason`），又完整保留原始 `__cause__`。

<!-- sync-code: examples/patterns/core_patterns.py#parse_order_payload_strict -->
```python
def parse_order_payload_strict(line_number: int, raw_json: str) -> tuple[str, int]:
    """Parse a strict JSON payload and raise a domain error preserving the original cause.

    Ref: PY-EXC-001. Reuses ``parse_strict_json_value`` (rejecting duplicate keys
    and non-standard constants such as ``NaN``/``Infinity``) and uses
    ``raise ... from exc`` whenever translating parsing or field validation
    failures into ``ReplenishmentParseError``.
    """
    try:
        payload: object = parse_strict_json_value(raw_json)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ReplenishmentParseError(line_number, "invalid JSON payload") from exc

    if not isinstance(payload, dict):
        raise ReplenishmentParseError(line_number, "payload must be a JSON object")

    try:
        sku = validate_sku(payload.get("sku"))
        boxes = validate_boxes(payload.get("boxes"))
    except ValueError as exc:
        raise ReplenishmentParseError(
            line_number,
            "invalid replenishment fields",
        ) from exc

    return sku, boxes
```

---

## 适用边界与例外

1. **非 `except` 分支主动抛出的业务校验异常**：如上例中 `if not isinstance(payload, dict): raise ReplenishmentParseError(...)` 并非在捕获底层异常时转换，自然无需 `from` 子句且 `__cause__` 应为 `None`。
2. **安全边界与敏感信息隔离（`from None`）**：当捕获的底层异常消息可能含明文口令、配置原值或内部敏感信息，且该异常将越过边界进入日志或外部展示时，应使用 `raise SafeDomainError(...) from None` 抑制默认回溯串联（同时不得把敏感原值拼进新异常消息；并牢记 `__context__` 在对象上仍可被反射读取，外部接口不得序列化异常对象内部字段，详见 [PY-SEC-001](./PY-SEC-001.md)）。
3. **无须更换异常类型时优先不包装**：如果在中间层只需补充行号或批号说明，优先调用 `exc.add_note(f"line={line_number}")`（Python 3.11+）后直接 `raise`，避免多层无意义套娃包装。

---

## 检查工具与覆盖边界

- 根仓库已启用 Ruff `B904`，覆盖范围为 `partial`。分别核对两个异常处理器中未写 from 的异常转换，排除普通业务分支。行为测试与人工评审仍须执行。
- **覆盖边界**：业务边界该保留 `from exc` 还是安全阻断 `from None`、领域异常错误属性是否准确无泄密，仍必须通过单元测试与 Code Review 验证。

---

## 对应自动化测试

- [`tests/test_rule_py_exc_001.py`](../../tests/test_rule_py_exc_001.py)：验证合法载荷正常通过、合规异常转换同时保留领域字段与 `__cause__`（`JSONDecodeError` / `ValueError`），以及省略 `from` 的反例丢失 `__cause__` 的对照行为。

---

## 权威来源

- [Python 3.15 Language Reference — The `raise` statement](https://docs.python.org/3.15/reference/simple_stmts.html#the-raise-statement)（`python-language-reference`，核验日期：`2026-12-16`）
- [PEP 409](https://peps.python.org/pep-0409/) 与替代其实现的 [PEP 415](https://peps.python.org/pep-0415/)（`pep`，均为 Final，Python 3.3，2026-12-18 核验）。
- [Ruff Rule B904 — raise-without-from-inside-except](https://docs.astral.sh/ruff/rules/raise-without-from-inside-except/)（`tool-docs`，核验日期：`2026-12-26`）
