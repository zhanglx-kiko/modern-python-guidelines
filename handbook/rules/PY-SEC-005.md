# PY-SEC-005 外部路径必须规范化后校验仍在允许根目录内，防路径穿越

## 规则元数据

```toml
id = "PY-SEC-005"
title_zh = "外部路径必须规范化后校验仍在允许根目录内，防路径穿越"
title_en = "Normalize External Paths and Verify They Stay Under the Allowed Root"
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
summary_en = "Resolve the joined path and require it to be relative to the allowed root before reading or writing."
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
symbol = "resolve_under_root"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "join_under_root_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_005_traversal_rejected"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — pathlib"
url = "https://docs.python.org/3/library/pathlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-005", "外部路径必须规范化后校验仍在允许根目录内，防路径穿越", "第20章 安全编码及配置管理", "路径穿越", "path traversal", "目录穿越", "../ 校验", "路径校验", "跳出允许目录", "路径逃逸", "directory traversal", "任意文件读取", "用户传文件名", "文件名带 ../"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 外部路径必须规范化后校验仍在允许根目录内，防路径穿越。

1. 把外部给定的相对路径拼到根目录后，必须先 `resolve()` 规范化（处理 `..`、符号链接），再校验结果仍在允许根目录内，不在则拒绝。
2. 校验对象是规范化后的**最终路径**，不是对输入字符串做 `..` 黑名单过滤；绝对路径输入同样须落入根目录才放行。
3. 解压归档、静态文件服务、按名下载等场景同样适用；写入前还要考虑父目录符号链接被替换的竞态，高风险场景用目录文件描述符约束。

---

## 设计理由

1. 字符串过滤漏得掉编码、符号链接与平台分隔符差异；规范化后比较路径语义才是可靠判据。
2. `Path.is_relative_to`（3.9+）给出明确的包含判断，避免手写前缀比较误放行同前缀兄弟目录。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `join_under_root_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#join_under_root_unsafe -->
```python
def join_under_root_unsafe(root: Path, user_path: str) -> Path:
    """Counterexample for PY-SEC-005: naive join allows ../ escape."""
    return root / user_path
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `resolve_under_root`）。

<!-- sync-code: examples/patterns/extended_rules.py#resolve_under_root -->
```python
def resolve_under_root(root: Path, user_path: str) -> Path:
    """Resolve user_path and require it under root. Ref: PY-SEC-005."""
    base = root.resolve()
    candidate = (base / user_path).resolve()
    if not candidate.is_relative_to(base):
        raise ValueError("path escapes allowed root")
    return candidate
```

---

## 适用边界与例外

1. 根目录本身即文件系统根或业务明确允许任意路径（如本地 CLI 由操作者指定输出）时不适用，但须在接口文档写明信任假设。
2. 只读且内容本就公开的路径仍须规范化并拒绝 `..` 穿越到根外；放宽的只是符号链接跟随策略，且须在代码评审中写明公开依据，但仍应防目录枚举之外的意外暴露。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_005_traversal_rejected` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — pathlib](https://docs.python.org/3/library/pathlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
