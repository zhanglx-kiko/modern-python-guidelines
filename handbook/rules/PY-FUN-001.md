# PY-FUN-001 避免默认参数导致意外共享可变状态

## 规则元数据

```toml
id = "PY-FUN-001"
title_zh = "避免默认参数导致意外共享可变状态"
title_en = "Avoid Accidental Shared Mutable State via Default Parameter Values"
level = "mandatory"
level_zh = "强制"
chapter_number = 5
chapter_zh = "第5章 函数、参数与调用语义"
chapter_en = "Chapter 5 · Functions, Parameters, and Call Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用语义下所有需要独立可变容器（list、dict、set 或自定义可变对象）的函数与方法参数。"
applicability_en = "Applies across Python 3.11–3.15 to functions and methods whose omitted parameters should yield independent mutable containers."
summary_en = "For independent state on omission, allocate on an explicit `is None` check. In-place APIs must preserve the identity of supplied empty and nonempty containers. Avoid `items or []`. Make intentional sharing explicit and review ownership, concurrency and cleanup."
verified_date = "2026-12-18"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "Ruff B006 会忽略声明为不可变类型注解的参数（例如 Sequence[int] = []），实际运行仍可能共享对象。",
  "通过模块级可变变量赋值作为默认参数（例如 DEFAULT = []; def f(x=DEFAULT): ...）超出 B006 字面量检测范围。",
  "Ruff B006 不会检测合规签名下错误使用 `items or []` 替代 `items is None` 所导致的空列表身份丢失缺陷。",
  "Ruff 对 B006 提供的自动修复标记为 unsafe，默认不应盲目自动启用，以免破坏有意缓存或特殊对象语义。",
]
not_covered_en = [
  "Ruff B006 ignores parameters annotated with immutable types (for example, Sequence[int] = []).",
  "Mutable defaults bound via module-level variables rather than inline literals are outside B006.",
  "Ruff B006 does not catch `items or []` logic bugs that break caller-supplied empty list identity.",
  "Ruff marks the B006 autofix as unsafe and it must not be blindly enabled for intentional caching patterns.",
]

[[automation.tools]]
tool = "ruff"
codes = ["B006"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/mutable_default.py"
diagnostic_symbol = "collect_boxes_violation"
diagnostic_location = "default_value"
expected_count = 1
scope_note_zh = "pyproject.toml 已显式启用 B006；tools.check_diagnostics 直接读取本元数据，在全量扫描 fixtures 时核验 mutable_default.py 精确命中 1 条 B006。"
scope_note_en = "Enabled in pyproject.toml under [tool.ruff.lint] select; tools.check_diagnostics reads this metadata directly and verifies exactly 1 B006 finding on mutable_default.py during full-fixtures scanning."

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "collect_box_quantities"
description_zh = "使用 `list[int] | None = None` 与显式 `if items is None` 创建独立列表，同时保留显式传入空列表与非空列表的对象身份。"
description_en = "Defaults to None with an explicit `is None` check, creating per-call lists while preserving identity for caller-supplied empty and non-empty lists."

[[examples.violations]]
path = "fixtures/violations/mutable_default.py"
symbol = "collect_boxes_violation"
description_zh = "在函数定义中使用可变默认参数 `items: list[int] = []`，导致连续省略参数的调用共享并互相污染同一列表。"
description_en = "Uses mutable default `items: list[int] = []`, causing omitted-argument calls to share and mutate the same list object."

[[examples.violations]]
path = "fixtures/counterexamples/runtime_validation_gaps.py"
symbol = "collect_boxes_truthy_fallback"
description_zh = "虽然参数默认值为 None 从而绕过 Ruff B006，但使用 `items or []` 会把调用方显式传入的空列表 `[]` 误判为假值并丢弃原对象身份。"
description_en = "Bypasses Ruff B006 by defaulting to None, yet `items or []` treats an explicit empty list as falsy and breaks caller list identity."

[[tests]]
path = "tests/test_rule_py_fun_001.py"
symbol = "test_violation_shares_default_list_identity_and_mutates_previous_result"
description_zh = "证明违规函数连续省略参数调用返回同一对象身份，且第二次调用篡改第一次返回列表内容。"

[[tests]]
path = "tests/test_rule_py_fun_001.py"
symbol = "test_compliant_omitted_calls_return_independent_lists"
description_zh = "证明合规实现连续省略参数调用返回独立列表对象与独立内容。"

[[tests]]
path = "tests/test_rule_py_fun_001.py"
symbol = "test_compliant_explicit_empty_list_preserves_identity"
description_zh = "证明合规实现显式传入空列表时保留原对象身份并在原地追加。"

[[tests]]
path = "tests/test_rule_py_fun_001.py"
symbol = "test_compliant_explicit_non_empty_list_mutates_in_place"
description_zh = "证明合规实现显式传入非空列表时按约定原地追加。"

[[tests]]
path = "tests/test_rule_py_fun_001.py"
symbol = "test_truthy_fallback_counterexample_breaks_empty_list_identity"
description_zh = "证明 `items or []` 反例在显式传入空列表时丢失对象身份。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/replenishment/importer.py"
kind = "lingxiao-decision"
verified_date = "2026-12-18"
note_zh = "原地追加保留显式传入的对象身份。"

[[sources]]
title = "Python 3.11 Language Reference — Function definitions (default parameter evaluation)"
url = "https://docs.python.org/3.11/reference/compound_stmts.html#function-definitions"
kind = "python-language-reference"
verified_date = "2026-12-15"
note_zh = "明确默认参数表达式在执行 def 语句定义函数时按从左到右求值一次。"

[[sources]]
title = "Python 3.15 Language Reference — Function definitions (default parameter evaluation)"
url = "https://docs.python.org/3.15/reference/compound_stmts.html#function-definitions"
kind = "python-language-reference"
verified_date = "2026-12-15"
note_zh = "确认 Python 3.15 保持相同的默认参数定义期求值语义。"

[[sources]]
title = "Ruff Rule B006 — mutable-parameter-default"
url = "https://docs.astral.sh/ruff/rules/mutable-parameter-default/"
kind = "tool-docs"
verified_date = "2026-12-15"
note_zh = "结合 Ruff 0.17.7 源码核实：B006 忽略不可变类型注解参数，支持 extend-immutable-calls，且自动修复标记为 unsafe。"

[[sources]]
title = "Google Python Style Guide — 2.12 Default Argument Values"
url = "https://google.github.io/styleguide/pyguide.html#212-default-argument-values"
kind = "style-guide"
verified_date = "2026-12-15"
note_zh = "企业工程实践参考：避免在函数与方法定义中使用可变对象作为默认值。"
[agent]
priority = 1
trigger_terms = ["PY-FUN-001", "避免默认参数导致意外共享可变状态", "第5章 函数、参数与调用语义", "默认参数", "可变默认值", "默认列表共享", "跨调用共享", "items or []", "default argument", "default parameter", "mutable default", "原地追加", "函数记住了上次", "上次调用的数据还在", "参数默认是空列表", "default list argument", "参数默认值被改", "def f(items=[])"]
preflight_zh = ["明确省略参数时是独立对象还是有意共享对象。", "区分显式空容器、非空容器和省略参数的身份契约。"]
required_evidence_zh = ["运行隔离验证，连续两次省略参数并核对对象身份与内容。", "分别传入空列表和非空列表，验证原地或复制契约。"]
stop_conditions_zh = ["默认对象的所有权或有意共享语义不清时停止。", "只测非空输入而未测省略和显式空值时不得宣称通过。"]
human_decision_zh = ["需要改变公共函数默认值、身份或兼容行为时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 当函数或方法在调用方省略某个参数时，预期获得独立的可变容器（如 `list`、`dict`、`set` 或自定义可变对象）时，**严禁**在函数签名中直接将该可变对象写为默认参数值。

合规做法应当：

1. 将默认值声明为 `None`（例如 `items: list[int] | None = None`），并在函数体内通过**显式身份判断 `if items is None:`** 按需创建新容器；
2. 遵循显式输入的契约。原地追加接口必须保留调用方传入的空容器和非空容器的对象身份，禁止用 `items = items or []` 替代 `if items is None:`。若接口承诺返回新副本，则应验证输入未被修改且副本隔离。
3. 如果函数确实需要在多次调用间有意共享状态（例如缓存或受控缓冲），不得借助隐蔽的可变默认参数实现，而应采用显式的生命周期与所有权设计（如类实例属性、上下文对象或 `functools.lru_cache`）。

---

## 设计理由

1. **Python 语言求值时机事实**：根据 Python 语言参考（3.11 与 3.15 `compound_stmts.html`），默认参数表达式只在执行 `def` 函数定义语句时从左到右求值一次，结果保存在函数对象的 `__defaults__` / `__kwdefaults__` 中，而不是在每次调用函数时重新求值。
2. **跨调用状态污染风险**：当调用方省略默认参数且函数对默认容器执行原地修改（如 `append`、`update`）时，后续所有省略该参数的调用都会继续读写同一个对象。更隐蔽的是，早期调用保留的返回值引用与后续调用指向**同一对象身份（`first is second`）**，第二次调用会静默篡改第一次调用已经返回的结果。
3. **测试与批处理隔离**：在逐行导入、批量计算或并发/重复测试中，意外共享默认状态会导致调用顺序依赖、前一次任务残留数据渗入后一次任务，且此类缺陷往往只在第二次调用后才暴露。
4. **为何不能用 `items or []`**：在 Python 中空列表 `[]` 的布尔真值为 `False`。若写成 `target = items or []`，当调用方显式传入一个待填充的空列表 `existing = []` 时，函数会错误地丢弃 `existing` 并新建列表，导致 `existing` 依然为空且返回对象身份与入参不一致。

---

## 违规反例

### 反例 1：签名中使用可变默认列表（静态检查可捕获）

源码位置：[`fixtures/violations/mutable_default.py`](../../fixtures/violations/mutable_default.py)（函数 `collect_boxes_violation`）。连续两次省略 `items` 调用时，第二次调用会返回与第一次相同的列表对象并篡改第一次的返回内容。

<!-- sync-code: fixtures/violations/mutable_default.py#collect_boxes_violation -->
```python
def collect_boxes_violation(quantity: int, items: list[int] = []) -> list[int]:
    """Append to a mutable default list shared across omitted-argument calls."""
    items.append(quantity)
    return items
