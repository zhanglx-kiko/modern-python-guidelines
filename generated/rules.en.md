# Modern Python Guidelines — English Rule Quick Reference

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Status**: `1.1.0`
- **License**: [Apache License 2.0](../LICENSE)
- **Single Source of Truth**: Chinese rule specifications under [`handbook/rules/`](../handbook/rules/) (see [handbook/README.md](../handbook/README.md))
- **Structured Dictionary**: [`generated/rules.json`](./rules.json)
- **Implemented Rules**: 71

## Rule Index

| Rule ID | Level | Chapter | Python Scope | Coverage | Human Review | Tool Mappings | Summary |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [PY-AGT-001](../handbook/rules/PY-AGT-001.md) | Reference | Ch. 24 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately. |
| [PY-AGT-002](../handbook/rules/PY-AGT-002.md) | Reference | Ch. 24 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification. |
| [PY-ARC-001](../handbook/rules/PY-ARC-001.md) | Recommended | Ch. 17 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests. |
| [PY-ASY-001](../handbook/rules/PY-ASY-001.md) | Mandatory | Ch. 14 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent. |
| [PY-ASY-002](../handbook/rules/PY-ASY-002.md) | Recommended | Ch. 14 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N). |
| [PY-ASY-003](../handbook/rules/PY-ASY-003.md) | Recommended | Ch. 14 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Wrap awaits with asyncio.timeout; use timeout.expired() or a dedicated exception to tell your own deadline from an inner TimeoutError, and let external cancellation propagate. |
| [PY-CLI-001](../handbook/rules/PY-CLI-001.md) | Recommended | Ch. 17 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure. |
| [PY-CLI-002](../handbook/rules/PY-CLI-002.md) | Reference | Ch. 17 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Use argparse types/choices and early validation; error messages show the offending value class and how to fix. |
| [PY-CLS-001](../handbook/rules/PY-CLS-001.md) | Mandatory | Ch. 6 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body. |
| [PY-CLS-002](../handbook/rules/PY-CLS-002.md) | Reference | Ch. 6 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies. |
| [PY-CLS-003](../handbook/rules/PY-CLS-003.md) | Recommended | Ch. 6 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes. |
| [PY-CON-001](../handbook/rules/PY-CON-001.md) | Mandatory | Ch. 13 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`). |
| [PY-CON-002](../handbook/rules/PY-CON-002.md) | Recommended | Ch. 13 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal. |
| [PY-DBT-001](../handbook/rules/PY-DBT-001.md) | Mandatory | Ch. 16 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection. |
| [PY-DBT-002](../handbook/rules/PY-DBT-002.md) | Mandatory | Ch. 16 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Validate one immutable request snapshot before writing. Validate the original order number, creator, SKUs and counts on input and readback. Compare text exactly and preserve line order. Reject invalid data and conflicting replays without mutation. Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement. |
| [PY-DBT-003](../handbook/rules/PY-DBT-003.md) | Recommended | Ch. 16 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key. |
| [PY-DBT-004](../handbook/rules/PY-DBT-004.md) | Recommended | Ch. 16 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix. |
| [PY-DBT-005](../handbook/rules/PY-DBT-005.md) | Recommended | Ch. 16 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys. |
| [PY-EXC-001](../handbook/rules/PY-EXC-001.md) | Mandatory | Ch. 9 | `Python 3.11–3.15` | `partial` | Required | ruff (B904; configured) | When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`. |
| [PY-EXC-002](../handbook/rules/PY-EXC-002.md) | Mandatory | Ch. 9 | `Python 3.11–3.15` | `partial` | Required | ruff (E722; configured) | Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup. |
| [PY-EXC-003](../handbook/rules/PY-EXC-003.md) | Recommended | Ch. 9 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed. |
| [PY-FIO-001](../handbook/rules/PY-FIO-001.md) | Mandatory | Ch. 11 | `Python 3.11–3.15` | `manual` | Required | ruff (PLW1514; candidate) | Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit. |
| [PY-FIO-002](../handbook/rules/PY-FIO-002.md) | Recommended | Ch. 11 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target. |
| [PY-FUN-001](../handbook/rules/PY-FUN-001.md) | Mandatory | Ch. 5 | `Python 3.11–3.15` | `partial` | Required | ruff (B006; configured) | For independent state on omission, allocate on an explicit `is None` check. In-place APIs must preserve the identity of supplied empty and nonempty containers. Avoid `items or []`. Make intentional sharing explicit and review ownership, concurrency and cleanup. |
| [PY-FUN-002](../handbook/rules/PY-FUN-002.md) | Mandatory | Ch. 5 | `Python 3.11–3.15` | `partial` | Required | ruff (B023; configured) | Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters). |
| [PY-FUN-003](../handbook/rules/PY-FUN-003.md) | Recommended | Ch. 5 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters. |
| [PY-ITR-001](../handbook/rules/PY-ITR-001.md) | Mandatory | Ch. 4 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed. |
| [PY-ITR-002](../handbook/rules/PY-ITR-002.md) | Recommended | Ch. 4 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically. |
| [PY-LLM-001](../handbook/rules/PY-LLM-001.md) | Mandatory | Ch. 23 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing. |
| [PY-LLM-002](../handbook/rules/PY-LLM-002.md) | Recommended | Ch. 23 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters. |
| [PY-LOG-001](../handbook/rules/PY-LOG-001.md) | Recommended | Ch. 10 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation. |
| [PY-LOG-002](../handbook/rules/PY-LOG-002.md) | Mandatory | Ch. 10 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging. |
| [PY-LOG-003](../handbook/rules/PY-LOG-003.md) | Reference | Ch. 10 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics. |
| [PY-MEM-001](../handbook/rules/PY-MEM-001.md) | Reference | Ch. 22 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements. |
| [PY-MOD-001](../handbook/rules/PY-MOD-001.md) | Mandatory | Ch. 2 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points. |
| [PY-MOD-002](../handbook/rules/PY-MOD-002.md) | Mandatory | Ch. 2 | `Python 3.11–3.15` | `partial` | Required | ruff (F403; configured) | Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects. |
| [PY-MOD-003](../handbook/rules/PY-MOD-003.md) | Recommended | Ch. 2 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment. |
| [PY-NAM-001](../handbook/rules/PY-NAM-001.md) | Recommended | Ch. 1 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions. |
| [PY-NAM-002](../handbook/rules/PY-NAM-002.md) | Reference | Ch. 1 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Boolean names read as predicates; collection names are plural; avoid negated boolean names. |
| [PY-NET-001](../handbook/rules/PY-NET-001.md) | Mandatory | Ch. 15 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Bound attempts and jittered backoff by a monotonic deadline. After any uncertain order write, retry only if the server guarantees replay for the same scope, key and payload throughout the retry window. Keep it pending until authoritative reconciliation or confirmed success. |
| [PY-NET-002](../handbook/rules/PY-NET-002.md) | Recommended | Ch. 15 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Create one client/session per service with pool limits and timeouts; do not create a client per request. |
| [PY-NUM-001](../handbook/rules/PY-NUM-001.md) | Mandatory | Ch. 12 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate). |
| [PY-OBJ-001](../handbook/rules/PY-OBJ-001.md) | Mandatory | Ch. 3 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead. |
| [PY-OBJ-002](../handbook/rules/PY-OBJ-002.md) | Mandatory | Ch. 3 | `Python 3.11–3.15` | `partial` | Required | ruff (E711; configured) | Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs. |
| [PY-OBJ-003](../handbook/rules/PY-OBJ-003.md) | Recommended | Ch. 3 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members. |
| [PY-PER-001](../handbook/rules/PY-PER-001.md) | Recommended | Ch. 22 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change. |
| [PY-PER-002](../handbook/rules/PY-PER-002.md) | Reference | Ch. 22 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale. |
| [PY-PKG-001](../handbook/rules/PY-PKG-001.md) | Recommended | Ch. 18 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies. |
| [PY-PKG-002](../handbook/rules/PY-PKG-002.md) | Reference | Ch. 18 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors. |
| [PY-RES-001](../handbook/rules/PY-RES-001.md) | Mandatory | Ch. 10 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections. |
| [PY-SEC-001](../handbook/rules/PY-SEC-001.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values. |
| [PY-SEC-002](../handbook/rules/PY-SEC-002.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Bind every external value as a query parameter; table/column identifiers come from a fixed allowlist, never from input. |
| [PY-SEC-003](../handbook/rules/PY-SEC-003.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string. |
| [PY-SEC-004](../handbook/rules/PY-SEC-004.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation. |
| [PY-SEC-005](../handbook/rules/PY-SEC-005.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Resolve the joined path and require it to be relative to the allowed root before reading or writing. |
| [PY-SEC-006](../handbook/rules/PY-SEC-006.md) | Mandatory | Ch. 20 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison. |
| [PY-TIM-001](../handbook/rules/PY-TIM-001.md) | Mandatory | Ch. 12 | `Python 3.11–3.15` | `partial` | Required | ruff (DTZ005; configured) | Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time. |
| [PY-TIM-002](../handbook/rules/PY-TIM-002.md) | Reference | Ch. 12 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo. |
| [PY-TST-001](../handbook/rules/PY-TST-001.md) | Mandatory | Ch. 19 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files. |
| [PY-TST-002](../handbook/rules/PY-TST-002.md) | Recommended | Ch. 19 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset. |
| [PY-TST-003](../handbook/rules/PY-TST-003.md) | Recommended | Ch. 19 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations. |
| [PY-TST-004](../handbook/rules/PY-TST-004.md) | Reference | Ch. 19 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators. |
| [PY-TYP-001](../handbook/rules/PY-TYP-001.md) | Mandatory | Ch. 7 | `Python 3.11–3.15` | `partial` | Required | mypy (arg-type; configured) | When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation. |
| [PY-TYP-002](../handbook/rules/PY-TYP-002.md) | Recommended | Ch. 7 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls. |
| [PY-TYP-003](../handbook/rules/PY-TYP-003.md) | Reference | Ch. 7 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs. |
| [PY-VAL-001](../handbook/rules/PY-VAL-001.md) | Mandatory | Ch. 8 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone. |
| [PY-VAL-002](../handbook/rules/PY-VAL-002.md) | Recommended | Ch. 8 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe. |
| [PY-WEB-001](../handbook/rules/PY-WEB-001.md) | Recommended | Ch. 21 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts. |
| [PY-WEB-002](../handbook/rules/PY-WEB-002.md) | Recommended | Ch. 21 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable. |
| [PY-WEB-003](../handbook/rules/PY-WEB-003.md) | Recommended | Ch. 21 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id. |
| [PY-WEB-004](../handbook/rules/PY-WEB-004.md) | Reference | Ch. 21 | `Python 3.11–3.15` | `manual` | Required | None (behavioral tests + review) | Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window. |

## Rule Details

### PY-AGT-001 — Verify Target Python Version and Workspace State Before Edits; Report Tested Evidence Separately from Unverified Scope

- **Chinese Source**: [PY-AGT-001 (AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界)](../handbook/rules/PY-AGT-001.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 24 · AI Coding Agent Collaboration
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to AI coding agents participating in authoring, refactoring, documentation, and verification reporting.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Whether an AI coding agent respected authorization boundaries and reported honest verification evidence requires independent reproduction and human review.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/engineering_contracts.py`](../examples/patterns/engineering_contracts.py) (`build_verification_evidence_summary`) — Deterministically computes unverified minor versions from executed commands and exact final versions while rejecting pre-release tags.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`agent_infers_untested_minors_bug`) — Falsely infers untested intermediate minors (3.12, 3.13) as verified solely because 3.11 and 3.14 passed.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`)
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_metadata_and_report_recognize_only_supported_evidence`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.12 Standard Library — itertools.batched](https://docs.python.org/3.12/library/itertools.html#itertools.batched) (`python-stdlib-docs`, verified `2026-12-26`)
- [PEP 20 — The Zen of Python](https://peps.python.org/pep-0020/) (`pep`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — AI Coding Agent Pre-Flight & Honest Reporting](../handbook/conventions.md) (`lingxiao-decision`, verified `2026-12-16`)

### PY-AGT-002 — AI Edits Stay Minimal: Touch Only Task-Related Files; Propose Refactors Separately

- **Chinese Source**: [PY-AGT-002 (AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出)](../handbook/rules/PY-AGT-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 24 · AI Coding Agent Collaboration
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Every AI-agent code change; repo-wide formatting or migration tasks follow their stated scope but still land as separate commits.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can measure diff size, but which hunks are task-essential versus drive-by refactoring needs checking against the task.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`diff_scope_ok`) — diff_scope_ok normalizes paths before checking scope, rejecting same-prefix impostors like src_evil and traversals like src/../secret.py.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`diff_scope_ok_unsafe`) — diff_scope_ok_unsafe accepts any scope, so drive-by changes flood the diff beyond what reviewers can check.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_agt_002_diff_scope`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-ARC-001 — Decouple Core Business Logic from CLI/Web Adapters and Infrastructure via Structured Return Values or `Protocol`

- **Chinese Source**: [PY-ARC-001 (核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖)](../handbook/rules/PY-ARC-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 17 · Project Structure and Module Boundaries
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to projects combining domain logic with CLI, Web API, or batch entry points.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Static tools cannot evaluate whether domain boundaries stay cleanly decoupled from CLI/Web adapters.

**Executable Examples & Tests**:
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`import_replenishment_lines`) — Pure domain importer consumes an iterable of lines and returns a typed `ImportReport` with zero `print`/`sys.exit` coupling.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`monolithic_import_prints_directly`) — Couples domain parsing directly to terminal-formatted output lines, obstructing reuse by APIs or structured callers.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`)

**Authoritative Sources & Engineering Decisions**:
- [Python Packaging User Guide — src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) (`tool-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Library Core & Thin CLI/Web Adapter Separation](../examples/replenishment/__main__.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-ASY-001 — Complete Necessary Cleanup and Propagate Cancellation When Async Tasks Are Cancelled

- **Chinese Source**: [PY-ASY-001 (异步任务被取消时必须完成必要资源清理并允许取消向上传播)](../handbook/rules/PY-ASY-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 14 · Async Programming and Structured Concurrency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to coroutines and async resource handlers executing under `asyncio`, `asyncio.TaskGroup`, or `asyncio.timeout`.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy verifies that async coroutines release acquired resources on cancellation or refrain from swallowing `asyncio.CancelledError` via fallback returns.
- Cancellation propagation and `TaskGroup` interaction must be verified with deterministic event-loop tests using primitives such as `asyncio.Event`.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/async_cancellation.py`](../examples/patterns/async_cancellation.py) (`run_cancellable_batch_step`) — Acquires a tracked slot, waits deterministically via `asyncio.Event`, releases the slot in `finally`, and re-raises `asyncio.CancelledError`.
- Violation / Counterexample: [`fixtures/counterexamples/stage2_rule_gaps.py`](../fixtures/counterexamples/stage2_rule_gaps.py) (`run_swallowing_cancellation`) — Catches `asyncio.CancelledError` and returns a fallback string without re-raising, causing the task to report `task.cancelled() is False`.
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_compliant_cancellation_runs_cleanup_and_propagates_cancelled_error`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_compliant_task_group_cancels_sibling_cleanly_on_error`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_compliant_normal_completion_path_succeeds_and_releases_slot`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_counterexample_swallowing_cancellation_hides_cancelled_state`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_a3_swallowing_cancellation_inside_task_group_still_exits_but_distorts_state`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_a3_cancelling_single_task_in_task_group_lets_sibling_finish`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_a3_swallowing_cancellation_distorts_asyncio_timeout_contract`)
- Test: [`tests/test_rule_py_asy_001.py`](../tests/test_rule_py_asy_001.py) (`test_timeout_cancels_started_child_releases_slot_and_allows_reuse`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — asyncio Coroutines and Tasks (Task Cancellation & TaskGroup)](https://docs.python.org/3.15/library/asyncio-task.html#task-cancellation) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.11 Standard Library — asyncio Coroutines and Tasks](https://docs.python.org/3.11/library/asyncio-task.html) (`python-stdlib-docs`, verified `2026-12-16`)

### PY-ASY-002 — Bound Both Active Concurrency and Created Task Count in Async Batches; Avoid Event-Loop Blocking

- **Chinese Source**: [PY-ASY-002 (异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞)](../handbook/rules/PY-ASY-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 14 · Async Programming and Structured Concurrency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to `asyncio` pipelines processing large or streaming batches concurrently.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-17`

**Summary**: Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N).

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can detect unbounded task pre-allocation or indirect synchronous blocking I/O inside `async def` call chains.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/concurrency_and_net.py`](../examples/patterns/concurrency_and_net.py) (`run_bounded_async_batch`) — Uses a fixed worker pool consuming a bounded `asyncio.Queue` inside `TaskGroup`, bounding both active concurrency and task allocation.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`run_unbounded_task_fanout`) — Applies `Semaphore` while still pre-creating all N tasks upfront, which exhausts memory on large streams.
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count`)
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_asy_002_cancel_or_fault_drains_pool`)
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_gather_returns_distinct_failure_and_control_results`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 — asyncio queues](https://docs.python.org/3.15/library/asyncio-queue.html) (`python-stdlib-docs`, verified `2026-12-17`)
- [Python 3.15 Standard Library — asyncio Synchronization Primitives (`Semaphore`)](https://docs.python.org/3.15/library/asyncio-sync.html#asyncio.Semaphore) (`python-stdlib-docs`, verified `2026-12-17`)
- [Python 3.15 Standard Library — asyncio TaskGroup](https://docs.python.org/3.15/library/asyncio-task.html#task-groups) (`python-stdlib-docs`, verified `2026-12-17`)

### PY-ASY-003 — Use asyncio.timeout for Async Deadlines and Distinguish Timeout from External Cancellation

- **Chinese Source**: [PY-ASY-003 (异步超时应用 asyncio.timeout 并区分超时与外部取消)](../handbook/rules/PY-ASY-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 14 · Async Programming and Structured Concurrency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Setting deadlines on async calls on Python 3.11+; indefinite long connections use heartbeats and idle timeouts, not a total deadline.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Wrap awaits with asyncio.timeout; use timeout.expired() or a dedicated exception to tell your own deadline from an inner TimeoutError, and let external cancellation propagate.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether a caught CancelledError is your own timeout or external cancellation, nor how budgets nest.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`fetch_with_deadline`) — fetch_with_deadline wraps the wait in asyncio.timeout; its own expiry raises DeadlineExceededError while inner TimeoutError and external cancellation propagate untouched.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`nested_deadline_budget`) — Inner budgets must fit inside the outer one.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`fetch_no_deadline_unsafe`) — fetch_no_deadline_unsafe waits forever on a stuck peer, hanging shutdown along with it.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`inner_budget_unsafe`) — Counterexample for PY-ASY-003: each inner gets the whole budget.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_asy_003_timeout_distinguished`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — asyncio.timeout](https://docs.python.org/3/library/asyncio-task.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-CLI-001 — CLIs Must Separate stdout from stderr and Encode Outcome Classes in Exit Codes

- **Chinese Source**: [PY-CLI-001 (CLI 应分离 stdout 与 stderr 并用退出码表达结果类别)](../handbook/rules/PY-CLI-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 17 · Project Structure and Module Boundaries
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Command-line tools consumed by scripts and pipes; purely interactive tools may relax this, though errors on stderr remain good practice.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell result lines from progress lines, nor whether exit-code semantics are documented.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`cli_exit_code`) — cli_exit_code splits outcomes into 0 success, 1 runtime failure, 2 usage error, so callers know what to do next.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`emit_batch_results`) — Results to stdout, per-item failures to stderr.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`cli_exit_code_unsafe`) — cli_exit_code_unsafe always returns 0, so scripts believe everything succeeded and failures vanish.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`emit_batch_results_unsafe`) — Counterexample for PY-CLI-001: failures mixed into stdout, exit 0.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_cli_001_exit_code_classes`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-CLI-002 — Validate CLI Arguments Early with Actionable Usage Hints

- **Chinese Source**: [PY-CLI-002 (CLI 参数应在入口快速校验并给出可行动的用法提示)](../handbook/rules/PY-CLI-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 17 · Project Structure and Module Boundaries
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Argument validation at CLI entry; config-driven tools apply the same principle at config load. Internal scripts may simplify messages but not skip checks.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Use argparse types/choices and early validation; error messages show the offending value class and how to fix.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot judge whether an error message is actionable for users or whether a dangerous operation needs confirmation.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`parse_positive_int`) — parse_positive_int plugs into argparse as a type callable, rejecting zero and negatives at entry with a clear expectation.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`build_cli_parser`) — Entry-point validation declared, not hand-rolled.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`plan_dangerous_action`) — Preview by default; execute only on explicit confirm.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`parse_positive_int_unsafe`) — parse_positive_int_unsafe only calls int(), letting 0 and negatives through to fail later inside the logic.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`plan_dangerous_action_unsafe`) — Counterexample for PY-CLI-002: overwrites without asking anyone.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_cli_002_argument_validation`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — argparse](https://docs.python.org/3/library/argparse.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-CLS-001 — Never Share Mutable Objects as Class Attributes; Use `default_factory` for Mutable Dataclass Fields

- **Chinese Source**: [PY-CLS-001 (禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory`)](../handbook/rules/PY-CLS-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 6 · Classes, Data Models, and Composition
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to instance-level mutable state in ordinary classes and dataclasses.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Initialize per-instance mutable containers inside `__init__` or via `dataclasses.field(default_factory=...)`, or use immutable tuples in frozen value objects; never place per-instance mutable lists/dicts on the class body.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Since 3.11 dataclasses use unhashability as a proxy for mutable defaults. Hashable mutable objects and shared factory results can evade this check.
- Both baseline Ruff and strict mypy accept mutable class attributes on ordinary classes; behavioral isolation tests and code review are required.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`MutableOrderDraft`) — Mutable dataclass isolates per-instance lists via `field(default_factory=list)`.
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`FinalizedOrder`) — Immutable snapshot dataclass uses `frozen=True, slots=True` and `tuple[str, ...]`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`SharedTagsBrokenOrder`) — Defines `tags: list[str] = []` on the class body so separate order instances share and corrupt one list.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_cls_001_isolated_default_factory_and_frozen_tuple_vs_shared_class_attr`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Tutorial — Class and Instance Variables](https://docs.python.org/3.15/tutorial/classes.html#class-and-instance-variables) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.15 Standard Library — dataclasses (`default_factory` & Mutable Default Values)](https://docs.python.org/3.15/library/dataclasses.html#mutable-default-values) (`python-stdlib-docs`, verified `2026-12-16`)

### PY-CLS-002 — Choose `dataclass`, `NamedTuple`, `TypedDict`, or `Protocol` by Data Role and Decoupling Needs

- **Chinese Source**: [PY-CLS-002 (按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol`)](../handbook/rules/PY-CLS-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 6 · Classes, Data Models, and Composition
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 when selecting Pythonic data carriers and collaborator abstractions.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Select `dataclass(frozen=True, slots=True)` for domain value objects, `NamedTuple` for lightweight unpackable tuples, `TypedDict` for JSON-shaped dicts, and `Protocol` for structural collaborator decoupling instead of mechanical Java-style inheritance hierarchies.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Selecting between dataclasses, NamedTuples, TypedDicts, and Protocols is a design trade-off that static tools cannot adjudicate beyond type consistency.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`summarize_order_value`) — Combines `Protocol` for structural decoupling, `NamedTuple` for immutable quotes, and `TypedDict` for dict-shaped boundary output.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`summarize_order_with_untyped_tuples`) — Contrast approach using raw positional tuples (`item[1] * item[2]`) and an untyped dict, which stays valid Python yet becomes brittle as fields evolve.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_cls_002_protocol_typeddict_namedtuple_role_selection`)

**Authoritative Sources & Engineering Decisions**:
- [Python Typing Specification — Protocols & TypedDict](https://typing.python.org/en/latest/spec/protocol.html) (`typing-spec`, verified `2026-12-16`)
- [Python 3.15 Standard Library — dataclasses & typing.NamedTuple](https://docs.python.org/3.15/library/dataclasses.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Pythonic Data Modeling Trade-offs](../handbook/chapters/06-classes-and-data-models.md) (`lingxiao-decision`, verified `2026-12-16`)

### PY-CLS-003 — Prefer Composition and Protocol Interfaces; Deep Inheritance Needs Justification

- **Chinese Source**: [PY-CLS-003 (优先组合与 Protocol 接口，深继承层级须有明确理由)](../handbook/rules/PY-CLS-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 6 · Classes, Data Models, and Composition
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: When reaching for inheritance to reuse behavior or binding cross-module dependencies to concrete classes; framework-mandated inheritance follows the framework.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Compose behavior from small objects; depend on Protocol shapes instead of concrete base classes.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can count inheritance depth, but whether it is a true is-a or borrowing one method is a domain judgment.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`total_with_pricer`) — total_with_pricer depends only on the Pricer Protocol shape; anything with price_cents injects cleanly, fakes included.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`DiscountedPricer`) — DiscountedPricer wraps any Pricer by composition to apply a discount, inheriting nothing.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`DeepPricerHierarchyUnsafe`) — DeepPricerHierarchyUnsafe stacks three inheritance layers to reuse pricing, forcing unrelated export/audit methods on the subclass.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_cls_003_protocol_composition`)

**Authoritative Sources & Engineering Decisions**:
- [Python Typing Specification — Protocols](https://typing.python.org/en/latest/spec/protocol.html) (`typing-spec`, verified `2026-12-27`)

### PY-CON-001 — Protect Cross-Thread Mutable State Invariants Explicitly; Never Rely on the GIL for Business Thread Safety

- **Chinese Source**: [PY-CON-001 (跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证)](../handbook/rules/PY-CON-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 13 · Threads, Processes, and Shared State
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 on both standard GIL CPython and free-threaded builds whenever multiple threads share mutable business state.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`).

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can detect race conditions, insufficient lock granularity around compound invariants, lock-order deadlocks, or free-threaded C extension issues.
- The eight-worker test compares receipts with capacity. It does not establish compatibility of native extensions or production throughput.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/concurrency_and_net.py`](../examples/patterns/concurrency_and_net.py) (`BoundedInventoryCounter`) — Wraps both cap validation and increment inside one `threading.Lock` critical section to uphold `max_boxes`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`UnsafeBoundedInventoryCounter`) — Unlocked check-then-act counter whose cap breach and lost update are deterministically reproduced via `threading.Barrier`.
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots`)
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_con_001_contended_reservations_match_independent_receipts`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — threading (Lock Objects)](https://docs.python.org/3.15/library/threading.html#lock-objects) (`python-stdlib-docs`, verified `2026-12-16`)
- [PEP 703 — Making the Global Interpreter Lock Optional in CPython & PEP 779 — Criteria for supported status for free-threaded Python](https://peps.python.org/pep-0779/) (`pep`, verified `2026-12-16`)

### PY-CON-002 — Producer-Consumer Queues Must Be Bounded with Backpressure

- **Chinese Source**: [PY-CON-002 (生产者消费者队列应有界，满时背压而非无限堆积)](../handbook/rules/PY-CON-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 13 · Threads, Processes, and Shared State
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Queues handing work between threads or tasks; provably bounded small batches may skip the bound if documented, and only droppable telemetry may use drop policies.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot see producer/consumer rate mismatch or whether full should block or shed; queue-depth monitoring is invisible to them.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`make_bounded_queue`) — make_bounded_queue requires a positive maxsize and rejects 0-as-unbounded, so producers feel backpressure.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`BoundedWorkQueue`) — Bounded queue with a stated full/close policy.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`make_unbounded_queue_unsafe`) — make_unbounded_queue_unsafe uses the default unbounded queue; under overload work piles up until slow becomes OOM.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`DroppingQueueUnsafe`) — Counterexample for PY-CON-002: shutdown drops accepted work.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_con_002_bounded_queue`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — queue](https://docs.python.org/3/library/queue.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-DBT-001 — Ensure Multi-Step Database Writes Roll Back Completely on Failure and Verify Final Persisted State

- **Chinese Source**: [PY-DBT-001 (多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态)](../handbook/rules/PY-DBT-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 16 · Databases, Transactions, and Cache Consistency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to relational database write operations spanning multiple dependent statements (such as order headers and line items) and their persistence tests.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can verify whether dependent SQL writes share a single atomic transaction, roll back cleanly on failure, or properly close `sqlite3.Connection` handles.
- Isolated SQLite tests prove local transaction orchestration on SQLite only and must not be extrapolated as concurrency or isolation-level guarantees for PostgreSQL or MySQL.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`save_replenishment_order_atomic`) — Uses `contextlib.closing` for deterministic closing and explicit `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` across order header and all line items, rolling back completely on any error.
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`read_persisted_order_snapshot`) — Reads both tables independently of the writer, rejecting invalid text or box counts and retaining orphan lines for inspection.
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`reserve_inventory`) — Roll back the entire reservation on a shortage.
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`_insert_order`) — Both write paths bind the frozen values in a single transaction.
- Violation / Counterexample: [`fixtures/counterexamples/stage2_rule_gaps.py`](../fixtures/counterexamples/stage2_rule_gaps.py) (`save_replenishment_order_partial_commit`) — Commits after inserting the header and each line item, leaving an orphaned order header and first line persisted when the second line violates `CHECK (boxes > 0)`.
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_compliant_atomic_order_commit_persists_header_and_all_lines`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_compliant_atomic_order_rolls_back_completely_when_second_line_fails`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_counterexample_partial_commit_leaves_corrupt_orphan_rows`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_a4_primary_key_conflict_rolls_back_and_preserves_existing_order`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_stock_race_and_multi_line_rollback`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_atomic_writer_rejects_invalid_input`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_new_table_rejects_invalid_boxes_even_with_direct_sql`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_invalid_order_text_cannot_create_or_replay`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_atomic_order_preserves_unicode_and_bytes_like_text`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../tests/test_order_workflow.py) (`lingxiao-decision`, verified `2026-12-18`)
- [Python 3.15 Standard Library — sqlite3 (Controlling Transactions & Connection Context Manager)](https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute) (`python-stdlib-docs`, verified `2026-12-17`)
- [SQLite Documentation — PRAGMA foreign_keys](https://www.sqlite.org/pragma.html#pragma_foreign_keys) (`tool-docs`, verified `2026-12-17`)
- [Python 3.11 Standard Library — sqlite3](https://docs.python.org/3.11/library/sqlite3.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [PEP 249 — Python Database API Specification v2.0](https://peps.python.org/pep-0249/) (`pep`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Independent Connection Persistence Verification](../examples/patterns/sqlite_transactions.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-DBT-002 — Enforce Uniqueness and Idempotency via Database Constraints and Verify SQLite `PRAGMA foreign_keys` Outside Active Transactions

- **Chinese Source**: [PY-DBT-002 (关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认)](../handbook/rules/PY-DBT-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 16 · Databases, Transactions, and Cache Consistency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to relational database persistence enforcing uniqueness, foreign keys, and idempotent write submission.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Validate one immutable request snapshot before writing. Validate the original order number, creator, SKUs and counts on input and readback. Compare text exactly and preserve line order. Reject invalid data and conflicting replays without mutation. Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy detects silent no-op `PRAGMA foreign_keys = ON` inside active SQLite transactions or verifies database-enforced idempotency conflicts.
- Static checks cannot establish storage classes or lossless readback. SQLite behavioral tests prove SQLite semantics only and must not be extrapolated to PostgreSQL or MySQL.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`open_sqlite_foreign_keys_verified`) — Enables `PRAGMA foreign_keys = ON` outside any active transaction and reads back `1` (3.11–3.15 compatible; sibling helper covers 3.12+ PEP 249 order).
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`submit_order_idempotent_sqlite`) — Enforces idempotency via DB PRIMARY KEY: identical replays return persisted state while payload mismatches raise `IdempotencyConflictError`.
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`read_persisted_order_detail`) — Check both stored keys and validate the raw creator, SKUs and counts. Never stringify bytes or truncate a REAL count.
- Compliant: [`examples/patterns/sqlite_transactions.py`](../examples/patterns/sqlite_transactions.py) (`_order_text`) — Validate nonblank Unicode order numbers and creators without rewriting their spelling.
- Violation / Counterexample: [`fixtures/counterexamples/stage2_rule_gaps.py`](../fixtures/counterexamples/stage2_rule_gaps.py) (`enable_sqlite_fk_inside_active_tx_bug`) — Explicitly starts with foreign keys OFF and attempts to enable them inside BEGIN, leaving foreign keys disabled (`0`) and allowing orphan child inserts.
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_a1_sqlite_foreign_key_ordering_and_enforcement`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload`)
- Test: [`tests/test_rule_py_dbt_001.py`](../tests/test_rule_py_dbt_001.py) (`test_fk_enabled_cannot_be_disabled_inside_transaction`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_persist_and_compare_one_payload_snapshot`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_invalid_boxes_cannot_create_or_replay_an_order`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_invalid_stored_boxes_block_readback_and_replay`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_concurrent_order_replay_requires_same_creator_and_ordered_lines`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_order_submission_never_adopts_orphan_lines`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_invalid_order_text_cannot_create_or_replay`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_invalid_stored_text_blocks_both_readers_and_replay`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_sql_equality_does_not_validate_stored_order_numbers`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_real_text_round_trips_without_normalization`)

