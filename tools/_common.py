"""Shared utilities for UTF-8 subprocesses, AST lookup, and Markdown hygiene."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import unicodedata
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO
from urllib.parse import unquote

REPO_ROOT: Path = Path(__file__).resolve().parent.parent

IGNORED_DIR_NAMES: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "target",
        "__pycache__",
        ".mypy_cache",
        ".ruff_cache",
        ".pytest_cache",
        ".codex",
        ".idea",
        ".vscode",
        "node_modules",
        ".src-generated",
        "build",
        "dist",
    }
)

BINARY_EXTS: frozenset[str] = frozenset(
    {
        ".zip",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".pdf",
        ".whl",
        ".pyc",
        ".pyo",
        ".exe",
        ".dll",
        ".pyd",
    }
)

CRLF_EXTS: frozenset[str] = frozenset({".bat", ".cmd"})

# Tool environment variables that can redirect outputs, alter caches, inject
# plugins, or filter tests across child and grandchild subprocesses.
RUFF_ENV_OVERRIDE_KEYS: tuple[str, ...] = (
    "RUFF_OUTPUT_FILE",
    "RUFF_OUTPUT_FORMAT",
    "RUFF_CACHE_DIR",
)
MYPY_ENV_OVERRIDE_KEYS: tuple[str, ...] = ("MYPY_CACHE_DIR",)
PYTEST_ENV_OVERRIDE_KEYS: tuple[str, ...] = (
    "PYTEST_ADDOPTS",
    "PYTEST_PLUGINS",
)
DANGEROUS_TOOL_ENV_KEYS: tuple[str, ...] = (
    *RUFF_ENV_OVERRIDE_KEYS,
    *MYPY_ENV_OVERRIDE_KEYS,
    *PYTEST_ENV_OVERRIDE_KEYS,
)
_PATH_LIKE_ENV_KEYS: frozenset[str] = frozenset(
    {"RUFF_OUTPUT_FILE", "RUFF_CACHE_DIR", "MYPY_CACHE_DIR"}
)

_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_INLINE_CODE_RE = re.compile(r"`([^`]*)`")
_URL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_ALLOWED_EXTERNAL_SCHEME_RE = re.compile(r"^(?:https?|mailto):", re.IGNORECASE)
_LINK_RE = re.compile(
    r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)"
)
_INLINE_CODE_STRIP_RE = re.compile(r"`+[^`]+`+")


@dataclass(frozen=True, slots=True)
class SubprocessResult:
    """Decoded subprocess outcome with explicit UTF-8 decode error tracking."""

    returncode: int
    stdout: str
    stderr: str
    decode_error: str | None = None


@dataclass(frozen=True, slots=True)
class DiagnosticSpan:
    """Exact AST source span storing both UTF-8 byte and Unicode character offsets.

    - ``start_line`` / ``end_line``: 1-based line numbers (Python AST, Ruff, mypy).
    - ``start_byte_col`` / ``end_byte_col``: 0-based UTF-8 byte columns (Python AST,
      mypy ``--no-native-parser`` and ASCII mypy lines).
    - ``start_char_col`` / ``end_char_col``: 0-based Unicode code point columns
      (Ruff 0.17.7 reports 1-based ``start_char_col + 1`` / ``end_char_col + 1``).
    """

    start_line: int
    start_byte_col: int
    end_line: int
    end_byte_col: int
    start_char_col: int
    end_char_col: int

    @property
    def ruff_start_col(self) -> int:
        return self.start_char_col + 1

    @property
    def ruff_end_col(self) -> int:
        return self.end_char_col + 1


def utf8_byte_col_to_char_col(line_text: str, byte_offset: int) -> int:
    """Convert a 0-based UTF-8 byte column offset on ``line_text`` to a 0-based char column."""
    raw = line_text.encode("utf-8")
    if byte_offset < 0 or byte_offset > len(raw):
        raise ValueError(
            f"UTF-8 byte offset {byte_offset} out of bounds for line length {len(raw)}"
        )
    return len(raw[:byte_offset].decode("utf-8"))


def _node_to_span(node: ast.AST, lines: Sequence[str]) -> DiagnosticSpan:
    start_line = getattr(node, "lineno", None)
    start_byte_col = getattr(node, "col_offset", None)
    end_line = getattr(node, "end_lineno", None)
    end_byte_col = getattr(node, "end_col_offset", None)
    if (
        type(start_line) is not int
        or type(start_byte_col) is not int
        or type(end_line) is not int
        or type(end_byte_col) is not int
    ):
        raise ValueError(f"AST node {type(node).__name__} lacks complete span metadata")
    start_char_col = utf8_byte_col_to_char_col(lines[start_line - 1], start_byte_col)
    end_char_col = utf8_byte_col_to_char_col(lines[end_line - 1], end_byte_col)
    return DiagnosticSpan(
        start_line=start_line,
        start_byte_col=start_byte_col,
        end_line=end_line,
        end_byte_col=end_byte_col,
        start_char_col=start_char_col,
        end_char_col=end_char_col,
    )


_SAFE_CONFIG_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def sanitize_config_key(key: str) -> str:
    """Return a safe ASCII representation for a configuration option key."""
    if _SAFE_CONFIG_KEY_RE.fullmatch(key):
        return key
    return ascii(key)


def sanitize_console_text(text: str, encoding: str | None) -> str:
    """Ensure ``text`` is encodable on ``encoding`` without dropping information.

    Uses lossless ``backslashreplace`` escaping ONLY for characters unencodable
    by the target console encoding (e.g., astral emoji on a Windows GBK pipe);
    never uses ``errors="ignore"``.
    """
    enc = encoding or "utf-8"
    try:
        text.encode(enc)
    except UnicodeEncodeError:
        return text.encode(enc, errors="backslashreplace").decode(enc)
    except LookupError:
        return text.encode("ascii", errors="backslashreplace").decode("ascii")
    return text


def safe_write_line(text: str, *, stream: TextIO | None = None) -> None:
    """Write a line to ``stream`` safely across UTF-8 and Windows GBK pipes."""
    target = sys.stdout if stream is None else stream
    safe = sanitize_console_text(text, getattr(target, "encoding", None))
    target.write(safe + "\n")


def redact_env_value(key: str, raw_value: str) -> str:
    """Return a strictly redacted summary of an environment variable value.

    Never echoes full paths, relative paths, leaf filenames, or raw user values
    into logs or audit reports.
    """
    if not raw_value.strip():
        return "<empty>"
    if key in _PATH_LIKE_ENV_KEYS:
        return "<redacted-path>"
    return "<redacted>"


def validate_forbidden_tool_env(
    env: Mapping[str, str],
    keys: Sequence[str],
    *,
    source_label: str,
) -> list[str]:
    """Reject forbidden external tool-override environment variables pre-flight."""
    errors: list[str] = []
    for key in keys:
        raw_val = env.get(key)
        if raw_val is not None and raw_val.strip():
            summary = redact_env_value(key, raw_val)
            errors.append(
                f"[Env][Read-Only] Forbidden external environment variable "
                f"{key}={summary} detected before launching {source_label}; "
                f"unset {key} before verification"
            )
    return errors


def build_utf8_python_env(
    *,
    extra_env: Mapping[str, str] | None = None,
    remove_keys: Sequence[str] = (),
) -> dict[str, str]:
    """Create an isolated process environment dict enforcing Python UTF-8 I/O.

    Always strips inherited dangerous tool-override variables
    (``DANGEROUS_TOOL_ENV_KEYS``) before applying explicit ``extra_env``, and
    never mutates ``os.environ`` or any persistent OS/user settings.
    """
    env = os.environ.copy()
    for key in (*DANGEROUS_TOOL_ENV_KEYS, *remove_keys):
        env.pop(key, None)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    if extra_env:
        env.update(extra_env)
    return env


def run_utf8_subprocess(
    cmd: Sequence[str],
    cwd: Path,
    *,
    env: Mapping[str, str] | None = None,
    enforce_python_utf8: bool = True,
    remove_env_keys: Sequence[str] = (),
    preserve_tool_env: bool = False,
) -> SubprocessResult:
    """Run a subprocess, capture raw bytes, and decode strictly as UTF-8.

    Never uses ``errors='ignore'`` and never leaves ``stdout``/``stderr`` as ``None``.
    By default strips ``DANGEROUS_TOOL_ENV_KEYS`` so inherited tool overrides
    (such as ``RUFF_OUTPUT_FILE`` or ``MYPY_CACHE_DIR``) cannot propagate into
    child or grandchild processes unless ``preserve_tool_env=True`` is explicitly
    requested with a caller-supplied ``env``.
    """
    strip_keys: tuple[str, ...] = (
        tuple(remove_env_keys)
        if (env is not None and preserve_tool_env)
        else (*DANGEROUS_TOOL_ENV_KEYS, *remove_env_keys)
    )
    if env is not None:
        child_env = dict(env)
        for key in strip_keys:
            child_env.pop(key, None)
        if enforce_python_utf8:
            child_env["PYTHONUTF8"] = "1"
            child_env["PYTHONIOENCODING"] = "utf-8"
    elif enforce_python_utf8:
        child_env = build_utf8_python_env(remove_keys=remove_env_keys)
    else:
        child_env = os.environ.copy()
        for key in strip_keys:
            child_env.pop(key, None)

    proc = subprocess.run(
        list(cmd),
        cwd=str(cwd),
        env=child_env,
        capture_output=True,
        text=False,
        check=False,
    )

    decode_errors: list[str] = []
    try:
        stdout_text = proc.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        decode_errors.append(
            f"stdout UTF-8 decode error at byte {exc.start}: {exc.reason}"
        )
        stdout_text = ""

    try:
        stderr_text = proc.stderr.decode("utf-8")
    except UnicodeDecodeError as exc:
        decode_errors.append(
            f"stderr UTF-8 decode error at byte {exc.start}: {exc.reason}"
        )
        stderr_text = ""

    return SubprocessResult(
        returncode=proc.returncode,
        stdout=stdout_text,
        stderr=stderr_text,
        decode_error="; ".join(decode_errors) if decode_errors else None,
    )


def read_utf8_text(path: Path) -> str:
    """Read a UTF-8 text file strictly without silently replacing invalid bytes."""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"UTF-8 BOM detected in {path}")
    return raw.decode("utf-8")


def write_utf8_lf(path: Path, content: str) -> None:
    """Write UTF-8 without BOM using LF line endings."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(normalized.encode("utf-8"))


