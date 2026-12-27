# PY-TIM-002 时区转换只在系统边界做，内部统一 UTC 存储与计算

## 规则元数据

```toml
id = "PY-TIM-002"
title_zh = "时区转换只在系统边界做，内部统一 UTC 存储与计算"
title_en = "Convert Time Zones Only at System Boundaries; Store and Compute in UTC Internally"
level = "reference"
level_zh = "参考"
chapter_number = 12
chapter_zh = "第12章 时间、数值与精度"
chapter_en = "Chapter 12 · Time, Numbers, and Precision"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "跨时区存储、比较、按自然日分组的代码；纯本地单机工具可全程本地时间，但仍要用 aware datetime。"
applicability_en = "Code storing, comparing, or grouping by calendar day across zones; purely local tools may stay local but still need aware datetimes."
summary_en = "Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能挑 naive datetime，但业务的自然日按哪个时区切、历史数据当初按什么存的，要人确认。",
]
not_covered_en = [
  "Tools can flag naive datetimes, but which zone defines the business day and how legacy data was stored need human confirmation.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "to_shanghai_date"
description_zh = "to_shanghai_date 在展示边界用 ZoneInfo(Asia/Shanghai) 转换，naive 时间直接拒绝不猜。"
description_en = "to_shanghai_date converts at the display boundary with ZoneInfo(Asia/Shanghai) and rejects naive datetimes instead of guessing."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "to_new_york_date_fixed_offset_unsafe"
description_zh = "to_new_york_date_fixed_offset_unsafe 用固定 -5 冒充纽约时区，冬天对、夏天夏令时一来就差一天。"
description_en = "to_new_york_date_fixed_offset_unsafe uses a fixed -5 for New York — right in winter, a day off near midnight once DST (EDT, -4) kicks in."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tim_002_zoneinfo_boundary"
description_zh = "UTC 傍晚时刻换算到上海已是次日，naive 输入被拒，反例固定偏移算出同样的日期但语义是假的。"

[[sources]]
title = "Python Standard Library — zoneinfo"
url = "https://docs.python.org/3/library/zoneinfo.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "zoneinfo 文档：按 IANA 名称转换才有夏令时规则，固定偏移不等于时区。"
[agent]
priority = 3
trigger_terms = ["第12章 时间、数值与精度", "PY-TIM-002", "时区转换只在系统边界做，内部统一 UTC 存储与计算", "时区转换", "zoneinfo", "UTC 存储", "转成本地时区", "显示时转时区", "入库存 UTC", "astimezone 转换", "北京时间转换", "内部统一 UTC"]
preflight_zh = ["先分清内部时间和边界时间：存储比较计算统一 UTC，本地时区只出现在输入解析和展示。", "按自然日分组先确认按谁的自然日、时区来源是用户设置还是业务约定，别默认服务器时区。"]
required_evidence_zh = ["跨夏令时切换点的测试用例换算正确，内部存的全是带时区 UTC。", "naive datetime 进边界会被拒绝或按写明的假设补齐，不会悄悄当成本地时间。"]
stop_conditions_zh = ["历史数据没时区信息、来源约定也查不到时停下，先定补齐假设并记录，别直接当 UTC 用。"]
human_decision_zh = ["业务自然日按哪个时区、展示时区听用户还是听业务，由负责人定。"]
```

---

## 规则正文

**【参考】** 时区转换只在系统边界做，内部统一 UTC 存储与计算。

1. 内部存储、比较、计算统一带时区 UTC；本地时区只出现在输入解析与展示两个边界。
2. 用 `zoneinfo.ZoneInfo` 按 IANA 名称转换，不手写固定偏移冒充时区（夏令时必错）。判断时间是否带时区要查 `utcoffset() is not None`，只看 `tzinfo` 不为空不够——有些 tzinfo 的偏移就是 None。
3. 按自然日分组等本地语义在边界明确转换并写清时区来源，不默认服务器时区。

---

## 设计理由

1. 服务器时区、容器时区、用户时区三者经常不一致，内部混用本地时间迟早对不上账。
2. 固定 +08:00 偏移在没有夏令时的地区看似没事，一接海外业务就翻车。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `to_new_york_date_fixed_offset_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#to_new_york_date_fixed_offset_unsafe -->
```python
def to_new_york_date_fixed_offset_unsafe(moment_utc: datetime) -> str:
    """Counterexample for PY-TIM-002: fixed -5 pretends to be New York.

    -5 is only EST (winter). In summer New York is EDT (-4), so dates
    near midnight come out a day early.
    """
    return (moment_utc + timedelta(hours=-5)).date().isoformat()
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `to_shanghai_date`）。

<!-- sync-code: examples/patterns/extended_rules.py#to_shanghai_date -->
```python
def to_shanghai_date(moment_utc: datetime) -> str:
    """Convert at the display boundary with zoneinfo. Ref: PY-TIM-002."""
    if moment_utc.tzinfo is None or moment_utc.utcoffset() is None:
        raise ValueError("moment_utc must be timezone-aware")
    local = moment_utc.astimezone(ZoneInfo("Asia/Shanghai"))
    return local.date().isoformat()
```

---

## 适用边界与例外

1. 纯本地单机工具可全程本地时间，但仍用 aware datetime。
2. 历史数据无时区信息时按来源约定补齐并记录假设。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能挑 naive datetime，但业务的自然日按哪个时区切、历史数据当初按什么存的，要人确认。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tim_002_zoneinfo_boundary`：UTC 傍晚时刻换算到上海已是次日，naive 输入被拒，反例固定偏移算出同样的日期但语义是假的。

---

## 权威来源

- [Python Standard Library — zoneinfo](https://docs.python.org/3/library/zoneinfo.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