**Authoritative Sources & Engineering Decisions**:
- [SQLite — Datatypes In SQLite, Type Affinity](https://www.sqlite.org/datatype3.html#type_affinity) (`tool-docs`, verified `2026-12-18`)
- [Python 3.11 — sqlite3, SQLite and Python types](https://docs.python.org/3.11/library/sqlite3.html#sqlite-and-python-types) (`python-stdlib-docs`, verified `2026-12-18`)
- [Python 3.14 — sqlite3, SQLite and Python types](https://docs.python.org/3.14/library/sqlite3.html#sqlite-and-python-types) (`python-stdlib-docs`, verified `2026-12-18`)
- [Python 3.15 — sqlite3, SQLite and Python types](https://docs.python.org/3.15/library/sqlite3.html#sqlite-and-python-types) (`python-stdlib-docs`, verified `2026-12-18`)
- [Python 3.11 — Text Sequence Type, str](https://docs.python.org/3.11/library/stdtypes.html#str) (`python-stdlib-docs`, verified `2026-12-18`)
- [Python 3.14 — Text Sequence Type, str](https://docs.python.org/3.14/builtins/stdtypes.html#str) (`python-stdlib-docs`, verified `2026-12-18`)
- [Python 3.15 — Text Sequence Type, str](https://docs.python.org/3.15/builtins/stdtypes.html#str) (`python-stdlib-docs`, verified `2026-12-18`)
- [凌霄版补货单 SKU 和箱数契约](../handbook/rules/PY-VAL-001.md) (`lingxiao-decision`, verified `2026-12-18`)
- [SQLite Documentation — PRAGMA foreign_keys & Foreign Key Support](https://www.sqlite.org/pragma.html#pragma_foreign_keys) (`tool-docs`, verified `2026-12-17`)
- [Python 3.15 Standard Library — sqlite3 Transaction Control via `autocommit`](https://docs.python.org/3.15/library/sqlite3.html#transaction-control-via-the-autocommit-attribute) (`python-stdlib-docs`, verified `2026-12-17`)

### PY-DBT-003 — Queries Should Use Indexes and Avoid N+1: Batch Fetch, Select Needed Columns, Stable Ordering

- **Chinese Source**: [PY-DBT-003 (查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序)](../handbook/rules/PY-DBT-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 16 · Databases, Transactions, and Cache Consistency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Hot database read paths: lists joining related data, pagination, exports; small lookup tables and one-off repair scripts are exempt.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot count queries actually issued at runtime or whether the plan uses an index under real data distribution.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`fetch_names_batched`) — fetch_names_batched fetches all names for a batch of ids in one IN query, then assembles a dict in memory.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`recent_users`) — Only needed columns, stable order, bounded rows.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`fetch_names_n_plus_1_unsafe`) — fetch_names_n_plus_1_unsafe queries once per id in a loop, so round trips and latency grow linearly with the batch.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`recent_users_unsafe`) — Counterexample for PY-DBT-003: SELECT * with no order and no bound.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_dbt_003_batched_fetch`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-DBT-004 — Migrations Must Be Reversible or Forward-Fixable; Use Expand-Contract for Schema Changes

- **Chinese Source**: [PY-DBT-004 (数据库迁移应可回滚或向前修复，结构变更走 expand-contract)](../handbook/rules/PY-DBT-004.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 16 · Databases, Transactions, and Cache Consistency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Schema changes on a live database — renames, column drops, table splits; tables not yet launched are exempt.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot judge which code versions run during a rolling deploy, how long backfill takes, or lock impact.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`migration_plan`) — migration_plan splits a rename into add column, backfill with dual-write, switch reads, then drop the old column, with a failure stop point.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`apply_migration_steps`) — Idempotent migration runner with a version record.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`migration_plan_unsafe`) — migration_plan_unsafe renames in place in the same release as new code, so old instances break during rolling deploy.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`rerun_migration_unsafe`) — Counterexample for PY-DBT-004: every step re-runs, record or not.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_dbt_004_expand_contract_order`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-DBT-005 — Caches Need Invalidation, Capacity Bounds, and Protection against Penetration, Stampede, and Avalanche

- **Chinese Source**: [PY-DBT-005 (缓存应有失效策略与容量上限，防穿透、击穿与雪崩)](../handbook/rules/PY-DBT-005.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 16 · Databases, Transactions, and Cache Consistency
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: When caching hot data, in-process or Redis alike; strongly consistent reads skip cache or validate on read-through.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot see stampede pressure on hot keys or whether the invalidation policy matches freshness requirements.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`ttl_with_jitter`) — ttl_with_jitter jitters TTL downward by up to 20% so keys written together spread out without ever outliving the freshness bound.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`BoundedTtlCache`) — Capacity-bounded cache with negative caching.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`ttl_fixed_unsafe`) — ttl_fixed_unsafe gives every key the same fixed TTL, so a warmed batch expires at once and stampedes the database.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`UnboundedCacheUnsafe`) — Counterexample for PY-DBT-005: no expiry, no capacity, no negative TTL.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_dbt_005_ttl_jitter_spreads_expiry`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-EXC-001 — Explicitly Preserve or Decide Exception Chaining When Translating to Domain Errors

- **Chinese Source**: [PY-EXC-001 (在异常边界转换为领域异常时必须显式保留或裁决原始原因链)](../handbook/rules/PY-EXC-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 9 · Exception Handling and Error Models
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 at every exception boundary translating low-level exceptions into domain or public API exceptions inside `except` blocks.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: When raising a new domain exception inside an `except` block, explicitly chain the original cause via `raise DomainError(...) from exc` (or use `from None` only when deliberately suppressing sensitive/irrelevant internal context at an external boundary); never emit an unchained bare `raise DomainError(...)`.

**Tool Mappings**:
- `ruff` (`B904`, status=`configured`): Ruff 0.17.7 B904 Checks each translation without an explicit cause in the two exception handlers.

**Not Covered by Static Tools**:
- Static checks only verify presence of a `from` clause and cannot judge whether a boundary requires `from exc` versus redacting via `from None`, nor whether domain context is accurate and secret-free.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`parse_order_payload_strict`) — Translates `json.JSONDecodeError` and `ValueError` into `ReplenishmentParseError` via `raise ... from exc`, preserving explicit `__cause__`.
- Violation / Counterexample: [`fixtures/violations/exception_chain.py`](../fixtures/violations/exception_chain.py) (`parse_order_payload_loses_cause`) — Raises `ReplenishmentParseError(...)` inside `except` without `from exc`, leaving `__cause__` as `None`.
- Test: [`tests/test_rule_py_exc_001.py`](../tests/test_rule_py_exc_001.py) (`test_compliant_parse_order_payload_succeeds_for_valid_input`)
- Test: [`tests/test_rule_py_exc_001.py`](../tests/test_rule_py_exc_001.py) (`test_compliant_translation_preserves_explicit_json_and_validation_causes`)
- Test: [`tests/test_rule_py_exc_001.py`](../tests/test_rule_py_exc_001.py) (`test_counterexample_omits_from_clause_and_leaves_cause_none`)
- Test: [`tests/test_rule_py_exc_001.py`](../tests/test_rule_py_exc_001.py) (`test_compliant_parser_reuses_strict_json_contract_for_duplicate_keys_and_nan`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Language Reference — The `raise` statement (Exception Chaining)](https://docs.python.org/3.15/reference/simple_stmts.html#the-raise-statement) (`python-language-reference`, verified `2026-12-16`)
- [Python 3.15 Standard Library — Built-in Exceptions (Exception context)](https://docs.python.org/3.15/builtins/exceptions.html#exception-context) (`python-stdlib-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Explicit Exception Chaining Adjudication](../examples/patterns/core_patterns.py) (`lingxiao-decision`, verified `2026-12-16`)
- [PEP 409 — Suppressing exception context](https://peps.python.org/pep-0409/) (`pep`, verified `2026-12-18`)
- [PEP 415 — Implement context suppression with exception attributes](https://peps.python.org/pep-0415/) (`pep`, verified `2026-12-18`)
- [Ruff Rule B904 — raise-without-from-inside-except](https://docs.astral.sh/ruff/rules/raise-without-from-inside-except/) (`tool-docs`, verified `2026-12-26`)

### PY-EXC-002 — Forbid Bare `except:` Clauses and Silent Suppression of Business Errors or Control Signals

- **Chinese Source**: [PY-EXC-002 (禁止裸 `except:` 与静默吞掉业务异常或系统控制信号)](../handbook/rules/PY-EXC-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 9 · Exception Handling and Error Models
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to all exception handling, top-level boundaries, and cleanup code.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup.

**Tool Mappings**:
- `ruff` (`E722`, status=`configured`): Ruff `E722` (`bare-except`) is already active via the existing `E7` group in root `pyproject.toml` and catches bare `except:` syntax, but does not catch explicit `except BaseException:` swallowing.

**Not Covered by Static Tools**:
- Ruff `E722` (already active via `E7` in root `pyproject.toml`) catches syntax-level bare `except:` only, not explicit `except BaseException: return 0` or overly broad `except Exception: return None`.
- Distinguishing legitimate cleanup-and-reraise `except BaseException:` blocks from signal-swallowing bugs requires behavioral tests and code review.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/resources_and_io.py`](../examples/patterns/resources_and_io.py) (`parse_box_count_safe_errors`) — Catches only expected `ValueError` while allowing control signals and unexpected errors to propagate.
- Violation / Counterexample: [`fixtures/violations/bare_except.py`](../fixtures/violations/bare_except.py) (`parse_boxes_bare_except_violation`) — Uses bare `except:` catching `BaseException`, caught statically by Ruff `E722`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`parse_boxes_swallowing_all_exceptions`) — Explicitly writes `except BaseException: return 0`, bypassing `E722` and silently swallowing `KeyboardInterrupt`.
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_py_exc_002_narrow_except_propagates_control_signals`)

**Authoritative Sources & Engineering Decisions**:
- [PEP 8 — Programming Recommendations (Bare except)](https://peps.python.org/pep-0008/#programming-recommendations) (`pep`, verified `2026-12-16`)
- [Python 3.15 Standard Library — Built-in Exceptions Hierarchy](https://docs.python.org/3.15/builtins/exceptions.html#exception-hierarchy) (`python-stdlib-docs`, verified `2026-12-16`)
- [Ruff Rule E722 — bare-except](https://docs.astral.sh/ruff/rules/bare-except/) (`tool-docs`, verified `2026-12-16`)

### PY-EXC-003 — Domain Exceptions Form a Hierarchy: One Base to Catch, Subtypes for Retryability

- **Chinese Source**: [PY-EXC-003 (领域异常应成层次：基类统一捕获，子类区分可重试与不可重试)](../handbook/rules/PY-EXC-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 9 · Exception Handling and Error Models
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Cross-module public interfaces and retrying call chains; small tools may use standard exceptions, and programming errors stay unwrapped.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell which failures deserve retries; error-code design depends on how callers react.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`DomainError`) — DomainError is the catch-all base; TransientError marks itself retryable with a code, so callers branch on fields, not message text.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`PermanentError`) — Retrying will not help (validation, permission).
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`should_retry`) — Retry decided by type, never by message text.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`domain_error_fields`) — Boundary conversion reads fields, not prose.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`raise_bare_unsafe`) — raise_bare_unsafe raises a bare RuntimeError saying 'something failed', leaving callers unable to decide on retries.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`should_retry_unsafe`) — Counterexample for PY-EXC-003: retry decided by matching prose.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_exc_003_exception_hierarchy`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — exceptions](https://docs.python.org/3/builtins/exceptions.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-FIO-001 — Specify Explicit UTF-8 Encoding for Text Files and Subprocesses; Never Mask Errors with `errors="ignore"`

- **Chinese Source**: [PY-FIO-001 (文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误)](../handbook/rules/PY-FIO-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 11 · Files, Paths, Encoding, and Serialization
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to cross-platform text file I/O, subprocess decoding, and durable file replacement.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit.

**Tool Mappings**:
- `ruff` (`PLW1514`, status=`candidate`): In Ruff 0.17.7, `PLW1514` (`unspecified-encoding`) is a preview-only candidate rule (no effect without preview mode); combine `python -X warn_default_encoding` with cross-encoding tests.

**Not Covered by Static Tools**:
- In pinned `Ruff 0.17.7`, `PLW1514` (`unspecified-encoding`) remains preview-only (no effect without `preview = true`), so neither root `pyproject.toml` nor stable downstream templates enable it; pair `python -X warn_default_encoding` with cross-encoding tests.
- Static checks do not prevent silent data loss via `errors='ignore'` or verify atomic replacement boundaries across filesystems and Windows file locks.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/resources_and_io.py`](../examples/patterns/resources_and_io.py) (`read_utf8_lines_strict`) — Reads text with explicit `encoding='utf-8'`, raising `UnicodeDecodeError` on corrupt bytes.
- Compliant: [`examples/patterns/resources_and_io.py`](../examples/patterns/resources_and_io.py) (`write_text_atomic_utf8`) — Writes UTF-8 LF text into a sibling temp file and replaces via `os.replace` with failure cleanup.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`read_utf8_ignoring_errors_bug`) — Silently drops invalid UTF-8 bytes via `errors='ignore'`, masking data corruption.
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_py_fio_001_explicit_utf8_strict_and_atomic_replace`)

**Authoritative Sources & Engineering Decisions**:
- [PEP 686 — Make UTF-8 mode default](https://peps.python.org/pep-0686/) (`pep`, verified `2026-12-16`)
- [Python 3.15 Standard Library — os.replace](https://docs.python.org/3.15/library/os.html#os.replace) (`python-stdlib-docs`, verified `2026-12-16`)
- [Ruff Rule PLW1514 — unspecified-encoding](https://docs.astral.sh/ruff/rules/unspecified-encoding/) (`tool-docs`, verified `2026-12-16`)

### PY-FIO-002 — Write Files Atomically via Temp File plus os.replace

- **Chinese Source**: [PY-FIO-002 (文件写入应原子化：写临时文件后 os.replace，防半成品)](../handbook/rules/PY-FIO-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 11 · Files, Paths, Encoding, and Serialization
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Overwriting files where a half-written result hurts — config and state files; append logs use append mode, huge files need disk headroom checks.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell how bad losing this file is or whether fsync-level durability is required.
- Atomic replace swaps the inode: the example preserves permission bits only, not owner, ACLs, xattrs, or hard links.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`write_text_atomic`) — write_text_atomic writes a same-directory temp file then os.replace, so readers see old or new, never half; failures clean up.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`write_text_direct_unsafe`) — write_text_direct_unsafe overwrites the target directly; a crash mid-write destroys the original.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_fio_002_atomic_write`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — os.replace / tempfile](https://docs.python.org/3/library/os.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-FUN-001 — Avoid Accidental Shared Mutable State via Default Parameter Values

- **Chinese Source**: [PY-FUN-001 (避免默认参数导致意外共享可变状态)](../handbook/rules/PY-FUN-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 5 · Functions, Parameters, and Call Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to functions and methods whose omitted parameters should yield independent mutable containers.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: For independent state on omission, allocate on an explicit `is None` check. In-place APIs must preserve the identity of supplied empty and nonempty containers. Avoid `items or []`. Make intentional sharing explicit and review ownership, concurrency and cleanup.

**Tool Mappings**:
- `ruff` (`B006`, status=`configured`): Enabled in pyproject.toml under [tool.ruff.lint] select; tools.check_diagnostics reads this metadata directly and verifies exactly 1 B006 finding on mutable_default.py during full-fixtures scanning.

**Not Covered by Static Tools**:
- Ruff B006 ignores parameters annotated with immutable types (for example, Sequence[int] = []).
- Mutable defaults bound via module-level variables rather than inline literals are outside B006.
- Ruff B006 does not catch `items or []` logic bugs that break caller-supplied empty list identity.
- Ruff marks the B006 autofix as unsafe and it must not be blindly enabled for intentional caching patterns.

**Executable Examples & Tests**:
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`collect_box_quantities`) — Defaults to None with an explicit `is None` check, creating per-call lists while preserving identity for caller-supplied empty and non-empty lists.
- Violation / Counterexample: [`fixtures/violations/mutable_default.py`](../fixtures/violations/mutable_default.py) (`collect_boxes_violation`) — Uses mutable default `items: list[int] = []`, causing omitted-argument calls to share and mutate the same list object.
- Violation / Counterexample: [`fixtures/counterexamples/runtime_validation_gaps.py`](../fixtures/counterexamples/runtime_validation_gaps.py) (`collect_boxes_truthy_fallback`) — Bypasses Ruff B006 by defaulting to None, yet `items or []` treats an explicit empty list as falsy and breaks caller list identity.
- Test: [`tests/test_rule_py_fun_001.py`](../tests/test_rule_py_fun_001.py) (`test_violation_shares_default_list_identity_and_mutates_previous_result`)
- Test: [`tests/test_rule_py_fun_001.py`](../tests/test_rule_py_fun_001.py) (`test_compliant_omitted_calls_return_independent_lists`)
- Test: [`tests/test_rule_py_fun_001.py`](../tests/test_rule_py_fun_001.py) (`test_compliant_explicit_empty_list_preserves_identity`)
- Test: [`tests/test_rule_py_fun_001.py`](../tests/test_rule_py_fun_001.py) (`test_compliant_explicit_non_empty_list_mutates_in_place`)
- Test: [`tests/test_rule_py_fun_001.py`](../tests/test_rule_py_fun_001.py) (`test_truthy_fallback_counterexample_breaks_empty_list_identity`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/replenishment/importer.py) (`lingxiao-decision`, verified `2026-12-18`)
- [Python 3.11 Language Reference — Function definitions (default parameter evaluation)](https://docs.python.org/3.11/reference/compound_stmts.html#function-definitions) (`python-language-reference`, verified `2026-12-15`)
- [Python 3.15 Language Reference — Function definitions (default parameter evaluation)](https://docs.python.org/3.15/reference/compound_stmts.html#function-definitions) (`python-language-reference`, verified `2026-12-15`)
- [Ruff Rule B006 — mutable-parameter-default](https://docs.astral.sh/ruff/rules/mutable-parameter-default/) (`tool-docs`, verified `2026-12-15`)
- [Google Python Style Guide — 2.12 Default Argument Values](https://google.github.io/styleguide/pyguide.html#212-default-argument-values) (`style-guide`, verified `2026-12-15`)

### PY-FUN-002 — Explicitly Capture Per-Iteration Values When Building Deferred Closures Inside Loops

- **Chinese Source**: [PY-FUN-002 (循环内构建延迟执行的闭包时必须显式捕获当次迭代值)](../handbook/rules/PY-FUN-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 5 · Functions, Parameters, and Call Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to functions and lambdas constructed inside loops or comprehensions that are invoked after the iteration advances.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Closures in Python look up loop variables lazily at call time; when building deferred callbacks inside loops, bind each iteration's value explicitly via a factory function or `functools.partial` (preferring clean callback signatures over leaking default-argument parameters).

**Tool Mappings**:
- `ruff` (`B023`, status=`configured`): Ruff 0.17.7 B023 Checks the use of the loop variable inside the deferred callback.

**Not Covered by Static Tools**:
- Static analysis cannot reliably distinguish intentional late binding to shared live state from accidental loop-variable capture across indirect assignments.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`make_sku_dispatcher`) — Uses a dedicated factory function parameter to create a per-iteration scope capturing `sku` without polluting the returned callback signature.
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`build_sku_dispatchers`) — Builds independent per-SKU deferred dispatch callbacks by invoking `make_sku_dispatcher(sku)` per iteration.
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`build_sku_dispatchers_with_partial`) — Demonstrates the equivalent `functools.partial` binding approach for top-level functions.
- Violation / Counterexample: [`fixtures/violations/late_binding.py`](../fixtures/violations/late_binding.py) (`build_sku_dispatchers_late_binding`) — Defines a closure referencing the loop variable `sku` directly inside `for sku in skus:`, causing all deferred callbacks to observe only the last SKU.
- Test: [`tests/test_rule_py_fun_002.py`](../tests/test_rule_py_fun_002.py) (`test_late_binding_counterexample_all_callbacks_read_last_sku`)
- Test: [`tests/test_rule_py_fun_002.py`](../tests/test_rule_py_fun_002.py) (`test_compliant_factory_captures_each_iteration_sku_independently`)
- Test: [`tests/test_rule_py_fun_002.py`](../tests/test_rule_py_fun_002.py) (`test_compliant_partial_alternative_and_empty_input`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 FAQ — Why do lambdas defined in a loop with different values all return the same result?](https://docs.python.org/3.15/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result) (`python-language-reference`, verified `2026-12-16`)
- [Python 3.15 Standard Library — functools.partial](https://docs.python.org/3.15/library/functools.html#functools.partial) (`python-stdlib-docs`, verified `2026-12-16`)
- [Ruff Rule B023 — function-uses-loop-variable](https://docs.astral.sh/ruff/rules/function-uses-loop-variable/) (`tool-docs`, verified `2026-12-26`)
- [Lingxiao Edition Engineering Decision — Prefer Factory Functions or partial Over Default-Arg Signature Leaks](../examples/patterns/core_patterns.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-FUN-003 — Separate Pure Computation from Side Effects: Testable Core, IO at the Edges

- **Chinese Source**: [PY-FUN-003 (纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘)](../handbook/rules/PY-FUN-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 5 · Functions, Parameters, and Call Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Core logic such as business rules, money math, and state transitions; script glue may stay direct, but core decisions still belong in pure functions.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Keep decision logic pure (inputs in, values out); push file/network/clock access to thin adapters.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell business decisions from plumbing, nor find every hidden clock/random input.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`discount_cents`) — discount_cents takes amount and a vip flag only — no clock, no files — so a parameter table tests it fully.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`price_order_edge`) — Thin IO edge around the pure pricing rule.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`discount_with_clock_unsafe`) — discount_with_clock_unsafe hides the current hour inside pricing, so the same input differs by time of day and tests depend on luck.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`price_order_mixed_unsafe`) — Counterexample for PY-FUN-003: clock read and mutation inside logic.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_fun_003_pure_logic`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-ITR-001 — Do Not Repeatedly Consume Single-Pass Iterators Without Explicit Materialization or Replay

- **Chinese Source**: [PY-ITR-001 (一次性迭代器不得在未明确物化或重放契约下被重复消费)](../handbook/rules/PY-ITR-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 4 · Collections, Iterators, and Generators
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to functions and pipelines accepting `Iterable`, `Iterator`, generators, or streaming file handles.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Never iterate over an `Iterable` parameter more than once unless its contract requires a reusable `Sequence`/`Collection`, or it is explicitly bounded-materialized or re-opened; prefer single-pass streaming aggregation when both counts and items are needed.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy detects when a function typed with `Iterable[T]` iterates over the same argument more than once.
- Unit tests that pass only reusable lists completely mask silent exhaustion of generators and file iterators.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`count_and_collect_valid_skus`) — Counts total inputs and collects valid trimmed SKUs in a single pass, behaving identically for sequences, generators, and file iterators.
- Violation / Counterexample: [`fixtures/counterexamples/stage2_rule_gaps.py`](../fixtures/counterexamples/stage2_rule_gaps.py) (`count_then_collect_exhausts_iterator`) — Counts items in a first pass via `sum(1 for _ in raw_skus)` and iterates a second time to collect SKUs, silently yielding an empty list for single-pass iterators.
- Test: [`tests/test_rule_py_itr_001.py`](../tests/test_rule_py_itr_001.py) (`test_counterexample_silently_drops_records_when_given_single_pass_iterator`)
- Test: [`tests/test_rule_py_itr_001.py`](../tests/test_rule_py_itr_001.py) (`test_compliant_single_pass_handles_generator_and_sequence_identically`)
- Test: [`tests/test_rule_py_itr_001.py`](../tests/test_rule_py_itr_001.py) (`test_compliant_single_pass_handles_empty_and_blank_iterators`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — Built-in Types (Iterator Types)](https://docs.python.org/3.15/builtins/stdtypes.html#iterator-types) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.11 Standard Library — collections.abc (Iterable vs Iterator vs Sequence)](https://docs.python.org/3.11/library/collections.abc.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Single-Pass vs Bounded Materialization vs Replay](../examples/patterns/core_patterns.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-ITR-002 — Close Generators and Iterators Explicitly; Prefer Context Managers for Lifecycles

- **Chinese Source**: [PY-ITR-002 (生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期)](../handbook/rules/PY-ITR-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 4 · Collections, Iterators, and Generators
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Generators and iterators holding files, connections, or locks; pure in-memory generators need no closing ceremony.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether consumers break early or who owns closing under a framework-managed lifecycle.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`iter_lines_closing`) — iter_lines_closing propagates close to the inner iterator in a finally block, so early stops still release resources.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`managed_lines`) — ``closing`` wrapper: break still closes the source.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`iter_lines_unclosed_unsafe`) — iter_lines_unclosed_unsafe yields without closing; after an early break the inner resource dangles until GC.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_itr_002_generator_closing`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — contextlib](https://docs.python.org/3/library/contextlib.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-LLM-001 — Validate LLM Outputs Deterministically as Untrusted Input with Count Conservation and Human Approval for High-Risk Actions

- **Chinese Source**: [PY-LLM-001 (模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认)](../handbook/rules/PY-LLM-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 23 · AI Application Engineering
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to all applications consuming LLM structured outputs or dispatching AI tool calls.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy verifies authoritative domain lookups, candidate count conservation, or human-in-the-loop gates for high-risk tool calls.
- Passing structural schema validation does NOT prove a SKU exists, caller authorization holds, or persistence is safe.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/data_and_ai.py`](../examples/patterns/data_and_ai.py) (`process_ai_extraction_candidates`) — Reuses strict JSON parsing, enforces candidate count conservation under explicit blank policy, checks an authoritative SKU allowlist, and flags high-risk writes for human confirmation.
- Compliant: [`examples/patterns/data_and_ai.py`](../examples/patterns/data_and_ai.py) (`submit_reviewed_extraction`) — Recheck store, reviewer, preview and current SKU permissions before submission.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`process_ai_candidates_drops_blanks_bug`) — Drops blank candidates silently when `parse_replenishment_line` returns `None`, violating count conservation and skipping SKU catalog checks.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_confirm_only_reviewed_candidates_in_current_scope`)

**Authoritative Sources & Engineering Decisions**:
- [OWASP Top 10 for Large Language Model Applications](https://owasp.org/projects/top-10-for-large-language-model-applications) (`style-guide`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — AI Output Validation & Count Conservation](../examples/patterns/data_and_ai.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-LLM-002 — Version Prompts and Model Config; Gate Changes on a Fixed Evaluation Set

- **Chinese Source**: [PY-LLM-002 (提示词与模型配置应版本化管理，变更须跑固定评测集)](../handbook/rules/PY-LLM-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 23 · AI Application Engineering
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Prompts and model configs going to production; exploration may move fast, and user-supplied prompts need only hash and source recorded.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether the eval set represents real traffic or a one-line prompt change regressed quality.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`PromptVersion`) — PromptVersion freezes prompt, model name, temperature, and version in one immutable object, so changes go through review.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`prompt_eval_gate`) — A prompt/model change ships only if evals hold up.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`prompt_request_log_fields`) — What each request records so it can be traced.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`prompt_config_unsafe`) — prompt_config_unsafe keeps the prompt in a loose dict with model 'latest', so a provider update silently changes production behavior.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`promote_prompt_unsafe`) — Counterexample for PY-LLM-002: ships without looking at evals.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_llm_002_prompt_versioning`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-LOG-001 — Log with Structured Context and Correlation IDs; Keep Message Templates Separate from Arguments

- **Chinese Source**: [PY-LOG-001 (日志应带结构化上下文与关联 ID，消息模板与参数分离)](../handbook/rules/PY-LOG-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 10 · Logging, Context, and Resource Lifecycles
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Logging in long-running services and batch jobs; one-off scripts using print are out of scope.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can spot f-string log calls, but not whether field names are consistent project-wide or correlation IDs survive async hops.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`log_order_done`) — log_order_done keeps the message as 'order completed' and puts order_id/duration_ms in extra fields for search and aggregation.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`bind_request_id`) — Attach a correlation id once, not per log line.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`log_order_template`) — Template + lazy args, not a pre-built string.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`log_order_done_unsafe`) — log_order_done_unsafe pre-formats the order id into the string — wasted work when disabled, and only full-text search afterwards.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`log_prefixed_unsafe`) — Counterexample for PY-LOG-001: hand-written prefix, pre-built string.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_log_001_template_keeps_fields`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-LOG-002 — Log Exceptions with Tracebacks and Redaction; Never Log Secrets or Personal Data

- **Chinese Source**: [PY-LOG-002 (异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志)](../handbook/rules/PY-LOG-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 10 · Logging, Context, and Resource Lifecycles
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Anywhere exceptions and user data reach logs, above all the boundary that handles the exception; local debug logs must go before merge.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether a variable holds a token or ID number, nor whether the same exception got logged repeatedly.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`mask_secret`) — mask_secret keeps only the length (*** plus length) — enough to locate, with no fragment of the original in the log.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`log_failure_once`) — Log at the handling boundary, with stack, secret masked.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`describe_secret_unsafe`) — describe_secret_unsafe formats the raw token into the string; once logged, the secret is copied to everyone with log access.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`log_failure_unsafe`) — Counterexample for PY-LOG-002: no stack, secret in plain text.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_log_002_masking_hides_secret`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — logging](https://docs.python.org/3/library/logging.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-LOG-003 — Choose Log Levels by Actionability: ERROR Requires Action, DEBUG Stays Off by Default

- **Chinese Source**: [PY-LOG-003 (按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭)](../handbook/rules/PY-LOG-003.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 10 · Logging, Context, and Resource Lifecycles
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Setting log levels and alert rules for a service; audit logs are a separate system and not graded by this rule.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether a failure truly needs a human; level choices are judged by on-call experience and alert noise.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`level_for_outcome`) — level_for_outcome grades by actionability: ERROR only when a human must act, WARNING when auto-recovered, INFO for normal milestones.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`diagnostic_level`) — DEBUG only when explicitly switched on.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`level_for_outcome_unsafe`) — level_for_outcome_unsafe returns ERROR for everything, so alerts drown in noise until nobody looks.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_log_003_levels_by_actionability`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — logging levels](https://docs.python.org/3/library/logging.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-MEM-001 — Distinguish Streaming Reads from Unbounded Result Accumulation and Manage Cache Eviction Lifecycles Explicitly

- **Chinese Source**: [PY-MEM-001 (大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期)](../handbook/rules/PY-MEM-001.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 22 · Data Engineering, Performance, and Memory
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to data pipelines handling large record streams and services using in-process caches.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Static tools cannot estimate peak memory across input volume, line size, and downstream accumulation or unbounded cache keys.
- Memory and throughput claims must come from reproducible `tracemalloc` / `cProfile` measurements rather than fabricated figures.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/data_and_ai.py`](../examples/patterns/data_and_ai.py) (`stream_replenishment_bounded`) — Streams lines with fixed `batch_size` flushing and error callbacks so in-pipeline buffered records stay bounded by `O(batch_size)`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`accumulate_all_lines_in_memory`) — Contrast pattern: reads line-by-line yet retains every record and error in memory (`O(N)`), suitable for small CLI summaries but unsuitable for unbounded streams.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_import_restart_preserves_completed_lines_and_physical_numbers`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — functools (`lru_cache` & `cached_property`)](https://docs.python.org/3.15/library/functools.html#functools.lru_cache) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.15 Standard Library — tracemalloc](https://docs.python.org/3.15/library/tracemalloc.html) (`python-stdlib-docs`, verified `2026-12-16`)

### PY-MOD-001 — Avoid Uncontrolled External Side Effects at Module Import Time

- **Chinese Source**: [PY-MOD-001 (公共与可复用模块在导入阶段不得产生不可控的外部副作用)](../handbook/rules/PY-MOD-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 2 · Modules, Imports, and Docstrings
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to business modules, library modules, and CLI modules imported by callers, test discovery, or multiprocessing workers.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Keep module top-level code free of file/network I/O, global environment/logging mutations, or process exits; defer runtime initialization to explicit functions or `if __name__ == '__main__':` entry points.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy distinguishes pure top-level constant initialization from import-time I/O or global state mutation.
- Import safety must be ensured via explicit entry-point separation, isolated unit tests, and code review.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`build_runtime_settings_lazy`) — Defers environment reading to an explicit function taking an injectable `Mapping` without loading business configuration during import.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`simulate_import_time_side_effect`) — Illustrates eager external I/O and global state mutation during module initialization.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_mod_001_lazy_runtime_settings_vs_import_time_side_effect`)
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_mod_001_first_import_writes_no_files`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Language Reference — The import system](https://docs.python.org/3.15/reference/import.html) (`python-language-reference`, verified `2026-12-16`)
- [Python 3.15 Standard Library — __main__ Top-level code environment](https://docs.python.org/3.15/library/__main__.html) (`python-stdlib-docs`, verified `2026-12-16`)

### PY-MOD-002 — Forbid Wildcard Imports in Production Code and Declare Explicit `__all__` Exports

- **Chinese Source**: [PY-MOD-002 (生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界)](../handbook/rules/PY-MOD-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 2 · Modules, Imports, and Docstrings
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to all production modules, package `__init__.py` entry points, and re-exporting public modules.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Never use wildcard imports in production code. Declare public exports in `__all__` or mark individual re-exports with `from mod import Name as Name`. Use `__all__` to specify which names a wildcard import selects.

**Tool Mappings**:
- `ruff` (`F403`, status=`configured`): Ruff 0.17.7 F403 Checks a top-level wildcard import from the specified module.

**Not Covered by Static Tools**:
- Ruff's enabled `F` set includes `F403` (`star-import`) and mypy `strict` includes `no_implicit_reexport`, yet static tools cannot decide whether a package's intended public API surface in `__all__` matches business compatibility commitments.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`list_explicit_public_exports`) — Requires public modules to declare an explicit `__all__` sequence separating public symbols from imported helpers.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`inspect_public_exports_without_all`) — Shows how omitting `__all__` leaks imported helper modules (`json`, `Path`) into the implicit public namespace.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_mod_002_explicit_all_exports_boundary`)

**Authoritative Sources & Engineering Decisions**:
- [PEP 8 — Imports & Public and Internal Interfaces](https://peps.python.org/pep-0008/#imports) (`pep`, verified `2026-12-18`)
- [Python 3.15 Language Reference — The import statement (`__all__`)](https://docs.python.org/3.15/reference/simple_stmts.html#the-import-statement) (`python-language-reference`, verified `2026-12-18`)
- [Ruff Rule F403 — star-import](https://docs.astral.sh/ruff/rules/star-import/) (`tool-docs`, verified `2026-12-26`)
- [mypy — --no-implicit-reexport](https://mypy.readthedocs.io/en/stable/command_line.html#cmdoption-mypy-no-implicit-reexport) (`tool-docs`, verified `2026-12-18`)

### PY-MOD-003 — Break Import Cycles by Extracting Shared Modules or Inverting Dependencies

- **Chinese Source**: [PY-MOD-003 (循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖)](../handbook/rules/PY-MOD-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 2 · Modules, Imports, and Docstrings
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: When modules import each other in a cycle or a local import is about to paper over it; annotation-only cycles use TYPE_CHECKING.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can draw the import graph, but where shared code belongs and which way dependencies should point is a structural call.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`shared_status_label`) — shared_status_label is a leaf-style helper with no back-dependencies; both sides import it and neither waits on the other.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`OrderService`) — Dependency inverted: the notifier is injected.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`status_label_local_import_unsafe`) — status_label_local_import_unsafe returns exactly what the compliant helper returns; only the import is hidden inside the function, erasing the dependency from the module graph.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`OrderServiceHardwiredUnsafe`) — Counterexample for PY-MOD-003: concrete dependency built inside.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_mod_003_shared_helper`)