```

### 反例 2：使用 `items or []` 破坏显式传入空列表的对象身份（静态检查无法捕获）

源码位置：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py)（函数 `collect_boxes_truthy_fallback`）。该写法能通过 Ruff `B006` 和严格 mypy，但对显式传入的 `[]` 产生错误行为。

<!-- sync-code: fixtures/counterexamples/runtime_validation_gaps.py#collect_boxes_truthy_fallback -->
```python
def collect_boxes_truthy_fallback(
    quantity: int,
    items: list[int] | None = None,
) -> list[int]:
    """Counterexample for PY-FUN-001: ``items or []`` drops caller's empty list.

    An explicit empty list ``[]`` is falsy, so ``items or []`` allocates a brand-new
    list instead of mutating the caller-provided list in place.
    """
    target = items or []
    target.append(quantity)
    return target
```

---

## 合规正例

源码位置：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（函数 `collect_box_quantities`）。省略 `items` 时每次创建独立列表；显式传入空列表或非空列表时保留同一对象身份并在原地追加。

<!-- sync-code: examples/replenishment/importer.py#collect_box_quantities -->
```python
def collect_box_quantities(
    quantity: int,
    items: list[int] | None = None,
) -> list[int]:
    """Append a box quantity to a caller-supplied list or a fresh per-call list.

    Ref: PY-FUN-001. Uses an explicit ``is None`` check rather than ``items or []``
    so a caller passing an explicit empty list retains its original list identity.
    """
    if items is None:
        items = []
    items.append(quantity)
    return items
