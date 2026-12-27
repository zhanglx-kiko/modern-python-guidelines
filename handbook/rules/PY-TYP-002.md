# PY-TYP-002 未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散

## 规则元数据

```toml
id = "PY-TYP-002"
title_zh = "未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散"
title_en = "Annotate Unknown External Payloads as `object` and Narrow Explicitly Instead of Spreading `Any`"
level = "recommended"
level_zh = "推荐"
chapter_number = 7
chapter_zh = "第7章 类型注解与公共接口"
chapter_en = "Chapter 7 · Type Annotations and Public Interfaces"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下解析 JSON、环境变量、配置文件或异质外部字典边界的类型签名设计。"
applicability_en = "Applies across Python 3.11–3.15 to boundary functions handling JSON, configuration, or heterogeneous external payloads."
summary_en = "Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "mypy `strict = true` 允许显式写出的 `Any` 类型声明（以及标准库 `json.loads` 返回的 `Any`）继续向业务函数传递，除非开发者主动收窄或绑定为 `object`。",
  "即使函数参数标注了 `object`，运行期收窄逻辑是否准确排除了 `bool`（`isinstance(True, int)` 为 `True`）仍需行为测试验证。",
]
not_covered_en = [
  "mypy `strict = true` still allows explicit `Any` annotations and `Any` returned from `json.loads` to flow into business code unless explicitly bound to `object`.",
  "Behavioral tests remain necessary to verify narrowing logic correctly excludes subtleties like `bool` subclasses of `int`.",
]

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "extract_positive_box_count"
description_zh = "入参声明为 `object`，依次显式收窄为 `Mapping` 并用 `type(raw_boxes) is int` 排除布尔值与非整数。"
description_en = "Accepts `object`, narrows explicitly to `Mapping`, and validates `type(raw_boxes) is int` to exclude booleans and strings."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "extract_boxes_skipping_bool_check"
description_zh = "收窄不严谨：仅做 `isinstance(raw, int)` 未排除 `bool`，返回布尔值 `True`，仅用 == 1 会漏检。"
description_en = "Incomplete narrowing via `isinstance(raw, int)` returns the boolean `True`, which compares equal to 1."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings"
description_zh = "验证 `object` 显式收窄拒绝非映射、布尔、字符串与零值，对比宽松收窄放行 `True` 的行为。"

[[sources]]
title = "Python Typing Specification — Special Types (`Any` vs `object`)"
url = "https://typing.python.org/en/latest/spec/special-types.html#any"
kind = "typing-spec"
verified_date = "2026-12-16"
note_zh = "官方 Typing Specification 阐明 `Any` 同时兼容所有类型（关闭静态检查），而 `object` 是要求收窄后才能消费的顶层类型。"

[[sources]]
title = "mypy Documentation — Dynamically typed code (`Any` vs `object`)"
url = "https://mypy.readthedocs.io/en/stable/dynamic_typing.html"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "说明优先使用 `object` 替代 `Any` 以保留静态类型检查保护。"
[agent]
priority = 2
trigger_terms = ["第7章 类型注解与公共接口", "PY-TYP-002", "未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散", "外部载荷类型", "object 收窄", "Any 扩散", "TypedDict 校验", "运行时类型校验", "cast", "到处都是 Any", "Any 满天飞", "外部数据没类型", "isinstance 收窄", "类型收窄", "未知结构数据"]
preflight_zh = ["标记外部不可信载荷进入核心逻辑的第一处边界。", "定义结构校验、字段收窄、未知字段和错误去向。"]
required_evidence_zh = ["用缺字段、错类型、未知字段和嵌套异常载荷核对显式收窄。", "验证核心函数不存在 Any 扩散，并检查类型检查与运行时断言互相一致。"]
stop_conditions_zh = ["载荷 schema、权威校验层或未知字段策略不清时停止。", "只靠 cast、Any 或宽泛 ignore 时不得宣称类型安全。"]
human_decision_zh = ["需要改变外部 schema、兼容字段或错误响应时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 当函数接收来自外部反序列化（如 `json.loads`）或结构未定的异质载荷时，应优先将变量或入参标注为 `object`（或 `Mapping[str, object]`）而非 `Any`，在入口处通过显式类型收窄与值校验转换为内部强类型对象后再进入核心业务，避免用 `Any`、`cast(...)` 或裸 `# type: ignore` 绕过静态检查。