**Authoritative Sources & Engineering Decisions**:
- [Python Language Reference — The import system](https://docs.python.org/3/reference/import.html) (`python-language-reference`, verified `2026-12-27`)

### PY-NAM-001 — Include Explicit Units and Use Keyword-Only Arguments for Multi-Option Public APIs

- **Chinese Source**: [PY-NAM-001 (对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数)](../handbook/rules/PY-NAM-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 1 · Naming, Layout, and Formatting
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to public and cross-module functions carrying unit-bearing numeric parameters or multiple optional boolean/tuning switches.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can infer whether a parameter like `timeout` represents seconds or milliseconds, nor decide which optional flags should be keyword-only.
- Public API evolution and deprecation shims require behavioral compatibility tests and code review.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`fetch_order_payload`) — Uses explicit units (`timeout_seconds`) and enforces keyword-only options via `*`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`fetch_ambiguous_positional`) — Uses opaque abbreviations (`u`, `t`, `f`) without units and accepts error-prone positional flags.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim`)

**Authoritative Sources & Engineering Decisions**:
- [PEP 8 — Naming Conventions](https://peps.python.org/pep-0008/#naming-conventions) (`pep`, verified `2026-12-16`)
- [PEP 3102 — Keyword-Only Arguments](https://peps.python.org/pep-3102/) (`pep`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Explicit Units & Keyword-Only Options](../examples/patterns/api_and_modules.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-NAM-002 — Name Booleans with is/has/can and Collections in the Plural

- **Chinese Source**: [PY-NAM-002 (布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数)](../handbook/rules/PY-NAM-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 1 · Naming, Layout, and Formatting
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Naming new or renamed booleans, collections, and functions; external protocol fields keep their names and map at the boundary.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Boolean names read as predicates; collection names are plural; avoid negated boolean names.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can flag negated names literally, but not whether a name matches its semantics or a query function secretly mutates.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`can_checkout`) — can_checkout reads as a predicate, is_active is obviously boolean, and item_count says it is a count.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`index_users_by_id`) — Plural collection in, ``name_by_id`` mapping out.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`checkout_flag_unsafe`) — checkout_flag_unsafe uses the negated not_disabled; negating it again in a condition makes a double negative nobody parses at a glance.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`get_user_unsafe`) — Counterexample for PY-NAM-002: a 'get' that mutates its input.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_nam_002_boolean_naming`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-NET-001 — Enforce Per-Call Timeouts and Monotonic Total Budgets; Never Blindly Retry Non-Idempotent Writes on Unknown Outcome

