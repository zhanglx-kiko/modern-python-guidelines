# 本地构建与预览文档站

从仓库根目录构建《现代 Python 开发手册（凌霄版）》静态站。读者也可以直接浏览[手册目录](../handbook/README.md)、[英文速查](../generated/rules.en.md)和[五分钟接入 AI](../ai/README.md)。

## 来源和输出

- [准备脚本](./scripts/prepare-docs.mjs)核对 [HANDBOOK_VERSION](../HANDBOOK_VERSION) 与 [规则字典](../generated/rules.json)，从 `handbook/`、`generated/`、`configs/`、`integrations/`、`ai/`、`skills/` 和[变更记录](../CHANGELOG.md)生成页面。遇到版本漂移时先审查源码差异，再按[贡献指南](../CONTRIBUTING.md)重新生成。
- 站点使用独立的 [package.json](./package.json) 与 [package-lock.json](./package-lock.json)，锁定 VitePress 1.6.4。私有包版本与手册版本分开管理。源码链接在开发版指向 `main`，数字版指向相应的 `vX.Y.Z`。本地未提交的文件和未创建的标签需要在候选副本中查证。
- 在独立副本运行下列命令，保留新增文件、`site/.vitepress/` 和 `ai/` 的隐藏目录。安装及构建会重建 `site/node_modules/`、`site/.src-generated/`，并使用 `target/site-cache/` 和 `target/site-dist/`。这些目录无需提交。

## 本地验证

准备 Node.js（CI 用 24）、npm 和受控 Python 环境。默认项目路径为 `/modern-python-guidelines/`。如需本地试验其他前缀，构建、检查和预览须使用相同的 `VITEPRESS_BASE`。发布前按默认路径重做验证。

```bash
python -m tools.generate --check
npm --prefix site ci
npm --prefix site run docs:build
python -m tools.check_site
npm --prefix site run docs:preview -- --port 4173
```

最后一条为可选的预览命令。VitePress 1.6.4 的 [preview 实现](https://github.com/vuejs/vitepress/blob/v1.6.4/src/node/serve/serve.ts)只向监听器传入端口，不能靠 `--host` 限制监听地址。仅在允许该网络访问范围的环境使用。若仅允许本机访问，另用绑定 `127.0.0.1` 的静态服务，将 `target/site-dist/` 挂载到项目子路径，支持省略 `.html` 后缀。

`tools.check_site` 检查静态 HTML、可见版本、规则索引与详情、章节归属、本地链接与锚点、资源路径、每页唯一的项目图标和中英文搜索索引。它还会对照本地候选核对仓库源码链接的分支或标签、路径和模板入口。远端标签与文件可达性在发布后另验。另在浏览器访问 `http://127.0.0.1:4173/modern-python-guidelines/`，按实际监听端口调整地址并逐项记录结果。

1. 从两种语言的首页分别进入手册、AI 指南与工程接入页，确认标题和导航显示同一版本。打开英文速查并返回中文规则。
2. 在上述前缀下直接打开 `rules/PY-FUN-001#适用边界与例外`，刷新后确认正文和定位仍正确。检查 CSS、JavaScript 和搜索索引请求的路径及响应，确认桌面和窄屏菜单可用。
3. 用中文搜索 `PY-FUN-001` 和“外键”，用英文搜索 `Decimal`，选择结果并核对目标页面。另记未执行的交互和外链检查。预览结束后按 Ctrl+C 停止本次服务。

## 手动部署与线上验收

[只读验证工作流](../.github/workflows/verify.yml)仅构建和检查。[Pages 工作流](../.github/workflows/pages.yml)只接受手动触发。按[发布与恢复清单](../RELEASE.md)分别取得 Pages 配置和部署授权，核对主线头提交、19 项验证和标签后，在 `main` 上输入已审完整提交 SHA。审批前核对同次运行的构建产物。部署后在实际返回的站点地址重复上述检查。若失败，暂停对外公布，保留失败证据并按清单恢复。

部署依据见 [VitePress 1.6.4 部署指南](https://github.com/vuejs/vitepress/blob/v1.6.4/docs/en/guide/deploy.md)、[现行部署指南](https://vitepress.dev/guide/deploy)与 [GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)（2026-12-18 核对）。
