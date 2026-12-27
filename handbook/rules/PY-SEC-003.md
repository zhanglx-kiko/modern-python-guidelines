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
applicability_zh = "凡是调外部命令的地方：subprocess 起工具、转码、调系统命令都算，构建脚本里的静态命令也建议照此写。"
applicability_en = "Anywhere an external command runs — subprocess tools, transcoders, system commands; static build-script commands should follow suit."
summary_en = "Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查能抓 shell=True 字面量，但抓不住参数里混进的秘密、选项注入和可执行文件路径来源。",
]
not_covered_en = [
  "Static checks catch a literal shell=True but not secrets in argv, option injection, or where the executable path came from.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "build_echo_argv"
description_zh = "build_echo_argv 返回参数列表，message 始终是独立的一个参数，里面的分号管道不会被 shell 重新解析。"
description_en = "build_echo_argv returns an argv list where the message stays one argument; semicolons and pipes are never re-parsed by a shell."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "build_echo_command_unsafe"
description_zh = "build_echo_command_unsafe 把 message 拼进 echo 命令字符串，交给 shell 后输入就变成了命令的一部分。"
description_en = "build_echo_command_unsafe formats the message into an echo command string, turning input into part of the command."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_003_argv_keeps_input_as_data"
description_zh = "把带分号和空格的载荷当参数传进去，子进程原样打印它，证明输入没被 shell 执行。"

[[sources]]
title = "Python Standard Library — subprocess (Security Considerations)"
url = "https://docs.python.org/3/library/subprocess.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "subprocess 文档的安全注意事项：shell=True 时参数会被 shell 解析，这正是本条禁用拼接的出处。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-003", "子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串", "第20章 安全编码及配置管理", "命令注入", "shell=True", "subprocess 安全", "command injection", "拼命令", "shell 注入", "os.system 调用", "命令行注入", "参数列表调用", "shell injection", "拼接 shell 命令"]
preflight_zh = ["先确认可执行文件路径是写死的还是白名单选的，外部参数里有没有以 - 开头、可能被当成选项的值。", "想清楚超时设多久、stdout/stderr 怎么收、环境变量只传哪几项，秘密一律不进命令行参数。"]
required_evidence_zh = ["用带 ; 和 $(...) 的输入实际运行一次，输出里它只是普通文本、没有多执行任何命令。", "给出实际调用代码，能看到参数列表、shell=False（或默认）和明确的 timeout。"]
stop_conditions_zh = ["需求确实离不开管道、重定向等 shell 特性、又拼不出等价的参数列表组合时停下，走安全评审再决定。"]
human_decision_zh = ["确需 shell 时命令模板固定到什么程度、输入白名单放哪些值，由负责人评审拍板。"]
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

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查能抓 shell=True 字面量，但抓不住参数里混进的秘密、选项注入和可执行文件路径来源。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_003_argv_keeps_input_as_data`：把带分号和空格的载荷当参数传进去，子进程原样打印它，证明输入没被 shell 执行。

---

## 权威来源

- [Python Standard Library — subprocess (Security Considerations)](https://docs.python.org/3/library/subprocess.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
