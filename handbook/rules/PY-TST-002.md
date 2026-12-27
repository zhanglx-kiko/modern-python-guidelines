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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "fresh_cart"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "shared_cart_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_002_independent_state"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "pytest documentation — fixtures"
url = "https://docs.pytest.org/en/stable/how-to/fixtures.html"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-TST-002", "测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境", "第19章 测试与工程质量门禁", "测试隔离", "测试独立", "fixture scope", "测试顺序依赖", "flaky test", "单独跑过一起挂", "测试互相影响", "换顺序就挂", "时好时坏的测试", "测试共享状态", "test isolation"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `fresh_cart`）。

<!-- sync-code: examples/patterns/extended_rules.py#fresh_cart -->
```python
def fresh_cart() -> list[str]:
    """Return independent state per test. Ref: PY-TST-002."""
    return []
```

---

## 适用边界与例外

1. 只读的昂贵资源（如编译产物、静态数据集）可会话级共享，前提是测试不修改它。
2. 集成测试共享真实依赖时用独立命名空间（临时库、随机前缀）隔离。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_002_independent_state` 覆盖合规路径与反例差异。

---

## 权威来源

- [pytest documentation — fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)（`tool-docs`，核验日期：`2026-12-27`）
