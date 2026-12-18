# Foundations, Data Models, Typing, Validation & Exceptions (Ch. 1-9)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 1–9
- **Rules in Slice**: 15
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- |
| `PY-NAM-001` | Recommended (`【推荐】`) | Ch. 1 | `Python 3.11–3.15` | `manual` | Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions. |
| `PY-MOD-001` | Mandatory (`【强制】`) | Ch. 2 | `Python 3.11–3.15` | `manual` | Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points. |
| `PY-MOD-002` | Mandatory (`【强制】`) | Ch. 2 | `Python 3.11–3.15` | `manual` | Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects. |
| `PY-OBJ-001` | Mandatory (`【强制】`) | Ch. 3 | `Python 3.11–3.15` | `manual` | Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead. |
| `PY-OBJ-002` | Mandatory (`【强制】`) | Ch. 3 | `Python 3.11–3.15` | `partial` | Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs. |
| `PY-ITR-001` | Mandatory (`【强制】`) | Ch. 4 | `Python 3.11–3.15` | `manual` | Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed. |
| `PY-FUN-001` | Mandatory (`【强制】`) | Ch. 5 | `Python 3.11–3.15` | `partial` | Never use a mutable literal or container as a default parameter value when each omitted call needs independent state; default to None and initialize inside the function body using an explicit `is None` check (never `items or []`). |
| `PY-FUN-002` | Mandatory (`【强制】`) | Ch. 5 | `Python 3.11–3.15` | `manual` | Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters). |
| `PY-CLS-001` | Mandatory (`【强制】`) | Ch. 6 | `Python 3.11–3.15` | `manual` | Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body. |
| `PY-CLS-002` | Reference (`【参考】`) | Ch. 6 | `Python 3.11–3.15` | `manual` | Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies. |
| `PY-TYP-001` | Mandatory (`【强制】`) | Ch. 7 | `Python 3.11–3.15` | `partial` | When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation. |
| `PY-TYP-002` | Recommended (`【推荐】`) | Ch. 7 | `Python 3.11–3.15` | `manual` | Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls. |
| `PY-VAL-001` | Mandatory (`【强制】`) | Ch. 8 | `Python 3.11–3.15` | `manual` | Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone. |
| `PY-EXC-001` | Mandatory (`【强制】`) | Ch. 9 | `Python 3.11–3.15` | `manual` | When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`. |
| `PY-EXC-002` | Mandatory (`【强制】`) | Ch. 9 | `Python 3.11–3.15` | `partial` | Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup. |

## Detailed Guardrails

### PY-NAM-001: 对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数

- **English Title**: Include Explicit Units and Use Keyword-Only Arguments for Multi-Option Public APIs
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第1章 命名、布局与格式
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下跨模块或对外暴露、带有时长/容量/重试次数等量纲参数或多项可选布尔开关的公共函数与方法。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can infer whether a parameter like `timeout` represents seconds or milliseconds, nor decide which optional flags should be keyword-only.
- Public API evolution and deprecation shims require behavioral compatibility tests and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#fetch_order_payload` — Uses explicit units (`timeout_seconds`) and enforces keyword-only options via `*`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#fetch_ambiguous_positional` — Uses opaque abbreviations (`u`, `t`, `f`) without units and accepts error-prone positional flags.
- Test: `tests/test_stage3_foundations.py#test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim`

### PY-MOD-001: 公共与可复用模块在导入阶段不得产生不可控的外部副作用

- **English Title**: Avoid Uncontrolled External Side Effects at Module Import Time
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第2章 模块、导入与文档字符串
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有业务模块、公共库模块与 CLI 模块（测试收集与多进程 spawn/forkserver 均会导入模块）。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy distinguishes pure top-level constant initialization from import-time I/O or global state mutation.
- Import safety must be ensured via explicit entry-point separation, isolated unit tests, and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#build_runtime_settings_lazy` — Defers environment reading to an explicit function taking an injectable `Mapping` without loading business configuration during import.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#simulate_import_time_side_effect` — Illustrates eager external I/O and global state mutation during module initialization.
- Test: `tests/test_stage3_foundations.py#test_py_mod_001_lazy_runtime_settings_vs_import_time_side_effect`
- Test: `tests/test_stage3_foundations.py#test_py_mod_001_first_import_writes_no_files`

