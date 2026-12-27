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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters."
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
symbol = "discount_cents"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "discount_with_clock_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_fun_003_pure_logic"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-FUN-003", "纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘", "第5章 函数、参数与调用语义", "纯函数", "副作用分离", "functional core", "可测试性", "逻辑和 IO 混一起", "函数里直接发请求", "函数里改全局状态", "imperative shell", "计算和读写分开", "核心逻辑难单测"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `discount_cents`）。

<!-- sync-code: examples/patterns/extended_rules.py#discount_cents -->
```python
def discount_cents(total_cents: int, *, vip: bool) -> int:
    """Pure pricing decision, no IO. Ref: PY-FUN-003."""
    return total_cents * 9 // 10 if vip else total_cents
```

---

## 适用边界与例外

1. 脚本型胶水代码可直接写，但核心判断仍建议抽纯函数。
2. 性能热路径的原地修改可保留，边界上仍保持输入输出清晰。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_fun_003_pure_logic` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