def ensure_repo_relative_path(rel_path: str, repo_root: Path, ctx: str) -> Path:
    """Validate that ``rel_path`` is a clean POSIX relative path inside ``repo_root``."""
    if not rel_path or "\\" in rel_path:
        raise ValueError(
            f"{ctx}: path must be a non-empty POSIX relative path: {rel_path!r}"
        )
    candidate = Path(rel_path)
    if candidate.is_absolute() or candidate.drive:
        raise ValueError(
            f"{ctx}: path must be relative to repository root: {rel_path!r}"
        )
    if ".." in candidate.parts:
        raise ValueError(
            f"{ctx}: path must not escape repository root via '..': {rel_path!r}"
        )

    resolved_root = repo_root.resolve()
    resolved_target = (resolved_root / candidate).resolve()
    try:
        resolved_target.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError(
            f"{ctx}: resolved path escapes repository root: {rel_path!r}"
        ) from exc
    return resolved_target


def normalize_rel_posix(path: Path, root: Path) -> str:
    """Convert an absolute or relative path to a normalized repo-relative POSIX path."""
    resolved_root = root.resolve()
    resolved_path = path.resolve() if path.is_absolute() else (root / path).resolve()
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError:
        return path.as_posix()


def _find_ast_symbol(
    tree: ast.Module,
    symbol: str,
) -> ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | None:
    parts = symbol.split(".")
    body: list[ast.stmt] = tree.body
    target: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | None = None

    for idx, part in enumerate(parts):
        found: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | None = None
        for node in body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and node.name == part
            ):
                found = node
                break
        if found is None:
            return None
        target = found
        if idx < len(parts) - 1:
            if not isinstance(found, ast.ClassDef):
                return None
            body = found.body
    return target


