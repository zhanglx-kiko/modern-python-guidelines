# Foundations, Data Models, Typing, Validation & Exceptions (Ch. 1-9)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Handbook version** `1.0.0`
- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 1–9
- **Rules in Slice**: 24
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Priority | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- | --- |
| `PY-NAM-001` | P2 | Recommended (`【推荐】`) | Ch. 1 | `Python 3.11–3.15` | `manual` | Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions. |
| `PY-NAM-002` | P3 | Reference (`【参考】`) | Ch. 1 | `Python 3.11–3.15` | `manual` | Boolean names read as predicates; collection names are plural; avoid negated boolean names. |
| `PY-MOD-001` | P1 | Mandatory (`【强制】`) | Ch. 2 | `Python 3.11–3.15` | `manual` | Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points. |
| `PY-MOD-002` | P1 | Mandatory (`【强制】`) | Ch. 2 | `Python 3.11–3.15` | `partial` | Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects. |
| `PY-MOD-003` | P2 | Recommended (`【推荐】`) | Ch. 2 | `Python 3.11–3.15` | `manual` | Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment. |
| `PY-OBJ-001` | P1 | Mandatory (`【强制】`) | Ch. 3 | `Python 3.11–3.15` | `manual` | Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead. |
| `PY-OBJ-002` | P1 | Mandatory (`【强制】`) | Ch. 3 | `Python 3.11–3.15` | `partial` | Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs. |
| `PY-OBJ-003` | P2 | Recommended (`【推荐】`) | Ch. 3 | `Python 3.11–3.15` | `manual` | Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members. |
| `PY-ITR-001` | P1 | Mandatory (`【强制】`) | Ch. 4 | `Python 3.11–3.15` | `manual` | Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed. |
| `PY-ITR-002` | P2 | Recommended (`【推荐】`) | Ch. 4 | `Python 3.11–3.15` | `manual` | Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically. |
| `PY-FUN-001` | P1 | Mandatory (`【强制】`) | Ch. 5 | `Python 3.11–3.15` | `partial` | For independent state on omission, allocate on an explicit `is None` check. In-place APIs must preserve the identity of supplied empty and nonempty containers. Avoid `items or []`. Make intentional sharing explicit and review ownership, concurrency and cleanup. |
| `PY-FUN-002` | P1 | Mandatory (`【强制】`) | Ch. 5 | `Python 3.11–3.15` | `partial` | Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters). |
| `PY-FUN-003` | P2 | Recommended (`【推荐】`) | Ch. 5 | `Python 3.11–3.15` | `manual` | Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters. |
| `PY-CLS-001` | P1 | Mandatory (`【强制】`) | Ch. 6 | `Python 3.11–3.15` | `manual` | Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body. |
| `PY-CLS-002` | P3 | Reference (`【参考】`) | Ch. 6 | `Python 3.11–3.15` | `manual` | Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies. |
| `PY-CLS-003` | P2 | Recommended (`【推荐】`) | Ch. 6 | `Python 3.11–3.15` | `manual` | Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes. |
| `PY-TYP-001` | P1 | Mandatory (`【强制】`) | Ch. 7 | `Python 3.11–3.15` | `partial` | When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation. |
| `PY-TYP-002` | P2 | Recommended (`【推荐】`) | Ch. 7 | `Python 3.11–3.15` | `manual` | Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls. |
| `PY-TYP-003` | P3 | Reference (`【参考】`) | Ch. 7 | `Python 3.11–3.15` | `manual` | Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs. |
| `PY-VAL-001` | P1 | Mandatory (`【强制】`) | Ch. 8 | `Python 3.11–3.15` | `manual` | Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone. |
| `PY-VAL-002` | P2 | Recommended (`【推荐】`) | Ch. 8 | `Python 3.11–3.15` | `manual` | Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe. |
| `PY-EXC-001` | P1 | Mandatory (`【强制】`) | Ch. 9 | `Python 3.11–3.15` | `partial` | When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`. |
| `PY-EXC-002` | P1 | Mandatory (`【强制】`) | Ch. 9 | `Python 3.11–3.15` | `partial` | Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup. |
| `PY-EXC-003` | P2 | Recommended (`【推荐】`) | Ch. 9 | `Python 3.11–3.15` | `manual` | Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed. |

## Detailed Guardrails

### PY-NAM-001: 对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数

- **English Title**: Include Explicit Units and Use Keyword-Only Arguments for Multi-Option Public APIs
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第1章 命名、布局与格式
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下跨模块或对外暴露、带有时长/容量/重试次数等量纲参数或多项可选布尔开关的公共函数与方法。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions.


**正式条款** (`handbook/rules/PY-NAM-001.md`)

**【推荐】** 当公共或跨模块函数包含**时长、大小、金额最小单位或阈值**等带量纲参数，或包含**多个可选开关/布尔参数**时，应在参数名中显式标明单位（如 `timeout_seconds`、`retry_delay_ms`、`max_payload_bytes`），并使用 `*` 将可选配置参数限定为**仅关键字参数**。

**适用边界与例外**

1. **已有强类型量纲对象时可省略重复单位后缀**：例如参数类型已是 `datetime.timedelta`，则 `timeout: timedelta` 本身已无单位歧义。
2. **明确的位置调用惯例**：单参数核心转换函数、比较器或标准协议回调（如 `key`、`__getitem__`）无需强行加入 `*`。
3. **存量对外 SDK 演进**：已发布的公共函数不得直接破坏位置调用兼容性，应通过新增推荐入口并保留带 `DeprecationWarning` 的兼容包装完成平滑迁移。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can infer whether a parameter like `timeout` represents seconds or milliseconds, nor decide which optional flags should be keyword-only.
- Public API evolution and deprecation shims require behavioral compatibility tests and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#fetch_order_payload` — Uses explicit units (`timeout_seconds`) and enforces keyword-only options via `*`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#fetch_ambiguous_positional` — Uses opaque abbreviations (`u`, `t`, `f`) without units and accepts error-prone positional flags.
- Test: `tests/test_stage3_foundations.py#test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim`

### PY-NAM-002: 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数

- **English Title**: Name Booleans with is/has/can and Collections in the Plural
- **Level**: Reference (`【参考】`) | **Chapter**: 第1章 命名、布局与格式
- **Scope**: `Python 3.11–3.15` | **Applicability**: 新写或改名的布尔、集合、函数命名；与外部协议字段同名的保留原名，在转换层映射。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Boolean names read as predicates; collection names are plural; avoid negated boolean names.


**正式条款** (`handbook/rules/PY-NAM-002.md`)

**【参考】** 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数。

1. 布尔变量/属性用 `is_`、`has_`、`can_`、`should_` 前缀，读起来像判断句；避免 `not_ready` 这类否定命名，取反时双重否定极易读错。
2. 集合用复数（`users`、`order_ids`），单元素用单数；字典可带键值提示如 `name_by_id`。
3. 函数名用动词短语，查询不带副作用的函数不以 `update_`/`process_` 命名误导调用方。

