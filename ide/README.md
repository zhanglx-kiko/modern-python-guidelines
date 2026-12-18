# IDE 集成配置与使用指引（`ide/`）

本目录提供面向 **PyCharm** 与 **Visual Studio Code** 的现代 Python 开发环境集成指南与配置模板，使开发者在编辑器内获得与命令行 CI 一致的 Ruff（Linter + Formatter）、mypy 与 pytest 反馈，避免“IDE 报错与命令行门禁口径打架”。

---

## 验证状态与边界声明（诚实标注）

| 验证维度 | 当前状态 | 说明 |
| --- | --- | --- |
| **官方文档核验** | 已核验（`2026-12-16`） | 核对 Ruff 官方编辑器集成文档、JetBrains PyCharm LSP/uv 文档、VS Code Python / Ruff / Mypy 官方扩展文档 |
| **JSON 配置文件结构校验** | 已自动化校验 | `ide/vscode/extensions.json` 与 `ide/vscode/settings.json` 由 [`tests/test_stage3_companions.py`](../tests/test_stage3_companions.py) 校验有效 JSON 语法、扩展 ID 与无本机硬编码路径 |
| **命令行工具链对齐验证** | 已实机验证 | 模板中指向的 `ruff`、`mypy`、`pytest` 命令及参数已在隔离环境通过实机执行 |
| **PyCharm / VS Code 桌面 GUI 交互实测** | **未实机测试** | 本轮自动化环境不操控本机桌面 IDE GUI，也不修改用户真实 IDE 全局配置；请项目负责人按下方手工验收清单在本机 IDE 中实际打开验证 |

---

## 目录导航

- **[PyCharm 集成指引](./pycharm/README.md)**：分别按 PyCharm `2025.3` 和 `2026.3` 文档说明项目解释器、Ruff 检查、格式化、导入和保存选项，附 mypy 与 pytest 命令行复核步骤（2026-12-17 核验）。
- **[VS Code 集成指引](./vscode/README.md)**：配合 [`extensions.json`](./vscode/extensions.json) 与 [`settings.json`](./vscode/settings.json) 模板，明确 Ruff、mypy 与 Pylance 职责分工，防止类型检查与格式化器重复冲突。

---

## 桌面 IDE 手工验收清单（供开发者本机执行）

1. 按[配置指南](../configs/README.md)创建虚拟环境。下列夹具和测试路径适用于本仓库副本。
2. 将对应模板应用到工作区（如复制 `ide/vscode/*.json` 到工作区 `.vscode/`；**不要修改无关项目的全局设置**）。
3. 打开以下本仓库既有夹具文件确认即时诊断命中：
   - [`fixtures/violations/mutable_default.py`](../fixtures/violations/mutable_default.py)：编辑器应即时标出 Ruff `B006`；
   - [`fixtures/violations/none_comparison.py`](../fixtures/violations/none_comparison.py)：编辑器应即时标出 Ruff `E711`；
   - [`fixtures/violations/bare_except.py`](../fixtures/violations/bare_except.py)：编辑器应即时标出 Ruff `E722`；
   - [`fixtures/violations/wrong_argument.py`](../fixtures/violations/wrong_argument.py)：运行项目 mypy 应标出 `arg-type`。
4. 在一份合规 Python 文件上执行“保存格式化”，确认编辑器未引入额外格式抖动，且命令行 `ruff format --check` 保持退出码 `0`。
5. 在 IDE 测试面板运行 `tests/test_replenishment_importer.py`，确认能正确发现并执行全部参数化用例。
