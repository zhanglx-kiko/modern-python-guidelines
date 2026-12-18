# Architecture, Packaging, Testing, Security, Web API, Memory & AI (Ch. 17-24)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 17–24
- **Rules in Slice**: 8
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- |
| `PY-ARC-001` | Recommended (`【推荐】`) | Ch. 17 | `Python 3.11–3.15` | `manual` | Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests. |
| `PY-PKG-001` | Recommended (`【推荐】`) | Ch. 18 | `Python 3.11–3.15` | `manual` | Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies. |
| `PY-TST-001` | Mandatory (`【强制】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files. |
| `PY-SEC-001` | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values. |
| `PY-WEB-001` | Recommended (`【推荐】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts. |
| `PY-MEM-001` | Reference (`【参考】`) | Ch. 22 | `Python 3.11–3.15` | `manual` | Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements. |
| `PY-LLM-001` | Mandatory (`【强制】`) | Ch. 23 | `Python 3.11–3.15` | `manual` | Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and require human confirmation before high-risk side effects. |
| `PY-AGT-001` | Reference (`【参考】`) | Ch. 24 | `Python 3.11–3.15` | `manual` | Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately. |

## Detailed Guardrails

### PY-ARC-001: 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖

- **English Title**: Decouple Core Business Logic from CLI/Web Adapters and Infrastructure via Structured Return Values or `Protocol`
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第17章 项目结构与模块边界
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有兼具核心业务规则与 CLI / Web / 批处理入口的工程项目。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static tools cannot evaluate whether domain boundaries stay cleanly decoupled from CLI/Web adapters.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/replenishment/importer.py#import_replenishment_lines` — Pure domain importer consumes an iterable of lines and returns a typed `ImportReport` with zero `print`/`sys.exit` coupling.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#monolithic_import_prints_directly` — Couples domain parsing directly to terminal-formatted output lines, obstructing reuse by APIs or structured callers.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`

### PY-PKG-001: 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖

- **English Title**: Lock Reproducible Environments for Apps; Avoid Arbitrary `requires-python` Caps or Hard-Pinned Deps in Public Libraries
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第18章 环境、包管理与构建发布
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有应用服务、验证工程与对外发布公共库/SDK 的 `pyproject.toml` 与依赖锁定治理。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- `uv lock --check` verifies lockfile parity but does not judge whether a public library imposes arbitrary `requires-python` caps or overly tight runtime pins.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#audit_library_pyproject_metadata` — Audits library `pyproject.toml` via stdlib `tomllib` for floor-only `requires-python`, non-pinned runtime deps, and SPDX license.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#accept_arbitrary_library_upper_cap` — Blindly approves arbitrary upper caps such as `<3.15` in public library metadata, blocking downstream upgrades.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_stage3_security_web_data_ai.py#test_metadata_and_report_recognize_only_supported_evidence`

### PY-TST-001: 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过

- **English Title**: Require Verified Test Execution Evidence and Config Integrity in Quality Gates; Never Treat Collect-Only as Passing
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第19章 测试与工程质量门禁
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有工程测试验收入口、CI 质量门禁脚本与缺陷回归验证流程。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Vanilla `pytest` exits `0` on `--collect-only` or when `python_functions` silently hides a failing test; structured execution auditing and negative gate regressions are required.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#verify_test_gate_evidence` — Validates structured test execution evidence, rejecting zero execution (`--collect-only`), unexpected skips, deselections, and count mismatches.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#audit_exit_code_only_false_green` — Relies solely on exit code `0`, producing a false green when `executed_count == 0` under `--collect-only`.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_verification_guards.py#test_pytest_audit_rejects_collect_only_and_env_addopts`

### PY-SEC-001: 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值

- **English Title**: Fail Fast on Startup Config Validation Without Leaking Raw Values in Errors, Logs, or Default Tracebacks
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有读取环境变量、密钥配置与输出启动/拒绝日志的安全边界代码。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy detects secret values echoed through chained tracebacks (`from exc`), error messages, or logs.
- `from None` suppresses default traceback formatting without erasing `__context__`, and `field(repr=False)` controls dataclass `repr` only; external boundaries must never serialize exception internals or frame locals.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/security_and_web.py#load_service_config` — Validates HTTPS base URL, required token, and finite timeout bounds upfront, raising `ConfigValidationError(...) from None` with key name and safe reason only.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#load_service_config_leaking_cause` — Chains `from exc` on `float(raw_timeout)` failure; while `str(err)` hides the value, standard `traceback.format_exception` still exposes the raw configuration input.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_sec_001_a2_config_redaction_and_from_none_boundary`

### PY-WEB-001: Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）

- **English Title**: Separate Web API Schemas and Distinguish HTTP `If-Match` Precondition Failures (`412`) from Business Conflicts (`409`)
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第21章 Web API 与框架实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下实现条件更新（ETag / `If-Match`）、业务乐观锁与幂等键冲突裁决的 HTTP/REST Web API。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy verifies RFC 9110 `412` vs `409` semantics or whether response DTOs omit private ORM fields.
- Repository tests verify HTTP decision logic with stdlib models only and do not run FastAPI/Django integration suites.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/security_and_web.py#evaluate_order_update_request` — Distinguishes failed `If-Match` (`412`, 0 writes), already-succeeded replay (`200`, 0 writes), idempotency-key mismatch (`409`), and body version conflict (`409`).
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#evaluate_if_match_returns_409_bug` — Maps a false HTTP `If-Match` precondition to `409 Conflict` and ignores the RFC 9110 already-succeeded exception.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409`
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_web_001_strong_lists_and_zero_write_decisions`

### PY-MEM-001: 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期

- **English Title**: Distinguish Streaming Reads from Unbounded Result Accumulation and Manage Cache Eviction Lifecycles Explicitly
- **Level**: Reference (`【参考】`) | **Chapter**: 第22章 数据工程、性能与内存
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下处理大文件、长数据流或高频进程内缓存的数据管道与服务端组件。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static tools cannot estimate peak memory across input volume, line size, and downstream accumulation or unbounded cache keys.
- Memory and throughput claims must come from reproducible `tracemalloc` / `cProfile` measurements rather than fabricated figures.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/data_and_ai.py#stream_replenishment_bounded` — Streams lines with fixed `batch_size` flushing and error callbacks so in-pipeline buffered records stay bounded by `O(batch_size)`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#accumulate_all_lines_in_memory` — Contrast pattern: reads line-by-line yet retains every record and error in memory (`O(N)`), suitable for small CLI summaries but unsuitable for unbounded streams.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle`

### PY-LLM-001: 模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认

- **English Title**: Validate LLM Outputs Deterministically as Untrusted Input with Count Conservation and Human Approval for High-Risk Actions
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第23章 AI 应用工程实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有消费大语言模型结构化输出或执行 AI 工具调用（Tool Calling）的业务应用。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and require human confirmation before high-risk side effects.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy verifies authoritative domain lookups, candidate count conservation, or human-in-the-loop gates for high-risk tool calls.
- Passing structural schema validation does NOT prove a SKU exists, caller authorization holds, or persistence is safe.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/data_and_ai.py#process_ai_extraction_candidates` — Reuses strict JSON parsing, enforces candidate count conservation under explicit blank policy, checks an authoritative SKU allowlist, and flags high-risk writes for human confirmation.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#process_ai_candidates_drops_blanks_bug` — Drops blank candidates silently when `parse_replenishment_line` returns `None`, violating count conservation and skipping SKU catalog checks.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate`

### PY-AGT-001: AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界

- **English Title**: Verify Target Python Version and Workspace State Before Edits; Report Tested Evidence Separately from Unverified Scope
- **Level**: Reference (`【参考】`) | **Chapter**: 第24章 AI Coding Agent 协同规约
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 研发仓库中所有参与编码、重构、文档更新与验收报告的 AI Coding Agent 协同工作流。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Whether an AI coding agent respected authorization boundaries and reported honest verification evidence requires independent reproduction and human review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#build_verification_evidence_summary` — Deterministically computes unverified minor versions from executed commands and exact final versions while rejecting pre-release tags.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#agent_infers_untested_minors_bug` — Falsely infers untested intermediate minors (3.12, 3.13) as verified solely because 3.11 and 3.14 passed.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_stage3_security_web_data_ai.py#test_metadata_and_report_recognize_only_supported_evidence`
