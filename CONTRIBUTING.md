# 参与贡献与规范维护指南

欢迎通过 Issue 或 Pull Request 参与《现代 Python 开发手册（凌霄版）》的建设与维护。修改本仓库前请同时阅读 [仓库维护规则](./AGENTS.md) 与 [凡例与约束等级](./handbook/conventions.md)。

---

## 1. 章节与规则生命周期工作流（两层体系、新增、修改与废弃）

本项目维护一本完整 Python 工程手册。补充日常写法、设计取舍、版本差异、案例和验证方法时，先在 `handbook/chapters/*.md` 的相应章节说明读者要解决的问题、方案如何选择、怎样核对结果。即使一个主题只有实践建议，也可以独立完善正文。

正式规则以 `handbook/rules/*.md` 为永久规则 ID、约束等级、版本作用域、诊断映射、同步正反例源码、行为测试及英文摘要的唯一事实源。章节通过相对链接引用正式规则，不重复维护条款。尚未转化为正式规则的章节建议不得提前分配占位永久规则 ID，也不得宣称已具备自动化覆盖。

### 1.1 提出问题与核验来源

在新增或修改规则前，必须先明确真实工程问题并完成权威资料核验：

- 语言行为与对象模型：核验目标版本的 Python Language Reference 与 Standard Library 文档（并确认文档页面与锚点真实存在）；
- 静态类型语义：优先核验 Python Typing Specification，引用 PEP 前检查其状态（Active / Final / Superseded）及对应版本；
- 静态检查与测试工具：核验 `uv`、Ruff、mypy、pytest 的官方文档或锁定版本源码，确认其真实诊断代码、适用边界与自动修复安全性；
- 凌霄版工程约定：明确标记为 `lingxiao-decision` 并指向仓内受控规范/样板引用，不得将团队业务契约包装为 Python 官方标准；
- 记录真实核验日期（有效日历日期 `YYYY-MM-DD`），禁止复制第三方手册大段原文或照搬示例。

### 1.2 规则 ID 分配

- 规则 ID 统一采用 `PY-{主题英文大写缩写}-{三位数字}`（如 `PY-FUN-001`、`PY-TYP-001`、`PY-VAL-001`）。
- 每条规则对应独立的 `handbook/rules/<RULE-ID>.md` 文件，文件名与元数据中的 `id`、文档 H1 标题保持严格一致。
- 规则 ID 长期稳定，不随章节重排或检查器改名而变化。
- **废弃规则**：不再适用的规则应标记废弃说明并指向替代规则，**严禁删除历史记录后把旧 ID 重新分配给新规则**。

### 1.3 约束等级与例外判断

- 按 [handbook/conventions.md](./handbook/conventions.md) 审慎选择 `【强制】`、`【推荐】` 或 `【参考】`，不要因为某条规则恰好有 Ruff/mypy 检查项就自动标为 `【强制】`，也不要因为工具无法自动检测就降级核心红线。
- 每条规则正文必须写明**适用边界与例外**，说明在何种明确前提下允许偏离及相应的评审或测试替代措施。

---

## 2. 正反例、测试与工具映射要求

1. **真实可执行源码与正文强制同步**：
   - 合规正例必须位于 `examples/`，反例必须位于 `fixtures/violations/` 或 `fixtures/counterexamples/`，行为测试必须位于 `tests/test_*.py` 且可由 `pytest` 真实收集并执行。
   - 规则正文 `## 违规反例` 与 `## 合规正例` 仅允许使用反引号 ```` ```python ```` 围栏（禁止 `py` 别名、空语言标签或波浪号围栏），且每个代码块必须显式标注 `<!-- sync-code: path#symbol -->`（与元数据严格交叉校验且逐行匹配源码）或 `<!-- illustrative-snippet: 原因 -->`（仅用于非完整说明片段，禁止包含任何完整函数、异步函数或类定义）。