**适用边界与例外**

1. 与外部协议字段同名时保留原名，在内部转换层映射。
2. 数学/算法代码可沿用领域记号，但对外接口仍用自明命名。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can flag negated names literally, but not whether a name matches its semantics or a query function secretly mutates.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#can_checkout` — can_checkout reads as a predicate, is_active is obviously boolean, and item_count says it is a count.
- Compliant: `examples/patterns/extended_rules.py#index_users_by_id` — Plural collection in, ``name_by_id`` mapping out.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#checkout_flag_unsafe` — checkout_flag_unsafe uses the negated not_disabled; negating it again in a condition makes a double negative nobody parses at a glance.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#get_user_unsafe` — Counterexample for PY-NAM-002: a 'get' that mutates its input.
- Test: `tests/test_extended_rules.py#test_py_nam_002_boolean_naming`

### PY-MOD-001: 公共与可复用模块在导入阶段不得产生不可控的外部副作用

- **English Title**: Avoid Uncontrolled External Side Effects at Module Import Time
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第2章 模块、导入与文档字符串
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有业务模块、公共库模块与 CLI 模块（测试收集与多进程 spawn/forkserver 均会导入模块）。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points.


**正式条款** (`handbook/rules/PY-MOD-001.md`)

**【强制】** 可被其他模块、测试收集器（如 `pytest`）或多进程子进程（`spawn` / `forkserver`）导入的 Python 模块，在模块顶层**不得**执行不可控的外部副作用，包括但不限于：

1. 发起网络/数据库连接、读写外部业务文件或创建外部目录；
2. 修改 `os.environ`、`sys.path`、进程 `locale` 或调用 `logging.basicConfig()` 劫持宿主日志配置；
3. 直接解析 `sys.argv`、启动后台线程/进程池或调用 `sys.exit()`。

所有运行时初始化与任务执行必须封装在显式函数、工厂方法或 `if __name__ == "__main__":` 入口保护块内。

**适用边界与例外**

1. **纯内存只读常量与预编译对象允许在顶层创建**：如 `re.compile(...)`、`Final` 常量、`logging.getLogger(__name__)`（不挂载业务 handler）、不可变映射表等纯内存确定性初始化属于正常做法。
2. **显式受控的声明式注册**：如 Web 路由装饰器或 `pytest` 插件注册钩子，本身以框架声明式收集为目的，但仍不得在注册期执行真实数据库或网络 I/O。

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
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects.


**正式条款** (`handbook/rules/PY-MOD-002.md`)

**【强制】** 生产代码**禁止**使用通配符导入（`from module import *`）；对外提供包入口（如 `__init__.py`）或有意重导出公共符号的模块，**必须**通过 `__all__`（或在局部显式使用 `from mod import Name as Name`）清晰声明公共导出面。

**适用边界与例外**

1. **交互式 REPL 探索**：在临时交互式调试终端中可使用通配符导入，但不应提交进正式源码仓库。
2. **纯内部实现子模块**：仅供包内部使用的单下划线模块（如 `tools/_common.py`）通常不作为外部稳定 API，可不强制每个内部子模块都维护 `__all__`，但包顶层公开入口应保持明确导出清单。

**Tool Support**:
- `ruff` (`F403`, `configured`): Ruff 0.17.7 F403 Checks a top-level wildcard import from the specified module.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff's enabled `F` set includes `F403` (`star-import`) and mypy `strict` includes `no_implicit_reexport`, yet static tools cannot decide whether a package's intended public API surface in `__all__` matches business compatibility commitments.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#list_explicit_public_exports` — Requires public modules to declare an explicit `__all__` sequence separating public symbols from imported helpers.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#inspect_public_exports_without_all` — Shows how omitting `__all__` leaks imported helper modules (`json`, `Path`) into the implicit public namespace.
- Test: `tests/test_stage3_foundations.py#test_py_mod_002_explicit_all_exports_boundary`

### PY-MOD-003: 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖

- **English Title**: Break Import Cycles by Extracting Shared Modules or Inverting Dependencies
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第2章 模块、导入与文档字符串
- **Scope**: `Python 3.11–3.15` | **Applicability**: 模块之间互相 import 报循环、或想用函数内延迟导入绕过去的时候；仅类型标注的循环走 TYPE_CHECKING。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment.


**正式条款** (`handbook/rules/PY-MOD-003.md`)

**【推荐】** 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖。

1. 出现循环导入先看结构：把双方共享的类型、常量、异常抽到无依赖的叶子模块，两边都依赖它。
2. 行为互相调用时用依赖倒置：上层定义 `Protocol` 或回调，下层实现，运行时注入。
3. 函数内延迟导入只作最后手段并注释原因；它把问题推迟到运行期并掩盖结构问题。重复导入已加载模块只是查 `sys.modules` 表、不会重新执行，别拿“每次调用都付导入开销”当理由，真正的代价是依赖关系看不见。

**适用边界与例外**

1. 插件/注册表模式下框架要求的延迟加载可接受，写明机制。
2. 仅类型标注的循环用 `TYPE_CHECKING` 导入是正当做法，不算掩盖。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can draw the import graph, but where shared code belongs and which way dependencies should point is a structural call.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#shared_status_label` — shared_status_label is a leaf-style helper with no back-dependencies; both sides import it and neither waits on the other.
- Compliant: `examples/patterns/extended_rules.py#OrderService` — Dependency inverted: the notifier is injected.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#status_label_local_import_unsafe` — status_label_local_import_unsafe returns exactly what the compliant helper returns; only the import is hidden inside the function, erasing the dependency from the module graph.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#OrderServiceHardwiredUnsafe` — Counterexample for PY-MOD-003: concrete dependency built inside.
- Test: `tests/test_extended_rules.py#test_py_mod_003_shared_helper`

### PY-OBJ-001: 复制含嵌套可变状态的业务对象时必须明确保证隔离边界

- **English Title**: Ensure Explicit Isolation Boundaries When Copying Objects with Nested Mutable State
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第3章 对象模型、数据类型与引用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有基于已有业务对象（含嵌套 list、dict、set 或可变子对象）派生独立副本以便后续修改的场景。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead.


**正式条款** (`handbook/rules/PY-OBJ-001.md`)

**【强制】** 当需要基于已有业务对象（包含嵌套 `list`、`dict`、`set` 或其他可变子对象）派生一份预期独立修改的副本时，**严禁**仅使用浅拷贝（如 `copy.copy()`、`list.copy()`、`dict.copy()`、切片 `[:]` 或 `dataclasses.replace()`）而隐式共享将被修改的嵌套可变状态。

合规实现应当按场景选择清晰可控的隔离边界：

