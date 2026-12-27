# PY-TST-002 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境

## 规则元数据

```toml
id = "PY-TST-002"
title_zh = "测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境"
title_en = "Tests Must Be Independent: No Shared Mutable State, Order, or Environment Dependence"
level = "recommended"
level_zh = "推荐"
chapter_number = 19
chapter_zh = "第19章 测试与工程质量门禁"
chapter_en = "Chapter 19 · Testing and Quality Gates"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "所有自动化测试，尤其是会并行跑、会按标记筛选跑的套件；只读的昂贵资源会话级共享是例外。"
applicability_en = "All automated tests, especially suites run in parallel or filtered by markers; read-only expensive resources may be session-shared."
summary_en = "Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出测试之间靠文件、数据库行或全局变量偷偷传状态，顺序一变才暴露。",
]
not_covered_en = [
  "Tools cannot see tests passing state through files, DB rows, or globals — it only shows when order changes.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "fresh_cart"
description_zh = "fresh_cart 每次返回新列表，每个测试拿到的是自己那份状态，改了不影响别人。"
description_en = "fresh_cart returns a new list each call, so every test owns its state and cannot pollute others."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "isolated_env"
description_zh = "环境变量在测试内设置并恢复，不污染后面的测试。"
description_en = "Set an env var for one test and restore it after."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "shared_cart_unsafe"
description_zh = "shared_cart_unsafe 返回模块级共享列表，上一个测试往里塞的东西下一个测试还看得见。"
description_en = "shared_cart_unsafe returns a module-level shared list, so leftovers from one test leak into the next."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "set_env_unsafe"
description_zh = "改了环境变量不恢复，后面的测试跟着遭殃。"
description_en = "Counterexample for PY-TST-002: env change leaks into later tests."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_002_independent_state"
description_zh = "往一份状态里加东西后，新取的状态仍是空的，证明两份互不干扰。"

[[sources]]
title = "pytest documentation — fixtures"
url = "https://docs.pytest.org/en/stable/how-to/fixtures.html"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "pytest 文档的 fixture 作用域说明：默认函数作用域就是为隔离，放大作用域要自己担重置责任。"
[agent]
priority = 2
trigger_terms = ["第19章 测试与工程质量门禁", "PY-TST-002", "测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境", "测试隔离", "测试独立", "fixture scope", "测试顺序依赖", "flaky test", "单独跑过一起挂", "测试互相影响", "换顺序就挂", "时好时坏的测试", "测试共享状态", "test isolation"]
preflight_zh = ["先找共享面：模块级可变对象、类变量、写死的临时文件路径、共用的数据库表，逐个确认谁在改它。", "fixture 作用域放大之前先想清共享对象可不可变、要不要每次重置，理由写在代码旁边。"]
required_evidence_zh = ["把相关测试单独跑、倒序跑、并行跑都绿，不靠某个执行顺序才通过。", "随机种子、时钟、环境变量在测试内注入或冻结，换台机器换个时间跑结果一样。"]
stop_conditions_zh = ["测试必须共用一份真实依赖又隔离不出命名空间时停下，先定临时库或随机前缀方案，别靠串行跑掩盖。"]
human_decision_zh = ["昂贵资源共享到什么作用域、集成测试的隔离方式，由负责人结合套件时长拍板。"]
```

---

## 规则正文

**【推荐】** 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境。

1. 每个测试自备数据与状态，禁止靠上一个测试留下的文件、数据库行、全局变量或执行顺序通过。
2. fixture 默认函数作用域；用更高作用域共享时，共享对象必须不可变或每次重置，并写明理由。
3. 时间、随机、网络、环境变量等外部因素在测试内注入或冻结，不读真实时钟与真实服务。

---

## 设计理由

1. 顺序依赖的测试在并行、筛选、重排时随机失败，失败信号失去可信度。
2. 共享可变状态让失败定位变成考古：谁改了它无从追溯。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `shared_cart_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#shared_cart_unsafe -->
```python
def shared_cart_unsafe() -> list[str]:
    """Counterexample for PY-TST-002: module-level shared mutable state."""
    return SHARED_CART
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#set_env_unsafe -->
```python
def set_env_unsafe(name: str, value: str) -> None:
    """Counterexample for PY-TST-002: env change leaks into later tests."""
    import os

    os.environ[name] = value
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `fresh_cart`）。

<!-- sync-code: examples/patterns/extended_rules.py#fresh_cart -->
```python
def fresh_cart() -> list[str]:
    """Return independent state per test. Ref: PY-TST-002."""
    return []
```

<!-- sync-code: examples/patterns/extended_rules.py#isolated_env -->
```python
@contextlib.contextmanager
def isolated_env(name: str, value: str) -> Iterator[None]:
    """Set an env var for one test and restore it after. Ref: PY-TST-002."""
    sentinel = object()
    previous: object = os.environ.get(name, sentinel)
    os.environ[name] = value
    try:
        yield
    finally:
        if previous is sentinel:
            os.environ.pop(name, None)
        else:
            os.environ[name] = str(previous)
```

---

## 适用边界与例外

1. 只读的昂贵资源（如编译产物、静态数据集）可会话级共享，前提是测试不修改它。
2. 集成测试共享真实依赖时用独立命名空间（临时库、随机前缀）隔离。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出测试之间靠文件、数据库行或全局变量偷偷传状态，顺序一变才暴露。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_002_independent_state`：往一份状态里加东西后，新取的状态仍是空的，证明两份互不干扰。

---

## 权威来源

- [pytest documentation — fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)（`tool-docs`，核验日期：`2026-12-27`）
