# modern-python-guidelines 仓库维护规则

本文件仅适用于**维护《现代 Python 开发手册（凌霄版）》本仓库本身**（规则正文、样板代码、诊断夹具、验证工具、派生生成与文档站），**不是**提供给下游业务 Python 仓库直接复制的 AI 指引模板（面向下游业务仓库的独立模板位于 [`ai/`](./ai/README.md) 与 [`skills/modern-python-guidelines/`](./skills/modern-python-guidelines/SKILL.md)）。

---

## 1. 修改前必查

1. **检查工作区现状**：
   - 若目录已初始化 Git：先核对仓库根目录、当前分支、已暂存修改、未暂存修改与未跟踪文件；严禁覆盖、回滚或清理他人未提交工作。
   - 若目录尚未初始化 Git：先清点工作区现有文件清单并记录基线摘要（临时目录内），严禁未经授权执行 `git init`、`git add`、`git commit`、`git push`、`git tag` 或修改远端设置。
2. **核对参考边界**：修改规则或工具前先阅读 [CONTRIBUTING.md](./CONTRIBUTING.md)、[handbook/conventions.md](./handbook/conventions.md) 与 [handbook/version-policy.md](./handbook/version-policy.md)。
3. **核对工具与解释器环境**：确认使用的是受控隔离虚拟环境中的 Python 解释器及锁定的工具版本（Ruff、mypy、pytest），并核验解释器实现、补丁版本与 `releaselevel == "final"`。

---

## 2. 规范事实源与规则 ID 管理

- **两层体系与唯一事实源（SSOT）**：24 章工程正文位于 `handbook/chapters/*.md`；所有正式规范条款、元数据、工具诊断映射、示例/测试映射与英文摘要均唯一维护在 `handbook/rules/*.md`（基础体例与版本政策在 `handbook/conventions.md` 与 `handbook/version-policy.md`）。章节正文通过相对链接引用正式规则，不在两处重复维护正式条款；诊断验收器直接消费同一份规则元数据，严禁在工具源码中重复维护第二套业务规则映射。
- **规则 ID 规则**：采用 `PY-{主题英文大写缩写}-{三位数字}`（如 `PY-FUN-001`），文件名必须与规则 ID 一致。规则 ID 长期稳定，不绑定章节序号或检查器编号；严禁重复定义、修改已有 ID 或回收已废弃 ID。
- **权威来源核实**：
  - Python 语义以对应版本的语言参考和标准库文档为准，并核实具体页面锚点；
  - 静态类型体系以 Python Typing Specification 为准；
  - 引用 PEP 前必须核对其状态、对应版本和替代关系；
  - Google Python Style Guide 仅标注为企业参考，凌霄版工程约定必须显式标为 `lingxiao-decision` 并采用受控仓内引用，不冒充官方标准文档；
  - 所有来源须记录有效日历核验日期，禁止复制第三方手册大段原文或将未经核实内容写成既定事实。
- **正反例同步要求**：规则文档 `## 违规反例` 与 `## 合规正例` 中仅允许使用反引号 ```` ```python ```` 代码围栏（禁止无语言标签、`py` 别名、波浪号围栏或其他未授权标签），且每个代码块必须显式标记 `<!-- sync-code: path#symbol -->`（与真实可执行源码及元数据严格一致）或 `<!-- illustrative-snippet: 原因 -->`（仅允许非完整说明片段，禁止包含任何完整函数、异步函数或类定义），严禁残留未标记的脱离同步代码块。

---

## 3. 派生文件同步关系

**严禁手工直接修改 `generated/rules.json`、`generated/rules.en.md` 或 `skills/modern-python-guidelines/references/*.md`。** 发生以下变更后必须重新生成并校验：