1. **结构明确的领域对象（默认首选）**：编写显式结构化克隆方法/函数，重建外层对象与需要隔离的嵌套可变层级；或直接将无需修改的快照建模为不可变值对象（如 `@dataclass(frozen=True, slots=True)` 配合 `tuple` 字段）；
2. **动态嵌套纯数据树**：当对象为来自 JSON 等动态层级的纯数据字典/列表且确认不含锁、连接或文件句柄等非数据资源时，可使用 `copy.deepcopy()` 并在边界处校验结构；
3. **禁止一刀切**：本规则**不要求**所有复制操作一律调用 `copy.deepcopy()`，核心要求是明确对象图中每一可变层的所有权与隔离边界。

**适用边界与例外**

1. **单层扁平不可变元素容器**：当容器仅包含不可变元素（例如 `list[int]`、`dict[str, str]`、`set[str]`）且没有嵌套可变子对象时，`list(items)` / `dict(mapping)` 的浅拷贝本身即构成完整隔离，无需调用 `deepcopy`。
2. **有意共享的只读参考数据或受控共享状态**：例如多个任务对象共同引用同一份只读价格表（建议用 `types.MappingProxyType` 或不可变 `tuple` 表达只读契约）、或有意共享同一协作者/连接池/追踪器实例时，共享引用属于显式设计契约，应在类型或文档中标明所有权与并发约束，不得误用 `deepcopy` 复制共享资源句柄。
3. **不可变对象与持久化结构**：当对象及其全部嵌套字段均为真正不可变类型（例如 `@dataclass(frozen=True, slots=True)` 仅含 `str`/`int`/`Decimal`/`tuple`）时，可安全共享引用，仅需替换顶层变更字段（`dataclasses.replace`）即可。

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
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs.


**正式条款** (`handbook/rules/PY-OBJ-002.md`)

**【强制】** 与单例 `None` 进行比较时，**必须**使用身份运算符 `is None` 或 `is not None`，禁止使用 `== None` / `!= None`；当业务语义需要区分“缺省 `None`”与“合法的 `0`、空字符串 `""` 或空容器 `[]`”时，**必须**使用显式 `is None` 判断，禁止使用 `value or default` 或裸 `if not value:` 合并处理。PATCH 这类要区分“字段没传”和“字段传了显式 null”的场景，用私有哨兵对象（如 `_MISSING = object()`）作缺省标记：没传保持原值，显式 null 表示清空，两者不能合并成一个 `None` 默认值。

**适用边界与例外**

1. **特定 DSL / ORM 表达式构造例外**：例如 SQLAlchemy 2.0 中 `Column == None`（或官方推荐的 `.is_(None)`）用于生成 SQL `IS NULL` 表达式；即便在 SQLAlchemy 中也优先推荐 `.is_(None)` 避免与 Ruff `E711` 冲突。
2. **仅判断已知集合是否非空**：若变量类型已确定为 `list[T]`（不可为 `None`）且意图就是判断非空，写成 `if errors:` 符合 Python 惯用法且清晰无歧义。

**Tool Support**:
- `ruff` (`E711`, `configured`): Ruff `E711` (`none-comparison`) is active via the existing `E7` selection in root `pyproject.toml`, catching `== None` / `!= None` comparisons (does not cover `x or default` truthiness bugs).

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff `E711` only catches explicit `== None` / `!= None` comparisons and cannot detect truthiness bugs like `limit or default_limit` that overwrite valid `0`, `""`, or `[]` values.
- Sentinel designs distinguishing omitted arguments from explicit `None` require behavioral tests and code review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#resolve_optional_limit` — Uses explicit `if limit is None:` so a valid `0` limit is preserved.
- Compliant: `examples/patterns/api_and_modules.py#resolve_patch_value` — resolve_patch_value uses a private sentinel to distinguish an omitted PATCH field from explicit null: omitted keeps, null clears.
- Counterexample / Violation: `fixtures/violations/none_comparison.py#is_missing_sku_violation` — Uses `sku == None`, caught statically by Ruff `E711`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#resolve_limit_truthy_bug` — Bypasses Ruff `E711` via `limit or default_limit`, silently replacing explicit `0` with `default_limit`.
- Test: `tests/test_stage3_foundations.py#test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes`
- Test: `tests/test_stage3_foundations.py#test_py_obj_002_overloaded_equality_does_not_mean_absence`

### PY-OBJ-003: 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合

- **English Title**: Keep __eq__ and __hash__ Consistent; Be Careful Putting Mutable Objects in Sets
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第3章 对象模型、数据类型与引用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 自定义值对象要进 dict/set 或作键的时候；按身份比较的实体对象不重写 __eq__ 就不归这条管。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members.


**正式条款** (`handbook/rules/PY-OBJ-003.md`)

**【推荐】** 定义相等语义时 eq 与 hash 必须一致，可变对象应慎入集合。其中 eq/hash 一致是语言不变量，不随本条等级打折；其余是推荐做法。

1. 重写 `__eq__` 必须同步考虑 `__hash__`：相等对象哈希必须相等，否则 dict/set 查找行为错乱。优先用 `@dataclass(frozen=True)` 一并生成。
2. 可变对象应避免作 dict 键/set 元素：字段改了哈希变了，对象在集合里就找不回来了。
3. `__eq__` 对不相关类型应返回 `NotImplemented` 而非直接 False，保留对方类型的比较机会。

**适用边界与例外**

1. 按身份比较的实体对象不重写 `__eq__`，默认身份语义即正确。
2. 确需可变且可哈希时，哈希只基于不可变标识字段并文档化。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can warn about __eq__ without __hash__, but which fields define equality is a domain decision.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#MoneyKey` — MoneyKey is a frozen dataclass with eq/hash generated together and immutable fields, so set lookups stay reliable.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#MoneyKeyUnsafe` — MoneyKeyUnsafe has mutable fields feeding its hash; change cents after inserting into a set and it can no longer find itself.
- Test: `tests/test_extended_rules.py#test_py_obj_003_eq_hash_consistency`

### PY-ITR-001: 一次性迭代器不得在未明确物化或重放契约下被重复消费

- **English Title**: Do Not Repeatedly Consume Single-Pass Iterators Without Explicit Materialization or Replay
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第4章 集合、迭代器与生成器
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有接收 `Iterable` / `Iterator`、生成器或流式文件对象的处理函数与数据管道。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed.


**正式条款** (`handbook/rules/PY-ITR-001.md`)

**【强制】** 任何参数声明为 `Iterable[T]` / `Iterator[T]` 或实际可能接收生成器、文件句柄、游标等一次性迭代器的函数，**严禁**在未确立明确物化或重放契约的情况下对同一输入执行多次迭代。

合规实现应当按数据规模与算法需求选择三种清晰策略之一：

