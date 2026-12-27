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
applicability_zh = "会被脚本和管道消费的命令行工具；纯交互工具可放宽，但错误走 stderr 仍是好习惯。"
applicability_en = "Command-line tools consumed by scripts and pipes; purely interactive tools may relax this, though errors on stderr remain good practice."
summary_en = "Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具分不清哪行输出是结果、哪行是进度，退出码语义有没有写进文档也查不出来。",
]
not_covered_en = [
  "Tools cannot tell result lines from progress lines, nor whether exit-code semantics are documented.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "cli_exit_code"
description_zh = "cli_exit_code 把结果分成三类：成功 0、运行失败 1、用法错误 2，调用方看码就知道下一步怎么办。"
description_en = "cli_exit_code splits outcomes into 0 success, 1 runtime failure, 2 usage error, so callers know what to do next."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "cli_exit_code_unsafe"
description_zh = "cli_exit_code_unsafe 永远返回 0，脚本以为全成功了，失败被悄悄吞掉。"
description_en = "cli_exit_code_unsafe always returns 0, so scripts believe everything succeeded and failures vanish."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cli_001_exit_code_classes"
description_zh = "成功、部分失败、用法错误三种情况分别得到 0、1、2，反例三种情况全是 0。"

[[sources]]
title = "Python Standard Library — argparse"
url = "https://docs.python.org/3/library/argparse.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "argparse 文档里用法错误默认退出码 2，本条在此基础上把运行失败和用法错误分开。"
[agent]
priority = 2
trigger_terms = ["第17章 项目结构与模块边界", "PY-CLI-001", "CLI 应分离 stdout 与 stderr 并用退出码表达结果类别", "退出码", "stdout stderr", "CLI 输出", "exit code", "错误信息走 stderr", "结果别混日志", "stdout 被日志污染", "管道输出被污染", "nonzero exit", "sys.stderr", "exit status"]
preflight_zh = ["先定这个工具的输出谁在消费：人看、管道还是 CI，机器可读的结果必须独占 stdout。", "退出码表先列出来写进 --help：成功、用法错、运行失败各是几，批处理部分失败算哪类。"]
required_evidence_zh = ["把 stdout 重定向到文件或管道，里面只有结果没有进度和警告，错误信息全在 stderr。", "故意传错参数和制造运行失败各跑一次，退出码分别是约定的两个非零值。"]
stop_conditions_zh = ["已有脚本在靠解析输出文案判断成败、改退出码会打破它们时停下，先谈兼容期再改。"]
human_decision_zh = ["退出码细分到几类、部分失败算成功还是失败，由负责人结合调用方约定拍板。"]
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

- **覆盖程度**：`manual`（人工与测试覆盖）。工具分不清哪行输出是结果、哪行是进度，退出码语义有没有写进文档也查不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cli_001_exit_code_classes`：成功、部分失败、用法错误三种情况分别得到 0、1、2，反例三种情况全是 0。

---

## 权威来源

- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
