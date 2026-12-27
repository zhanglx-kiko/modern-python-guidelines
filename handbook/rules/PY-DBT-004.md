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
applicability_zh = "已上线数据库的结构变更：改名、删列、拆表；还没上线的表随便调整，不归这条管。"
applicability_en = "Schema changes on a live database — renames, column drops, table splits; tables not yet launched are exempt."
summary_en = "Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了滚动发布期间新旧代码各跑什么版本、回填要跑多久、锁表影响多大。",
]
not_covered_en = [
  "Tools cannot judge which code versions run during a rolling deploy, how long backfill takes, or lock impact.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "migration_plan"
description_zh = "migration_plan 把改名拆成加新列、回填双写、切读、确认后再删旧列，并写了失败时停在哪一步。"
description_en = "migration_plan splits a rename into add column, backfill with dual-write, switch reads, then drop the old column, with a failure stop point."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "apply_migration_steps"
description_zh = "迁移步骤有版本记录，已执行的跳过，重复跑不重复改。"
description_en = "Idempotent migration runner with a version record."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "migration_plan_unsafe"
description_zh = "migration_plan_unsafe 一步原地改名还和新代码同批上线，滚动发布期的旧实例必然报错。"
description_en = "migration_plan_unsafe renames in place in the same release as new code, so old instances break during rolling deploy."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "rerun_migration_unsafe"
description_zh = "不看记录全量重跑，已完成的步骤再改一遍。"
description_en = "Counterexample for PY-DBT-004: every step re-runs, record or not."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_004_expand_contract_order"
description_zh = "计划步骤以 add 开头、drop 在确认之后且包含回滚说明，反例只有一步到位的一条。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：expand-contract 分步走、每步可停在兼容状态，是本手册对结构变更的默认打法。"
[agent]
priority = 2
trigger_terms = ["第16章 数据库、事务与缓存一致性", "PY-DBT-004", "数据库迁移应可回滚或向前修复，结构变更走 expand-contract", "数据库迁移", "migration", "expand contract", "迁移回滚", "改表", "alembic", "迁移脚本", "回滚迁移", "schema change", "表结构变更", "先加后删字段", "加字段迁移"]
preflight_zh = ["先确认线上跑着哪些代码版本、旧结构还有谁在读，调用量没数据就先埋点再排 contract 的时间。", "估数据量和锁表时长：大表要在线工具或分批，回填脚本幂等不幂等先想清。"]
required_evidence_zh = ["迁移在类生产数据量的副本上演练过，时长和锁影响有数字，重复运行不会重复改数据。", "每一步失败时停在哪、怎么向前修复或回滚读路径，写在迁移说明里而不是口头约定。"]
stop_conditions_zh = ["业务要求改名删列和新代码同一批上线、且不接受双写过渡时停下，先把滚动发布期的报错风险讲清再定。", "回填量大到要跑几小时又没有分批限速方案时停下，别直接在生产上开跑。"]
human_decision_zh = ["双写过渡期留多久、旧结构何时 contract、紧急修复走不走向前修复，由负责人拍板。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#rerun_migration_unsafe -->
```python
def rerun_migration_unsafe(steps: list[str], run: object) -> list[str]:
    """Counterexample for PY-DBT-004: every step re-runs, record or not."""
    assert callable(run)
    for step in steps:
        run(step)
    return list(steps)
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

<!-- sync-code: examples/patterns/extended_rules.py#apply_migration_steps -->
```python
def apply_migration_steps(
    steps: Sequence[str], applied: set[str], run: Callable[[str], None]
) -> list[str]:
    """Idempotent migration runner with a version record. Ref: PY-DBT-004.

    Steps already recorded in ``applied`` are skipped, so re-running a
    half-finished migration does not redo finished work.
    """
    done_now: list[str] = []
    for step in steps:
        if step in applied:
            continue
        run(step)
        applied.add(step)
        done_now.append(step)
    return done_now
```

---

## 适用边界与例外

1. 未上线新表可直接调整；已确认无消费者的结构可加速 contract，但须留调用量证据。
2. 紧急修复可走向前修复，事后补迁移记录与复盘。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了滚动发布期间新旧代码各跑什么版本、回填要跑多久、锁表影响多大。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_004_expand_contract_order`：计划步骤以 add 开头、drop 在确认之后且包含回滚说明，反例只有一步到位的一条。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