1. **优先单次遍历合并处理**：若计数、校验与收集可以在一趟循环中完成，合并为单次遍历，既杜绝耗尽静默丢数据，又避免无谓缓存整个输入流；
2. **多次遍历且规模有界**。需要按位置索引时选择 `Sequence[T]`。`Collection[T]` 只承诺长度、成员测试与遍历。需要稳定快照时在内存预算内物化，并检查嵌套对象是否会变化。
3. **大流重放**。工厂每次须提供新游标，核对读取版本、顺序和过滤条件。文件名相同也可能对应不同内容。若无一致性保证，改用单遍计算或保存受控快照。

**适用边界与例外**

1. **有界小规模数据的多趟算法**：例如先计算一组（上限受控的）订单明细总金额再按比例分摊折扣，明确将入参标注为 `Sequence[T]` 并在调用边界控制批次大小，属于清晰合法的多趟设计。
2. **有意分段消费同一迭代器**：例如先用 `header = next(it)` 读取 CSV 表头，再把剩余 `it` 交给 `for row in it:` 继续消费后续行，这是同一游标的顺序续读而非错误重复遍历，应在代码中清晰表达“已消费头部”的契约。
3. **慎用 `itertools.tee`**：`itertools.tee` 会在内存缓冲两条迭代器之间的进度差，若一条完全读完另一条尚未开始，其内存开销等同于全量 `list` 物化，仅适用于两条消费进度紧密同步的滑动窗口场景。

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

### PY-ITR-002: 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期

- **English Title**: Close Generators and Iterators Explicitly; Prefer Context Managers for Lifecycles
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第4章 集合、迭代器与生成器
- **Scope**: `Python 3.11–3.15` | **Applicability**: 持有文件、连接、锁的生成器和迭代器；纯内存计算的生成器不用搞关闭仪式。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically.


**正式条款** (`handbook/rules/PY-ITR-002.md`)

**【推荐】** 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期。

1. 持有文件、连接、锁的生成器必须有确定关闭路径：用 `contextlib.closing`、上下文管理器，或在 `finally` 中 `close()`，不靠垃圾回收时机。
2. 消费方提前 break 时同样要关闭；把生成器交给 `with` 管理是最省事的写法。
3. 生成器内部用 `try/finally` 释放自有资源，`GeneratorExit` 时不得再 yield。

**适用边界与例外**

1. 纯内存计算的生成器无需关闭仪式。
2. 框架托管生命周期的迭代器（如请求上下文内）按框架约定。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether consumers break early or who owns closing under a framework-managed lifecycle.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#iter_lines_closing` — iter_lines_closing propagates close to the inner iterator in a finally block, so early stops still release resources.
- Compliant: `examples/patterns/extended_rules.py#managed_lines` — ``closing`` wrapper: break still closes the source.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#iter_lines_unclosed_unsafe` — iter_lines_unclosed_unsafe yields without closing; after an early break the inner resource dangles until GC.
- Test: `tests/test_extended_rules.py#test_py_itr_002_generator_closing`

### PY-FUN-001: 避免默认参数导致意外共享可变状态

- **English Title**: Avoid Accidental Shared Mutable State via Default Parameter Values
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第5章 函数、参数与调用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 通用语义下所有需要独立可变容器（list、dict、set 或自定义可变对象）的函数与方法参数。
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: For independent state on omission, allocate on an explicit `is None` check. In-place APIs must preserve the identity of supplied empty and nonempty containers. Avoid `items or []`. Make intentional sharing explicit and review ownership, concurrency and cleanup.


**正式条款** (`handbook/rules/PY-FUN-001.md`)

**【强制】** 当函数或方法在调用方省略某个参数时，预期获得独立的可变容器（如 `list`、`dict`、`set` 或自定义可变对象）时，**严禁**在函数签名中直接将该可变对象写为默认参数值。

合规做法应当：

1. 将默认值声明为 `None`（例如 `items: list[int] | None = None`），并在函数体内通过**显式身份判断 `if items is None:`** 按需创建新容器；
2. 遵循显式输入的契约。原地追加接口必须保留调用方传入的空容器和非空容器的对象身份，禁止用 `items = items or []` 替代 `if items is None:`。若接口承诺返回新副本，则应验证输入未被修改且副本隔离。
3. 如果函数确实需要在多次调用间有意共享状态（例如缓存或受控缓冲），不得借助隐蔽的可变默认参数实现，而应采用显式的生命周期与所有权设计（如类实例属性、上下文对象或 `functools.lru_cache`）。

**适用边界与例外**

1. **不可变默认对象不在禁止范围**：例如空元组 `()`、`frozenset()`、字符串、整数、`None` 或真正不可变的只读哨兵对象（如 `_UNSET = object()`），不会因共享引用产生跨调用修改污染。
2. **不要曲解为“Python 禁止可变对象或状态共享”**：Python 语言本身完全允许可变对象和有意共享状态。本规则禁止的是“通过默认参数定义期求值导致的**意外**共享状态”。
3. **缓存等有意共享场景需单独设计**：若需要记忆化缓存，优先使用标准库 `functools.lru_cache` / `functools.cache` 或具名对象的显式受控状态，避免借默认参数隐式持有无界可变字典。若在极少数底层微优化场景中确需共享默认只读/缓存对象，必须经过评审并在注释中清晰说明所有权、并发安全性与清理边界。
4. **函数体不修改入参时的权衡**：即便函数当前仅读取默认序列，在签名中写成 `items: Sequence[int] = ()` 也优于 `items: Sequence[int] = []`，因为前者不仅清晰表达只读语义，也杜绝后续维护者误加 `append` 引发的共享污染。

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
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters).


**正式条款** (`handbook/rules/PY-FUN-002.md`)

**【强制】** 在 `for` / `while` 循环或推导式中构造会在后续时机（循环结束后、事件回调、异步调度或注册表分发）才调用的嵌套函数或 `lambda` 时，若该闭包预期使用**当次迭代的值**，必须显式将该值绑定到独立作用域或冻结参数中，**严禁**直接引用共享的循环变量。

推荐按场景选择以下合规方案：

1. **显式工厂函数（公共/受类型约束回调首选）**：抽出接受当次迭代值的独立工厂函数（如 `make_sku_dispatcher(sku)`），利用每次函数调用自然创建独立词法作用域，保持返回回调的公开签名干净无多余形参；
2. **`functools.partial`**：当回调逻辑已是顶层具名函数（如 `format_sku_dispatch(sku, boxes)`）时，用 `partial(format_sku_dispatch, sku)` 直接冻结迭代参数；
3. **默认参数绑定（仅限极简内部私有局部闭包）**：写成 `lambda boxes, _sku=sku: ...` 虽然能利用定义期求值固定值，但会向回调签名暴露额外可选参数，影响对外契约与静态类型清晰度，不建议作为公共回调接口首选。

**适用边界与例外**