2. **唯一诊断事实源**：
   - `handbook/rules/*.md` 中的 `[[automation.tools]]` 是业务规则诊断映射的唯一事实源，必须写明 `tool`、`codes`、`config_status`（区分 `configured` 与 `candidate`）、`diagnostic_fixture`、`diagnostic_symbol`、`diagnostic_location`（必要时含 `diagnostic_callee`）与 `expected_count`。
   - `tools.check_diagnostics` 直接读取上述元数据并对全量 `fixtures/` 执行 Ruff 与 mypy 检查，同时将独立纯配置探针（如 `CONFIG-MYPY-STRICT`）与手册业务规则明确区分。
3. **禁止虚假绿灯**：验收命令不得临时追加 `--select` 或 `--strict` 代替 `pyproject.toml` 原始配置；不得通过全局忽略、滥用 `Any`/`cast`、跳过测试、仅收集测试（`--collect-only`）或改写退出码掩盖问题。
4. **不写死动态验证状态**：规则元数据与 `generated/rules.json` 仅描述静态规范与配置映射，禁止写死 `verified=true`。

---

## 3. 派生文件生成与干净环境复现

本仓库的 `generated/rules.json`、`generated/rules.en.md` 与 `skills/modern-python-guidelines/references/*.md` 均由 `handbook/rules/*.md` 与章节目录自动生成，**禁止手工直接修改派生文件**；静态文档站（`site/`）的页面内容同样由 `site/scripts/prepare-docs.mjs` 直接从唯一事实源派生，严禁在 `site/` 内复制维护第二份手册正文。

### 本地完整复现步骤

在仓库根目录执行（建议为目标解释器指定独立的 `UV_PROJECT_ENVIRONMENT`，且始终使用该虚拟环境的 Python 解释器而非系统 Python）：

```bash
# 1. 外层复现：核验锁文件并按锁文件同步隔离环境（需要 uv >= 0.13.15）
uv lock --check --python 3.14.11
uv sync --locked --python 3.14.11

# 2. 修改规则、示例或获准更新手册版本后，重新生成并检查漂移
<venv-python> -m tools.generate
<venv-python> -m tools.generate --check

# 3. 内层验收：使用该隔离虚拟环境的 python 执行统一只读检查
<venv-python> -m tools.check_diagnostics
<venv-python> -m tools.verify --expected-python 3.14.11
```

涉及通用源码或工具链变更时，应在**全新的、独立的隔离虚拟环境**中仅依据 `pyproject.toml` 和 `uv.lock` 重新同步并完整运行 `tools.verify`，同时按 [handbook/version-policy.md](./handbook/version-policy.md) 覆盖全部目标验证解释器版本（含 `3.12.16`、`3.13.18` 和独立的 `3.14.11t` 自由线程构建）。

根 Ruff 和格式检查包含 `integrations/`。根 mypy 保持通用源码的 3.11 基线。框架与数据库运行依赖在[独立集成套件](./integrations/README.md)中安装和验证。

### 只读验收门禁与脱敏细节（维护参考）

- **工具配置白名单**：本验证仓库在 `tools/check_diagnostics.py`、`tools/_pytest_audit_plugin.py` 与 `tools/verify.py` 中对根 `pyproject.toml` 的 `[tool.ruff]`、`[tool.mypy]` 与 `[tool.pytest.ini_options]` 实行显式受控白名单（同时禁止子目录 `ruff.toml`/`.ruff.toml`/嵌套 `[tool.ruff]` 以及 `[[tool.mypy.overrides]]`），防止无意引入可写选项（`fix`、`fix-only`、`output-file`、`junit_xml`、`*_report`、`install_types`、`plugins`、`--junitxml`、`--log-file`、`--basetemp`、`--audit-report`、`--cov-report`、`log_file`、`cache_dir`）或局部弱化检查（例如 `allow_any_generics`、`strict_optional = false`、`disable_error_code`、`python_functions` 过滤）。该白名单属于本验证工程的只读门禁约束，不代表这些选项在通用下游业务项目中无效。
- **入口预检与独立诊断职责分离**：`tools.verify` 在步骤 1–3（解释器、编码与链接、生成物只读漂移检查）之后、步骤 4–8（Ruff / mypy / `fixture-diagnostics` / `pytest`）之前执行跨工具统一预检，一旦发现危险配置或外部环境变量即阻断全部 4–8 号步骤，再运行步骤 9 补货单 CLI 与文档契约检查；独立入口 `tools.check_diagnostics` 仅校验 Ruff、mypy 及其配置层级与环境变量（`RUFF_*`、`MYPY_CACHE_DIR`），不承担 pytest 完整配置审计职责。
- **脱敏与编码安全**：所有预检与配置拒绝日志仅输出变量名、可信选项名称与拒绝原因，不回显环境变量值、路径末段文件名或任意不可信选项值；CLI 输出统一通过安全编码写入（在 Windows 非 UTF-8 管道中对无法编码字符做无损 `backslashreplace` 转义，绝不使用 `errors="ignore"`）。
- **受控缓存与临时文件**：`tools.verify` 将 mypy 缓存、pytest 审计报告、pytest 缓存与 `basetemp` 隔离在系统临时目录并对 Ruff 传入 `--no-cache`；单独运行原生工具产生的 `.pytest_cache`、`.mypy_cache`、`.ruff_cache`、`__pycache__` 与 `target/` 受 `.gitignore` 忽略，不属于正式项目文件。

