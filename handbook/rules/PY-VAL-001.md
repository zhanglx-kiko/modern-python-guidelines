# PY-VAL-001 外部输入进入业务逻辑前必须按契约校验

## 规则元数据

```toml
id = "PY-VAL-001"
title_zh = "外部输入进入业务逻辑前必须按契约校验"
title_en = "Validate External Inputs Against Explicit Contracts Before Business Logic"
level = "mandatory"
level_zh = "强制"
chapter_number = 8
chapter_zh = "第8章 类型收窄与输入校验"
chapter_en = "Chapter 8 · Type Narrowing and Input Validation"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有接收文件、JSON、网络请求、环境变量或命令行等外部不可信数据的系统入口与解析边界。"
applicability_en = "Applies across Python 3.11–3.15 at every ingestion boundary receiving untrusted external data (files, JSON, network payloads, CLI, or environment inputs)."
summary_en = "Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone."
verified_date = "2026-12-15"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断业务输入契约（如正整数上下界、是否允许布尔值、非空有效 Unicode 字符串要求、非标准 JSON 数值或重复键策略）。",
  "仅依赖 `isinstance(value, int) and value > 0` 的代码可通过 Ruff 与严格 mypy 检查，却会在运行期静默接受 `True`。",
  "经 `json.loads` 等返回 `Any` 的入口读取字段并直接标注类型，可通过严格 mypy 检查却无法拦截非法外部输入。",
]
not_covered_en = [
  "Neither Ruff nor mypy can verify domain input contracts such as strict positive integer bounds, boolean rejection, surrogate-free SKU rules, or protocol-specific JSON policies.",
  "Code using `isinstance(value, int) and value > 0` passes both Ruff and strict mypy while silently accepting `True` at runtime.",
  "Annotating values read from `json.loads` (`Any`) passes strict mypy without preventing invalid runtime payloads.",
]

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "validate_sku"
description_zh = "按补货单契约显式校验非空、非纯空白且不含孤立 Unicode 代理项的字符串 SKU。"
description_en = "Explicitly validates non-empty, non-blank, surrogate-free Unicode string SKUs."

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "validate_boxes"
description_zh = "按补货单契约显式校验严格内置正整数（`type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD`），拒绝布尔值、零、负数、超上限整数、字符串、浮点数与 None。"
description_en = "Explicitly validates strict built-in positive integer boxes (`type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD`), rejecting bools, zero, negatives, out-of-range integers, strings, floats, and None."

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "parse_replenishment_line"
sync_in_doc = false
description_zh = "将 `json.loads` 结果先收窄为 `object`，隔离解析异常（畸形 JSON、非标准数值常量、重复键、整数转换位数限制及解释器递归深度限制触发的 RecursionError），在解析成功时按前向兼容忽略未知额外字段并逐字段校验构造强类型内部记录。"
description_en = "Binds `json.loads` output to `object`, isolates parse-boundary failures (malformed syntax, NaN/Infinity, duplicate keys, int-digit limit, and parser RecursionError on deep nesting without claiming a uniform cross-interpreter depth cap), ignores unknown extra fields when parsed cleanly, and validates required fields before constructing a typed record."

[[examples.violations]]
path = "fixtures/counterexamples/runtime_validation_gaps.py"
symbol = "parse_boxes_relying_on_annotation_only"
description_zh = "反例 1：完全依赖类型注解接收外部 JSON 值，未校验即进入乘法计算，导致字符串 `\"3\"` 返回 `\"33\"`、`true` 返回 `2`。"
description_en = "Counterexample 1: trusts type annotations on external JSON payloads without validation, returning `\"33\"` for `\"3\"` and `2` for `true`."

[[examples.violations]]
path = "fixtures/counterexamples/runtime_validation_gaps.py"
symbol = "parse_boxes_isinstance_int_only"
description_zh = "反例 2：仅判断 `isinstance(value, int)` 与 `value > 0`，因 `bool` 是 `int` 的子类而静默接受 `True`。"
description_en = "Counterexample 2: checks only `isinstance(value, int)` and `value > 0`, silently accepting `True` because `bool` subclasses `int`."