- **Chinese Source**: [PY-NET-001 (外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试)](../handbook/rules/PY-NET-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 15 · Networking and External Calls
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to outbound HTTP/RPC/third-party service clients and retry wrappers.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Bound attempts and jittered backoff by a monotonic deadline. After any uncertain order write, retry only if the server guarantees replay for the same scope, key and payload throughout the retry window. Keep it pending until authoritative reconciliation or confirmed success.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can determine whether a remote endpoint enforces idempotency keys or whether retry budgets match SLA requirements.
- Repository tests verify policy logic with offline protocol stubs and injectable clocks; live network/TLS behavior requires integration testing.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/concurrency_and_net.py`](../examples/patterns/concurrency_and_net.py) (`submit_order_with_policy`) — Enforces per-call timeout, overall monotonic budget, no retry on permanent rejection, and pending reconciliation unless replay is safe and confirmed.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`blind_retry_on_read_timeout_bug`) — Blindly retries a non-idempotent write after `GatewayReadTimeoutError`, risking duplicate side effects.
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_net_001_timeout_budget_and_non_idempotent_read_timeout_guard`)
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_net_001_uncertainty_survives_later_failures`)
- Test: [`tests/test_stage3_concurrency_and_net.py`](../tests/test_stage3_concurrency_and_net.py) (`test_py_net_001_reject_invalid_policy_before_dispatch`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_receipt_loss_reconcile_and_safe_replay`)
- Test: [`tests/test_order_workflow.py`](../tests/test_order_workflow.py) (`test_empty_receipt_is_unresolved`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/concurrency_and_net.py) (`lingxiao-decision`, verified `2026-12-18`)
- [RFC 9110 — HTTP Semantics (Safe & Idempotent Methods, Section 9.2)](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2) (`tool-docs`, verified `2026-12-17`)
- [Python 3.15 Standard Library — time.monotonic](https://docs.python.org/3.15/library/time.html#time.monotonic) (`python-stdlib-docs`, verified `2026-12-17`)

### PY-NET-002 — Reuse HTTP Sessions and Connection Pools with Explicit Limits

- **Chinese Source**: [PY-NET-002 (HTTP 客户端应复用会话与连接池并显式配置池上限)](../handbook/rules/PY-NET-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 15 · Networking and External Calls
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: HTTP calls from long-running services; one-off scripts may use a client per request, and per-tenant pools need a total cap.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Create one client/session per service with pool limits and timeouts; do not create a client per request.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether clients are recreated per request or whether pool limits match downstream capacity.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`ClientPoolConfig`) — ClientPoolConfig makes max_connections an explicit positive bound instead of an unmanaged default.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`SharedHttpClient`) — One client reused for the application's life.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`PoolExhaustedError`) — Pool is full and the configured policy is to error.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`pool_config_unbounded_unsafe`) — pool_config_unbounded_unsafe leaves the pool bound unset — effectively unbounded, so a slow downstream piles up connections.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`new_client_per_request_unsafe`) — Counterexample for PY-NET-002: fresh client (and handshake) per call.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_net_002_pool_limits`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-NUM-001 — Use `Decimal` or Integer Minor Units with Explicit Contract Rounding for Money and Tax Calculations

