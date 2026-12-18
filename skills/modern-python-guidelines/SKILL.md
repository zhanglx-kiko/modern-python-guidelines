---
name: modern-python-guidelines
description: Modern Python (3.11-3.15) engineering guidelines, code review checklist, and verifiable guardrails derived from Modern Python Guidelines (Lingxiao Edition). Use when authoring, reviewing, refactoring, or hardening Python modules, types, validation boundaries, exceptions, async/concurrency, SQLite/DB transactions, HTTP APIs, security configs, or AI/LLM pipelines.
license: Apache-2.0
---

# Modern Python Guidelines (Lingxiao Edition) — Agent Skill

This skill packages the **formal rules** and **24 engineering chapters** of *Modern Python Guidelines (Lingxiao Edition)* for progressive disclosure in downstream Python repositories.

> **Source of Truth**: All files under `references/` in this skill directory are **deterministically generated** from `handbook/rules/*.md` and `handbook/chapters/*.md` via `python -m tools.generate`. Never hand-edit `references/*.md` inside the handbook repository.

---

## Step 0: Mandatory Pre-Edit Verification

Before writing or refactoring Python code in any repository:

1. **Check Python target vs host**: Read `pyproject.toml` (`requires-python`, Ruff `target-version`, mypy `python_version`), lockfiles (`uv.lock` / `pylock.toml`), and the active virtualenv's exact `CPython` version and `releaselevel == "final"`. Never introduce syntax or stdlib APIs newer than `requires-python` without version guards.
2. **Check workspace state**: Inspect `git status` (or record file inventory if non-Git). Never overwrite, revert, or clean unrelated uncommitted edits, and never run `git commit`/`push`/`tag` or alter licenses without explicit human authorization.
3. **Respect environment isolation**: Install and run tools strictly inside isolated virtual environments — never mutate global Python `site-packages`, system `PATH`, or real user IDE global configs.

---

## Progressive Disclosure Routing (`references/`)

Load ONLY the reference slice relevant to your current task:

| Task / Review Focus | Load Reference File | Chapter range / index |
| --- | --- | --- |
| Naming, imports, object model, mutability, iterators, closures, classes, typing, runtime validation, exceptions | [01-foundations-types-exceptions.md](./references/01-foundations-types-exceptions.md) | Ch. 1–9 |
| Resource ownership, UTF-8 files/subprocesses, UTC time & monotonic deadlines, `Decimal` money, threads/GIL, `asyncio` cancellation & bounded workers, HTTP retries, SQLite/DB transactions & idempotency | [02-resources-time-concurrency-db.md](./references/02-resources-time-concurrency-db.md) | Ch. 10–16 |
| Project layout, portable configs/packaging, anti-false-green testing, secret redaction, Web API `412` vs `409`, streaming memory & cache lifecycle, AI/LLM guardrails, Agent collaboration | [03-architecture-security-web-ai.md](./references/03-architecture-security-web-ai.md) | Ch. 17–24 |
| Full rule lookup table (ID, level, scope, tool coverage) and 24-chapter topic map | [04-rule-index-and-chapters.md](./references/04-rule-index-and-chapters.md) | Complete index of all formal rules and all 24 handbook chapters |

---

## Core Verification Discipline

After code changes in a downstream Python repository, run read-only verification inside its isolated virtual environment:

```bash
uv lock --check
uv sync --locked
uv run ruff format --check .
uv run ruff check --no-fix --no-fix-only .
uv run mypy .
uv run pytest
```

**Hard prohibitions**:
- Never equate static tool success (Ruff/mypy) with runtime contract coverage (`PY-VAL-001`, `PY-DBT-001`, `PY-ASY-001`, `PY-SEC-001` require behavioral tests).
- Never silence errors by relaxing config, adding `Any`/`cast`/unscoped `# type: ignore`, skipping tests, using `--collect-only`, or rewriting exit codes.
- Always distinguish verified Python versions/OSes/integrations from unverified ones in final reports.