[[tests]]
path = "tests/test_rule_py_val_001.py"
symbol = "test_validate_boxes_accepts_positive_integers_including_boundary_one"
description_zh = "验证合规校验接受边界值 1、常规正整数与样板上限值。"

[[tests]]
path = "tests/test_rule_py_val_001.py"
symbol = "test_validate_boxes_rejects_booleans_zero_negatives_strings_floats_and_none"
description_zh = "验证合规校验拒绝 True、False、0、负数、超上限整数、字符串、浮点数与 None。"

[[tests]]
path = "tests/test_rule_py_val_001.py"
symbol = "test_validate_sku_accepts_non_empty_and_rejects_invalid_values"
description_zh = "验证合规 SKU 校验接受中文与合法扩展 Unicode 字符，并拒绝空串、空白串、孤立代理项与非字符串对象。"

[[tests]]
path = "tests/test_rule_py_val_001.py"
symbol = "test_counterexample_isinstance_int_silently_accepts_true"
description_zh = "对比验证仅用 isinstance(value, int) 的反例会错误接受 True，而合规实现稳定拒绝。"

[[tests]]
path = "tests/test_rule_py_val_001.py"
symbol = "test_counterexample_annotation_only_silently_accepts_str_and_bool"
description_zh = "对比验证仅依赖类型注解的反例会错误接受字符串和布尔值，而合规实现稳定拒绝。"

[[tests]]
path = "tests/test_replenishment_importer.py"
symbol = "test_import_mixed_jsonl_matches_expected_records_and_errors"
description_zh = "在真实补货单 JSON Lines 混合样板中验证行号、错误代码与成功件数。"

[[sources]]
title = "Python 3.11 Standard Library — Built-in Functions (`bool` subclasses `int`)"
url = "https://docs.python.org/3.11/library/functions.html#bool"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "Python 3.11 官方文档明确声明 bool 是 int 的子类（核验页面锚点有效）。"

[[sources]]
title = "Python 3.11 Standard Library — Numeric Types (`int`, `float`, `complex`) & Integer String Conversion Limit"
url = "https://docs.python.org/3.11/library/stdtypes.html#numeric-types-int-float-complex"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "说明 Python 数值层次中布尔值是整数的子类型；另见同页 #integer-string-conversion-length-limitation。"

[[sources]]
title = "Python 3.15 Standard Library — Built-in Types (`Boolean Type - bool`)"
url = "https://docs.python.org/3.15/builtins/stdtypes.html#boolean-type-bool"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "确认 Python 3.15 维持 bool 继承自 int 的对象模型语义。"

[[sources]]
title = "Python 3.15 Library Reference — typing (runtime does not enforce annotations)"
url = "https://docs.python.org/3.15/library/typing.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "确认运行期不会自动基于类型注解执行外部数据校验。"

