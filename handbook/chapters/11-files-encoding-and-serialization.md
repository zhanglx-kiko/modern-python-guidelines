# 第11章 文件、路径、编码与序列化

> **本章关联正式规则**：
> - [PY-FIO-001 文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误](../rules/PY-FIO-001.md)（【强制】，Ruff `PLW1514` 在 `0.17.7` 仍属 preview 候选规则，可结合 `python -X warn_default_encoding` 验证；本章侧重区分文件级与记录级失败）
> - [PY-FIO-002 文件写入应原子化：写临时文件后 os.replace，防半成品](../rules/PY-FIO-002.md)（【推荐】）

## 1. 本章解决什么工程问题

跨平台处理文件时，需要同时核对路径、编码和记录边界。

1. **依赖隐式系统默认编码**：CPython `3.11`–`3.14` 在 Windows 上默认跟随系统区域代码页。没启用 UTF-8 模式、区域又是中文（代码页 `cp936`，即常说的 GBK）时，`open(path)` 读写 UTF-8 文件就会乱码或抛 `UnicodeDecodeError`/`UnicodeEncodeError`；换台区域设置不同、或开了 `PYTHONUTF8=1` 的机器，默认编码又不一样——同一份代码在两台机器上行为不同，这才是麻烦所在。
2. **依赖进程当前工作目录（CWD）定位项目内部资源**：用相对字符串 `"data/config.json"` 打开文件，从不同目录启动脚本或由 `pytest` 运行时全部报 `FileNotFoundError`。
3. **混淆整个文件损坏与单条记录非法**：逐行处理 JSONL/CSV 时，没有区分文件不存在/非 UTF-8 字节流（程序级失败）与某一行格式不合法（记录级隔离）。
4. **半写入损坏目标文件**：直接覆盖写重要配置文件或状态文件，写到一半进程崩溃或磁盘满，把原有合法文件也毁掉了。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 跨平台文件读写、子进程管道与数据序列化。
- **关键跨版本编码差异（2026-12-16 核验）**：
  - **[PEP 686](https://peps.python.org/pep-0686/)（Final，Python 3.15）**：自 **Python 3.15** 起，CPython 默认启用 UTF-8 Mode，未传 `encoding` 时文件与标准流默认采用 UTF-8；
  - **Python 3.11–3.14**：在 Windows 未设置 `PYTHONUTF8=1` 时，`open()`、`Path.read_text()` 与子进程管道默认仍使用系统区域代码页（中文区域常见 `cp936`/GBK，其他区域是各自的代码页，并非所有 Windows 都默认 GBK）；
  - **工程红线**：凡需支持 Python `3.11–3.14` 或可能部署在多种区域设置的源码，**必须始终显式传递 `encoding="utf-8"`**（在确实需要跟随平台本地编码的特殊场景使用 `encoding="locale"`），不能依赖默认编码。

---

## 3. 核心工程决策

### 3.1 `pathlib.Path` 与路径基准明确化

1. **默认使用 `pathlib.Path` 替代字符串拼接与零散 `os.path`**：用 `base_dir / "subdir" / filename` 拼接路径，避免硬编码 `\` 或 `/` 分隔符差异；对外接口接受 `Path | str` 时在入口第一时间转为 `Path(path)`。
2. **明确区分两类路径基准**：
   - **用户通过 CLI / 环境变量提供的外部路径**：相对路径自然按调用方当前工作目录（CWD）解析；
   - **仓库内部资源或包内数据文件**：**不要**假设 CWD 就是仓库根目录；应基于 `Path(__file__).resolve().parent`（本仓库如 `tools/_common.py` 中的 `REPO_ROOT`）或标准库 `importlib.resources.files(package)` 定位。
3. **防范路径穿越（Path Traversal）**：任何来自外部输入、规则元数据或压缩包的相对路径，拼接前必须校验非绝对路径、不含 `..` 逃逸，并在 `resolve()` 后用 `target.relative_to(allowed_root)` 确认仍在受控目录内（参见本仓库 [`ensure_repo_relative_path`](../../tools/_common.py)）。

### 3.2 显式编码、BOM 与换行策略

1. **读写文本显式指定 `encoding="utf-8"`**：写跨平台规范化文本文件（源码、JSON、Markdown、YAML）时同时显式指定 `newline="\n"`，防止 Windows 默认把 `\n` 转为 `\r\n` 导致整文件换行抖动。
2. **严格区分 UTF-8 无 BOM 与带 BOM 文件**：
   - 本仓库内部生成与维护的文本文件统一使用 **UTF-8 无 BOM**（与 `.editorconfig`、`.gitattributes` 一致）；
   - 读取外部来源（如 Excel 导出的 CSV）且协议明确允许 UTF-8 BOM 时，才显式使用 `encoding="utf-8-sig"`；不要在需要严格检验无 BOM 的工具中盲用 `utf-8-sig` 掩盖 BOM。
3. **不要用 `errors="ignore"` 掩盖解码错误**：遇到非法字节流应按严格 UTF-8 失败报错（或按协议明确转为文件级失败）；仅在向受限终端打印诊断日志时可采用无损可逆转义（如 `backslashreplace` 或 `ascii()`）避免控制台崩盘。

### 3.3 字节（`bytes`）与文本（`str`）的清晰边界

- **“字节三明治”原则**：在系统入口尽早将外部 `bytes` 按明确字符集 `decode` 为 `str`，内部业务逻辑统一处理 `str`，在系统出口（磁盘、网络、子进程管道）再按明确字符集 `encode` 为 `bytes`。
- **子进程输出严格按字节捕获再解码**：如本仓库 [`run_utf8_subprocess`](../../tools/_common.py) 所采用的做法，`subprocess.run(..., capture_output=True, text=False)` 捕获原始 `bytes`，再以严格 `decode("utf-8")` 解码并显式记录解码错误，避免 `text=True` 在未设 `PYTHONUTF8=1` 的 Windows 环境下被宿主默认代码页污染。

### 3.4 JSON 兼容性、安全序列化与流式批处理

1. **JSON 契约收紧**：反序列化时结合 `parse_constant` 与 `object_pairs_hook` 拒绝非标准 `NaN`/`Infinity` 与重复键；序列化时显式设置 `allow_nan=False`。
2. **终端与跨编码管道输出选择 `ensure_ascii=True` vs `ensure_ascii=False`**：
   - 写入固定 UTF-8 文件（如 `generated/rules.json`）：优先 `ensure_ascii=False`，中文可读且确定性一致；
   - 输出到编码未知的标准输出 `stdout`（如 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）：使用 `ensure_ascii=True` 生成 RFC 8259 ASCII 安全 JSON，确保在代码页为 GBK 的 Windows 管道和 UTF-8 管道中都可被任意 `json.loads` 无损还原中文和扩展字符。
3. **按格式流式读取**。JSON Lines 可以遍历文件并用 `enumerate(handle, start=1)` 保留物理行号。CSV 用 `newline=""` 打开并交给 `csv.reader`，带引号字段可以跨物理行。错误报告应区分记录序号和已读物理行数。

### 3.5 文件更新与原子替换的适用条件

当需要更新重要本地配置文件、缓存索引或状态快照时，直接 `path.write_text(...)` 存在半写入撕裂风险。标准做法是**同目录临时文件 + 替换**：

1. 在**目标文件所在同一目录**创建唯一临时文件（保证与目标在同一文件系统/挂载点，避免跨卷重命名失败）；
2. 写入完整内容并 `flush()`（对高耐久要求还需 `os.fsync(fd)`）；
3. 关闭临时文件句柄后，调用 `os.replace(tmp_path, target_path)` 完成替换。

**必须客观说明的平台与系统边界**：
- POSIX 上同文件系统 `os.replace`（底层 `rename(2)`）对路径名切换具原子性，但持久落盘仍取决于文件系统和目录 `fsync`；
- **Windows 差异**：如果目标文件正被另一个进程以共享冲突模式打开，`os.replace` 可能抛出 `PermissionError`；此外 Windows 无法像 Linux 那样在文件仍被打开时直接删除或覆盖它，因此必须先关闭所有句柄再替换或删除。

---

## 4. 实战案例：区分文件级解码失败与单条记录无效

下面用补货单导入样板 [`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 与 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) 把四种结果分开看：

