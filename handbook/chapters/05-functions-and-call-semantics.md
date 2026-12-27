# 第5章 函数、参数与调用语义

> **本章关联正式规则**：
> - [PY-FUN-001 避免默认参数导致意外共享可变状态](../rules/PY-FUN-001.md)（【强制】，Ruff `B006` 局部覆盖）
> - [PY-FUN-002 循环内构建延迟执行的闭包时必须显式捕获当次迭代值](../rules/PY-FUN-002.md)（【强制】，Ruff `B023` 已启用并核对诊断位置）
> - [PY-FUN-003 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘](../rules/PY-FUN-003.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 函数是一等公民，支持灵活的默认参数、关键字参数、闭包与装饰器，但“定义期求值”与“运行期查表”的不对称语义常常制造隐蔽缺陷：

1. **默认参数只在 `def` 执行时求值一次**：把 `[]`/`{}` 写成默认参数导致跨调用状态串污；把 `datetime.now()` 写成默认参数导致整个服务生命周期里所有默认时间戳停留在进程启动那一刻。
2. **循环内创建闭包发生延迟绑定**：批量注册补货回调、事件处理器或异步任务时，所有回调共享同一个循环变量单元，真正调用时全部读取最后一轮的 SKU。
3. **长位置参数列表难以安全演进**：调用方按位置传入 5–6 个同类型参数，增删或调序后静默传错值。
4. **手写装饰器丢失元数据与签名**：忘记使用 `@functools.wraps(func)` 导致 `__name__`、`__doc__`、测试发现或框架依赖注入失效。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 全版本通用函数、方法、回调与装饰器设计。
- **核心语言事实**：
  - 默认参数表达式在 `def` 定义执行时求值一次并存放在 `__defaults__`/`__kwdefaults__` 中；
  - 闭包捕获的是外层作用域的**变量槽（cell）**而非创建瞬间的对象快照，变量值在闭包真正被调用时才按名称查找。

---

## 3. 核心工程决策

### 3.1 默认值求值时机与可变默认参数（关联 `PY-FUN-001`）

1. **不要使用可变容器作独立默认状态**：使用 `items: list[int] | None = None` 并在函数体内用显式 `if items is None: items = []` 初始化，**不要写成 `items or []`**（否则调用方显式传入的空列表 `[]` 会因假值被替换而丢失对象身份）。对原地追加接口，测试要对空列表和非空列表都断言 `result is supplied`。有意共享时将状态交给具名对象管理，写明并发和清理策略。完整条款与 `B006` 工具盲区见 **[PY-FUN-001](../rules/PY-FUN-001.md)**。
2. **不要使用动态计算结果作默认参数**：`def record_event(at: datetime = datetime.now(timezone.utc)):` 会在模块导入时固定时间戳。正确做法同样是 `at: datetime | None = None`，在函数体内部按需调用时钟（或注入时钟回调）。
3. **不可变默认对象安全可用**：`None`、`()`、`frozenset()`、`0`、`""` 或只读哨兵 `_UNSET = object()` 不会因跨调用共享产生写污染。

### 3.2 位置参数、仅关键字参数（`*`）与仅位置参数（`/`）

1. **多于 2–3 个参数或含布尔开关/超时选项时，优先使用仅关键字参数（`*`）**：
   - 形式：`def import_lines(lines: Iterable[str], *, source: str = "<memory>", strict: bool = True) -> ImportReport:`。
   - 收益：调用点必须写出 `strict=True`，极大提升可读性；未来在 `*` 后新增可选参数不会破坏任何既有调用方。
2. **何时使用仅位置参数（`/`）**：编写对外公共库 API 时，如果某个前置参数的名字本身不应成为调用方契约（例如 `def parse(raw_line: str, /)`，方便未来把 `raw_line` 重命名为 `text` 而不破坏关键字调用方），或函数接收 `**kwargs` 且要避免参数名与用户键冲突时，可使用 `/` 限定。日常业务代码不必滥用 `/`。
3. **审慎使用 `*args` 与 `**kwargs`**：除非编写通用装饰器、透传适配层或明确的可变聚合函数（如 `min(*values)`），业务函数应声明具名且带完整类型注解的形参。把 `**kwargs: Any` 当“万能参数袋”会同时摧毁 IDE 补全、mypy 静态检查与接口自解释性。

### 3.3 闭包延迟绑定与循环变量捕获（关联 `PY-FUN-002`）

Python 中循环体（`for` / `while`）**不会**为每次迭代创建新的词法作用域。循环变量在整个外层函数作用域中只有一个绑定槽，每轮迭代只是把新对象重新绑定到同一个名称上。

因此，在循环里定义的 `def` 或 `lambda` 如果被收集起来留到循环结束后才调用（如事件回调、路由处理器、按钮动作、延迟任务），所有闭包查找的都是同一个变量槽，结果全部读到**最后一轮迭代的终值**。

**三种常见修复方案的工程取舍**：
1. **显式工厂函数（默认推荐）**：抽离独立函数 `make_sku_dispatcher(sku: str) -> Callable[[int], str]`，利用每次函数调用自然创建独立局部作用域来绑定 `sku`。优点是返回的回调签名干净（不暴露多余默认参数），可读性与类型注解最清晰。
2. **`functools.partial`**。样例用 `partial(format_sku_dispatch, sku)` 绑定当前 SKU，调用时再传箱数。绑定可变对象时保存的是引用，若要记录当时的值，先取快照。
3. **默认参数绑定（`def fn(boxes: int, _sku: str = sku)`）**：利用默认参数在定义期求值一次的特性固定当次值。适合极短的内部局部 lambda，但**缺点是会污染回调函数的公开签名**（调用方可能误传第二个位置参数，静态类型 `Callable[[int], str]` 也可能与签名多出的参数产生摩擦），因此不建议用于对外回调。

**正当例外**：当闭包**有意**读取循环结束后或后续动态变更的共享状态，或者闭包在**当前迭代内部就被立刻同步调用并丢弃**（如 `items.sort(key=lambda x: ...)`），不存在延迟跨轮误捕获风险。完整条款、正反例与测试见 **[PY-FUN-002](../rules/PY-FUN-002.md)**。

### 3.4 装饰器与元数据保留

编写函数装饰器时，必须遵守三条底线：
1. 内层包装函数加上 `@functools.wraps(func)`，保留原函数的 `__name__`、`__qualname__`、`__doc__`、`__annotations__` 与 `__wrapped__`；
2. 保持原函数静态类型签名（使用 `typing.ParamSpec` 与 `TypeVar`，避免把装饰器返回值退化为 `Callable[..., Any]`）；
3. 装饰器本身应避免隐蔽改变返回值语义或吞掉被装饰函数的异常。

### 3.5 返回值契约与上下文管理器适用场景

1. **保持单一清晰的返回语义**：避免同一个函数有时返回 `ReplenishmentRecord`、有时返回 `list[ReplenishmentRecord]`、有时返回 `dict` 报错、有时又返回 `None`。如果函数可能返回结果或结构化错误（如 [`parse_replenishment_line`](../../examples/replenishment/importer.py) 返回 `ReplenishmentRecord | ImportErrorRecord | None`），每个分支的含义必须在签名和文档中写死，且调用方必须显式分支收窄。
2. **避免在函数末尾混合“显式 `return val`”与“隐式落出返回 `None`”**：所有路径应显式 `return`，让 `mypy` 的 `return` 检查覆盖完整分支。
3. **何时用上下文管理器替代成对函数**：凡是存在“获取/释放”“进入/退出”“开始/提交或回滚”成对生命周期的操作，优先封装为上下文管理器（类实现 `__enter__`/`__exit__` 或 `@contextlib.contextmanager`），不要寄希望于调用方记住在每个出口手动调用 `close()` 或 `release()`（详见 [第10章](./10-logging-context-and-resources.md)）。

---

## 4. 实战案例

### 4.1 案例一：可变默认参数共享污染（`PY-FUN-001`）

- 违规源码 [`fixtures/violations/mutable_default.py`](../../fixtures/violations/mutable_default.py)（`collect_boxes_violation`）在连续两次省略 `items` 调用时返回同一列表对象并篡改前一次结果，Ruff `B006` 精确拦截；
- 反例源码 [`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py)（`collect_boxes_truthy_fallback`）证明 `items or []` 能绕过 `B006` 却破坏显式空列表身份；
- 合规源码 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（`collect_box_quantities`）与测试 [`tests/test_rule_py_fun_001.py`](../../tests/test_rule_py_fun_001.py) 完整验证。

### 4.2 案例二：批量创建补货回调全部读取最后一个 SKU（`PY-FUN-002`）

- 反例源码 [`fixtures/violations/late_binding.py`](../../fixtures/violations/late_binding.py) 中的 `build_sku_dispatchers_late_binding` 在 `for sku in skus:` 内定义 `def dispatch(boxes: int) -> str:` 并直接引用自由变量 `sku`。当传入 `["A001", "B002", "C003"]` 后依次触发 3 个回调，结果全部输出 `"C003:..."`；
- 合规源码 [`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py) 中的 `make_sku_dispatcher` 与 `build_sku_dispatchers` 通过独立工厂函数在每次迭代中绑定当次 `sku`，使每个回调在任意延迟时刻调用都稳定绑定各自 SKU；
- 自动化测试 [`tests/test_rule_py_fun_002.py`](../../tests/test_rule_py_fun_002.py) 对比验证了延迟绑定错误、工厂函数方案与 `functools.partial` 方案的真实运行结果。

---

## 5. 工具覆盖与验证边界

| 规则 / 检查主题 | 当前仓库配置状态 | 自动化盲区（需测试与人工评审） |
| --- | --- | --- |
| [PY-FUN-001](../rules/PY-FUN-001.md) 可变默认参数 | **已配置** Ruff `B006`（局部覆盖） | 不可变注解参数（`Sequence[int] = []`）、模块级变量默认、`items or []` 身份丢失 |
| [PY-FUN-002](../rules/PY-FUN-002.md) 闭包延迟绑定 | **人工 + 行为测试**；Ruff `B023` 已在根仓启用，已在下游新项目配置模板 [`configs/new-project.pyproject.toml`](../../configs/new-project.pyproject.toml) 中提供 | 即使启用 `B023`，仍无法完整判断跨多层嵌套的动态赋值、有意延迟绑定例外或对象属性变动 |
| `datetime.now()` 默认参数、装饰器签名丢失 | Ruff `B008`（未启用）/ mypy `ParamSpec` 部分辅助 | 业务语义契约与上下文所有权必须靠测试与评审 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-FUN-001](../rules/PY-FUN-001.md) · [PY-FUN-002](../rules/PY-FUN-002.md) · [PY-FUN-003](../rules/PY-FUN-003.md)
- [第6章 类、数据模型与组合设计](./06-classes-and-data-models.md)：`dataclass` 中用 `field(default_factory=list)` 解决类默认可变状态。
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：上下文管理器与资源释放。

