# PY-NUM-001 金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略

## 规则元数据

```toml
id = "PY-NUM-001"
title_zh = "金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略"
title_en = "Use `Decimal` or Integer Minor Units with Explicit Contract Rounding for Money and Tax Calculations"
level = "mandatory"
level_zh = "强制"
chapter_number = 12
chapter_zh = "第12章 时间、数值与精度"
chapter_en = "Chapter 12 · Time, Numbers, and Precision"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有涉及金额、单价、税额、折扣、汇率与对账清结算的业务代码。"
applicability_en = "Applies across Python 3.11–3.15 to all monetary, pricing, tax, discount, and settlement calculations."
summary_en = "Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate)."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "mypy 可阻止把 `float` 直接传给标注为 `Decimal` 的形参，但无法拦截在函数体内用 `Decimal(0.1)` 注入二进制误差，也无法判断某业务合同应采逐行舍入还是汇总舍入。",
]
not_covered_en = [
  "mypy rejects passing `float` directly to `Decimal` parameters, yet cannot catch `Decimal(0.1)` construction drift or verify whether a contract requires per-line vs aggregate rounding.",
]

[[examples.compliant]]
path = "examples/patterns/time_and_money.py"
symbol = "calculate_tax_per_line"
description_zh = "逐行按业务合同标度与舍入模式（如 `ROUND_HALF_UP`）量化后汇总；三笔 `10.08` 按 7% 得 `2.13`。"
description_en = "Quantizes each line with explicit contract scale and rounding mode before summing (3 x 10.08 @ 7% -> 2.13)."

[[examples.compliant]]
path = "examples/patterns/time_and_money.py"
symbol = "calculate_tax_aggregate"
description_zh = "先汇总基数再一次性量化舍入；同样三笔 `10.08` 按 7% 得 `2.12`，证明口径须由业务契约明确。"
description_en = "Sums line bases first then quantizes once (3 x 10.08 @ 7% -> 2.12), demonstrating that rounding granularity is a contract choice."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "calculate_tax_with_float_bug"
description_zh = "使用二进制 `float` 与内置 `round()`（银行家舍入）计算税额，既受 IEEE 754 精度漂移影响又未声明财务舍入模式。"
description_en = "Computes tax using binary `float` and built-in `round()`, introducing IEEE 754 drift and implicit rounding policy."

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_py_num_001_decimal_rounding_policies_and_float_rejection"
description_zh = "实测断言三笔 `Decimal(\"10.08\")` 7% `ROUND_HALF_UP` 下逐行 `2.13` vs 汇总 `2.12`、`10.01` 同值对照及拒绝 `float`/`bool`/`NaN`。"

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_nonfinite_timing_and_tax_parameters"
description_zh = "验证非有限时钟、费率和非法量化参数被拒。"

[[sources]]
title = "Python 3.15 Standard Library — decimal"
url = "https://docs.python.org/3.15/library/decimal.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "标准库 `decimal` 模块支持精确十进制表示、显式 `quantize()` 标度与多种金融舍入模式。"

[[sources]]
title = "Python 3.15 Tutorial — Floating Point Arithmetic: Issues and Limitations"
url = "https://docs.python.org/3.15/tutorial/floatingpoint.html"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "官方说明二进制浮点无法精确表示多数十进制小数（如 `0.1 + 0.2 != 0.3`）。"
[agent]
priority = 1
trigger_terms = ["第12章 时间、数值与精度", "PY-NUM-001", "金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略", "金额计算", "四舍五入", "金额舍入", "Decimal", "税率", "舍入", "货币精度", "最小整数单位", "currency rounding", "金额汇总", "汇总金额", "精确到分", "金额相加", "sum of amounts", "money total", "浮点算钱", "float 算金额", "金额对不上", "账算不平", "一分钱误差", "money rounding"]
preflight_zh = ["确认金额单位、精度、舍入模式、税率范围和溢出边界。", "区分展示值、计算值、持久化值和对账值。"]
required_evidence_zh = ["运行隔离验证，覆盖小数边界、舍入半入、负数、税率和总额对照。", "核对 Decimal 或最小整数单位贯穿计算、持久化和对账。"]
stop_conditions_zh = ["会计舍入、币种单位或溢出策略不清时停止。", "只看格式化结果而未核对中间和持久化值时不得宣称准确。"]
human_decision_zh = ["需要改变金额、税率、舍入或对账规则时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 金额、税额、费率与清结算运算**严禁**使用 IEEE 754 二进制 `float`（也禁止通过 `Decimal(float_val)` 间接带入浮点误差）。必须使用十进制 `decimal.Decimal`（仅从字符串、整数或已有 `Decimal` 构造，并校验 `.is_finite()`）或整数最小币种单位（如“分”），并在代码中按**业务/财务合同**显式声明量化标度、舍入模式（如 `ROUND_HALF_UP` / `ROUND_HALF_EVEN`）以及逐行舍入与汇总舍入的口径选择。金额入口收到 `float` 要抛清晰的 `TypeError` 并指路解析函数，别让它在内部炸成 `AttributeError`。正例的计税金额拒绝负数：退款、冲正走各自的单据和流程，不用负金额硬塞进计税入口；通用解析函数可以返回负数，但符号合不合法由具体场景校验。

---

## 设计理由

1. **二进制浮点不适用于十进制账务**：`0.1 + 0.2 == 0.30000000000000004`，且内置 `round(2.675, 2)` 受二进制表示影响可能得出 `2.67` 而非预期结果。
2. **舍入时机直接改变最终账目**：以 3 笔 `Decimal("10.08")`、税率 `Decimal("0.07")`、`ROUND_HALF_UP` 为例，每行未舍入税额 `0.7056` 逐行舍入为 `0.71`，3 行合计 **`2.13`**；而先汇总 `30.24 * 0.07 = 2.1168` 再一次性舍入得 **`2.12`**，两者相差 `0.01`。财务口径属于业务契约，绝不能由开发人员或 AI 静默猜测。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `calculate_tax_with_float_bug`）。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#calculate_tax_with_float_bug -->
```python
def calculate_tax_with_float_bug(
    line_amounts: Iterable[float],
    tax_rate: float,
) -> float:
    """Counterexample for PY-NUM-001: IEEE 754 binary float + bank rounding without policy."""
    return sum(round(amount * tax_rate, 2) for amount in line_amounts)
```

---

## 合规正例

两种算法都先用同文件的 `_validate_tax_parameters` 校验费率有限、量化参数有限且为正。`quantize` 取参数的指数决定小数位数，不负责按任意步长取整。税率业务上下限由具体合同定义。

源码位置：[`examples/patterns/time_and_money.py`](../../examples/patterns/time_and_money.py)（函数 `calculate_tax_per_line` 与 `calculate_tax_aggregate`；同文件 `parse_decimal_amount` 显式拒绝 `float`/`bool`/`NaN`）：

<!-- sync-code: examples/patterns/time_and_money.py#calculate_tax_per_line -->
```python
def calculate_tax_per_line(
    line_amounts: Sequence[Decimal],
    tax_rate: Decimal,
    *,
    quantum: Decimal = CENT,
    rounding: str = ROUND_HALF_UP,
) -> Decimal:
    """Calculate tax by rounding each line item first, then summing rounded taxes.

    Ref: PY-NUM-001. With three lines of ``Decimal("10.08")`` at ``Decimal("0.07")``
    using ``ROUND_HALF_UP``, each line rounds ``0.7056 -> 0.71`` for a total of
    ``Decimal("2.13")``. The choice between per-line and aggregate rounding is a
    financial contract decision, not a technical default. Negative line
    amounts are rejected: refunds and reversals go through their own
    documents, not a negative tax base.
    """
    _validate_tax_parameters(tax_rate, quantum, rounding)
    total = Decimal("0.00")
    for amount in line_amounts:
        if not isinstance(amount, Decimal):
            raise TypeError(
                "line amount must be Decimal; parse it with "
                "parse_decimal_amount instead of passing float"
            )
        if not amount.is_finite() or amount < 0:
            raise ValueError("line amount must be a finite non-negative Decimal")
        line_tax = (amount * tax_rate).quantize(quantum, rounding=rounding)
        total += line_tax
    return total
```

<!-- sync-code: examples/patterns/time_and_money.py#calculate_tax_aggregate -->
```python
def calculate_tax_aggregate(
    line_amounts: Sequence[Decimal],
    tax_rate: Decimal,
    *,
    quantum: Decimal = CENT,
    rounding: str = ROUND_HALF_UP,
) -> Decimal:
    """Calculate tax by summing line bases first, then rounding once at the total.

    Ref: PY-NUM-001. With three lines of ``Decimal("10.08")`` at ``Decimal("0.07")``
    using ``ROUND_HALF_UP``, ``30.24 * 0.07 = 2.1168`` rounds to ``Decimal("2.12")``,
    differing by ``0.01`` from per-line rounding.
    """
    _validate_tax_parameters(tax_rate, quantum, rounding)
    base_total = Decimal("0.00")
    for amount in line_amounts:
        if not isinstance(amount, Decimal):
            raise TypeError(
                "line amount must be Decimal; parse it with "
                "parse_decimal_amount instead of passing float"
            )
        if not amount.is_finite() or amount < 0:
            raise ValueError("line amount must be a finite non-negative Decimal")
        base_total += amount
    return (base_total * tax_rate).quantize(quantum, rounding=rounding)
```

---

## 适用边界与例外

1. **非账务的统计、评分与监控指标**：如吞吐率、P99 耗时、推荐权重或科学计算近似值，适合直接使用 `float` 并在比较时配合 `math.isclose(...)`。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。需通过固定金额夹具与双口径边界单测锁定财务合同要求。

---

## 对应自动化测试

- [`test_nonfinite_timing_and_tax_parameters`](../../tests/test_stage3_resources_time_money.py) 验证非有限时钟、费率和非法量化参数被拒。

- [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)（`test_py_num_001_decimal_rounding_policies_and_float_rejection`）：断言 `10.08 × 3 @ 7%` 下逐行 `2.13` vs 汇总 `2.12`、`10.01 × 3` 同值对照，以及拒绝 `float`、`bool`、`NaN`。

---

## 权威来源

- [Python 3.15 Standard Library — decimal](https://docs.python.org/3.15/library/decimal.html)（`python-stdlib-docs`，核验日期：`2026-12-17`）
- [Python 3.15 Tutorial — Floating Point Arithmetic](https://docs.python.org/3.15/tutorial/floatingpoint.html)（`python-language-reference`，核验日期：`2026-12-16`）
