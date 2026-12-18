// Modern Python Guidelines (Lingxiao Edition) — Local Search Tokenizer
// Supports PY-XXX-NNN / PYXXXNNN rule IDs, Ruff/mypy diagnostic codes, CJK bigrams, and English identifiers.

const RULE_ID_RE = /^py-([a-z]{3})-(\d{3})$/;
const COMPACT_RULE_ID_RE = /^py([a-z]{3})(\d{3})$/;
const RAW_TOKEN_PATTERN =
  /PY-[A-Za-z]{3}-\d{3}(?![A-Za-z0-9])|[A-Za-z][A-Za-z0-9_-]*|[0-9]+|\p{Script=Han}+/gu;
const CJK_RUN_PATTERN = /^\p{Script=Han}+$/u;
const COMPOUND_CJK_RE =
  /可变默认参数|延迟绑定|浅拷贝|深拷贝|不可变对象|一次性迭代器|异常链|配置脱敏|日志脱敏|结构化并发|取消传播|外键约束|原子回滚|幂等键|乐观锁|单调时钟|逐行舍入|汇总舍入|自由线程|虚假绿灯|路径穿越|流式分批/g;

function normalizeSynonyms(text) {
  let out = text;
  if (/默认参数/.test(text)) out += ' mutable default';
  if (/取消信号|取消传播/.test(text)) out += ' CancelledError';
  if (/外键/.test(text)) out += ' foreign_keys';
  if (/脱敏/.test(text)) out += ' redaction';
  if (/幂等/.test(text)) out += ' idempotency';
  if (/舍入/.test(text)) out += ' quantize rounding';
  return out;
}

function extractAsciiSubtokens(origToken) {
  const sub = new Set();
  const split = origToken
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .replace(/([A-Za-z])(\d)/g, '$1 $2')
    .replace(/(\d)([A-Za-z])/g, '$1 $2');
  for (const part of split.toLowerCase().split(/[\s_-]+/).filter(Boolean)) {
    sub.add(part);
  }
  return [...sub];
}

export function indexTokenize(text) {
  if (!text) return [];
  const normalized = normalizeSynonyms(text);
  const matches = normalized.match(RAW_TOKEN_PATTERN);
  if (!matches) return [];
  const tokens = [];

  for (const comp of normalized.matchAll(COMPOUND_CJK_RE)) {
    tokens.push(comp[0]);
  }

  for (const orig of matches) {
    const lower = orig.toLowerCase();
    if (CJK_RUN_PATTERN.test(lower)) {
      for (let i = 0; i < lower.length; i++) {
        tokens.push(lower[i]);
        if (i + 1 < lower.length) {
          tokens.push(lower.slice(i, i + 2));
        }
      }
    } else if (RULE_ID_RE.test(lower)) {
      const m = lower.match(RULE_ID_RE);
      const compact = `py${m[1]}${m[2]}`;
      tokens.push(lower, compact, m[1], `${m[1]}-${m[2]}`);
    } else {
      tokens.push(lower);
      for (const part of extractAsciiSubtokens(orig)) {
        if (part !== lower) tokens.push(part);
      }
    }
  }
  return tokens;
}

export function queryTokenize(text) {
  if (!text) return [];
  const matches = text.match(RAW_TOKEN_PATTERN);
  if (!matches) return [];
  const tokens = [];

  for (const orig of matches) {
    const lower = orig.toLowerCase();
    if (CJK_RUN_PATTERN.test(lower)) {
      const stem = lower.length >= 3 && lower.endsWith('性') ? lower.slice(0, -1) : lower;
      if (COMPOUND_CJK_RE.test(stem)) {
        COMPOUND_CJK_RE.lastIndex = 0;
        tokens.push(stem);
      } else if (stem.length === 1) {
        tokens.push(stem);
      } else if (stem.length <= 3) {
        for (let i = 0; i + 1 < stem.length; i++) {
          tokens.push(stem.slice(i, i + 2));
        }
      } else {
        for (let i = 0; i + 1 < stem.length; i += 2) {
          tokens.push(stem.slice(i, i + 2));
        }
        if (stem.length % 2 === 1) {
          tokens.push(stem.slice(-2));
        }
      }
    } else if (RULE_ID_RE.test(lower) || COMPACT_RULE_ID_RE.test(lower)) {
      tokens.push(lower);
    } else if (lower.includes('-') || lower.includes('_')) {
      tokens.push(lower);
      for (const p of lower.split(/[-_]+/).filter(Boolean)) {
        if (p !== lower) tokens.push(p);
      }
    } else {
      tokens.push(lower);
    }
  }
  return tokens;
}

export function boostAuthoritativeDocs(documentId, term) {
  if (/^py-?[a-z]{3}-?\d{3}$/i.test(term)) {
    if (documentId.includes('/rules/PY-')) return 4.0;
    if (documentId.includes('/en/rules')) return 2.5;
  }
  if (documentId.includes('/rules/PY-')) return 2.2;
  if (documentId.includes('/chapters/')) return 1.8;
  return 1.0;
}

function normalizeSearchTitle(title) {
  return title.replaceAll(' &amp; ', ' & ');
}

export function createMiniSearchConfig() {
  return {
    options: {
      tokenize: indexTokenize,
      extractField(document, field) {
        if (field === 'title') return normalizeSearchTitle(document.title);
        if (field === 'titles') return document.titles.map(normalizeSearchTitle);
        return document[field];
      }
    },
    searchOptions: {
      tokenize: queryTokenize,
      combineWith: 'AND',
      fuzzy: false,
      prefix: (term, index, terms) =>
        Array.isArray(terms) &&
        index === terms.length - 1 &&
        /^[a-z0-9_-]{2,}$/i.test(term),
      boost: { title: 2.5, titles: 1.5, text: 1 },
      boostDocument: boostAuthoritativeDocs
    }
  };
}