### PY-MOD-002: 生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界

- **English Title**: Forbid Wildcard Imports in Production Code and Declare Explicit `__all__` Exports
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第2章 模块、导入与文档字符串
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有生产源码、对外包 `__init__.py` 及需要重导出公共符号的模块。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff's enabled `F` set includes `F403` (`star-import`) and mypy `strict` includes `no_implicit_reexport`, yet static tools cannot decide whether a package's intended public API surface in `__all__` matches business compatibility commitments.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#list_explicit_public_exports` — Requires public modules to declare an explicit `__all__` sequence separating public symbols from imported helpers.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#inspect_public_exports_without_all` — Shows how omitting `__all__` leaks imported helper modules (`json`, `Path`) into the implicit public namespace.
- Test: `tests/test_stage3_foundations.py#test_py_mod_002_explicit_all_exports_boundary`

### PY-OBJ-001: 复制含嵌套可变状态的业务对象时必须明确保证隔离边界

- **English Title**: Ensure Explicit Isolation Boundaries When Copying Objects with Nested Mutable State
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第3章 对象模型、数据类型与引用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有基于已有业务对象（含嵌套 list、dict、set 或可变子对象）派生独立副本以便后续修改的场景。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can determine whether a shallow copy (`copy.copy`, `dict.copy`, `dataclasses.replace`) is intended to share or isolate nested mutable state.
- `@dataclass(frozen=True)` prevents top-level attribute rebinding only and does not prevent in-place mutation of nested lists or dicts.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#clone_order_draft_isolated` — Explicitly clones the nested `lines` list, each `OrderLine` with its `tags` list, and the `notes` dict so edits to the copy never mutate the original draft.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#clone_order_draft_shallow` — Uses `copy.copy(draft)`, leaving nested `lines`, line items, and `notes` shared so mutations on the copy corrupt the original order draft.
- Test: `tests/test_rule_py_obj_001.py#test_shallow_copy_counterexample_mutates_original_order_lines_and_notes`
- Test: `tests/test_rule_py_obj_001.py#test_compliant_isolated_clone_preserves_original_nested_state`
- Test: `tests/test_rule_py_obj_001.py#test_compliant_isolated_clone_handles_empty_draft`
- Test: `tests/test_rule_py_obj_001.py#test_intentional_shared_readonly_reference_table_and_frozen_snapshot`

### PY-OBJ-002: 判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器

- **English Title**: Use `is None` / `is not None` for None Checks and Avoid Truthiness Confusion with `0` or Empty Containers
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第3章 对象模型、数据类型与引用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有 `None` 身份判断及需要区分“未提供（None）”与“合法零值/空串/空容器”的业务边界。
- **Coverage**: `partial` | **Human Review Required**: `True`

**Rule Summary**: Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs.

**Tool Support**:
- `ruff` (`E711`, `configured`): Ruff `E711` (`none-comparison`) is active via the existing `E7` selection in root `pyproject.toml`, catching `== None` / `!= None` comparisons (does not cover `x or default` truthiness bugs).

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff `E711` only catches explicit `== None` / `!= None` comparisons and cannot detect truthiness bugs like `limit or default_limit` that overwrite valid `0`, `""`, or `[]` values.
- Sentinel designs distinguishing omitted arguments from explicit `None` require behavioral tests and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#resolve_optional_limit` — Uses explicit `if limit is None:` so a valid `0` limit is preserved.
- Counterexample / Violation: `fixtures/violations/none_comparison.py#is_missing_sku_violation` — Uses `sku == None`, caught statically by Ruff `E711`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#resolve_limit_truthy_bug` — Bypasses Ruff `E711` via `limit or default_limit`, silently replacing explicit `0` with `default_limit`.
- Test: `tests/test_stage3_foundations.py#test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes`
- Test: `tests/test_stage3_foundations.py#test_py_obj_002_overloaded_equality_does_not_mean_absence`

### PY-ITR-001: 一次性迭代器不得在未明确物化或重放契约下被重复消费

