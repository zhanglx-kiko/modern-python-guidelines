"""Single-source-of-truth rule parser and validator shared across tools.

Loaded by both ``tools.generate`` and ``tools.check_diagnostics`` without circular
dependencies so business-rule diagnostic mappings live exclusively in
``handbook/rules/*.md``.
"""

from __future__ import annotations

import ast
import datetime
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from tools._common import (
    ensure_repo_relative_path,
    extract_symbol_source,
    find_bare_except_spans,
    find_call_argument_spans_in_function,
    find_fixture_spans,
    find_function_def_spans,
    find_mutable_default_spans,
    find_none_comparison_spans,
    read_utf8_text,
)

RULE_ID_RE = re.compile(r"^PY-[A-Z]{3}-\d{3}$")
PY_VERSION_RE = re.compile(r"^(\d+)\.(\d+)$")
H2_RE = re.compile(r"^##\s+(.+)$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
SYNC_CODE_RE = re.compile(r"^<!--\s*sync-code:\s*([^#\s]+)#([^\s]+)\s*-->$")
ILLUSTRATIVE_RE = re.compile(r"^<!--\s*illustrative-snippet:\s*(.+?)\s*-->$")
_DEF_OR_CLASS_LINE_RE = re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+[A-Za-z_]\w*\b")

ALLOWED_EXAMPLE_FENCE_LANGS: frozenset[str] = frozenset({"python"})

VALID_LEVELS: dict[str, str] = {
    "mandatory": "强制",
    "recommended": "推荐",
    "reference": "参考",
}

LEVEL_EN: dict[str, str] = {
    "mandatory": "Mandatory",
    "recommended": "Recommended",
    "reference": "Reference",
}

VALID_COVERAGES: frozenset[str] = frozenset({"full", "partial", "manual"})
VALID_CONFIG_STATUSES: frozenset[str] = frozenset(
    {"configured", "candidate", "not_applicable"}
)
SUPPORTED_DIAGNOSTIC_TOOLS: frozenset[str] = frozenset({"ruff", "mypy"})
VALID_DIAGNOSTIC_LOCATIONS: frozenset[str] = frozenset(
    {
        "def_header",
        "default_value",
        "call",
        "none_comparison",
        "bare_except",
        "loop_capture",
        "naive_now",
        "raise_without_from",
        "star_import",
    }
)
# Generic tool+code to allowed AST diagnostic location constraints (never keyed by rule ID).
DIAGNOSTIC_LOCATION_BY_CODE: dict[tuple[str, str], frozenset[str]] = {
    ("ruff", "B023"): frozenset({"loop_capture"}),
    ("ruff", "B904"): frozenset({"raise_without_from"}),
    ("ruff", "DTZ005"): frozenset({"naive_now"}),
    ("ruff", "F403"): frozenset({"star_import"}),
    ("ruff", "B006"): frozenset({"default_value"}),
    ("ruff", "E711"): frozenset({"none_comparison"}),
    ("ruff", "E722"): frozenset({"bare_except"}),
    ("mypy", "arg-type"): frozenset({"call"}),
    ("mypy", "no-untyped-def"): frozenset({"def_header"}),
}
VALID_EXTERNAL_SOURCE_KINDS: frozenset[str] = frozenset(
    {
        "python-language-reference",
        "python-stdlib-docs",
        "typing-spec",
        "pep",
        "tool-docs",
        "style-guide",
    }
)
VALID_SOURCE_KINDS: frozenset[str] = VALID_EXTERNAL_SOURCE_KINDS | {"lingxiao-decision"}

# Controlled 24-chapter catalog synchronized with handbook/README.md.
CHAPTER_CATALOG: dict[int, tuple[str, str]] = {
    1: ("第1章 命名、布局与格式", "Chapter 1 · Naming, Layout, and Formatting"),
    2: ("第2章 模块、导入与文档字符串", "Chapter 2 · Modules, Imports, and Docstrings"),
    3: (
        "第3章 对象模型、数据类型与引用语义",
        "Chapter 3 · Object Model, Data Types, and Reference Semantics",
    ),
    4: (
        "第4章 集合、迭代器与生成器",
        "Chapter 4 · Collections, Iterators, and Generators",
    ),
    5: (
        "第5章 函数、参数与调用语义",
        "Chapter 5 · Functions, Parameters, and Call Semantics",
    ),
    6: (
        "第6章 类、数据模型与组合设计",
        "Chapter 6 · Classes, Data Models, and Composition",
    ),
    7: (
        "第7章 类型注解与公共接口",
        "Chapter 7 · Type Annotations and Public Interfaces",
    ),
    8: (
        "第8章 类型收窄与输入校验",
        "Chapter 8 · Type Narrowing and Input Validation",
    ),
    9: ("第9章 异常处理与错误模型", "Chapter 9 · Exception Handling and Error Models"),
    10: (
        "第10章 日志、上下文与资源生命周期",
        "Chapter 10 · Logging, Context, and Resource Lifecycles",
    ),
    11: (
        "第11章 文件、路径、编码与序列化",
        "Chapter 11 · Files, Paths, Encoding, and Serialization",
    ),
    12: ("第12章 时间、数值与精度", "Chapter 12 · Time, Numbers, and Precision"),
    13: (
        "第13章 线程、进程与共享状态",
        "Chapter 13 · Threads, Processes, and Shared State",
    ),
    14: (
        "第14章 异步编程与结构化并发",
        "Chapter 14 · Async Programming and Structured Concurrency",
    ),
    15: (
        "第15章 网络请求与外部调用",
        "Chapter 15 · Networking and External Calls",
    ),
    16: (
        "第16章 数据库、事务与缓存一致性",
        "Chapter 16 · Databases, Transactions, and Cache Consistency",
    ),
    17: (
        "第17章 项目结构与模块边界",
        "Chapter 17 · Project Structure and Module Boundaries",
    ),
    18: (
        "第18章 环境、包管理与构建发布",
        "Chapter 18 · Environments, Packaging, and Release",
    ),
    19: (
        "第19章 测试与工程质量门禁",
        "Chapter 19 · Testing and Quality Gates",
    ),
    20: (
        "第20章 安全编码及配置管理",
        "Chapter 20 · Secure Coding and Configuration Management",
    ),
    21: (
        "第21章 Web API 与框架实践",
        "Chapter 21 · Web APIs and Framework Practices",
    ),
    22: (
        "第22章 数据工程、性能与内存",
        "Chapter 22 · Data Engineering, Performance, and Memory",
    ),
    23: (
        "第23章 AI 应用工程实践",
        "Chapter 23 · AI Application Engineering",
    ),
    24: (
        "第24章 AI Coding Agent 协同规约",
        "Chapter 24 · AI Coding Agent Collaboration",
    ),
}

CHAPTER_FILES: dict[int, str] = {
    1: "handbook/chapters/01-naming-and-formatting.md",
    2: "handbook/chapters/02-imports-and-docstrings.md",
    3: "handbook/chapters/03-object-model-and-references.md",
    4: "handbook/chapters/04-collections-and-iterators.md",
    5: "handbook/chapters/05-functions-and-call-semantics.md",
    6: "handbook/chapters/06-classes-and-data-models.md",
    7: "handbook/chapters/07-type-annotations-and-interfaces.md",
    8: "handbook/chapters/08-narrowing-and-input-validation.md",
    9: "handbook/chapters/09-exceptions-and-error-models.md",
    10: "handbook/chapters/10-logging-context-and-resources.md",
    11: "handbook/chapters/11-files-encoding-and-serialization.md",
    12: "handbook/chapters/12-time-numbers-and-precision.md",
    13: "handbook/chapters/13-threads-processes-and-state.md",
    14: "handbook/chapters/14-async-and-structured-concurrency.md",
    15: "handbook/chapters/15-networking-and-external-calls.md",
    16: "handbook/chapters/16-databases-transactions-and-cache.md",
    17: "handbook/chapters/17-project-structure-and-boundaries.md",
    18: "handbook/chapters/18-environments-packaging-and-release.md",
    19: "handbook/chapters/19-testing-and-quality-gates.md",
    20: "handbook/chapters/20-security-and-configuration.md",
    21: "handbook/chapters/21-web-apis-and-frameworks.md",
    22: "handbook/chapters/22-data-performance-and-memory.md",
    23: "handbook/chapters/23-ai-application-engineering.md",
    24: "handbook/chapters/24-ai-coding-agents.md",
}

REQUIRED_SECTIONS: tuple[str, ...] = (
    "规则元数据",
    "规则正文",
    "设计理由",
    "违规反例",
    "合规正例",
    "适用边界与例外",
    "检查工具与覆盖边界",
    "对应自动化测试",
    "权威来源",
)


class RuleValidationError(ValueError):
    """Raised when rule source-of-truth Markdown or metadata fails validation."""


@dataclass(frozen=True, slots=True)
class ToolMapping:
    tool: str
    codes: tuple[str, ...]
    config_status: str
    diagnostic_fixture: str | None
    diagnostic_symbol: str | None
    diagnostic_location: str | None
    diagnostic_callee: str | None
    expected_count: int | None
    scope_note_zh: str
    scope_note_en: str

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "tool": self.tool,
            "codes": list(self.codes),
            "config_status": self.config_status,
            "scope_note_zh": self.scope_note_zh,
            "scope_note_en": self.scope_note_en,
        }
        if self.diagnostic_fixture is not None:
            data["diagnostic_fixture"] = self.diagnostic_fixture
        if self.diagnostic_symbol is not None:
            data["diagnostic_symbol"] = self.diagnostic_symbol
        if self.diagnostic_location is not None:
            data["diagnostic_location"] = self.diagnostic_location
        if self.diagnostic_callee is not None:
            data["diagnostic_callee"] = self.diagnostic_callee
        if self.expected_count is not None:
            data["expected_count"] = self.expected_count
        return data


