import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitepress';
import { createMiniSearchConfig } from './search-tokenizer.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '../..');

function normalizeBasePath(input?: string): string {
  const trimmed = (input || '/modern-python-guidelines/').trim();
  const withLeading = trimmed.startsWith('/') ? trimmed : `/${trimmed}`;
  return withLeading.endsWith('/') ? withLeading : `${withLeading}/`;
}

const base = normalizeBasePath(process.env.VITEPRESS_BASE);

function gfmSlugify(str: string): string {
  return str
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, '')
    .replace(/\s+/g, '-');
}

interface RuleJsonEntry {
  id: string;
  title_zh: string;
  title_en: string;
  level: string;
  level_zh: string;
  chapter: { number: number; title_zh: string };
  scope: { python_scope: string };
  automation: { coverage: 'manual' | 'partial' };
}

interface RulesJsonDoc {
  handbook_version: string;
  rule_count: number;
  rules: RuleJsonEntry[];
}

function loadRulesSummary(): RulesJsonDoc {
  const jsonPath = path.join(repoRoot, 'generated', 'rules.json');
  return JSON.parse(fs.readFileSync(jsonPath, 'utf8')) as RulesJsonDoc;
}

function loadChapterItems(): { text: string; link: string }[] {
  const chaptersDir = path.join(repoRoot, 'handbook', 'chapters');
  return fs
    .readdirSync(chaptersDir)
    .filter((f) => f.endsWith('.md'))
    .sort()
    .map((file) => {
      const firstLine = fs
        .readFileSync(path.join(chaptersDir, file), 'utf8')
        .split(/\r?\n/, 1)[0]
        .replace(/^#\s+/, '')
        .trim();
      const slug = file.replace(/\.md$/, '');
      return { text: firstLine, link: `/chapters/${slug}` };
    });
}

const rulesDoc = loadRulesSummary();
const version = rulesDoc.handbook_version;
const chapterItems = loadChapterItems();
const ruleSidebarItems = rulesDoc.rules.map((r) => ({
  text: `${r.id}（${r.level_zh}）`,
  link: `/rules/${r.id}`
}));

export default defineConfig({
  // The build runs from the repository root. Keep VitePress's Markdown root
  // confined to the generated site sources so repository docs are not parsed
  // as pages with a different link base.
  root: path.resolve(__dirname, '..'),
  srcDir: './.src-generated',
  outDir: '../target/site-dist',
  cacheDir: '../target/site-cache',
  title: '现代 Python 开发手册（凌霄版）',
  description:
    `面向 Python 3.11–3.15 的现代工程规范体系，含 24 章中文手册、正式规则、工程配置与 AI 编码指南（${version}）`,
  head: [
    ['meta', { name: 'handbook-version', content: version }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}favicon.svg` }]
  ],
  base,
  cleanUrls: true,
  lastUpdated: false,
  ignoreDeadLinks: false,

  vite: {
    server: {
      fs: {
        allow: [repoRoot]
      }
    }
  },

  markdown: {
    anchor: {
      slugify: gfmSlugify
    }
  },

  locales: {
    root: {
      label: '简体中文',
      lang: 'zh-CN',
      themeConfig: {
        siteTitle: '现代 Python 开发手册（凌霄版）',
        nav: [
          { text: '24 章手册', link: '/guide/' },
          { text: `正式规则 (${rulesDoc.rule_count})`, link: '/rules/' },
          { text: '工程接入', link: '/adoption/' },
          { text: 'AI 编码', link: '/adoption/ai' },
          { text: 'English', link: '/en/' },
          {
            text: version,
            items: [
              { text: '手册版本与验证范围', link: '/versioning' },
              { text: '变更记录', link: '/changelog' },
              { text: 'Python 版本政策', link: '/guide/version-policy' },
              {
                text: 'GitHub 仓库',
                link: 'https://github.com/zhanglx-kiko/modern-python-guidelines'
              },
              {
                text: 'Apache-2.0 许可证',
                link: 'https://www.apache.org/licenses/LICENSE-2.0'
              }
            ]
          }
        ],
        sidebar: {
          '/rules/': [
            {
              text: `正式规则总览 (${rulesDoc.rule_count} 条)`,
              items: [{ text: '规则索引与分级视图', link: '/rules/' }, ...ruleSidebarItems]
            }
          ],
          '/adoption/': [
            {
              text: '工程配套与团队接入',
              items: [
                { text: '接入总览', link: '/adoption/' },
                { text: '下游配置模板（configs/）', link: '/adoption/configs' },
                { text: '框架与数据库验证', link: '/adoption/integrations' },
                { text: '下游 AI 指引模板（ai/）', link: '/adoption/ai' },
                { text: '开发与审核任务模板', link: '/adoption/tasks' },
                { text: 'AI 离线评测', link: '/adoption/evaluation' },
                { text: 'Agent Skill 入口（skills/）', link: '/adoption/skill' }
              ]
            }
          ],
          '/': [
            {
              text: '体系基础',
              items: [
                { text: '手册总览与阅读路径', link: '/guide/' },
                { text: '凡例、约束等级与冲突裁决', link: '/guide/conventions' },
                { text: 'Python 版本策略与验证范围', link: '/guide/version-policy' },
                { text: '手册版本与验证范围', link: '/versioning' },
                { text: '变更记录', link: '/changelog' }
              ]
            },
            {
              text: '基础与类型边界（第 1–9 章）',
              items: chapterItems.slice(0, 9)
            },
            {
              text: '资源、时间、并发与数据（第 10–16 章）',
              items: chapterItems.slice(9, 16)
            },
            {
              text: '架构、安全、Web 与 AI（第 17–24 章）',
              items: chapterItems.slice(16, 24)
            },
            {
              text: '规则与工程套件',
              items: [
                { text: `全部正式规则目录 (${rulesDoc.rule_count})`, link: '/rules/' },
                { text: '下游配置 / AI / Skill 接入', link: '/adoption/' }
              ]
            }
          ]
        },
        outline: {
          level: [2, 3],
          label: '本页目录'
        },
        docFooter: {
          prev: '上一页',
          next: '下一页'
        },
        darkModeSwitchLabel: '外观主题',
        sidebarMenuLabel: '目录导航',
        returnToTopLabel: '返回顶部',
        langMenuLabel: '切换语言',
        footer: {
          message: `Apache License 2.0 · 手册版本 ${version}`,
          copyright: '现代 Python 开发手册（凌霄版）· Modern Python Guidelines'
        }
      }
    },
    en: {
      label: 'English',
      lang: 'en-US',
      link: '/en/',
      title: 'Modern Python Guidelines (Lingxiao Edition)',
      description:
        `Modern Python (3.11–3.15) engineering guidelines with 24 handbook chapters, formal rules, Ruff/mypy/pytest templates and AI coding guidance (${version}).`,
      themeConfig: {
        siteTitle: 'Modern Python Guidelines',
        nav: [
          { text: 'Overview', link: '/en/' },
          { text: `${rulesDoc.rule_count} Rules`, link: '/en/rules' },
          { text: 'Chinese Handbook', link: '/guide/' },
          { text: 'AI Setup', link: '/adoption/ai' },
          { text: 'Adoption', link: '/adoption/' },
          { text: version, link: '/versioning' }
        ],
        sidebar: {
          '/en/': [
            {
              text: 'English Reference',
              items: [
                { text: 'Overview & Verification Matrix', link: '/en/' },
                {
                  text: `All ${rulesDoc.rule_count} Formal Rules (Auto-Generated)`,
                  link: '/en/rules'
                }
              ]
            },
            {
              text: 'Chinese Full Handbook (SSOT)',
              items: [
                { text: 'Handbook Navigation (24 Chapters)', link: '/guide/' },
                { text: `Formal Rule Pages (${rulesDoc.rule_count} Rules)`, link: '/rules/' },
                { text: 'Downstream Config / AI / Skill', link: '/adoption/' }
              ]
            }
          ]
        },
        outline: {
          level: [2, 3],
          label: 'On this page'
        },
        footer: {
          message: `Apache License 2.0 · Handbook version ${version}`,
          copyright: 'Modern Python Guidelines (Lingxiao Edition)'
        }
      }
    }
  },

  themeConfig: {
    i18nRouting: false,
    search: {
      provider: 'local',
      options: {
        detailedView: true,
        miniSearch: {
          options: createMiniSearchConfig().options
        },
        locales: {
          root: {
            translations: {
              button: {
                buttonText: '搜索文档',
                buttonAriaLabel: '搜索文档'
              },
              modal: {
                displayDetails: '显示详细摘要',
                noResultsText: '未找到匹配条款',
                resetButtonTitle: '清除查询条件',
                footer: {
                  selectText: '跳转',
                  navigateText: '切换',
                  closeText: '关闭'
                }
              }
            }
          },
          en: {
            translations: {
              button: {
                buttonText: 'Search',
                buttonAriaLabel: 'Search docs'
              }
            }
          }
        }
      }
    },
    socialLinks: [
      {
        icon: 'github',
        link: 'https://github.com/zhanglx-kiko/modern-python-guidelines'
      }
    ]
  }
});
