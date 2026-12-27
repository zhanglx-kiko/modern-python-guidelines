# Modern Python Guidelines (Lingxiao Edition)

[简体中文](./README.md) · **English**

<!-- handbook-version -->
**Handbook version** `1.0.0`

[Changelog](./CHANGELOG.md) · [Release checks](./RELEASE.md) · [Apache License 2.0](./LICENSE) · [GitHub Actions](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml)

This is a **complete Python engineering handbook** for developers and code reviewers. Its 24 chapters cover naming, functions, object semantics, concurrency, databases, web APIs, data processing and AI applications, alongside project structure, testing and release. Read the chapters for design trade-offs and version differences. Look up a rule by ID for its scope, exceptions, examples and behavioral tests.

## Choose a starting point

1. **Read the handbook** through the [24 chapters and reading paths](./handbook/README.md) or the [English rule reference](./generated/rules.en.md). Chinese formal rules are authoritative.
2. **Code, refactor or review with AI**. Follow the [five-minute setup](./ai/README.md), merge one template with your project constraints, and copy the [execution protocol](./ai/agent-protocol.md) plus [project profiles](./ai/profiles.toml) to the downstream project root. The protocol provides deterministic rule routing, evidence requirements and stop conditions. Then check exceptions in the matching [Agent Skill](./skills/modern-python-guidelines/SKILL.md) or Chinese rule and run project tests.
3. **Run the [importer](./examples/replenishment/importer.py)** in the isolated environment below or choose [optional project settings](./configs/README.md). Reading requires no installation.

For handbook maintenance see [Contributing](./CONTRIBUTING.md). The verification commands below target this repository. CI checks Python on Windows, Ubuntu and macOS and builds the site on Ubuntu.

---

## Quick Links

| Everyday question | Start here (Chinese) |
| --- | --- |
| Why does the next call see the previous call’s list? | [Chapter 5 · Default arguments](./handbook/chapters/05-functions-and-call-semantics.md) |
| When can a JSONL importer continue after a malformed row? | [Chapter 11 · File and record errors](./handbook/chapters/11-files-encoding-and-serialization.md) |
| Why can tax totals differ by a cent? | [Chapter 12 · Precision and rounding](./handbook/chapters/12-time-numbers-and-precision.md) |

- **Full 24-Chapter Chinese Handbook & 7 Reading Paths**: [handbook/README.md](./handbook/README.md)
- **Conventions, Levels & Conflict Resolution (ZH)**: [handbook/conventions.md](./handbook/conventions.md)
- **Python Version Policy & Verification Scope (ZH)**: [handbook/version-policy.md](./handbook/version-policy.md)
- **English Rule Quick Reference (Generated)**: [generated/rules.en.md](./generated/rules.en.md)
- **Structured Rule Dictionary (Generated)**: [generated/rules.json](./generated/rules.json)
- **Runnable Business & Pattern Samples**: [Replenishment Importer](./examples/replenishment/importer.py) · [mixed.jsonl](./examples/data/mixed.jsonl) · [Pattern Modules](./examples/patterns/)
- **Downstream Config Templates**: [configs/README.md](./configs/README.md) (new-project / library / legacy-adoption / EditorConfig)
- **Downstream AI Templates & Execution Layer**: [ai/README.md](./ai/README.md) · [ai/agent-protocol.md](./ai/agent-protocol.md) · [ai/profiles.toml](./ai/profiles.toml) · [skills/modern-python-guidelines/SKILL.md](./skills/modern-python-guidelines/SKILL.md) · [Task templates](./ai/tasks.md) · [Offline evaluation](./ai/evaluation.md)
- **Static Docs Site & Continuous Integration**: [site/README.md](./site/README.md) · [.github/workflows/verify.yml](./.github/workflows/verify.yml)
- **Contributing Guide (ZH)**: [CONTRIBUTING.md](./CONTRIBUTING.md) · **License**: [Apache License 2.0](./LICENSE)

---

## Implemented Formal Rules

The table lists formal rules in ID order. Each rule has a single source of truth in `handbook/rules/*.md` and links to runnable examples and behavioral tests. Browse the [24 chapters by topic](./handbook/README.md). The [English quick reference](./generated/rules.en.md) and Agent Skill references are generated from the same sources.

