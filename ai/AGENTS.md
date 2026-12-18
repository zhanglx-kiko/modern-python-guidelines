# Python Project AI Guidelines (Lingxiao Edition Template)

> Copy this template to your downstream Python repository root as `AGENTS.md`, then fill in your project's actual `requires-python`, package paths, and test commands.
> Reference handbook: Modern Python Guidelines (Lingxiao Edition) — formal rules (`PY-*-*`).

---

## 0. Mandatory Pre-Edit Checks (Step-0)

Before editing any file, inspect actual repository facts (never guess):

1. Read `pyproject.toml`, lockfiles (`uv.lock` / `pylock.toml`), `.python-version`, and existing CI config to confirm:
   - Minimum supported Python version (`requires-python`, e.g. `>=3.11`);
   - Static checker target versions (`[tool.ruff] target-version`, `[tool.mypy] python_version`);
   - Actual isolated virtualenv Python implementation, patch version, and `sys.version_info.releaselevel == "final"`.
2. Check current Git status (`git status --short`, branch, staged/unstaged changes). Never overwrite, revert, or clean another developer's uncommitted work.
3. Never install dependencies into system/global Python `site-packages`, modify system `PATH`, or introduce new third-party dependencies without stating necessity, license compatibility, and maintenance cost.
4. Never write syntax or stdlib APIs newer than `requires-python` (for example, do not use Python 3.12+ PEP 695 `type` statements, `itertools.batched`, or `sqlite3(..., autocommit=...)` directly in 3.11-compatible code without version guards).

---

## 1. Core Python Engineering Rules (High-Signal Guardrails)

### Language Semantics & Data Models
- **PY-FUN-001**: Never use mutable defaults (`[]`, `{}`, `set()`); use `None` + explicit `if x is None:` (never `x or []`, which breaks explicit empty inputs).
- **PY-FUN-002**: In loops building delayed closures/callbacks, bind the iteration value explicitly (factory function or `functools.partial`).
- **PY-OBJ-001**: When cloning objects containing nested mutable state, explicitly isolate nested mutable layers or model read-only snapshots with fully immutable graphs (`@dataclass(frozen=True, slots=True)` + `tuple`/`frozenset`).
- **PY-OBJ-002**: Always test `None` with `is None` / `is not None`, never `== None` / `!= None`.
- **PY-ITR-001**: Never iterate a single-use `Iterator`/generator twice; use single-pass reduction, explicit bounded materialization (`Sequence`), or a replayable factory.
- **PY-CLS-001 / PY-CLS-002**: Never put mutable containers as shared class attributes on ordinary classes; prefer composition and focused `typing.Protocol` interfaces over deep inheritance or Java-style `IFoo`/`FooImpl` boilerplate.
- **PY-MOD-001 / PY-MOD-002**: Keep module top-level free of I/O, global mutations, or `sys.exit()`; define explicit `__all__` for public packages and avoid `from x import *`.

### Types, Validation & Exceptions
- **PY-TYP-001 / PY-TYP-002**: Annotate public functions completely; hold unknown external payloads as `object` (not `Any`) and narrow explicitly; do not silence mypy with `Any`, `cast`, or bare `# type: ignore`.
- **PY-VAL-001**: Static type hints do NOT enforce runtime checks in CPython. Validate untrusted input (JSON/HTTP/CLI/env/LLM output) at boundaries: explicitly reject `bool` for `int` contracts (`type(v) is int`), reject `NaN`/`Infinity` and duplicate JSON keys where required, and enforce explicit numeric bounds.
- **PY-EXC-001 / PY-EXC-002**: Never write bare `except:` or swallow `BaseException` (`CancelledError`, `KeyboardInterrupt`, `SystemExit`) without bare `raise`. When translating exceptions, explicitly choose `from exc` (preserve cause) or `from None` (suppress default traceback chaining for redaction).

### Resources, Files, Time, Money & Concurrency
- **PY-RES-001 / PY-FIO-001**: Manage owned resources via `with` / `ExitStack` without closing caller-borrowed streams. Always pass explicit `encoding="utf-8"` (and `newline="\n"` for normalized cross-platform text files); never hide decode failures with `errors="ignore"`.
- **PY-TIM-001 / PY-NUM-001**: Store/transmit timestamps as timezone-aware UTC (`datetime.now(UTC)`); measure timeouts/deadlines strictly with `time.monotonic()`. Compute money/tax with `Decimal` (constructed from `str`/`int`, never `float`) or integer minor units with explicit contract-agreed rounding.
- **PY-CON-001**: Never treat the CPython GIL as business thread safety; guard shared mutable invariants with `threading.Lock` or message queues.
- **PY-ASY-001 / PY-ASY-002**: Clean up in `try...finally` / `async with` and always propagate `asyncio.CancelledError`; bound bulk async work with fixed workers + bounded `asyncio.Queue(maxsize=...)` (remember `Semaphore` alone does not bound created `Task` count).

