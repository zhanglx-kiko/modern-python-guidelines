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
const chapterItems = loadChapterItems();
const ruleSidebarItems = rulesDoc.rules.map((r) => ({
  text: `${r.id}（${r.level_zh}）`,
  link: `/rules/${r.id}`
}));

export default defineConfig({
  srcDir: './.src-generated',
  outDir: '../target/site-dist',
  cacheDir: '../target/site-cache',
  title: '现代 Python 开发手册（凌霄版）',
  description:
    '面向 Python 3.11–3.15 的现代工程规范体系：24 章中文手册、正式规则、Ruff/mypy/pytest 门禁模板与 AI Coding Agent 协同套件（Unreleased）',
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
          { text: '24 章手册', link: '/chapters/01-naming-and-formatting' },
          { text: `正式规则 (${rulesDoc.rule_count})`, link: '/rules/' },
          { text: '工程接入', link: '/adoption/' },
          { text: '版本与验证', link: '/versioning' },
          { text: 'English', link: '/en/' },
          {
            text: 'Unreleased',
            items: [
              { text: '版本定位与发布策略', link: '/versioning' },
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
                { text: 'IDE 集成总览（ide/）', link: '/adoption/ide' },
                { text: 'PyCharm 集成指引', link: '/adoption/pycharm' },
                { text: 'VS Code 集成指引', link: '/adoption/vscode' },
                { text: '下游 AI 指引模板（ai/）', link: '/adoption/ai' },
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
                { text: '版本状态与未来规划', link: '/versioning' }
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
                { text: '下游配置 / IDE / AI / Skill 接入', link: '/adoption/' }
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
          message: '基于 Apache License 2.0 发布（当前状态：Unreleased）',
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
        'Executable modern Python (3.11–3.15) engineering guidelines: 24 handbook chapters, formal rules, Ruff/mypy/pytest templates, and AI coding guardrails (Unreleased).',
      themeConfig: {
        siteTitle: 'Modern Python Guidelines',
        nav: [
          { text: 'Overview', link: '/en/' },
          { text: `Rule Reference (${rulesDoc.rule_count})`, link: '/en/rules' },
          { text: 'Chinese Handbook', link: '/guide/' },
          { text: 'Adoption Kits', link: '/adoption/' }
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
                { text: 'Downstream Config / IDE / AI / Skill', link: '/adoption/' }
              ]
            }
          ]
        },
        outline: {
          level: [2, 3],
          label: 'On this page'
        },
        footer: {
          message: 'Released under Apache License 2.0 (Status: Unreleased)',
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
                buttonText: '搜索规则 ID 或关键字（如 PY-FUN-001、外键、asyncio）',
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
                buttonText: 'Search rule IDs or topics (e.g. PY-DBT-001, Decimal)',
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
