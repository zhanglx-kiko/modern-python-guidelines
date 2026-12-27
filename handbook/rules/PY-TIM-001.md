# PY-TIM-001 跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟

## 规则元数据

```toml
id = "PY-TIM-001"
title_zh = "跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟"
title_en = "Use Timezone-Aware UTC `datetime` for Persisted/Cross-System Timestamps and Monotonic Clocks for Timeouts"
level = "mandatory"
level_zh = "强制"
chapter_number = 12
chapter_zh = "第12章 时间、数值与精度"
chapter_en = "Chapter 12 · Time, Numbers, and Precision"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有事件时间戳存储、跨服务时间传输、耗时测量与截止超时计算。"
applicability_en = "Applies across Python 3.11–3.15 to all event timestamps, cross-service time serialization, elapsed measurements, and deadline budgets."
summary_en = "Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time."
verified_date = "2026-12-26"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "静态工具无法判断某段 `time.time()` 减法是否被错误用于超时截止判断，也无法检查夏令时（DST）业务规则。",
]
not_covered_en = [
  "Static checks cannot reliably detect wall-clock `time.time()` misuse in timeout calculations or DST business-rule defects.",
]

[[automation.tools]]
tool = "ruff"
codes = ["DTZ005"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/naive_time.py"
diagnostic_symbol = "naive_local_timestamp_bug"
diagnostic_location = "naive_now"
expected_count = 1
scope_note_zh = "Ruff 0.17.7 DTZ005 核对未传时区的 datetime.now() 调用。显式传入时区仍需确认是否符合 UTC 契约。"
scope_note_en = "Ruff 0.17.7 DTZ005 Checks a bare datetime.now() call. Review an explicit time zone against the UTC contract."

[[examples.compliant]]
path = "examples/patterns/time_and_money.py"
symbol = "utc_now"
description_zh = "使用 `from datetime import UTC, datetime` 与 `datetime.now(UTC)` 返回带时区的 UTC 时刻。"
description_en = "Returns timezone-aware UTC timestamps via `datetime.now(UTC)`."

[[examples.compliant]]
path = "examples/patterns/time_and_money.py"
symbol = "DeadlineBudget"
description_zh = "基于可注入的单调时钟（默认 `time.monotonic`）管理截止时间，不受系统墙钟回拨干扰。"
description_en = "Tracks timeout budgets via injectable `time.monotonic`, immune to wall-clock NTP jumps."

[[examples.violations]]
path = "fixtures/violations/naive_time.py"
symbol = "naive_local_timestamp_bug"
description_zh = "调用无时区参数的 `datetime.now()`，产生 naive 时间对象导致跨时区歧义。"
description_en = "Calls naive `datetime.now()` without `tz=UTC`, creating ambiguous timestamps."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "compute_remaining_with_wall_clock_bug"
description_zh = "以墙钟时间计算剩余超时，一旦系统时钟回拨 60 秒会使 5 秒超时膨胀为 65 秒。"
description_en = "Computes remaining timeout from wall-clock seconds, causing backward clock jumps to inflate deadlines."

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget"
description_zh = "验证 `datetime.now(UTC)`、`datetime.fromtimestamp(ts, tz=UTC)`、可注入单调时钟预算及墙钟回拨反例。"

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_nonfinite_timing_and_tax_parameters"
description_zh = "验证非有限时钟、费率和非法量化参数被拒。"

[[sources]]
title = "Python 3.15 Standard Library — datetime (`UTC`, `now`, `fromtimestamp`)"
url = "https://docs.python.org/3.15/library/datetime.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "自 Python 3.11 起提供 `datetime.UTC` 别名，自 Python 3.12 起废弃返回 naive 对象的 `utcnow()` / `utcfromtimestamp()`。"

[[sources]]
title = "Python 3.15 Standard Library — time.monotonic"
url = "https://docs.python.org/3.15/library/time.html#time.monotonic"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "单调时钟保证不会倒退，专用于超时与时间间隔测量。"

[[sources]]
title = "Ruff Rule DTZ005 — call-datetime-now-without-tzinfo"
url = "https://docs.astral.sh/ruff/rules/call-datetime-now-without-tzinfo/"
kind = "tool-docs"
verified_date = "2026-12-26"
note_zh = "核实 Ruff 0.17.7 中 `DTZ005` 规则的检测范围。"
[agent]
priority = 1
trigger_terms = ["PY-TIM-001", "跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟", "第12章 时间、数值与精度", "UTC 时间", "UTC datetime", "time zone", "timezone", "ZoneInfo", "DST", "夏令时", "时区", "单调时钟", "monotonic", "超时预算", "datetime.now", "时间差八小时", "naive datetime", "aware datetime", "墙上时钟", "测耗时用什么时钟", "时间偏移了几小时"]
preflight_zh = ["区分事件时间、展示时间和耗时预算，确认时区与精度合同。", "确认跨系统时间戳和单调时钟分别用于什么判断。"]
required_evidence_zh = ["运行隔离验证，覆盖不同本地时区、DST、序列化和系统时钟跳变对照。", "验证超时与耗时只依赖单调时钟，持久化事件使用带时区 UTC。"]
stop_conditions_zh = ["时区、精度或时钟来源归属不清时停止。", "只用 wall clock 验证超时或只看本地时间字符串时不得宣称正确。"]
human_decision_zh = ["需要改变时间格式、时区政策或超时预算时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 所有用于持久化存储、日志审计与跨服务传输的绝对事件时刻，**必须**使用带时区信息的 UTC `datetime`（统一采用 `from datetime import UTC, datetime` 后的 `datetime.now(UTC)` 与 `datetime.fromtimestamp(ts, tz=UTC)`），禁止使用 naive `datetime.now()` 或已废弃的 `datetime.utcnow()` / `datetime.utcfromtimestamp()`；所有耗时测量、限流窗口与超时截止判断，**必须**使用单调时钟（`time.monotonic()` / `time.monotonic_ns()` / `time.perf_counter()`），禁止使用墙钟时间相减。

---

## 设计理由

1. **不要混用 naive 与 aware**。两类 `datetime` 做相等比较返回 `False`，排序比较或相减会抛 `TypeError`。缺少来源时区的当地时间无法唯一还原为绝对时刻。
2. **避免 NTP 校时破坏超时机制**：墙钟时间可能因 NTP 同步或运维调整突然前后跳变；若系统时钟回拨 60 秒，用 `time.time()` 算出的 5 秒超时会立刻膨胀为 65 秒。
3. **可注入时钟确保测试确定性**：将时钟回调作为可选参数注入 `DeadlineBudget`，单元测试无需 `time.sleep` 即可瞬时验证边界与到期行为。

---

## 违规反例

无时区调用见 [naive_local_timestamp_bug](../../fixtures/violations/naive_time.py)。墙钟预算误用见 [compute_remaining_with_wall_clock_bug](../../fixtures/counterexamples/stage3_patterns.py)。

<!-- sync-code: fixtures/violations/naive_time.py#naive_local_timestamp_bug -->
```python
def naive_local_timestamp_bug() -> datetime:
    """Counterexample for PY-TIM-001: returns timezone-naive ``datetime.now()``."""
    return datetime.now()
