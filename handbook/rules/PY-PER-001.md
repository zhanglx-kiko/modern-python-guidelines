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
applicability_zh = "有人喊慢、要动手优化的时候；明显的数量级错误可直接修，但仍要补一组前后对比。"
applicability_en = "When something is called slow and optimization starts; obvious order-of-magnitude errors may be fixed directly but still need before/after numbers."
summary_en = "Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具测不出生产数据分布下的热点，profile 样本代不代表真实负载要人判断。",
]
not_covered_en = [
  "Tools cannot know hotspots under production data distribution; whether a profile sample represents real load is a human call.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "time_call"
description_zh = "time_call 用 perf_counter 多跑几次取最好成绩，给优化前后留一对可比的数字。"
description_en = "time_call runs the callable repeatedly with perf_counter and keeps the best time, giving comparable before/after numbers."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "compare_before_after"
description_zh = "改前改后同条件复测，先核对结果一致再比数字。"
description_en = "Same input, same result, then compare timings."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "sum_squares_slow_unsafe"
description_zh = "sum_squares_slow_unsafe 是个没人测过的平方级循环，凭感觉优化很容易改错地方。"
description_en = "sum_squares_slow_unsafe is an unmeasured quadratic loop — optimizing by feel easily targets the wrong place."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "claim_speedup_unsafe"
description_zh = "没测就宣称快十倍。"
description_en = "Counterexample for PY-PER-001: speedup claimed, nothing measured."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_per_001_measurement_harness"
description_zh = "计时工具能跑出结果和非负耗时，repeat 传 0 或负数直接报错，不会拿 (0, inf) 这种假数字糊弄人。"

[[sources]]
title = "Python Standard Library — profile / cProfile"
url = "https://docs.python.org/3/library/profile.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "profile/cProfile 文档：先定位热点再动手，本条把测量、基线、复测串成一套。"
[agent]
priority = 2
trigger_terms = ["第22章 数据工程、性能与内存", "PY-PER-001", "性能优化应先测量定位热点，再改并复测，禁止凭感觉优化", "性能优化", "热点", "cProfile", "先测量", "哪里最耗时", "性能瓶颈", "先测再优化", "profiling", "耗时分析"]
preflight_zh = ["先拿代表性数据测基线：cProfile 或分段计时定位热点，数字记下来再谈改哪。", "分清慢在算法复杂度、IO 次数还是微观开销，前两类没排掉之前不碰微优化。"]
required_evidence_zh = ["提交说明里有同条件运行的前后数字和数据规模，无收益或伤可读性的改动已经回退。", "一次只改了一个变量，收益能归因到具体改动而不是一锅烩。"]
stop_conditions_zh = ["拿不到代表性数据、只能凭直觉猜热点时停下，先补观测手段，别把猜测当优化合入。"]
human_decision_zh = ["优化目标定多快、为速度牺牲多少可读性，由负责人结合收益数字拍板。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#claim_speedup_unsafe -->
```python
def claim_speedup_unsafe() -> str:
    """Counterexample for PY-PER-001: speedup claimed, nothing measured."""
    return "now 10x faster"
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `time_call`）。

<!-- sync-code: examples/patterns/extended_rules.py#time_call -->
```python
def time_call(fn: Callable[[], int], *, repeat: int = 3) -> tuple[int, float]:
    """Run fn and return (result, best seconds). Ref: PY-PER-001."""
    if type(repeat) is not int or repeat < 1:
        raise ValueError("repeat must be a positive int")
    best = float("inf")
    result = 0
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        best = min(best, time.perf_counter() - start)
    return result, best
```

<!-- sync-code: examples/patterns/extended_rules.py#compare_before_after -->
```python
def compare_before_after(
    before: Callable[[], int], after: Callable[[], int], *, repeat: int = 3
) -> dict[str, float]:
    """Same input, same result, then compare timings. Ref: PY-PER-001.

    A faster version that returns something else is not an
    optimization, so the result check comes before the numbers.
    """
    before_result, before_seconds = time_call(before, repeat=repeat)
    after_result, after_seconds = time_call(after, repeat=repeat)
    if before_result != after_result:
        raise ValueError(f"result changed: before={before_result} after={after_result}")
    return {"before_seconds": before_seconds, "after_seconds": after_seconds}
```

---

## 适用边界与例外

1. 明显的数量级错误（循环里查库、平方算法处理大输入）可直接修，仍补一组前后对比。
2. 延迟敏感路径的已知手法（如预分配）可在设计期采用，验证仍靠测量。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具测不出生产数据分布下的热点，profile 样本代不代表真实负载要人判断。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_per_001_measurement_harness`：计时工具能跑出结果和非负耗时，repeat 传 0 或负数直接报错，不会拿 (0, inf) 这种假数字糊弄人。

---

## 权威来源

- [Python Standard Library — profile / cProfile](https://docs.python.org/3/library/profile.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