- **English Title**: Do Not Repeatedly Consume Single-Pass Iterators Without Explicit Materialization or Replay
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第4章 集合、迭代器与生成器
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有接收 `Iterable` / `Iterator`、生成器或流式文件对象的处理函数与数据管道。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy detects when a function typed with `Iterable[T]` iterates over the same argument more than once.
- Unit tests that pass only reusable lists completely mask silent exhaustion of generators and file iterators.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#count_and_collect_valid_skus` — Counts total inputs and collects valid trimmed SKUs in a single pass, behaving identically for sequences, generators, and file iterators.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#count_then_collect_exhausts_iterator` — Counts items in a first pass via `sum(1 for _ in raw_skus)` and iterates a second time to collect SKUs, silently yielding an empty list for single-pass iterators.
- Test: `tests/test_rule_py_itr_001.py#test_counterexample_silently_drops_records_when_given_single_pass_iterator`
- Test: `tests/test_rule_py_itr_001.py#test_compliant_single_pass_handles_generator_and_sequence_identically`
- Test: `tests/test_rule_py_itr_001.py#test_compliant_single_pass_handles_empty_and_blank_iterators`

### PY-FUN-001: 避免默认参数导致意外共享可变状态

- **English Title**: Avoid Accidental Shared Mutable State via Default Parameter Values
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第5章 函数、参数与调用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 通用语义下所有需要独立可变容器（list、dict、set 或自定义可变对象）的函数与方法参数。
- **Coverage**: `partial` | **Human Review Required**: `True`

**Rule Summary**: Never use a mutable literal or container as a default parameter value when each omitted call needs independent state; default to None and initialize inside the function body using an explicit `is None` check (never `items or []`).

**Tool Support**:
- `ruff` (`B006`, `configured`): Enabled in pyproject.toml under [tool.ruff.lint] select; tools.check_diagnostics reads this metadata directly and verifies exactly 1 B006 finding on mutable_default.py during full-fixtures scanning.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff B006 ignores parameters annotated with immutable types (for example, Sequence[int] = []).
- Mutable defaults bound via module-level variables rather than inline literals are outside B006.
- Ruff B006 does not catch `items or []` logic bugs that break caller-supplied empty list identity.
- Ruff marks the B006 autofix as unsafe and it must not be blindly enabled for intentional caching patterns.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/replenishment/importer.py#collect_box_quantities` — Defaults to None with an explicit `is None` check, creating per-call lists while preserving identity for caller-supplied empty and non-empty lists.
- Counterexample / Violation: `fixtures/violations/mutable_default.py#collect_boxes_violation` — Uses mutable default `items: list[int] = []`, causing omitted-argument calls to share and mutate the same list object.
- Counterexample / Violation: `fixtures/counterexamples/runtime_validation_gaps.py#collect_boxes_truthy_fallback` — Bypasses Ruff B006 by defaulting to None, yet `items or []` treats an explicit empty list as falsy and breaks caller list identity.
- Test: `tests/test_rule_py_fun_001.py#test_violation_shares_default_list_identity_and_mutates_previous_result`
- Test: `tests/test_rule_py_fun_001.py#test_compliant_omitted_calls_return_independent_lists`
- Test: `tests/test_rule_py_fun_001.py#test_compliant_explicit_empty_list_preserves_identity`
- Test: `tests/test_rule_py_fun_001.py#test_compliant_explicit_non_empty_list_mutates_in_place`
- Test: `tests/test_rule_py_fun_001.py#test_truthy_fallback_counterexample_breaks_empty_list_identity`

### PY-FUN-002: 循环内构建延迟执行的闭包时必须显式捕获当次迭代值

- **English Title**: Explicitly Capture Per-Iteration Values When Building Deferred Closures Inside Loops
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第5章 函数、参数与调用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有在 `for`/`while` 循环或推导式中构造并在循环结束后（或异步/事件回调时机）延迟调用的闭包函数与 lambda。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters).

