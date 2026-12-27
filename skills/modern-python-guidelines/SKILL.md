---
name: modern-python-guidelines
description: Modern Python (3.11-3.15) engineering guidelines, code review checklist, and verifiable guardrails derived from Modern Python Guidelines (Lingxiao Edition). Use when authoring, reviewing, refactoring, or hardening Python modules, types, validation boundaries, exceptions, async/concurrency, SQLite/DB transactions, HTTP APIs, security configs, or AI/LLM pipelines.
license: Apache-2.0
---

# Modern Python Guidelines (Lingxiao Edition) — Agent Skill

<!-- handbook-version -->
**Handbook version** `1.0.0`

Check the version of the materials you use. For a development snapshot, also match the source revision and file hashes against the original package manifest. Report missing provenance or mixed versions before relying on a rule.

Use this skill for Python engineering decisions in a downstream project. For a prose-only change or a different language, follow the project's own guidance. The handbook's internal tooling is outside the downstream workflow. Read `agent-protocol.md` and `profiles.toml` at the project root or in the kit's `ai/` directory when available. The protocol defines execution, stop conditions, and evidence. Profiles narrow retrieval and never disable baseline safety or project constraints.

## Start with the request

1. Identify the permitted paths and actions. Keep reviews read-only unless remediation is authorized separately. Inspect current edits, the supported Python floor, lockfile, static targets and actual runtime. When the full kit is available, also read `handbook/version-policy.md` sections 3, 4 and 6 before choosing syntax, standard-library APIs or version claims. Check uncertain API names and signatures against the installed version or its official source.
2. If the request is phrased as a symptom (stale page, out of memory, times off by hours, flaky tests), first translate it into the likely technical problem, plus the project type only when the context actually says so. Write the translation down and pass it with the original wording to the router as `original (symptom translation: ...)`; do not mine trigger-word lists to force a match, and check the translation against the code after routing. When commands are permitted, prefer `python -B ai/route.py --root . "task" relative/path.py` in the kit or `python -B route.py "task" relative/path.py` in the project. Check the matched profiles, IDs and signals against the change. If commands are prohibited, the router fails or its inputs are missing, use the [05 routing card](./references/05-agent-routing.md). Follow the protocol's risk levels. A `fast-path` edit can use the route result directly.
3. When clauses are needed and execution is permitted, prefer `python -B ai/rule.py --root . PY-FUN-001` in the kit or `python -B rule.py PY-FUN-001` at the project root. Substitute each selected ID. The extractor requires the matching `handbook/rules/`. Use the returned Chinese clause and exceptions directly. Skip the index and topic slice after successful extraction. If extraction is unavailable or forbidden, read the matching Chinese source or use the index below to find the exact ID in its topic slice.
4. Check level, scope and applicability in the selected source metadata or slice. Keep mandatory, recommended and reference guidance distinct. For high-risk tasks read the complete `[agent]` checks, required evidence, stops and human decisions in `handbook/rules/<ID>.md` and the matched profiles' verification and stop conditions. The routing card gives only the first item per field. Pause affected actions if required evidence is missing.

### Using the Skill on its own

If the protocol is missing, reserve the fast path for edits to wording, formatting or local names with no behavior change or external effects. For other changes, read the applicable clauses and exceptions and check examples and tests. Treat persistence, external writes, access control, sensitive settings, cancellation, migrations, rollback, model-driven side effects and public compatibility as high risk. When in doubt, use the higher level. Keep project constraints and check security (PY-SEC-001), validation (PY-VAL-001) and testing (PY-TST-001) even without a profile. If the full rule checks, relevant profile requirements, authorization or recovery evidence are missing, pause the affected high-risk action and continue the permitted review.

## Reference lookup (`references/`)

The standalone Skill contains clauses, exceptions and paths to examples and tests. For rationale, full examples, executable tests or chapter context, consult the matching handbook. Report any unavailable evidence.

| Task / Review Focus | Load Reference File | Chapter range / index |
| --- | --- | --- |
| Naming, imports, object model, mutability, iterators, closures, classes, typing, runtime validation, exceptions | [01-foundations-types-exceptions.md](./references/01-foundations-types-exceptions.md) | Ch. 1–9 |
| Resource ownership, UTF-8 files/subprocesses, UTC time & monotonic deadlines, `Decimal` money, threads/GIL, `asyncio` cancellation & bounded workers, HTTP retries, SQLite/DB transactions & idempotency | [02-resources-time-concurrency-db.md](./references/02-resources-time-concurrency-db.md) | Ch. 10–16 |
| Project layout, portable configs/packaging, anti-false-green testing, secret redaction, Web API `412` vs `409`, streaming memory & cache lifecycle, AI/LLM guardrails, Agent collaboration | [03-architecture-security-web-ai.md](./references/03-architecture-security-web-ai.md) | Ch. 17–24 |
| Full rule lookup table (ID, level, scope, tool coverage) and 24-chapter topic map | [04-rule-index-and-chapters.md](./references/04-rule-index-and-chapters.md) | Complete index of all formal rules and all 24 handbook chapters |

---

## Apply the routed rules

- Merge baseline rules, matched profile rules and task-specific matches. Keep all applicable mandatory rules. For standard and high-risk tasks, read every selected clause and `适用边界与例外`. Treat tool coverage as partial evidence.
- For an implementation or refactor, state the invariant and observable effects. Exercise a failing case and a control through the public entry. Prefer one concrete operation over speculative abstractions. Keep real transactions, clocks or cancellation where they determine the outcome. Identify simulated boundaries.
- For review, group findings by cause with trigger, expected versus actual behavior, location, applicable rule and closure test. If evidence is missing, say what would decide it.
- Use existing isolated checks and report exact commands, interpreters, counts, exit codes and untested boundaries. Never claim runtime evidence from collection or static analysis, or silence failures with `Any`, `cast`, broad ignores or skipped assertions. Environment sync writes files and requires a permitted environment. Protect user IDE settings, system Python and unrelated edits. Git changes, publishing, payments and deletion need separate authority.