def extract_symbol_source(py_file: Path, symbol: str) -> tuple[int, int, str]:
    """Return ``(start_line, end_line, source_text)`` for a Python function or class."""
    text = read_utf8_text(py_file)
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, symbol)
    if node is None:
        raise KeyError(f"Symbol {symbol!r} not found in {py_file}")

    lines = text.splitlines()
    start_line = node.lineno
    if node.decorator_list:
        start_line = min(
            start_line,
            *(decorator.lineno for decorator in node.decorator_list),
        )
    end_line = node.end_lineno
    if end_line is None:
        raise ValueError(f"AST node for {symbol!r} in {py_file} has no end_lineno")

    snippet = "\n".join(lines[start_line - 1 : end_line])
    return start_line, end_line, snippet


def find_function_def_spans(
    py_file: Path,
    func_name: str,
) -> tuple[DiagnosticSpan, ...]:
    """Return the exact AST span of the ``def`` node for ``func_name``."""
    text = read_utf8_text(py_file)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, func_name)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Function {func_name!r} not found in {py_file}")
    return (_node_to_span(node, lines),)


def find_function_def_line(py_file: Path, func_name: str) -> tuple[int, ...]:
    """Return the exact ``def`` line number for ``func_name``."""
    spans = find_function_def_spans(py_file, func_name)
    return tuple(sorted({span.start_line for span in spans}))