1. **不禁止所有有意的延迟绑定**：当闭包在设计上就是为了读取外层某个持续演进的共享状态（例如动态读取最新配置版本号、重试循环中的共享统计计数器或递归/互递归函数名绑定）时，延迟绑定本身是合法的语言特性，但应避免将其与循环迭代变量混用，并在注释中清晰说明共享状态语义。
2. **当轮迭代内立即同步消费且不逃逸的闭包**：例如在循环内部调用 `sorted(batch, key=lambda item: item.priority + offset)`，该 `lambda` 在当轮结束前已执行完毕且不会被保存供后续调用，不存在跨轮变量污染风险。

**Tool Support**:
- `ruff` (`B023`, `configured`): Ruff 0.17.7 B023 Checks the use of the loop variable inside the deferred callback.

**Blind Spots (Must Check Manually / In Tests)**:
- Static analysis cannot reliably distinguish intentional late binding to shared live state from accidental loop-variable capture across indirect assignments.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#make_sku_dispatcher` — Uses a dedicated factory function parameter to create a per-iteration scope capturing `sku` without polluting the returned callback signature.
- Compliant: `examples/patterns/core_patterns.py#build_sku_dispatchers` — Builds independent per-SKU deferred dispatch callbacks by invoking `make_sku_dispatcher(sku)` per iteration.
- Compliant: `examples/patterns/core_patterns.py#build_sku_dispatchers_with_partial` — Demonstrates the equivalent `functools.partial` binding approach for top-level functions.
- Counterexample / Violation: `fixtures/violations/late_binding.py#build_sku_dispatchers_late_binding` — Defines a closure referencing the loop variable `sku` directly inside `for sku in skus:`, causing all deferred callbacks to observe only the last SKU.
- Test: `tests/test_rule_py_fun_002.py#test_late_binding_counterexample_all_callbacks_read_last_sku`
- Test: `tests/test_rule_py_fun_002.py#test_compliant_factory_captures_each_iteration_sku_independently`
- Test: `tests/test_rule_py_fun_002.py#test_compliant_partial_alternative_and_empty_input`

### PY-FUN-003: 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘

- **English Title**: Separate Pure Computation from Side Effects: Testable Core, IO at the Edges
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第5章 函数、参数与调用语义
- **Scope**: `Python 3.11–3.15` | **Applicability**: 业务判断、金额计算、状态转移这类核心逻辑；脚本胶水可直写，但核心判断仍建议抽纯函数。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters.


**正式条款** (`handbook/rules/PY-FUN-003.md`)

**【推荐】** 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘。

1. 业务判断、金额计算、状态转移写成纯函数：给定输入返回结果，不读文件、不发请求、不看时钟。
2. IO 放在边缘适配层：读进来、调纯逻辑、写出去。时间/随机/配置作为参数传入。
3. 副作用函数保持薄：只做搬运与调用，不藏业务分支。

**适用边界与例外**

1. 脚本型胶水代码可直接写，但核心判断仍建议抽纯函数。
2. 性能热路径的原地修改可保留，边界上仍保持输入输出清晰。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell business decisions from plumbing, nor find every hidden clock/random input.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#discount_cents` — discount_cents takes amount and a vip flag only — no clock, no files — so a parameter table tests it fully.
- Compliant: `examples/patterns/extended_rules.py#price_order_edge` — Thin IO edge around the pure pricing rule.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#discount_with_clock_unsafe` — discount_with_clock_unsafe hides the current hour inside pricing, so the same input differs by time of day and tests depend on luck.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#price_order_mixed_unsafe` — Counterexample for PY-FUN-003: clock read and mutation inside logic.
- Test: `tests/test_extended_rules.py#test_py_fun_003_pure_logic`

### PY-CLS-001: 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`

- **English Title**: Never Share Mutable Objects as Class Attributes; Use `default_factory` for Mutable Dataclass Fields
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第6章 类、数据模型与组合设计
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有普通类及 `dataclass` 领域模型中的实例级状态初始化。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body.


**正式条款** (`handbook/rules/PY-CLS-001.md`)

**【强制】** 表示单个实例独立拥有的可变状态（如列表、字典、集合或可变子对象），**严禁**定义为普通类的类属性；在普通类中必须在 `__init__` 内为 `self` 独立初始化，在 `dataclass` 中必须使用 `field(default_factory=...)`；对于只读不可变值对象，应优先使用 `@dataclass(frozen=True, slots=True)` 配合 `tuple`、`frozenset` 等不可变成员类型。

**适用边界与例外**

1. **确属全类共享的只读常量或受控注册表**：应显式标注 `ClassVar[...]`（在 `dataclass` 中同时避免成为构造字段），优先使用元素同样不可变的 `tuple` 或 `frozenset`。`MappingProxyType` 只提供动态只读视图；若确为受控类级缓存/注册表，必须写明并发锁与清理边界。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Since 3.11 dataclasses use unhashability as a proxy for mutable defaults. Hashable mutable objects and shared factory results can evade this check.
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
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies.


**正式条款** (`handbook/rules/PY-CLS-002.md`)

**【参考】** 在设计 Python 数据载体与协作者边界时，应按实际语义与演进需求选择合适的原生工具，而非用原始位置元组/裸 `dict` 承载核心模型，也不必为单一实现机械堆叠抽象基类与 `Impl` 层次：

1. **核心领域值对象**：优先 `@dataclass(frozen=True, slots=True)`（配合不可变字段类型）；
2. **小型定长、需位置解包或元组兼容的不可变记录**：可选 `typing.NamedTuple`；
3. **贴近外部 JSON/字典协议的边界数据结构**：可选 `typing.TypedDict`（运行期仍是普通 `dict`）；
4. **多实现或测试替身解耦**：优先轻量 `typing.Protocol`（结构化子类型），确需共享模板方法或运行期名义继承层次时再选 `abc.ABC`。

**适用边界与例外**

1. **极短局部作用域内的二元组**：如 `for idx, line in enumerate(lines):` 或局部 `(key, value)` 解包，直接使用普通元组最简洁自然。
2. **仅存在单一实现且无测试隔离需求**：不必为了“面向接口编程”硬造 `Protocol` 或 `ABC`。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Selecting between dataclasses, NamedTuples, TypedDicts, and Protocols is a design trade-off that static tools cannot adjudicate beyond type consistency.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#summarize_order_value` — Combines `Protocol` for structural decoupling, `NamedTuple` for immutable quotes, and `TypedDict` for dict-shaped boundary output.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#summarize_order_with_untyped_tuples` — Contrast approach using raw positional tuples (`item[1] * item[2]`) and an untyped dict, which stays valid Python yet becomes brittle as fields evolve.
- Test: `tests/test_stage3_foundations.py#test_py_cls_002_protocol_typeddict_namedtuple_role_selection`