**Tool Support**:
- `ruff` (`B023`, `candidate`): Ruff 0.17.7 provides candidate rule B023 (`function-uses-loop-variable`); it is not yet enabled in pyproject.toml and remains a candidate for future static gate expansion.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff B023 is recorded as a candidate rule and is not enabled in the current repository baseline pyproject.toml; enforcement currently relies on behavioral tests and code review.
- Even when Ruff B023 is enabled, static analysis cannot reliably distinguish intentional late binding to shared live state from accidental loop-variable capture across indirect assignments.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#make_sku_dispatcher` — Uses a dedicated factory function parameter to create a per-iteration scope capturing `sku` without polluting the returned callback signature.
- Compliant: `examples/patterns/core_patterns.py#build_sku_dispatchers` — Builds independent per-SKU deferred dispatch callbacks by invoking `make_sku_dispatcher(sku)` per iteration.
- Compliant: `examples/patterns/core_patterns.py#build_sku_dispatchers_with_partial` — Demonstrates the equivalent `functools.partial` binding approach for top-level functions.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#build_sku_dispatchers_late_binding` — Defines a closure referencing the loop variable `sku` directly inside `for sku in skus:`, causing all deferred callbacks to observe only the last SKU.
- Test: `tests/test_rule_py_fun_002.py#test_late_binding_counterexample_all_callbacks_read_last_sku`
- Test: `tests/test_rule_py_fun_002.py#test_compliant_factory_captures_each_iteration_sku_independently`
- Test: `tests/test_rule_py_fun_002.py#test_compliant_partial_alternative_and_empty_input`

### PY-CLS-001: 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`

- **English Title**: Never Share Mutable Objects as Class Attributes; Use `default_factory` for Mutable Dataclass Fields
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第6章 类、数据模型与组合设计
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有普通类及 `dataclass` 领域模型中的实例级状态初始化。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Python's `@dataclass` decorator rejects bare built-in mutable defaults at class creation time, but ordinary classes allow `tags: list[str] = []` silently.
- Both baseline Ruff and strict mypy accept mutable class attributes on ordinary classes; behavioral isolation tests and code review are required.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#MutableOrderDraft` — Mutable dataclass isolates per-instance lists via `field(default_factory=list)`.
- Compliant: `examples/patterns/api_and_modules.py#FinalizedOrder` — Immutable snapshot dataclass uses `frozen=True, slots=True` and `tuple[str, ...]`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#SharedTagsBrokenOrder` — Defines `tags: list[str] = []` on the class body so separate order instances share and corrupt one list.
- Test: `tests/test_stage3_foundations.py#test_py_cls_001_isolated_default_factory_and_frozen_tuple_vs_shared_class_attr`

### PY-CLS-002: 按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`

- **English Title**: Choose `dataclass`, `NamedTuple`, `TypedDict`, or `Protocol` by Data Role and Decoupling Needs
- **Level**: Reference (`【参考】`) | **Chapter**: 第6章 类、数据模型与组合设计
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下领域数据模型、JSON 边界适配器与协作者接口抽象的架构选型。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Selecting between dataclasses, NamedTuples, TypedDicts, and Protocols is a design trade-off that static tools cannot adjudicate beyond type consistency.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#summarize_order_value` — Combines `Protocol` for structural decoupling, `NamedTuple` for immutable quotes, and `TypedDict` for dict-shaped boundary output.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#summarize_order_with_untyped_tuples` — Contrast approach using raw positional tuples (`item[1] * item[2]`) and an untyped dict, which stays valid Python yet becomes brittle as fields evolve.
- Test: `tests/test_stage3_foundations.py#test_py_cls_002_protocol_typeddict_namedtuple_role_selection`

### PY-TYP-001: 已知类型的调用应满足声明的参数契约

- **English Title**: Calls with Statically Known Types Must Satisfy Declared Parameter Contracts
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第7章 类型注解与公共接口
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下受静态类型检查覆盖的业务函数、模块内部接口及库公共契约调用。
- **Coverage**: `partial` | **Human Review Required**: `True`

**Rule Summary**: When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation.

**Tool Support**:
- `mypy` (`arg-type`, `configured`): `arg-type` is enabled by default in mypy; tools.check_diagnostics reads this metadata directly alongside pyproject.toml strict-config verification and the separate `no-untyped-def` config probe.

