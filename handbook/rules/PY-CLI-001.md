# PY-CLI-001 CLI 应分离 stdout 与 stderr 并用退出码表达结果类别

## 规则元数据

```toml
id = "PY-CLI-001"
title_zh = "CLI 应分离 stdout 与 stderr 并用退出码表达结果类别"
title_en = "CLIs Must Separate stdout from stderr and Encode Outcome Classes in Exit Codes"
level = "recommended"
level_zh = "推荐"
chapter_number = 17
chapter_zh = "第17章 项目结构与模块边界"
chapter_en = "Chapter 17 · Project Structure and Module Boundaries"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure."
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
symbol = "cli_exit_code"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "cli_exit_code_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cli_001_exit_code_classes"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — argparse"
url = "https://docs.python.org/3/library/argparse.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-CLI-001", "CLI 应分离 stdout 与 stderr 并用退出码表达结果类别", "第17章 项目结构与模块边界", "退出码", "stdout stderr", "CLI 输出", "exit code", "错误信息走 stderr", "结果别混日志", "stdout 被日志污染", "管道输出被污染", "nonzero exit", "sys.stderr", "exit status"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** CLI 应分离 stdout 与 stderr 并用退出码表达结果类别。

1. 正常结果（尤其机器可读输出）写 stdout，进度、警告、错误写 stderr，保证管道消费不被污染。
2. 退出码分工：0 成功；用法/参数错误与运行失败用不同非零码（如 2 与 1），并在 `--help` 或文档写明。
3. 批处理部分失败时逐项报告到 stderr，最终退出码反映是否全成功，不因单项失败丢弃已完成结果（除非契约要求全有全无）。

---

## 设计理由

1. stdout/stderr 混写让脚本与管道无法可靠消费输出。
2. 退出码是自动化判断成败的唯一可靠信号，靠解析文案必然脆弱。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `cli_exit_code_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#cli_exit_code_unsafe -->
```python
def cli_exit_code_unsafe(*, usage_error: bool, failures: int) -> int:
    """Counterexample for PY-CLI-001: always success, callers cannot tell."""
    return 0
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `cli_exit_code`）。

<!-- sync-code: examples/patterns/extended_rules.py#cli_exit_code -->
```python
def cli_exit_code(*, usage_error: bool, failures: int) -> int:
    """Map CLI outcome to an exit code. Ref: PY-CLI-001."""
    if usage_error:
        return 2
    return 1 if failures else 0
```

---

## 适用边界与例外

1. 纯交互工具可全走终端，但仍建议错误走 stderr。
2. 被守护进程托管的程序日志走日志系统，退出码语义不变。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cli_001_exit_code_classes` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