### PY-CLS-003: 优先组合与 Protocol 接口，深继承层级须有明确理由

- **English Title**: Prefer Composition and Protocol Interfaces; Deep Inheritance Needs Justification
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第6章 类、数据模型与组合设计
- **Scope**: `Python 3.11–3.15` | **Applicability**: 为复用行为想继承、或跨模块依赖想绑具体类的时候；框架要求的继承（异常、ORM 模型）按框架走。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes.


**正式条款** (`handbook/rules/PY-CLS-003.md`)

**【推荐】** 优先组合与 Protocol 接口，深继承层级须有明确理由。

1. 复用行为优先组合：把能力拆成小对象注入，而不是为复用几行代码继承一个大基类。
2. 跨模块依赖用 `Protocol` 描述所需形状，调用方不绑死具体类，测试替身也自然。
3. 继承保留给真正的 is-a 且层级浅（两层左右）的场景；深层级改组合。

**适用边界与例外**

1. 框架要求的继承（异常类、测试基类、ORM 模型）按框架走。
2. 模板方法模式等明确设计可继承，但层级与扩展点要文档化。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can count inheritance depth, but whether it is a true is-a or borrowing one method is a domain judgment.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#total_with_pricer` — total_with_pricer depends only on the Pricer Protocol shape; anything with price_cents injects cleanly, fakes included.
- Compliant: `examples/patterns/extended_rules.py#DiscountedPricer` — DiscountedPricer wraps any Pricer by composition to apply a discount, inheriting nothing.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#DeepPricerHierarchyUnsafe` — DeepPricerHierarchyUnsafe stacks three inheritance layers to reuse pricing, forcing unrelated export/audit methods on the subclass.
- Test: `tests/test_extended_rules.py#test_py_cls_003_protocol_composition`

### PY-TYP-001: 已知类型的调用应满足声明的参数契约

- **English Title**: Calls with Statically Known Types Must Satisfy Declared Parameter Contracts
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第7章 类型注解与公共接口
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下受静态类型检查覆盖的业务函数、模块内部接口及库公共契约调用。
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation.


**正式条款** (`handbook/rules/PY-TYP-001.md`)

**【强制】** 当调用点实参类型在静态分析中已知时，调用必须满足被调函数声明的参数类型契约，并纳入静态类型检查（如 `mypy`）的正常门禁路径；**严禁**在合规业务代码中通过滥用 `Any`、无依据的 `cast(...)` 或无理由的 `# type: ignore` 掩盖参数类型不匹配。

同时，工程实现必须清晰区分三层职责：

1. **类型注解**是供静态检查器、IDE 与阅读者消费的类型信息；
2. **静态类型检查器（如 mypy）**负责在运行前拦截静态可判定的类型违约；
3. **运行期输入校验（见 PY-VAL-001）**负责在外部不可信数据进入内部强类型业务函数前验证结构、精确类型和业务值域。

**适用边界与例外**

1. **第三方无类型存根或动态插件边界**：当不得不与缺少类型存根的第三方库或动态协议交互时，应将不安全类型隔离在极窄的适配层边界内，尽快将结果收窄为 `object` 并按 PY-VAL-001 显式校验，而不是将 `Any` 扩散到核心业务层。
2. **有意测试运行期边界的专用夹具**：像 `fixtures/violations/wrong_argument.py` 这类刻意构造的诊断验收夹具必须放置在专门的验证路径中，与正常业务源码的静态检查路径分离，严禁在业务代码中通过 `# type: ignore` 放行。
3. **精确注释例外要求**：若因检查器已知缺陷确需在某一行使用 `# type: ignore[具体错误码]`，必须同时标明具体错误码、原因说明和复审条件，禁止无错误码的裸 `# type: ignore`。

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
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls.


**正式条款** (`handbook/rules/PY-TYP-002.md`)

**【推荐】** 当函数接收来自外部反序列化（如 `json.loads`）或结构未定的异质载荷时，应优先将变量或入参标注为 `object`（或 `Mapping[str, object]`）而非 `Any`，在入口处通过显式类型收窄与值校验转换为内部强类型对象后再进入核心业务，避免用 `Any`、`cast(...)` 或裸 `# type: ignore` 绕过静态检查。

**适用边界与例外**

1. **受控第三方无类型库适配层**：调用缺少类型存根（stub）的第三方动态库时，可在最小适配器内使用受控动态转换并第一时间校验转换为内部强类型模型。
2. **通用泛型透传**：需要保持输入输出类型关系时，应使用 `TypeVar` / `ParamSpec`（Python 3.12+ 专用项目可用 PEP 695 泛型语法），而不是退化成 `Any`。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- mypy `strict = true` still allows explicit `Any` annotations and `Any` returned from `json.loads` to flow into business code unless explicitly bound to `object`.
- Behavioral tests remain necessary to verify narrowing logic correctly excludes subtleties like `bool` subclasses of `int`.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/api_and_modules.py#extract_positive_box_count` — Accepts `object`, narrows explicitly to `Mapping`, and validates `type(raw_boxes) is int` to exclude booleans and strings.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#extract_boxes_skipping_bool_check` — Incomplete narrowing via `isinstance(raw, int)` returns the boolean `True`, which compares equal to 1.
- Test: `tests/test_stage3_foundations.py#test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings`

### PY-TYP-003: 用 Literal、Final、NewType 把取值域与标识类型写进类型

- **English Title**: Encode Value Domains and Identifier Types with Literal, Final, and NewType
- **Level**: Reference (`【参考】`) | **Chapter**: 第7章 类型注解与公共接口
- **Scope**: `Python 3.11–3.15` | **Applicability**: 取值集合封闭、常量不想被误改、同为 str/int 的不同标识容易传错的地方；外部动态取值不用 Literal 锁死。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs.


**正式条款** (`handbook/rules/PY-TYP-003.md`)

**【参考】** 用 Literal、Final、NewType 把取值域与标识类型写进类型。

1. 取值集合封闭时用 `Literal["open", "done"]`，拼错在静态检查期就暴露，不等运行时。
2. 模块常量标 `Final`，防误改也防误读为可配置项。
3. 同为 str/int 的不同标识（用户 ID、订单 ID）用 `NewType` 区分，传错参数静态检查直接拦。

**适用边界与例外**

1. 取值来自外部配置/动态扩展时不用 Literal 锁死，改运行时校验。
2. 内部小脚本可省略 NewType，公共接口优先。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Type checkers enforce Literal/NewType, but whether a value set is truly closed or ids deserve distinction is a human call.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#status_label` — status_label takes Literal[open, paid, shipped], so a misspelled status fails type checking instead of runtime.
- Compliant: `examples/patterns/extended_rules.py#greeting_for_user` — NewType keeps user and order ids apart statically.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#status_label_unsafe` — status_label_unsafe accepts any string, so a typo like paied silently falls into the unknown branch.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#greeting_for_id_unsafe` — Counterexample for PY-TYP-003: order id passes where user id belongs.
- Test: `tests/test_extended_rules.py#test_py_typ_003_literal_status`

