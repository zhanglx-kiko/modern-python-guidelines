# PY-FIO-001 文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误

## 规则元数据

```toml
id = "PY-FIO-001"
title_zh = "文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors=\"ignore\"` 掩盖解码错误"
title_en = "Specify Explicit UTF-8 Encoding for Text Files and Subprocesses; Never Mask Errors with `errors=\"ignore\"`"
level = "mandatory"
level_zh = "强制"
chapter_number = 11
chapter_zh = "第11章 文件、路径、编码与序列化"
chapter_en = "Chapter 11 · Files, Paths, Encoding, and Serialization"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有跨平台文本文件读写、子进程输出解码及重要状态文件替换操作。"
applicability_en = "Applies across Python 3.11–3.15 to cross-platform text file I/O, subprocess decoding, and durable file replacement."
summary_en = "Always pass explicit `encoding='utf-8'` (and `newline='\\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff `PLW1514`（`unspecified-encoding`）在锁定版本 `Ruff 0.17.7` 中仍属 preview 规则（未启用 `preview = true` 时选入不生效）；因此根仓库与稳定下游模板均未将其设为强制静态门禁，推荐结合 `python -X warn_default_encoding` 与跨编码测试检查。",
  "静态检查无法判断是否误用 `errors='ignore'` 静默丢字节，也无法验证跨卷原子替换与 Windows 文件句柄锁边界。",
]
not_covered_en = [
  "In pinned `Ruff 0.17.7`, `PLW1514` (`unspecified-encoding`) remains preview-only (no effect without `preview = true`), so neither root `pyproject.toml` nor stable downstream templates enable it; pair `python -X warn_default_encoding` with cross-encoding tests.",
  "Static checks do not prevent silent data loss via `errors='ignore'` or verify atomic replacement boundaries across filesystems and Windows file locks.",
]

[[automation.tools]]
tool = "ruff"
codes = ["PLW1514"]
config_status = "candidate"
scope_note_zh = "Ruff 0.17.7 中 `PLW1514`（`unspecified-encoding`）仍属 preview 候选规则（未开启 preview 模式时不生效），需结合 `python -X warn_default_encoding` 与跨编码测试共同落实。"
scope_note_en = "In Ruff 0.17.7, `PLW1514` (`unspecified-encoding`) is a preview-only candidate rule (no effect without preview mode); combine `python -X warn_default_encoding` with cross-encoding tests."

[[examples.compliant]]
path = "examples/patterns/resources_and_io.py"
symbol = "read_utf8_lines_strict"
description_zh = "显式传入 `encoding=\"utf-8\"` 严格读取文本行，遇到非法 UTF-8 字节立即抛出 `UnicodeDecodeError`。"
description_en = "Reads text with explicit `encoding='utf-8'`, raising `UnicodeDecodeError` on corrupt bytes."

[[examples.compliant]]
path = "examples/patterns/resources_and_io.py"
symbol = "write_text_atomic_utf8"
description_zh = "在目标同目录写入 UTF-8 LF 临时文件并关闭后调用 `os.replace`，避免半写入撕裂并清理失败残留。"
description_en = "Writes UTF-8 LF text into a sibling temp file and replaces via `os.replace` with failure cleanup."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "read_utf8_ignoring_errors_bug"
description_zh = "使用 `errors=\"ignore\"` 静默丢弃损坏字节，把受损文件伪装成正常文本。"
description_en = "Silently drops invalid UTF-8 bytes via `errors='ignore'`, masking data corruption."

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_py_fio_001_explicit_utf8_strict_and_atomic_replace"
description_zh = "验证含中文路径与扩展 Unicode 的原子 UTF-8 LF 写入、无临时文件残留及损坏字节严格拒收。"

[[sources]]
title = "PEP 686 — Make UTF-8 mode default"
url = "https://peps.python.org/pep-0686/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "PEP 686（Final，Python 3.15）将 UTF-8 Mode 设为默认，但 Python 3.11–3.14 在 Windows 默认仍受本地代码页影响。"

[[sources]]
title = "Python 3.15 Standard Library — os.replace"
url = "https://docs.python.org/3.15/library/os.html#os.replace"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "定义跨平台路径替换语义及同文件系统要求。"

