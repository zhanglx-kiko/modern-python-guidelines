# PY-TYP-001 已知类型的调用应满足声明的参数契约

## 规则元数据

```toml
id = "PY-TYP-001"
title_zh = "已知类型的调用应满足声明的参数契约"
title_en = "Calls with Statically Known Types Must Satisfy Declared Parameter Contracts"
level = "mandatory"
level_zh = "强制"
chapter_number = 7
chapter_zh = "第7章 类型注解与公共接口"
chapter_en = "Chapter 7 · Type Annotations and Public Interfaces"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下受静态类型检查覆盖的业务函数、模块内部接口及库公共契约调用。"
applicability_en = "Applies across Python 3.11–3.15 to statically checked internal and public Python call sites with declared parameter annotations."
summary_en = "When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation."
verified_date = "2026-12-15"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "普通 CPython 运行时不会自动强制执行函数参数类型注解；仅写注解而不运行静态类型检查器不会拦截错误调用。",
  "进入 Any、未注解函数、动态反射（getattr/setattr）或反序列化边界（如 json.loads 返回 Any）后，mypy 无法保证运行期实际对象类型。",
  "静态类型 int 无法表达“严格正整数且拒绝 bool”等业务值域约束（在 Python 类型系统中 bool 仍是 int 的子类型）。",
  "arg-type 属于 mypy 默认启用的错误检查；独立的 no-untyped-def 配置探针仅用于确认 disallow_untyped_defs 生效，单一探针本身不能证明 strict 全部子选项已启用，需配合配置项与 stderr 核验。",
]
not_covered_en = [
  "Standard CPython runtime does not enforce parameter type annotations automatically.",
  "Static checking loses guarantees across Any, untyped functions, dynamic dispatch, and unvalidated external deserialization boundaries (such as json.loads).",
  "Static `int` annotations cannot express business value-domain invariants such as strictly positive non-bool integers.",
  "mypy `arg-type` is a default error check; the separate `no-untyped-def` probe confirms `disallow_untyped_defs` but does not by itself prove every flag implied by `strict = true`, which must also be verified via config and stderr checks.",
]

[[automation.tools]]
tool = "mypy"
codes = ["arg-type"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/wrong_argument.py"
diagnostic_symbol = "invoke_calculate_units_with_str"
diagnostic_location = "call"
diagnostic_callee = "calculate_units"
expected_count = 1
scope_note_zh = "arg-type 属于 mypy 默认错误检查能力；tools.check_diagnostics 直接读取本元数据，结合 pyproject.toml 关键严格配置核验与独立 no-untyped-def 配置探针共同验收。"
scope_note_en = "`arg-type` is enabled by default in mypy; tools.check_diagnostics reads this metadata directly alongside pyproject.toml strict-config verification and the separate `no-untyped-def` config probe."

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "calculate_units"
description_zh = "声明明确的整型参数与返回契约 `calculate_units(boxes: int) -> int`，仅在完成边界校验后接收整数调用。"
description_en = "Declares explicit `calculate_units(boxes: int) -> int` contract called with validated integers."

[[examples.violations]]
path = "fixtures/violations/wrong_argument.py"
symbol = "invoke_calculate_units_with_str"
description_zh = "将明确类型为 `str` 的 `raw_boxes = \"3\"` 传入 `calculate_units(boxes: int)`，静态检查触发 mypy `arg-type`，普通 CPython 运行则静默得到 `\"33\"`。"
description_en = "Passes statically typed `str` (`\"3\"`) to `calculate_units(boxes: int)`, triggering mypy `arg-type` while plain CPython silently evaluates `\"33\"`."

[[examples.violations]]
path = "fixtures/counterexamples/runtime_validation_gaps.py"
symbol = "parse_boxes_relying_on_annotation_only"
description_zh = "演示静态检查边界：`json.loads` 在 typeshed 中返回 `Any`，未做运行期校验直接标注 `boxes: int` 会绕过 mypy 并在运行期产生静默错误。"
description_en = "Illustrates the static-checking boundary: `json.loads` returns `Any` in typeshed, allowing malformed external inputs through mypy unless validated at runtime."

