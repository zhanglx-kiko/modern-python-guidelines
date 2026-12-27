# PY-FIO-002 文件写入应原子化：写临时文件后 os.replace，防半成品

## 规则元数据

```toml
id = "PY-FIO-002"
title_zh = "文件写入应原子化：写临时文件后 os.replace，防半成品"
title_en = "Write Files Atomically via Temp File plus os.replace"
level = "recommended"
level_zh = "推荐"
chapter_number = 11
chapter_zh = "第11章 文件、路径、编码与序列化"
chapter_en = "Chapter 11 · Files, Paths, Encoding, and Serialization"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target."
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
symbol = "write_text_atomic"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "write_text_direct_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_fio_002_atomic_write"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — os.replace / tempfile"
url = "https://docs.python.org/3/library/os.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-FIO-002", "文件写入应原子化：写临时文件后 os.replace，防半成品", "第11章 文件、路径、编码与序列化", "原子写", "os.replace", "临时文件写入", "atomic write", "写文件写一半崩了", "文件写坏了", "半成品文件", "先写临时文件再替换", "write to temp file", "原子替换文件", "断电文件损坏"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 文件写入应原子化：写临时文件后 os.replace，防半成品。

1. 覆盖写文件先写同目录临时文件，写完 `os.replace` 原子替换目标；进程中途崩溃不会留下写一半的文件。
2. 需要断电不丢时，替换前对临时文件 `fsync`，替换后对目录 `fsync`（平台支持范围内）。
3. 临时文件命名带随机后缀并在失败时清理，不覆盖他人正在写的文件。

---

## 设计理由

1. 直接覆盖写到一半崩溃，原文件就毁了——配置、状态文件这类场景这是真实事故，不是理论洁癖。
2. 同目录 replace 是原子操作，读者永远看到旧版或新版，不会看到中间态。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `write_text_direct_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#write_text_direct_unsafe -->
```python
def write_text_direct_unsafe(path: Path, content: str) -> None:
    """Counterexample for PY-FIO-002: crash mid-write corrupts the file."""
    path.write_text(content, encoding="utf-8")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `write_text_atomic`）。

<!-- sync-code: examples/patterns/extended_rules.py#write_text_atomic -->
```python
def write_text_atomic(path: Path, content: str) -> None:
    """Write via temp file + os.replace. Ref: PY-FIO-002."""
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
```

---

## 适用边界与例外

1. 追加日志类文件用追加模式，不走原子替换。
2. 超大文件复制评估磁盘双倍占用，可分片或流式方案替代。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_fio_002_atomic_write` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — os.replace / tempfile](https://docs.python.org/3/library/os.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