[[sources]]
title = "Python 3.15 Standard Library — json (parse_constant, object_pairs_hook, allow_nan)"
url = "https://docs.python.org/3.15/library/json.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-15"
note_zh = "提供 JSON 解析与序列化技术依据（默认接受 NaN/Infinity、重复键覆写等需按业务契约显式收紧）。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Replenishment Importer Input Contract"
ref = "examples/replenishment/importer.py"
kind = "lingxiao-decision"
verified_date = "2026-12-15"
note_zh = "凌霄版补货单样板自主契约：sku 为非空有效无代理项 Unicode 字符串，boxes 为 1..1_000_000 的严格内置整数，拒绝布尔值/字符串数字/浮点数/非标准 JSON 常量/重复键；不额外规定跨解释器统一 JSON 深度上限，触发解释器 RecursionError 时记录级隔离为 invalid_json，解析成功且必填字段合规时未知额外字段按前向兼容忽略。"
[agent]
priority = 1
trigger_terms = ["第8章 类型收窄与输入校验", "PY-VAL-001", "外部输入进入业务逻辑前必须按契约校验", "输入校验", "非法输入", "JSON 校验", "字段范围", "未知字段", "边界校验", "外部载荷", "校验请求参数", "validate input", "入参校验", "外部数据校验"]
preflight_zh = ["写出输入字段、类型、范围、编码、重复项和未知字段策略。", "为每类非法输入指定拒绝码、记录去向和是否继续处理。"]
required_evidence_zh = ["运行隔离验证，从真实入口覆盖正常、缺失、错类型、越界、重复、未知字段和恶意输入。", "独立核对拒绝结果、持久化副作用、审计记录和部分成功状态。"]
stop_conditions_zh = ["验证权威、错误归属或非法输入处置不清时停止。", "只测 happy path 或只凭异常存在而未核对副作用时不得宣称通过。"]
human_decision_zh = ["需要改变输入合同、拒绝码、部分成功或数据保留策略时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 所有来自外部边界（文件、JSON/YAML/CSV、HTTP/RPC 报文、消息队列、环境变量或命令行）的数据，在进入内部业务逻辑之前，**必须**依据明确约定的数据契约完成结构、类型与业务值域的显式运行期校验，并将通过校验的结果转换为清晰的内部强类型对象后再向下游传递。

以本手册配套的补货单逐行导入契约（凌霄版样板工程决策）为例：

- `sku`：必填，非空、非纯空白且不含孤立 Unicode 代理项（`U+D800..U+DFFF`）的合法 Unicode 字符串（支持中文及合法扩展 Unicode 字符）；
- `boxes`：必填，严格内置正整数，且落在样板业务上限范围内（`1 <= boxes <= 1_000_000`），明确拒绝缺失字段、`None`、`True`、`False`、字符串 `"3"`、浮点数 `3.0`、`0`、负整数、超上限整数及其他不符合契约的对象；
- JSON 解析边界同时拒绝非标准数值常量（`NaN`、`Infinity`、`-Infinity`）、同一对象内重复键及超出解释器安全位数限制的整数；本样板不额外规定跨解释器统一的固定 JSON 嵌套深度上限——当某解释器解析器因递归深度限制抛出 `RecursionError`（例如在 CPython 3.11 解析 2500 层嵌套数组时），单条记录会被隔离为 `invalid_json` 且不影响后续合法记录；当解析器成功解析（例如 CPython 3.14 / 3.15）且对象必填业务字段（`sku`、`boxes`）合规时，未知额外字段按前向兼容约定忽略；
- 校验失败时必须返回可观察、稳定的错误结果或明确异常，**严禁**执行未经契约授权的静默类型转换（例如擅自把 `"3"`、`3.0` 或 `True` 静默转为 `int`），也**严禁**以削弱 CPython 整数位数保护或全局递归上限来回避异常输入。

---

## 设计理由

1. **Python 语言事实：`bool` 是 `int` 的子类**：根据 Python 官方文档（3.11 `functions.html#bool`、`stdtypes.html#numeric-types-int-float-complex` 及 3.15 `stdtypes.html#boolean-type-bool`），`bool` 继承自 `int`，因此 `isinstance(True, int)` 为 `True`，且 `True == 1`、`True > 0` 为 `True`、`False == 0`。如果校验代码仅写 `isinstance(value, int) and value > 0`，外部 JSON 中的 `{"sku": "B002", "boxes": true}` 会被静默当作 `1` 箱放行并算出 `2` 件货。
2. **输入解析、业务计算与输出编码全链路契约**：即使某条输入通过了 `json.loads`，若整数逼近 CPython 整数十进制转换限制（默认 4300 位），乘二后可能在 `json.dumps` 序列化阶段抛出 `ValueError`；若字符串包含 JSON 转义生成的孤立 Unicode 代理项（如 `\ud800`），可能在 UTF-8 编码输出阶段触发 `UnicodeEncodeError`。因此在入口校验阶段同时确保输入合法、计算不越界、结果可安全序列化与编码。
3. **静态类型注解不提供运行期防线**：在 `json.loads` 等反序列化入口，外部数据在运行期可以是任意 JSON 类型；仅在变量上写 `boxes: int` 既不会在运行期校验，也会因为 `json.loads` 返回 `Any` 而逃过严格 mypy。
4. **未经授权的静默转换会掩盖上游缺陷**：把 `"3"`、`3.0` 或 `true` 悄悄转换成 `3` 或 `1`，会让调用方误以为协议已被正确实现，最终在出现 `"3.5"`、`"03"` 或布尔错传时酿成更隐蔽的账实不符。

---

## 违规反例

### 反例 1：完全依赖类型注解接收外部 JSON 值

源码位置：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py)（函数 `parse_boxes_relying_on_annotation_only`）。对 `'{"sku":"D004","boxes":"3"}'` 返回 `"33"`，对 `'{"sku":"B002","boxes":true}'` 返回 `2`。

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

