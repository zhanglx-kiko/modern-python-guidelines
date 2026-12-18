# PY-FUN-002 循环内构建延迟执行的闭包时必须显式捕获当次迭代值

## 规则元数据

```toml
id = "PY-FUN-002"
title_zh = "循环内构建延迟执行的闭包时必须显式捕获当次迭代值"
title_en = "Explicitly Capture Per-Iteration Values When Building Deferred Closures Inside Loops"
level = "mandatory"
level_zh = "强制"
chapter_number = 5
chapter_zh = "第5章 函数、参数与调用语义"
chapter_en = "Chapter 5 · Functions, Parameters, and Call Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有在 `for`/`while` 循环或推导式中构造并在循环结束后（或异步/事件回调时机）延迟调用的闭包函数与 lambda。"
applicability_en = "Applies across Python 3.11–3.15 to functions and lambdas constructed inside loops or comprehensions that are invoked after the iteration advances."
summary_en = "Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters)."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "当前仓库 pyproject.toml 基础 Ruff 规则集尚未启用 B023（已记录为候选规则），故当前通过行为测试与人工评审把关。",
  "即便启用 Ruff B023，也无法自动区分“有意的共享状态延迟绑定”与“无意的循环变量误捕获”，且难以覆盖跨多层嵌套间接赋值的复杂闭包。",
]
not_covered_en = [
  "Ruff B023 is recorded as a candidate rule and is not enabled in the current repository baseline pyproject.toml; enforcement currently relies on behavioral tests and code review.",
  "Even when Ruff B023 is enabled, static analysis cannot reliably distinguish intentional late binding to shared live state from accidental loop-variable capture across indirect assignments.",
]

[[automation.tools]]
tool = "ruff"
codes = ["B023"]
config_status = "candidate"
diagnostic_fixture = "fixtures/counterexamples/stage2_rule_gaps.py"
diagnostic_symbol = "build_sku_dispatchers_late_binding"
scope_note_zh = "Ruff 0.17.7 提供候选规则 B023（function-uses-loop-variable），当前仓库未在 pyproject.toml 中启用，后续扩展静态规则集时可评估纳入。"
scope_note_en = "Ruff 0.17.7 provides candidate rule B023 (`function-uses-loop-variable`); it is not yet enabled in pyproject.toml and remains a candidate for future static gate expansion."

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "make_sku_dispatcher"
description_zh = "通过独立工厂函数参数为每次迭代创建隔离作用域，捕获当次 `sku` 且保持返回回调签名干净。"
description_en = "Uses a dedicated factory function parameter to create a per-iteration scope capturing `sku` without polluting the returned callback signature."

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "build_sku_dispatchers"
description_zh = "在循环/推导式中调用 `make_sku_dispatcher(sku)` 批量构造彼此独立的延迟派发回调。"
description_en = "Builds independent per-SKU deferred dispatch callbacks by invoking `make_sku_dispatcher(sku)` per iteration."

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "build_sku_dispatchers_with_partial"
sync_in_doc = false
description_zh = "展示使用标准库 `functools.partial` 绑定顶层函数首参数的等价合规写法。"
description_en = "Demonstrates the equivalent `functools.partial` binding approach for top-level functions."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "build_sku_dispatchers_late_binding"
description_zh = "在 `for sku in skus:` 内定义直接引用自由变量 `sku` 的闭包，延迟调用时所有回调都只读到最后一个 SKU。"
description_en = "Defines a closure referencing the loop variable `sku` directly inside `for sku in skus:`, causing all deferred callbacks to observe only the last SKU."

[[tests]]
path = "tests/test_rule_py_fun_002.py"
symbol = "test_late_binding_counterexample_all_callbacks_read_last_sku"
description_zh = "证明延迟绑定反例创建的全部回调在循环结束后调用都错误返回最后一个 SKU。"

[[tests]]
path = "tests/test_rule_py_fun_002.py"
symbol = "test_compliant_factory_captures_each_iteration_sku_independently"
description_zh = "证明工厂函数合规方案在正序、逆序与重复延迟调用及不同箱数输入下均绑定各自 SKU。"

[[tests]]
path = "tests/test_rule_py_fun_002.py"
symbol = "test_compliant_partial_alternative_and_empty_input"
description_zh = "验证 `functools.partial` 替代方案及空输入边界。"

[[sources]]
title = "Python 3.15 FAQ — Why do lambdas defined in a loop with different values all return the same result?"
url = "https://docs.python.org/3.15/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "Python 官方编程 FAQ 解释循环闭包按名称延迟查表机制以及捕获绑定方式。"

[[sources]]
title = "Python 3.15 Standard Library — functools.partial"
url = "https://docs.python.org/3.15/library/functools.html#functools.partial"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方标准库偏函数文档，适用于将具名函数的部分参数按迭代值冻结绑定。"

[[sources]]
title = "Ruff Rule B023 — function-uses-loop-variable"
url = "https://docs.astral.sh/ruff/rules/function-uses-loop-variable/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "结合 Ruff 0.17.7 CLI (`ruff rule B023`) 核实该候选规则覆盖范围与建议方案。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Prefer Factory Functions or partial Over Default-Arg Signature Leaks"
ref = "examples/patterns/core_patterns.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程决策：对外或带严格静态签名的延迟回调优先采用工厂函数或 functools.partial，避免默认参数绑定污染公开函数签名。"
```

