# VS Code 集成指引

> **状态声明**：扩展 ID、配置键与职责分工已于 `2026-12-16` 对照 VS Code Python、Ruff 与 Mypy Type Checker 官方文档核验，且本目录中的 JSON 模板已纳入仓库自动化校验；**本轮未在自动化环境中启动桌面 VS Code GUI 实测**，也不修改用户本机全局 VS Code 设置。

---

## 1. 快速启用（工作区级，不污染全局设置）

将本目录的两个模板复制到下游项目的 `.vscode/` 目录中：

- [`extensions.json`](./extensions.json) → `<project>/.vscode/extensions.json`
- [`settings.json`](./settings.json) → `<project>/.vscode/settings.json`

在 VS Code 中打开项目后，先通过命令面板 **Python: Select Interpreter** 选中由 `uv sync --locked` 生成的项目隔离虚拟环境（如 `.venv`）。

---

## 2. 推荐扩展与职责边界（避免工具打架）

| 扩展 ID | 职责 | 为何如此配置 |
| --- | --- | --- |
| `ms-python.python` | 解释器选择、pytest 测试发现与调试 | 基础 Python 语言环境集成 |
| `ms-python.vscode-pylance` | 跳转定义、重命名、代码补全、签名提示 | `settings.json` 默认设 `python.analysis.typeCheckingMode: "off"`，避免 Pylance 私有诊断与命令行 `mypy --strict` 出现双套口径冲突 |
| `charliermarsh.ruff` | 实时 Lint、保存自动修复安全项、导入排序与统一格式化 | 设 `ruff.importStrategy: "fromEnvironment"`，强制优先调用项目虚拟环境锁定的 Ruff 版本，并设为 `[python]` 唯一默认 Formatter |
| `ms-python.mypy-type-checker` | 实时运行项目配置下的 `mypy` 静态类型检查 | 设 `mypy-type-checker.importStrategy: "fromEnvironment"` 并显式传 `--config-file ${workspaceFolder}/pyproject.toml`，保证与 CI 口径一致 |

> **关于 Pylance 类型检查模式的可选调整**：如果团队明确希望在键入时获得 Pylance 的额外即时提示，可将 `python.analysis.typeCheckingMode` 调为 `"basic"`，但仍须以命令行 `mypy`（`strict = true`）作为唯一合并门禁裁决标准，不要在源码中堆叠互相打架的 `# type: ignore` 与 `# pyright: ignore`。

> **关于自动修复与只读验收的区别**：编辑器中配置保存时执行 `source.fixAll.ruff` 与 `source.organizeImports.ruff` 旨在提升日常编写效率；在本地发布前验收或 CI 中，仍必须运行严格只读命令（`ruff check --no-fix --no-fix-only` 与 `ruff format --check`）。

---

## 3. 建议自检步骤（本机手工验证）

1. 在工作区安装 `.vscode/extensions.json` 推荐的 4 个扩展并选择项目 `.venv` 解释器。
2. 打开 [`fixtures/violations/mutable_default.py`](../../fixtures/violations/mutable_default.py)、[`none_comparison.py`](../../fixtures/violations/none_comparison.py)、[`bare_except.py`](../../fixtures/violations/bare_except.py)，确认 Problems 面板出现 `B006`、`E711`、`E722`。
3. 打开 [`fixtures/violations/wrong_argument.py`](../../fixtures/violations/wrong_argument.py)，确认 mypy 扩展报告 `arg-type`。
4. 在 Testing 侧栏确认 `pytest` 自动发现 `tests/` 下的测试用例且可正常单跑与全跑。