### 反例 2：仅用 `isinstance(value, int)` 与 `value > 0`，误把 `True` 当作合法正整数

源码位置：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py)（函数 `parse_boxes_isinstance_int_only`）。由于 `bool` 是 `int` 的子类，`parse_boxes_isinstance_int_only(True)` 静默通过并返回 `2`。

<!-- sync-code: fixtures/counterexamples/runtime_validation_gaps.py#parse_boxes_isinstance_int_only -->
```python
def parse_boxes_isinstance_int_only(value: object) -> int:
    """Counterexample 2 for PY-VAL-001: isinstance(True, int) evaluates to True.

    In Python ``bool`` is a subclass of ``int``, so ``isinstance(True, int)`` and
    ``True > 0`` both hold and silently accept booleans as positive box counts.
    """
    if not isinstance(value, int) or value <= 0:
        raise ValueError("boxes must be a positive integer")
    return calculate_units(value)
```

---

## 合规正例

源码位置：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（函数 `validate_sku`、`validate_boxes` 及完整入口 `parse_replenishment_line`）。先在 `json.loads` 边界精确隔离异常并将结果收窄为 `object`，逐字段验证契约后再构造 `ReplenishmentRecord` 并调用 `calculate_units`。

<!-- sync-code: examples/replenishment/importer.py#validate_sku -->
```python
def validate_sku(value: object) -> str:
    """Validate that an external SKU is a non-empty, UTF-8 encodable string.

    Ref: PY-VAL-001. Rejects non-strings, empty or whitespace-only strings, and
    strings containing lone Unicode surrogate code points (U+D800..U+DFFF).
    Valid Unicode characters (including Chinese and astral-plane characters) pass.
    """
    if (
        isinstance(value, str)
        and value.strip() != ""
        and not _contains_unicode_surrogate(value)
    ):
        return value
    raise ValueError("sku must be a non-empty valid Unicode string without surrogates")
```

<!-- sync-code: examples/replenishment/importer.py#validate_boxes -->
```python
def validate_boxes(value: object) -> int:
    """Validate that an external box count is a strict built-in positive integer.

    Ref: PY-VAL-001. Because ``bool`` is a subclass of ``int`` in Python,
    ``isinstance(True, int)`` is ``True``; this contract uses ``type(value) is int``
    specifically for the JSON integer boundary, enforces ``1 <= value <= 1_000_000``,
    and rejects booleans, strings, floats, zero, negatives, and out-of-range values.
    """
    if type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD:
        return value
    raise ValueError(
        f"boxes must be a strict built-in int between 1 and {MAX_BOXES_PER_RECORD} "
        "(bool is not accepted)"
    )
```

---

## 适用边界与例外