@dataclass(frozen=True, slots=True)
class ExampleRef:
    path: str
    symbol: str
    description_zh: str
    description_en: str
    sync_in_doc: bool = True

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "symbol": self.symbol,
            "description_zh": self.description_zh,
            "description_en": self.description_en,
            "sync_in_doc": self.sync_in_doc,
        }


@dataclass(frozen=True, slots=True)
class TestRef:
    __test__: ClassVar[bool] = False

    path: str
    symbol: str
    description_zh: str

    def to_dict(self) -> dict[str, str]:
        return {
            "path": self.path,
            "symbol": self.symbol,
            "description_zh": self.description_zh,
        }


@dataclass(frozen=True, slots=True)
class SourceRef:
    title: str
    kind: str
    verified_date: str
    note_zh: str
    url: str | None = None
    ref: str | None = None

    def to_dict(self) -> dict[str, str]:
        data: dict[str, str] = {
            "title": self.title,
            "kind": self.kind,
            "verified_date": self.verified_date,
            "note_zh": self.note_zh,
        }
        if self.url is not None:
            data["url"] = self.url
        if self.ref is not None:
            data["ref"] = self.ref
        return data


@dataclass(frozen=True, slots=True)
class AgentRouting:
    """Machine-readable routing hints for AI agents."""

    priority: int
    trigger_terms: tuple[str, ...]
    preflight_zh: tuple[str, ...]
    required_evidence_zh: tuple[str, ...]
    stop_conditions_zh: tuple[str, ...]
    human_decision_zh: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "priority": self.priority,
            "trigger_terms": list(self.trigger_terms),
            "preflight_zh": list(self.preflight_zh),
            "required_evidence_zh": list(self.required_evidence_zh),
            "stop_conditions_zh": list(self.stop_conditions_zh),
            "human_decision_zh": list(self.human_decision_zh),
        }


