# GitHub Copilot Instructions — Modern Python Guidelines (Template)

> Copy this file to your downstream Python repository at `.github/copilot-instructions.md` and customize for your project's Python version and test commands.

## Python Engineering Standards

- **Compatibility**: Match `requires-python` in `pyproject.toml`. Do not introduce Python 3.12+/3.14+ syntax or APIs into 3.11-compatible modules without explicit version guards.
- **Functions & Data Models**:
  - Avoid mutable default arguments (`PY-FUN-001`); check `if arg is None:` instead of `arg or []`.
  - Capture loop variables explicitly in delayed closures (`PY-FUN-002`).
  - Isolate nested mutable objects on clone (`PY-OBJ-001`); compare `None` using `is None` / `is not None` (`PY-OBJ-002`).
  - Do not consume single-use iterators twice (`PY-ITR-001`); do not define mutable class attributes on plain classes (`PY-CLS-001`); keep imports free of side effects (`PY-MOD-001`).
- **Typing & Runtime Validation**:
  - Annotate all public signatures (`PY-TYP-001`). Hold unknown JSON/external payloads as `object` instead of `Any` (`PY-TYP-002`), and avoid `cast` or unscoped `# type: ignore`.
  - Enforce runtime validation at system boundaries (`PY-VAL-001`): reject `bool` where `int` is expected (`type(x) is int`), guard numeric bounds, and validate LLM/external outputs against controlled allowlists (`PY-LLM-001`).
- **Exceptions, Security & Resources**:
  - Never use bare `except:` or swallow `asyncio.CancelledError`/`BaseException` (`PY-EXC-002`, `PY-ASY-001`).
  - Explicitly use `from exc` or `from None` when translating exceptions (`PY-EXC-001`), and use `from None` + redaction when rejecting invalid config/secrets so formatted tracebacks and logs never echo raw secret values (`PY-SEC-001`).
  - Specify `encoding="utf-8"` explicitly on text files (`PY-FIO-001`) and use `with`/`ExitStack` for owned resources without closing caller-borrowed streams (`PY-RES-001`).
- **Time, Money, Concurrency, DB & HTTP**:
  - Use timezone-aware UTC (`datetime.now(UTC)`) and `time.monotonic()` for deadlines (`PY-TIM-001`); use `Decimal` from `str`/`int` with explicit rounding for financial amounts (`PY-NUM-001`).
  - Protect shared mutable thread state explicitly (`PY-CON-001`), bound async batch concurrency via fixed workers + bounded queues (`PY-ASY-002`), and avoid blind retries on non-idempotent network writes (`PY-NET-001`).
  - Wrap multi-step DB writes atomically, verify persistence via an independent connection (`PY-DBT-001`), enforce idempotency with DB `UNIQUE` constraints (`PY-DBT-002`), and enable SQLite `PRAGMA foreign_keys = ON` only outside active transactions + verify readback `1`.
  - Separate HTTP `412 Precondition Failed` (`If-Match`) from `409 Conflict` (`PY-WEB-001`).
- **Verification**:
  - Run `ruff format --check`, `ruff check --no-fix --no-fix-only`, `mypy`, and `pytest` inside the project's isolated virtualenv. Do not weaken checks, skip failing tests, or claim unverified environments passed.

## Support scope and acceptance

- Apply a **current-only baseline** only if the user explicitly confirms all three conditions. The project is not in service, existing data may be discarded, and no old version needs support. Otherwise honor existing obligations. Reconfirm scope and data protection at launch, when data must be retained or a new external commitment arises. Protect the data and avoid adding compatibility on your own in the meantime.
- In that scope, make breaking changes directly in current contracts, schemas, settings and initialization seeds. Update all controlled callers together. Remove legacy APIs, names, readers, detection, dual paths, fallbacks, bridges, runtime schema patching and cross-version upgrade, conversion, repair and backfill tooling. Remove their dependencies, fixtures, upgrade checks and packaging entries across clients, services, databases, SDKs, generated files, examples, CI and deployment. No switches, stubs, renamed or archived implementations. Document only current behavior and procedures. Drop obsolete comparisons, commands, migration paths and references without a removal log. Do not revive them in later tasks.
- Preserve current functionality, permissions, audit trails, idempotency, transactions, key rotation, retries, compensation, recovery and assertions. Check source, callers and shipped artifacts against clean setup, seeds, interrupted same-version recovery, repeats, invalid input and final state. Legacy import and upgrade tests are out of scope. Rebuilds, wipes, deleting volumes or external material and rewriting Git history require separate permission. Check ownership, users and impact first. Stop the affected operation for real data, shared resources or unclear ownership. Installers must never erase data by default.
- Agree on goals, supported scope, exclusions, baseline, candidate and stage criteria before work. Explain any change, impact and retest scope. Identify authoritative data, decision owners, invariants, valid transitions, transaction and recovery boundaries. Exercise real entry points and isolated real dependencies as relevant. Prove that races and faults occurred. Check valid and invalid input, denial, duplicates, reordering, timeout, interruption, partial success and recovery against independent expectations, persisted effects, files, receipts and audit records. Never derive expected values from the subject or rely solely on success responses, logs, empty queues, builds or test counts.
- Reviews are read-only by default. Consolidate initial findings by cause with stable IDs, requirement, trigger, expected and actual outcomes, impact, evidence, fix and closure criteria. Separate reproduced and statically proven defects, mandatory deviations, faulty test models, existing debt, unverified behavior, missing prerequisites and suggestions. Report no findings plainly. Retain failing cases and rerun them with controls and affected paths. After two failed returns, compare both fixes, minimize the case and examine ownership and duplicate decisions. Check missed state combinations together. Avoid patch stacking, line-count splits and weaker gates.
- Close passes. Default to one full review and a focused recheck of open items, changes and affected dependencies. Reopen only for a relevant change, invalid evidence or a concrete counterexample. Record the prior decision, trigger, impact and new closure test. Evaluate serious new risks separately. Rounds alone never establish acceptance.
- Decide development verification, test deployment, environment acceptance and release separately. Collect post-deployment evidence at that stage. Restore missing tools, data or environments within authorization and retest. Do not reduce load, skip checks, relax assertions or switch candidates to pass. Block only the step affected by a confirmed defect or missing requirement. State recovery conditions and keep independent work moving. No authority to deploy, pay, send externally or delete data is implied.
- Bind evidence to the candidate, artifacts and environment. Distinguish direct tests, third-party records and static conclusions. Report passed, failed, not run, not applicable and residual risks separately. Request only missing evidence when that is the sole gap. Close once all required evidence supports acceptance.
