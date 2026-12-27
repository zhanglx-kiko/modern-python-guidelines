# PY-CLI-002 CLI 参数应在入口快速校验并给出可行动的用法提示

## 规则元数据

```toml
id = "PY-CLI-002"
title_zh = "CLI 参数应在入口快速校验并给出可行动的用法提示"
title_en = "Validate CLI Arguments Early with Actionable Usage Hints"
level = "reference"
level_zh = "参考"
chapter_number = 17
chapter_zh = "第17章 项目结构与模块边界"
chapter_en = "Chapter 17 · Project Structure and Module Boundaries"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Use argparse types/choices and early validation; error messages show the offending value class and how to fix."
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
symbol = "parse_positive_int"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "parse_positive_int_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cli_002_argument_validation"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — argparse"
url = "https://docs.python.org/3/library/argparse.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-CLI-002", "CLI 参数应在入口快速校验并给出可行动的用法提示", "第17章 项目结构与模块边界", "argparse 校验", "命令行参数", "用法提示", "cli validation", "参数错了早点报", "入口先校验参数", "怎么用没提示", "参数传错早报错", "invalid CLI argument", "argparse 报错", "usage message"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** CLI 参数应在入口快速校验并给出可行动的用法提示。

1. 参数类型、取值范围、互斥关系在入口用 argparse 的 `type`/`choices`/分组声明，非法输入在做任何副作用前失败。
2. 错误提示包含错在哪、期望什么、示例用法；不把堆栈甩给终端用户。
3. 危险操作（删除、覆盖、批量修改）提供 `--dry-run` 预览与显式确认开关，默认不静默执行。

---

## 设计理由

1. 入口校验让错误在最便宜的时刻暴露，避免跑到一半才发现参数非法、状态已改一半。
2. 可行动提示把支持成本降到最低：用户能自助修正。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `parse_positive_int_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#parse_positive_int_unsafe -->
```python
def parse_positive_int_unsafe(raw: str) -> int:
    """Counterexample for PY-CLI-002: accepts zero/negative silently."""
    return int(raw)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `parse_positive_int`）。

<!-- sync-code: examples/patterns/extended_rules.py#parse_positive_int -->
```python
def parse_positive_int(raw: str) -> int:
    """argparse type callable rejecting non-positive values. Ref: PY-CLI-002."""
    value = int(raw)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be positive, got {value}")
    return value
```

---

## 适用边界与例外

1. 内部脚本可简化提示，但仍须在副作用前校验关键参数。
2. 配置文件驱动的工具把校验放在配置加载期，原则相同。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cli_002_argument_validation` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
