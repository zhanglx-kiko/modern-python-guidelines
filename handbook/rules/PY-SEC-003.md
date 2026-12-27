# PY-SEC-003 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串

## 规则元数据

```toml
id = "PY-SEC-003"
title_zh = "子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串"
title_en = "Invoke Subprocesses with Argument Lists and No Shell; Never Build Command Strings from Input"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string."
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
symbol = "build_echo_argv"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "build_echo_command_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_003_argv_keeps_input_as_data"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — subprocess (Security Considerations)"
url = "https://docs.python.org/3/library/subprocess.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-003", "子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串", "第20章 安全编码及配置管理", "命令注入", "shell=True", "subprocess 安全", "command injection", "拼命令", "shell 注入", "os.system 调用", "命令行注入", "参数列表调用", "shell injection", "拼接 shell 命令"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串。

1. 调用子进程必须传**参数列表**且 `shell=False`（默认），禁止把外部输入格式化进命令字符串再交给 shell 解析。
2. 可执行文件路径应固定或来自白名单；以 `-` 开头的外部参数须用 `--` 分隔或校验，防止被当作选项注入。
3. 子进程必须设超时并明确捕获输出的方式；环境变量只传必需项，不把秘密放进命令行参数（进程列表可见）。

---

## 设计理由

1. shell 会重新解析引号、分号、管道与命令替换，任何拼接都把数据变成代码；参数列表让每个参数保持数据身份。
2. 选项注入与秘密进 argv 是命令注入之外的两类常见事故，需与 shell 一并防。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `build_echo_command_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#build_echo_command_unsafe -->
```python
def build_echo_command_unsafe(message: str) -> str:
    """Counterexample for PY-SEC-003: input becomes part of a shell string."""
    return f"echo {message}"
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `build_echo_argv`）。

<!-- sync-code: examples/patterns/extended_rules.py#build_echo_argv -->
```python
def build_echo_argv(message: str) -> list[str]:
    """Build an argv list; the message stays one data argument. Ref: PY-SEC-003."""
    return [sys.executable, "-c", "import sys; print(sys.argv[1])", message]
```

---

## 适用边界与例外

1. 确需 shell 特性（管道、重定向）时，用 Python 代码组合多个参数列表调用或文件对象替代；无法替代时须固定命令模板、输入白名单并经安全评审。
2. 构建脚本中完全静态的命令仍建议参数列表，避免后续改动引入拼接。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_003_argv_keeps_input_as_data` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — subprocess (Security Considerations)](https://docs.python.org/3/library/subprocess.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