```

---

## 适用边界与例外

1. **不可变默认对象不在禁止范围**：例如空元组 `()`、`frozenset()`、字符串、整数、`None` 或真正不可变的只读哨兵对象（如 `_UNSET = object()`），不会因共享引用产生跨调用修改污染。
2. **不要曲解为“Python 禁止可变对象或状态共享”**：Python 语言本身完全允许可变对象和有意共享状态。本规则禁止的是“通过默认参数定义期求值导致的**意外**共享状态”。
3. **缓存等有意共享场景需单独设计**：若需要记忆化缓存，优先使用标准库 `functools.lru_cache` / `functools.cache` 或具名对象的显式受控状态，避免借默认参数隐式持有无界可变字典。若在极少数底层微优化场景中确需共享默认只读/缓存对象，必须经过评审并在注释中清晰说明所有权、并发安全性与清理边界。
4. **函数体不修改入参时的权衡**：即便函数当前仅读取默认序列，在签名中写成 `items: Sequence[int] = ()` 也优于 `items: Sequence[int] = []`，因为前者不仅清晰表达只读语义，也杜绝后续维护者误加 `append` 引发的共享污染。

---

## 检查工具与覆盖边界

- **工具映射**：Ruff `B006`（`mutable-parameter-default`），已在 `pyproject.toml` 的 `[tool.ruff.lint] select` 中显式启用；诊断验收器直接读取本文件元数据驱动检查。
- **覆盖程度**：`partial`（局部自动覆盖），必须配合行为测试与人工评审。
- **工具已知边界（不构成完整替代）**：
  1. **不可变类型注解忽略行为**：根据 Ruff 官方文档及 0.17.7 源码实现，参数标注为不可变协议/抽象类型（如 `Sequence[int] = []`）时，`B006` 会忽略该参数，但运行时默认对象仍是同一个可变 `list`。
  2. **自定义类型扩展**：标准库以外的不可变构造调用需通过 `lint.flake8-bugbear.extend-immutable-calls` 显式登记，反之自定义可变类或模块级可变常量绑定作为默认值可能不被 `B006` 捕获。
  3. **自动修复风险**：Ruff 将 `B006` 的自动修复标记为 **unsafe**，因为机械改写为 `None` 可能改变有意依赖默认对象做缓存或自定义哨兵的既有代码语义；本项目默认不启用不安全自动修复。
  4. **逻辑错误盲区**：`items or []` 这类看似合规、实则破坏显式空容器身份的写法无法被 `B006` 发现，须由单元测试验收。

---

## 对应自动化测试

- [`tests/test_rule_py_fun_001.py`](../../tests/test_rule_py_fun_001.py)：覆盖违规共享身份与交叉篡改、合规隔离、显式空列表身份保留、显式非空列表原地修改以及 `items or []` 反例差异，且各用例彼此独立、不依赖执行顺序。
- [`tools/check_diagnostics.py`](../../tools/check_diagnostics.py)：按本规则元数据驱动真实 Ruff 子进程对全量 `fixtures/` 执行诊断比对，并核验 `ruff check --show-settings` 与配置完整性。

---

## 权威来源

- [凌霄版工程约定](../../examples/replenishment/importer.py)（`lingxiao-decision`，2026-12-18 核验）。原地追加保留显式传入的对象身份。

- [Python 3.11 Language Reference — Function definitions](https://docs.python.org/3.11/reference/compound_stmts.html#function-definitions)（`python-language-reference`，核验日期：`2026-12-15`）
- [Python 3.15 Language Reference — Function definitions](https://docs.python.org/3.15/reference/compound_stmts.html#function-definitions)（`python-language-reference`，核验日期：`2026-12-15`）
- [Ruff Rule B006 — mutable-parameter-default](https://docs.astral.sh/ruff/rules/mutable-parameter-default/)（`tool-docs`，核验日期：`2026-12-15`）
- [Google Python Style Guide — 2.12 Default Argument Values](https://google.github.io/styleguide/pyguide.html#212-default-argument-values)（`style-guide`，核验日期：`2026-12-15`）
