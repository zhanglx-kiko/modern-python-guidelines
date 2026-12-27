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
applicability_zh = "命令行入口的参数校验，配置文件驱动的工具把同一原则放在配置加载期；内部脚本可简化提示但校验不能省。"
applicability_en = "Argument validation at CLI entry; config-driven tools apply the same principle at config load. Internal scripts may simplify messages but not skip checks."
summary_en = "Use argparse types/choices and early validation; error messages show the offending value class and how to fix."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了提示文案对用户够不够可行动，危险操作该不该加确认也得看场景。",
]
not_covered_en = [
  "Tools cannot judge whether an error message is actionable for users or whether a dangerous operation needs confirmation.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "parse_positive_int"
description_zh = "parse_positive_int 作为 argparse 的 type 函数在入口就拦下零和负数，错误信息写清期望什么。"
description_en = "parse_positive_int plugs into argparse as a type callable, rejecting zero and negatives at entry with a clear expectation."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "build_cli_parser"
description_zh = "choices 与互斥组在入口声明，非法组合进不了业务。"
description_en = "Entry-point validation declared, not hand-rolled."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "plan_dangerous_action"
description_zh = "危险操作先 dry-run 预览，执行要显式确认。"
description_en = "Preview by default; execute only on explicit confirm."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "parse_positive_int_unsafe"
description_zh = "parse_positive_int_unsafe 只做 int() 转换，0 和负数一路放行到业务里才出问题。"
description_en = "parse_positive_int_unsafe only calls int(), letting 0 and negatives through to fail later inside the logic."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "plan_dangerous_action_unsafe"
description_zh = "不预览不确认直接覆盖。"
description_en = "Counterexample for PY-CLI-002: overwrites without asking anyone."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_cli_002_argument_validation"
description_zh = "正数正常解析，0 被 ArgumentTypeError 拦下，反例则把 0 原样放行。"

[[sources]]
title = "Python Standard Library — argparse"
url = "https://docs.python.org/3/library/argparse.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "argparse 文档的 type/choices 与互斥分组：校验声明在入口，是本条快速失败的落点。"
[agent]
priority = 3
trigger_terms = ["第17章 项目结构与模块边界", "PY-CLI-002", "CLI 参数应在入口快速校验并给出可行动的用法提示", "argparse 校验", "命令行参数", "用法提示", "cli validation", "参数错了早点报", "入口先校验参数", "怎么用没提示", "参数传错早报错", "invalid CLI argument", "argparse 报错", "usage message"]
preflight_zh = ["先列参数的类型、范围、互斥关系，哪些非法组合要在产生任何副作用之前就拦下。", "危险操作（删、覆盖、批量改）先想好 --dry-run 预览和确认开关长什么样，默认不静默执行。"]
required_evidence_zh = ["测试里传非法参数时在动任何文件和数据之前就失败，提示里有错在哪、期望什么和示例用法。", "危险命令带 --dry-run 跑一遍只打印将要做什么、不真执行，输出能核对范围。"]
stop_conditions_zh = ["参数合法性依赖运行时状态、入口处判不了时停下，先定分层校验的边界，别把堆栈甩给用户兜底。"]
human_decision_zh = ["确认开关是交互式询问还是显式 flag、dry-run 是否必备，由负责人结合使用场景定。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#plan_dangerous_action_unsafe -->
```python
def plan_dangerous_action_unsafe(*, dry_run: bool, confirmed: bool) -> str:
    """Counterexample for PY-CLI-002: overwrites without asking anyone."""
    return "execute"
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

<!-- sync-code: examples/patterns/extended_rules.py#build_cli_parser -->
```python
def build_cli_parser() -> argparse.ArgumentParser:
    """Entry-point validation declared, not hand-rolled. Ref: PY-CLI-002.

    ``choices`` bounds the format, the mutually exclusive group rejects
    ``--json --text`` together, and the dangerous switch defaults off.
    """
    parser = argparse.ArgumentParser(prog="importer")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true")
    group.add_argument("--text", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true", help="confirm the overwrite")
    return parser
```

<!-- sync-code: examples/patterns/extended_rules.py#plan_dangerous_action -->
```python
def plan_dangerous_action(*, dry_run: bool, confirmed: bool) -> str:
    """Preview by default; execute only on explicit confirm. Ref: PY-CLI-002."""
    if dry_run:
        return "preview"
    if not confirmed:
        raise ValueError("refusing to overwrite without --yes (or use --dry-run)")
    return "execute"
```

---

## 适用边界与例外

1. 内部脚本可简化提示，但仍须在副作用前校验关键参数。
2. 配置文件驱动的工具把校验放在配置加载期，原则相同。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了提示文案对用户够不够可行动，危险操作该不该加确认也得看场景。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_cli_002_argument_validation`：正数正常解析，0 被 ArgumentTypeError 拦下，反例则把 0 原样放行。

---

## 权威来源

- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