[[tests]]
path = "tests/test_rule_py_typ_001.py"
symbol = "test_compliant_calculate_units_accepts_int"
description_zh = "验证合规整数调用 `calculate_units` 返回正确件数。"

[[tests]]
path = "tests/test_rule_py_typ_001.py"
symbol = "test_violation_runtime_repeats_string_without_type_enforcement"
description_zh = "验证普通 CPython 运行违规调用时不会拦截 `str` 参数，且 `\"3\" * 2` 实际返回 `\"33\"`。"

[[tests]]
path = "tests/test_rule_py_typ_001.py"
symbol = "test_annotation_only_counterexample_fails_at_json_any_boundary"
description_zh = "验证外部 JSON 边界经由 `Any` 绕过静态类型检查时，运行期产生非预期结果。"

[[sources]]
title = "Python 3.11 Library Reference — typing (runtime does not enforce annotations)"
url = "https://docs.python.org/3.11/library/typing.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "官方标准库明确声明 Python 运行时不强制检查函数与变量类型注解。"

[[sources]]
title = "Python 3.15 Library Reference — typing"
url = "https://docs.python.org/3.15/library/typing.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "确认 Python 3.15 保持运行时不自动强制参数类型注解的语义。"

[[sources]]
title = "Python Typing Specification — Index & Meta"
url = "https://typing.python.org/en/latest/spec/index.html"
kind = "typing-spec"
verified_date = "2026-12-15"
note_zh = "当前 Python 静态类型系统的权威活规范，接替早期 PEP 484 的规范章节。"

[[sources]]
title = "PEP 484 — Type Hints"
url = "https://peps.python.org/pep-0484/"
kind = "pep"
verified_date = "2026-12-15"
note_zh = "状态 Final（Python 3.5 引入）；规范细节现由 Typing Specification 持续维护。"

[[sources]]
title = "mypy Documentation — Error codes enabled by default (arg-type)"
url = "https://mypy.readthedocs.io/en/stable/error_code_list.html"
kind = "tool-docs"
verified_date = "2026-12-15"
note_zh = "说明 arg-type 属于 mypy 默认启用的参数类型检查错误码。"