<!-- derived: rules -->
| Rule ID | Level | Chapter | Scope | Summary | Automation & Review Boundary |
| --- | --- | --- | --- | --- | --- |
| [PY-AGT-001](./handbook/rules/PY-AGT-001.md) | Reference | Ch. 24 | Python 3.11–3.15 | Verify Target Python Version and Workspace State Before Edits; Report Tested Evidence Separately from Unverified Scope | Behavioral tests + review |
| [PY-AGT-002](./handbook/rules/PY-AGT-002.md) | Reference | Ch. 24 | Python 3.11–3.15 | AI Edits Stay Minimal: Touch Only Task-Related Files; Propose Refactors Separately | Behavioral tests + review |
| [PY-ARC-001](./handbook/rules/PY-ARC-001.md) | Recommended | Ch. 17 | Python 3.11–3.15 | Decouple Core Business Logic from CLI/Web Adapters and Infrastructure via Structured Return Values or `Protocol` | Behavioral tests + review |
| [PY-ASY-001](./handbook/rules/PY-ASY-001.md) | Mandatory | Ch. 14 | Python 3.11–3.15 | Complete Necessary Cleanup and Propagate Cancellation When Async Tasks Are Cancelled | Behavioral tests + review |
| [PY-ASY-002](./handbook/rules/PY-ASY-002.md) | Recommended | Ch. 14 | Python 3.11–3.15 | Bound Both Active Concurrency and Created Task Count in Async Batches; Avoid Event-Loop Blocking | Behavioral tests + review |
| [PY-ASY-003](./handbook/rules/PY-ASY-003.md) | Recommended | Ch. 14 | Python 3.11–3.15 | Use asyncio.timeout for Async Deadlines and Distinguish Timeout from External Cancellation | Behavioral tests + review |
| [PY-CLI-001](./handbook/rules/PY-CLI-001.md) | Recommended | Ch. 17 | Python 3.11–3.15 | CLIs Must Separate stdout from stderr and Encode Outcome Classes in Exit Codes | Behavioral tests + review |
| [PY-CLI-002](./handbook/rules/PY-CLI-002.md) | Reference | Ch. 17 | Python 3.11–3.15 | Validate CLI Arguments Early with Actionable Usage Hints | Behavioral tests + review |
| [PY-CLS-001](./handbook/rules/PY-CLS-001.md) | Mandatory | Ch. 6 | Python 3.11–3.15 | Never Share Mutable Objects as Class Attributes; Use `default_factory` for Mutable Dataclass Fields | Behavioral tests + review |
| [PY-CLS-002](./handbook/rules/PY-CLS-002.md) | Reference | Ch. 6 | Python 3.11–3.15 | Choose `dataclass`, `NamedTuple`, `TypedDict`, or `Protocol` by Data Role and Decoupling Needs | Behavioral tests + review |
| [PY-CLS-003](./handbook/rules/PY-CLS-003.md) | Recommended | Ch. 6 | Python 3.11–3.15 | Prefer Composition and Protocol Interfaces; Deep Inheritance Needs Justification | Behavioral tests + review |
| [PY-CON-001](./handbook/rules/PY-CON-001.md) | Mandatory | Ch. 13 | Python 3.11–3.15 | Protect Cross-Thread Mutable State Invariants Explicitly; Never Rely on the GIL for Business Thread Safety | Behavioral tests + review |
| [PY-CON-002](./handbook/rules/PY-CON-002.md) | Recommended | Ch. 13 | Python 3.11–3.15 | Producer-Consumer Queues Must Be Bounded with Backpressure | Behavioral tests + review |
| [PY-DBT-001](./handbook/rules/PY-DBT-001.md) | Mandatory | Ch. 16 | Python 3.11–3.15 | Ensure Multi-Step Database Writes Roll Back Completely on Failure and Verify Final Persisted State | Behavioral tests + review |
| [PY-DBT-002](./handbook/rules/PY-DBT-002.md) | Mandatory | Ch. 16 | Python 3.11–3.15 | Enforce Uniqueness and Idempotency via Database Constraints and Verify SQLite `PRAGMA foreign_keys` Outside Active Transactions | Behavioral tests + review |
| [PY-DBT-003](./handbook/rules/PY-DBT-003.md) | Recommended | Ch. 16 | Python 3.11–3.15 | Queries Should Use Indexes and Avoid N+1: Batch Fetch, Select Needed Columns, Stable Ordering | Behavioral tests + review |
| [PY-DBT-004](./handbook/rules/PY-DBT-004.md) | Recommended | Ch. 16 | Python 3.11–3.15 | Migrations Must Be Reversible or Forward-Fixable; Use Expand-Contract for Schema Changes | Behavioral tests + review |
| [PY-DBT-005](./handbook/rules/PY-DBT-005.md) | Recommended | Ch. 16 | Python 3.11–3.15 | Caches Need Invalidation, Capacity Bounds, and Protection against Penetration, Stampede, and Avalanche | Behavioral tests + review |
| [PY-EXC-001](./handbook/rules/PY-EXC-001.md) | Mandatory | Ch. 9 | Python 3.11–3.15 | Explicitly Preserve or Decide Exception Chaining When Translating to Domain Errors | ruff `B904` (configured) + behavioral tests + review |
| [PY-EXC-002](./handbook/rules/PY-EXC-002.md) | Mandatory | Ch. 9 | Python 3.11–3.15 | Forbid Bare `except:` Clauses and Silent Suppression of Business Errors or Control Signals | ruff `E722` (configured) + behavioral tests + review |
| [PY-EXC-003](./handbook/rules/PY-EXC-003.md) | Recommended | Ch. 9 | Python 3.11–3.15 | Domain Exceptions Form a Hierarchy: One Base to Catch, Subtypes for Retryability | Behavioral tests + review |
| [PY-FIO-001](./handbook/rules/PY-FIO-001.md) | Mandatory | Ch. 11 | Python 3.11–3.15 | Specify Explicit UTF-8 Encoding for Text Files and Subprocesses; Never Mask Errors with `errors="ignore"` | ruff `PLW1514` (candidate) + behavioral tests + review |
| [PY-FIO-002](./handbook/rules/PY-FIO-002.md) | Recommended | Ch. 11 | Python 3.11–3.15 | Write Files Atomically via Temp File plus os.replace | Behavioral tests + review |
| [PY-FUN-001](./handbook/rules/PY-FUN-001.md) | Mandatory | Ch. 5 | Python 3.11–3.15 | Avoid Accidental Shared Mutable State via Default Parameter Values | ruff `B006` (configured) + behavioral tests + review |
| [PY-FUN-002](./handbook/rules/PY-FUN-002.md) | Mandatory | Ch. 5 | Python 3.11–3.15 | Explicitly Capture Per-Iteration Values When Building Deferred Closures Inside Loops | ruff `B023` (configured) + behavioral tests + review |
| [PY-FUN-003](./handbook/rules/PY-FUN-003.md) | Recommended | Ch. 5 | Python 3.11–3.15 | Separate Pure Computation from Side Effects: Testable Core, IO at the Edges | Behavioral tests + review |
| [PY-ITR-001](./handbook/rules/PY-ITR-001.md) | Mandatory | Ch. 4 | Python 3.11–3.15 | Do Not Repeatedly Consume Single-Pass Iterators Without Explicit Materialization or Replay | Behavioral tests + review |
| [PY-ITR-002](./handbook/rules/PY-ITR-002.md) | Recommended | Ch. 4 | Python 3.11–3.15 | Close Generators and Iterators Explicitly; Prefer Context Managers for Lifecycles | Behavioral tests + review |
| [PY-LLM-001](./handbook/rules/PY-LLM-001.md) | Mandatory | Ch. 23 | Python 3.11–3.15 | Validate LLM Outputs Deterministically as Untrusted Input with Count Conservation and Human Approval for High-Risk Actions | Behavioral tests + review |
| [PY-LLM-002](./handbook/rules/PY-LLM-002.md) | Recommended | Ch. 23 | Python 3.11–3.15 | Version Prompts and Model Config; Gate Changes on a Fixed Evaluation Set | Behavioral tests + review |
| [PY-LOG-001](./handbook/rules/PY-LOG-001.md) | Recommended | Ch. 10 | Python 3.11–3.15 | Log with Structured Context and Correlation IDs; Keep Message Templates Separate from Arguments | Behavioral tests + review |
| [PY-LOG-002](./handbook/rules/PY-LOG-002.md) | Mandatory | Ch. 10 | Python 3.11–3.15 | Log Exceptions with Tracebacks and Redaction; Never Log Secrets or Personal Data | Behavioral tests + review |
| [PY-LOG-003](./handbook/rules/PY-LOG-003.md) | Reference | Ch. 10 | Python 3.11–3.15 | Choose Log Levels by Actionability: ERROR Requires Action, DEBUG Stays Off by Default | Behavioral tests + review |
| [PY-MEM-001](./handbook/rules/PY-MEM-001.md) | Reference | Ch. 22 | Python 3.11–3.15 | Distinguish Streaming Reads from Unbounded Result Accumulation and Manage Cache Eviction Lifecycles Explicitly | Behavioral tests + review |
| [PY-MOD-001](./handbook/rules/PY-MOD-001.md) | Mandatory | Ch. 2 | Python 3.11–3.15 | Avoid Uncontrolled External Side Effects at Module Import Time | Behavioral tests + review |
| [PY-MOD-002](./handbook/rules/PY-MOD-002.md) | Mandatory | Ch. 2 | Python 3.11–3.15 | Forbid Wildcard Imports in Production Code and Declare Explicit `__all__` Exports | ruff `F403` (configured) + behavioral tests + review |
| [PY-MOD-003](./handbook/rules/PY-MOD-003.md) | Recommended | Ch. 2 | Python 3.11–3.15 | Break Import Cycles by Extracting Shared Modules or Inverting Dependencies | Behavioral tests + review |
| [PY-NAM-001](./handbook/rules/PY-NAM-001.md) | Recommended | Ch. 1 | Python 3.11–3.15 | Include Explicit Units and Use Keyword-Only Arguments for Multi-Option Public APIs | Behavioral tests + review |
| [PY-NAM-002](./handbook/rules/PY-NAM-002.md) | Reference | Ch. 1 | Python 3.11–3.15 | Name Booleans with is/has/can and Collections in the Plural | Behavioral tests + review |
| [PY-NET-001](./handbook/rules/PY-NET-001.md) | Mandatory | Ch. 15 | Python 3.11–3.15 | Enforce Per-Call Timeouts and Monotonic Total Budgets; Never Blindly Retry Non-Idempotent Writes on Unknown Outcome | Behavioral tests + review |
| [PY-NET-002](./handbook/rules/PY-NET-002.md) | Recommended | Ch. 15 | Python 3.11–3.15 | Reuse HTTP Sessions and Connection Pools with Explicit Limits | Behavioral tests + review |
| [PY-NUM-001](./handbook/rules/PY-NUM-001.md) | Mandatory | Ch. 12 | Python 3.11–3.15 | Use `Decimal` or Integer Minor Units with Explicit Contract Rounding for Money and Tax Calculations | Behavioral tests + review |
| [PY-OBJ-001](./handbook/rules/PY-OBJ-001.md) | Mandatory | Ch. 3 | Python 3.11–3.15 | Ensure Explicit Isolation Boundaries When Copying Objects with Nested Mutable State | Behavioral tests + review |
| [PY-OBJ-002](./handbook/rules/PY-OBJ-002.md) | Mandatory | Ch. 3 | Python 3.11–3.15 | Use `is None` / `is not None` for None Checks and Avoid Truthiness Confusion with `0` or Empty Containers | ruff `E711` (configured) + behavioral tests + review |
| [PY-OBJ-003](./handbook/rules/PY-OBJ-003.md) | Recommended | Ch. 3 | Python 3.11–3.15 | Keep __eq__ and __hash__ Consistent; Be Careful Putting Mutable Objects in Sets | Behavioral tests + review |
| [PY-PER-001](./handbook/rules/PY-PER-001.md) | Recommended | Ch. 22 | Python 3.11–3.15 | Measure Before Optimizing: Profile the Hotspot, Change, Then Re-measure | Behavioral tests + review |
| [PY-PER-002](./handbook/rules/PY-PER-002.md) | Reference | Ch. 22 | Python 3.11–3.15 | Batch Round Trips: Bulk Writes, Prefetching, and Connection Reuse over Per-item Calls | Behavioral tests + review |
| [PY-PKG-001](./handbook/rules/PY-PKG-001.md) | Recommended | Ch. 18 | Python 3.11–3.15 | Lock Reproducible Environments for Apps; Avoid Arbitrary `requires-python` Caps or Hard-Pinned Deps in Public Libraries | Behavioral tests + review |
| [PY-PKG-002](./handbook/rules/PY-PKG-002.md) | Reference | Ch. 18 | Python 3.11–3.15 | Minimize Dependencies: Prefer the Standard Library; Optional Features Get Optional Dependencies | Behavioral tests + review |
| [PY-RES-001](./handbook/rules/PY-RES-001.md) | Mandatory | Ch. 10 | Python 3.11–3.15 | Enforce Clear Resource Ownership: Deterministically Release Owned Resources Without Closing Borrowed Handles | Behavioral tests + review |
| [PY-SEC-001](./handbook/rules/PY-SEC-001.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Fail Fast on Startup Config Validation Without Leaking Raw Values in Errors, Logs, or Default Tracebacks | Behavioral tests + review |
| [PY-SEC-002](./handbook/rules/PY-SEC-002.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Use Parameterized SQL Queries; Never Interpolate External Input into SQL Text | Behavioral tests + review |
| [PY-SEC-003](./handbook/rules/PY-SEC-003.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Invoke Subprocesses with Argument Lists and No Shell; Never Build Command Strings from Input | Behavioral tests + review |
| [PY-SEC-004](./handbook/rules/PY-SEC-004.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Never Deserialize Untrusted Data with pickle or Unsafe YAML Loaders | Behavioral tests + review |
| [PY-SEC-005](./handbook/rules/PY-SEC-005.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Normalize External Paths and Verify They Stay Under the Allowed Root | Behavioral tests + review |
| [PY-SEC-006](./handbook/rules/PY-SEC-006.md) | Mandatory | Ch. 20 | Python 3.11–3.15 | Hash Passwords with Dedicated KDFs, Generate Tokens with secrets, Compare in Constant Time | Behavioral tests + review |
| [PY-TIM-001](./handbook/rules/PY-TIM-001.md) | Mandatory | Ch. 12 | Python 3.11–3.15 | Use Timezone-Aware UTC `datetime` for Persisted/Cross-System Timestamps and Monotonic Clocks for Timeouts | ruff `DTZ005` (configured) + behavioral tests + review |
| [PY-TIM-002](./handbook/rules/PY-TIM-002.md) | Reference | Ch. 12 | Python 3.11–3.15 | Convert Time Zones Only at System Boundaries; Store and Compute in UTC Internally | Behavioral tests + review |
| [PY-TST-001](./handbook/rules/PY-TST-001.md) | Mandatory | Ch. 19 | Python 3.11–3.15 | Require Verified Test Execution Evidence and Config Integrity in Quality Gates; Never Treat Collect-Only as Passing | Behavioral tests + review |
| [PY-TST-002](./handbook/rules/PY-TST-002.md) | Recommended | Ch. 19 | Python 3.11–3.15 | Tests Must Be Independent: No Shared Mutable State, Order, or Environment Dependence | Behavioral tests + review |
| [PY-TST-003](./handbook/rules/PY-TST-003.md) | Recommended | Ch. 19 | Python 3.11–3.15 | Cover Boundaries and Error Paths with Parametrized Cases: Empty, Zero, Extremes, Invalid Input | Behavioral tests + review |
| [PY-TST-004](./handbook/rules/PY-TST-004.md) | Reference | Ch. 19 | Python 3.11–3.15 | Mock Only External Boundaries; Verify Core Logic with Real Objects | Behavioral tests + review |
| [PY-TYP-001](./handbook/rules/PY-TYP-001.md) | Mandatory | Ch. 7 | Python 3.11–3.15 | Calls with Statically Known Types Must Satisfy Declared Parameter Contracts | mypy `arg-type` (configured) + behavioral tests + review |
| [PY-TYP-002](./handbook/rules/PY-TYP-002.md) | Recommended | Ch. 7 | Python 3.11–3.15 | Annotate Unknown External Payloads as `object` and Narrow Explicitly Instead of Spreading `Any` | Behavioral tests + review |
| [PY-TYP-003](./handbook/rules/PY-TYP-003.md) | Reference | Ch. 7 | Python 3.11–3.15 | Encode Value Domains and Identifier Types with Literal, Final, and NewType | Behavioral tests + review |
| [PY-VAL-001](./handbook/rules/PY-VAL-001.md) | Mandatory | Ch. 8 | Python 3.11–3.15 | Validate External Inputs Against Explicit Contracts Before Business Logic | Behavioral tests + review |
| [PY-VAL-002](./handbook/rules/PY-VAL-002.md) | Recommended | Ch. 8 | Python 3.11–3.15 | Aggregate Validation Errors for Batch Input; Fail Fast for Single Commands | Behavioral tests + review |
| [PY-WEB-001](./handbook/rules/PY-WEB-001.md) | Recommended | Ch. 21 | Python 3.11–3.15 | Separate Web API Schemas and Distinguish HTTP `If-Match` Precondition Failures (`412`) from Business Conflicts (`409`) | Behavioral tests + review |
| [PY-WEB-002](./handbook/rules/PY-WEB-002.md) | Recommended | Ch. 21 | Python 3.11–3.15 | List Endpoints Must Paginate with Caps; Prefer Cursor Pagination over Deep Offsets | Behavioral tests + review |
| [PY-WEB-003](./handbook/rules/PY-WEB-003.md) | Recommended | Ch. 21 | Python 3.11–3.15 | Error Responses Must Be Structured Without Leaking Internals; Separate Status Codes from Error Codes | Behavioral tests + review |
| [PY-WEB-004](./handbook/rules/PY-WEB-004.md) | Reference | Ch. 21 | Python 3.11–3.15 | Evolve APIs Compatibly: Add Fields, Do Not Remove; Breaking Changes Need a New Version | Behavioral tests + review |
<!-- /derived -->

---

## Python Version Policy & Verified Scope

Verified as of `2026-12-26` (see [handbook/version-policy.md](./handbook/version-policy.md) for official CPython lifecycle dates and engineering decisions):

| Dimension | Policy & Verified Status |
| --- | --- |
| Minimum generic source floor | `Python 3.11` (static targets `py311` / `3.11`) |
| Lingxiao baseline positioning (engineering decision; CPython has no official LTS) | `3.11` min legacy maintenance; `3.12`, `3.13` legacy maintenance; `3.14` primary production baseline; `3.15` latest formal capabilities; `3.16` development watch |
| Verified Interpreters | `CPython 3.11.18`, `CPython 3.12.16`, `CPython 3.13.18`, `CPython 3.14.11`, `CPython 3.14.11t`, `CPython 3.15.3` (Windows, all `final`, `t` denotes the free-threaded build with the GIL disabled) |
| Not Verified in Current Matrix | `Python 3.16` development builds are not tested. Check CI for each additional OS at the same commit. |

---

## Environment Setup (Isolated & Cross-Platform)

This repository is a non-publishing verification project (`[tool.uv] package = false` in `pyproject.toml`). Development dependencies are pinned in `[dependency-groups] dev` and locked in `uv.lock`. **Do not install dependencies into a shared system Python interpreter.** The static docs site (`site/`) keeps its Node.js dependencies isolated in `site/package.json` and `site/package-lock.json`.

### Core Tool Baseline

| Tool | Pinned / Minimum Version | Purpose |
| --- | --- | --- |
| `uv` | `>=0.13.15` | Includes managed CPython `3.11.18`, `3.14.11`, and `3.15.3` builds (older releases such as `0.12.14` only list `3.15.0rc2`) |
| `ruff` | `0.17.7` | Linter (`E4`, `E7`, `E9`, `F`, `I`, `B006`, `B023`, `B904`, `DTZ005`) and Ruff Formatter (`line-length = 88`) |
| `mypy` | `2.4.1` | Static type checking (`python_version = "3.11"`, `strict = true`, `show_error_codes = true`, `warn_unreachable = true`) |
| `pytest` | `9.2.0` | Behavioral and tooling regression tests |

### Sync an Isolated Virtual Environment

Run from the repository root (optionally set `UV_PROJECT_ENVIRONMENT` per Python version, e.g., `target/venvs/py-3.14.11`):

```bash
# 1. Outer uv responsibility: verify uv.lock matches pyproject.toml
uv lock --check --python 3.14.11

# 2. Outer uv responsibility: sync the locked isolated virtual environment
uv sync --locked --python 3.14.11
```

> **Do not accidentally invoke system Python after `uv sync`**: always execute commands with the synced virtual environment's Python (`<venv>/bin/python` on Linux/macOS, `<venv>\Scripts\python.exe` on Windows PowerShell, or `uv run --locked --no-sync python -m ...`).

---

## Running Checks & Examples

Run all commands from the **repository root**, separating **read-only verification** from **artifact regeneration**.

### 1. Unified Read-Only Verification

```bash
# Run full read-only verification inside the target virtual environment
<venv-python> -m tools.verify

# Assert an exact final CPython version during multi-version verification (e.g., 3.14.11)
<venv-python> -m tools.verify --expected-python 3.14.11
```

**Entrypoint Responsibilities, Step Order & Read-Only Boundaries** (see [CONTRIBUTING.md](./CONTRIBUTING.md) for detailed allowlist and maintenance internals):

- **Outer `uv` vs Inner Python Verification**: Outer `uv lock --check` and `uv sync --locked` verify lockfile and dependency reproducibility; inner wrapper entrypoints (`tools.verify`, `tools.check_diagnostics`) remain strictly read-only with respect to repository files—never modifying `uv.lock`, installing packages, autofixing source code, or rewriting generated files.
- **`tools.verify` Execution Order & Unified Pre-Flight Scope**:
  1. Steps 1–3 run pure-Python read-only checks in order: `interpreter-check`, `text-hygiene-and-links` (covering all 24 chapters, formal rules, root docs, and `configs/`/`ai/`/`skills/`/`integrations/`/`site/README.md` offline), and `generate-check` (read-only derived artifact and Skill reference drift check);
  2. Before starting any tool or test subprocess, a unified pre-flight gate validates Ruff, mypy, and pytest configs, Ruff config hierarchy, and external tool override variables. Any violation blocks all of steps 4–8 (`ruff-check`, `ruff-format-check`, `mypy-check`, `fixture-diagnostics`, `pytest`) before any subprocess can overwrite formal files;
  3. Step 9 (`replenishment-cli-and-docs`) runs the live replenishment CLI and verifies bilingual structured documentation contracts plus canonical `LICENSE` integrity.
- **Standalone `tools.check_diagnostics` Scope**: Independently validates Ruff and mypy configs, Ruff config hierarchy, Ruff/mypy override environment variables (`RUFF_OUTPUT_FILE`, `RUFF_OUTPUT_FORMAT`, `RUFF_CACHE_DIR`, `MYPY_CACHE_DIR`), and exact full-`fixtures/` diagnostics. It does **not** assume full pytest config auditing responsibility (handled by `tools.verify` / `run_audited_pytest`).
- **Three-Layer Environment Variable Handling**:
  1. **Pre-flight rejection with redacted logs**: Wrapper entrypoints reject forbidden override variables and unsafe `PYTEST_ADDOPTS` / `extra_pytest_args`, keeping only variable names, trusted option names, and rejection reasons without echoing paths, leaf filenames, or untrusted option values, and printing safely across both UTF-8 and Windows default code pages;
  2. **Default subprocess stripping**: `tools._common.run_utf8_subprocess` and `build_utf8_python_env` strip all six tool-override variables (`RUFF_OUTPUT_FILE`, `RUFF_OUTPUT_FORMAT`, `RUFF_CACHE_DIR`, `MYPY_CACHE_DIR`, `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`) by default across child and grandchild subprocesses;
  3. **Explicit forwarding of validated safe options**: `run_audited_pytest` forwards `PYTEST_ADDOPTS` only after it passes the read-only display allowlist.
- **Direct Native Commands**: The individual native `ruff` / `mypy` / `pytest` commands below assume a clean root `pyproject.toml` and no writable external overrides; use `tools.verify` or `tools.check_diagnostics` whenever pre-flight enforcement and temporary cache isolation are required.

### 2. Individual Read-Only Checks

```bash
<venv-python> -m tools.generate --check
<venv-python> -m ruff check --no-fix --no-fix-only --config pyproject.toml examples tools tests integrations
<venv-python> -m ruff format --check --config pyproject.toml examples tools tests fixtures integrations
<venv-python> -m mypy --config-file pyproject.toml examples tools tests
<venv-python> -m tools.check_diagnostics
<venv-python> -m pytest
```

### 3. Regenerate Derived Files (Writes)

```bash
# After changing rules, referenced symbols or HANDBOOK_VERSION, refresh the dictionary, English reference, Skill and marked README fields
<venv-python> -m tools.generate
```

### 4. Local Static Docs Site Build (Isolated Node.js Dependencies)

```bash
npm --prefix site ci
npm --prefix site run docs:build
<venv-python> -m tools.check_site
```

### 5. Run the Replenishment Importer CLI

```bash
<venv-python> -m examples.replenishment examples/data/mixed.jsonl
```

#### Sample Input & Expected Output (`examples/data/mixed.jsonl`)

Each box holds `2` units across `5` UTF-8 JSON Lines records, producing `succeeded_count = 2` and `failed_count = 3`:

| Line | Raw Input | Status | Expected Output / Stable Error Code |
| --- | --- | --- | --- |
| `1` | `{"sku":"A001","boxes":3}` | `ok` | `A001`, `6` units |
| `2` | `{"sku":"B002","boxes":true}` | `error` | `invalid_boxes` |
| `3` | `{"sku":"C003","boxes":2}` | `ok` | `C003`, `4` units |
| `4` | `{"sku":"D004","boxes":"3"}` | `error` | `invalid_boxes` |
| `5` | `{"sku":"E005","boxes":0}` | `error` | `invalid_boxes` |

CLI stdout emits standard ASCII-safe JSON (`ensure_ascii=True`, `allow_nan=False`), parsing losslessly across UTF-8 and Windows default encodings. The sample caps single-line `boxes` at `1_000_000` (a sample-specific bound, not a general Python rule).

#### CLI Exit-Code Contract

| Exit Code | Meaning |
| --- | --- |
| `0` | All records valid (including empty files or blank-lines-only input) |
| `2` | CLI argument (usage) error |
| `1` | Missing/unreadable file, or UTF-8 decoding failure |
| `3` | Import completed, but one or more records failed validation |

---

## Diagnostic Fixtures & Coverage Boundaries

- **Single Source of Truth**: `tools.check_diagnostics` derives business diagnostic expectations directly from `handbook/rules/*.md` and scans all of `fixtures/` with Ruff and mypy so unregistered violations never slip through.
- **Static violation fixtures (`fixtures/violations/`)**:
  - `mutable_default.py` → Ruff `B006` (`PY-FUN-001`)
  - `none_comparison.py` → Ruff `E711` (`PY-OBJ-002`)
  - `bare_except.py` → Ruff `E722` (`PY-EXC-002`)
  - `late_binding.py` → Ruff `B023` (`PY-FUN-002`)
  - `exception_chain.py` → Ruff `B904` (`PY-EXC-001`) at two distinct locations
  - `naive_time.py` → Ruff `DTZ005` (`PY-TIM-001`)
  - `star_import.py` → Ruff `F403` (`PY-MOD-002`)
  - `wrong_argument.py` → mypy `arg-type` (`PY-TYP-001`; default mypy check)
  - `untyped_function.py` → mypy `no-untyped-def` (standalone configuration probe `CONFIG-MYPY-STRICT` verifying `disallow_untyped_defs`, distinct from handbook rules and not sole proof of every flag under `strict = true`).
- **Runtime semantic counterexamples (`fixtures/counterexamples/`)**: `runtime_validation_gaps.py`, `stage2_rule_gaps.py`, and `stage3_patterns.py` produce zero diagnostics under baseline root Ruff and strict mypy, while `pytest` proves their runtime flaws (JSON `Any` escape, `isinstance(True, int)`, `items or []`, shallow nested copy pollution, iterator exhaustion, secret leaks via exception chains, swallowed `CancelledError`, SQLite `PRAGMA foreign_keys` no-op inside active transactions, unlocked counter overselling, blind non-idempotent retries, Web `412`/`409` conflation, and unvalidated LLM candidate writes).
- Eight rules have partial static coverage. The other 63 rely on behavioral tests and review. See the rule index for the precise boundaries. The [downstream template](./configs/new-project.pyproject.toml) adds checks such as `B008`, `S301` and `S602`.

---

## Verification Limits and Release Approvals

- Local results cover Windows. Check [workflow runs](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml) for the same revision on macOS and Ubuntu.
- You can build the [documentation site](./site/README.md) locally. The [Pages workflow](./.github/workflows/pages.yml) runs only on manual dispatch. Use the URL from a verified deployment.
- The [separate integration suite](./integrations/README.md) exercises FastAPI, Pydantic, Django, SQLAlchemy, MySQL and PostgreSQL. Run it independently of the root verification command.
- Version selection, tagging, publication and deployment each require separate approval. Check [GitHub Releases](https://github.com/zhanglx-kiko/modern-python-guidelines/releases) for publication status and dates.

---

## Contributing & License

- See [CONTRIBUTING.md](./CONTRIBUTING.md) and [AGENTS.md](./AGENTS.md) for chapter maintenance, rule authoring, artifact regeneration, and verification workflows.
- The **Apache License 2.0** applies. See [LICENSE](./LICENSE) for the full license text.
