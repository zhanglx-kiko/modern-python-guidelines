#!/usr/bin/env node
/**
 * Deterministically prepares VitePress markdown pages inside site/.src-generated/
 * directly from repository Single Sources of Truth (handbook/, generated/, configs/, ai/, skills/).
 * Zero hand-copied handbook prose lives inside site/.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const siteDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(siteDir, '..');
const outDir = path.join(siteDir, '.src-generated');
const faviconSource = path.join(siteDir, '.vitepress', 'public', 'favicon.svg');
const repository = 'https://github.com/zhanglx-kiko/modern-python-guidelines';
const rulesJson = JSON.parse(readUtf8(path.join(repoRoot, 'generated', 'rules.json')));
const version = rulesJson.handbook_version;
const versionSource = fs.readFileSync(path.join(repoRoot, 'HANDBOOK_VERSION'), 'utf8');
if (typeof version !== 'string' ||
    !/^(?:Unreleased|(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2})$/.test(version) ||
    versionSource !== version + '\n') {
  throw new Error('Invalid or stale handbook version. Check HANDBOOK_VERSION and run python -m tools.generate.');
}
const sourceRef = version === 'Unreleased' ? 'main' : `v${version}`;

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
      if (resolved === 'CHANGELOG.md') return `${prefix}/changelog${hash}${suffix}`;
      if (resolved === 'handbook/conventions.md')
        return `${prefix}/guide/conventions${hash}${suffix}`;
      if (resolved === 'handbook/version-policy.md')
        return `${prefix}/guide/version-policy${hash}${suffix}`;
      if (resolved === 'generated/rules.en.md')
        return `${prefix}/en/rules${hash}${suffix}`;
      if (resolved === 'configs/README.md')
        return `${prefix}/adoption/configs${hash}${suffix}`;
      if (resolved === 'integrations/README.md')
        return `${prefix}/adoption/integrations${hash}${suffix}`;
      if (resolved === 'ai/tasks.md') return `${prefix}/adoption/tasks${hash}${suffix}`;
      if (resolved === 'ai/evaluation.md') return `${prefix}/adoption/evaluation${hash}${suffix}`;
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
      const view = cleanRel.endsWith('/') ? 'tree' : 'blob';
      return `${prefix}${repository}/${view}/${sourceRef}/${cleanRel}${hash}${suffix}`;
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

  const favicon = readUtf8(faviconSource);
  fs.rmSync(outDir, { recursive: true, force: true });
  writeUtf8(path.join(outDir, 'public', 'favicon.svg'), favicon);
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

  // 5. Adoption pages derived from configs/, ai/, skills/
  const adoptionMap = [
    ['configs/README.md', 'adoption/configs.md'],
    ['integrations/README.md', 'adoption/integrations.md'],
    ['ai/README.md', 'adoption/ai.md'],
    ['ai/tasks.md', 'adoption/tasks.md'],
    ['ai/evaluation.md', 'adoption/evaluation.md'],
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
      '先[读手册](/guide/)，也可以直接[查规则](/rules/)。业务项目从[五分钟接入 AI](/adoption/ai)开始，按需选用工程配置。维护本仓库时才需要执行完整验证。',
      '',
      '用仓库根目录的隔离环境运行 `python -m examples.replenishment examples/data/mixed.jsonl`。预期 2 行成功、3 行失败，退出码 3。[跟读五个案例](/guide/) · [复制任务模板](/adoption/tasks) · [离线评测](/adoption/evaluation)',
      '',
      '| 套件目录 | 用途说明 | 阅读入口 |',
      '| --- | --- | --- |',
      '| `configs/` | 新项目、公共库、存量渐进接入三类 `pyproject.toml` 与 `.editorconfig` 模板 | [查看下游配置模板](/adoption/configs) |',
      '| `ai/` | 下游业务仓库专用 `AGENTS.md`、`CLAUDE.md`、Cursor `.mdc` 与 Copilot 指引 | [查看下游 AI 模板](/adoption/ai) |',
      '| `skills/modern-python-guidelines/` | 可直接复用的渐进式披露 Agent Skill（引用切片自动派生） | [查看 Agent Skill](/adoption/skill) |',
      '| `integrations/` | 单独验证 Web 框架、事务与数据库并发行为 | [复现集成验证](/adoption/integrations) |',
      '| `.github/workflows/verify.yml` | 面向 Ubuntu、Windows、macOS 验证代码与手册，在 Ubuntu 上构建并校验文档站 | [查看版本与验证状态](/versioning) |',
      ''
    ].join('\n')
  );

  // 6. Versioning & Release Status page
  writeUtf8(
    path.join(outDir, 'changelog.md'),
    escapeVuePlaceholders(rewriteLinksForSite(
      readUtf8(path.join(repoRoot, 'CHANGELOG.md')), 'CHANGELOG.md'
    ))
  );
  writeUtf8(
    path.join(outDir, 'versioning.md'),
    [
      '# 手册版本与验证范围',
      '',
      '## 识别同版材料',
      '',
      `**手册版本** \`${version}\``,
      '',
      '[变更记录](/changelog) · [五分钟接入 AI](/adoption/ai) · [英文速查](/en/rules) · [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)',
      '',
      '手册版本取自仓库根目录的 `HANDBOOK_VERSION`，与 [Python 适用范围](/guide/version-policy)、开发验证工程和站点私有包各自的版本分开管理。版本标记本身不能证明已经发布或部署。',
      '',
      `本站的仓库文件链接指向 \`${sourceRef}\`。使用工作区材料时还要核对提交、本地改动与分发清单中的文件摘要。分支内容可能随时间变化，版本标签须在发布后核对。`,
      '',
      '## 验证范围',
      '',
      '| 维度 | 验证目标与证据 | 适用边界 |',
      '| --- | --- | --- |',
      '| CPython | 目标为 `3.11.18`、`3.12.16`、`3.13.18`、`3.14.11`、`3.15.3` 正式版及自由线程构建 `3.14.11t`。见 [Python 版本政策](/guide/version-policy) | `3.16` 开发版仅跟踪 |',
      '| 操作系统与远端 CI | 本地在 Windows 验证。按提交查看 [GitHub Actions](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml) 的 Windows、Ubuntu 和 macOS 作业 | 本地未实测 macOS。矩阵配置不证明作业已通过 |',
      '| Web 框架与数据库 | [独立集成验证](/adoption/integrations)覆盖 Django、FastAPI、Pydantic、SQLAlchemy、MySQL 与 PostgreSQL 的指定场景 | 生产鉴权、网络传输、异步 SQLAlchemy 会话和其他隔离级别需另验 |',
      '',
      '## 发布前检查清单',
      '',
      '1. 冻结候选并核对工作区新增文件，确认中英文入口、中文规则、派生字典和 Skill 同版。检查许可、敏感信息和授权范围。',
      '2. 逐个目标解释器从锁文件复现，保留真实诊断、完整测试统计、混合样本退出码与行结果。按提交核对远端 CI，列出缺证环境。',
      '3. 全新构建并核对导航、索引、手机宽度和子路径。先在候选中检查源码路径，发布后核对链接所用的分支或标签及对应文件。用[离线题组](/adoption/evaluation)抽查规则例外。',
      '4. 分别取得推送、Pages、版本号、标签和发布授权。若获准上线，记录可恢复的上一版产物和停止条件，上线后按实际地址复查搜索、资源和链接。',
      '',
      `完整操作见[发布与恢复清单](${repository}/blob/${sourceRef}/RELEASE.md)。`,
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
      `  text: Lingxiao Edition (${version})`,
      '  tagline: A complete Python 3.11–3.15 engineering handbook for developers and reviewers. Explore everyday decisions, version differences and ways to test your code.',
      '  actions:',
      '    - theme: brand',
      '      text: Read the 24 Chapters in Chinese',
      '      link: /guide/',
      '    - theme: alt',
      `      text: Browse All ${rules.length} Rules in English`,
      '      link: /en/rules',
      '    - theme: alt',
      '      text: AI Coding and Review',
      '      link: /adoption/ai',
      '    - theme: alt',
      '      text: Examples and Settings',
      '      link: /adoption/',
      'features:',
      '  - title: Find a chapter',
      '    details: Choose one of seven reading paths or start with a question about shared lists, invalid records or rounding money.',
      '    link: /guide/',
      '    linkText: Explore the reading paths',
      '  - title: Check verification results',
      '    details: The matrix targets CPython 3.11–3.15 and a free-threaded 3.14 build. Check results by platform and revision. Framework and database tests run separately.',
      '    link: /versioning',
      '    linkText: View verification scope',
      '  - title: Review a change',
      '    details: Look up each rule by ID. Check the authoritative Chinese text for scope, exceptions, examples and tests. AI assistants can retrieve individual clauses.',
      '    link: /en/rules',
      '    linkText: Look up a rule',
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
      `  text: 凌霄版（${version}）`,
      '  tagline: 面向开发者和评审者的完整 Python 工程手册。结合日常问题和可运行案例，讲解 Python 3.11–3.15 的写法、取舍和验证方法。',
      '  actions:',
      '    - theme: brand',
      '      text: 开始阅读 24 章手册',
      '      link: /guide/',
      '    - theme: alt',
      '      text: 五分钟接入 AI 编码与审查',
      '      link: /adoption/ai',
      '    - theme: alt',
      '      text: 验证示例与选用配置',
      '      link: /adoption/',
      'features:',
      '  - title: 排查日常问题',
      '    details: 两次调用为什么共享列表？导入遇到坏行该不该继续？逐行算税和汇总算税为什么差一分钱？从问题直接进入相关章节。',
      '    link: /guide/#按日常问题查阅',
      '    linkText: 按问题查阅',
      '  - title: 跟着案例做验证',
      '    details: 从补货单导入到订单对账，跟踪坏行、丢失回执、库存竞争、任务取消和人工审批，核对每一步的预期结果。',
      '    link: /guide/#跟一张补货单走完五个故障场景',
      '    linkText: 查看五个故障场景',
      '  - title: 评审一次改动',
      '    details: 按规则 ID 查中文正式条款、适用条件和例外。对照正反例和行为测试，分清工具能检查的部分与需要人工判断的部分。',
      '    link: /rules/',
      '    linkText: 查阅正式规则',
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
