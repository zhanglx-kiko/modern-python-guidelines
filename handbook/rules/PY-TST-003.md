# PY-TST-003 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例

## 规则元数据

```toml
id = "PY-TST-003"
title_zh = "边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例"
title_en = "Cover Boundaries and Error Paths with Parametrized Cases: Empty, Zero, Extremes, Invalid Input"
level = "recommended"
level_zh = "推荐"
chapter_number = 19
chapter_zh = "第19章 测试与工程质量门禁"
chapter_en = "Chapter 19 · Testing and Quality Gates"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "纯函数和校验逻辑的测试；探索性原型可先只测主路径，合入主干前要把边界表补上。"
applicability_en = "Tests for pure functions and validation logic; prototypes may start with the happy path but need the boundary table before merging."
summary_en = "Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "覆盖率数字看不出边界选得对不对，期望值是不是照着被测代码抄的也查不出来。",
]
not_covered_en = [
  "Coverage numbers cannot tell whether the chosen boundaries are the right ones or expected values were copied from the code under test.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "clamp_page_size"
description_zh = "clamp_page_size 只把页大小压到 100 上限以内，0、负数、bool、float、NaN 直接报错，正好给参数化表提供边界例子。"
description_en = "clamp_page_size caps page size at 100 and rejects zero, negatives, bool, float and NaN, giving the parameter table ready-made boundary cases."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "clamp_page_size_unsafe"
description_zh = "clamp_page_size_unsafe 只压上界不兜下界，传 0 或负数就原样漏过去，正常路径测试还看不出来。"
description_en = "clamp_page_size_unsafe caps only the top end, so 0 and negatives slip through while happy-path tests stay green."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_003_boundary_table"
description_zh = "参数化表逐行核对 1、50、100、超大值的落点，0、负数、bool、float、NaN 则断言报错。"

[[sources]]
title = "pytest documentation — parametrize"
url = "https://docs.pytest.org/en/stable/how-to/parametrize.html"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "pytest 文档的 parametrize 用法：一行一个边界，新增用例只加一行，这是本条推荐的组织方式。"
[agent]
priority = 2
trigger_terms = ["第19章 测试与工程质量门禁", "PY-TST-003", "边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例", "参数化测试", "边界测试", "parametrize", "异常路径测试", "边界值测试", "空值和极值", "非法输入测试", "测边界情况", "edge case 测试", "异常情况覆盖"]
preflight_zh = ["先把契约的边界列出来：空集合、零、负数、极值、非法类型格式，每类至少想一个具体输入。", "修缺陷前先确认复现用例真的红，修完它就转进回归集常驻。"]
required_evidence_zh = ["参数化测试表里能看到空、零、极值、非法输入各一行，期望值是手写的独立数字。", "异常路径断言的是类型和关键信息，成功路径同时断言了副作用，不只是返回值。"]
stop_conditions_zh = ["边界上到底该返回什么、抛什么，契约本身没说清时停下，先请人定契约再写表，免得把猜测固化成测试。"]
human_decision_zh = ["极值表手写还是上属性测试、种子怎么固定，由负责人结合维护成本定。"]
```

---

## 规则正文

**【推荐】** 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例。

1. 纯函数与校验逻辑用参数化表覆盖：正常、空集合、零、负数、极值、非法类型/格式各至少一例，期望值独立写出不由被测代码生成。
2. 异常路径断言异常类型与关键信息，不断言整段易变文案；成功路径同时断言副作用（状态、文件、调用次数）。
3. 新增缺陷先补能复现的失败用例再修，修复后该用例转入回归集。

---

## 设计理由

1. 缺陷集中在边界：空与零、差一、非法输入；只测正常路径等于没测契约。
2. 参数化表让新增边界只加一行，覆盖增长成本最低。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `clamp_page_size_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#clamp_page_size_unsafe -->
```python
def clamp_page_size_unsafe(size: int) -> int:
    """Counterexample for PY-TST-003: no lower bound, zero slips through."""
    return min(size, 100)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `clamp_page_size`）。

<!-- sync-code: examples/patterns/extended_rules.py#clamp_page_size -->
```python
def clamp_page_size(size: int) -> int:
    """Cap page size at 100; reject non-positive or non-int. Ref: PY-TST-003.

    Only the upper bound is clamped (a server-side cap). Zero, negatives,
    bools, floats and NaN are caller bugs and raise instead of being
    quietly rewritten to a plausible-looking value.
    """
    if type(size) is not int or size <= 0:
        raise ValueError("page size must be a positive int")
    return min(size, 100)
```

---

## 适用边界与例外

1. 探索性原型可先测主路径，但合入主干前补边界表。
2. 生成式/属性测试可替代手写极值表，但须固定种子保证可复现。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。覆盖率数字看不出边界选得对不对，期望值是不是照着被测代码抄的也查不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_003_boundary_table`：参数化表逐行核对 1、50、100、超大值的落点，0、负数、bool、float、NaN 则断言报错。

---

## 权威来源

- [pytest documentation — parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)（`tool-docs`，核验日期：`2026-12-27`）