```

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#compute_remaining_with_wall_clock_bug -->
```python
def compute_remaining_with_wall_clock_bug(
    start_wall_seconds: float,
    timeout_seconds: float,
    current_wall_seconds: float,
) -> float:
    """Counterexample for PY-TIM-001: wall-clock jumps distort remaining timeout."""
    deadline = start_wall_seconds + timeout_seconds
    return deadline - current_wall_seconds
```

---

## 合规正例

拒绝非有限的时间戳、时钟读数、截止时间和预算。超时须为正，过期后剩余时间为零。

源码位置：[`examples/patterns/time_and_money.py`](../../examples/patterns/time_and_money.py)（函数 `utc_now` 与类 `DeadlineBudget`；同文件另提供 `from_epoch_seconds_utc`）：

<!-- sync-code: examples/patterns/time_and_money.py#utc_now -->
```python
def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp.

    Ref: PY-TIM-001. Uses ``datetime.now(UTC)`` (available since Python 3.11)
    instead of deprecated ``datetime.utcnow()`` or naive ``datetime.now()``.
    """
    return datetime.now(UTC)
```

<!-- sync-code: examples/patterns/time_and_money.py#DeadlineBudget -->
```python
@dataclass(frozen=True, slots=True)
class DeadlineBudget:
    """Monotonic-clock timeout budget immune to wall-clock NTP jumps.

    Ref: PY-TIM-001. Tracks deadlines via ``time.monotonic`` (injectable for
    deterministic tests) rather than ``time.time()`` or ``datetime.now()``.
    """

    deadline_monotonic: float
    clock: Callable[[], float] = time.monotonic

    def __post_init__(self) -> None:
        if not math.isfinite(self.deadline_monotonic):
            raise ValueError("deadline must be finite")

    @classmethod
    def start(
        cls,
        timeout_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> DeadlineBudget:
        if (
            isinstance(timeout_seconds, bool)
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be positive")
        return cls(deadline_monotonic=clock() + timeout_seconds, clock=clock)

    def remaining_seconds(self) -> float:
        remaining = self.deadline_monotonic - self.clock()
        if not math.isfinite(remaining):
            raise ValueError("non-finite clock or interval")
        return max(0.0, remaining)

    def is_expired(self) -> bool:
        return self.remaining_seconds() == 0
```

---

## 适用边界与例外

1. **纯日历概念允许使用 `datetime.date` 或明确标注的 naive 本地时刻模板**：例如出生日期 `date(1995, 5, 1)` 或“各门店当地时间 09:00 开门”，但不得与绝对 UTC 时间戳混算；涉及具体自然日切账须通过 `zoneinfo.ZoneInfo` 明确业务时区（注意 Windows 默认不含系统 tzdata，需按需安装官方 `tzdata` 包）。

---

## 检查工具与覆盖边界

- 根仓库已启用 Ruff `DTZ005`，覆盖范围为 `partial`。核对未传时区的 datetime.now() 调用。显式传入时区仍需确认是否符合 UTC 契约。行为测试与人工评审仍须执行。

---

## 对应自动化测试

- [`test_nonfinite_timing_and_tax_parameters`](../../tests/test_stage3_resources_time_money.py) 验证非有限时钟、费率和非法量化参数被拒。

- [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)（`test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget`）：验证 `datetime.now(UTC)`、`fromtimestamp(ts, tz=UTC)`、`DeadlineBudget` 确定性推进与墙钟回拨对照。

---

## 权威来源

- [Python 3.15 Standard Library — datetime](https://docs.python.org/3.15/library/datetime.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — `time.monotonic`](https://docs.python.org/3.15/library/time.html#time.monotonic)（`python-stdlib-docs`，核验日期：`2026-12-17`）
- [Ruff Rule DTZ005](https://docs.astral.sh/ruff/rules/call-datetime-now-without-tzinfo/)（`tool-docs`，核验日期：`2026-12-26`）