---

## 设计理由

1. **`Any` 具有传染性盲区**：根据 Python Typing Specification，`Any` 是静态类型检查的“关闭开关”，一旦某个核心变量变成 `Any`，后续对它的属性访问、索引和传参都不会被 mypy/Pyright 拦住。
2. **`object` 倒逼显式边界校验**：把 `payload: object = json.loads(...)` 写进边界函数后，类型检查器会强制要求先经过 `isinstance` / `type(...) is int` 等收窄步骤才能把结果传给内部强类型函数（与 [PY-TYP-001](./PY-TYP-001.md) 和 [PY-VAL-001](./PY-VAL-001.md) 形成闭环）。
3. **为何定为【推荐】**：在对接无类型存量第三方库、编写极少数底层反射/泛型桥接器时，受控的局部 `Any` 仍有合理用途，关键是将其封锁在最外层适配边界，不让它渗透到领域核心。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `extract_boxes_skipping_bool_check`；另见 [`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py) 中的 `Any` 逃逸示例）。即使写了类型检查，若收窄逻辑不够严格（例如未排除 `bool`），仍会向业务层泄露非法值：

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#extract_boxes_skipping_bool_check -->
```python
def extract_boxes_skipping_bool_check(payload: Mapping[str, object]) -> int:
    """Counterexample for PY-TYP-002: loose check accepts ``bool`` as ``int``."""
    raw = payload.get("boxes")
    if isinstance(raw, int) and raw > 0:
        return raw
    raise ValueError("invalid boxes")
```

---

## 合规正例

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `extract_positive_box_count`）。入参声明为 `object`，显式收窄容器与精确内置整数类型。

<!-- sync-code: examples/patterns/api_and_modules.py#extract_positive_box_count -->
```python
def extract_positive_box_count(payload: object) -> int:
    """Narrow an unknown ``object`` payload explicitly instead of letting ``Any`` leak.

    Ref: PY-TYP-002. Accepting ``object`` forces explicit runtime narrowing of
    container shape and value type (rejecting ``bool`` as well as strings/floats)
    before handing a strict ``int`` to internal business logic.
    """
    if not isinstance(payload, Mapping):
        raise ValueError("payload must be a mapping")
    raw_boxes: object = payload.get("boxes")
    if type(raw_boxes) is not int or raw_boxes < 1:
        raise ValueError("boxes must be a strict positive int")
    return raw_boxes
```

---

## 适用边界与例外

1. **受控第三方无类型库适配层**：调用缺少类型存根（stub）的第三方动态库时，可在最小适配器内使用受控动态转换并第一时间校验转换为内部强类型模型。
2. **通用泛型透传**：需要保持输入输出类型关系时，应使用 `TypeVar` / `ParamSpec`（Python 3.12+ 专用项目可用 PEP 695 泛型语法），而不是退化成 `Any`。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。mypy 的 `warn_return_any`、`disallow_any_generics`（在 `strict = true` 中开启）可提供辅助约束，但无法阻止显式写入的 `Any` 参数，也无法替代收窄边界的行为测试。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings`）：验证 `object` 显式收窄拒绝非映射、`bool`、字符串与非正整数。

---

## 权威来源

- [Python Typing Specification — Any](https://typing.python.org/en/latest/spec/special-types.html#any)（`typing-spec`，核验日期：`2026-12-16`）
- [mypy Documentation — Dynamically typed code](https://mypy.readthedocs.io/en/stable/dynamic_typing.html)（`tool-docs`，核验日期：`2026-12-16`）