**Blind Spots (Must Check Manually / In Tests)**:
- Standard CPython runtime does not enforce parameter type annotations automatically.
- Static checking loses guarantees across Any, untyped functions, dynamic dispatch, and unvalidated external deserialization boundaries (such as json.loads).
- Static `int` annotations cannot express business value-domain invariants such as strictly positive non-bool integers.
- mypy `arg-type` is a default error check; the separate `no-untyped-def` probe confirms `disallow_untyped_defs` but does not by itself prove every flag implied by `strict = true`, which must also be verified via config and stderr checks.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/replenishment/importer.py#calculate_units` — Declares explicit `calculate_units(boxes: int) -> int` contract called with validated integers.
- Counterexample / Violation: `fixtures/violations/wrong_argument.py#invoke_calculate_units_with_str` — Passes statically typed `str` (`"3"`) to `calculate_units(boxes: int)`, triggering mypy `arg-type` while plain CPython silently evaluates `"33"`.
- Counterexample / Violation: `fixtures/counterexamples/runtime_validation_gaps.py#parse_boxes_relying_on_annotation_only` — Illustrates the static-checking boundary: `json.loads` returns `Any` in typeshed, allowing malformed external inputs through mypy unless validated at runtime.
- Test: `tests/test_rule_py_typ_001.py#test_compliant_calculate_units_accepts_int`
- Test: `tests/test_rule_py_typ_001.py#test_violation_runtime_repeats_string_without_type_enforcement`
- Test: `tests/test_rule_py_typ_001.py#test_annotation_only_counterexample_fails_at_json_any_boundary`

### PY-TYP-002: 未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散

- **English Title**: Annotate Unknown External Payloads as `object` and Narrow Explicitly Instead of Spreading `Any`
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第7章 类型注解与公共接口
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下解析 JSON、环境变量、配置文件或异质外部字典边界的类型签名设计。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- mypy `strict = true` still allows explicit `Any` annotations and `Any` returned from `json.loads` to flow into business code unless explicitly bound to `object`.
- Behavioral tests remain necessary to verify narrowing logic correctly excludes subtleties like `bool` subclasses of `int`.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#extract_positive_box_count` — Accepts `object`, narrows explicitly to `Mapping`, and validates `type(raw_boxes) is int` to exclude booleans and strings.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#extract_boxes_skipping_bool_check` — Incomplete narrowing via `isinstance(raw, int)` allows `True` to pass as `1`.
- Test: `tests/test_stage3_foundations.py#test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings`

### PY-VAL-001: 外部输入进入业务逻辑前必须按契约校验

- **English Title**: Validate External Inputs Against Explicit Contracts Before Business Logic
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第8章 类型收窄与输入校验
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有接收文件、JSON、网络请求、环境变量或命令行等外部不可信数据的系统入口与解析边界。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can verify domain input contracts such as strict positive integer bounds, boolean rejection, surrogate-free SKU rules, or protocol-specific JSON policies.
- Code using `isinstance(value, int) and value > 0` passes both Ruff and strict mypy while silently accepting `True` at runtime.
- Annotating values read from `json.loads` (`Any`) passes strict mypy without preventing invalid runtime payloads.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/replenishment/importer.py#validate_sku` — Explicitly validates non-empty, non-blank, surrogate-free Unicode string SKUs.
- Compliant: `examples/replenishment/importer.py#validate_boxes` — Explicitly validates strict built-in positive integer boxes (`type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD`), rejecting bools, zero, negatives, out-of-range integers, strings, floats, and None.
- Compliant: `examples/replenishment/importer.py#parse_replenishment_line` — Binds `json.loads` output to `object`, isolates parse-boundary failures (malformed syntax, NaN/Infinity, duplicate keys, int-digit limit, and parser RecursionError on deep nesting without claiming a uniform cross-interpreter depth cap), ignores unknown extra fields when parsed cleanly, and validates required fields before constructing a typed record.
- Counterexample / Violation: `fixtures/counterexamples/runtime_validation_gaps.py#parse_boxes_relying_on_annotation_only` — Counterexample 1: trusts type annotations on external JSON payloads without validation, returning `"33"` for `"3"` and `2` for `true`.
- Counterexample / Violation: `fixtures/counterexamples/runtime_validation_gaps.py#parse_boxes_isinstance_int_only` — Counterexample 2: checks only `isinstance(value, int)` and `value > 0`, silently accepting `True` because `bool` subclasses `int`.
- Test: `tests/test_rule_py_val_001.py#test_validate_boxes_accepts_positive_integers_including_boundary_one`
- Test: `tests/test_rule_py_val_001.py#test_validate_boxes_rejects_booleans_zero_negatives_strings_floats_and_none`
- Test: `tests/test_rule_py_val_001.py#test_validate_sku_accepts_non_empty_and_rejects_invalid_values`
- Test: `tests/test_rule_py_val_001.py#test_counterexample_isinstance_int_silently_accepts_true`
- Test: `tests/test_rule_py_val_001.py#test_counterexample_annotation_only_silently_accepts_str_and_bool`
- Test: `tests/test_replenishment_importer.py#test_import_mixed_jsonl_matches_expected_records_and_errors`

