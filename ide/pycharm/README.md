# PyCharm 集成指引

本页于 2026-12-17 核对 JetBrains 2025.3 发布说明和 2026.3 帮助。桌面 GUI 未实机验证。仅在目标项目操作，菜单名称或版本不同时用项目命令行复核，无需修改全局设置。

## 1. 选择项目解释器

在根目录按[下游配置指南](../../configs/README.md)同步环境。已锁定的项目执行 `uv lock --check` 和 `uv sync --locked`。在解释器选择器添加已有本地环境，指向该项目虚拟环境的 Python。核对 IDE 中 `sys.executable` 和 `uv run python -c "import sys; print(sys.executable)"` 的实际路径、补丁版本与项目要求。

## 2. 区分 Ruff 检查、格式化和导入整理

- [PyCharm 2025.3 发布说明](https://www.jetbrains.com/pycharm/whatsnew/2025-3/)列出的入口是 **Settings → Python → Tools**。此版本在已有原生 Ruff 检查基础上增加格式化支持。检查和格式化可分别启用。
- [PyCharm 2026.3 帮助](https://www.jetbrains.com/help/pycharm/lsp-tools.html#ruff)列出的入口是 **Settings → Python → Tools → External Tools**。找到 Ruff，选择项目环境内的可执行文件，核对 `uv run ruff --version` 与锁定版本。
- **Inspections** 显示诊断，**Formatting** 决定格式化操作是否交给 Ruff。**Sort imports when formatting** 与 **Import optimizer** 分别影响格式化时整理导入和单独优化导入。只指定一个导入整理工具。
- **Run code fixes on save** 会修改文件。它与保存时格式化是不同操作。首次接入先关闭自动修复，在副本中分别执行各操作并查看差异。

## 3. 命令行复核与手工验收

1. 在 IDE 项目终端执行 `uv run ruff check --no-fix --no-fix-only .` 和 `uv run ruff format --check .`。在仓库副本中打开 [B006](../../fixtures/violations/mutable_default.py)、[E711](../../fixtures/violations/none_comparison.py)、[E722](../../fixtures/violations/bare_except.py) 夹具，按需对单个夹具运行只读检查并对照编辑器诊断。夹具故意违规，不能以全仓扫描替代手册自带的验收命令。
2. 对照项目布局执行 `uv run mypy app tests` 或 `uv run mypy src tests`。在手册副本中对 [错误实参](../../fixtures/violations/wrong_argument.py) 单文件执行 mypy，核对 `arg-type`。PyCharm 内置推断用于编辑辅助。
3. 用项目解释器选择 pytest 运行配置，与终端 `uv run pytest` 比对实际收集和执行的用例。在手册副本中可选用[补货单测试](../../tests/test_replenishment_importer.py)。
4. 仅在临时副本中分别触发格式化、整理导入和保存，检查文件差异、UTF-8 无 BOM 和项目 `.editorconfig` 要求的换行。重新执行只读检查，确认保存不会反复改写同一文件。
