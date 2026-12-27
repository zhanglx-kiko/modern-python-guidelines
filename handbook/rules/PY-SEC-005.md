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
applicability_zh = "外部给路径、服务端拼路径的场景：按名下载、静态文件服务、解压归档、用户指定文件名落盘。"
applicability_en = "Scenarios where outsiders supply a path and the server joins it: downloads by name, static files, archive extraction, user-named uploads."
summary_en = "Resolve the joined path and require it to be relative to the allowed root before reading or writing."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查判断不了运行时的符号链接指向哪、根目录里有没有被人放了指向外面的链接。",
]
not_covered_en = [
  "Static checks cannot know where symlinks point at runtime or whether a link inside the root escapes it.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "resolve_under_root"
description_zh = "resolve_under_root 先 resolve() 规范化再用 is_relative_to 校验落点，.. 和符号链接绕出去都会被拒。"
description_en = "resolve_under_root resolves first, then checks containment with is_relative_to, rejecting .. and symlink escapes."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "join_under_root_unsafe"
description_zh = "join_under_root_unsafe 直接 root / user_path，传 ../../etc/passwd 就能拼到根目录外面去。"
description_en = "join_under_root_unsafe does a bare root / user_path, so ../../etc/passwd lands outside the root."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_005_traversal_rejected"
description_zh = "正常文件名能拼到根内，../ 逃逸路径被拒绝，反例则确实拼到了根外。"

[[sources]]
title = "Python Standard Library — pathlib"
url = "https://docs.python.org/3/library/pathlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "pathlib 文档里 resolve() 与 is_relative_to 的语义：先规范化再判包含，本条的校验顺序就靠这两步。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-005", "外部路径必须规范化后校验仍在允许根目录内，防路径穿越", "第20章 安全编码及配置管理", "路径穿越", "path traversal", "目录穿越", "../ 校验", "路径校验", "跳出允许目录", "路径逃逸", "directory traversal", "任意文件读取", "用户传文件名", "文件名带 ../"]
preflight_zh = ["先定死允许的根目录是哪一个、由谁配置，根目录本身是符号链接时以 resolve 后的真实路径为准。", "想清楚写入场景的竞态：校验完到落盘之间父目录会不会被换成符号链接，高风险就得上目录 fd 约束。"]
required_evidence_zh = ["../、绝对路径、指向根外的符号链接三种输入各在测试里试一次，都被拒绝；正常相对路径照常放行。", "同前缀兄弟目录（如 root_evil）拼不进来，证明用的是路径包含判断而不是字符串前缀。"]
stop_conditions_zh = ["业务说不清允许根目录、或者要求任意路径都能读时停下，先把信任假设写进接口文档再动手。"]
human_decision_zh = ["公开只读目录是否放宽符号链接跟随、放宽到哪一层，由负责人结合暴露面拍板。"]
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

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查判断不了运行时的符号链接指向哪、根目录里有没有被人放了指向外面的链接。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_005_traversal_rejected`：正常文件名能拼到根内，../ 逃逸路径被拒绝，反例则确实拼到了根外。

---

## 权威来源

- [Python Standard Library — pathlib](https://docs.python.org/3/library/pathlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
