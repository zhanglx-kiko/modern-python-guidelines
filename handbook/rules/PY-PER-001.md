# PY-PER-001 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化

## 规则元数据

```toml
id = "PY-PER-001"
title_zh = "性能优化应先测量定位热点，再改并复测，禁止凭感觉优化"
title_en = "Measure Before Optimizing: Profile the Hotspot, Change, Then Re-measure"
level = "recommended"
level_zh = "推荐"
chapter_number = 22
chapter_zh = "第22章 数据工程、性能与内存"
chapter_en = "Chapter 22 · Data Engineering, Performance, and Memory"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change."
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
symbol = "time_call"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "sum_squares_slow_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_per_001_measurement_harness"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — profile / cProfile"
url = "https://docs.python.org/3/library/profile.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-PER-001", "性能优化应先测量定位热点，再改并复测，禁止凭感觉优化", "第22章 数据工程、性能与内存", "性能优化", "热点", "cProfile", "先测量", "哪里最耗时", "性能瓶颈", "先测再优化", "profiling", "耗时分析"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化。

1. 优化前用 `cProfile`、采样 profiler 或分段计时在代表性数据上定位热点，记录基线数字；禁止凭直觉改代码自称优化。
2. 一次改一个变量，改后同条件复测并把前后数字写进提交/评审说明；无收益或伤可读性的改动回退。
3. 先改算法与 IO 次数（复杂度、批量、缓存），再谈微优化；微优化须有测量证据且注释说明。

---

## 设计理由

1. 直觉定位热点命中率低，常见结果是把冷代码改复杂、真热点纹丝不动。
2. 无基线数字的优化无法评审，也无法发现后续回归。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `sum_squares_slow_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#sum_squares_slow_unsafe -->
```python
def sum_squares_slow_unsafe(n: int) -> int:
    """Counterexample for PY-PER-001: quadratic loop nobody measured."""
    total = 0
    for i in range(n):
        for _ in range(n):
            total += i * i
    return total // max(n, 1)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `time_call`）。

<!-- sync-code: examples/patterns/extended_rules.py#time_call -->
```python
def time_call(fn: Callable[[], int], *, repeat: int = 3) -> tuple[int, float]:
    """Run fn and return (result, best seconds). Ref: PY-PER-001."""
    best = float("inf")
    result = 0
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        best = min(best, time.perf_counter() - start)
    return result, best
```

---

## 适用边界与例外

1. 明显的数量级错误（循环里查库、平方算法处理大输入）可直接修，仍补一组前后对比。
2. 延迟敏感路径的已知手法（如预分配）可在设计期采用，验证仍靠测量。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_per_001_measurement_harness` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — profile / cProfile](https://docs.python.org/3/library/profile.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