---

## 4. 编码、格式与审核证据

- **文件编码与换行**：遵循 `.editorconfig` 与 `.gitattributes`——所有文本文件使用 **UTF-8 无 BOM**，除 `.bat` / `.cmd` 外统一使用 **LF** 并保留文件末尾换行符。
- **审核证据**：提交变更或交接审核时，必须附带：
  - 实际参考的权威链接与核验日期；
  - 涉及的规则、正反例与派生文件清单；
  - 每个实际验证 Python 版本的真实命令、退出码、测试收集/执行/通过/失败/跳过统计与诊断证据；
  - 明确区分已验证项与未验证项（例如未实测的 Python 次版本或未来轮次能力）。

---

## 5. 版本号、开源许可与发布权限

日常贡献写入[变更记录](./CHANGELOG.md)的 `Unreleased` 条目。手册版本、Git 标签、Release 与 Pages 部署各自需要明确授权。定版前先由维护者核对[仓库维护规则](./AGENTS.md)中的发布限制，按[发布与恢复清单](./RELEASE.md)逐项审核。提交的贡献默认按照本仓库的 [Apache License 2.0](./LICENSE) 授权发布。

| 要确认的事项 | 依据 |
| --- | --- |
| 手册版本 | 根目录 [HANDBOOK_VERSION](./HANDBOOK_VERSION)，仅允许单行 ASCII `Unreleased` 或 `X.Y.Z`，以一个 LF 结尾。三段均为非负整数，除单个零外不得以零开头。数字版对应 Git 标签 `vX.Y.Z`。 |
| Python 适用范围、实测与缺证范围 | [Python 版本政策](./handbook/version-policy.md)和具体规则的作用域。 |
| 验证工程与站点私有包 | [pyproject.toml](./pyproject.toml) 和 [site/package.json](./site/package.json) 各自维护工程元数据，手册定版无需调整这两个版本或锁文件。 |

仅在隔离副本演练虚构版本。先更改版本文件，确认只读检查能发现漂移。再连续运行两次 `python -m tools.generate`，核对两次输出逐字节相同，复跑 `--check`、完整验证和[站点检查](./site/README.md)，重新打包核对清单。生成字典的 `handbook_version` 保存原值，`release_status` 在开发版为 `unreleased`，数字版为 `versioned`。是否已公开发布还要核对候选提交、标签、Release 和实际站点。


## 章节实测依据与派生索引

章节中的实测依据行按 `> **实测依据**`、本章规则链接、正例链接、反例链接、测试链接的顺序书写。链接间用 ` · ` 分隔，后三项以反引号包裹真实符号名，目标是对应源码路径。参见[第 7 章](./handbook/chapters/07-type-annotations-and-interfaces.md)。`tools.verify` 按规则元数据校验路径与符号。教学片段和外部 API 无需标记。

`tools.generate` 同步根中英文 README 和 `handbook/README.md` 的 `derived` 表格数据行，也同步上述三个文件和 Skill 入口中 `<!-- handbook-version -->` 紧接的版本行。请保留唯一标记、表头和手写正文。修改站点后按[站点说明](./site/README.md)构建并运行 `python -m tools.check_site`。
