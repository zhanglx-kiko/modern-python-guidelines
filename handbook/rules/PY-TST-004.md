# PY-TST-004 替身只应替换外部边界，核心逻辑用真实对象验证

## 规则元数据

```toml
id = "PY-TST-004"
title_zh = "替身只应替换外部边界，核心逻辑用真实对象验证"
title_en = "Mock Only External Boundaries; Verify Core Logic with Real Objects"
level = "reference"
level_zh = "参考"
chapter_number = 19
chapter_zh = "第19章 测试与工程质量门禁"
chapter_en = "Chapter 19 · Testing and Quality Gates"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators."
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
symbol = "FakeClock"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "is_expired_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_004_fake_clock_boundary"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "pytest documentation — monkeypatch"
url = "https://docs.pytest.org/en/stable/how-to/monkeypatch.html"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-TST-004", "替身只应替换外部边界，核心逻辑用真实对象验证", "第19章 测试与工程质量门禁", "mock 边界", "测试替身", "mock 过度", "fake 对象", "mock 掉数据库", "全都 mock 了", "打桩测试", "mock 外部接口", "过度 mock", "替身对象测试"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 替身只应替换外部边界，核心逻辑用真实对象验证。

1. 替身用于外部边界：网络、时钟、随机、第三方服务、慢 IO；被测核心逻辑与同层协作者用真实对象。
2. 优先手写 fake（有行为、可断言状态）而非层层 mock 调用链；断言结果与状态，不断言内部调用顺序（除非顺序即契约）。
3. 替身行为须与真实边界契约一致并有契约测试或定期真实环境验证，防止替身漂移掩盖真 bug。

---

## 设计理由

1. mock 内部实现等于把实现抄进测试，重构即全红且测不出逻辑错误。
2. 边界 fake 让测试快且稳，同时保留真实逻辑的覆盖。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `is_expired_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#is_expired_unsafe -->
```python
def is_expired_unsafe(deadline: float) -> bool:
    """Counterexample for PY-TST-004: reads the real clock directly."""
    return time.time() > deadline
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `FakeClock`）。

<!-- sync-code: examples/patterns/extended_rules.py#FakeClock -->
```python
class FakeClock:
    """Deterministic clock fake for the time boundary. Ref: PY-TST-004."""

    def __init__(self, now: float) -> None:
        self._now = now

    def now(self) -> float:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += seconds
```

---

## 适用边界与例外

1. 遗留代码无接缝时可先 mock 内部逐步解耦，目标仍是边界替身。
2. 故障注入（超时、断连）用替身模拟是正当用途。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_004_fake_clock_boundary` 覆盖合规路径与反例差异。

---

## 权威来源

- [pytest documentation — monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)（`tool-docs`，核验日期：`2026-12-27`）
