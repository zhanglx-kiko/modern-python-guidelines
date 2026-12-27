# PY-FUN-003 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘

## 规则元数据

```toml
id = "PY-FUN-003"
title_zh = "纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘"
title_en = "Separate Pure Computation from Side Effects: Testable Core, IO at the Edges"
level = "recommended"
level_zh = "推荐"
chapter_number = 5
chapter_zh = "第5章 函数、参数与调用语义"
chapter_en = "Chapter 5 · Functions, Parameters, and Call Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "业务判断、金额计算、状态转移这类核心逻辑；脚本胶水可直写，但核心判断仍建议抽纯函数。"
applicability_en = "Core logic such as business rules, money math, and state transitions; script glue may stay direct, but core decisions still belong in pure functions."
summary_en = "Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具分不清哪段是业务判断、哪段是搬运，时钟随机这类隐形输入藏在哪也查不全。",
]
not_covered_en = [
  "Tools cannot tell business decisions from plumbing, nor find every hidden clock/random input.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "discount_cents"
description_zh = "discount_cents 只吃金额和 vip 标志算折扣，不看时钟不读文件，参数表一铺就测完。"
description_en = "discount_cents takes amount and a vip flag only — no clock, no files — so a parameter table tests it fully."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "price_order_edge"
description_zh = "IO 在边缘薄层，判断留在纯函数里。"
description_en = "Thin IO edge around the pure pricing rule."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "discount_with_clock_unsafe"
description_zh = "discount_with_clock_unsafe 把当前小时藏进折扣逻辑，同一输入上午下午结果不同，测试只能看运气。"
description_en = "discount_with_clock_unsafe hides the current hour inside pricing, so the same input differs by time of day and tests depend on luck."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "price_order_mixed_unsafe"
description_zh = "逻辑里偷看时钟还改入参，没法单测。"
description_en = "Counterexample for PY-FUN-003: clock read and mutation inside logic."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_fun_003_pure_logic"
description_zh = "vip 与非 vip 两种输入得到确定折扣，反例的结果则随墙上时钟飘。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：纯计算与副作用分离、IO 放边缘，是本手册组织业务代码的默认分层。"
[agent]
priority = 2
trigger_terms = ["第5章 函数、参数与调用语义", "PY-FUN-003", "纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘", "纯函数", "副作用分离", "functional core", "可测试性", "逻辑和 IO 混一起", "函数里直接发请求", "函数里改全局状态", "imperative shell", "计算和读写分开", "核心逻辑难单测"]
preflight_zh = ["先圈出这段代码里真正的业务判断，时钟、随机、配置、文件网络这些输入逐个标出来准备改成参数。", "副作用层保持薄：只做读进来、调纯逻辑、写出去，不在搬运代码里藏业务分支。"]
required_evidence_zh = ["核心逻辑的测试不用 mock IO，参数表覆盖主要分支且结果与运行时间无关。", "出问题时能分清是算错还是 IO 错，纯函数那层有独立用例兜底。"]
stop_conditions_zh = ["抽纯函数要大改调用链、或性能热路径依赖原地修改时停下，先定拆分范围别顺手重构一片。"]
human_decision_zh = ["纯与副作用的边界划在哪、热路径保留多少原地修改，由负责人拍板。"]
```

---

## 规则正文

**【推荐】** 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘。

1. 业务判断、金额计算、状态转移写成纯函数：给定输入返回结果，不读文件、不发请求、不看时钟。
2. IO 放在边缘适配层：读进来、调纯逻辑、写出去。时间/随机/配置作为参数传入。
3. 副作用函数保持薄：只做搬运与调用，不藏业务分支。

---

## 设计理由

1. 纯逻辑测试不用 mock 一堆东西，参数表一铺就测完；混着 IO 的函数只能靠集成测试兜底，慢且脆。
2. 出问题时能快速判断是算错了还是 IO 错了，定位范围小一半。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `discount_with_clock_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#discount_with_clock_unsafe -->
```python
def discount_with_clock_unsafe(total_cents: int) -> int:
    """Counterexample for PY-FUN-003: hidden clock dependency inside logic."""
    hour = time.localtime().tm_hour
    return total_cents * 9 // 10 if hour < 12 else total_cents
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#price_order_mixed_unsafe -->
```python
def price_order_mixed_unsafe(totals: list[int]) -> int:
    """Counterexample for PY-FUN-003: clock read and mutation inside logic."""
    hour = time.localtime().tm_hour
    total = totals[0] * 9 // 10 if hour < 12 else totals[0]
    totals[0] = total
    return total
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `discount_cents`）。

<!-- sync-code: examples/patterns/extended_rules.py#discount_cents -->
```python
def discount_cents(total_cents: int, *, vip: bool) -> int:
    """Pure pricing decision, no IO. Ref: PY-FUN-003."""
    return total_cents * 9 // 10 if vip else total_cents
```

<!-- sync-code: examples/patterns/extended_rules.py#price_order_edge -->
```python
def price_order_edge(
    read_total: Callable[[], int],
    write_total: Callable[[int], None],
    *,
    vip: bool,
) -> int:
    """Thin IO edge around the pure pricing rule. Ref: PY-FUN-003.

    Reading and writing happen here; the decision stays in
    ``discount_cents`` where it can be tested without any IO.
    """
    total = discount_cents(read_total(), vip=vip)
    write_total(total)
    return total
```

---

## 适用边界与例外

1. 脚本型胶水代码可直接写，但核心判断仍建议抽纯函数。
2. 性能热路径的原地修改可保留，边界上仍保持输入输出清晰。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具分不清哪段是业务判断、哪段是搬运，时钟随机这类隐形输入藏在哪也查不全。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_fun_003_pure_logic`：vip 与非 vip 两种输入得到确定折扣，反例的结果则随墙上时钟飘。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