---

## 规则正文

**【强制】** 在 `for` / `while` 循环或推导式中构造会在后续时机（循环结束后、事件回调、异步调度或注册表分发）才调用的嵌套函数或 `lambda` 时，若该闭包预期使用**当次迭代的值**，必须显式将该值绑定到独立作用域或冻结参数中，**严禁**直接引用共享的循环变量。

推荐按场景选择以下合规方案：

1. **显式工厂函数（公共/受类型约束回调首选）**：抽出接受当次迭代值的独立工厂函数（如 `make_sku_dispatcher(sku)`），利用每次函数调用自然创建独立词法作用域，保持返回回调的公开签名干净无多余形参；
2. **`functools.partial`**：当回调逻辑已是顶层具名函数（如 `format_sku_dispatch(sku, boxes)`）时，用 `partial(format_sku_dispatch, sku)` 直接冻结迭代参数；
3. **默认参数绑定（仅限极简内部私有局部闭包）**：写成 `lambda boxes, _sku=sku: ...` 虽然能利用定义期求值固定值，但会向回调签名暴露额外可选参数，影响对外契约与静态类型清晰度，不建议作为公共回调接口首选。

---

## 设计理由

1. **Python 词法作用域机制**：Python 的 `for` / `while` 循环体**不创建**独立作用域；循环变量在整个外层函数帧中只有一个 cell 绑定槽，闭包捕获的是该 cell 的引用而非当轮值的快照。当循环跑完后，cell 中保存的是最后一次迭代赋入的值。
2. **线上延迟触发极易造成批量错单**：在批量注册补货回调、路由处理函数、定时任务或延迟告警器时，若只测试单个元素（1 条 SKU）完全暴露不出问题；一旦输入 2 条以上 SKU，所有回调都会对最后一个 SKU 重复执行，造成严重错单或漏发。
3. **工厂函数与默认参数绑定的取舍**：很多老教程习惯写 `def dispatch(boxes: int, sku: str = sku):`，但这改变了函数的对外调用签名，调用方意外传入第二个位置参数也不会报 `TypeError`。通过独立工厂函数或 `functools.partial` 既干净又完全符合 `Callable[[int], str]` 严格类型契约。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `build_sku_dispatchers_late_binding`）。传入 `["A001", "B002", "C003"]` 生成 3 个回调后依次传入箱数 `1, 2, 3`，结果全部错误输出 `"C003:1"`、`"C003:2"`、`"C003:3"`。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#build_sku_dispatchers_late_binding -->
```python
def build_sku_dispatchers_late_binding(
    skus: Iterable[str],
) -> list[Callable[[int], str]]:
    """Counterexample for PY-FUN-002: loop closure reads the final loop variable value.

    Every callback looks up the shared ``sku`` cell when invoked later, so all
    callbacks end up reporting only the last SKU from the loop.
    """
    callbacks: list[Callable[[int], str]] = []
    for sku in skus:

        def dispatch(boxes: int) -> str:
            return f"{sku}:{boxes}"

        callbacks.append(dispatch)
    return callbacks
```

