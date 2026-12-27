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
applicability_zh = "覆盖写配置、状态文件这类写一半会出事的文件；追加日志走追加模式，超大文件要评估双倍磁盘。"
applicability_en = "Overwriting files where a half-written result hurts — config and state files; append logs use append mode, huge files need disk headroom checks."
summary_en = "Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出这份文件丢了有多严重、要不要 fsync 到断电不丢的级别。",
  "原子替换会换掉 inode：示例只保留原文件权限位，属主、ACL、扩展属性和硬链接关系不保证保留，需要时另行处理。",
]
not_covered_en = [
  "Tools cannot tell how bad losing this file is or whether fsync-level durability is required.",
  "Atomic replace swaps the inode: the example preserves permission bits only, not owner, ACLs, xattrs, or hard links.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "write_text_atomic"
description_zh = "write_text_atomic 先写同目录临时文件再 os.replace，读者永远看到旧版或新版，失败还清理临时文件。"
description_en = "write_text_atomic writes a same-directory temp file then os.replace, so readers see old or new, never half; failures clean up."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "write_text_direct_unsafe"
description_zh = "write_text_direct_unsafe 直接覆盖目标文件，写到一半崩溃原文件就毁了。"
description_en = "write_text_direct_unsafe overwrites the target directly; a crash mid-write destroys the original."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_fio_002_atomic_write"
description_zh = "原子写后内容是 LF 换行的新版、原权限位保留、目录里不留临时文件，反例直写也能写对、差别在崩溃时。"

[[sources]]
title = "Python Standard Library — os.replace / tempfile"
url = "https://docs.python.org/3/library/os.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "os.replace 与 tempfile 文档：同目录替换是原子操作，临时文件要和目标同目录才成立。"
[agent]
priority = 2
trigger_terms = ["第11章 文件、路径、编码与序列化", "PY-FIO-002", "文件写入应原子化：写临时文件后 os.replace，防半成品", "原子写", "os.replace", "临时文件写入", "atomic write", "写文件写一半崩了", "文件写坏了", "半成品文件", "先写临时文件再替换", "write to temp file", "原子替换文件", "断电文件损坏"]
preflight_zh = ["先确认临时文件和目标在同一目录（同一文件系统），跨目录 replace 就不原子了。", "这份文件要不要断电不丢先定：要的话替换前 fsync 文件、替换后 fsync 目录。"]
required_evidence_zh = ["测试中模拟写一半失败，目标文件还是旧版完好，临时文件被清理干净。", "并发读者在替换前后读到的都是完整版本，没有中间态。"]
stop_conditions_zh = ["文件大到双倍磁盘占用扛不住、或目标在只读/网络文件系统上时停下，先定分片或流式方案。"]
human_decision_zh = ["耐久级别定到进程崩溃还是断电、临时文件保留多久便于排查，由负责人拍板。"]
```

---

## 规则正文

**【推荐】** 文件写入应原子化：写临时文件后 os.replace，防半成品。

1. 覆盖写文件先写同目录临时文件，写完 `os.replace` 原子替换目标；进程中途崩溃不会留下写一半的文件。
2. 需要断电不丢时，替换前对临时文件 `fsync`，替换后对目录 `fsync`（平台支持范围内）。
3. 临时文件命名带随机后缀并在失败时清理，不覆盖他人正在写的文件。文本写入同时写明 `encoding="utf-8"` 与 `newline="\n"`（与 PY-FIO-001 对齐）；`mkstemp` 建出的临时文件是 0600，替换已有文件时把原权限位带过去，别悄悄把文件改成只有属主能读。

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
def write_text_atomic(path: Path, content: str, *, durable: bool = False) -> None:
    """Write via temp file + os.replace. Ref: PY-FIO-002.

    Line endings are normalized to LF (same contract as PY-FIO-001).
    When replacing an existing file its permission bits are carried
    over, since mkstemp creates the temp file as 0600; ownership,
    ACLs and xattrs are not preserved by an atomic replace. Pass
    ``durable=True`` when the write must survive power loss: the temp
    file is fsynced before the replace and, on POSIX, the directory
    after it. Windows cannot open a directory this way, so there the
    file fsync is the strongest guarantee available here.
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
            if durable:
                fh.flush()
                os.fsync(fh.fileno())
        if path.exists():
            os.chmod(tmp_name, path.stat().st_mode & 0o7777)
        os.replace(tmp_name, path)
        if durable and os.name == "posix":
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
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

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出这份文件丢了有多严重、要不要 fsync 到断电不丢的级别。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_fio_002_atomic_write`：原子写后内容是 LF 换行的新版、原权限位保留、目录里不留临时文件，反例直写也能写对、差别在崩溃时。

---

## 权威来源

- [Python Standard Library — os.replace / tempfile](https://docs.python.org/3/library/os.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
