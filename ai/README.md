# 下游业务 Python 仓库 AI 协同指引模板（`ai/`）

本目录提供面向**下游业务 Python 仓库、公共库与团队工程**的 AI Coding Agent 协同指引模板，帮助你把《现代 Python 开发手册（凌霄版）》的关键红线落地到日常 AI 辅助研发流程中。

> **职责隔离声明**：
> - 本规范仓库根目录的 [`AGENTS.md`](../AGENTS.md) **仅用于维护《现代 Python 开发手册（凌霄版）》仓库本身**（包含 `tools.generate`、`tools.verify` 等本仓内部维护命令）；
> - 本目录（`ai/`）下的文件是**供下游 Python 业务仓库直接复制并按需裁剪的模板**，不包含任何手册仓库内部命令或个人本机路径。

---

## 模板清单与目标工具

| 模板文件 | 适用 AI 工具 / 平台 | 复制到下游仓库的目标路径 |
| --- | --- | --- |
| [`AGENTS.md`](./AGENTS.md) | Codex、Antigravity 及通用支持 `AGENTS.md` 的 Agent | `<your-repo>/AGENTS.md` |
| [`CLAUDE.md`](./CLAUDE.md) | Claude Code | `<your-repo>/CLAUDE.md` |
| [`.cursor/rules/lingxiao-python.mdc`](./.cursor/rules/lingxiao-python.mdc) | Cursor | `<your-repo>/.cursor/rules/lingxiao-python.mdc` |
| [`.github/copilot-instructions.md`](./.github/copilot-instructions.md) | GitHub Copilot | `<your-repo>/.github/copilot-instructions.md` |

---

## 与 Agent Skill 的推荐配合方式

- **`ai/` 模板（常驻轻量护栏）**：保持极简与高信噪比，只写当前仓库的 Python 版本基线、硬性工程红线、验证命令与授权边界，避免把整本手册粘贴进常驻系统上下文。
- **[`skills/modern-python-guidelines/`](../skills/modern-python-guidelines/SKILL.md)（按需深挖知识包）**：当需要查阅正式规则的完整判定边界、工具盲区或 24 章决策细节时按需加载，由 `handbook/rules/*.md` 与 `handbook/chapters/*.md` 自动生成参考切片。
- **[`configs/`](../configs/README.md)（可执行工具门禁）**：与下游项目的 `pyproject.toml`（Ruff + mypy + pytest）配合使用，将 AI 生成结果落入确定性只读门禁验收。