---

## 合规正例

源码位置：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（函数 `make_sku_dispatcher` 与 `build_sku_dispatchers`；同文件另含 `build_sku_dispatchers_with_partial` 示例）。每次迭代调用 `make_sku_dispatcher(sku)` 创建独立作用域，每个回调在任意延迟顺序下都精确输出对应 SKU。

<!-- sync-code: examples/patterns/core_patterns.py#make_sku_dispatcher -->
```python
def make_sku_dispatcher(sku: str) -> Callable[[int], str]:
    """Create a deferred dispatch callback bound to a single SKU value.

    Ref: PY-FUN-002. Capturing ``sku`` in an explicit factory call creates a
    dedicated scope per iteration while keeping the returned callback signature clean.
    """

    def dispatch(boxes: int) -> str:
        return f"{sku}:{boxes}"

    return dispatch
```

<!-- sync-code: examples/patterns/core_patterns.py#build_sku_dispatchers -->
```python
def build_sku_dispatchers(skus: Iterable[str]) -> list[Callable[[int], str]]:
    """Build per-SKU deferred dispatch callbacks with explicit value capture.

    Ref: PY-FUN-002. Delegates each iteration to ``make_sku_dispatcher`` so every
    callback retains its own SKU even when invoked after the loop finishes.
    """
    return [make_sku_dispatcher(sku) for sku in skus]
```

---

## 适用边界与例外

1. **不禁止所有有意的延迟绑定**：当闭包在设计上就是为了读取外层某个持续演进的共享状态（例如动态读取最新配置版本号、重试循环中的共享统计计数器或递归/互递归函数名绑定）时，延迟绑定本身是合法的语言特性，但应避免将其与循环迭代变量混用，并在注释中清晰说明共享状态语义。
2. **当轮迭代内立即同步消费且不逃逸的闭包**：例如在循环内部调用 `sorted(batch, key=lambda item: item.priority + offset)`，该 `lambda` 在当轮结束前已执行完毕且不会被保存供后续调用，不存在跨轮变量污染风险。

---

## 检查工具与覆盖边界

- **工具映射**：当前仓库处于 `coverage = "manual"`（`requires_human_review = true`）；Ruff `B023`（`function-uses-loop-variable`）已在元数据中登记为 **`candidate`** 候选检查项，尚未写入当前基线 `pyproject.toml`。
- **覆盖边界**：即便后续项目开启 Ruff `B023`，仍需人工评审识别正当例外，并依靠至少包含 2 个以上元素的多输入延迟调用行为测试锁定正确性。

---

## 对应自动化测试

- [`tests/test_rule_py_fun_002.py`](../../tests/test_rule_py_fun_002.py)：验证延迟绑定反例全部读到最后一个 SKU、工厂函数在正序/逆序/重复调用及不同箱数下的正确绑定、`functools.partial` 方案以及空输入边界。

---

## 权威来源

- [Python 3.15 FAQ — Late binding closures in loops](https://docs.python.org/3.15/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — functools.partial](https://docs.python.org/3.15/library/functools.html#functools.partial)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Ruff Rule B023 — function-uses-loop-variable](https://docs.astral.sh/ruff/rules/function-uses-loop-variable/)（`tool-docs`，核验日期：`2026-12-16`）
- 凌霄版工厂函数与偏函数优先决策：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
