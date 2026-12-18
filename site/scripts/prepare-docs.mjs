#!/usr/bin/env node
/**
 * Deterministically prepares VitePress markdown pages inside site/.src-generated/
 * directly from repository Single Sources of Truth (handbook/, generated/, configs/, ide/, ai/, skills/).
 * Zero hand-copied handbook prose lives inside site/.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const siteDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(siteDir, '..');
const outDir = path.join(siteDir, '.src-generated');
const GITHUB_BLOB_BASE =
  'https://github.com/zhanglx-kiko/modern-python-guidelines/blob/main';

function writeUtf8(destPath, content) {
  fs.mkdirSync(path.dirname(destPath), { recursive: true });
  fs.writeFileSync(destPath, content.replace(/\r\n/g, '\n'), 'utf8');
}

function readUtf8(srcPath) {
  return fs.readFileSync(srcPath, 'utf8').replace(/\r\n/g, '\n');
}

function stripYamlFrontmatter(md) {
  if (!md.startsWith('---\n')) return md;
  const end = md.indexOf('\n---\n', 4);
  return end === -1 ? md : md.slice(end + 5).trimStart();
}

/**
 * Rewrite repo-relative markdown links into valid VitePress routes or GitHub blob URLs
 * so VitePress builds with zero dead links while keeping SSOT files untouched.
 */