### PY-VAL-001: 外部输入进入业务逻辑前必须按契约校验

- **English Title**: Validate External Inputs Against Explicit Contracts Before Business Logic
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第8章 类型收窄与输入校验
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有接收文件、JSON、网络请求、环境变量或命令行等外部不可信数据的系统入口与解析边界。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone.


**正式条款** (`handbook/rules/PY-VAL-001.md`)

**【强制】** 所有来自外部边界（文件、JSON/YAML/CSV、HTTP/RPC 报文、消息队列、环境变量或命令行）的数据，在进入内部业务逻辑之前，**必须**依据明确约定的数据契约完成结构、类型与业务值域的显式运行期校验，并将通过校验的结果转换为清晰的内部强类型对象后再向下游传递。

以本手册配套的补货单逐行导入契约（凌霄版样板工程决策）为例：

- `sku`：必填，非空、非纯空白且不含孤立 Unicode 代理项（`U+D800..U+DFFF`）的合法 Unicode 字符串（支持中文及合法扩展 Unicode 字符）；
- `boxes`：必填，严格内置正整数，且落在样板业务上限范围内（`1 <= boxes <= 1_000_000`），明确拒绝缺失字段、`None`、`True`、`False`、字符串 `"3"`、浮点数 `3.0`、`0`、负整数、超上限整数及其他不符合契约的对象；
- JSON 解析边界同时拒绝非标准数值常量（`NaN`、`Infinity`、`-Infinity`）、同一对象内重复键及超出解释器安全位数限制的整数；本样板不额外规定跨解释器统一的固定 JSON 嵌套深度上限——当某解释器解析器因递归深度限制抛出 `RecursionError`（例如在 CPython 3.11 解析 2500 层嵌套数组时），单条记录会被隔离为 `invalid_json` 且不影响后续合法记录；当解析器成功解析（例如 CPython 3.14 / 3.15）且对象必填业务字段（`sku`、`boxes`）合规时，未知额外字段按前向兼容约定忽略；
- 校验失败时必须返回可观察、稳定的错误结果或明确异常，**严禁**执行未经契约授权的静默类型转换（例如擅自把 `"3"`、`3.0` 或 `True` 静默转为 `int`），也**严禁**以削弱 CPython 整数位数保护或全局递归上限来回避异常输入。

**适用边界与例外**

1. **不要把 `type(value) is int` 推广为所有 Python 代码的通用类型检查写法**：在 Python 面向对象与鸭子类型设计中，`isinstance(...)` 与 `collections.abc` 协议通常是更合理的多态判断方式。`type(value) is int` 在此处属于针对 JSON 严格内置整数边界的**专项工程写法**，用于明确排除 `bool` 以及非内置整数子类；在其他确实需要兼容合法 `int` 子类（如 `IntEnum`）的场景中，可采用 `isinstance(value, int) and not isinstance(value, bool)` 或按协议白名单显式判定。
2. **不要将样板业务上限 `MAX_BOXES_PER_RECORD = 1_000_000` 或解释器递归深度差异推广为通用 Python 规则**：`MAX_BOXES_PER_RECORD` 是本补货单样板结合业务规模与 JSON 序列化安全选定的具体业务边界；不同 CPython 版本（如 3.11 与 3.14/3.15）对超深嵌套 JSON 是否触发 `RecursionError` 存在实现差异，不应把该差异包装成跨版本统一的 Python 语言固定深度行为。若业务协议确需跨版本强制统一嵌套深度上限，应在独立前置解析层显式实现，而非依赖修改 `sys.setrecursionlimit`。
3. **协议明确允许字符串数字或显式转换时**：例如 HTTP 查询参数、CSV 文本列或环境变量天然以字符串传递。若接口契约**明确规定**接受十进制数字字符串，应编写专门的显式解析器（明确处理前后空白、正负号、前导零、科学计数法与格式错误），不得用粗放的隐式转换或吞错替代。
4. **内部已验证对象无需在每层重复防御性重检**：将校验集中在入口适配或领域边界，一旦转换为不可变强类型对象（如 `ReplenishmentRecord`），内部纯业务函数即可信任其契约。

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

### PY-VAL-002: 批量输入校验应聚合报告全部错误，单条命令快速失败

- **English Title**: Aggregate Validation Errors for Batch Input; Fail Fast for Single Commands
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第8章 类型收窄与输入校验
- **Scope**: `Python 3.11–3.15` | **Applicability**: 导入、表单、批量接口这类一次进来很多条的校验；单条命令和安全校验反过来要快速失败。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe.


**正式条款** (`handbook/rules/PY-VAL-002.md`)

**【推荐】** 批量输入校验应聚合报告全部错误，单条命令快速失败。

1. 导入、表单、批量接口的校验聚合全部字段/行错误后一次返回，用户改一轮而不是挤牙膏式报错。
2. 单条命令、状态转移、安全校验快速失败：第一个错误即停，不继续执行后续步骤。
3. 聚合错误带定位（行号、字段名、原因），上限截断并注明总数，防错误列表本身撑爆响应。截断上限本身要校验（至少 1），恰好报满上限不算截断、别误报；纯空白字符串按空值处理。

**适用边界与例外**

1. 错误间有依赖（前错导致后判无意义）时先报前置错误。
2. 超大批量可流式报告错误文件而非内存聚合。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether errors depend on each other or where to cap aggregation; streaming vs in-memory depends on volume.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#validate_rows` — validate_rows collects every row's sku and qty problems with row numbers; truncation notes the real total, and exactly hitting the cap is not truncation.
- Compliant: `examples/patterns/extended_rules.py#apply_single_command` — Single command: fail fast, nothing half-applied.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#validate_rows_unsafe` — validate_rows_unsafe returns at the first bad row, forcing users into fix-one-reimport-one cycles.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#apply_single_command_unsafe` — Counterexample for PY-VAL-002: state touched before validation.
- Test: `tests/test_extended_rules.py#test_py_val_002_aggregate_errors`

### PY-EXC-001: 在异常边界转换为领域异常时必须显式保留或裁决原始原因链