- **Chinese Source**: [PY-NUM-001 (金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略)](../handbook/rules/PY-NUM-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 12 · Time, Numbers, and Precision
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to all monetary, pricing, tax, discount, and settlement calculations.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate).

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- mypy rejects passing `float` directly to `Decimal` parameters, yet cannot catch `Decimal(0.1)` construction drift or verify whether a contract requires per-line vs aggregate rounding.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/time_and_money.py`](../examples/patterns/time_and_money.py) (`calculate_tax_per_line`) — Quantizes each line with explicit contract scale and rounding mode before summing (3 x 10.08 @ 7% -> 2.13).
- Compliant: [`examples/patterns/time_and_money.py`](../examples/patterns/time_and_money.py) (`calculate_tax_aggregate`) — Sums line bases first then quantizes once (3 x 10.08 @ 7% -> 2.12), demonstrating that rounding granularity is a contract choice.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`calculate_tax_with_float_bug`) — Computes tax using binary `float` and built-in `round()`, introducing IEEE 754 drift and implicit rounding policy.
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_py_num_001_decimal_rounding_policies_and_float_rejection`)
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_nonfinite_timing_and_tax_parameters`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — decimal](https://docs.python.org/3.15/library/decimal.html) (`python-stdlib-docs`, verified `2026-12-17`)
- [Python 3.15 Tutorial — Floating Point Arithmetic: Issues and Limitations](https://docs.python.org/3.15/tutorial/floatingpoint.html) (`python-language-reference`, verified `2026-12-16`)

### PY-OBJ-001 — Ensure Explicit Isolation Boundaries When Copying Objects with Nested Mutable State

- **Chinese Source**: [PY-OBJ-001 (复制含嵌套可变状态的业务对象时必须明确保证隔离边界)](../handbook/rules/PY-OBJ-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 3 · Object Model, Data Types, and Reference Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 whenever deriving an independent mutable copy from an object containing nested mutable containers or sub-objects.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can determine whether a shallow copy (`copy.copy`, `dict.copy`, `dataclasses.replace`) is intended to share or isolate nested mutable state.
- `@dataclass(frozen=True)` prevents top-level attribute rebinding only and does not prevent in-place mutation of nested lists or dicts.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/core_patterns.py`](../examples/patterns/core_patterns.py) (`clone_order_draft_isolated`) — Explicitly clones the nested `lines` list, each `OrderLine` with its `tags` list, and the `notes` dict so edits to the copy never mutate the original draft.
- Violation / Counterexample: [`fixtures/counterexamples/stage2_rule_gaps.py`](../fixtures/counterexamples/stage2_rule_gaps.py) (`clone_order_draft_shallow`) — Uses `copy.copy(draft)`, leaving nested `lines`, line items, and `notes` shared so mutations on the copy corrupt the original order draft.
- Test: [`tests/test_rule_py_obj_001.py`](../tests/test_rule_py_obj_001.py) (`test_shallow_copy_counterexample_mutates_original_order_lines_and_notes`)
- Test: [`tests/test_rule_py_obj_001.py`](../tests/test_rule_py_obj_001.py) (`test_compliant_isolated_clone_preserves_original_nested_state`)
- Test: [`tests/test_rule_py_obj_001.py`](../tests/test_rule_py_obj_001.py) (`test_compliant_isolated_clone_handles_empty_draft`)
- Test: [`tests/test_rule_py_obj_001.py`](../tests/test_rule_py_obj_001.py) (`test_intentional_shared_readonly_reference_table_and_frozen_snapshot`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — copy (Shallow and deep copy operations)](https://docs.python.org/3.15/library/copy.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.11 Standard Library — copy](https://docs.python.org/3.11/library/copy.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.15 Language Reference — Data model (Objects, values and types)](https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types) (`python-language-reference`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Explicit Domain Cloning vs Unconditional deepcopy](../examples/patterns/core_patterns.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-OBJ-002 — Use `is None` / `is not None` for None Checks and Avoid Truthiness Confusion with `0` or Empty Containers

- **Chinese Source**: [PY-OBJ-002 (判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器)](../handbook/rules/PY-OBJ-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 3 · Object Model, Data Types, and Reference Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to every `None` check and every boundary distinguishing omitted (`None`) from valid zero or empty values.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Always compare against `None` with `is None` / `is not None` (Ruff `E711`, already active via `E7`), and avoid truthiness fallbacks (`x or default`) whenever `0`, `""`, or `[]` are valid distinct inputs.

**Tool Mappings**:
- `ruff` (`E711`, status=`configured`): Ruff `E711` (`none-comparison`) is active via the existing `E7` selection in root `pyproject.toml`, catching `== None` / `!= None` comparisons (does not cover `x or default` truthiness bugs).

**Not Covered by Static Tools**:
- Ruff `E711` only catches explicit `== None` / `!= None` comparisons and cannot detect truthiness bugs like `limit or default_limit` that overwrite valid `0`, `""`, or `[]` values.
- Sentinel designs distinguishing omitted arguments from explicit `None` require behavioral tests and code review.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`resolve_optional_limit`) — Uses explicit `if limit is None:` so a valid `0` limit is preserved.
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`resolve_patch_value`) — resolve_patch_value uses a private sentinel to distinguish an omitted PATCH field from explicit null: omitted keeps, null clears.
- Violation / Counterexample: [`fixtures/violations/none_comparison.py`](../fixtures/violations/none_comparison.py) (`is_missing_sku_violation`) — Uses `sku == None`, caught statically by Ruff `E711`.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`resolve_limit_truthy_bug`) — Bypasses Ruff `E711` via `limit or default_limit`, silently replacing explicit `0` with `default_limit`.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_obj_002_is_none_preserves_zero_and_static_fixture_executes`)
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_obj_002_overloaded_equality_does_not_mean_absence`)

