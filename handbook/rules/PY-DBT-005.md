# PY-DBT-005 缓存应有失效策略与容量上限，防穿透、击穿与雪崩

## 规则元数据

```toml
id = "PY-DBT-005"
title_zh = "缓存应有失效策略与容量上限，防穿透、击穿与雪崩"
title_en = "Caches Need Invalidation, Capacity Bounds, and Protection against Penetration, Stampede, and Avalanche"
level = "recommended"
level_zh = "推荐"
chapter_number = 16
chapter_zh = "第16章 数据库、事务与缓存一致性"
chapter_en = "Chapter 16 · Databases, Transactions, and Cache Consistency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys."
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
symbol = "ttl_with_jitter"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "ttl_fixed_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_005_ttl_jitter_spreads_expiry"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-DBT-005", "缓存应有失效策略与容量上限，防穿透、击穿与雪崩", "第16章 数据库、事务与缓存一致性", "缓存失效", "缓存穿透", "缓存雪崩", "TTL 抖动", "cache stampede", "缓存老是不更新", "缓存一直是旧的", "stale cache", "cache invalidation", "缓存击穿", "缓存没过期时间", "热点 key 过期"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 缓存应有失效策略与容量上限，防穿透、击穿与雪崩。

1. 每份缓存写明失效方式：TTL、主动失效或版本键；不应使用无过期时间的进程内无界缓存。
2. TTL 加随机抖动防同批过期雪崩；空结果短缓存防穿透；热点键并发回源用锁/单飞合并防击穿。
3. 缓存键包含租户与版本维度，容量有上限并监控命中率；缓存不可用时降级回源而非报错（除强一致场景）。

---

## 设计理由

1. 无失效缓存把数据错误变成永久错误；无上限缓存把内存变成定时炸弹。
2. 穿透/击穿/雪崩是缓存层最常见的三类线上事故，都有成熟对策。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `ttl_fixed_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#ttl_fixed_unsafe -->
```python
def ttl_fixed_unsafe(base_seconds: int) -> float:
    """Counterexample for PY-DBT-005: identical TTLs expire together."""
    return float(base_seconds)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `ttl_with_jitter`）。

<!-- sync-code: examples/patterns/extended_rules.py#ttl_with_jitter -->
```python
def ttl_with_jitter(base_seconds: int, rand: random.Random) -> float:
    """TTL with +/-20% jitter to avoid synchronized expiry. Ref: PY-DBT-005."""
    return base_seconds * rand.uniform(0.8, 1.2)
```

---

## 适用边界与例外

1. 强一致读不走缓存或用读穿透校验，须写明一致性要求。
2. 进程内条目数有明确上限（如不超过数百条）且有重载机制的小字典缓存静态配置可无 TTL，但须有重载机制。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_005_ttl_jitter_spreads_expiry` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