### PY-EXC-001: 在异常边界转换为领域异常时必须显式保留或裁决原始原因链

- **English Title**: Explicitly Preserve or Decide Exception Chaining When Translating to Domain Errors
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第9章 异常处理与错误模型
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有在 `except` 处理器内将底层异常转换为领域异常或公共接口异常的边界模块。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`.

**Tool Support**:
- `ruff` (`B904`, `candidate`): Ruff 0.17.7 provides candidate rule B904 (`raise-without-from-inside-except`); it is not yet enabled in pyproject.toml and remains a candidate for future static gate expansion.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff B904 is recorded as a candidate rule and is not enabled in the current repository baseline pyproject.toml; enforcement currently relies on behavioral tests and code review.
- Even with Ruff B904 enabled, static checks only verify presence of a `from` clause and cannot judge whether a boundary requires `from exc` versus redacting via `from None`, nor whether domain context is accurate and secret-free.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#parse_order_payload_strict` — Translates `json.JSONDecodeError` and `ValueError` into `ReplenishmentParseError` via `raise ... from exc`, preserving explicit `__cause__`.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#parse_order_payload_loses_cause` — Raises `ReplenishmentParseError(...)` inside `except` without `from exc`, leaving `__cause__` as `None`.
- Test: `tests/test_rule_py_exc_001.py#test_compliant_parse_order_payload_succeeds_for_valid_input`
- Test: `tests/test_rule_py_exc_001.py#test_compliant_translation_preserves_explicit_json_and_validation_causes`
- Test: `tests/test_rule_py_exc_001.py#test_counterexample_omits_from_clause_and_leaves_cause_none`
- Test: `tests/test_rule_py_exc_001.py#test_compliant_parser_reuses_strict_json_contract_for_duplicate_keys_and_nan`

### PY-EXC-002: 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号

- **English Title**: Forbid Bare `except:` Clauses and Silent Suppression of Business Errors or Control Signals
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第9章 异常处理与错误模型
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有业务异常处理、边界兜底与资源清理代码。
- **Coverage**: `partial` | **Human Review Required**: `True`

**Rule Summary**: Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup.

**Tool Support**:
- `ruff` (`E722`, `configured`): Ruff `E722` (`bare-except`) is already active via the existing `E7` group in root `pyproject.toml` and catches bare `except:` syntax, but does not catch explicit `except BaseException:` swallowing.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff `E722` (already active via `E7` in root `pyproject.toml`) catches syntax-level bare `except:` only, not explicit `except BaseException: return 0` or overly broad `except Exception: return None`.
- Distinguishing legitimate cleanup-and-reraise `except BaseException:` blocks from signal-swallowing bugs requires behavioral tests and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/resources_and_io.py#parse_box_count_safe_errors` — Catches only expected `ValueError` while allowing control signals and unexpected errors to propagate.
- Counterexample / Violation: `fixtures/violations/bare_except.py#parse_boxes_bare_except_violation` — Uses bare `except:` catching `BaseException`, caught statically by Ruff `E722`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#parse_boxes_swallowing_all_exceptions` — Explicitly writes `except BaseException: return 0`, bypassing `E722` and silently swallowing `KeyboardInterrupt`.
- Test: `tests/test_stage3_resources_time_money.py#test_py_exc_002_narrow_except_propagates_control_signals`