def find_mutable_default_spans(
    py_file: Path,
    func_name: str,
) -> tuple[DiagnosticSpan, ...]:
    """Return exact AST span(s) of mutable default parameter expressions in ``func_name``."""
    text = read_utf8_text(py_file)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, func_name)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Function {func_name!r} not found in {py_file}")

    default_exprs: list[ast.expr] = [
        *node.args.defaults,
        *(expr for expr in node.args.kw_defaults if expr is not None),
    ]
    spans: list[DiagnosticSpan] = []
    for expr in default_exprs:
        if isinstance(
            expr,
            (
                ast.List,
                ast.Dict,
                ast.Set,
                ast.ListComp,
                ast.DictComp,
                ast.SetComp,
                ast.Call,
            ),
        ):
            spans.append(_node_to_span(expr, lines))

    if not spans:
        raise KeyError(
            f"No mutable default expression found in signature of {func_name!r} in {py_file}"
        )
    return tuple(spans)


def find_mutable_default_lines(py_file: Path, func_name: str) -> tuple[int, ...]:
    """Return exact AST line(s) of mutable default parameter expressions in ``func_name``."""
    spans = find_mutable_default_spans(py_file, func_name)
    lines: set[int] = set()
    for span in spans:
        lines.update(range(span.start_line, span.end_line + 1))
    return tuple(sorted(lines))


def find_call_argument_spans_in_function(
    py_file: Path,
    func_name: str,
    callee_name: str,
) -> tuple[DiagnosticSpan, ...]:
    """Return exact AST span(s) of direct argument expressions passed to ``callee_name``.

    Semantics (P2-03):
    - ``callee_name`` must be a simple Python identifier (for example
      ``"calculate_units"``) and matches ONLY direct ``ast.Name`` calls
      (``calculate_units(...)``).
    - Attribute/method calls sharing the same tail name (such as
      ``Other.calculate_units(...)`` or ``self.calculate_units(...)``) are NOT
      matched, preventing same-name attribute calls from masquerading as the
      target direct function call.
    - Only direct arguments of matched calls are returned; nested inner call
      arguments (for example ``_as_boxes(raw_boxes)`` inside
      ``calculate_units(_as_boxes(raw_boxes))``) have distinct spans and will
      never match an outer call's direct argument span.
    """
    if not callee_name or not callee_name.isidentifier():
        raise ValueError(
            f"diagnostic_callee {callee_name!r} must be a simple Python identifier "
            "matching a direct ast.Name call"
        )

    text = read_utf8_text(py_file)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, func_name)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Function {func_name!r} not found in {py_file}")

    matched_calls = 0
    arg_spans: list[DiagnosticSpan] = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        func_expr = child.func
        if not (isinstance(func_expr, ast.Name) and func_expr.id == callee_name):
            continue
        matched_calls += 1
        for arg in child.args:
            arg_spans.append(_node_to_span(arg, lines))
            if isinstance(arg, ast.Starred):
                arg_spans.append(_node_to_span(arg.value, lines))
        for kw in child.keywords:
            arg_spans.append(_node_to_span(kw.value, lines))

    if matched_calls == 0:
        raise KeyError(
            f"Direct call to {callee_name!r} not found inside {func_name!r} in {py_file}"
        )
    if not arg_spans:
        raise KeyError(
            f"Direct call to {callee_name!r} inside {func_name!r} in {py_file} has no arguments"
        )
    return tuple(arg_spans)


