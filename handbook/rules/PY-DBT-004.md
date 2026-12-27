# PY-DBT-004 数据库迁移应可回滚或向前修复，结构变更走 expand-contract

## 规则元数据

```toml
id = "PY-DBT-004"
title_zh = "数据库迁移应可回滚或向前修复，结构变更走 expand-contract"
title_en = "Migrations Must Be Reversible or Forward-Fixable; Use Expand-Contract for Schema Changes"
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
summary_en = "Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix."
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
symbol = "migration_plan"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "migration_plan_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_004_expand_contract_order"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-DBT-004", "数据库迁移应可回滚或向前修复，结构变更走 expand-contract", "第16章 数据库、事务与缓存一致性", "数据库迁移", "migration", "expand contract", "迁移回滚", "改表", "alembic", "迁移脚本", "回滚迁移", "schema change", "表结构变更", "先加后删字段", "加字段迁移"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 数据库迁移应可回滚或向前修复，结构变更走 expand-contract。

1. 结构变更分步：先加新列/新表（expand），双写或回填，切换读路径，确认无旧调用后再删旧结构（contract）；禁止一步到位改名/删列与新代码同批上线。
2. 每个迁移写明回滚方式或向前修复方案，并评估锁表时长与数据量；大表变更用在线工具或分批。
3. 迁移脚本幂等或有版本记录，重复执行不重复改数据；上线前在类生产数据量副本演练。

---

## 设计理由

1. 代码可回滚、数据难回滚；expand-contract 让任一步失败都能停在兼容状态。
2. 一步删改与发布耦合，旧版本实例在滚动发布期必然报错。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `migration_plan_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#migration_plan_unsafe -->
```python
def migration_plan_unsafe() -> list[str]:
    """Counterexample for PY-DBT-004: rename in place with the release."""
    return ["rename column in place and deploy together"]
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `migration_plan`）。

<!-- sync-code: examples/patterns/extended_rules.py#migration_plan -->
```python
def migration_plan() -> list[str]:
    """Expand-contract steps for renaming a column. Ref: PY-DBT-004."""
    return [
        "add new column (nullable)",
        "backfill and dual-write",
        "switch reads to new column",
        "drop old column after verification",
        "if a step fails: stop, keep old column, forward-fix or roll back reads",
    ]
```

---

## 适用边界与例外

1. 未上线新表可直接调整；已确认无消费者的结构可加速 contract，但须留调用量证据。
2. 紧急修复可走向前修复，事后补迁移记录与复盘。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_004_expand_contract_order` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