- **场景 A（文件级失败 → CLI 退出码 `1`）**：输入文件不存在、无权限或包含非法 UTF-8 字节（如 `b"\xff\xfe\x00\x00not-utf8"`）。`import_replenishment_file` 抛出 `FileNotFoundError` / `UnicodeDecodeError`，CLI 捕获后输出 ASCII 安全错误到 `stderr` 并返回 `1`，不要把损坏文件伪装成“0 条记录成功”。
- **场景 B（单条记录级失败 → CLI 退出码 `3`）**：文件本身是合法 UTF-8，其中第 2/4/5 行存在 `boxes: true` / `"3"` / `0` 或某行包含孤立代理项 `\ud800`、超长整数、畸形 JSON。逐行导入将坏行记录到 `report.errors`（保留精确物理行号与稳定错误码），继续处理第 1/3 行合法记录，最终完整输出 JSON 报告并返回 `3`。
- **场景 C（全部合法或空文件 → CLI 退出码 `0`）**：即使文件名和 SKU 含中文及扩展 Unicode 字符（`中文 补货.jsonl`、`补货-📦-𠀀`），在未设置 `PYTHONUTF8=1` 的 Windows 环境下依然完整运行并无损解析（[`test_cli_exit_codes_unicode_and_error_cases`](../../tests/test_replenishment_importer.py)）。
- **场景 D（同目录临时文件 + `os.replace` 更新）**：[`examples/patterns/resources_and_io.py`](../../examples/patterns/resources_and_io.py) 中的 `write_text_atomic_utf8` 与 `read_utf8_lines_strict` 是显式 UTF-8 无 BOM + LF 写入与同目录原子替换的写法（[PY-FIO-001](../rules/PY-FIO-001.md)、[PY-FIO-002](../rules/PY-FIO-002.md)）。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 仓库文本文件 UTF-8 无 BOM、LF 换行与末尾换行符 | 本仓库 [`tools/_common.py`](../../tools/_common.py) `check_text_hygiene` 自动校验 | 业务代码动态读写外部文件是否遗漏 `encoding="utf-8"` |
| `open()` 缺少显式 `encoding`（[PY-FIO-001](../rules/PY-FIO-001.md)） | Ruff `PLW1514`（在锁定 `0.17.7` 中属 preview 规则，未启用 `preview = true` 时不生效）与 Python `-X warn_default_encoding`（稳定标准能力，可配合 `EncodingWarning` 转错）可辅助发现 | 跨平台文件锁冲突、原子替换是否同文件系统、文件级与记录级错误分层 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-FIO-001](../rules/PY-FIO-001.md) · [PY-FIO-002](../rules/PY-FIO-002.md)
- **相关规则**：[PY-VAL-001](../rules/PY-VAL-001.md)
- [第8章 类型收窄与输入校验](./08-narrowing-and-input-validation.md)：JSON 非标准常量、重复键与孤立代理项边界。
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：`with` 与文件句柄所有权。
- [Python 版本策略与验证范围](../version-policy.md)：Windows 下 3.11/3.14 与 3.15（PEP 686）默认编码差异。

