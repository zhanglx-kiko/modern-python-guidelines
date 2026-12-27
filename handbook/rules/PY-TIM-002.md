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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo."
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
symbol = "to_shanghai_date"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "to_local_date_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_tim_002_zoneinfo_boundary"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — zoneinfo"
url = "https://docs.python.org/3/library/zoneinfo.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-TIM-002", "时区转换只在系统边界做，内部统一 UTC 存储与计算", "第12章 时间、数值与精度", "时区转换", "zoneinfo", "UTC 存储", "转成本地时区", "显示时转时区", "入库存 UTC", "astimezone 转换", "北京时间转换", "内部统一 UTC"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 时区转换只在系统边界做，内部统一 UTC 存储与计算。

1. 内部存储、比较、计算统一带时区 UTC；本地时区只出现在输入解析与展示两个边界。
2. 用 `zoneinfo.ZoneInfo` 按 IANA 名称转换，不手写固定偏移冒充时区（夏令时必错）。
3. 按自然日分组等本地语义在边界明确转换并写清时区来源，不默认服务器时区。

---

## 设计理由

1. 服务器时区、容器时区、用户时区三者经常不一致，内部混用本地时间迟早对不上账。
2. 固定 +08:00 偏移在没有夏令时的地区看似没事，一接海外业务就翻车。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `to_local_date_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#to_local_date_unsafe -->
```python
def to_local_date_unsafe(moment_utc: datetime) -> str:
    """Counterexample for PY-TIM-002: fixed offset pretends to be a zone."""
    return (moment_utc + timedelta(hours=8)).date().isoformat()
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `to_shanghai_date`）。

<!-- sync-code: examples/patterns/extended_rules.py#to_shanghai_date -->
```python
def to_shanghai_date(moment_utc: datetime) -> str:
    """Convert at the display boundary with zoneinfo. Ref: PY-TIM-002."""
    if moment_utc.tzinfo is None:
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

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_tim_002_zoneinfo_boundary` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — zoneinfo](https://docs.python.org/3/library/zoneinfo.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