[[sources]]
title = "Ruff Rule PLW1514 — unspecified-encoding"
url = "https://docs.astral.sh/ruff/rules/unspecified-encoding/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "核实 Ruff 0.17.7 中 `PLW1514` 候选规则的检测能力。"
[agent]
priority = 1
trigger_terms = ["PY-FIO-001", "文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors=\"ignore\"` 掩盖解码错误", "第11章 文件、路径、编码与序列化", "文件编码", "UTF-8", "open(", "subprocess 管道", "解码错误", "errors=\"ignore\"", "中文乱码", "encoding=None", "errors='ignore'", "errors='replace'", "UnicodeDecodeError", "打开文件没指定编码", "默认编码不一致"]
preflight_zh = ["确认输入文件、输出文件和子进程管道的编码协议。", "列出解码失败、非法 Unicode 和跨平台默认编码的预期。"]
required_evidence_zh = ["运行隔离验证，用 UTF-8 正常文本、非法字节和子进程输出核对失败行为。", "检查所有读写入口的显式 encoding 与 errors 策略。"]
stop_conditions_zh = ["外部编码协议或错误处理归属不清时停止。", "使用 errors=\"ignore\" 或未核对默认编码时不得宣称数据完整。"]
human_decision_zh = ["需要改变文件格式、兼容旧编码或错误恢复策略时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 凡需兼容 Python `3.11–3.15` 及跨平台环境的文本文件读写与子进程管道处理，**必须**显式指定协议编码（默认 `encoding="utf-8"`，写出规范文本文件时同时指定 `newline="\n"`），**严禁**依赖操作系统默认区域代码页，也**严禁**使用 `errors="ignore"` 静默丢弃无法解码的字节流。对重要状态或配置文件的更新，应采用“同目录临时文件 + `os.replace`”防止半写入损坏。

---

## 设计理由

1. **跨版本与跨平台编码差异（PEP 686）**：Python `3.15` 才默认启用 UTF-8 Mode；在 `3.11–3.14` 的中文 Windows 环境下，省略 `encoding` 会落入 GBK（`cp936`），读写 UTF-8 中文或扩展 Unicode 立刻乱码或崩溃。
2. **`errors="ignore"` 制造静默数据损坏**：损坏字节被悄无声息删掉后，上层业务会继续处理残缺字符串并写入持久化存储。
3. **半写入与 Windows 句柄边界**：直接覆写目标文件在进程异常中断时会残留半截文件；使用同目录临时文件并在关闭句柄后调用 `os.replace` 可避免撕裂（注意 Windows 上若另一进程以冲突共享模式打开目标文件，`os.replace` 会抛出 `PermissionError`）。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `read_utf8_ignoring_errors_bug`）。遇到非法字节 `b"ok\xff\xfeend"` 时静默返回 `"okend"`。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#read_utf8_ignoring_errors_bug -->
```python
def read_utf8_ignoring_errors_bug(path: Path) -> str:
    """Counterexample for PY-FIO-001: ``errors='ignore'`` silently drops corrupt bytes."""
    return path.read_bytes().decode("utf-8", errors="ignore")
```

---

## 合规正例

源码位置：[`examples/patterns/resources_and_io.py`](../../examples/patterns/resources_and_io.py)（函数 `read_utf8_lines_strict` 与 `write_text_atomic_utf8`）。

<!-- sync-code: examples/patterns/resources_and_io.py#read_utf8_lines_strict -->
```python
def read_utf8_lines_strict(path: Path) -> list[str]:
    """Read lines with explicit UTF-8 encoding, rejecting invalid byte sequences.

    Ref: PY-FIO-001. Never relies on platform locale defaults (which are GBK on
    Chinese Windows in Python 3.11–3.14) and never suppresses decode errors via
    ``errors="ignore"``.
    """
    with path.open("r", encoding="utf-8") as handle:
        return [line.rstrip("\r\n") for line in handle]
```

<!-- sync-code: examples/patterns/resources_and_io.py#write_text_atomic_utf8 -->
```python
def write_text_atomic_utf8(target: Path, content: str) -> None:
    """Write UTF-8 LF text via a same-directory temporary file and ``os.replace``.

    Ref: PY-FIO-001. Writes and flushes into a sibling temporary file in
    ``target.parent`` before closing and calling ``os.replace`` so an interrupted
    write does not leave a truncated file at ``target`` (note: on Windows,
    replacing fails with ``PermissionError`` if another process holds an exclusive
    open handle to ``target``).
    """
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_tmp = tempfile.mkstemp(
        dir=str(target.parent),
        prefix=f".{target.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(raw_tmp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(normalized)
            handle.flush()
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
```

---

## 适用边界与例外

1. **明确遵循非 UTF-8 外部协议**：例如读取外部明确约定为 GB18030 或带 BOM UTF-8（Excel CSV）的文件时，应显式声明对应编码（`encoding="gb18030"` 或 `encoding="utf-8-sig"`），而非省略参数。
2. **受限终端日志展示**：仅在向编码受限的控制台管道打印诊断文本时，可采用无损可逆转义（`errors="backslashreplace"`，参见本仓库 `tools/_common.py` `sanitize_console_text`），绝不在数据解析路径使用 `errors="ignore"`。

---

## 检查工具与覆盖边界

- **工具映射**。`coverage = "manual"`，`requires_human_review = true`。`PLW1514` 仅登记为候选，当前根配置和稳定下游模板均未启用 preview。

---

## 对应自动化测试

- [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)（`test_py_fio_001_explicit_utf8_strict_and_atomic_replace`）：验证中文目录与扩展字符 UTF-8 LF 原子替换、无临时文件残留及损坏字节严格抛出 `UnicodeDecodeError`。

---

## 权威来源

- [PEP 686 — Make UTF-8 mode default](https://peps.python.org/pep-0686/)（`pep`，Final，Python 3.15，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — `os.replace`](https://docs.python.org/3.15/library/os.html#os.replace)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Ruff Rule PLW1514](https://docs.astral.sh/ruff/rules/unspecified-encoding/)（`tool-docs`，核验日期：`2026-12-16`）
