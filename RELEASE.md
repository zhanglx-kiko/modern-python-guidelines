# 手册发布与恢复清单

[变更记录](./CHANGELOG.md)说明各版内容。[手册版本](./HANDBOOK_VERSION)为 `Unreleased` 时，只做本地演练。公开发布和上线状态分别以实际 Release 和站点验收为准。手册读者可从[阅读路径](./handbook/README.md)或[五分钟接入](./ai/README.md)开始。

## 候选准备

1. 维护者先按[根目录维护规则](./AGENTS.md)确认定版授权。冻结候选前复核两个工作流的权限和触发条件。提交、推送、创建标签、创建草稿、上传、发布、配置 Pages 和部署分别授权。
2. 按[贡献指南](./CONTRIBUTING.md)只在版本文件中指定手册版本 `X.Y.Z`，将本次变更归入对应版本的历史条目，保留后续开发用的 `Unreleased` 栏。只填已确认日期。验证工程 `0.0.0` 及其第一轮描述、站点私有包 `0.0.0-unreleased`、[Python 适用范围](./handbook/version-policy.md)各有独立含义。
3. 运行两次 `python -m tools.generate`，第二次不得改变任何文件。审查全部差异、许可、敏感信息与例外，特别核对中英文入口、规则速查、Skill、站点版本和隐藏模板。经批准提交后，在干净的候选检出目录记录 `git rev-parse HEAD` 的完整值，确认 `git status --porcelain --untracked-files=all` 无输出。后续任何源码变化都要重新确定候选及受影响的验证。
4. 用 uv 0.13.15 为 3.11.18、3.12.16、3.13.18、3.14.11、3.14.11t、3.15.3 分别设置新的 `UV_PROJECT_ENVIRONMENT`。在仓库根目录对每个目标执行下列命令，将 `<版本>` 替换为完整补丁版本，`python` 指向刚同步的虚拟环境，并按下述口径逐项核对退出码。

```bash
uv lock --check --python <版本>
uv sync --locked --python <版本>
python -m tools.generate --check
python -m tools.check_diagnostics
python -m tools.verify --expected-python <版本>
python -m examples.replenishment examples/data/mixed.jsonl
```

最后一条补货单命令针对混合样本应以退出码 `3` 结束，输出按输入顺序应为 A001 补 6、invalid_boxes、C003 补 4、invalid_boxes、invalid_boxes；其余命令应以退出码 `0` 结束。Windows 另跑 `python -m tools.check_windows_runner`。按[站点指南](./site/README.md)在项目子路径构建、检查并预览。经授权推送后，核对[只读工作流](./.github/workflows/verify.yml)同一提交上的三个平台的 18 个解释器组合及一项站点构建全部成功。记录运行地址与实际结果，其他提交的成功记录不能代替。

当框架适配、事务、约束、驱动或相关章节变更时，按[集成验证](./integrations/README.md)单独运行受影响的套件。记录运行环境、数据库实际版本与隔离级别、失败对照和清理结果。更改 AI 材料时按[离线评测](./ai/evaluation.md)重做独立答题并核对声明支持的客户端。证据与候选摘要绑定，变更后仅重做受影响的检查。

## 发布物与说明

在干净候选上使用两个全新目录复现，比较输出的 SHA-256。

```bash
python -m tools.package_ai build target/kit-a
python -m tools.package_ai check target/kit-a
python -m tools.package_ai build target/kit-b
python -m tools.package_ai check target/kit-b
```

- 核对 `ai-kit.zip` 内 `MANIFEST.json` 的版本、`source.state=clean`、`source.head` 和逐文件摘要。核对许可、四份模板、完整 Skill、正式规则与引用。解压到业务项目外，按[接入指南](./ai/README.md)验证新建、合并、只读审核、失败对照与修复。包内源码和测试用于查证，完整工程验证使用同提交源码。压缩包与校验文件不入库。
- 只在批准后创建指向候选的 `vX.Y.Z` 标签。核对本地及远端标签解析到的提交与候选完全相同，已有同名标签指向其他提交时停止。创建 GitHub Release 时选择已核实的标签。按授权附上 `ai-kit.zip` 和 `ai-kit.zip.sha256`，在说明中独立列出完整摘要。
- 发布说明包含版本、标签、完整提交、对应变更记录、适用范围、实测平台、已知限制、AI 接入与回退方法、许可及可用入口。仅在审批完成后公开。发布后从公开入口重新下载两个文件，在同一干净检出目录的另一个新 `target/` 子目录运行 `check`，核对读者实际可见的标签、摘要、隐藏文件和入口。

## GitHub Pages 手动发布

1. [Publish verified handbook](./.github/workflows/pages.yml) 仅接受手动触发，构建作业只读仓库，只有部署作业获得 Pages 和身份令牌的写权限。Verify Repository 保持只读。管理员获准后在 Settings → Pages 选择 GitHub Actions，配置 `github-pages` 环境仅允许受保护的 `main`，并要求仓库所有者人工审批。确认审批机制生效和目标仓库无误后再操作。
2. 公开 Release 并完成发布物下载复验后，检查候选仍是 `main` 的头提交、19 项验证成功、正式标签指向相同提交。获准后在 `main` 手动运行 Publish verified handbook，输入已审完整 SHA。核对构建、检查、上传均针对该提交的 `target/site-dist`，跳过的作业不能算通过。重跑或批准部署前重新核对分支头、标签和验证结果。仅批准同次运行的部署作业，它直接消费已验产物。不得用 PR、推送或标签事件自动部署。
3. 以部署作业返回的 `page_url` 为准。默认项目路径应为 `/modern-python-guidelines/`。用无登录会话核对中英文首页、AI 接入、规则目录、`rules/PY-FUN-001` 深链及刷新、CSS 和脚本、双语搜索与来源标签。核对版本及实际响应，成功后才把实测地址列为公开入口。

## 停止与恢复

版本、提交、标签或摘要不符，发现敏感内容、验证失败、审批缺失或部署状态不明时，停止对应发布动作。保留候选、运行编号、产物摘要与脱敏失败证据。先查实际状态，避免重复上传或重复部署。

公开前可放弃候选并重新验收。公开后不移动已发布标签，不静默替换同名资产。标注受影响的版本和范围，引导读者恢复上一套已验证材料与本地定制。站点异常时暂停推广链接，获准后可撤下异常站点。若需恢复旧内容，在新的主线候选中恢复已验证内容并重新定版、验证和审批。首版无可用旧版时，修正后以新版本前滚，重复下载和线上冒烟。

参考 [GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)、[GitHub Release 管理](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)、[VitePress 部署](https://vitepress.dev/guide/deploy)及 [VitePress 1.6.4 对应版本指南](https://github.com/vuejs/vitepress/blob/v1.6.4/docs/en/guide/deploy.md)。