---

## 7. 权威来源

- [Python 3.15 Language Reference — Function definitions](https://docs.python.org/3.15/reference/compound_stmts.html#function-definitions)（`python-language-reference`，核验日期：`2026-12-16`）
- [Python 3.15 FAQ — Why do lambdas defined in a loop with different values all return the same result?](https://docs.python.org/3.15/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — functools (`wraps`, `partial`)](https://docs.python.org/3.15/library/functools.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Ruff Rule B006 — mutable-parameter-default](https://docs.astral.sh/ruff/rules/mutable-parameter-default/) 与 [Ruff Rule B023 — function-uses-loop-variable](https://docs.astral.sh/ruff/rules/function-uses-loop-variable/)（`tool-docs`，结合 Ruff 0.17.7 CLI 核验，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 函数签名中是否出现可变默认参数或定义期求值的动态调用（如 `datetime.now()`、`uuid4()`）？
2. 使用 `param: list[T] | None = None` 时，函数体内是否是显式 `is None` 而非 `param or []`？
3. 循环体内定义的 `def`、`lambda` 或回调注册是否引用了循环变量且在循环外延迟调用？
4. 超过 3 个可选参数或包含布尔标志的公共函数是否通过 `*` 强制关键字调用？
5. 自定义装饰器是否使用了 `@functools.wraps` 并通过 `ParamSpec` 保持了原函数类型签名？

---

## 补充：常用写法与取舍

算优惠价的函数里顺手读了配置、取了 `datetime.now()`、还写了日志。平时没事，一到月底跨月那天测试就红——优惠券过期判断跟真实日期绑死了，半夜的 CI 红一次，第二天早上又自己好了，这种 flaky 最磨人。把判断和计算抽成纯函数，时间、随机数都当参数传进来，IO 留在边缘的薄适配层。定位问题时也省事：先分清是算错了还是读写错了，排查范围直接小一半。

但别拆过头。一个只有几十行的一次性脚本，硬分纯核心和适配层就是自找麻烦；参数一个个往里传、传到签名有八个参数时，也该收成一个配置对象了。还有个容易忘的：纯函数测得再全，也证明不了边缘层是对的——数据库的舍入、接口的字段名，照样需要一两条真实的集成测试兜底。

相关正式规则：[PY-FUN-003](../rules/PY-FUN-003.md)。
