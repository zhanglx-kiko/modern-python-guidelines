# PY-LOG-003 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭

## 规则元数据

```toml
id = "PY-LOG-003"
title_zh = "按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭"
title_en = "Choose Log Levels by Actionability: ERROR Requires Action, DEBUG Stays Off by Default"
level = "reference"
level_zh = "参考"
chapter_number = 10
chapter_zh = "第10章 日志、上下文与资源生命周期"
chapter_en = "Chapter 10 · Logging, Context, and Resource Lifecycles"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics."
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
symbol = "level_for_outcome"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "level_for_outcome_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_003_levels_by_actionability"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — logging levels"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-LOG-003", "按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭", "第10章 日志、上下文与资源生命周期", "日志级别", "ERROR 级别", "日志分级", "log level", "什么都打 ERROR", "DEBUG 日志刷屏", "日志太吵", "error 太多没人看", "log verbosity", "INFO 打太多"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭。

1. `ERROR` 表示需要人介入的失败；可自动恢复或预期内的拒绝用 `WARNING`/`INFO`，否则告警会被噪声淹没到无人看。
2. `INFO` 记生命周期与关键业务节点；`DEBUG` 记诊断细节且生产默认关闭，可按模块临时开启。
3. 级别语义全项目一致并写进运维手册，告警规则按级别与事件名配置而非全文匹配。

---

## 设计理由

1. 级别即告警契约：ERROR 泛滥等于没有告警，关键失败反而被埋。
2. DEBUG 默认开会带来性能与敏感数据双重风险。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `level_for_outcome_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#level_for_outcome_unsafe -->
```python
def level_for_outcome_unsafe(*, recovered: bool, needs_human: bool) -> int:
    """Counterexample for PY-LOG-003: everything is ERROR."""
    return logging.ERROR
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `level_for_outcome`）。

<!-- sync-code: examples/patterns/extended_rules.py#level_for_outcome -->
```python
def level_for_outcome(*, recovered: bool, needs_human: bool) -> int:
    """Map an outcome to a log level by actionability. Ref: PY-LOG-003."""
    if needs_human:
        return logging.ERROR
    if recovered:
        return logging.WARNING
    return logging.INFO
```

---

## 适用边界与例外

1. 短期故障排查可临时调高某模块级别，事后恢复并记录。
2. 审计日志独立于运行日志，不按本条分级。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_003_levels_by_actionability` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — logging levels](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