1. **不要把 `type(value) is int` 推广为所有 Python 代码的通用类型检查写法**：在 Python 面向对象与鸭子类型设计中，`isinstance(...)` 与 `collections.abc` 协议通常是更合理的多态判断方式。`type(value) is int` 在此处属于针对 JSON 严格内置整数边界的**专项工程写法**，用于明确排除 `bool` 以及非内置整数子类；在其他确实需要兼容合法 `int` 子类（如 `IntEnum`）的场景中，可采用 `isinstance(value, int) and not isinstance(value, bool)` 或按协议白名单显式判定。
2. **不要将样板业务上限 `MAX_BOXES_PER_RECORD = 1_000_000` 或解释器递归深度差异推广为通用 Python 规则**：`MAX_BOXES_PER_RECORD` 是本补货单样板结合业务规模与 JSON 序列化安全选定的具体业务边界；不同 CPython 版本（如 3.11 与 3.14/3.15）对超深嵌套 JSON 是否触发 `RecursionError` 存在实现差异，不应把该差异包装成跨版本统一的 Python 语言固定深度行为。若业务协议确需跨版本强制统一嵌套深度上限，应在独立前置解析层显式实现，而非依赖修改 `sys.setrecursionlimit`。
3. **协议明确允许字符串数字或显式转换时**：例如 HTTP 查询参数、CSV 文本列或环境变量天然以字符串传递。若接口契约**明确规定**接受十进制数字字符串，应编写专门的显式解析器（明确处理前后空白、正负号、前导零、科学计数法与格式错误），不得用粗放的隐式转换或吞错替代。
4. **内部已验证对象无需在每层重复防御性重检**：将校验集中在入口适配或领域边界，一旦转换为不可变强类型对象（如 `ReplenishmentRecord`），内部纯业务函数即可信任其契约。

---

## 检查工具与覆盖边界

- **工具映射**：无完整自动化静态检查器替代（`coverage = "manual"`，`requires_human_review = true`）。
- **明确边界**：**不得宣称 Ruff 或 mypy 能够完整判断此业务契约**。本仓库的 `fixtures/counterexamples/runtime_validation_gaps.py` 通过真实 Ruff 与严格 mypy 验收为零诊断，直接证明静态检查无法代替运行期契约测试与人工评审。
- **推荐做法**：结合显式边界校验函数、覆盖正反边界与异常输入的自动化单元测试以及针对外部数据入口的 Code Review。

---

## 对应自动化测试

- [`tests/test_rule_py_val_001.py`](../../tests/test_rule_py_val_001.py)：覆盖合法正整数、边界值 `1`、上限边界、`True`/`False`、`0`、负数、超上限整数、字符串、浮点数、`None`、非法与合法 Unicode SKU，以及合规实现与两个反例的行为差异。
- [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py)：覆盖 `examples/data/mixed.jsonl`、超出整数转换位数限制、计算后超界、孤立代理项、顶层与未知字段内超深嵌套 JSON（含解析成功与 `RecursionError` 隔离两条路径）、非标准 JSON 常量、重复键、额外字段、非法 UTF-8、空文件、空行、缺失字段、跨次导入隔离及 CLI 退出码。

---

## 权威来源

- [Python 3.11 Standard Library — Built-in Functions (`bool`)](https://docs.python.org/3.11/library/functions.html#bool)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- [Python 3.11 Standard Library — Numeric Types (`int`, `float`, `complex`)](https://docs.python.org/3.11/library/stdtypes.html#numeric-types-int-float-complex)（`python-stdlib-docs`，核验日期：`2026-12-15`；同页含 [Integer string conversion length limitation](https://docs.python.org/3.11/library/stdtypes.html#integer-string-conversion-length-limitation)）
- [Python 3.15 Standard Library — Built-in Types (`Boolean Type - bool`)](https://docs.python.org/3.15/builtins/stdtypes.html#boolean-type-bool)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- [Python 3.15 Library Reference — typing](https://docs.python.org/3.15/library/typing.html)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- [Python 3.15 Standard Library — json](https://docs.python.org/3.15/library/json.html)（`python-stdlib-docs`，核验日期：`2026-12-15`）
- 凌霄版补货单输入契约工程决策：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（`lingxiao-decision`，核验日期：`2026-12-15`）