function rewriteLinksForSite(markdown, sourceRelPosix) {
  const sourceDir = path.posix.dirname(sourceRelPosix);
  return markdown.replace(
    /(\[[^\]]+\]\()([^)\s]+)((?:\s+"[^"]*")?\))/g,
    (full, prefix, rawHref, suffix) => {
      if (
        rawHref.startsWith('#') ||
        rawHref.startsWith('http://') ||
        rawHref.startsWith('https://') ||
        rawHref.startsWith('mailto:')
      ) {
        return full;
      }

      const [rawTarget, hashPart] = rawHref.split('#', 2);
      const hash = hashPart ? `#${hashPart}` : '';
      const resolved = path.posix.normalize(path.posix.join(sourceDir, rawTarget));

      if (resolved === 'handbook/README.md') return `${prefix}/guide/${hash}${suffix}`;
      if (resolved === 'handbook/conventions.md')
        return `${prefix}/guide/conventions${hash}${suffix}`;
      if (resolved === 'handbook/version-policy.md')
        return `${prefix}/guide/version-policy${hash}${suffix}`;
      if (resolved === 'generated/rules.en.md')
        return `${prefix}/en/rules${hash}${suffix}`;
      if (resolved === 'configs/README.md')
        return `${prefix}/adoption/configs${hash}${suffix}`;
      if (resolved === 'ide/README.md')
        return `${prefix}/adoption/ide${hash}${suffix}`;
      if (resolved === 'ide/pycharm/README.md')
        return `${prefix}/adoption/pycharm${hash}${suffix}`;
      if (resolved === 'ide/vscode/README.md')
        return `${prefix}/adoption/vscode${hash}${suffix}`;
      if (resolved === 'ai/README.md')
        return `${prefix}/adoption/ai${hash}${suffix}`;
      if (resolved === 'skills/modern-python-guidelines/SKILL.md')
        return `${prefix}/adoption/skill${hash}${suffix}`;
      if (resolved === 'handbook/rules' || resolved === 'handbook/rules/')
        return `${prefix}/rules/${hash}${suffix}`;
      if (resolved.startsWith('handbook/chapters/') && resolved.endsWith('.md')) {
        const slug = resolved.slice('handbook/chapters/'.length, -3);
        return `${prefix}/chapters/${slug}${hash}${suffix}`;
      }
      if (resolved.startsWith('handbook/rules/') && resolved.endsWith('.md')) {
        const ruleId = resolved.slice('handbook/rules/'.length, -3);
        return `${prefix}/rules/${ruleId}${hash}${suffix}`;
      }

      // Source code, tests, fixtures, config files, LICENSE, workflows -> GitHub blob reference
      const cleanRel = resolved.replace(/^\.?\//, '');
      return `${prefix}${GITHUB_BLOB_BASE}/${cleanRel}${hash}${suffix}`;
    }
  );
}

/**
 * Escape raw HTML-like angle-bracket placeholders outside fenced code blocks
 * and inline code spans so VitePress's Vue SFC compiler never treats them as components.
 */
function escapeVuePlaceholders(markdown) {
  const lines = markdown.split('\n');
  let inFence = false;
  let fenceChar = '';
  const result = [];

  for (const line of lines) {
    const trimmed = line.trimStart();
    if (!inFence && (trimmed.startsWith('```') || trimmed.startsWith('~~~'))) {
      inFence = true;
      fenceChar = trimmed.slice(0, 3);
      result.push(line);
      continue;
    }
    if (inFence) {
      if (trimmed.startsWith(fenceChar)) {
        inFence = false;
        fenceChar = '';
      }
      result.push(line);
      continue;
    }

    // Split by inline code spans so code spans are untouched
    const parts = line.split(/(`+[^`]*`+)/g);
    const fixed = parts
      .map((part, idx) => {
        if (idx % 2 === 1) return part;
        return part.replace(
          /<([a-zA-Z][a-zA-Z0-9._-]*)>/g,
          (match, tagName) => {
            const safeHtml = new Set([
              'br',
              'hr',
              'sub',
              'sup',
              'kbd',
              'em',
              'strong',
              'code',
              'span',
              'div',
              'a',
              'p'
            ]);
            if (safeHtml.has(tagName.toLowerCase())) return match;
            return `&lt;${tagName}&gt;`;
          }
        );
      })
      .join('');
    result.push(fixed);
  }
  return result.join('\n');
}

function buildRulePage(rule, rawMd, chapter) {
  const levelClass = `rule-badge--${rule.level}`;
  const badgeHtml = [
    '<div class="rule-badges">',
    `  <span class="rule-badge ${levelClass}">【${rule.level_zh}】${rule.level.toUpperCase()}</span>`,
    `  <span class="rule-badge">${rule.scope.python_scope}</span>`,
    `  <span class="rule-badge">Coverage: ${rule.automation.coverage}</span>`,
    `  <span class="rule-badge">来源核验：${rule.verified_date}</span>`,
    '</div>'
  ].join('\n');

  const rewritten = escapeVuePlaceholders(
    rewriteLinksForSite(rawMd, rule.source_path)
  );
  const firstNewline = rewritten.indexOf('\n');
  const h1 = rewritten.slice(0, firstNewline);
  const body = rewritten.slice(firstNewline + 1);

  return `${h1}\n\n${badgeHtml}\n\n所属章节：[第${chapter.chNum}章](/chapters/${chapter.slug})\n${body}`;
}

function main() {
  const rulesJson = JSON.parse(
    readUtf8(path.join(repoRoot, 'generated', 'rules.json'))
  );
  const rules = rulesJson.rules;
  const levelCounts = { mandatory: 0, recommended: 0, reference: 0 };
  if (!Array.isArray(rules) || !rules.length || rules.length !== rulesJson.rule_count) {
    throw new Error('Invalid rule_count');
  }
  const levels = { mandatory: '强制', recommended: '推荐', reference: '参考' };
  const seen = new Set();
  for (const r of rules) {
    if (!/^PY-[A-Z]+-\d{3}$/.test(r.id) || seen.has(r.id) ||
        r.source_path !== `handbook/rules/${r.id}.md` || !r.title_zh?.trim() ||
        !Object.hasOwn(levels, r.level) || levels[r.level] !== r.level_zh ||
        !Number.isInteger(r.chapter?.number) || !r.scope?.python_scope?.trim() ||
        !['manual', 'partial'].includes(r.automation?.coverage) ||
        !/^\d{4}-\d{2}-\d{2}$/.test(r.verified_date) ||
        new Date(r.verified_date).toISOString().slice(0, 10) !== r.verified_date) {
      throw new Error('Invalid rule metadata in generated/rules.json');
    }
    seen.add(r.id);
    levelCounts[r.level]++;
  }

  // 1. Copy & rewrite 24 chapters from handbook/chapters/
  const chaptersDir = path.join(repoRoot, 'handbook', 'chapters');
  const chapterFiles = fs
    .readdirSync(chaptersDir)
    .filter((f) => f.endsWith('.md'))
    .sort();
  const chapters = new Map();

  for (const file of chapterFiles) {
    const rel = `handbook/chapters/${file}`;
    const raw = readUtf8(path.join(chaptersDir, file));
    const title = raw.split('\n', 1)[0].replace(/^#\s+/, '').trim();
    const slug = file.replace(/\.md$/, '');
    const chNum = Number.parseInt(slug.slice(0, 2), 10);
    const chRules = rules.filter((r) => r.chapter.number === chNum);
    if (chapters.has(chNum) || !title.startsWith(`第${chNum}章 `)) {
      throw new Error(`Invalid chapter: ${slug}`);
    }
    chapters.set(chNum, { chNum, title, slug, chRules, file, raw, rel });
  }
  for (const rule of rules) {
    const chapter = chapters.get(rule.chapter.number);
    if (!chapter || chapter.title !== rule.chapter.title_zh ||
        !chapter.raw.includes(`](../rules/${rule.id}.md)`)) {
      throw new Error(`Invalid chapter mapping for ${rule.id}`);
    }
  }

  fs.rmSync(outDir, { recursive: true, force: true });
  for (const { file, raw, rel, chRules } of chapters.values()) {
    const group = chRules.map((r) => `[${r.id}](/rules/${r.id})`).join(' · ');
    writeUtf8(
      path.join(outDir, 'chapters', file),
      escapeVuePlaceholders(rewriteLinksForSite(raw, rel)) + `\n本章规则索引：${group || '—'}\n`
    );
  }

  // 2. Copy & rewrite formal rules from handbook/rules/
  for (const rule of rules) {
    const raw = readUtf8(path.join(repoRoot, rule.source_path));
    writeUtf8(
      path.join(outDir, 'rules', `${rule.id}.md`),
      buildRulePage(rule, raw, chapters.get(rule.chapter.number))
    );
  }

  // 3. Build /rules/index.md dynamically from generated/rules.json
  const rulesIndexLines = [
    '---',
    'pageClass: rule-directory',
    'aside: false',
    '---',
    '# 正式规则总目录',
    '',
    `> 共收录 **${rules.length} 条**正式规则（【强制】${levelCounts.mandatory} 条 · 【推荐】${levelCounts.recommended} 条 · 【参考】${levelCounts.reference} 条），全部源自 \`handbook/rules/*.md\` 唯一事实源，按章节归类。来源核验日期不代表在各 Python 版本上运行过测试。`,
    '',
    '| 规则 ID | 约束等级 | 所属章节 | 版本作用域 | 工具覆盖 | 中文标题 |',
    '| --- | --- | --- | --- | --- | --- |'
  ];
  for (const r of rules) {
    const ch = chapters.get(r.chapter.number);
    const chLink = `[第${ch.chNum}章](/chapters/${ch.slug})`;
    rulesIndexLines.push(
      `| [${r.id}](/rules/${r.id}) | 【${r.level_zh}】 | ${chLink} | \`${r.scope.python_scope}\` | \`${r.automation.coverage}\` | ${r.title_zh} |`
    );
  }
  writeUtf8(path.join(outDir, 'rules', 'index.md'), `${rulesIndexLines.join('\n')}\n`);

  // 4. Copy & rewrite guide docs (handbook/README.md, conventions.md, version-policy.md)
  writeUtf8(
    path.join(outDir, 'guide', 'index.md'),
    escapeVuePlaceholders(
      rewriteLinksForSite(
        readUtf8(path.join(repoRoot, 'handbook', 'README.md')),
        'handbook/README.md'
      )
    )
  );
  writeUtf8(
    path.join(outDir, 'guide', 'conventions.md'),
    escapeVuePlaceholders(
      rewriteLinksForSite(
        readUtf8(path.join(repoRoot, 'handbook', 'conventions.md')),
        'handbook/conventions.md'
      )
    )
  );
  writeUtf8(
    path.join(outDir, 'guide', 'version-policy.md'),
    escapeVuePlaceholders(
      rewriteLinksForSite(
        readUtf8(path.join(repoRoot, 'handbook', 'version-policy.md')),
        'handbook/version-policy.md'
      )
    )
  );

  // 5. Adoption pages derived from configs/, ide/, ai/, skills/
  const adoptionMap = [
    ['configs/README.md', 'adoption/configs.md'],
    ['ide/README.md', 'adoption/ide.md'],
    ['ide/pycharm/README.md', 'adoption/pycharm.md'],
    ['ide/vscode/README.md', 'adoption/vscode.md'],
    ['ai/README.md', 'adoption/ai.md'],
    ['skills/modern-python-guidelines/SKILL.md', 'adoption/skill.md']
  ];
  for (const [srcRel, destRel] of adoptionMap) {
    const raw = stripYamlFrontmatter(readUtf8(path.join(repoRoot, srcRel)));
    writeUtf8(
      path.join(outDir, destRel),
      escapeVuePlaceholders(rewriteLinksForSite(raw, srcRel))
    );
  }

  writeUtf8(
    path.join(outDir, 'adoption', 'index.md'),
    [
      '# 工程配套与团队接入总览',
      '',
      '本手册除 24 章中文正文与 正式规则外，还提供面向下游业务 Python 仓库的完整工程落地套件：',
      '',
      '| 套件目录 | 用途说明 | 阅读入口 |',
      '| --- | --- | --- |',
      '| `configs/` | 新项目、公共库、存量渐进接入三类 `pyproject.toml` 与 `.editorconfig` 模板 | [查看下游配置模板](/adoption/configs) |',
      '| `ide/` | PyCharm 2025.3 / 2026.3（原生 Ruff LSP + uv + mypy）与 VS Code 扩展/设置模板 | [查看 IDE 集成总览](/adoption/ide) |',
      '| `ai/` | 下游业务仓库专用 `AGENTS.md`、`CLAUDE.md`、Cursor `.mdc` 与 Copilot 指引 | [查看下游 AI 模板](/adoption/ai) |',
      '| `skills/modern-python-guidelines/` | 可直接复用的渐进式披露 Agent Skill（引用切片自动派生） | [查看 Agent Skill](/adoption/skill) |',
      '| `.github/workflows/verify.yml` | 在 Ubuntu 和 Windows 上验证代码与手册，在 Ubuntu 上构建并校验文档站 | [查看版本与验证状态](/versioning) |',
      ''
    ].join('\n')
  );

  // 6. Versioning & Release Status page
  writeUtf8(
    path.join(outDir, 'versioning.md'),
    [
      '# 版本定位、验证边界与未来版本化计划',
      '',
      '## 当前发布状态',
      '',
      '- **当前状态**：`Unreleased`（第三阶段：全书 24 章精修、正式规则与完整工程配套落地）',
      '- **开源许可证**：Apache License 2.0（`SPDX: Apache-2.0`）',
      '- **正式发布授权边界**：当前未决定正式版本号，未执行 `git tag`、GitHub Release 或在线站点远端部署。',
      '',
      '## 当前已验证与未验证矩阵（诚实标注）',
      '',
      '| 维度 | 已实际验证 | 明确未验证范围 |',
      '| --- | --- | --- |',
      '| Python 解释器（Windows） | `CPython 3.11.18`、`3.14.11`、`3.15.3`（均为 `final`），默认编码 + 显式 UTF-8 | `Python 3.12`、`3.13`、自由线程 `3.14t`、`3.16` 开发版 |',
      '| 操作系统与远端 CI | 本地 Windows 和 [GitHub Actions](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml) 的 Windows、Ubuntu 环境。文档站在本地与 Ubuntu 上完成构建和校验 | macOS |',
      '| IDE 与第三方 Web 框架 | 官方文档核验、JSON 校验、下游 CLI 烟雾实测 | 桌面 PyCharm / VS Code GUI 实机交互、FastAPI / Django / Pydantic / SQLAlchemy 集成实测 |',
      '',
      '## 未来版本化文档演进策略',
      '',
      '1. 待项目负责人授权发布 `v1.0.0` 后，文档站将以 Git Tag 归档主要版本快照，并在导航栏显式展示版本号与更新日志；',
      '2. 每条正式规则（`PY-XXX-NNN`）保持 ID 长期稳定，跨版本演进时通过 `min_python`、`max_target_python` 与 `python_scope` 元数据标明适用区间，不回收已废弃规则 ID；',
      '3. 所有派生文件（`generated/rules.json`、`generated/rules.en.md`、`skills/.../references/*.md` 与站点页面）继续严格由 `handbook/` 单一事实源自动生成。',
      ''
    ].join('\n')
  );

  // 7. English pages (/en/index.md & /en/rules.md)
  writeUtf8(
    path.join(outDir, 'en', 'rules.md'),
    escapeVuePlaceholders(
      rewriteLinksForSite(
        readUtf8(path.join(repoRoot, 'generated', 'rules.en.md')),
        'generated/rules.en.md'
      )
    )
  );

  writeUtf8(
    path.join(outDir, 'en', 'index.md'),
    [
      '---',
      'layout: home',
      'hero:',
      '  name: Modern Python Guidelines',
      '  text: Lingxiao Edition (Unreleased)',
      '  tagline: Executable engineering standards for Python 3.11-3.15 with 24 refined chapters, formal rules, Ruff/mypy/pytest templates, and AI coding guardrails.',
      '  actions:',
      '    - theme: brand',
      `      text: Browse All ${rules.length} Rules`,
      '      link: /en/rules',
      '    - theme: alt',
      '      text: Chinese Handbook (SSOT)',
      '      link: /guide/',
      '    - theme: alt',
      '      text: Adoption Kits',
      '      link: /adoption/',
      'features:',
      '  - title: Single Source of Truth',
      '    details: All formal rules live in handbook/rules/*.md and deterministically generate rules.json, rules.en.md, Skill references, and this docs site.',
      '  - title: Honest Verification Boundaries',
      '    details: Tested on CPython 3.11.18, 3.14.11, and 3.15.3 (final) under default and UTF-8 modes on Windows; untested minors (3.12/3.13) and GUI/framework runs are labeled explicitly.',
      '  - title: Ready-to-Adopt Engineering Kits',
      '    details: Ships downstream pyproject.toml templates, PyCharm/VS Code guides, AI templates (AGENTS.md, CLAUDE.md, Cursor, Copilot), and an Agent Skill.',
      '---',
      ''
    ].join('\n')
  );

  // 8. Chinese Homepage (/index.md)
  writeUtf8(
    path.join(outDir, 'index.md'),
    [
      '---',
      'layout: home',
      'hero:',
      '  name: 现代 Python 开发手册',
      '  text: 凌霄版（Unreleased）',
      '  tagline: 面向 Python 3.11–3.15 的可执行工程规范体系：24 章中文精修正文、正式规则、Ruff / mypy / pytest 门禁模板与 AI 协同套件。',
      '  actions:',
      '    - theme: brand',
      '      text: 开始阅读 24 章手册',
      '      link: /guide/',
      '    - theme: alt',
      `      text: 浏览 ${rules.length} 条正式规则`,
      '      link: /rules/',
      '    - theme: alt',
      '      text: 工程接入与模板',
      '      link: /adoption/',
      'features:',
      '  - title: 唯一事实源（SSOT）与确定性派生',
      '    details: 全部 24 章正文与 正式规则统一维护在 handbook/，自动生成 JSON 字典、英文速查、Agent Skill 引用切片与本静态站点。',
      '  - title: 静态检查与行为验收分离',
      '    details: 诚实区分 Ruff/mypy 精确 AST 诊断覆盖与运行期契约边界（外部校验、SQLite 事务与外键顺序、asyncio 取消、配置脱敏与 HTTP 412/409）。',
      '  - title: 完整下游落地配套',
      '    details: 提供新项目/公共库/存量渐进配置模板（configs/）、PyCharm & VS Code 集成指引（ide/）、下游 AI 指引（ai/）与可复用 Agent Skill（skills/）。',
      '---',
      '',
      '## 快速导航',
      '',
      `- **按角色阅读路径**：查看 [手册总览与 7 条阅读路径](/guide/)`,
      `- **基础体系与版本政策**：[凡例与冲突裁决](/guide/conventions) · [Python 版本策略与实测边界](/guide/version-policy) · [版本状态](/versioning)`,
      `- **全部正式规则**：共 **${rules.length}** 条（【强制】${levelCounts.mandatory} · 【推荐】${levelCounts.recommended} · 【参考】${levelCounts.reference}）→ [查看规则总目录](/rules/)`,
      `- **英文规则速查**：[English Rule Quick Reference](/en/rules)`,
      ''
    ].join('\n')
  );

  console.log(
    `Prepared VitePress site sources in ${path.relative(repoRoot, outDir)} ` +
      `(${chapterFiles.length} chapters, ${rules.length} rules).`
  );
}

main();