[[sources]]
title = "mypy Documentation — Error codes for optional checks (no-untyped-def)"
url = "https://mypy.readthedocs.io/en/stable/error_code_list2.html"
kind = "tool-docs"
verified_date = "2026-12-15"
note_zh = "说明 no-untyped-def 属于可选严格检查项（由 disallow_untyped_defs 或 strict 启用）。"
[agent]
priority = 1
trigger_terms = ["PY-TYP-001", "已知类型的调用应满足声明的参数契约", "第7章 类型注解与公共接口", "类型错误", "参数类型", "mypy", "类型契约", "arg-type", "调用签名", "类型对不上", "传参类型不对", "pyright 报错", "类型检查不过", "type error", "参数传错类型"]
preflight_zh = ["确认声明类型、调用方实际值和项目静态目标版本。", "识别 Any、运行时输入和类型收窄可能隐藏的边界。"]
required_evidence_zh = ["运行类型检查并以正常、非法和边界调用核对运行时结果。", "搜索所有调用方，确认参数契约和返回类型没有单侧漂移。"]
stop_conditions_zh = ["期望类型、调用方契约或版本语义不清时停止。", "只看 mypy 通过而未核对真实调用时不得宣称契约满足。"]
human_decision_zh = ["需要改变公共签名、泛型边界或兼容版本时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 当调用点实参类型在静态分析中已知时，调用必须满足被调函数声明的参数类型契约，并纳入静态类型检查（如 `mypy`）的正常门禁路径；**严禁**在合规业务代码中通过滥用 `Any`、无依据的 `cast(...)` 或无理由的 `# type: ignore` 掩盖参数类型不匹配。

同时，工程实现必须清晰区分三层职责：

1. **类型注解**是供静态检查器、IDE 与阅读者消费的类型信息；
2. **静态类型检查器（如 mypy）**负责在运行前拦截静态可判定的类型违约；
3. **运行期输入校验（见 [PY-VAL-001](./PY-VAL-001.md)）**负责在外部不可信数据进入内部强类型业务函数前验证结构、精确类型和业务值域。

---

## 设计理由

1. **CPython 运行时不强制检查类型注解**：Python 标准库 `typing` 文档（3.11 与 3.15）明确说明，普通 Python 运行时不会对函数参数或返回值注解做自动类型校验。
2. **动态运算符可能产生极具迷惑性的静默错误**：对于 `def calculate_units(boxes: int) -> int: return boxes * 2`，如果调用方误传入字符串 `"3"`，普通 CPython 甚至不会抛出 `TypeError`，而是执行字符串重复运算返回 `"33"`。如果该结果继续流入库存或报表链路，将造成严重的静默数据污染。
3. **静态检查需要严格配置才能真正发挥防线作用**：`arg-type` 属于 mypy 默认错误检查能力，但若允许大量未注解函数或随意使用 `Any`，类型系统会在边界处失明，导致 `arg-type` 无法触发。本仓库在 `pyproject.toml` 启用 `strict = true` 与 `warn_unreachable = true`，并通过配置项校验、stderr 配置错误检查及独立的 [`fixtures/violations/untyped_function.py`](../../fixtures/violations/untyped_function.py) 探针（确认 `no-untyped-def` 生效）共同核验配置真实有效。
4. **`int` 不等于全部业务约束**：即使实参静态类型为 `int`，`0`、`-5` 乃至 `bool`（在 Python 类型体系中 `bool` 是 `int` 的子类型）仍满足 `int` 契约，因此静态类型检查不能替代业务边界校验。

---

## 违规反例

### 反例 1：明确 `str` 实参传入声明为 `int` 的参数（mypy `arg-type` 可捕获）

源码位置：[`fixtures/violations/wrong_argument.py`](../../fixtures/violations/wrong_argument.py)（函数 `invoke_calculate_units_with_str`）。在普通 CPython 中运行该函数不会抛异常，而是返回 `"33"`；该违规调用仅用于教学和诊断验收，**不得**进入实际合规业务处理路径。

<!-- sync-code: fixtures/violations/wrong_argument.py#invoke_calculate_units_with_str -->
```python
def invoke_calculate_units_with_str() -> int:
    """Pass a known str into calculate_units(boxes: int) to trigger mypy arg-type."""
    raw_boxes: str = "3"
    return calculate_units(raw_boxes)
```

### 反例 2：外部反序列化 `Any` 边界绕过静态检查

源码位置：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py)（函数 `parse_boxes_relying_on_annotation_only`）。由于标准库 `json.loads` 在 typeshed 中返回 `Any`，下面代码可通过严格 mypy，但传入 `'{"boxes":"3"}'` 时在运行期静默返回 `"33"`。

<!-- sync-code: fixtures/counterexamples/runtime_validation_gaps.py#parse_boxes_relying_on_annotation_only -->
```python
def parse_boxes_relying_on_annotation_only(raw_json: str) -> int:
    """Counterexample 1 for PY-VAL-001: trusts json.loads output without validation.

    ``json.loads`` returns ``Any`` in typeshed, so mypy cannot reject external payloads
    such as ``{"boxes": "3"}`` or ``{"boxes": true}`` unless validated at runtime.
    """
    payload = json.loads(raw_json)
    boxes: int = payload["boxes"]
    return calculate_units(boxes)
```

---

## 合规正例

源码位置：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（函数 `calculate_units`）。外部 JSON 数据先绑定为 `object` 并经 `validate_boxes` 收窄为受控正整数后，再传入 `calculate_units`。

<!-- sync-code: examples/replenishment/importer.py#calculate_units -->
```python
def calculate_units(boxes: int) -> int:
    """Convert a validated box count into individual units (2 units per box).

    Ref: PY-TYP-001. Declares a typed internal contract; external inputs must pass
    runtime contract validation (PY-VAL-001) before reaching this function.
    """
    return boxes * UNITS_PER_BOX
```