| 修改范围 | 必须执行的同步与验证步骤 |
| --- | --- |
| `handbook/rules/*.md` 或规则引用的正反例源码、测试符号 | 1. 运行 `python -m tools.generate` 重新生成 `generated/rules.json`、`generated/rules.en.md` 与 `skills/modern-python-guidelines/references/*.md` 以及根中英文 README 和 `handbook/README.md` 的 `derived` 标记表格；<br>2. 运行 `python -m tools.generate --check` 确认零漂移；<br>3. 运行 `python -m tools.verify` 完成全项复验。 |
| `examples/`、`fixtures/`、`tools/`、`tests/`、`configs/`、`ai/`、`skills/` | 运行 `python -m tools.verify`，在启动任何 Ruff/mypy/pytest 子进程前先完成统一配置白名单、外部环境变量（`RUFF_OUTPUT_FILE`、`RUFF_OUTPUT_FORMAT`、`RUFF_CACHE_DIR`、`MYPY_CACHE_DIR`、`PYTEST_ADDOPTS`、`PYTEST_PLUGINS`）与 `extra_pytest_args` 只读预检（禁止 `junit_xml`、`*_report`、`output-file`、`--junitxml`、子目录 `ruff.toml`/同名 `pyproject.toml` 及 `[[tool.mypy.overrides]]`），再依次核对严格只读 Ruff（`--no-fix --no-fix-only --config pyproject.toml`）、Ruff Formatter、mypy 配置/stderr/扫描覆盖、全量 `fixtures/` 精确 AST 跨度与直接调用归属诊断验收、带三阶段/完整 `nodeid` 唯一性与 AST 发现证明的 pytest 与补货单 CLI 输出。 |
| `site/`（独立 VitePress 静态文档站） | 文档站依赖独立维护在 `site/package.json` 与 `site/package-lock.json`（不污染根 Python 依赖），构建页面由 `site/scripts/prepare-docs.mjs` 直接从 `handbook/` 与 `generated/` 派生至忽略目录；改动后执行 `npm --prefix site run docs:build` 验证本地静态构建与搜索索引，再执行 `python -m tools.check_site` 复核渲染结果，严禁未经授权部署远端站点。 |
| `pyproject.toml`（依赖或检查器配置） | 先经授权核对或更新 `uv.lock`；再执行 `uv lock --check`、`uv sync --locked` 与 `python -m tools.verify`。不得在验收过程中静默改写锁文件。 |
| `README.md`、`README_EN.md`、`handbook/*.md`、`handbook/chapters/*.md`、`LICENSE`、`.github/workflows/verify.yml` | 确保 24 章目录导航、全部正式规则索引、中英文结构化契约（全部正式规则、版本范围、工具版本、Apache-2.0 许可、CLI 退出码与 `mixed.jsonl` 预期结果）及入口职责描述一致，并运行 `python -m tools.verify` 校验编码、换行、本地链接锚点与契约一致性。 |

---

## 4. 实际验证命令与职责分离

在仓库根目录执行完整复现验收分为两层：

1. **外层环境与锁文件复现（由 `uv` 负责）**：
   ```bash
   uv lock --check --python <target-version>
   uv sync --locked --python <target-version>
   ```
2. **内层规范、静态检查与行为验收（由目标虚拟环境的 `python` 负责）**：
   ```bash
   <venv-python> -m tools.verify --expected-python <target-version>
   ```

禁止把缺少外层 `uv lock --check` 的单次执行冒充为完整的干净环境锁文件复现。

---

## 5. 硬性禁令

1. **禁止手改派生文件**：`generated/` 与 `skills/modern-python-guidelines/references/` 下的内容只能由 `python -m tools.generate` 生成；三个 README 的 `derived` 标记表格数据行同样由该命令生成；站点页面只能由 `site/scripts/prepare-docs.mjs` 从 `handbook/` 与 `generated/` 派生。
2. **禁止伪造验证与工具覆盖状态**：
   - 禁止在 `generated/rules.json` 等版本化文件中无证据地写死 `verified=true`；
   - 禁止宣称 Ruff 或 mypy 能完整覆盖 `PY-VAL-001` 等业务契约，或宣称单一 `no-untyped-def` 探针能证明 mypy `strict` 全部检查项生效；
   - 禁止在诊断验收命令中临时追加 `--select B006` 或 `--strict` 替代 `pyproject.toml` 原始配置；
   - 禁止通过全局 `ignore`、滥用 `Any` / `cast` / 无范围 `# type: ignore`、削弱断言、`--collect-only` 假通过、跳过测试或改写退出码制造“全绿”；
   - 未实测的 Python 版本（如本轮的 `3.12`、`3.13`）严禁写成已验证通过。
3. **开源许可证与发布权限**：
   - 本仓库已正式采用 **Apache License 2.0**（根目录 [LICENSE](./LICENSE) 与 `pyproject.toml` `license = "Apache-2.0"`），**未经用户明确授权不得变更许可证或改写许可证正文**；
   - 手册版本以 [HANDBOOK_VERSION](./HANDBOOK_VERSION) 为准。定版、启用 [Pages 手动工作流](./.github/workflows/pages.yml)、`git init` / `add` / `commit` / `push` / `tag`、创建 GitHub Release 草稿、上传资产、公开发布、修改远端配置与部署均须分别取得明确授权。
4. **环境隔离、编码与临时资源约束**：
   - 禁止向系统公共 Python 的 `site-packages` 安装依赖或修改系统 `PATH` / 注册表；
   - 隔离虚拟环境、工具缓存与临时报告统一放在受 `.gitignore` 忽略的 `target/` 或系统临时目录中；
   - 内部子进程不得假设宿主已设置 `PYTHONUTF8=1` / `PYTHONIOENCODING=utf-8`，也不得使用 `errors="ignore"` 掩盖解码或输出错误；拒绝日志不得回显完整环境变量值、路径末段文件名或任意不可信选项值；
   - 所有破坏性故障注入测试必须在独立临时目录或隔离副本中执行，严禁修改正式工作区文件后再尝试恢复；
   - 本轮新增的临时文件与临时脚本在结束前须核对归属并清理，同时完整保留正式项目成果和用户明确授权持久化的工具目录。
5. **文本编码规范**：所有文本文件使用 UTF-8 无 BOM；除 `.bat` / `.cmd` 外统一使用 LF 换行并保留文件末尾换行符，遵守 `.gitattributes` 与 `.editorconfig`。