**Authoritative Sources & Engineering Decisions**:
- [PEP 8 — Programming Recommendations (Comparisons to singletons like None)](https://peps.python.org/pep-0008/#programming-recommendations) (`pep`, verified `2026-12-16`)
- [Python 3.15 Standard Library — Truth Value Testing](https://docs.python.org/3.15/builtins/stdtypes.html#truth-value-testing) (`python-stdlib-docs`, verified `2026-12-16`)
- [Ruff Rule E711 — none-comparison](https://docs.astral.sh/ruff/rules/none-comparison/) (`tool-docs`, verified `2026-12-16`)

### PY-OBJ-003 — Keep __eq__ and __hash__ Consistent; Be Careful Putting Mutable Objects in Sets

- **Chinese Source**: [PY-OBJ-003 (定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合)](../handbook/rules/PY-OBJ-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 3 · Object Model, Data Types, and Reference Semantics
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Custom value objects that go into dicts/sets or serve as keys; identity-compared entities that never override __eq__ are exempt.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can warn about __eq__ without __hash__, but which fields define equality is a domain decision.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`MoneyKey`) — MoneyKey is a frozen dataclass with eq/hash generated together and immutable fields, so set lookups stay reliable.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`MoneyKeyUnsafe`) — MoneyKeyUnsafe has mutable fields feeding its hash; change cents after inserting into a set and it can no longer find itself.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_obj_003_eq_hash_consistency`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — dataclasses](https://docs.python.org/3/library/dataclasses.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-PER-001 — Measure Before Optimizing: Profile the Hotspot, Change, Then Re-measure

- **Chinese Source**: [PY-PER-001 (性能优化应先测量定位热点，再改并复测，禁止凭感觉优化)](../handbook/rules/PY-PER-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 22 · Data Engineering, Performance, and Memory
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: When something is called slow and optimization starts; obvious order-of-magnitude errors may be fixed directly but still need before/after numbers.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot know hotspots under production data distribution; whether a profile sample represents real load is a human call.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`time_call`) — time_call runs the callable repeatedly with perf_counter and keeps the best time, giving comparable before/after numbers.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`compare_before_after`) — Same input, same result, then compare timings.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`sum_squares_slow_unsafe`) — sum_squares_slow_unsafe is an unmeasured quadratic loop — optimizing by feel easily targets the wrong place.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`claim_speedup_unsafe`) — Counterexample for PY-PER-001: speedup claimed, nothing measured.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_per_001_measurement_harness`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — profile / cProfile](https://docs.python.org/3/library/profile.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-PER-002 — Batch Round Trips: Bulk Writes, Prefetching, and Connection Reuse over Per-item Calls

- **Chinese Source**: [PY-PER-002 (批量操作应合并往返：批量写、预取与连接复用优先于逐条调用)](../handbook/rules/PY-PER-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 22 · Data Engineering, Performance, and Memory
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Bulk database or HTTP work; handful-sized operations need not batch for its own sake, and per-item payment confirmation follows its contract.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot count runtime round trips; batch-size effects on lock hold time and redo cost depend on volume.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`insert_users_batched`) — insert_users_batched writes a batch of users with one executemany, collapsing N round trips into one.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`insert_users_chunked`) — Batch writes in capped chunks; returns chunk count.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`insert_users_one_by_one_unsafe`) — insert_users_one_by_one_unsafe executes row by row in a loop, stacking round-trip latency as rows grow.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`insert_users_unbounded_batch_unsafe`) — Counterexample for PY-PER-002: one giant batch, no chunk cap.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_per_002_batched_insert`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — sqlite3](https://docs.python.org/3/library/sqlite3.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-PKG-001 — Lock Reproducible Environments for Apps; Avoid Arbitrary `requires-python` Caps or Hard-Pinned Deps in Public Libraries

- **Chinese Source**: [PY-PKG-001 (应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖)](../handbook/rules/PY-PKG-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 18 · Environments, Packaging, and Release
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to `pyproject.toml` metadata and lockfile strategy for both applications and publishable libraries.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- `uv lock --check` verifies lockfile parity but does not judge whether a public library imposes arbitrary `requires-python` caps or overly tight runtime pins.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/engineering_contracts.py`](../examples/patterns/engineering_contracts.py) (`audit_library_pyproject_metadata`) — Audits library `pyproject.toml` via stdlib `tomllib` for floor-only `requires-python`, non-pinned runtime deps, and SPDX license.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`accept_arbitrary_library_upper_cap`) — Blindly approves arbitrary upper caps such as `<3.15` in public library metadata, blocking downstream upgrades.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`)
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_metadata_and_report_recognize_only_supported_evidence`)

**Authoritative Sources & Engineering Decisions**:
- [PyPA — Dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/) (`tool-docs`, verified `2026-12-17`)
- [Python Packaging User Guide — Writing `pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) (`tool-docs`, verified `2026-12-16`)
- [PEP 639 — Improving License Clarity with Better Package Metadata](https://peps.python.org/pep-0639/) (`pep`, verified `2026-12-16`)
- [PEP 735 — Dependency Groups in pyproject.toml](https://peps.python.org/pep-0735/) (`pep`, verified `2026-12-27`)
- [uv Documentation — Locking and Syncing](https://docs.astral.sh/uv/concepts/projects/sync/) (`tool-docs`, verified `2026-12-16`)

### PY-PKG-002 — Minimize Dependencies: Prefer the Standard Library; Optional Features Get Optional Dependencies

- **Chinese Source**: [PY-PKG-002 (依赖应最小化：能用标准库不引第三方，可选功能做可选依赖)](../handbook/rules/PY-PKG-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 18 · Environments, Packaging, and Release
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Adding third-party dependencies or making heavy niche features optional; mature libraries for crypto, tz data, and HTTP are exempt.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can list the dependency tree, but whether the stdlib suffices and a package is well maintained needs human judgment.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`optional_feature_hint`) — optional_feature_hint gives an actionable install hint when an optional dependency is missing instead of a bare ImportError.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`load_optional_feature`) — Import an optional dependency or explain how to get it.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`parse_config_with_stdlib`) — Standard library first: JSON needs no third-party parser.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`optional_feature_hint_unsafe`) — optional_feature_hint_unsafe returns just 'error' — users learn neither what is missing nor what to install.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`import_optional_unsafe`) — Counterexample for PY-PKG-002: bare import, cryptic failure.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_pkg_002_optional_dependency_hint`)

**Authoritative Sources & Engineering Decisions**:
- [Python Packaging User Guide — dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/) (`tool-docs`, verified `2026-12-27`)

### PY-RES-001 — Enforce Clear Resource Ownership: Deterministically Release Owned Resources Without Closing Borrowed Handles

- **Chinese Source**: [PY-RES-001 (明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源)](../handbook/rules/PY-RES-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 10 · Logging, Context, and Resource Lifecycles
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to code opening, borrowing, or composing file handles, DB connections, sockets, and context managers.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Static tools cannot track resource ownership across callers or verify that borrowed streams stay open while owned handles close on exceptions.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/resources_and_io.py`](../examples/patterns/resources_and_io.py) (`count_non_empty_lines_owned`) — Uses `contextlib.ExitStack` to close self-opened files on error while keeping caller-owned `TextIO` open.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`count_lines_closes_borrowed_stream`) — Unconditionally closes a caller-borrowed stream in `finally`, breaking caller ownership.
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — contextlib (`ExitStack`, `AsyncExitStack`, `closing`)](https://docs.python.org/3.15/library/contextlib.html) (`python-stdlib-docs`, verified `2026-12-16`)

### PY-SEC-001 — Fail Fast on Startup Config Validation Without Leaking Raw Values in Errors, Logs, or Default Tracebacks

- **Chinese Source**: [PY-SEC-001 (启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值)](../handbook/rules/PY-SEC-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to startup configuration loaders, secret holders, and error/log redaction boundaries.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-16`

**Summary**: Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy detects secret values echoed through chained tracebacks (`from exc`), error messages, or logs.
- `from None` suppresses default traceback formatting without erasing `__context__`, and `field(repr=False)` controls dataclass `repr` only; external boundaries must never serialize exception internals or frame locals.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/security_and_web.py`](../examples/patterns/security_and_web.py) (`load_service_config`) — Validates HTTPS base URL, required token, and finite timeout bounds upfront, raising `ConfigValidationError(...) from None` with key name and safe reason only.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`load_service_config_leaking_cause`) — Chains `from exc` on `float(raw_timeout)` failure; while `str(err)` hides the value, standard `traceback.format_exception` still exposes the raw configuration input.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_sec_001_a2_config_redaction_and_from_none_boundary`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — Built-in Exceptions (`__suppress_context__` & Exception context)](https://docs.python.org/3.15/builtins/exceptions.html#exception-context) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.15 Standard Library — dataclasses (`field(repr=False)`)](https://docs.python.org/3.15/library/dataclasses.html#dataclasses.field) (`python-stdlib-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Config Redaction & Fail-Fast Boundary](../examples/patterns/security_and_web.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-SEC-002 — Use Parameterized SQL Queries; Never Interpolate External Input into SQL Text

- **Chinese Source**: [PY-SEC-002 (SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本)](../handbook/rules/PY-SEC-002.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Any Python 3.11–3.15 code that builds SQL — raw drivers, ORM text(), dynamic conditions and IN lists; purely static DDL is exempt.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Bind every external value as a query parameter; table/column identifiers come from a fixed allowlist, never from input.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Ruff/mypy cannot tell whether a value came from external input or a code constant, nor whether identifiers come from an allowlist mapping.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`find_user_name`) — find_user_name binds user_id through a ? placeholder, so quotes in the input are compared as plain text.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`sorted_users`) — Sort by a whitelisted identifier; values stay bound.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`search_users`) — Dynamic condition: fixed skeleton, value still bound.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`find_user_name_unsafe`) — find_user_name_unsafe interpolates user_id with an f-string, letting input like ' OR '1'='1 change the statement's meaning.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`sorted_users_unsafe`) — Counterexample for PY-SEC-002: external input becomes an identifier.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_sec_002_parameterized_query_blocks_injection`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — sqlite3 (placeholders)](https://docs.python.org/3/library/sqlite3.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-SEC-003 — Invoke Subprocesses with Argument Lists and No Shell; Never Build Command Strings from Input