def find_call_lines_in_function(
    py_file: Path,
    func_name: str,
    callee_name: str,
) -> tuple[int, ...]:
    """Return exact AST line span(s) of direct arguments to ``callee_name`` in ``func_name``."""
    spans = find_call_argument_spans_in_function(py_file, func_name, callee_name)
    matched: set[int] = set()
    for span in spans:
        matched.update(range(span.start_line, span.end_line + 1))
    return tuple(sorted(matched))


def find_none_comparison_spans(
    py_file: Path,
    func_name: str,
) -> tuple[DiagnosticSpan, ...]:
    """Return exact AST span(s) of ``None`` comparators in ``== None`` / ``!= None``."""
    text = read_utf8_text(py_file)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, func_name)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Function {func_name!r} not found in {py_file}")

    spans: list[DiagnosticSpan] = []
    for child in ast.walk(node):
        if not isinstance(child, ast.Compare):
            continue
        left_is_none = isinstance(child.left, ast.Constant) and child.left.value is None
        for op, comparator in zip(child.ops, child.comparators):
            if not isinstance(op, (ast.Eq, ast.NotEq)):
                continue
            if isinstance(comparator, ast.Constant) and comparator.value is None:
                spans.append(_node_to_span(comparator, lines))
            elif left_is_none:
                spans.append(_node_to_span(child.left, lines))

    if not spans:
        raise KeyError(
            f"No equality comparison to None found inside {func_name!r} in {py_file}"
        )
    return tuple(spans)


def find_bare_except_spans(
    py_file: Path,
    func_name: str,
) -> tuple[DiagnosticSpan, ...]:
    """Return exact AST span(s) of bare ``except`` keywords inside ``func_name``."""
    text = read_utf8_text(py_file)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(py_file))
    node = _find_ast_symbol(tree, func_name)
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Function {func_name!r} not found in {py_file}")

    spans: list[DiagnosticSpan] = []
    for child in ast.walk(node):
        if isinstance(child, ast.ExceptHandler) and child.type is None:
            line_no = child.lineno
            start_byte = child.col_offset
            end_byte = start_byte + len("except")
            line_text = lines[line_no - 1]
            spans.append(
                DiagnosticSpan(
                    start_line=line_no,
                    start_byte_col=start_byte,
                    end_line=line_no,
                    end_byte_col=end_byte,
                    start_char_col=utf8_byte_col_to_char_col(line_text, start_byte),
                    end_char_col=utf8_byte_col_to_char_col(line_text, end_byte),
                )
            )

    if not spans:
        raise KeyError(
            f"No bare except handler found inside {func_name!r} in {py_file}"
        )
    return tuple(spans)


def _own_nodes(node: ast.AST) -> Iterator[ast.AST]:
    """Visit one lexical scope. A nested declaration belongs here, its body does not."""
    for child in ast.iter_child_nodes(node):
        yield child
        if not isinstance(
            child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
        ):
            yield from _own_nodes(child)