---

## 适用边界与例外

1. **第三方无类型存根或动态插件边界**：当不得不与缺少类型存根的第三方库或动态协议交互时，应将不安全类型隔离在极窄的适配层边界内，尽快将结果收窄为 `object` 并按 [PY-VAL-001](./PY-VAL-001.md) 显式校验，而不是将 `Any` 扩散到核心业务层。
2. **有意测试运行期边界的专用夹具**：像 `fixtures/violations/wrong_argument.py` 这类刻意构造的诊断验收夹具必须放置在专门的验证路径中，与正常业务源码的静态检查路径分离，严禁在业务代码中通过 `# type: ignore` 放行。
3. **精确注释例外要求**：若因检查器已知缺陷确需在某一行使用 `# type: ignore[具体错误码]`，必须同时标明具体错误码、原因说明和复审条件，禁止无错误码的裸 `# type: ignore`。

---

## 检查工具与覆盖边界

- **工具映射**：mypy `arg-type`（mypy 默认启用的错误检查能力；项目在 `pyproject.toml` 同时配置 `python_version = "3.11"`、`strict = true`、`show_error_codes = true`、`warn_unreachable = true`）。
- **配置生效核验边界**：
  - `fixtures/violations/wrong_argument.py` 验收业务规则 `PY-TYP-001` 的 `arg-type` 诊断；
  - 独立的纯配置探针 `fixtures/violations/untyped_function.py` 验收 `no-untyped-def`（用于确认 `disallow_untyped_defs` 生效，不属于独立手册规则）；
  - 单一 `no-untyped-def` 探针**不能**单独证明 `strict = true` 蕴含的所有检查项全部生效，因此验收工具同时校验 `pyproject.toml` 关键字段、无互斥覆写以及 mypy `stderr` 配置错误（如拼错 `warn_unreachable` 时拒绝虚假通过）。
- **覆盖程度**：`partial`（局部自动覆盖），须与运行期校验和行为测试配合。
- **工具已知边界**：
  1. 无法替代运行期输入校验（尤其是经过 `json.loads`、环境变量、命令行参数、网络/文件 I/O 进入的数据）；
  2. 无法识别 `int` 值域内的业务非法值（如 `0`、负数或作为 `int` 子类的 `bool`）；
  3. 仅在静态目标版本（本仓库为 `3.11`）配置与实际源码检查路径完整执行时才具备约束力。

---

## 对应自动化测试

- [`tests/test_rule_py_typ_001.py`](../../tests/test_rule_py_typ_001.py)：验证合规整数调用、`wrong_argument.py` 在普通 CPython 运行期实际返回 `"33"` 的行为，以及 `json.loads` `Any` 边界反例。
- [`tools/check_diagnostics.py`](../../tools/check_diagnostics.py)：按本规则元数据驱动真实 mypy 子进程对全量 `fixtures/` 执行逐行 JSON 诊断验收，同时运行独立的 `no-untyped-def` 配置探针并核验配置与 stderr。

---

## 权威来源

- [Python 3.11 Library Reference — typing](https://docs.python.org/3.11/library/typing.html)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- [Python 3.15 Library Reference — typing](https://docs.python.org/3.15/library/typing.html)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- [Python Typing Specification](https://typing.python.org/en/latest/spec/index.html)（`typing-spec`，核验日期：`2026-12-15`）
- [PEP 484 — Type Hints](https://peps.python.org/pep-0484/)（`pep`，状态：`Final`，核验日期：`2026-12-15`）
- [mypy Documentation — Error codes enabled by default](https://mypy.readthedocs.io/en/stable/error_code_list.html)（`tool-docs`，核验日期：`2026-12-15`）
- [mypy Documentation — Error codes for optional checks](https://mypy.readthedocs.io/en/stable/error_code_list2.html)（`tool-docs`，核验日期：`2026-12-15`）