以下约束用于维护本仓库。下游项目的状态须单独确认。手册的公开版本、工具链支持范围、规则编号和必要的正反例继续遵循本仓库的维护约定。

## 未投用项目只维护当前基线

1. **仅当用户明确确认项目尚未正式投用、原有数据可舍弃且无需支持旧版本时启用。** 三项缺一不可。写入本规则不代表已确认。未启用时遵守现有数据保护、升级和对外支持承诺。
2. 启用后只维护当前需求、契约、模型、配置与初始化基线。允许破坏性调整，直接改定义和种子，一次更新所有受控调用方。删除旧入口、接口、字段、别名、配置、协议、格式解析，以及仅为旧版保留的版本探测、兼容分支、双读双写、桥接、回退和运行时补结构。
3. 删除跨版本升级、迁移、回填、补录、接管、转换、旧数据校正和恢复旧结构的脚本、命令、参数、依赖及入口。只维护当前初始化、核验与同版本故障恢复流程。
4. 同步清理前后端、数据库、SDK、生成代码、测试、夹具、模拟数据、示例、配置模板、部署编排、CI、质量检查、打包清单与交付物。删除仅用于旧版的样本和专项验收。不得借改名、注释、空实现、废弃标记、开关或归档保留旧实现。
5. 正式文档只写现行设计、契约、操作与验收。删除旧架构、迁移路线、版本对照、旧版兼容矩阵、旧命令与旧格式说明，修正目录、链接和引用。无需另写不兼容声明或删除清单，后续任务书不得要求恢复这些内容。
6. 按用途区分。保留当前业务所需的历史数据、审计、操作记录、幂等、权限、事务、密钥轮换、重试、补偿与故障恢复。不得削弱现行功能、安全边界或测试断言。
7. 核对源码、调用链和实际交付物。按影响验证干净首装、当前种子、同版本中断恢复、重复执行保护、非法输入拒绝与真实业务终态。无需验旧版升级或旧数据导入。
8. 清库、删卷、删除外部资料或改写 Git 历史须另获明确授权。实际重建前另核授权、目标、归属、使用方及影响。遇到真实数据、共享资源或归属不清时停止对应操作。通用安装器不得默认清空已有数据。
9. 正式投用、出现须保留的数据或新增外部支持承诺时，先重新确认支持范围和数据保护策略。确认前不得继续按可舍弃数据处理，也不得自行引入历史兼容。

## 开发、审核与验收

1. **先固定验收口径。** 核对目标、支持范围、排除项、授权、基线与候选修订、上次有效结论、各阶段必过条件和结束条件。变更范围须说明依据、影响和重验部分。审核请求默认只读，明确授权的修复与独立复核分开报告。
2. 从需求和现行契约提炼始终应成立的业务规则。明确权威数据、决策归属、合法状态转换、事务边界与失败恢复责任，设计能推翻实现的反例和正常对照。
3. 从真实入口按风险覆盖正常、非法输入、权限不足、重复、并发、乱序、超时、中断、部分成功和恢复。涉及真实组件行为时用隔离的真实依赖，证明故障或竞争确实发生。
4. 独立写出预期，核对业务终态和副作用，必要时直查持久数据、文件、外部回执和审计。禁止用被测代码生成预期，或仅凭返回成功、日志、队列为空、构建通过或测试数量判定正确。
5. 初审一次集中反馈，按根因给稳定编号。分清实测缺陷、静态可证明缺陷、强制规范偏差、模型或测试偏差、存量债务、未验证项、环境缺项和建议。逐项列依据、触发、实际与预期、影响、证据位置、修复目标和可执行的关闭条件。推测不作缺陷，无发现直说。
6. 修复前保留失败用例，修复后复验原反例、对照和受影响链路。同根因连续两次回交仍失败，停止重复发整单，核对判据和两次差异，给出最小复现，检查状态归属、重复裁决和边界设计。连续漏检分支时集中核对影响结果的状态组合。禁止堆补丁、按行数机械拆分或降低门禁。
7. **通过即关闭。** 默认一次完整初审、修订后一次定向复审。复审只查未结项、实际差异、受影响依赖和必要回归。仅相关实现或条件变化、证据失效或有具体新反例才重开，写明原结论、触发证据、范围和关闭判据。重大新风险单列评估。无关存量问题和建议不阻断本轮，轮数不能代替验收。
8. 分开判定开发验证、测试部署、环境验收与正式发布。部署后才能取得的证据转入对应验收，不能前置为测试部署条件。缺工具、环境、数据或脚本时在授权范围内主动补齐并复测。禁止降载、放宽断言、跳过检查或替换候选制造通过。
9. 仅已证实且影响目标的缺陷或当前必需条件未满足才阻断相应步骤。写清范围、恢复条件和下一步，继续独立工作。只缺证据时只列补证要求。规则不授予部署、付费、对外发送或删除数据的权限。
10. 结论绑定实际候选、产物和环境，区分独立实测、他人记录和静态判断。分别报告通过、失败、未执行、不适用及剩余风险。交接保留已关闭项、受限动作和后续验收触发条件。必要证据不全不得宣称完成。无新材料时沿用原决定，满足约定条件即结案。