- **Chinese Source**: [PY-SEC-003 (子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串)](../handbook/rules/PY-SEC-003.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Anywhere an external command runs — subprocess tools, transcoders, system commands; static build-script commands should follow suit.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Static checks catch a literal shell=True but not secrets in argv, option injection, or where the executable path came from.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`build_echo_argv`) — build_echo_argv returns an argv list where the message stays one argument; semicolons and pipes are never re-parsed by a shell.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`argv_for_tool`) — Allowlisted tool + ``--`` before external input.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`run_echo_safely`) — Run a subprocess with timeout, captured output, minimal env.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`build_echo_command_unsafe`) — build_echo_command_unsafe formats the message into an echo command string, turning input into part of the command.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`argv_for_tool_unsafe`) — Counterexample for PY-SEC-003: any tool, value read as options.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`argv_with_secret_unsafe`) — Counterexample for PY-SEC-003: secret visible in the process list.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_sec_003_argv_keeps_input_as_data`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — subprocess (Security Considerations)](https://docs.python.org/3/library/subprocess.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-SEC-004 — Never Deserialize Untrusted Data with pickle or Unsafe YAML Loaders

- **Chinese Source**: [PY-SEC-004 (禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入)](../handbook/rules/PY-SEC-004.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Any deserialization of untrusted bytes — request bodies, uploads, queue messages, cache read-backs.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can grep for pickle.loads but cannot judge whether the bytes are trusted or signature checks truly run before parsing.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`parse_settings_json`) — parse_settings_json parses strict JSON, rejecting NaN/Infinity, duplicate keys and overflow floats; external data stays data and cannot run code.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`validate_settings_fields`) — Check parsed settings against the contract.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`parse_settings_pickle_unsafe`) — parse_settings_pickle_unsafe feeds external bytes to pickle.loads, where a crafted __reduce__ runs code during parsing.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`settings_fields_unchecked_unsafe`) — Counterexample for PY-SEC-004: parsed JSON trusted as-is.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_sec_004_json_parsing_rejects_code_payload`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — pickle (warning on untrusted data)](https://docs.python.org/3/library/pickle.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-SEC-005 — Normalize External Paths and Verify They Stay Under the Allowed Root

- **Chinese Source**: [PY-SEC-005 (外部路径必须规范化后校验仍在允许根目录内，防路径穿越)](../handbook/rules/PY-SEC-005.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Scenarios where outsiders supply a path and the server joins it: downloads by name, static files, archive extraction, user-named uploads.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Resolve the joined path and require it to be relative to the allowed root before reading or writing.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Static checks cannot know where symlinks point at runtime or whether a link inside the root escapes it.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`resolve_under_root`) — resolve_under_root resolves first, then checks containment with is_relative_to, rejecting .. and symlink escapes.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`join_under_root_unsafe`) — join_under_root_unsafe does a bare root / user_path, so ../../etc/passwd lands outside the root.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_sec_005_traversal_rejected`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — pathlib](https://docs.python.org/3/library/pathlib.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-SEC-006 — Hash Passwords with Dedicated KDFs, Generate Tokens with secrets, Compare in Constant Time

- **Chinese Source**: [PY-SEC-006 (口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较)](../handbook/rules/PY-SEC-006.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 20 · Secure Coding and Configuration Management
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Home-grown password storage, token/OTP/session generation, and secret comparison; with a central IdP it covers only the home-grown parts.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can flag random-based tokens, but iteration counts, salt storage, and legacy-hash migration need human judgment.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`hash_password`) — hash_password stores passwords via salted pbkdf2_hmac at 600k rounds, verify_password compares with compare_digest, tokens come from secrets.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`hash_password_new_salt`) — hash_password_new_salt generates a per-password salt with secrets.token_bytes(16); store salt and digest together.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`verify_password`) — verify_password compares digests in constant time via hmac.compare_digest and rejects empty password or salt.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`hash_password_fast_unsafe`) — hash_password_fast_unsafe stores passwords as unsalted SHA-256 — fast and precomputable, so a leaked DB cracks easily.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_sec_006_password_hash_and_token`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — hashlib](https://docs.python.org/3/library/hashlib.html) (`python-stdlib-docs`, verified `2026-12-27`)
- [Python Standard Library — secrets](https://docs.python.org/3/library/secrets.html) (`python-stdlib-docs`, verified `2026-12-27`)
- [Python Standard Library — hmac.compare_digest](https://docs.python.org/3/library/hmac.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-TIM-001 — Use Timezone-Aware UTC `datetime` for Persisted/Cross-System Timestamps and Monotonic Clocks for Timeouts

- **Chinese Source**: [PY-TIM-001 (跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟)](../handbook/rules/PY-TIM-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 12 · Time, Numbers, and Precision
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to all event timestamps, cross-service time serialization, elapsed measurements, and deadline budgets.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time.

**Tool Mappings**:
- `ruff` (`DTZ005`, status=`configured`): Ruff 0.17.7 DTZ005 Checks a bare datetime.now() call. Review an explicit time zone against the UTC contract.

**Not Covered by Static Tools**:
- Static checks cannot reliably detect wall-clock `time.time()` misuse in timeout calculations or DST business-rule defects.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/time_and_money.py`](../examples/patterns/time_and_money.py) (`utc_now`) — Returns timezone-aware UTC timestamps via `datetime.now(UTC)`.
- Compliant: [`examples/patterns/time_and_money.py`](../examples/patterns/time_and_money.py) (`DeadlineBudget`) — Tracks timeout budgets via injectable `time.monotonic`, immune to wall-clock NTP jumps.
- Violation / Counterexample: [`fixtures/violations/naive_time.py`](../fixtures/violations/naive_time.py) (`naive_local_timestamp_bug`) — Calls naive `datetime.now()` without `tz=UTC`, creating ambiguous timestamps.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`compute_remaining_with_wall_clock_bug`) — Computes remaining timeout from wall-clock seconds, causing backward clock jumps to inflate deadlines.
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget`)
- Test: [`tests/test_stage3_resources_time_money.py`](../tests/test_stage3_resources_time_money.py) (`test_nonfinite_timing_and_tax_parameters`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.15 Standard Library — datetime (`UTC`, `now`, `fromtimestamp`)](https://docs.python.org/3.15/library/datetime.html) (`python-stdlib-docs`, verified `2026-12-16`)
- [Python 3.15 Standard Library — time.monotonic](https://docs.python.org/3.15/library/time.html#time.monotonic) (`python-stdlib-docs`, verified `2026-12-17`)
- [Ruff Rule DTZ005 — call-datetime-now-without-tzinfo](https://docs.astral.sh/ruff/rules/call-datetime-now-without-tzinfo/) (`tool-docs`, verified `2026-12-26`)

### PY-TIM-002 — Convert Time Zones Only at System Boundaries; Store and Compute in UTC Internally

- **Chinese Source**: [PY-TIM-002 (时区转换只在系统边界做，内部统一 UTC 存储与计算)](../handbook/rules/PY-TIM-002.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 12 · Time, Numbers, and Precision
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Code storing, comparing, or grouping by calendar day across zones; purely local tools may stay local but still need aware datetimes.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools can flag naive datetimes, but which zone defines the business day and how legacy data was stored need human confirmation.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`to_shanghai_date`) — to_shanghai_date converts at the display boundary with ZoneInfo(Asia/Shanghai) and rejects naive datetimes instead of guessing.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`to_new_york_date_fixed_offset_unsafe`) — to_new_york_date_fixed_offset_unsafe uses a fixed -5 for New York — right in winter, a day off near midnight once DST (EDT, -4) kicks in.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_tim_002_zoneinfo_boundary`)

**Authoritative Sources & Engineering Decisions**:
- [Python Standard Library — zoneinfo](https://docs.python.org/3/library/zoneinfo.html) (`python-stdlib-docs`, verified `2026-12-27`)

### PY-TST-001 — Require Verified Test Execution Evidence and Config Integrity in Quality Gates; Never Treat Collect-Only as Passing

- **Chinese Source**: [PY-TST-001 (自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过)](../handbook/rules/PY-TST-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 19 · Testing and Quality Gates
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to automated test gates, CI verification scripts, and regression proof pipelines.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Vanilla `pytest` exits `0` on `--collect-only` or when `python_functions` silently hides a failing test; structured execution auditing and negative gate regressions are required.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/engineering_contracts.py`](../examples/patterns/engineering_contracts.py) (`verify_test_gate_evidence`) — Validates structured test execution evidence, rejecting zero execution (`--collect-only`), unexpected skips, deselections, and count mismatches.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`audit_exit_code_only_false_green`) — Relies solely on exit code `0`, producing a false green when `executed_count == 0` under `--collect-only`.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`)
- Test: [`tests/test_verification_guards.py`](../tests/test_verification_guards.py) (`test_pytest_audit_rejects_collect_only_and_env_addopts`)
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_invalid_gate_counts_cannot_prove_success`)

**Authoritative Sources & Engineering Decisions**:
- [pytest Documentation — Exit Codes & Writing Hook Functions](https://docs.pytest.org/en/stable/reference/exit-codes.html) (`tool-docs`, verified `2026-12-16`)
- [Lingxiao Edition Engineering Decision — Anti-False-Green Audit Gate](../tools/_pytest_audit_plugin.py) (`lingxiao-decision`, verified `2026-12-16`)

### PY-TST-002 — Tests Must Be Independent: No Shared Mutable State, Order, or Environment Dependence

- **Chinese Source**: [PY-TST-002 (测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境)](../handbook/rules/PY-TST-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 19 · Testing and Quality Gates
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: All automated tests, especially suites run in parallel or filtered by markers; read-only expensive resources may be session-shared.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot see tests passing state through files, DB rows, or globals — it only shows when order changes.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`fresh_cart`) — fresh_cart returns a new list each call, so every test owns its state and cannot pollute others.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`isolated_env`) — Set an env var for one test and restore it after.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`shared_cart_unsafe`) — shared_cart_unsafe returns a module-level shared list, so leftovers from one test leak into the next.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`set_env_unsafe`) — Counterexample for PY-TST-002: env change leaks into later tests.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_tst_002_independent_state`)

**Authoritative Sources & Engineering Decisions**:
- [pytest documentation — fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) (`tool-docs`, verified `2026-12-27`)

### PY-TST-003 — Cover Boundaries and Error Paths with Parametrized Cases: Empty, Zero, Extremes, Invalid Input

- **Chinese Source**: [PY-TST-003 (边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例)](../handbook/rules/PY-TST-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 19 · Testing and Quality Gates
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Tests for pure functions and validation logic; prototypes may start with the happy path but need the boundary table before merging.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Coverage numbers cannot tell whether the chosen boundaries are the right ones or expected values were copied from the code under test.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`clamp_page_size`) — clamp_page_size caps page size at 100 and rejects zero, negatives, bool, float and NaN, giving the parameter table ready-made boundary cases.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`clamp_page_size_unsafe`) — clamp_page_size_unsafe caps only the top end, so 0 and negatives slip through while happy-path tests stay green.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_tst_003_boundary_table`)

**Authoritative Sources & Engineering Decisions**:
- [pytest documentation — parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html) (`tool-docs`, verified `2026-12-27`)

### PY-TST-004 — Mock Only External Boundaries; Verify Core Logic with Real Objects

- **Chinese Source**: [PY-TST-004 (替身只应替换外部边界，核心逻辑用真实对象验证)](../handbook/rules/PY-TST-004.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 19 · Testing and Quality Gates
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: When stubbing dependencies: network, clock, randomness, third-party services, and slow IO are fair game; core logic is not.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether a mock replaces an external boundary or your own logic, nor whether a fake has drifted from the real service.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`FakeClock`) — FakeClock is a hand-written clock fake you advance manually, while the expiry logic under test stays real.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`is_expired`) — is_expired is the real expiry logic under test with FakeClock injected, so both sides of the deadline are deterministic.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`CheckoutMockingInternalUnsafe`) — CheckoutMockingInternalUnsafe mocks its own discount logic in the test, so assertions only echo the mock and real breakage stays invisible.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_tst_004_fake_clock_boundary`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-TYP-001 — Calls with Statically Known Types Must Satisfy Declared Parameter Contracts

- **Chinese Source**: [PY-TYP-001 (已知类型的调用应满足声明的参数契约)](../handbook/rules/PY-TYP-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 7 · Type Annotations and Public Interfaces
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to statically checked internal and public Python call sites with declared parameter annotations.
- **Automation Coverage**: `partial` (human review required: `True`)
- **Source review date**: `2026-12-15`

**Summary**: When argument types are statically known, calls must satisfy the callee's annotated parameter types under static type checking without hiding mismatches via Any, cast, or blanket type: ignore; recognize that CPython does not enforce annotations at runtime and external boundaries still require runtime validation.

**Tool Mappings**:
- `mypy` (`arg-type`, status=`configured`): `arg-type` is enabled by default in mypy; tools.check_diagnostics reads this metadata directly alongside pyproject.toml strict-config verification and the separate `no-untyped-def` config probe.

**Not Covered by Static Tools**:
- Standard CPython runtime does not enforce parameter type annotations automatically.
- Static checking loses guarantees across Any, untyped functions, dynamic dispatch, and unvalidated external deserialization boundaries (such as json.loads).
- Static `int` annotations cannot express business value-domain invariants such as strictly positive non-bool integers.
- mypy `arg-type` is a default error check; the separate `no-untyped-def` probe confirms `disallow_untyped_defs` but does not by itself prove every flag implied by `strict = true`, which must also be verified via config and stderr checks.

**Executable Examples & Tests**:
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`calculate_units`) — Declares explicit `calculate_units(boxes: int) -> int` contract called with validated integers.
- Violation / Counterexample: [`fixtures/violations/wrong_argument.py`](../fixtures/violations/wrong_argument.py) (`invoke_calculate_units_with_str`) — Passes statically typed `str` (`"3"`) to `calculate_units(boxes: int)`, triggering mypy `arg-type` while plain CPython silently evaluates `"33"`.
- Violation / Counterexample: [`fixtures/counterexamples/runtime_validation_gaps.py`](../fixtures/counterexamples/runtime_validation_gaps.py) (`parse_boxes_relying_on_annotation_only`) — Illustrates the static-checking boundary: `json.loads` returns `Any` in typeshed, allowing malformed external inputs through mypy unless validated at runtime.
- Test: [`tests/test_rule_py_typ_001.py`](../tests/test_rule_py_typ_001.py) (`test_compliant_calculate_units_accepts_int`)
- Test: [`tests/test_rule_py_typ_001.py`](../tests/test_rule_py_typ_001.py) (`test_violation_runtime_repeats_string_without_type_enforcement`)
- Test: [`tests/test_rule_py_typ_001.py`](../tests/test_rule_py_typ_001.py) (`test_annotation_only_counterexample_fails_at_json_any_boundary`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.11 Library Reference — typing (runtime does not enforce annotations)](https://docs.python.org/3.11/library/typing.html) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python 3.15 Library Reference — typing](https://docs.python.org/3.15/library/typing.html) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python Typing Specification — Index & Meta](https://typing.python.org/en/latest/spec/index.html) (`typing-spec`, verified `2026-12-15`)
- [PEP 484 — Type Hints](https://peps.python.org/pep-0484/) (`pep`, verified `2026-12-15`)
- [mypy Documentation — Error codes enabled by default (arg-type)](https://mypy.readthedocs.io/en/stable/error_code_list.html) (`tool-docs`, verified `2026-12-15`)
- [mypy Documentation — Error codes for optional checks (no-untyped-def)](https://mypy.readthedocs.io/en/stable/error_code_list2.html) (`tool-docs`, verified `2026-12-15`)

### PY-TYP-002 — Annotate Unknown External Payloads as `object` and Narrow Explicitly Instead of Spreading `Any`

- **Chinese Source**: [PY-TYP-002 (未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散)](../handbook/rules/PY-TYP-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 7 · Type Annotations and Public Interfaces
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to boundary functions handling JSON, configuration, or heterogeneous external payloads.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-18`

