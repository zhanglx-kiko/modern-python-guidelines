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
applicability_zh = "给被测代码打替身的时候：网络、时钟、随机、第三方服务、慢 IO 是替身的地盘，核心逻辑不算。"
applicability_en = "When stubbing dependencies: network, clock, randomness, third-party services, and slow IO are fair game; core logic is not."
summary_en = "Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具分不清 mock 的是外部边界还是自家逻辑，替身行为和真实服务漂移了也报不出来。",
]
not_covered_en = [
  "Tools cannot tell whether a mock replaces an external boundary or your own logic, nor whether a fake has drifted from the real service.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "FakeClock"
description_zh = "FakeClock 是手写的时钟替身，能手动 advance 推进时间；is_expired 是真实过期判断，只把时钟这个外部边界换掉。"
description_en = "FakeClock is a hand-written clock fake you advance manually, while the expiry logic under test stays real."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "is_expired"
description_zh = "is_expired 是被测的真实过期判断，时钟由 FakeClock 注入，临界点前后都能确定性验证。"
description_en = "is_expired is the real expiry logic under test with FakeClock injected, so both sides of the deadline are deterministic."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "CheckoutMockingInternalUnsafe"
description_zh = "CheckoutMockingInternalUnsafe 在测试里把自家折扣逻辑 mock 掉，断言的只是 mock 的返回值，真逻辑坏了也测不出来。"
description_en = "CheckoutMockingInternalUnsafe mocks its own discount logic in the test, so assertions only echo the mock and real breakage stays invisible."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tst_004_fake_clock_boundary"
description_zh = "把 FakeClock 推过截止点前后各验一次过期判断，结果完全由测试掌控不看墙上时钟。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：替身只替换外部边界（时钟、网络、第三方服务），核心逻辑与同层协作者用真实对象验证。"
[agent]
priority = 3
trigger_terms = ["第19章 测试与工程质量门禁", "PY-TST-004", "替身只应替换外部边界，核心逻辑用真实对象验证", "mock 边界", "测试替身", "mock 过度", "fake 对象", "mock 掉数据库", "全都 mock 了", "打桩测试", "mock 外部接口", "过度 mock", "替身对象测试"]
preflight_zh = ["先分清哪层是外部边界、哪层是自家逻辑：替身只许出现在前者，后者用真实对象。", "替身的行为依据是什么先确认：真实服务的契约文档、录制样本还是凭印象，凭印象的要补契约测试。"]
required_evidence_zh = ["断言落在结果和状态上，测试里没有一串对内部调用顺序的 mock 校验（顺序即契约的除外）。", "替身与真实边界有契约测试或定期真实环境验证，漂移能被发现而不是掩盖 bug。"]
stop_conditions_zh = ["遗留代码没有接缝、不 mock 内部就测不了时停下，先谈解耦步骤，别把层层 mock 当长期方案合入。"]
human_decision_zh = ["哪些第三方服务值得养长期 fake、契约测试多久跑一次真实环境，由负责人定。"]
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

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（类 `CheckoutMockingInternalUnsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#CheckoutMockingInternalUnsafe -->
```python
class CheckoutMockingInternalUnsafe:
    """Counterexample for PY-TST-004: the test mocks its own collaborator.

    ``discount_cents`` is part of the logic under test, not an external
    boundary. Mocking it makes the "test" assert whatever the mock was
    told to return, so a broken real discount still passes.
    """

    def discount_cents(self, total_cents: int) -> int:
        return total_cents // 10

    def total_cents(self, subtotal_cents: int) -> int:
        return subtotal_cents - self.discount_cents(subtotal_cents)

    def total_as_mocked_in_test(self) -> int:
        with patch.object(self, "discount_cents", return_value=999) as mocked:
            result = self.total_cents(1000)
            mocked.assert_called_once_with(1000)
            return result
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

被测的过期判断本身是真实逻辑：

<!-- sync-code: examples/patterns/extended_rules.py#is_expired -->
```python
def is_expired(clock: FakeClock, deadline: float) -> bool:
    """Real expiry logic under test; only the clock is faked. Ref: PY-TST-004."""
    return clock.now() >= deadline
```

---

## 适用边界与例外

1. 遗留代码无接缝时可先 mock 内部逐步解耦，目标仍是边界替身。
2. 故障注入（超时、断连）用替身模拟是正当用途。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具分不清 mock 的是外部边界还是自家逻辑，替身行为和真实服务漂移了也报不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tst_004_fake_clock_boundary`：把 FakeClock 推过截止点前后各验一次过期判断，结果完全由测试掌控不看墙上时钟。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
