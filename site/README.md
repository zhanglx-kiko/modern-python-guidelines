# 在线文档站源码（`site/`）

本目录提供《现代 Python 开发手册（凌霄版）》的本地可构建、可全文检索静态文档站（基于 VitePress）。

## 设计原则

1. **单一事实源（SSOT）零手工双份正文**：`scripts/prepare-docs.mjs` 在构建时直接从仓库的 `handbook/chapters/*.md`、`handbook/rules/*.md`、`handbook/conventions.md`、`handbook/version-policy.md`、`generated/rules.json`、`generated/rules.en.md` 以及 `configs/`、`ai/`、`skills/` 派生站点页面到受 `.gitignore` 忽略的 `site/.src-generated/`，站点目录内不维护第二份手工复制的手册正文。
2. **依赖完全隔离**：文档站使用独立的 `site/package.json` 与 `site/package-lock.json`（仅安装 `vitepress`），不污染根项目 `pyproject.toml`、`uv.lock` 或全局 Python 环境。构建缓存与静态产物统一输出到 `../target/site-cache` 与 `../target/site-dist`。
3. **当前状态**为 `Unreleased`。本地可构建和预览，GitHub Actions 会构建站点并校验页面。尚未部署到 GitHub Pages。

## 本地构建与预览命令

在仓库根目录执行（需已安装 Node.js、npm 和受控 Python 3.11–3.15）：

```bash
# 1. 按锁文件安装独立文档站依赖
npm --prefix site ci

# 2. 派生站点内容并执行静态构建（支持通过 VITEPRESS_BASE 覆盖子路径前缀）
npm --prefix site run docs:build

# 3. 逐 ID 检查构建后的目录行、详情徽标、章节分组、本地链接和锚点、接入页面集合与实际搜索索引
python -m tools.check_site

# 4. 本地只读预览（仅监听本机回环地址）
npm --prefix site run docs:preview -- --host 127.0.0.1 --port 4173
```

- 默认子路径基准为 `/modern-python-guidelines/`（可通过环境变量 `VITEPRESS_BASE=/` 调整为根路径预览）。
- 构建产物位于 `target/site-dist/`（受 `.gitignore` 忽略）。