def _fixture_nodes(tree: ast.Module, symbol: str, location: str) -> Iterator[ast.AST]:
    """Recognize the deliberately narrow shapes in the diagnostic fixtures."""
    if location == "star_import":
        for stmt in tree.body:
            if (
                isinstance(stmt, ast.ImportFrom)
                and stmt.level == 0
                and stmt.module == symbol
                and any(alias.name == "*" for alias in stmt.names)
            ):
                yield stmt
        return
    owner = _find_ast_symbol(tree, symbol)
    if not isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise KeyError(f"Unknown fixture function {symbol!r}")
    for node in _own_nodes(owner):
        if location == "naive_now" and isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "now"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "datetime"
                and not node.args
                and not node.keywords
            ):
                yield node
        elif location == "raise_without_from" and isinstance(node, ast.ExceptHandler):
            for stmt in node.body:
                if (
                    isinstance(stmt, ast.Raise)
                    and isinstance(stmt.exc, ast.Call)
                    and stmt.cause is None
                ):
                    yield stmt
        elif location == "loop_capture" and isinstance(node, ast.For):
            if not isinstance(node.target, ast.Name):
                continue
            name = node.target.id
            for callback in node.body:
                if not isinstance(callback, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                args = callback.args
                if any(
                    arg and arg.arg == name
                    for arg in (
                        *args.posonlyargs,
                        *args.args,
                        *args.kwonlyargs,
                        args.vararg,
                        args.kwarg,
                    )
                ):
                    continue
                body = [
                    n
                    for stmt in callback.body
                    if not isinstance(
                        stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                    )
                    for n in (stmt, *_own_nodes(stmt))
                ]
                if any(
                    isinstance(n, ast.Name)
                    and n.id == name
                    and isinstance(n.ctx, ast.Store)
                    for n in body
                ):
                    continue
                for ref in body:
                    if (
                        isinstance(ref, ast.Name)
                        and ref.id == name
                        and isinstance(ref.ctx, ast.Load)
                    ):
                        yield ref


def find_fixture_spans(
    path: Path, symbol: str, location: str
) -> tuple[DiagnosticSpan, ...]:
    text = read_utf8_text(path)
    lines = text.splitlines()
    tree = ast.parse(text, filename=str(path))
    spans = tuple(
        _node_to_span(n, lines) for n in _fixture_nodes(tree, symbol, location)
    )
    if not spans:
        raise KeyError(f"No {location} found for {symbol!r} in {path}")
    return spans


def iter_python_files(root: Path, rel_dirs: Sequence[str]) -> list[str]:
    """Enumerate all non-ignored ``.py`` files under ``rel_dirs`` as sorted POSIX paths."""
    found: list[str] = []
    for rel_dir in rel_dirs:
        base = root / rel_dir
        if not base.is_dir():
            continue
        for file_path in iter_project_files(base):
            if file_path.suffix == ".py":
                found.append(file_path.relative_to(root).as_posix())
    return sorted(set(found))


def github_slug(heading_text: str) -> str:
    """Compute a GitHub-compatible Markdown heading anchor slug."""
    clean = _HTML_TAG_RE.sub("", heading_text)
    clean = _INLINE_CODE_RE.sub(r"\1", clean).strip().lower()
    chars: list[str] = []
    for ch in clean:
        if ch in {"_", " ", "-"}:
            chars.append(ch)
            continue
        category = unicodedata.category(ch)
        if category.startswith(("L", "N")):
            chars.append(ch)
    return "".join(chars).replace(" ", "-")


def collect_markdown_slugs(md_path: Path) -> set[str]:
    """Collect all heading slugs in a Markdown file, handling duplicate headings."""
    lines = read_utf8_text(md_path).splitlines()
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    fence: str | None = None

    for line in lines:
        fence_match = _FENCE_RE.match(line)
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
            continue
        if fence is not None:
            continue
        heading_match = _HEADING_RE.match(line)
        if heading_match:
            base = github_slug(heading_match.group(1))
            prev = counts.get(base, 0)
            counts[base] = prev + 1
            slugs.add(base if prev == 0 else f"{base}-{prev}")
    return slugs


def _extract_markdown_link_targets(line: str) -> list[str]:
    def _replace_code(match: re.Match[str]) -> str:
        after = line[match.end() :]
        if re.match(r"^\s*\]\(", after):
            return match.group(0)
        return " " * (match.end() - match.start())

    stripped = _INLINE_CODE_STRIP_RE.sub(_replace_code, line)
    return [m.group(1).strip("<>") for m in _LINK_RE.finditer(stripped)]


def iter_project_files(root: Path) -> list[Path]:
    """Recursively enumerate non-ignored project files without relying on Git."""
    files: list[Path] = []
    for item in sorted(root.iterdir(), key=lambda p: p.name):
        if item.name in IGNORED_DIR_NAMES:
            continue
        if item.is_dir():
            files.extend(iter_project_files(item))
        elif item.is_file():
            files.append(item)
    return files


def check_text_hygiene(root: Path) -> tuple[int, list[str]]:
    """Verify UTF-8 without BOM, LF line endings, and final newlines across files."""
    errors: list[str] = []
    checked = 0

    for file_path in iter_project_files(root):
        rel = file_path.relative_to(root).as_posix()
        ext = file_path.suffix.lower()
        if ext in BINARY_EXTS:
            continue
        raw = file_path.read_bytes()
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            errors.append(f"[Encoding] UTF-16 BOM detected in {rel}")
            continue
        if b"\x00" in raw[:8192]:
            continue

        checked += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"[Encoding] UTF-8 BOM detected in {rel}")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"[Encoding] Invalid UTF-8 in {rel}")
            continue

        if ext not in CRLF_EXTS and "\r" in text:
            errors.append(f"[EOL] CR detected in LF-only file: {rel}")
        if text and not text.endswith("\n"):
            errors.append(f"[EOF] Missing trailing newline: {rel}")

    return checked, errors


