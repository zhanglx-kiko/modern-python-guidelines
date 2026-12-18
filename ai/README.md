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

## 从任务到条款

1. **常驻指引**。只选上表中适合项目的一份，合并到已有约束，保留项目的实际命令、授权边界和数据保护要求。模板中的未投用条件须由用户逐项确认。先检查目标工具实际加载了哪个文件。
2. **按任务查询**。按目标工具约定的位置复制完整的 [Skill 目录](../skills/modern-python-guidelines/SKILL.md)，由[规则与章节索引](../skills/modern-python-guidelines/references/04-rule-index-and-chapters.md)按 ID 定位主题文件。在文件中搜索完整 ID，阅读正式条款和例外。记录所用手册的提交与本地差异，确保 Skill 和规则来自同一候选。未安装 Skill 时可直接查[手册索引](../handbook/README.md)。
3. **做出判断**。从对应版本的正式规则查原因、正反例、工具盲区和测试。比如[默认参数](../handbook/rules/PY-FUN-001.md)要先区分原地修改与复制，[订单重试](../handbook/rules/PY-NET-001.md)先核对服务端重放协议。无法取得协议时，报告缺证并保留待对账状态。

[复制一份任务书](./tasks.md)开始工作，或用[离线评测题](./evaluation.md)抽查助手是否理解例外。工具配置可按项目从 [configs](../configs/README.md) 选取。依赖同步会写入隔离环境，审核默认只读，执行前核实授权。
