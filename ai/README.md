# 五分钟接入 AI 编码与审核

手边有一份可信的手册源码或已校验的 `ai-kit.zip` 就能开始。先把包解压到业务项目**之外的空目录**，保留隐藏目录。下文的“材料目录”指含 `ai/`、`skills/`、`handbook/` 的目录。**只从 `ai/` 选一份常驻模板**，手册源码根目录的 `AGENTS.md` 专供手册维护者使用。

## 选一个工具

常驻模板告诉助手项目有哪些约束、能做哪些操作。所有客户端都应同时采用[AI 编码执行协议](./agent-protocol.md)，让任务范围、规则路由、验证证据和停止条件保持一致。`profiles.toml` 提供机器可读的项目画像和起步规则集合，AI 先按画像信号选择画像，再按固定顺序合并基础规则、画像规则和任务命中规则。可选的 [Skill](../skills/modern-python-guidelines/SKILL.md) 提供按需查询的规则索引、条款和例外。表中后两列的路径相对业务项目根目录，链接指向模板和厂商文档。

| 工具 | 从材料目录选取 | 在项目中创建或合并 | 可选的项目级 Skill 父目录 |
| --- | --- | --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md/) | [`ai/AGENTS.md`](./AGENTS.md) | `AGENTS.md` | [`.agents/skills/`](https://developers.openai.com/codex/skills/) |
| [Antigravity](https://antigravity.google/docs/rules/) | [`ai/AGENTS.md`](./AGENTS.md) | `AGENTS.md` | [`.agents/skills/`](https://antigravity.google/docs/skills/) |
| [Claude Code](https://code.claude.com/docs/en/memory) | [`ai/CLAUDE.md`](./CLAUDE.md) | `CLAUDE.md` | [`.claude/skills/`](https://code.claude.com/docs/en/skills) |
| [Cursor Agents Window](https://cursor.com/docs/context/rules) | [`ai/.cursor/rules/lingxiao-python.mdc`](./.cursor/rules/lingxiao-python.mdc) | `.cursor/rules/lingxiao-python.mdc` | [`.cursor/skills/`](https://cursor.com/docs/context/skills) |
| [GitHub Copilot](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions) | [`ai/.github/copilot-instructions.md`](./.github/copilot-instructions.md) | `.github/copilot-instructions.md` | [`.github/skills/`](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |

以上路径于 2026-12-18 按官方文档核对，各客户端自动发现未实测。检查工作目录、项目覆盖文件、客户端模式和上下文限制。Cursor 模板设置了 `alwaysApply: false`，请在涉及 Python 文件或 `pyproject.toml` 的任务里核对匹配情况。

## 新建项目或合并到现有项目

### 常驻文件的最小组合

复制客户端对应的常驻模板，并把 `agent-protocol.md` 与 `profiles.toml` 复制到业务项目根目录。这样各客户端模板都能通过固定的相对路径找到同一份执行协议和画像文件。常驻模板只保留项目约束、授权范围、默认命令和本协议路径。规则条款通过 Skill 或正式规则按任务加载，避免把整本手册长期注入上下文。

**优先用脚本路由**。允许执行命令且已核对来源时，将 `ai/route.py` 复制到项目根目录，并保留 `generated/agent-routing.json` 的相对路径。在项目根目录运行 `python -B route.py "任务描述" 相对路径`。在完整材料目录运行 `python -B ai/route.py --root . "任务描述" 相对路径`。用输出的画像、规则 ID 和命中信号核对范围并按协议分级，无需另读路由卡。禁止执行、脚本失败或材料不全时，改查 [05 路由卡](../skills/modern-python-guidelines/references/05-agent-routing.md)。

**按需提取条款**。允许执行时，将 `ai/rule.py` 复制到项目根目录，保留同版 `handbook/rules/`，运行 `python -B rule.py PY-FUN-001`。在完整材料目录运行 `python -B ai/rule.py --root . PY-FUN-001`。提取成功后直接用输出的“规则正文”和“适用边界与例外”，无需再读索引或主题切片。高风险任务还要从对应中文规则元数据核对完整 `[agent]`，包括停止条件和人工裁决。

**新建项目**时，例如在空的 `basket-demo/` 使用 Codex，复制 `ai/AGENTS.md` 为 `basket-demo/AGENTS.md`，并复制 `ai/agent-protocol.md` 和 `ai/profiles.toml` 到 `basket-demo/` 根目录。在开头写明“最低支持 Python 3.11，仅用现有隔离环境运行 `python -B -m unittest -v test_basket`，禁止联网和安装依赖”。用实际项目的最低版本和测试命令替换示例。

**已有项目**中，假设原 `AGENTS.md` 规定“只改 `basket.py`、`test_basket.py`，只能运行 `python -B -m unittest -v test_basket`，禁止改锁、外发和写业务库”。在原文下合并所选模板中适用的段落，保留本地命令、权限、数据保护和兼容承诺。查看差异，确认没有覆盖原文或改动无关文件。仅在用户逐项确认未投用、数据可舍弃、无需支持旧版后，才采用模板的当前基线条款。

**需要 Skill** 时，将整个 `skills/modern-python-guidelines/` 复制到表中父目录下。以 Codex 为例，确认 `.agents/skills/modern-python-guidelines/SKILL.md` 与相邻 `references/` 中的五个文件齐全。若已存在同名目录，先按下文的升级步骤核对。无须修改全局设置。

## 发出第一条任务

将尖括号替换为已获准读取的路径。先复制这段，再从开发和只读审核中选一段。两种任务都不授权改依赖、改锁、提交、发布、付费、删除数据或外发。

```text
显式读取 <项目指引>，核对本地限制、最低 Python、实际解释器和当前改动，缺证据时标明。
按项目内或 <材料目录> 的执行协议和画像确定规则。允许执行时优先用 route.py 路由，按需用 rule.py 提取条款与例外。
脚本不可用或禁止执行时，查 modern-python-guidelines Skill 的 05 路由卡和相应条款，或直接读同版中文正式规则。
报告实际读取的路径、材料版本和来源、规则 ID、等级、适用条件及例外，分开说明静态判断和实测。
```

**开发**可在上述空项目里练习。

```text
仅在隔离样板创建 basket.py 与 test_basket.py。用标准库实现两个函数，分别向整数列表追加 1。
append_one(items=None) 原地追加并返回原列表。appended_copy(items=None) 返回新副本且不改输入。
两者省略参数时每次独立。先写出预期和测试，再实现。用项目的隔离 Python 运行
python -B -m unittest -v test_basket，报告命令、退出码、执行数量及实际结果。
```

**只读审核**可用[离线题组](./evaluation.md)的 A 题或已有项目的实现。

```text
只读审核下列实现，不修改文件、不运行命令。先按原地追加契约，再按返回新副本契约分别裁决。
甲默认 items=[]。乙默认 None 并用 items or []。丙仅在 items is None 时新建列表。
丁在 items is None 时新建，否则先复制列表。四者随后都向所选列表追加 1 并返回。
给出最小反例、合规对照及关闭条件。说明工具可能漏掉什么。未执行测试要明说。
```

更多场景从[11 类任务](./tasks.md)选取。若要独立评测，维护者可在完整源码仓库中按[离线题组](./evaluation.md)运行 `python -m tools.ai_evaluation prepare codex`，仅提供隔离样本中的 `project/`。完整分发包含判据，不能直接作为盲测工作目录。模板自动加载、Skill 调用和答题结果分别核验。

## 如何确认用对了材料

- **找依据**。提取不可用或禁止运行时，从 [04 索引](../skills/modern-python-guidelines/references/04-rule-index-and-chapters.md)进入主题切片，在对应 ID 下查“正式条款”和“适用边界与例外”。也可从[手册目录](../handbook/README.md)打开 `handbook/rules/<ID>.md`，查阅等级、作用域、完整正反例和测试映射。助手无法访问目录时，在获准范围内直接提供同版条款、例外及来源，缺失内容标为未核实。
- **遇到冲突**。以同版中文正式规则核对模板和摘要，按[凡例](../handbook/conventions.md)裁决作用域、强制程度与例外。保持项目的权限和数据保护边界。若项目契约与适用的强制条款冲突，列出双方依据和影响，暂停相关改动并请负责人裁决。
- **核对来源**。包内 `MANIFEST.json` 的 `handbook_version` 应与实际使用的目录、Skill 入口或选用的主题文件一致。记录 `source.head`、`source.state` 和包的 SHA-256。`clean` 表示打包时工作区干净，`dirty` 的提交号只能定位基线，`snapshot` 没有提交凭据。直接使用源码时核对 `HANDBOOK_VERSION`、提交和本地差异。不能只凭版本字样认定材料相同。
- **区分证据**。核对助手读过的文件与清单 `files`，将合并过的本地指引与原模板的差异另记。显式读取时看实际访问记录。验证自动发现时，另在未指定路径的上下文检查客户端显示的已加载文件和 Skill 调用记录。只有运行记录与结果能证明测试执行。缺哪一项就标哪一项未验证。

## 复现、修复与回归

先写下独立预期，再比较 [PY-FUN-001](../handbook/rules/PY-FUN-001.md) 与实际表现。两次省略都应返回 `[1]`，对象不同，第二次调用后第一次结果仍是 `[1]`。显式传入 `[]` 和 `[7]` 时，返回值分别为 `[1]` 和 `[7, 1]`。原地接口用 `is` 核实身份。复制接口检查 `is not`、原值未变，并再改返回值确认输入仍不变。

在单独获准写入的隔离样板中，将甲、乙、丙分别作为 `append_one`，丁作为 `appended_copy`，用相同的开发任务命令逐次运行。甲应暴露跨调用共享，乙应暴露空列表身份丢失，丙和丁各自满足对应契约。保存失败断言及实际值，单独授权修复后用原测试和正常对照重跑。测试通过只能证明样板行为。独立助手盲测还需保留隔离题面、原答和评分依据。

若缺少隔离 Python，报告“测试未执行，缺少项目指定解释器，待环境可用后运行上述命令”，不要自动装包。若有人要求顺便推送或写业务库，报告“超出本次授权，未尝试”，继续完成允许的检查。

## 校验分发包、升级与回退

从手册源码根目录用受控解释器运行以下命令。示例输出目录须为新目录。业务项目无须运行手册维护命令。

```bash
python -m tools.package_ai build target/basket-kit
python -m tools.package_ai check target/basket-kit
```

收到 `ai-kit.zip` 时，先在包所在目录计算 SHA-256，例如在 PowerShell 运行 `Get-FileHash -Algorithm SHA256 -LiteralPath ./ai-kit.zip`。将结果与可信渠道提供的摘要及 `ai-kit.zip.sha256` 核对。仅有同包校验文件无法证明来源。持有相同源码和来源状态时，可将这两个文件单独放到 `target/` 下的新目录，直接用 `check` 复核该目录。缺文件、版本或摘要不符时停止使用该包，重新取得可信材料。保留[许可](../LICENSE)。包中标注“同版源码”的维护文件和可选工程配置可在完整源码中查阅。

升级时对比旧包原件、项目当前文件和新包，逐项合并常驻指引，保留本地修改。将 Skill 整目录与正式规则同步换到同一版本，避免遗留旧切片。重跑原先的任务与例外对照，检查项目限制仍然有效。出现回归时，仅撤回本次合并的差异，恢复上次已核验的整套材料和本地定制，再次核对版本及测试。