@dataclass(frozen=True, slots=True)
class RuleSpec:
    rule_id: str
    source_path: str
    title_zh: str
    title_en: str
    level: str
    level_zh: str
    chapter_number: int
    chapter_zh: str
    chapter_en: str
    python_scope: str
    min_python: str
    max_target_python: str
    applicability_zh: str
    applicability_en: str
    summary_en: str
    requirement_zh: str
    exceptions_zh: str
    verified_date: str
    coverage: str
    requires_human_review: bool
    not_covered_zh: tuple[str, ...]
    not_covered_en: tuple[str, ...]
    tools: tuple[ToolMapping, ...]
    compliant_examples: tuple[ExampleRef, ...]
    violation_examples: tuple[ExampleRef, ...]
    behavior_tests: tuple[TestRef, ...]
    sources: tuple[SourceRef, ...]
    agent: AgentRouting

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.rule_id,
            "source_path": self.source_path,
            "title_zh": self.title_zh,
            "title_en": self.title_en,
            "level": self.level,
            "level_zh": self.level_zh,
            "level_en": LEVEL_EN[self.level],
            "chapter": {
                "number": self.chapter_number,
                "title_zh": self.chapter_zh,
                "title_en": self.chapter_en,
            },
            "scope": {
                "python_scope": self.python_scope,
                "min_python": self.min_python,
                "max_target_python": self.max_target_python,
                "applicability_zh": self.applicability_zh,
                "applicability_en": self.applicability_en,
            },
            "summary_en": self.summary_en,
            "verified_date": self.verified_date,
            "automation": {
                "coverage": self.coverage,
                "requires_human_review": self.requires_human_review,
                "tools": [item.to_dict() for item in self.tools],
                "not_covered_zh": list(self.not_covered_zh),
                "not_covered_en": list(self.not_covered_en),
            },
            "agent": self.agent.to_dict(),
            "examples": {
                "compliant": [item.to_dict() for item in self.compliant_examples],
                "violations": [item.to_dict() for item in self.violation_examples],
            },
            "behavior_tests": [item.to_dict() for item in self.behavior_tests],
            "sources": [item.to_dict() for item in self.sources],
        }