def check_markdown_links(
    root: Path,
    md_rel_paths: Sequence[str],
) -> tuple[int, int, list[str]]:
    """Verify local relative links/anchors offline and syntax-check external URLs.

    Returns ``(local_links_checked, external_urls_scheme_checked, errors)``.
    """
    errors: list[str] = []
    slug_cache: dict[Path, set[str]] = {}
    local_links = 0
    external_urls = 0
    resolved_root = root.resolve()

    def _get_slugs(path: Path) -> set[str]:
        resolved = path.resolve()
        if resolved not in slug_cache:
            slug_cache[resolved] = collect_markdown_slugs(resolved)
        return slug_cache[resolved]

    for rel_md in md_rel_paths:
        md_path = root / rel_md
        if not md_path.is_file():
            errors.append(f"[Links] Missing expected Markdown file: {rel_md}")
            continue

        self_slugs = _get_slugs(md_path)
        lines = read_utf8_text(md_path).splitlines()
        fence: str | None = None

        for line_no, line in enumerate(lines, start=1):
            fence_match = _FENCE_RE.match(line)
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
                continue
            if fence is not None:
                continue

            for raw_url in _extract_markdown_link_targets(line):
                if _URL_SCHEME_RE.match(raw_url):
                    external_urls += 1
                    if not _ALLOWED_EXTERNAL_SCHEME_RE.match(raw_url):
                        errors.append(
                            f"[Links] {rel_md}:{line_no} unsupported URL scheme: "
                            f"{raw_url}"
                        )
                    continue

                local_links += 1
                if raw_url.startswith("#"):
                    anchor = unquote(raw_url[1:])
                    if anchor not in self_slugs:
                        errors.append(
                            f"[Links] {rel_md}:{line_no} broken self-anchor: {raw_url}"
                        )
                    continue

                rel_part, _, hash_part = raw_url.partition("#")
                target = (md_path.parent / unquote(rel_part)).resolve()
                try:
                    target.relative_to(resolved_root)
                except ValueError:
                    errors.append(
                        f"[Links] {rel_md}:{line_no} relative link escapes repo: "
                        f"{raw_url}"
                    )
                    continue

                if not target.exists():
                    errors.append(
                        f"[Links] {rel_md}:{line_no} missing target path: {raw_url}"
                    )
                    continue
                if hash_part and target.is_file() and target.suffix.lower() == ".md":
                    anchor = unquote(hash_part)
                    if anchor not in _get_slugs(target):
                        errors.append(
                            f"[Links] {rel_md}:{line_no} broken target anchor: "
                            f"{raw_url}"
                        )

    return local_links, external_urls, errors