- **English Title**: Explicitly Preserve or Decide Exception Chaining When Translating to Domain Errors
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第9章 异常处理与错误模型
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有在 `except` 处理器内将底层异常转换为领域异常或公共接口异常的边界模块。
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`.


**正式条款** (`handbook/rules/PY-EXC-001.md`)

**【强制】** 在 `except` 代码块内将底层技术异常（如 JSON 解码、文件 I/O、数据库驱动或第三方 SDK 异常）转换为新的领域异常或公共接口异常时，**必须**显式使用 `from` 子句明确异常链语义（此项显式裁决属于凌霄版工程约定，Python 语言本身允许省略 `from`），**禁止**省略 `from` 裸抛新异常：

1. **默认显式保留原因链**：使用 `raise DomainError(...) from exc`，将原始异常绑定到 `__cause__`，使调用方、测试和排障堆栈能准确区分“有意转译的直接原因”与“处理异常期间隐式串联的上下文”；
2. **仅在有明确边界脱敏或语义替换理由时使用 `from None`**：当底层异常消息包含敏感输入（如含密钥或配置原值的解析报错）且不希望在默认异常回溯展示中串联该上下文时，显式写 `raise PublicError(...) from None`。需注意 `from None` 只是将 `__suppress_context__` 设为 `True` 以抑制默认 traceback 展示，**并不会清除对象上的 `__context__` 属性**，对外边界仍严禁直接序列化异常对象或自动采集含敏感局部变量的帧；
3. **不转换异常类型时原地重抛**：仅需记录或释放资源后继续传播原异常，直接写 `raise`（或借助 Python 3.11+ 的 `exc.add_note(...)` 附加上下文后 `raise`），而非新建包装异常。

**适用边界与例外**

1. **非 `except` 分支主动抛出的业务校验异常**：如上例中 `if not isinstance(payload, dict): raise ReplenishmentParseError(...)` 并非在捕获底层异常时转换，自然无需 `from` 子句且 `__cause__` 应为 `None`。
2. **安全边界与敏感信息隔离（`from None`）**：当捕获的底层异常消息可能含明文口令、配置原值或内部敏感信息，且该异常将越过边界进入日志或外部展示时，应使用 `raise SafeDomainError(...) from None` 抑制默认回溯串联（同时不得把敏感原值拼进新异常消息；并牢记 `__context__` 在对象上仍可被反射读取，外部接口不得序列化异常对象内部字段，详见 PY-SEC-001）。
3. **无须更换异常类型时优先不包装**：如果在中间层只需补充行号或批号说明，优先调用 `exc.add_note(f"line={line_number}")`（Python 3.11+）后直接 `raise`，避免多层无意义套娃包装。

**Tool Support**:
- `ruff` (`B904`, `configured`): Ruff 0.17.7 B904 Checks each translation without an explicit cause in the two exception handlers.

**Blind Spots (Must Check Manually / In Tests)**:
- Static checks only verify presence of a `from` clause and cannot judge whether a boundary requires `from exc` versus redacting via `from None`, nor whether domain context is accurate and secret-free.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/core_patterns.py#parse_order_payload_strict` — Translates `json.JSONDecodeError` and `ValueError` into `ReplenishmentParseError` via `raise ... from exc`, preserving explicit `__cause__`.
- Counterexample / Violation: `fixtures/violations/exception_chain.py#parse_order_payload_loses_cause` — Raises `ReplenishmentParseError(...)` inside `except` without `from exc`, leaving `__cause__` as `None`.
- Test: `tests/test_rule_py_exc_001.py#test_compliant_parse_order_payload_succeeds_for_valid_input`
- Test: `tests/test_rule_py_exc_001.py#test_compliant_translation_preserves_explicit_json_and_validation_causes`
- Test: `tests/test_rule_py_exc_001.py#test_counterexample_omits_from_clause_and_leaves_cause_none`
- Test: `tests/test_rule_py_exc_001.py#test_compliant_parser_reuses_strict_json_contract_for_duplicate_keys_and_nan`

### PY-EXC-002: 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号

- **English Title**: Forbid Bare `except:` Clauses and Silent Suppression of Business Errors or Control Signals
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第9章 异常处理与错误模型
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有业务异常处理、边界兜底与资源清理代码。
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup.


**正式条款** (`handbook/rules/PY-EXC-002.md`)

**【强制】** **严禁**编写裸 `except:` 子句，也**严禁**以 `except BaseException:` 或无边界 `except Exception: pass` 静默吞掉业务异常或系统控制信号（`KeyboardInterrupt`、`SystemExit`、`asyncio.CancelledError`）。异常处理必须尽量缩小 `try` 范围并只捕获预期可恢复的具体异常类型。

**适用边界与例外**

1. **资源清理与事务回滚后原样重抛（合法 `except BaseException:`）**：当需要在**所有**异常路径（包括 `KeyboardInterrupt` 或取消）下执行数据库 `ROLLBACK`、删除半写入临时文件或关闭刚打开的连接句柄时，允许使用 `except BaseException:` 执行清理并在末尾无条件执行裸 `raise` 原样重抛（例如 `examples/patterns/sqlite_transactions.py` 与 `examples/patterns/resources_and_io.py` 中的 `write_text_atomic_utf8`）。
2. **CLI 最外层退出码边界**：CLI 入口可专门捕获 `argparse` 触发的 `SystemExit` 转换为约定整数退出码，或捕获 `Exception` 写 `stderr` 并返回非零码，但绝不应静默吞错返回 `0`。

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

### PY-EXC-003: 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试

- **English Title**: Domain Exceptions Form a Hierarchy: One Base to Catch, Subtypes for Retryability
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第9章 异常处理与错误模型
- **Scope**: `Python 3.11–3.15` | **Applicability**: 跨模块的公共接口和要重试的调用链；小工具可直接用标准异常，编程错误不要包装成领域异常。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed.


**正式条款** (`handbook/rules/PY-EXC-003.md`)

**【推荐】** 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试。

1. 项目定义领域异常基类，业务错误继承它；边界层统一捕获基类转换响应，不满天飞裸 `ValueError`/`RuntimeError`。
2. 瞬时失败（超时、限流、连接重置）与永久失败（校验、权限、不存在）在类型上区分，重试逻辑只对瞬时类生效。
3. 异常携带机器可读字段（错误码、实体 ID），文案给人看、字段给程序判断。

**适用边界与例外**

1. 小工具可直接用标准异常，但跨模块公共接口建议领域异常。
2. 编程错误（TypeError 等）不包装成领域异常，让它暴露。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell which failures deserve retries; error-code design depends on how callers react.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#DomainError` — DomainError is the catch-all base; TransientError marks itself retryable with a code, so callers branch on fields, not message text.
- Compliant: `examples/patterns/extended_rules.py#PermanentError` — Retrying will not help (validation, permission).
- Compliant: `examples/patterns/extended_rules.py#should_retry` — Retry decided by type, never by message text.
- Compliant: `examples/patterns/extended_rules.py#domain_error_fields` — Boundary conversion reads fields, not prose.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#raise_bare_unsafe` — raise_bare_unsafe raises a bare RuntimeError saying 'something failed', leaving callers unable to decide on retries.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#should_retry_unsafe` — Counterexample for PY-EXC-003: retry decided by matching prose.
- Test: `tests/test_extended_rules.py#test_py_exc_003_exception_hierarchy`