---

## 7. 权威来源

- [csv.csvreader.line_num](https://docs.python.org/3.11/library/csv.html#csv.csvreader.line_num)（官方文档，2026-12-18 核验）

- [Python 3.15 Standard Library — pathlib](https://docs.python.org/3.15/library/pathlib.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 686 — Make UTF-8 mode default](https://peps.python.org/pep-0686/)（`pep`，Final，Python 3.15，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — os.replace](https://docs.python.org/3.15/library/os.html#os.replace)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — json](https://docs.python.org/3.15/library/json.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 所有 `open()`、`Path.read_text()`、`Path.write_text()` 是否都显式指定了 `encoding="utf-8"`（写入规范文本时同时指定 `newline="\n"`）？
2. 读取仓库内配置或模板文件时，是否错误依赖了相对 CWD 路径而非 `__file__` / `importlib.resources`？
3. 接收外部路径参数时，是否防范了 `..` 路径穿越逃逸出受控根目录？
4. 是否存在滥用 `errors="ignore"` 静默丢弃非法字节的解码代码？
5. 在处理大文件或重要落盘文件时，是否分别考虑了流式逐行处理与同目录临时文件 + `os.replace` 策略？

---

## 补充：常用写法与取舍

直接覆盖写配置文件，写到一半进程被杀，原文件也毁了——下次启动读到半截 JSON，服务起不来，还得靠人去备份里捞。稳妥写法是先写同目录临时文件，写完 `os.replace` 原子替换，读者永远看到旧版或新版，没有中间态。要断电不丢，再对文件（以及所在目录）做 fsync。

套用之前想想代价。临时文件必须和目标同目录，跨文件系统 replace 会直接失败；大文件等于双倍磁盘占用，磁盘本来就紧的时候这一下能把自己写满；新文件的权限和属主按当前进程来，原文件精心设的 600 可能变成默认的 644；目标是符号链接时，replace 换掉的是链接本身、不是它指向的文件。追加日志不走这套，超大文件也要先评估。原子替换解决的是「别看到半成品」，不是所有写文件的默认答案。

相关正式规则：[PY-FIO-002](../rules/PY-FIO-002.md)。
