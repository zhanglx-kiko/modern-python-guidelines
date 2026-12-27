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
applicability_zh = "给服务定日志级别和告警规则时用；审计日志独立成体系，不按这条分级。"
applicability_en = "Setting log levels and alert rules for a service; audit logs are a separate system and not graded by this rule."
summary_en = "Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具分不清一次失败到底要不要人爬起来处理，级别选得对不对只能靠值班体验和告警噪声回看。",
]
not_covered_en = [
  "Tools cannot tell whether a failure truly needs a human; level choices are judged by on-call experience and alert noise.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "level_for_outcome"
description_zh = "level_for_outcome 按可行动性分：要人处理才 ERROR、自动恢复了 WARNING、正常节点 INFO。"
description_en = "level_for_outcome grades by actionability: ERROR only when a human must act, WARNING when auto-recovered, INFO for normal milestones."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "diagnostic_level"
description_zh = "DEBUG 只在显式开启时用，默认 INFO。"
description_en = "DEBUG only when explicitly switched on."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "level_for_outcome_unsafe"
description_zh = "level_for_outcome_unsafe 不管什么情况都报 ERROR，告警迟早被噪声淹到没人看。"
description_en = "level_for_outcome_unsafe returns ERROR for everything, so alerts drown in noise until nobody looks."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_log_003_levels_by_actionability"
description_zh = "三种结局分别映射到 WARNING、ERROR，并对照反例把已恢复的情况也报成 ERROR。"

[[sources]]
title = "Python Standard Library — logging levels"
url = "https://docs.python.org/3/library/logging.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "logging 文档的级别定义：ERROR 是严重问题、DEBUG 是诊断细节，本条把这套语义和告警绑在一起。"
[agent]
priority = 3
trigger_terms = ["第10章 日志、上下文与资源生命周期", "PY-LOG-003", "按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭", "日志级别", "ERROR 级别", "日志分级", "log level", "什么都打 ERROR", "DEBUG 日志刷屏", "日志太吵", "error 太多没人看", "log verbosity", "INFO 打太多"]
preflight_zh = ["先问这条日志半夜响起来要不要有人处理：要，才配 ERROR；能自动恢复或属预期拒绝的降到 WARNING/INFO。", "DEBUG 里会不会带敏感数据、生产默认关没关，先确认再决定记什么。"]
required_evidence_zh = ["列出改动涉及的日志点及其级别，每条 ERROR 都能说清谁来处理、处理什么。", "生产配置里 DEBUG 默认关闭，临时调高某个模块有恢复记录，运行日志里能核对。"]
stop_conditions_zh = ["某个失败到底算不算需要人介入、业务和运维说法不一致时停下，先把告警契约谈定再落级别。"]
human_decision_zh = ["ERROR 的告警阈值和值班响应预期由负责人定，级别语义写进运维手册后不再各写各的。"]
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

<!-- sync-code: examples/patterns/extended_rules.py#diagnostic_level -->
```python
def diagnostic_level(*, debug_enabled: bool) -> int:
    """DEBUG only when explicitly switched on. Ref: PY-LOG-003."""
    return logging.DEBUG if debug_enabled else logging.INFO
```

---

## 适用边界与例外

1. 短期故障排查可临时调高某模块级别，事后恢复并记录。
2. 审计日志独立于运行日志，不按本条分级。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具分不清一次失败到底要不要人爬起来处理，级别选得对不对只能靠值班体验和告警噪声回看。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_log_003_levels_by_actionability`：三种结局分别映射到 WARNING、ERROR，并对照反例把已恢复的情况也报成 ERROR。

---

## 权威来源

- [Python Standard Library — logging levels](https://docs.python.org/3/library/logging.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