**Summary**: Bind unknown deserialized payloads (such as `json.loads` results) to `object` rather than letting `Any` propagate into core functions, forcing explicit runtime narrowing before downstream typed calls.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- mypy `strict = true` still allows explicit `Any` annotations and `Any` returned from `json.loads` to flow into business code unless explicitly bound to `object`.
- Behavioral tests remain necessary to verify narrowing logic correctly excludes subtleties like `bool` subclasses of `int`.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/api_and_modules.py`](../examples/patterns/api_and_modules.py) (`extract_positive_box_count`) — Accepts `object`, narrows explicitly to `Mapping`, and validates `type(raw_boxes) is int` to exclude booleans and strings.
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`extract_boxes_skipping_bool_check`) — Incomplete narrowing via `isinstance(raw, int)` returns the boolean `True`, which compares equal to 1.
- Test: [`tests/test_stage3_foundations.py`](../tests/test_stage3_foundations.py) (`test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings`)

**Authoritative Sources & Engineering Decisions**:
- [Python Typing Specification — Special Types (`Any` vs `object`)](https://typing.python.org/en/latest/spec/special-types.html#any) (`typing-spec`, verified `2026-12-16`)
- [mypy Documentation — Dynamically typed code (`Any` vs `object`)](https://mypy.readthedocs.io/en/stable/dynamic_typing.html) (`tool-docs`, verified `2026-12-16`)

### PY-TYP-003 — Encode Value Domains and Identifier Types with Literal, Final, and NewType

- **Chinese Source**: [PY-TYP-003 (用 Literal、Final、NewType 把取值域与标识类型写进类型)](../handbook/rules/PY-TYP-003.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 7 · Type Annotations and Public Interfaces
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Closed value sets, constants that must not be reassigned, and same-typed identifiers that are easy to swap; externally driven values stay unlocked.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Type checkers enforce Literal/NewType, but whether a value set is truly closed or ids deserve distinction is a human call.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`status_label`) — status_label takes Literal[open, paid, shipped], so a misspelled status fails type checking instead of runtime.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`greeting_for_user`) — NewType keeps user and order ids apart statically.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`status_label_unsafe`) — status_label_unsafe accepts any string, so a typo like paied silently falls into the unknown branch.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`greeting_for_id_unsafe`) — Counterexample for PY-TYP-003: order id passes where user id belongs.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_typ_003_literal_status`)

**Authoritative Sources & Engineering Decisions**:
- [Python Typing Specification](https://typing.python.org/en/latest/spec/) (`typing-spec`, verified `2026-12-27`)

### PY-VAL-001 — Validate External Inputs Against Explicit Contracts Before Business Logic

- **Chinese Source**: [PY-VAL-001 (外部输入进入业务逻辑前必须按契约校验)](../handbook/rules/PY-VAL-001.md)
- **Constraint Level**: Mandatory (`【强制】`)
- **Chapter**: Chapter 8 · Type Narrowing and Input Validation
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 at every ingestion boundary receiving untrusted external data (files, JSON, network payloads, CLI, or environment inputs).
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-15`

**Summary**: Validate untrusted external payloads against explicit structural, type, and domain-value contracts before passing them into internal business logic; remember that bool subclasses int in Python, avoid unauthorized silent coercion, and do not rely on static linters or type annotations alone.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy can verify domain input contracts such as strict positive integer bounds, boolean rejection, surrogate-free SKU rules, or protocol-specific JSON policies.
- Code using `isinstance(value, int) and value > 0` passes both Ruff and strict mypy while silently accepting `True` at runtime.
- Annotating values read from `json.loads` (`Any`) passes strict mypy without preventing invalid runtime payloads.

**Executable Examples & Tests**:
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`validate_sku`) — Explicitly validates non-empty, non-blank, surrogate-free Unicode string SKUs.
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`validate_boxes`) — Explicitly validates strict built-in positive integer boxes (`type(value) is int and 1 <= value <= MAX_BOXES_PER_RECORD`), rejecting bools, zero, negatives, out-of-range integers, strings, floats, and None.
- Compliant: [`examples/replenishment/importer.py`](../examples/replenishment/importer.py) (`parse_replenishment_line`) — Binds `json.loads` output to `object`, isolates parse-boundary failures (malformed syntax, NaN/Infinity, duplicate keys, int-digit limit, and parser RecursionError on deep nesting without claiming a uniform cross-interpreter depth cap), ignores unknown extra fields when parsed cleanly, and validates required fields before constructing a typed record.
- Violation / Counterexample: [`fixtures/counterexamples/runtime_validation_gaps.py`](../fixtures/counterexamples/runtime_validation_gaps.py) (`parse_boxes_relying_on_annotation_only`) — Counterexample 1: trusts type annotations on external JSON payloads without validation, returning `"33"` for `"3"` and `2` for `true`.
- Violation / Counterexample: [`fixtures/counterexamples/runtime_validation_gaps.py`](../fixtures/counterexamples/runtime_validation_gaps.py) (`parse_boxes_isinstance_int_only`) — Counterexample 2: checks only `isinstance(value, int)` and `value > 0`, silently accepting `True` because `bool` subclasses `int`.
- Test: [`tests/test_rule_py_val_001.py`](../tests/test_rule_py_val_001.py) (`test_validate_boxes_accepts_positive_integers_including_boundary_one`)
- Test: [`tests/test_rule_py_val_001.py`](../tests/test_rule_py_val_001.py) (`test_validate_boxes_rejects_booleans_zero_negatives_strings_floats_and_none`)
- Test: [`tests/test_rule_py_val_001.py`](../tests/test_rule_py_val_001.py) (`test_validate_sku_accepts_non_empty_and_rejects_invalid_values`)
- Test: [`tests/test_rule_py_val_001.py`](../tests/test_rule_py_val_001.py) (`test_counterexample_isinstance_int_silently_accepts_true`)
- Test: [`tests/test_rule_py_val_001.py`](../tests/test_rule_py_val_001.py) (`test_counterexample_annotation_only_silently_accepts_str_and_bool`)
- Test: [`tests/test_replenishment_importer.py`](../tests/test_replenishment_importer.py) (`test_import_mixed_jsonl_matches_expected_records_and_errors`)

**Authoritative Sources & Engineering Decisions**:
- [Python 3.11 Standard Library — Built-in Functions (`bool` subclasses `int`)](https://docs.python.org/3.11/library/functions.html#bool) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python 3.11 Standard Library — Numeric Types (`int`, `float`, `complex`) & Integer String Conversion Limit](https://docs.python.org/3.11/library/stdtypes.html#numeric-types-int-float-complex) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python 3.15 Standard Library — Built-in Types (`Boolean Type - bool`)](https://docs.python.org/3.15/builtins/stdtypes.html#boolean-type-bool) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python 3.15 Library Reference — typing (runtime does not enforce annotations)](https://docs.python.org/3.15/library/typing.html) (`python-stdlib-docs`, verified `2026-12-15`)
- [Python 3.15 Standard Library — json (parse_constant, object_pairs_hook, allow_nan)](https://docs.python.org/3.15/library/json.html) (`python-stdlib-docs`, verified `2026-12-15`)
- [Lingxiao Edition Engineering Decision — Replenishment Importer Input Contract](../examples/replenishment/importer.py) (`lingxiao-decision`, verified `2026-12-15`)

### PY-VAL-002 — Aggregate Validation Errors for Batch Input; Fail Fast for Single Commands

- **Chinese Source**: [PY-VAL-002 (批量输入校验应聚合报告全部错误，单条命令快速失败)](../handbook/rules/PY-VAL-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 8 · Type Narrowing and Input Validation
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Validation of bulk input — imports, forms, batch APIs; single commands and security checks fail fast instead.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Collect per-field/per-row errors for imports and forms; fail fast where continuing is meaningless or unsafe.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether errors depend on each other or where to cap aggregation; streaming vs in-memory depends on volume.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`validate_rows`) — validate_rows collects every row's sku and qty problems with row numbers; truncation notes the real total, and exactly hitting the cap is not truncation.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`apply_single_command`) — Single command: fail fast, nothing half-applied.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`validate_rows_unsafe`) — validate_rows_unsafe returns at the first bad row, forcing users into fix-one-reimport-one cycles.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`apply_single_command_unsafe`) — Counterexample for PY-VAL-002: state touched before validation.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_val_002_aggregate_errors`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-WEB-001 — Separate Web API Schemas and Distinguish HTTP `If-Match` Precondition Failures (`412`) from Business Conflicts (`409`)

- **Chinese Source**: [PY-WEB-001 (Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）)](../handbook/rules/PY-WEB-001.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 21 · Web APIs and Framework Practices
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Applies across Python 3.11–3.15 to HTTP/REST APIs handling conditional writes (`If-Match`), optimistic version conflicts, and idempotency keys.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-26`

**Summary**: Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Neither Ruff nor mypy verifies RFC 9110 `412` vs `409` semantics or whether response DTOs omit private ORM fields.
- Separate FastAPI and Django integration checks exclude production authorization, network transport and asynchronous SQLAlchemy sessions.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/security_and_web.py`](../examples/patterns/security_and_web.py) (`evaluate_order_update_request`) — Distinguishes failed `If-Match` (`412`, 0 writes), already-succeeded replay (`200`, 0 writes), idempotency-key mismatch (`409`), and body version conflict (`409`).
- Violation / Counterexample: [`fixtures/counterexamples/stage3_patterns.py`](../fixtures/counterexamples/stage3_patterns.py) (`evaluate_if_match_returns_409_bug`) — Maps a false HTTP `If-Match` precondition to `409 Conflict` and ignores the RFC 9110 already-succeeded exception.
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409`)
- Test: [`tests/test_stage3_security_web_data_ai.py`](../tests/test_stage3_security_web_data_ai.py) (`test_py_web_001_strong_lists_and_zero_write_decisions`)

**Authoritative Sources & Engineering Decisions**:
- [RFC 9110 — HTTP Semantics (Sections 8.8.3.2 and 13.1.1 If-Match, Section 13.2.2, Section 15.5.10 409, Section 15.5.13 412)](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1) (`tool-docs`, verified `2026-12-17`)
- [Lingxiao Edition Engineering Decision — Business Conflict 409 & Schema Separation](../handbook/chapters/21-web-apis-and-frameworks.md) (`lingxiao-decision`, verified `2026-12-16`)

### PY-WEB-002 — List Endpoints Must Paginate with Caps; Prefer Cursor Pagination over Deep Offsets

- **Chinese Source**: [PY-WEB-002 (列表接口应分页并设上限，游标分页优于深偏移)](../handbook/rules/PY-WEB-002.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 21 · Web APIs and Framework Practices
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: List endpoints, especially collections that grow or are read while written; provably bounded lookup tables may return everything with the bound documented.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot judge how large the table will grow or whether the sort key is stable; caps depend on data volume and callers.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`paginate`) — paginate does keyset paging on (created_at, id), caps limit at 100, and returns the next cursor.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`paginate_unsafe`) — paginate_unsafe returns whatever limit the client asks for, so one request can drag back the whole table.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_web_002_pagination_cap_and_cursor`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-WEB-003 — Error Responses Must Be Structured Without Leaking Internals; Separate Status Codes from Error Codes

- **Chinese Source**: [PY-WEB-003 (错误响应应结构化且不泄露内部细节，状态码与错误码分工明确)](../handbook/rules/PY-WEB-003.md)
- **Constraint Level**: Recommended (`【推荐】`)
- **Chapter**: Chapter 21 · Web APIs and Framework Practices
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Error responses of external HTTP APIs; internal service-to-service calls may carry more diagnostics but never secrets or raw tracebacks.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot tell whether a variable in the message leaks SQL, paths, or internal hosts, nor whether error codes are carved sensibly.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`error_envelope`) — error_envelope returns only code, a safe message, and request_id; internals stay in server logs, linked by the correlation id.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`http_error`) — Status code for the class, ``code`` for the detail.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`validation_error_response`) — Per-field validation errors the client can point at.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`unknown_error_response`) — Unknown failures get one generic 500 body.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`error_envelope_unsafe`) — error_envelope_unsafe echoes the exception type and text to the client, exposing details like internal addresses.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`http_error_unsafe`) — Counterexample for PY-WEB-003: invented status, internal text leaked.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_web_003_error_envelope_is_safe`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)

### PY-WEB-004 — Evolve APIs Compatibly: Add Fields, Do Not Remove; Breaking Changes Need a New Version

- **Chinese Source**: [PY-WEB-004 (接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本)](../handbook/rules/PY-WEB-004.md)
- **Constraint Level**: Reference (`【参考】`)
- **Chapter**: Chapter 21 · Web APIs and Framework Practices
- **Python Scope**: `Python 3.11–3.15` (min `3.11`, target max `3.15`)
- **Applicability**: Evolving APIs that already have external consumers; unpublished internal APIs may change directly if all callers ship together.
- **Automation Coverage**: `manual` (human review required: `True`)
- **Source review date**: `2026-12-27`

**Summary**: Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window.

**Tool Mappings**:
- None configured as a complete automated gate; enforced via runtime validation code, automated boundary tests, and code review.

**Not Covered by Static Tools**:
- Tools cannot know who still consumes an old field or how much traffic remains; safe removal needs monitoring data.

**Executable Examples & Tests**:
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`serialize_user_v1`) — serialize_user_v1 keeps id and name while adding display_name, so old and new clients both work.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`bind_user_update`) — Whitelist binding: unknown fields ignored, never assigned.
- Compliant: [`examples/patterns/extended_rules.py`](../examples/patterns/extended_rules.py) (`read_user_response`) — Client side: ignore response fields it does not know.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`serialize_user_unsafe`) — serialize_user_unsafe renames id to user_id, breaking old clients on the spot — a breaking change inside one version.
- Violation / Counterexample: [`fixtures/counterexamples/extended_rules.py`](../fixtures/counterexamples/extended_rules.py) (`bind_user_update_unsafe`) — Counterexample for PY-WEB-004: whole body assigned, is_admin included.
- Test: [`tests/test_extended_rules.py`](../tests/test_extended_rules.py) (`test_py_web_004_additive_fields_keep_compatibility`)

**Authoritative Sources & Engineering Decisions**:
- [凌霄版工程约定](../examples/patterns/extended_rules.py) (`lingxiao-decision`, verified `2026-12-27`)
