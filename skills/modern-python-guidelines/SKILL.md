---
name: modern-python-guidelines
description: Modern Python (3.11-3.15) engineering guidelines, code review checklist, and verifiable guardrails derived from Modern Python Guidelines (Lingxiao Edition). Use when authoring, reviewing, refactoring, or hardening Python modules, types, validation boundaries, exceptions, async/concurrency, SQLite/DB transactions, HTTP APIs, security configs, or AI/LLM pipelines.
license: Apache-2.0
---

# Modern Python Guidelines (Lingxiao Edition) — Agent Skill

<!-- handbook-version -->
**Handbook version** `1.0.0`

Check that the index and the selected slice show this version. For a development snapshot, also match the source revision and file hashes against the original package manifest. Report missing provenance or mixed versions before relying on a rule.

Use this skill for Python engineering decisions in a downstream project. For a prose-only change or a different language, follow the project's own guidance. The handbook's internal tooling is outside the downstream workflow.

## Start with the request

1. Identify the permitted paths and actions. Keep reviews read-only unless remediation is authorized separately. Inspect current edits, the supported Python floor, lockfile, static targets and actual runtime. Check uncertain API names and signatures against the installed version or its official source.
2. Find the rule in the index below, then read the relevant slice. Search within it for the exact ID. Read **正式条款** and **适用边界与例外** together. The Chinese clauses govern. Preserve the distinction between mandatory, recommended and reference. A tool code only covers its documented scope.
3. For the full rationale, inspect `handbook/rules/<ID>.md` in the matching handbook revision, then its examples, tests and chapter. The standalone directory includes clauses and exceptions. It lists source paths but does not bundle the handbook or executable examples. State what was unavailable.

## Progressive Disclosure Routing (`references/`)

Load ONLY the reference slice relevant to your current task:

| Task / Review Focus | Load Reference File | Chapter range / index |
| --- | --- | --- |
| Naming, imports, object model, mutability, iterators, closures, classes, typing, runtime validation, exceptions | [01-foundations-types-exceptions.md](./references/01-foundations-types-exceptions.md) | Ch. 1–9 |
| Resource ownership, UTF-8 files/subprocesses, UTC time & monotonic deadlines, `Decimal` money, threads/GIL, `asyncio` cancellation & bounded workers, HTTP retries, SQLite/DB transactions & idempotency | [02-resources-time-concurrency-db.md](./references/02-resources-time-concurrency-db.md) | Ch. 10–16 |
| Project layout, portable configs/packaging, anti-false-green testing, secret redaction, Web API `412` vs `409`, streaming memory & cache lifecycle, AI/LLM guardrails, Agent collaboration | [03-architecture-security-web-ai.md](./references/03-architecture-security-web-ai.md) | Ch. 17–24 |
| Full rule lookup table (ID, level, scope, tool coverage) and 24-chapter topic map | [04-rule-index-and-chapters.md](./references/04-rule-index-and-chapters.md) | Complete index of all formal rules and all 24 handbook chapters |

---

## Apply the rule

- For `PY-FUN-001` test omission twice, then the identity of explicit empty and nonempty inputs for in-place APIs. Check intentional sharing for documented ownership, concurrency and cleanup.
- For `PY-NET-001` keep an uncertain order write pending unless confirmed. Retry only when the server guarantees replay for the same scope, key and payload throughout the retry window and the monotonic deadline permits bounded backoff. A later rejection alone cannot settle an earlier timeout.
- For an implementation or refactor, state the invariant and observable effects. Exercise a failing case and a control through the public entry. Prefer one concrete operation over speculative abstractions. Keep real transactions, clocks or cancellation where they determine the outcome. Identify simulated boundaries.
- For review, group findings by cause with trigger, expected versus actual behavior, location, applicable rule and closure test. If evidence is missing, say what would decide it.
- Use existing isolated checks and report exact commands, interpreters, counts, exit codes and untested boundaries. Never claim runtime evidence from collection or static analysis, or silence failures with `Any`, `cast`, broad ignores or skipped assertions. Environment sync writes files and requires a permitted environment. Protect user IDE settings, system Python and unrelated edits. Git changes, publishing, payments and deletion need separate authority.
