# PY-AGT-002 AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出

## 规则元数据

```toml
id = "PY-AGT-002"
title_zh = "AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出"
title_en = "AI Edits Stay Minimal: Touch Only Task-Related Files; Propose Refactors Separately"
level = "reference"
level_zh = "参考"
chapter_number = 24
chapter_zh = "第24章 AI Coding Agent 协同规约"
chapter_en = "Chapter 24 · AI Coding Agent Collaboration"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification."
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
symbol = "diff_scope_ok"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "diff_scope_ok_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_agt_002_diff_scope"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 3
trigger_terms = ["PY-AGT-002", "AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出", "第24章 AI Coding Agent 协同规约", "最小修改", "改动范围", "ai 改代码范围", "minimal diff", "顺手重构", "别动无关文件", "只改相关文件", "改了一大片", "改动越小越好", "unrelated changes", "drive-by refactor", "改着改着范围变大"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出。

1. AI 代理只改任务必需的文件与行；发现的无关问题（格式、命名、疑似 bug）列出来报告，不顺手改。
2. 确需重构才能完成任务时，先说明范围与理由，单独提交并单独验证。
3. 提交前自查 diff：每一处改动都能对应到任务要求，对应不上的撤掉。

---

## 设计理由

1. 顺手改动是评审负担与回归风险的主要来源：diff 越大，越没人认真看，问题越容易混进去。
2. 最小范围让回滚粒度细，出问题只退一小块。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `diff_scope_ok_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#diff_scope_ok_unsafe -->
```python
def diff_scope_ok_unsafe(changed: list[str]) -> bool:
    """Counterexample for PY-AGT-002: any scope accepted."""
    return True
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `diff_scope_ok`）。

<!-- sync-code: examples/patterns/extended_rules.py#diff_scope_ok -->
```python
def diff_scope_ok(changed: list[str], allowed_prefixes: tuple[str, ...]) -> bool:
    """Check every changed file is in scope. Ref: PY-AGT-002."""
    roots = tuple(a.rstrip("/") + "/" for a in allowed_prefixes)
    return all(
        any(
            p == a.rstrip("/") or p.startswith(r)
            for a, r in zip(allowed_prefixes, roots, strict=True)
        )
        for p in changed
    )
```

---

## 适用边界与例外

1. 任务本身就是全仓格式化/批量迁移时按任务范围执行，仍单独提交。
2. 改动牵连的生成文件、锁文件同步属于任务范围。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_agt_002_diff_scope` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