def _require_non_empty_str(mapping: dict[str, object], key: str, ctx: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise RuleValidationError(f"{ctx}: field '{key}' must be a non-empty string")
    return value.strip()


def _parse_iso_calendar_date(raw_date: str, ctx: str, field: str) -> str:
    if len(raw_date) != 10:
        raise RuleValidationError(
            f"{ctx}: {field} {raw_date!r} must be a valid YYYY-MM-DD calendar date"
        )
    try:
        datetime.date.fromisoformat(raw_date)
    except ValueError as exc:
        raise RuleValidationError(
            f"{ctx}: {field} {raw_date!r} is not a valid calendar date: {exc}"
        ) from exc
    return raw_date


def _parse_py_minor(version_str: str, ctx: str, field: str) -> tuple[int, int]:
    match = PY_VERSION_RE.match(version_str)
    if not match:
        raise RuleValidationError(
            f"{ctx}: {field} {version_str!r} must match MAJOR.MINOR (e.g. '3.11')"
        )
    return int(match.group(1)), int(match.group(2))


def _require_str_list(
    mapping: dict[str, object],
    key: str,
    ctx: str,
    *,
    allow_empty: bool = False,
) -> tuple[str, ...]:
    value = mapping.get(key)
    if not isinstance(value, list):
        raise RuleValidationError(f"{ctx}: field '{key}' must be a list of strings")
    result: list[str] = []
    for idx, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise RuleValidationError(
                f"{ctx}: field '{key}[{idx}]' must be a non-empty string"
            )
        result.append(item.strip())
    if not allow_empty and not result:
        raise RuleValidationError(f"{ctx}: field '{key}' must not be empty")
    return tuple(result)


def _parse_agent_routing(
    raw: object,
    *,
    rel_source: str,
    rule_id: str,
    title_zh: str,
    chapter_zh: str,
    level: str,
    requires_human_review: bool,
    coverage: str,
) -> AgentRouting:
    """Parse the AI routing contract attached to a formal rule."""
    if not isinstance(raw, dict):
        raise RuleValidationError(f"{rel_source}: missing [agent] table")

    priority = raw.get("priority")
    if type(priority) is not int or priority not in {1, 2, 3}:
        raise RuleValidationError(
            f"{rel_source}: agent.priority must be integer 1, 2, or 3"
        )
    expected_priority = {"mandatory": 1, "recommended": 2, "reference": 3}[level]
    if priority != expected_priority:
        raise RuleValidationError(
            f"{rel_source}: agent.priority {priority} does not match level {level!r} "
            f"(expected {expected_priority})"
        )

    trigger_terms = _require_str_list(raw, "trigger_terms", rel_source)
    if not trigger_terms:
        raise RuleValidationError(
            f"{rel_source}: agent.trigger_terms must not be empty"
        )
    required_terms = {rule_id, title_zh, chapter_zh}
    if not required_terms.issubset(trigger_terms):
        missing = sorted(required_terms.difference(trigger_terms))
        raise RuleValidationError(
            f"{rel_source}: agent.trigger_terms missing canonical terms {missing!r}"
        )

    preflight = _require_str_list(raw, "preflight_zh", rel_source)
    evidence = _require_str_list(raw, "required_evidence_zh", rel_source)
    stops = _require_str_list(raw, "stop_conditions_zh", rel_source)
    human = _require_str_list(raw, "human_decision_zh", rel_source)
    if not preflight or not evidence or not stops or not human:
        raise RuleValidationError(
            f"{rel_source}: agent preflight/evidence/stop/human lists must not be empty"
        )
    if requires_human_review and not human:
        raise RuleValidationError(
            f"{rel_source}: human review rules require agent.human_decision_zh"
        )
    if coverage == "manual" and not any(
        "运行" in item or "测试" in item for item in evidence
    ):
        raise RuleValidationError(
            f"{rel_source}: manual rules require agent evidence to mention runtime/test evidence"
        )

    return AgentRouting(
        priority=priority,
        trigger_terms=trigger_terms,
        preflight_zh=preflight,
        required_evidence_zh=evidence,
        stop_conditions_zh=stops,
        human_decision_zh=human,
    )


def _require_dict_list(
    mapping: dict[str, object],
    key: str,
    ctx: str,
    *,
    allow_empty: bool = False,
) -> list[dict[str, object]]:
    value = mapping.get(key)
    if value is None and allow_empty:
        return []
    if not isinstance(value, list):
        raise RuleValidationError(f"{ctx}: field '{key}' must be a list of tables")
    items: list[dict[str, object]] = []
    for idx, elem in enumerate(value):
        if not isinstance(elem, dict):
            raise RuleValidationError(f"{ctx}: field '{key}[{idx}]' must be a table")
        items.append(elem)
    if not allow_empty and not items:
        raise RuleValidationError(f"{ctx}: field '{key}' must not be empty")
    return items


def _split_sections(markdown_text: str) -> tuple[str, dict[str, str]]:
    lines = markdown_text.splitlines()
    h1_line = ""
    sections: dict[str, list[str]] = {}
    current_section: str | None = None
    fence: str | None = None

    for line in lines:
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker
            elif (
                marker[0] == fence[0]
                and len(marker) >= len(fence)
                and line.strip() == marker
            ):
                fence = None
            if current_section is not None:
                sections[current_section].append(line)
            continue

        if fence is None:
            if not h1_line and line.startswith("# "):
                h1_line = line
                continue
            h2_match = H2_RE.match(line)
            if h2_match:
                heading = h2_match.group(1).strip()
                if heading in sections:
                    raise RuleValidationError(f"Duplicate H2 section: {heading!r}")
                current_section = heading
                sections[current_section] = []
                continue

        if current_section is not None:
            sections[current_section].append(line)

    return h1_line, {k: "\n".join(v).strip() for k, v in sections.items()}


def _extract_toml_metadata(section_text: str, ctx: str) -> dict[str, object]:
    blocks: list[str] = []
    lines = section_text.splitlines()
    in_toml = False
    buf: list[str] = []
    fence_marker = ""

    for line in lines:
        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            info = fence_match.group(2).strip().lower()
            if not in_toml and info == "toml":
                in_toml = True
                fence_marker = marker
                buf = []
                continue
            if (
                in_toml
                and marker[0] == fence_marker[0]
                and len(marker) >= len(fence_marker)
                and line.strip() == marker
            ):
                blocks.append("\n".join(buf))
                in_toml = False
                fence_marker = ""
                buf = []
                continue
        if in_toml:
            buf.append(line)

    if len(blocks) != 1:
        raise RuleValidationError(
            f"{ctx}: expected exactly 1 fenced toml block in '## 规则元数据', "
            f"found {len(blocks)}"
        )

    try:
        parsed = tomllib.loads(blocks[0])
    except tomllib.TOMLDecodeError as exc:
        raise RuleValidationError(f"{ctx}: invalid TOML metadata: {exc}") from exc

    if not isinstance(parsed, dict):
        raise RuleValidationError(f"{ctx}: TOML metadata must decode to a table")
    return parsed


def _verify_code_reference(
    repo_root: Path,
    rel_path: str,
    symbol: str,
    ctx: str,
    *,
    allowed_prefixes: tuple[str, ...],
    location: str | None = None,
) -> Path:
    try:
        target = ensure_repo_relative_path(rel_path, repo_root, ctx)
    except ValueError as exc:
        raise RuleValidationError(str(exc)) from exc

    if not any(rel_path.startswith(prefix) for prefix in allowed_prefixes):
        raise RuleValidationError(
            f"{ctx}: path {rel_path!r} must reside under one of {allowed_prefixes}"
        )
    if not target.is_file():
        raise RuleValidationError(f"{ctx}: referenced file does not exist: {rel_path}")
    try:
        if location == "star_import":
            find_fixture_spans(target, symbol, location)
        else:
            extract_symbol_source(target, symbol)
    except (KeyError, ValueError, SyntaxError) as exc:
        raise RuleValidationError(
            f"{ctx}: referenced symbol {symbol!r} invalid in {rel_path}: {exc}"
        ) from exc
    return target


def _verify_section_code_sync(
    section_name: str,
    section_text: str,
    declared_examples: tuple[ExampleRef, ...],
    repo_root: Path,
    ctx: str,
) -> None:
    """Enforce uniform code-fence synchronization for example sections.

    Rules enforced (P2-03):
    1. Every fenced code block inside ``## 合规正例`` or ``## 违规反例`` must use
       backtick fences with an authorized language tag (`` ```python ``). Unlabeled
       fences, ``py`` aliases, tilde fences, or other unauthorized tags fail immediately.
    2. Every fence must be immediately preceded by ``<!-- sync-code: path#symbol -->``
       or ``<!-- illustrative-snippet: reason -->``. Unmarked blocks fail immediately.
    3. Every ``sync-code`` block must match its AST-extracted source verbatim AND
       correspond to an example declared in the matching metadata section.
    4. Every declared example with ``sync_in_doc=True`` must appear as a synced block
       in the matching section.
    5. ``illustrative-snippet`` is strictly restricted to incomplete explanatory
       fragments (expressions, calls, partial lines) and must NOT contain any
       complete function, async function, or class definition regardless of its name.
    """
    lines = section_text.splitlines()
    declared_map = {(ex.path, ex.symbol): ex for ex in declared_examples}
    synced_pairs: set[tuple[str, str]] = set()

    idx = 0
    while idx < len(lines):
        fence_match = FENCE_RE.match(lines[idx])
        if not fence_match:
            idx += 1
            continue

        marker = fence_match.group(1)
        lang_raw = fence_match.group(2).strip()
        lang = lang_raw.lower()
        open_line = idx
        idx += 1
        block_lines: list[str] = []
        while idx < len(lines):
            close_match = FENCE_RE.match(lines[idx])
            if (
                close_match
                and close_match.group(1)[0] == marker[0]
                and len(close_match.group(1)) >= len(marker)
                and lines[idx].strip() == close_match.group(1)
            ):
                break
            block_lines.append(lines[idx])
            idx += 1
        if idx >= len(lines):
            raise RuleValidationError(
                f"{ctx} [{section_name}]: unclosed code fence starting near line {open_line + 1}"
            )
        idx += 1

        if not marker.startswith("`"):
            raise RuleValidationError(
                f"{ctx} [{section_name}]: tilde code fence ({marker!r}) near line "
                f"{open_line + 1} is not authorized; use ```python with a sync-code "
                "or illustrative-snippet marker"
            )
        if lang not in ALLOWED_EXAMPLE_FENCE_LANGS:
            raise RuleValidationError(
                f"{ctx} [{section_name}]: unauthorized or unlabeled code fence "
                f"language {lang_raw!r} near line {open_line + 1}; only fenced "
                "```python blocks with <!-- sync-code: path#symbol --> or "
                "<!-- illustrative-snippet: reason --> are allowed in example sections"
            )

        # Look backward for the immediately preceding non-empty line
        prev = open_line - 1
        while prev >= 0 and not lines[prev].strip():
            prev -= 1
        prev_line = lines[prev].strip() if prev >= 0 else ""

        sync_match = SYNC_CODE_RE.match(prev_line)
        illus_match = ILLUSTRATIVE_RE.match(prev_line)
        snippet = "\n".join(block_lines)

        if sync_match:
            rel_path, symbol = sync_match.group(1), sync_match.group(2)
            try:
                target = ensure_repo_relative_path(
                    rel_path, repo_root, f"{ctx} [{section_name}] sync-code"
                )
            except ValueError as exc:
                raise RuleValidationError(str(exc)) from exc
            if not target.is_file():
                raise RuleValidationError(
                    f"{ctx} [{section_name}]: sync-code missing file {rel_path!r}"
                )
            try:
                _, _, expected_snippet = extract_symbol_source(target, symbol)
            except (KeyError, ValueError, SyntaxError) as exc:
                raise RuleValidationError(
                    f"{ctx} [{section_name}]: sync-code failed for "
                    f"{rel_path}#{symbol}: {exc}"
                ) from exc
            if snippet != expected_snippet:
                raise RuleValidationError(
                    f"{ctx} [{section_name}]: synced code block for "
                    f"{rel_path}#{symbol} does not match source file verbatim"
                )
            if (rel_path, symbol) not in declared_map:
                raise RuleValidationError(
                    f"{ctx} [{section_name}]: synced code {rel_path}#{symbol} "
                    "is not declared in matching rule metadata"
                )
            synced_pairs.add((rel_path, symbol))
        elif illus_match:
            # Restrict illustrative-snippet strictly to incomplete fragments:
            # forbid ANY function, async function, or class definition regardless of name.
            try:
                parsed: ast.Module | None = ast.parse(snippet)
            except SyntaxError:
                parsed = None
            if parsed is not None:
                for node in ast.walk(parsed):
                    if isinstance(
                        node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                    ):
                        raise RuleValidationError(
                            f"{ctx} [{section_name}]: illustrative-snippet must not "
                            f"contain complete {type(node).__name__} definition "
                            f"{node.name!r}; move executable definitions to examples/ "
                            "or fixtures/ and reference them with "
                            "<!-- sync-code: path#symbol -->"
                        )
            else:
                for raw_code_line in block_lines:
                    if _DEF_OR_CLASS_LINE_RE.match(raw_code_line):
                        raise RuleValidationError(
                            f"{ctx} [{section_name}]: illustrative-snippet must not "
                            "contain function or class definitions; move definitions "
                            "to examples/ or fixtures/ and use <!-- sync-code: ... -->"
                        )
        else:
            raise RuleValidationError(
                f"{ctx} [{section_name}]: unmarked ```python block near line "
                f"{open_line + 1} is forbidden; add <!-- sync-code: path#symbol --> "
                "or <!-- illustrative-snippet: reason --> immediately above it"
            )

    for ex in declared_examples:
        if ex.sync_in_doc and (ex.path, ex.symbol) not in synced_pairs:
            raise RuleValidationError(
                f"{ctx} [{section_name}]: declared example {ex.path}#{ex.symbol} "
                "is missing a matching <!-- sync-code: ... --> block in prose"
            )


def _validate_tool_mapping(
    t_item: dict[str, object],
    repo_root: Path,
    t_ctx: str,
) -> ToolMapping:
    if "verified" in t_item:
        raise RuleValidationError(
            f"{t_ctx}: must not hardcode dynamic 'verified' state"
        )
    tool_name = _require_non_empty_str(t_item, "tool", t_ctx)
    codes = _require_str_list(t_item, "codes", t_ctx)
    config_status = _require_non_empty_str(t_item, "config_status", t_ctx)
    if config_status not in VALID_CONFIG_STATUSES:
        raise RuleValidationError(f"{t_ctx}: invalid config_status {config_status!r}")

    diag_fixture: str | None = None
    diag_symbol: str | None = None
    diag_location: str | None = None
    diag_callee: str | None = None
    expected_count: int | None = None

    if config_status == "configured":
        if tool_name not in SUPPORTED_DIAGNOSTIC_TOOLS:
            raise RuleValidationError(
                f"{t_ctx}: unsupported configured diagnostic tool {tool_name!r}; "
                f"supported: {sorted(SUPPORTED_DIAGNOSTIC_TOOLS)}"
            )
        diag_fixture = _require_non_empty_str(t_item, "diagnostic_fixture", t_ctx)
        diag_symbol = _require_non_empty_str(t_item, "diagnostic_symbol", t_ctx)
        diag_location = _require_non_empty_str(t_item, "diagnostic_location", t_ctx)
        target_path = _verify_code_reference(
            repo_root,
            diag_fixture,
            diag_symbol,
            t_ctx,
            allowed_prefixes=("fixtures/violations/",),
            location=diag_location,
        )
        if diag_location not in VALID_DIAGNOSTIC_LOCATIONS:
            raise RuleValidationError(
                f"{t_ctx}: invalid diagnostic_location {diag_location!r}; "
                f"expected one of {sorted(VALID_DIAGNOSTIC_LOCATIONS)}"
            )
        for code in codes:
            allowed_locs = DIAGNOSTIC_LOCATION_BY_CODE.get((tool_name, code))
            if allowed_locs is not None and diag_location not in allowed_locs:
                raise RuleValidationError(
                    f"{t_ctx}: tool {tool_name!r} code {code!r} requires "
                    f"diagnostic_location in {sorted(allowed_locs)}, "
                    f"got {diag_location!r}"
                )
        if diag_location == "call":
            diag_callee = _require_non_empty_str(t_item, "diagnostic_callee", t_ctx)
            try:
                find_call_argument_spans_in_function(
                    target_path, diag_symbol, diag_callee
                )
            except (KeyError, ValueError) as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc
        elif diag_location == "default_value":
            try:
                find_mutable_default_spans(target_path, diag_symbol)
            except KeyError as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc
        elif diag_location == "def_header":
            try:
                find_function_def_spans(target_path, diag_symbol)
            except KeyError as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc
        elif diag_location == "none_comparison":
            try:
                find_none_comparison_spans(target_path, diag_symbol)
            except KeyError as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc
        elif diag_location == "bare_except":
            try:
                find_bare_except_spans(target_path, diag_symbol)
            except KeyError as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc
        elif diag_location != "star_import":
            try:
                find_fixture_spans(target_path, diag_symbol, diag_location)
            except (KeyError, ValueError) as exc:
                raise RuleValidationError(f"{t_ctx}: {exc}") from exc

        raw_count = t_item.get("expected_count")
        if type(raw_count) is not int or raw_count < 1:
            raise RuleValidationError(
                f"{t_ctx}: configured mapping requires positive int 'expected_count'"
            )
        expected_count = raw_count
    else:
        if t_item.get("diagnostic_fixture") is not None:
            diag_fixture = _require_non_empty_str(t_item, "diagnostic_fixture", t_ctx)
            diag_symbol = _require_non_empty_str(t_item, "diagnostic_symbol", t_ctx)
            _verify_code_reference(
                repo_root,
                diag_fixture,
                diag_symbol,
                t_ctx,
                allowed_prefixes=("fixtures/violations/", "fixtures/counterexamples/"),
            )

    return ToolMapping(
        tool=tool_name,
        codes=codes,
        config_status=config_status,
        diagnostic_fixture=diag_fixture,
        diagnostic_symbol=diag_symbol,
        diagnostic_location=diag_location,
        diagnostic_callee=diag_callee,
        expected_count=expected_count,
        scope_note_zh=_require_non_empty_str(t_item, "scope_note_zh", t_ctx),
        scope_note_en=_require_non_empty_str(t_item, "scope_note_en", t_ctx),
    )


def parse_rule_file(rule_path: Path, repo_root: Path) -> RuleSpec:
    """Parse and strictly validate a single rule Markdown file."""
    rel_source = rule_path.relative_to(repo_root).as_posix()
    text = read_utf8_text(rule_path)
    h1_line, sections = _split_sections(text)

    for section_name in REQUIRED_SECTIONS:
        if section_name not in sections or not sections[section_name].strip():
            raise RuleValidationError(
                f"{rel_source}: missing or empty required section '## {section_name}'"
            )

    meta = _extract_toml_metadata(sections["规则元数据"], rel_source)

    if "verified" in meta:
        raise RuleValidationError(
            f"{rel_source}: rule metadata must not hardcode dynamic 'verified' state"
        )

    rule_id = _require_non_empty_str(meta, "id", rel_source)
    if not RULE_ID_RE.match(rule_id):
        raise RuleValidationError(
            f"{rel_source}: invalid rule id {rule_id!r} (expected PY-XXX-NNN)"
        )
    if rule_path.stem != rule_id:
        raise RuleValidationError(
            f"{rel_source}: filename stem {rule_path.stem!r} must match id {rule_id!r}"
        )

    title_zh = _require_non_empty_str(meta, "title_zh", rel_source)
    title_en = _require_non_empty_str(meta, "title_en", rel_source)
    expected_h1 = f"# {rule_id} {title_zh}"
    if h1_line != expected_h1:
        raise RuleValidationError(
            f"{rel_source}: H1 heading {h1_line!r} must equal {expected_h1!r}"
        )

    level = _require_non_empty_str(meta, "level", rel_source)
    if level not in VALID_LEVELS:
        raise RuleValidationError(
            f"{rel_source}: invalid level {level!r}; "
            f"expected one of {sorted(VALID_LEVELS)}"
        )
    level_zh = _require_non_empty_str(meta, "level_zh", rel_source)
    if level_zh != VALID_LEVELS[level]:
        raise RuleValidationError(
            f"{rel_source}: level_zh {level_zh!r} mismatches level {level!r}"
        )
    if f"【{level_zh}】" not in sections["规则正文"]:
        raise RuleValidationError(
            f"{rel_source}: '## 规则正文' must explicitly state 【{level_zh}】"
        )

    chapter_number = meta.get("chapter_number")
    if type(chapter_number) is not int or chapter_number not in CHAPTER_CATALOG:
        raise RuleValidationError(
            f"{rel_source}: 'chapter_number' must be an integer in 1..24"
        )
    expected_ch_zh, expected_ch_en = CHAPTER_CATALOG[chapter_number]
    chapter_zh = _require_non_empty_str(meta, "chapter_zh", rel_source)
    chapter_en = _require_non_empty_str(meta, "chapter_en", rel_source)
    if chapter_zh != expected_ch_zh:
        raise RuleValidationError(
            f"{rel_source}: chapter_zh {chapter_zh!r} does not match "
            f"chapter {chapter_number} canonical title {expected_ch_zh!r}"
        )
    if chapter_en != expected_ch_en:
        raise RuleValidationError(
            f"{rel_source}: chapter_en {chapter_en!r} does not match "
            f"chapter {chapter_number} canonical title {expected_ch_en!r}"
        )

    min_python = _require_non_empty_str(meta, "min_python", rel_source)
    max_target_python = _require_non_empty_str(meta, "max_target_python", rel_source)
    min_ver = _parse_py_minor(min_python, rel_source, "min_python")
    max_ver = _parse_py_minor(max_target_python, rel_source, "max_target_python")
    if min_ver > max_ver:
        raise RuleValidationError(
            f"{rel_source}: min_python ({min_python}) must be <= "
            f"max_target_python ({max_target_python})"
        )
    python_scope = _require_non_empty_str(meta, "python_scope", rel_source)
    expected_scope = (
        f"Python {min_python}"
        if min_ver == max_ver
        else f"Python {min_python}–{max_target_python}"
    )
    if python_scope != expected_scope:
        raise RuleValidationError(
            f"{rel_source}: python_scope {python_scope!r} must match "
            f"min/max versions ({expected_scope!r})"
        )

    applicability_zh = _require_non_empty_str(meta, "applicability_zh", rel_source)
    applicability_en = _require_non_empty_str(meta, "applicability_en", rel_source)
    summary_en = _require_non_empty_str(meta, "summary_en", rel_source)
    verified_date = _parse_iso_calendar_date(
        _require_non_empty_str(meta, "verified_date", rel_source),
        rel_source,
        "verified_date",
    )

    automation_raw = meta.get("automation")
    if not isinstance(automation_raw, dict):
        raise RuleValidationError(f"{rel_source}: missing [automation] table")
    if "verified" in automation_raw:
        raise RuleValidationError(
            f"{rel_source}: [automation] must not hardcode dynamic 'verified' state"
        )

    coverage = _require_non_empty_str(automation_raw, "coverage", rel_source)
    if coverage not in VALID_COVERAGES:
        raise RuleValidationError(
            f"{rel_source}: invalid automation.coverage {coverage!r}"
        )
    requires_human_review = automation_raw.get("requires_human_review")
    if not isinstance(requires_human_review, bool):
        raise RuleValidationError(
            f"{rel_source}: automation.requires_human_review must be a bool"
        )
    not_covered_zh = _require_str_list(automation_raw, "not_covered_zh", rel_source)
    not_covered_en = _require_str_list(automation_raw, "not_covered_en", rel_source)

    agent = _parse_agent_routing(
        meta.get("agent"),
        rel_source=rel_source,
        rule_id=rule_id,
        title_zh=title_zh,
        chapter_zh=chapter_zh,
        level=level,
        requires_human_review=requires_human_review,
        coverage=coverage,
    )

    tools_raw = _require_dict_list(
        automation_raw,
        "tools",
        rel_source,
        allow_empty=(coverage == "manual"),
    )
    tools: list[ToolMapping] = []
    for idx, t_item in enumerate(tools_raw):
        tools.append(
            _validate_tool_mapping(
                t_item,
                repo_root,
                f"{rel_source} automation.tools[{idx}]",
            )
        )
    if coverage != "manual" and not any(t.config_status == "configured" for t in tools):
        raise RuleValidationError(
            f"{rel_source}: non-manual coverage ({coverage!r}) requires at least one "
            "'configured' tool mapping"
        )

    examples_raw = meta.get("examples")
    if not isinstance(examples_raw, dict):
        raise RuleValidationError(f"{rel_source}: missing [examples] table")

    compliant_examples: list[ExampleRef] = []
    for idx, ex in enumerate(_require_dict_list(examples_raw, "compliant", rel_source)):
        ex_ctx = f"{rel_source} examples.compliant[{idx}]"
        path = _require_non_empty_str(ex, "path", ex_ctx)
        symbol = _require_non_empty_str(ex, "symbol", ex_ctx)
        _verify_code_reference(
            repo_root, path, symbol, ex_ctx, allowed_prefixes=("examples/",)
        )
        sync_raw = ex.get("sync_in_doc", True)
        if not isinstance(sync_raw, bool):
            raise RuleValidationError(f"{ex_ctx}: 'sync_in_doc' must be a bool")
        compliant_examples.append(
            ExampleRef(
                path=path,
                symbol=symbol,
                description_zh=_require_non_empty_str(ex, "description_zh", ex_ctx),
                description_en=_require_non_empty_str(ex, "description_en", ex_ctx),
                sync_in_doc=sync_raw,
            )
        )

    violation_examples: list[ExampleRef] = []
    for idx, ex in enumerate(
        _require_dict_list(examples_raw, "violations", rel_source)
    ):
        ex_ctx = f"{rel_source} examples.violations[{idx}]"
        path = _require_non_empty_str(ex, "path", ex_ctx)
        symbol = _require_non_empty_str(ex, "symbol", ex_ctx)
        _verify_code_reference(
            repo_root,
            path,
            symbol,
            ex_ctx,
            allowed_prefixes=("fixtures/violations/", "fixtures/counterexamples/"),
        )
        sync_raw = ex.get("sync_in_doc", True)
        if not isinstance(sync_raw, bool):
            raise RuleValidationError(f"{ex_ctx}: 'sync_in_doc' must be a bool")
        violation_examples.append(
            ExampleRef(
                path=path,
                symbol=symbol,
                description_zh=_require_non_empty_str(ex, "description_zh", ex_ctx),
                description_en=_require_non_empty_str(ex, "description_en", ex_ctx),
                sync_in_doc=sync_raw,
            )
        )

    behavior_tests: list[TestRef] = []
    for idx, t_ref in enumerate(_require_dict_list(meta, "tests", rel_source)):
        t_ctx = f"{rel_source} tests[{idx}]"
        path = _require_non_empty_str(t_ref, "path", t_ctx)
        symbol = _require_non_empty_str(t_ref, "symbol", t_ctx)
        test_file = _verify_code_reference(
            repo_root, path, symbol, t_ctx, allowed_prefixes=("tests/",)
        )
        if not test_file.name.startswith("test_"):
            raise RuleValidationError(
                f"{t_ctx}: test file must start with 'test_': {path!r}"
            )
        if not symbol.startswith("test_"):
            raise RuleValidationError(
                f"{t_ctx}: test symbol must start with 'test_': {symbol!r}"
            )
        behavior_tests.append(
            TestRef(
                path=path,
                symbol=symbol,
                description_zh=_require_non_empty_str(t_ref, "description_zh", t_ctx),
            )
        )

    sources: list[SourceRef] = []
    for idx, src in enumerate(_require_dict_list(meta, "sources", rel_source)):
        s_ctx = f"{rel_source} sources[{idx}]"
        kind = _require_non_empty_str(src, "kind", s_ctx)
        if kind not in VALID_SOURCE_KINDS:
            raise RuleValidationError(f"{s_ctx}: invalid source kind {kind!r}")
        src_date = _parse_iso_calendar_date(
            _require_non_empty_str(src, "verified_date", s_ctx),
            s_ctx,
            "verified_date",
        )
        url_val: str | None = None
        ref_val: str | None = None
        if kind == "lingxiao-decision":
            if "url" in src:
                raise RuleValidationError(
                    f"{s_ctx}: lingxiao-decision source must use repo-internal 'ref', "
                    "not an external 'url'"
                )
            ref_val = _require_non_empty_str(src, "ref", s_ctx)
            try:
                ref_target = ensure_repo_relative_path(ref_val, repo_root, s_ctx)
            except ValueError as exc:
                raise RuleValidationError(str(exc)) from exc
            if not ref_target.exists():
                raise RuleValidationError(
                    f"{s_ctx}: lingxiao-decision ref does not exist: {ref_val!r}"
                )
        else:
            url_val = _require_non_empty_str(src, "url", s_ctx)
            if not url_val.startswith("https://"):
                raise RuleValidationError(
                    f"{s_ctx}: external source URL must use https://: {url_val}"
                )
        sources.append(
            SourceRef(
                title=_require_non_empty_str(src, "title", s_ctx),
                kind=kind,
                verified_date=src_date,
                note_zh=_require_non_empty_str(src, "note_zh", s_ctx),
                url=url_val,
                ref=ref_val,
            )
        )

    compliant_tuple = tuple(compliant_examples)
    violation_tuple = tuple(violation_examples)
    _verify_section_code_sync(
        "合规正例", sections["合规正例"], compliant_tuple, repo_root, rel_source
    )
    _verify_section_code_sync(
        "违规反例", sections["违规反例"], violation_tuple, repo_root, rel_source
    )

    return RuleSpec(
        rule_id=rule_id,
        source_path=rel_source,
        title_zh=title_zh,
        title_en=title_en,
        level=level,
        level_zh=level_zh,
        chapter_number=chapter_number,
        chapter_zh=chapter_zh,
        chapter_en=chapter_en,
        python_scope=python_scope,
        min_python=min_python,
        max_target_python=max_target_python,
        applicability_zh=applicability_zh,
        applicability_en=applicability_en,
        summary_en=summary_en,
        requirement_zh=sections["规则正文"].removesuffix("---").strip(),
        exceptions_zh=sections["适用边界与例外"].removesuffix("---").strip(),
        verified_date=verified_date,
        coverage=coverage,
        requires_human_review=requires_human_review,
        not_covered_zh=not_covered_zh,
        not_covered_en=not_covered_en,
        tools=tuple(tools),
        compliant_examples=compliant_tuple,
        violation_examples=violation_tuple,
        behavior_tests=tuple(behavior_tests),
        sources=tuple(sources),
        agent=agent,
    )


def load_all_rules(repo_root: Path) -> list[RuleSpec]:
    """Load, validate, and deterministically sort all rules from handbook/rules/."""
    rules_dir = repo_root / "handbook" / "rules"
    if not rules_dir.is_dir():
        raise RuleValidationError(f"Rules directory not found: {rules_dir}")

    rule_files = sorted(rules_dir.glob("*.md"), key=lambda p: p.name)
    if not rule_files:
        raise RuleValidationError(f"No rule Markdown files found in {rules_dir}")

    rules: list[RuleSpec] = []
    seen_ids: dict[str, str] = {}

    for rule_file in rule_files:
        rel_source = rule_file.relative_to(repo_root).as_posix()
        text = read_utf8_text(rule_file)
        _, sections = _split_sections(text)
        if "规则元数据" in sections:
            raw_meta = _extract_toml_metadata(sections["规则元数据"], rel_source)
            raw_id = raw_meta.get("id")
            if isinstance(raw_id, str) and raw_id.strip():
                normalized_id = raw_id.strip()
                if normalized_id in seen_ids:
                    raise RuleValidationError(
                        f"Duplicate rule ID {normalized_id!r} in {rel_source} "
                        f"and {seen_ids[normalized_id]}"
                    )
                seen_ids[normalized_id] = rel_source

        spec = parse_rule_file(rule_file, repo_root)
        rules.append(spec)

    return sorted(rules, key=lambda r: r.rule_id)