### External Calls, Databases, Security, Web & AI
- **PY-NET-001**: Enforce connect/read and monotonic end-to-end deadline budgets; never blindly retry `4xx` errors or non-idempotent writes after read timeouts without an explicit idempotency key.
- **PY-DBT-001 / PY-DBT-002**: Wrap multi-step writes in one explicit transaction boundary; verify rollback and commit durability using an independent connection; enforce idempotency with DB `UNIQUE` constraints + conditional updates. For SQLite, execute `PRAGMA foreign_keys = ON` only when `in_transaction is False` and read back `1` (on 3.12+, open with `autocommit=True`, enable/verify FK, then set `conn.autocommit = False`).
- **PY-SEC-001**: Never hardcode real secrets or echo raw secret/config values in errors, formatted tracebacks (`from None`), or logs; remember `from None` does not erase `__context__` and `field(repr=False)` only affects `__repr__`.
- **PY-WEB-001**: Separate request/response schemas from ORM models; distinguish HTTP `412 Precondition Failed` (`If-Match` precondition failure) from `409 Conflict` (business version or idempotency payload mismatch).
- **PY-LLM-001**: Treat LLM outputs as untrusted input: enforce candidate count conservation, contract validation, controlled master-data allowlists, and human approval before high-risk writes.

---

## 2. Verification & Honest Reporting (PY-TST-001 / PY-AGT-001)

Run read-only checks from the project's isolated virtual environment after every code change:

```bash
uv lock --check
uv sync --locked
uv run ruff format --check .
uv run ruff check --no-fix --no-fix-only .
uv run mypy .
uv run pytest
```

Hard prohibitions:
- Never claim checks passed without running them; never equate static check success or `--collect-only` with behavioral verification.
- Never weaken linter/mypy config, delete failing assertions, add unjustified `pytest.skip`/`xfail`, or extrapolate untested Python versions or OS platforms as verified.
- Never run `git commit`, `git push`, `git tag`, publish packages, or change licenses without explicit human authorization.

## Support scope and acceptance

- Apply a **current-only baseline** only if the user explicitly confirms all three conditions. The project is not in service, existing data may be discarded, and no old version needs support. Otherwise honor existing obligations. Reconfirm scope and data protection at launch, when data must be retained or a new external commitment arises. Protect the data and avoid adding compatibility on your own in the meantime.
- In that scope, make breaking changes directly in current contracts, schemas, settings and initialization seeds. Update all controlled callers together. Remove legacy APIs, names, readers, detection, dual paths, fallbacks, bridges, runtime schema patching and cross-version upgrade, conversion, repair and backfill tooling. Remove their dependencies, fixtures, upgrade checks and packaging entries across clients, services, databases, SDKs, generated files, examples, CI and deployment. No switches, stubs, renamed or archived implementations. Document only current behavior and procedures. Drop obsolete comparisons, commands, migration paths and references without a removal log. Do not revive them in later tasks.
- Preserve current functionality, permissions, audit trails, idempotency, transactions, key rotation, retries, compensation, recovery and assertions. Check source, callers and shipped artifacts against clean setup, seeds, interrupted same-version recovery, repeats, invalid input and final state. Legacy import and upgrade tests are out of scope. Rebuilds, wipes, deleting volumes or external material and rewriting Git history require separate permission. Check ownership, users and impact first. Stop the affected operation for real data, shared resources or unclear ownership. Installers must never erase data by default.
- Agree on goals, supported scope, exclusions, baseline, candidate and stage criteria before work. Explain any change, impact and retest scope. Identify authoritative data, decision owners, invariants, valid transitions, transaction and recovery boundaries. Exercise real entry points and isolated real dependencies as relevant. Prove that races and faults occurred. Check valid and invalid input, denial, duplicates, reordering, timeout, interruption, partial success and recovery against independent expectations, persisted effects, files, receipts and audit records. Never derive expected values from the subject or rely solely on success responses, logs, empty queues, builds or test counts.
- Reviews are read-only by default. Consolidate initial findings by cause with stable IDs, requirement, trigger, expected and actual outcomes, impact, evidence, fix and closure criteria. Separate reproduced and statically proven defects, mandatory deviations, faulty test models, existing debt, unverified behavior, missing prerequisites and suggestions. Report no findings plainly. Retain failing cases and rerun them with controls and affected paths. After two failed returns, compare both fixes, minimize the case and examine ownership and duplicate decisions. Check missed state combinations together. Avoid patch stacking, line-count splits and weaker gates.
- Close passes. Default to one full review and a focused recheck of open items, changes and affected dependencies. Reopen only for a relevant change, invalid evidence or a concrete counterexample. Record the prior decision, trigger, impact and new closure test. Evaluate serious new risks separately. Rounds alone never establish acceptance.
- Decide development verification, test deployment, environment acceptance and release separately. Collect post-deployment evidence at that stage. Restore missing tools, data or environments within authorization and retest. Do not reduce load, skip checks, relax assertions or switch candidates to pass. Block only the step affected by a confirmed defect or missing requirement. State recovery conditions and keep independent work moving. No authority to deploy, pay, send externally or delete data is implied.
- Bind evidence to the candidate, artifacts and environment. Distinguish direct tests, third-party records and static conclusions. Report passed, failed, not run, not applicable and residual risks separately. Request only missing evidence when that is the sole gap. Close once all required evidence supports acceptance.
