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
applicability_zh = "AI 代理改代码的每一次任务；任务本身是全仓格式化或批量迁移时按任务范围执行，仍单独提交。"
applicability_en = "Every AI-agent code change; repo-wide formatting or migration tasks follow their stated scope but still land as separate commits."
summary_en = "Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看得出 diff 多大，但哪处改动算任务必需、哪处是顺手重构，要对着任务要求逐处核。",
]
not_covered_en = [
  "Tools can measure diff size, but which hunks are task-essential versus drive-by refactoring needs checking against the task.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "diff_scope_ok"
description_zh = "diff_scope_ok 先规范化路径再逐个核对范围，src_evil 同前缀冒充和 src/../secret.py 这种绕法都拦得住。"
description_en = "diff_scope_ok normalizes paths before checking scope, rejecting same-prefix impostors like src_evil and traversals like src/../secret.py."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "diff_scope_ok_unsafe"
description_zh = "diff_scope_ok_unsafe 对任何改动范围都放行，顺手改的东西全混进 diff 里没人审得动。"
description_en = "diff_scope_ok_unsafe accepts any scope, so drive-by changes flood the diff beyond what reviewers can check."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_agt_002_diff_scope"
description_zh = "范围内文件放行，范围外、同前缀冒充、含 .. 的绕行路径都拒绝，反例则什么都放行。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：最小范围、顺手问题只报告不顺手改、重构单独提交，是本手册给 AI 代理的改动纪律。"
[agent]
priority = 3
trigger_terms = ["第24章 AI Coding Agent 协同规约", "PY-AGT-002", "AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出", "最小修改", "改动范围", "ai 改代码范围", "minimal diff", "顺手重构", "别动无关文件", "只改相关文件", "改了一大片", "改动越小越好", "unrelated changes", "drive-by refactor", "改着改着范围变大"]
preflight_zh = ["动手前先把任务允许改的文件范围列出来，生成文件和锁文件的同步算不算范围内先说清。", "路上发现的无关问题（格式、命名、疑似 bug）先记下来报告，不顺手改。"]
required_evidence_zh = ["提交前自查 diff 并跑一遍相关测试，每一处改动都能对应到任务要求，对应不上的已经撤掉。", "确需的重构单独提交、单独验证，评审能分开看。"]
stop_conditions_zh = ["不重构就完不成任务、且重构范围超出原任务时停下，先说明范围与理由请人确认再扩。", "改动牵连到并行工作正在改的文件时停下，先协调别互相覆盖。"]
human_decision_zh = ["任务范围扩到多大、顺手发现的问题现在修还是排期，由负责人拍板。"]
```

---

## 规则正文

**【参考】** AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出。

1. AI 代理只改任务必需的文件与行；发现的无关问题（格式、命名、疑似 bug）列出来报告，不顺手改。
2. 确需重构才能完成任务时，先说明范围与理由，单独提交并单独验证。
3. 提交前自查 diff：每一处改动都能对应到任务要求，对应不上的撤掉。范围核对要先规范化路径再比前缀，`src/../secret.py` 这种带 `..` 的路径不能靠前缀蒙混过关。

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
    """Check every changed file is in scope. Ref: PY-AGT-002.

    Paths are normalized segment by segment first: ``src/../secret.py``
    must not sneak through on its ``src/`` prefix, and absolute paths
    or any ``..`` segment are rejected outright.
    """

    def normalize(raw: str) -> str | None:
        parts = []
        for segment in raw.replace("\\", "/").split("/"):
            if segment in ("", "."):
                continue
            if segment == "..":
                return None
            parts.append(segment)
        if raw.startswith(("/", "\\")) or (len(raw) > 1 and raw[1] == ":"):
            return None
        return "/".join(parts)

    roots: list[str] = []
    for prefix in allowed_prefixes:
        root = normalize(prefix)
        if not root:
            return False
        roots.append(root)
    for raw in changed:
        path = normalize(raw)
        if not path:
            return False
        if not any(path == root or path.startswith(root + "/") for root in roots):
            return False
    return True
```

---

## 适用边界与例外

1. 任务本身就是全仓格式化/批量迁移时按任务范围执行，仍单独提交。
2. 改动牵连的生成文件、锁文件同步属于任务范围。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看得出 diff 多大，但哪处改动算任务必需、哪处是顺手重构，要对着任务要求逐处核。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_agt_002_diff_scope`：范围内文件放行，范围外、同前缀冒充、含 .. 的绕行路径都拒绝，反例则什么都放行。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
