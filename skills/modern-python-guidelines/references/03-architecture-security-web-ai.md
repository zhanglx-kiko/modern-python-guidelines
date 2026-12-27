# Architecture, Packaging, Testing, Security, Web API, Memory & AI (Ch. 17-24)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Handbook version** `1.0.0`
- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 17–24
- **Rules in Slice**: 26
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Priority | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- | --- |
| `PY-ARC-001` | P2 | Recommended (`【推荐】`) | Ch. 17 | `Python 3.11–3.15` | `manual` | Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests. |
| `PY-CLI-001` | P2 | Recommended (`【推荐】`) | Ch. 17 | `Python 3.11–3.15` | `manual` | Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure. |
| `PY-CLI-002` | P3 | Reference (`【参考】`) | Ch. 17 | `Python 3.11–3.15` | `manual` | Use argparse types/choices and early validation; error messages show the offending value class and how to fix. |
| `PY-PKG-001` | P2 | Recommended (`【推荐】`) | Ch. 18 | `Python 3.11–3.15` | `manual` | Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies. |
| `PY-PKG-002` | P3 | Reference (`【参考】`) | Ch. 18 | `Python 3.11–3.15` | `manual` | Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors. |
| `PY-TST-001` | P1 | Mandatory (`【强制】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files. |
| `PY-TST-002` | P2 | Recommended (`【推荐】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset. |
| `PY-TST-003` | P2 | Recommended (`【推荐】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations. |
| `PY-TST-004` | P3 | Reference (`【参考】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators. |
| `PY-SEC-001` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values. |
| `PY-SEC-002` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Bind every external value as a query parameter; table/column identifiers come from a fixed allowlist, never from input. |
| `PY-SEC-003` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string. |
| `PY-SEC-004` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation. |
| `PY-SEC-005` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Resolve the joined path and require it to be relative to the allowed root before reading or writing. |
| `PY-SEC-006` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison. |
| `PY-WEB-001` | P2 | Recommended (`【推荐】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts. |
| `PY-WEB-002` | P2 | Recommended (`【推荐】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable. |
| `PY-WEB-003` | P2 | Recommended (`【推荐】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id. |
| `PY-WEB-004` | P3 | Reference (`【参考】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window. |
| `PY-MEM-001` | P3 | Reference (`【参考】`) | Ch. 22 | `Python 3.11–3.15` | `manual` | Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements. |
| `PY-PER-001` | P2 | Recommended (`【推荐】`) | Ch. 22 | `Python 3.11–3.15` | `manual` | Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change. |
| `PY-PER-002` | P3 | Reference (`【参考】`) | Ch. 22 | `Python 3.11–3.15` | `manual` | Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale. |
| `PY-LLM-001` | P1 | Mandatory (`【强制】`) | Ch. 23 | `Python 3.11–3.15` | `manual` | Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing. |
| `PY-LLM-002` | P2 | Recommended (`【推荐】`) | Ch. 23 | `Python 3.11–3.15` | `manual` | Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters. |
| `PY-AGT-001` | P3 | Reference (`【参考】`) | Ch. 24 | `Python 3.11–3.15` | `manual` | Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately. |
| `PY-AGT-002` | P3 | Reference (`【参考】`) | Ch. 24 | `Python 3.11–3.15` | `manual` | Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification. |

## Detailed Guardrails

### PY-ARC-001: 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖

- **English Title**: Decouple Core Business Logic from CLI/Web Adapters and Infrastructure via Structured Return Values or `Protocol`
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第17章 项目结构与模块边界
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有兼具核心业务规则与 CLI / Web / 批处理入口的工程项目。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests.


**正式条款** (`handbook/rules/PY-ARC-001.md`)

**【推荐】** 核心业务校验与计算逻辑应与命令行解析（`argparse` / `sys.exit` / `stdout`）、Web 请求/响应对象及具体数据库或 HTTP 驱动解耦：核心函数接收强类型参数或抽象协议（`Protocol`）并返回结构化领域结果，由外层薄适配层负责参数解析、序列化输出与退出码/状态码映射。

**适用边界与例外**

1. **一次性短小运维脚本**：几十行仅供本地一次运行且无复用预期的临时脚本，不必强行拆分多个模块。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static tools cannot evaluate whether domain boundaries stay cleanly decoupled from CLI/Web adapters.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/replenishment/importer.py#import_replenishment_lines` — Pure domain importer consumes an iterable of lines and returns a typed `ImportReport` with zero `print`/`sys.exit` coupling.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#monolithic_import_prints_directly` — Couples domain parsing directly to terminal-formatted output lines, obstructing reuse by APIs or structured callers.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`

### PY-CLI-001: CLI 应分离 stdout 与 stderr 并用退出码表达结果类别

- **English Title**: CLIs Must Separate stdout from stderr and Encode Outcome Classes in Exit Codes
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第17章 项目结构与模块边界
- **Scope**: `Python 3.11–3.15` | **Applicability**: 会被脚本和管道消费的命令行工具；纯交互工具可放宽，但错误走 stderr 仍是好习惯。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Machine-readable output to stdout, diagnostics to stderr; 0 success, non-zero classes for usage vs runtime failure.


**正式条款** (`handbook/rules/PY-CLI-001.md`)

**【推荐】** CLI 应分离 stdout 与 stderr 并用退出码表达结果类别。

1. 正常结果（尤其机器可读输出）写 stdout，进度、警告、错误写 stderr，保证管道消费不被污染。
2. 退出码分工与第 17 章统一表一致：0 成功、2 用法/参数错误、1 运行失败、3 批处理部分记录失败，并在 `--help` 或文档写明。没有部分成功语义的工具可只用 0/1/2，但部分失败不得占用 2。
3. 批处理部分失败时逐项报告到 stderr，最终退出码反映是否全成功，不因单项失败丢弃已完成结果（除非契约要求全有全无）。

**适用边界与例外**

1. 纯交互工具可全走终端，但仍建议错误走 stderr。
2. 被守护进程托管的程序日志走日志系统，退出码语义不变。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell result lines from progress lines, nor whether exit-code semantics are documented.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#cli_exit_code` — cli_exit_code splits outcomes into 0 success, 1 runtime failure, 2 usage error, so callers know what to do next.
- Compliant: `examples/patterns/extended_rules.py#emit_batch_results` — Results to stdout, per-item failures to stderr.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#cli_exit_code_unsafe` — cli_exit_code_unsafe always returns 0, so scripts believe everything succeeded and failures vanish.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#emit_batch_results_unsafe` — Counterexample for PY-CLI-001: failures mixed into stdout, exit 0.
- Test: `tests/test_extended_rules.py#test_py_cli_001_exit_code_classes`

### PY-CLI-002: CLI 参数应在入口快速校验并给出可行动的用法提示

- **English Title**: Validate CLI Arguments Early with Actionable Usage Hints
- **Level**: Reference (`【参考】`) | **Chapter**: 第17章 项目结构与模块边界
- **Scope**: `Python 3.11–3.15` | **Applicability**: 命令行入口的参数校验，配置文件驱动的工具把同一原则放在配置加载期；内部脚本可简化提示但校验不能省。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Use argparse types/choices and early validation; error messages show the offending value class and how to fix.


**正式条款** (`handbook/rules/PY-CLI-002.md`)

**【参考】** CLI 参数应在入口快速校验并给出可行动的用法提示。

1. 参数类型、取值范围、互斥关系在入口用 argparse 的 `type`/`choices`/分组声明，非法输入在做任何副作用前失败。
2. 错误提示包含错在哪、期望什么、示例用法；不把堆栈甩给终端用户。
3. 危险操作（删除、覆盖、批量修改）提供 `--dry-run` 预览与显式确认开关，默认不静默执行。

**适用边界与例外**

1. 内部脚本可简化提示，但仍须在副作用前校验关键参数。
2. 配置文件驱动的工具把校验放在配置加载期，原则相同。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot judge whether an error message is actionable for users or whether a dangerous operation needs confirmation.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#parse_positive_int` — parse_positive_int plugs into argparse as a type callable, rejecting zero and negatives at entry with a clear expectation.
- Compliant: `examples/patterns/extended_rules.py#build_cli_parser` — Entry-point validation declared, not hand-rolled.
- Compliant: `examples/patterns/extended_rules.py#plan_dangerous_action` — Preview by default; execute only on explicit confirm.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#parse_positive_int_unsafe` — parse_positive_int_unsafe only calls int(), letting 0 and negatives through to fail later inside the logic.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#plan_dangerous_action_unsafe` — Counterexample for PY-CLI-002: overwrites without asking anyone.
- Test: `tests/test_extended_rules.py#test_py_cli_002_argument_validation`

### PY-PKG-001: 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖

- **English Title**: Lock Reproducible Environments for Apps; Avoid Arbitrary `requires-python` Caps or Hard-Pinned Deps in Public Libraries
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第18章 环境、包管理与构建发布
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有应用服务、验证工程与对外发布公共库/SDK 的 `pyproject.toml` 与依赖锁定治理。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies.


**正式条款** (`handbook/rules/PY-PKG-001.md`)

**【推荐】** 必须按交付形态区分依赖管理策略，且一律在**隔离虚拟环境**中安装依赖（禁止向系统公共 Python `site-packages` 安装项目包）：

1. **部署应用、服务端与开发/验证仓库**：使用锁文件（如 `uv.lock` 或 `pylock.toml`）锁定全部传递依赖与校验摘要，并通过 `[dependency-groups]` 锁定开发检查工具版本；
2. **对外发布的公共库 / SDK**：在 `[project]` 中声明最低兼容下限（如 `requires-python = ">=3.11"`）与 SPDX 许可证表达式，**不应**仅凭当前测试矩阵上限添加人为 `requires-python` 上限（如 `<3.15`），也不应在 `[project]` 的 `dependencies` 数组 中用 `==` 硬锁死消费者运行依赖（除非上游存在已证实的破坏性不兼容）。

**适用边界与例外**

1. **已证实存在二进制/ABI 硬不兼容的原生扩展包**：若 C/Rust 扩展库明确尚未支持新版本 CPython C-API，可临时限定已核实的兼容边界并在支持后及时解除。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- `uv lock --check` verifies lockfile parity but does not judge whether a public library imposes arbitrary `requires-python` caps or overly tight runtime pins.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#audit_library_pyproject_metadata` — Audits library `pyproject.toml` via stdlib `tomllib` for floor-only `requires-python`, non-pinned runtime deps, and SPDX license.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#accept_arbitrary_library_upper_cap` — Blindly approves arbitrary upper caps such as `<3.15` in public library metadata, blocking downstream upgrades.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_stage3_security_web_data_ai.py#test_metadata_and_report_recognize_only_supported_evidence`

### PY-PKG-002: 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖

- **English Title**: Minimize Dependencies: Prefer the Standard Library; Optional Features Get Optional Dependencies
- **Level**: Reference (`【参考】`) | **Chapter**: 第18章 环境、包管理与构建发布
- **Scope**: `Python 3.11–3.15` | **Applicability**: 给项目加第三方依赖、或把重型小众功能做成可选依赖时；密码学、时区数据、HTTP 这类成熟库直接用不算违规。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors.


**正式条款** (`handbook/rules/PY-PKG-002.md`)

**【参考】** 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖。

1. 引入第三方依赖前先确认标准库确实不够；每个依赖都是供应链、升级与漏洞响应成本。
2. 重型或小众功能做成可选依赖（extras），未安装时给清晰错误与安装提示，不让核心功能被拖下水。
3. 依赖版本范围与锁文件策略见 PY-PKG-001；定期清理不再使用的依赖。

**适用边界与例外**

1. 成熟库明显优于自研（密码学、日期时区数据、HTTP）时直接用，不为最小化而造轮子。
2. 内部平台统一栈可放宽，但仍登记用途。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can list the dependency tree, but whether the stdlib suffices and a package is well maintained needs human judgment.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#optional_feature_hint` — optional_feature_hint gives an actionable install hint when an optional dependency is missing instead of a bare ImportError.
- Compliant: `examples/patterns/extended_rules.py#load_optional_feature` — Import an optional dependency or explain how to get it.
- Compliant: `examples/patterns/extended_rules.py#parse_config_with_stdlib` — Standard library first: JSON needs no third-party parser.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#optional_feature_hint_unsafe` — optional_feature_hint_unsafe returns just 'error' — users learn neither what is missing nor what to install.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#import_optional_unsafe` — Counterexample for PY-PKG-002: bare import, cryptic failure.
- Test: `tests/test_extended_rules.py#test_py_pkg_002_optional_dependency_hint`

### PY-TST-001: 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过

- **English Title**: Require Verified Test Execution Evidence and Config Integrity in Quality Gates; Never Treat Collect-Only as Passing
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第19章 测试与工程质量门禁
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有工程测试验收入口、CI 质量门禁脚本与缺陷回归验证流程。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files.


**正式条款** (`handbook/rules/PY-TST-001.md`)

**【强制】** 自动化质量门禁**严禁**仅凭工具进程退出码为 `0` 判定验证通过。测试与静态检查验收必须：

1. 核验真实测试执行计数（收集数、实际执行数、干净通过数、失败数、跳过数含 teardown 跳过、筛除数），拒绝 `--collect-only`、零执行、无理由跳过或静默筛选丢弃必跑用例；
2. 检查工具配置完整性与 stderr 异常（例如 mypy 拼错选项在 exit 0 时仅输出 stderr 告警，或局部覆盖静默削弱核心规则）；
3. 保证只读验收路径不会触发自动修复或向仓库正式文件写入报告产物。

**适用边界与例外**

1. **受控开发期局部快速自测**：开发者在本地编写单测过程中使用 `pytest -k foo` 加速迭代完全正常，但合并前与交付验收必须执行完整门禁并如实报告范围。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Vanilla `pytest` exits `0` on `--collect-only` or when `python_functions` silently hides a failing test; structured execution auditing and negative gate regressions are required.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#verify_test_gate_evidence` — Validates structured test execution evidence, rejecting zero execution (`--collect-only`), unexpected skips, deselections, and count mismatches.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#audit_exit_code_only_false_green` — Relies solely on exit code `0`, producing a false green when `executed_count == 0` under `--collect-only`.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_verification_guards.py#test_pytest_audit_rejects_collect_only_and_env_addopts`
- Test: `tests/test_stage3_security_web_data_ai.py#test_invalid_gate_counts_cannot_prove_success`

### PY-TST-002: 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境

- **English Title**: Tests Must Be Independent: No Shared Mutable State, Order, or Environment Dependence
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第19章 测试与工程质量门禁
- **Scope**: `Python 3.11–3.15` | **Applicability**: 所有自动化测试，尤其是会并行跑、会按标记筛选跑的套件；只读的昂贵资源会话级共享是例外。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Each test builds its own state via fixtures with function scope by default; shared setup must be immutable or reset.


**正式条款** (`handbook/rules/PY-TST-002.md`)

**【推荐】** 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境。

1. 每个测试自备数据与状态，禁止靠上一个测试留下的文件、数据库行、全局变量或执行顺序通过。
2. fixture 默认函数作用域；用更高作用域共享时，共享对象必须不可变或每次重置，并写明理由。
3. 时间、随机、网络、环境变量等外部因素在测试内注入或冻结，不读真实时钟与真实服务。

**适用边界与例外**

1. 只读的昂贵资源（如编译产物、静态数据集）可会话级共享，前提是测试不修改它。
2. 集成测试共享真实依赖时用独立命名空间（临时库、随机前缀）隔离。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot see tests passing state through files, DB rows, or globals — it only shows when order changes.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#fresh_cart` — fresh_cart returns a new list each call, so every test owns its state and cannot pollute others.
- Compliant: `examples/patterns/extended_rules.py#isolated_env` — Set an env var for one test and restore it after.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#shared_cart_unsafe` — shared_cart_unsafe returns a module-level shared list, so leftovers from one test leak into the next.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#set_env_unsafe` — Counterexample for PY-TST-002: env change leaks into later tests.
- Test: `tests/test_extended_rules.py#test_py_tst_002_independent_state`

### PY-TST-003: 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例

- **English Title**: Cover Boundaries and Error Paths with Parametrized Cases: Empty, Zero, Extremes, Invalid Input
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第19章 测试与工程质量门禁
- **Scope**: `Python 3.11–3.15` | **Applicability**: 纯函数和校验逻辑的测试；探索性原型可先只测主路径，合入主干前要把边界表补上。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Parametrize boundary tables including empty/zero/max/invalid cases with independently computed expectations.


**正式条款** (`handbook/rules/PY-TST-003.md`)

**【推荐】** 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例。

1. 纯函数与校验逻辑用参数化表覆盖：正常、空集合、零、负数、极值、非法类型/格式各至少一例，期望值独立写出不由被测代码生成。
2. 异常路径断言异常类型与关键信息，不断言整段易变文案；成功路径同时断言副作用（状态、文件、调用次数）。
3. 新增缺陷先补能复现的失败用例再修，修复后该用例转入回归集。

**适用边界与例外**

1. 探索性原型可先测主路径，但合入主干前补边界表。
2. 生成式/属性测试可替代手写极值表，但须固定种子保证可复现。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Coverage numbers cannot tell whether the chosen boundaries are the right ones or expected values were copied from the code under test.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#clamp_page_size` — clamp_page_size caps page size at 100 and rejects zero, negatives, bool, float and NaN, giving the parameter table ready-made boundary cases.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#clamp_page_size_unsafe` — clamp_page_size_unsafe caps only the top end, so 0 and negatives slip through while happy-path tests stay green.
- Test: `tests/test_extended_rules.py#test_py_tst_003_boundary_table`

### PY-TST-004: 替身只应替换外部边界，核心逻辑用真实对象验证

- **English Title**: Mock Only External Boundaries; Verify Core Logic with Real Objects
- **Level**: Reference (`【参考】`) | **Chapter**: 第19章 测试与工程质量门禁
- **Scope**: `Python 3.11–3.15` | **Applicability**: 给被测代码打替身的时候：网络、时钟、随机、第三方服务、慢 IO 是替身的地盘，核心逻辑不算。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Fake network/clock/filesystem boundaries; avoid mocking the unit under test or its internal collaborators.


**正式条款** (`handbook/rules/PY-TST-004.md`)

**【参考】** 替身只应替换外部边界，核心逻辑用真实对象验证。

1. 替身用于外部边界：网络、时钟、随机、第三方服务、慢 IO；被测核心逻辑与同层协作者用真实对象。
2. 优先手写 fake（有行为、可断言状态）而非层层 mock 调用链；断言结果与状态，不断言内部调用顺序（除非顺序即契约）。
3. 替身行为须与真实边界契约一致并有契约测试或定期真实环境验证，防止替身漂移掩盖真 bug。

**适用边界与例外**

1. 遗留代码无接缝时可先 mock 内部逐步解耦，目标仍是边界替身。
2. 故障注入（超时、断连）用替身模拟是正当用途。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether a mock replaces an external boundary or your own logic, nor whether a fake has drifted from the real service.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#FakeClock` — FakeClock is a hand-written clock fake you advance manually, while the expiry logic under test stays real.
- Compliant: `examples/patterns/extended_rules.py#is_expired` — is_expired is the real expiry logic under test with FakeClock injected, so both sides of the deadline are deterministic.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#CheckoutMockingInternalUnsafe` — CheckoutMockingInternalUnsafe mocks its own discount logic in the test, so assertions only echo the mock and real breakage stays invisible.
- Test: `tests/test_extended_rules.py#test_py_tst_004_fake_clock_boundary`

### PY-SEC-001: 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值

- **English Title**: Fail Fast on Startup Config Validation Without Leaking Raw Values in Errors, Logs, or Default Tracebacks
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有读取环境变量、密钥配置与输出启动/拒绝日志的安全边界代码。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values.


**正式条款** (`handbook/rules/PY-SEC-001.md`)

**【强制】** 应用与工具在启动阶段**必须**将配置一次性解析并校验为强类型不可变配置对象，缺失必需秘密配置时必须立即快速失败（**严禁**回退到硬编码默认口令或测试密钥）；同时在安全展示边界必须满足：

1. **报错仅保留配置键名与安全拒绝原因**：不得把原始环境变量值、令牌片段或错误输入原串拼进异常消息或对外日志；
2. **敏感解析失败使用 `from None` 阻断默认异常链回显**：例如 `float(raw)` / `int(raw)` 的内置 `ValueError` 会携带原始输入字符串，若直接 `from exc` 会通过完整异常链泄露输入内容；
3. **认清技术手段的精确边界**：`from None` 仅抑制标准回溯展示而不删除异常对象上的 `__context__`；`field(repr=False)` 仅控制 `repr(cfg)` 输出；外部响应、日志采集器与错误上报切勿直接序列化异常对象内部字段或自动抓取敏感局部帧变量。

**适用边界与例外**

1. **受控内部纯非敏感业务解析**：对已知不含秘密的公开业务数据文件（如补货单 JSONL 中的 SKU/箱数），仍应默认遵循 PY-EXC-001 使用 `from exc` 保留完整根因链，不要把所有内部排障异常都一刀切改成 `from None`。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy detects secret values echoed through chained tracebacks (`from exc`), error messages, or logs.
- `from None` suppresses default traceback formatting without erasing `__context__`, and `field(repr=False)` controls dataclass `repr` only; external boundaries must never serialize exception internals or frame locals.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/security_and_web.py#load_service_config` — Validates HTTPS base URL, required token, and finite timeout bounds upfront, raising `ConfigValidationError(...) from None` with key name and safe reason only.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#load_service_config_leaking_cause` — Chains `from exc` on `float(raw_timeout)` failure; while `str(err)` hides the value, standard `traceback.format_exception` still exposes the raw configuration input.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_sec_001_a2_config_redaction_and_from_none_boundary`

### PY-SEC-002: SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本

- **English Title**: Use Parameterized SQL Queries; Never Interpolate External Input into SQL Text
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: Python 3.11–3.15 下一切拼 SQL 的地方：原生驱动、ORM 的 text()、动态条件与 IN 列表都算，纯静态 DDL 除外。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Bind every external value as a query parameter; table/column identifiers come from a fixed allowlist, never from input.


**正式条款** (`handbook/rules/PY-SEC-002.md`)

**【强制】** SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本。

1. 所有来自请求、文件、环境或上游系统的**值**必须通过驱动的参数占位符绑定（如 sqlite3 的 `?`、psycopg 的 `%s`），禁止用 f-string、`%`、`+` 或 `format` 把值拼进 SQL 文本。
2. 表名、列名、排序方向等**标识符**不能参数化，必须来自代码内固定白名单映射，禁止直接使用外部输入作标识符。
3. 动态条件只允许拼接固定的 SQL 片段骨架（如 `WHERE a = ? AND b = ?` 的有无），每个值仍逐个绑定；`IN` 列表按元素个数生成等量占位符。

**适用边界与例外**

1. 完全静态、无任何外部值的 DDL/迁移语句可直接执行，但仍应与参数化查询在代码形态上区分。
2. ORM 的 `text()`/原生 SQL 同样受本条约束；ORM 表达式构造的查询视为参数化。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff/mypy cannot tell whether a value came from external input or a code constant, nor whether identifiers come from an allowlist mapping.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#find_user_name` — find_user_name binds user_id through a ? placeholder, so quotes in the input are compared as plain text.
- Compliant: `examples/patterns/extended_rules.py#sorted_users` — Sort by a whitelisted identifier; values stay bound.
- Compliant: `examples/patterns/extended_rules.py#search_users` — Dynamic condition: fixed skeleton, value still bound.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#find_user_name_unsafe` — find_user_name_unsafe interpolates user_id with an f-string, letting input like ' OR '1'='1 change the statement's meaning.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#sorted_users_unsafe` — Counterexample for PY-SEC-002: external input becomes an identifier.
- Test: `tests/test_extended_rules.py#test_py_sec_002_parameterized_query_blocks_injection`

### PY-SEC-003: 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串

- **English Title**: Invoke Subprocesses with Argument Lists and No Shell; Never Build Command Strings from Input
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 凡是调外部命令的地方：subprocess 起工具、转码、调系统命令都算，构建脚本里的静态命令也建议照此写。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Pass argv as a list with shell=False; validate executable and arguments, set timeouts, and never format input into a shell string.


**正式条款** (`handbook/rules/PY-SEC-003.md`)

**【强制】** 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串。

1. 调用子进程必须传**参数列表**且 `shell=False`（默认），禁止把外部输入格式化进命令字符串再交给 shell 解析。
2. 可执行文件路径应固定或来自白名单；以 `-` 开头的外部参数须用 `--` 分隔或校验，防止被当作选项注入。
3. 子进程必须设超时并明确捕获输出的方式；环境变量只传必需项，不把秘密放进命令行参数（进程列表可见）。

**适用边界与例外**

1. 确需 shell 特性（管道、重定向）时，用 Python 代码组合多个参数列表调用或文件对象替代；无法替代时须固定命令模板、输入白名单并经安全评审。
2. 构建脚本中完全静态的命令仍建议参数列表，避免后续改动引入拼接。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static checks catch a literal shell=True but not secrets in argv, option injection, or where the executable path came from.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#build_echo_argv` — build_echo_argv returns an argv list where the message stays one argument; semicolons and pipes are never re-parsed by a shell.
- Compliant: `examples/patterns/extended_rules.py#argv_for_tool` — Allowlisted tool + ``--`` before external input.
- Compliant: `examples/patterns/extended_rules.py#run_echo_safely` — Run a subprocess with timeout, captured output, minimal env.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#build_echo_command_unsafe` — build_echo_command_unsafe formats the message into an echo command string, turning input into part of the command.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#argv_for_tool_unsafe` — Counterexample for PY-SEC-003: any tool, value read as options.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#argv_with_secret_unsafe` — Counterexample for PY-SEC-003: secret visible in the process list.
- Test: `tests/test_extended_rules.py#test_py_sec_003_argv_keeps_input_as_data`

### PY-SEC-004: 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入

- **English Title**: Never Deserialize Untrusted Data with pickle or Unsafe YAML Loaders
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 处理外部字节流的地方：请求体、上传文件、消息队列、缓存里读回来的数据，凡是来源不可信的反序列化都归这条管。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation.


**正式条款** (`handbook/rules/PY-SEC-004.md`)

**【强制】** 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入。

1. `pickle.loads`、`marshal`、`shelve`、PyYAML 非 safe 的 `yaml.load`、`eval`/`exec` 解析外部数据等同执行对方代码，**严禁**处理不可信输入。
2. 外部数据交换使用 JSON 等纯数据格式，解析要严格：`NaN`/`Infinity` 这类非标准常量、重复键、溢出成无穷的数字都拒绝（Python 的 `json` 默认会放行）；解析后还要按契约校验各字段类型与范围（见 PY-VAL-001），不信任解析结果的结构。
3. 确需 pickle 时只允许本进程自产自销且存储可信的数据，并注明来源；跨信任边界传输须改纯数据格式或加签名校验后再解析。

**适用边界与例外**

1. 本机缓存、进程间自有队列等同信任域内数据可用 pickle，但须评估存储被篡改的后果并优先纯数据格式。
2. 签名（HMAC）校验通过的数据可按可信处理，但密钥管理与轮换须单独评审。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can grep for pickle.loads but cannot judge whether the bytes are trusted or signature checks truly run before parsing.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#parse_settings_json` — parse_settings_json parses strict JSON, rejecting NaN/Infinity, duplicate keys and overflow floats; external data stays data and cannot run code.
- Compliant: `examples/patterns/extended_rules.py#validate_settings_fields` — Check parsed settings against the contract.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#parse_settings_pickle_unsafe` — parse_settings_pickle_unsafe feeds external bytes to pickle.loads, where a crafted __reduce__ runs code during parsing.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#settings_fields_unchecked_unsafe` — Counterexample for PY-SEC-004: parsed JSON trusted as-is.
- Test: `tests/test_extended_rules.py#test_py_sec_004_json_parsing_rejects_code_payload`

### PY-SEC-005: 外部路径必须规范化后校验仍在允许根目录内，防路径穿越

- **English Title**: Normalize External Paths and Verify They Stay Under the Allowed Root
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 外部给路径、服务端拼路径的场景：按名下载、静态文件服务、解压归档、用户指定文件名落盘。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Resolve the joined path and require it to be relative to the allowed root before reading or writing.


**正式条款** (`handbook/rules/PY-SEC-005.md`)

**【强制】** 外部路径必须规范化后校验仍在允许根目录内，防路径穿越。

1. 把外部给定的相对路径拼到根目录后，必须先 `resolve()` 规范化（处理 `..`、符号链接），再校验结果仍在允许根目录内，不在则拒绝。
2. 校验对象是规范化后的**最终路径**，不是对输入字符串做 `..` 黑名单过滤；绝对路径输入同样须落入根目录才放行。
3. 解压归档、静态文件服务、按名下载等场景同样适用；写入前还要考虑父目录符号链接被替换的竞态，高风险场景用目录文件描述符约束。

**适用边界与例外**

1. 根目录本身即文件系统根或业务明确允许任意路径（如本地 CLI 由操作者指定输出）时不适用，但须在接口文档写明信任假设。
2. 只读且内容本就公开的路径仍须规范化并拒绝 `..` 穿越到根外；放宽的只是符号链接跟随策略，且须在代码评审中写明公开依据，但仍应防目录枚举之外的意外暴露。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static checks cannot know where symlinks point at runtime or whether a link inside the root escapes it.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#resolve_under_root` — resolve_under_root resolves first, then checks containment with is_relative_to, rejecting .. and symlink escapes.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#join_under_root_unsafe` — join_under_root_unsafe does a bare root / user_path, so ../../etc/passwd lands outside the root.
- Test: `tests/test_extended_rules.py#test_py_sec_005_traversal_rejected`

### PY-SEC-006: 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较

- **English Title**: Hash Passwords with Dedicated KDFs, Generate Tokens with secrets, Compare in Constant Time
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第20章 安全编码及配置管理
- **Scope**: `Python 3.11–3.15` | **Applicability**: 自研存口令、发令牌验证码会话 ID、比对签名的地方；已有统一身份系统管口令时，本条只管自研的那部分。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison.


**正式条款** (`handbook/rules/PY-SEC-006.md`)

**【强制】** 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较。

1. 口令存储用专用慢哈希（`hashlib.pbkdf2_hmac`、`hashlib.scrypt` 或 argon2/bcrypt 库）加随机盐，禁止明文、禁止 MD5/SHA-256 等快速哈希直接存口令。盐每个口令单独生成并和摘要一起存（正例 `hash_password_new_salt` 用 `secrets.token_bytes(16)` 生成盐），验证走 `verify_password`；空口令、空盐直接拒绝，别让没设防的输入混进来。
2. 令牌、验证码、会话 ID 用 `secrets` 模块生成，禁止 `random` 模块（可预测）。
3. 比较令牌、签名等秘密用 `hmac.compare_digest`，避免 `==` 的时序侧信道。

**适用边界与例外**

1. 非秘密的随机抽样、测试数据可用 `random`；文件完整性校验可用快速哈希（目的不是抗爆破）。
2. 已有统一身份系统时口令哈希由其负责，本条约束自研存储与令牌生成。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can flag random-based tokens, but iteration counts, salt storage, and legacy-hash migration need human judgment.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#hash_password` — hash_password stores passwords via salted pbkdf2_hmac at 600k rounds, verify_password compares with compare_digest, tokens come from secrets.
- Compliant: `examples/patterns/extended_rules.py#hash_password_new_salt` — hash_password_new_salt generates a per-password salt with secrets.token_bytes(16); store salt and digest together.
- Compliant: `examples/patterns/extended_rules.py#verify_password` — verify_password compares digests in constant time via hmac.compare_digest and rejects empty password or salt.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#hash_password_fast_unsafe` — hash_password_fast_unsafe stores passwords as unsalted SHA-256 — fast and precomputable, so a leaked DB cracks easily.
- Test: `tests/test_extended_rules.py#test_py_sec_006_password_hash_and_token`

### PY-WEB-001: Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）

- **English Title**: Separate Web API Schemas and Distinguish HTTP `If-Match` Precondition Failures (`412`) from Business Conflicts (`409`)
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第21章 Web API 与框架实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下实现条件更新（ETag / `If-Match`）、业务乐观锁与幂等键冲突裁决的 HTTP/REST Web API。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts.


**正式条款** (`handbook/rules/PY-WEB-001.md`)

**【推荐】** HTTP Web API 应将外部请求模型、外部响应模型与底层 ORM 持久化实体分离，并在并发控制与幂等写接口上遵循清晰的 HTTP 语义分层：

1. **HTTP 条件头 `If-Match` 评估为假（RFC 9110 §13.1.1 / §15.5.13）**：**禁止**执行本次写操作，应返回 **`412 Precondition Failed`**；
2. **标准已成功例外（RFC 9110 §13.1.1）**：当 `If-Match` 因前一次相同请求已成功而变得过期，且服务端能够确证本次重复请求的目标状态变更**此前已成功反映在当前资源上**时，允许返回 `2xx`（不再重复写入）而非 `412`；
3. **应用层业务版本冲突与幂等键同键异参冲突（团队 API 工程决策）**：在不使用条件头或涉及请求体 `expected_version` 失配、同 `Idempotency-Key` 提交不同业务载荷时，零写入并返回 **`409 Conflict`** 附带稳定机器可读错误码。

**适用边界与例外**

1. **纯非 HTTP RPC 或既有公开接口兼容**：已对外承诺既有状态码的存量接口应遵循向后兼容演进，不要在无版本过渡下突然改变既有客户端依赖的错误码。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy verifies RFC 9110 `412` vs `409` semantics or whether response DTOs omit private ORM fields.
- Separate FastAPI and Django integration checks exclude production authorization, network transport and asynchronous SQLAlchemy sessions.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/security_and_web.py#evaluate_order_update_request` — Distinguishes failed `If-Match` (`412`, 0 writes), already-succeeded replay (`200`, 0 writes), idempotency-key mismatch (`409`), and body version conflict (`409`).
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#evaluate_if_match_returns_409_bug` — Maps a false HTTP `If-Match` precondition to `409 Conflict` and ignores the RFC 9110 already-succeeded exception.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409`
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_web_001_strong_lists_and_zero_write_decisions`

### PY-WEB-002: 列表接口应分页并设上限，游标分页优于深偏移

- **English Title**: List Endpoints Must Paginate with Caps; Prefer Cursor Pagination over Deep Offsets
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第21章 Web API 与框架实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 对外列表接口，尤其是数据会涨、会边写边读的集合；确有界的字典表可全量返回但要写明上界。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable.


**正式条款** (`handbook/rules/PY-WEB-002.md`)

**【推荐】** 列表接口应分页并设上限，游标分页优于深偏移。

1. 列表接口服务端应设分页上限，客户端传再大也截断到上限；不应无界返回全表。`limit <= 0` 或非整数是调用方传错了，直接报错，别静默改成 1 假装没事（与 PY-VAL-001 的入口校验一致）；只有超过上限才截断。
2. 数据量大或边写边读时用游标（keyset）分页，排序键须唯一稳定（如 `(created_at, id)`）；偏移分页只适合小数据与需要跳页的后台。
3. 响应带下一页游标/是否有更多，不必为每页算全表总数；确需总数时单独评估成本。

**适用边界与例外**

1. 字典表等确有界小集合可全量返回，但须写明上界依据。
2. 导出场景走异步任务生成文件，不用分页接口硬扛。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot judge how large the table will grow or whether the sort key is stable; caps depend on data volume and callers.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#paginate` — paginate does keyset paging on (created_at, id), caps limit at 100, and returns the next cursor.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#paginate_unsafe` — paginate_unsafe returns whatever limit the client asks for, so one request can drag back the whole table.
- Test: `tests/test_extended_rules.py#test_py_web_002_pagination_cap_and_cursor`

### PY-WEB-003: 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确

- **English Title**: Error Responses Must Be Structured Without Leaking Internals; Separate Status Codes from Error Codes
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第21章 Web API 与框架实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 对外 HTTP 接口的错误响应；内部服务间可多带诊断字段，但秘密和堆栈原文哪都不许带。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Return a stable error envelope with machine-readable code and safe message; log internals server-side with correlation id.


**正式条款** (`handbook/rules/PY-WEB-003.md`)

**【推荐】** 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确。

1. 错误响应统一结构：机器可读 `code`、安全的人读 `message`、关联 ID；堆栈、SQL、文件路径、内部主机名只进服务端日志。
2. HTTP 状态码表达大类（400/401/403/404/409/422/500），业务细分用 `code`，不发明私有状态码。
3. 校验错误逐字段返回位置与原因，方便客户端定位；未知异常统一 500 兜底文案。

**适用边界与例外**

1. 内部服务间接口可带更多诊断字段，但仍不带秘密与堆栈原文。
2. 开发环境可开详细错误，生产必须关闭并有开关审计。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether a variable in the message leaks SQL, paths, or internal hosts, nor whether error codes are carved sensibly.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#error_envelope` — error_envelope returns only code, a safe message, and request_id; internals stay in server logs, linked by the correlation id.
- Compliant: `examples/patterns/extended_rules.py#http_error` — Status code for the class, ``code`` for the detail.
- Compliant: `examples/patterns/extended_rules.py#validation_error_response` — Per-field validation errors the client can point at.
- Compliant: `examples/patterns/extended_rules.py#unknown_error_response` — Unknown failures get one generic 500 body.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#error_envelope_unsafe` — error_envelope_unsafe echoes the exception type and text to the client, exposing details like internal addresses.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#http_error_unsafe` — Counterexample for PY-WEB-003: invented status, internal text leaked.
- Test: `tests/test_extended_rules.py#test_py_web_003_error_envelope_is_safe`

### PY-WEB-004: 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本

- **English Title**: Evolve APIs Compatibly: Add Fields, Do Not Remove; Breaking Changes Need a New Version
- **Level**: Reference (`【参考】`) | **Chapter**: 第21章 Web API 与框架实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 已经有外部消费者的接口演进；没对外发布的内部接口可直接改，但要同步全部调用方同批发布。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window.


**正式条款** (`handbook/rules/PY-WEB-004.md`)

**【参考】** 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本。

1. 同版本内只做兼容新增：加可选字段、加新端点；删字段、改名、改类型、改语义都是破坏性变更，走新版本或双写过渡。
2. 废弃先标记并公告下线窗口，监控旧字段/旧版本调用量归零后再移除。
3. 未知字段默认忽略：客户端忽略响应里的未知字段，服务端默认忽略请求里的未知字段，这样新旧版本能先后升级。写入类接口同时用白名单字段绑定，只取认识的字段赋值、其余忽略，禁止把请求体整体塞进模型（防批量赋值）。拒绝未知字段是例外选择：须显式决策、写进文档并返回 422，同时想清演进代价——客户端加字段前必须等服务端先上线，灰度和回滚的顺序都被绑死。

**适用边界与例外**

1. 未对外发布的内部接口可直接改，但须同步全部调用方并同批发布。
2. 安全原因必须立即下线的接口走应急流程并通知消费者。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot know who still consumes an old field or how much traffic remains; safe removal needs monitoring data.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#serialize_user_v1` — serialize_user_v1 keeps id and name while adding display_name, so old and new clients both work.
- Compliant: `examples/patterns/extended_rules.py#bind_user_update` — Whitelist binding: unknown fields ignored, never assigned.
- Compliant: `examples/patterns/extended_rules.py#read_user_response` — Client side: ignore response fields it does not know.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#serialize_user_unsafe` — serialize_user_unsafe renames id to user_id, breaking old clients on the spot — a breaking change inside one version.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#bind_user_update_unsafe` — Counterexample for PY-WEB-004: whole body assigned, is_admin included.
- Test: `tests/test_extended_rules.py#test_py_web_004_additive_fields_keep_compatibility`

### PY-MEM-001: 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期

- **English Title**: Distinguish Streaming Reads from Unbounded Result Accumulation and Manage Cache Eviction Lifecycles Explicitly
- **Level**: Reference (`【参考】`) | **Chapter**: 第22章 数据工程、性能与内存
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下处理大文件、长数据流或高频进程内缓存的数据管道与服务端组件。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements.


**正式条款** (`handbook/rules/PY-MEM-001.md`)

**【参考】** 在评估数据管道与进程内缓存的内存生命周期时，应区分三个常被混淆的维度：

1. **逐行读取 ≠ 全链路内存有界**：若函数逐行读入却将全部成功记录与失败记录持续 `append` 进列表返回（如本仓库面向中小样本全量 JSON 报告契约的 `import_replenishment_lines`），最终对象占用仍随记录数线性增长 $O(N)$；面对无界大文件时，应采用固定批大小刷出 + 流式错误回调（如 `stream_replenishment_bounded`），并同时考虑单行大小与下游消费方的驻留；
2. **准确理解实例方法上的 `@functools.lru_cache`**：缓存字典持有包含 `self` 在内的参数强引用，**只要条目仍留在缓存中实例就不会被回收，但条目因 `maxsize` 淘汰或显式调用 `cache_clear()` 后，在无其他强引用时实例仍可被正常回收**——真正导致长期滞留的风险在于无界 `maxsize=None`（`@cache`）或缓存容量过大/低淘汰率；
3. **准确理解 `@functools.cached_property` 的限制**：它将缓存值写入实例自身的 `__dict__`，从而随实例销毁自动回收，但**要求类具备可写 `__dict__`**，不能直接用于未包含 `"__dict__"` 的 `__slots__` 类（包括 `@dataclass(slots=True)`）。

**适用边界与例外**

1. **受控小规模全量 CLI/API 报告契约**：如本仓库补货单 CLI 明确要求输出包含全部 `records` 与 `errors` 的单份 JSON 报告，在输入规模有界时采用线性累计完全合理，只需如实说明其空间复杂度边界。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static tools cannot estimate peak memory across input volume, line size, and downstream accumulation or unbounded cache keys.
- Memory and throughput claims must come from reproducible `tracemalloc` / `cProfile` measurements rather than fabricated figures.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/data_and_ai.py#stream_replenishment_bounded` — Streams lines with fixed `batch_size` flushing and error callbacks so in-pipeline buffered records stay bounded by `O(batch_size)`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#accumulate_all_lines_in_memory` — Contrast pattern: reads line-by-line yet retains every record and error in memory (`O(N)`), suitable for small CLI summaries but unsuitable for unbounded streams.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_mem_001_a5_bounded_streaming_and_cache_lifecycle`
- Test: `tests/test_order_workflow.py#test_import_restart_preserves_completed_lines_and_physical_numbers`

### PY-PER-001: 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化

- **English Title**: Measure Before Optimizing: Profile the Hotspot, Change, Then Re-measure
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第22章 数据工程、性能与内存
- **Scope**: `Python 3.11–3.15` | **Applicability**: 有人喊慢、要动手优化的时候；明显的数量级错误可直接修，但仍要补一组前后对比。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Profile with cProfile/py-spy or timing on representative data; keep before/after numbers with the change.


**正式条款** (`handbook/rules/PY-PER-001.md`)

**【推荐】** 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化。

1. 优化前用 `cProfile`、采样 profiler 或分段计时在代表性数据上定位热点，记录基线数字；禁止凭直觉改代码自称优化。
2. 一次改一个变量，改后同条件复测并把前后数字写进提交/评审说明；无收益或伤可读性的改动回退。
3. 先改算法与 IO 次数（复杂度、批量、缓存），再谈微优化；微优化须有测量证据且注释说明。

**适用边界与例外**

1. 明显的数量级错误（循环里查库、平方算法处理大输入）可直接修，仍补一组前后对比。
2. 延迟敏感路径的已知手法（如预分配）可在设计期采用，验证仍靠测量。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot know hotspots under production data distribution; whether a profile sample represents real load is a human call.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#time_call` — time_call runs the callable repeatedly with perf_counter and keeps the best time, giving comparable before/after numbers.
- Compliant: `examples/patterns/extended_rules.py#compare_before_after` — Same input, same result, then compare timings.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#sum_squares_slow_unsafe` — sum_squares_slow_unsafe is an unmeasured quadratic loop — optimizing by feel easily targets the wrong place.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#claim_speedup_unsafe` — Counterexample for PY-PER-001: speedup claimed, nothing measured.
- Test: `tests/test_extended_rules.py#test_py_per_001_measurement_harness`

### PY-PER-002: 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用

- **English Title**: Batch Round Trips: Bulk Writes, Prefetching, and Connection Reuse over Per-item Calls
- **Level**: Reference (`【参考】`) | **Chapter**: 第22章 数据工程、性能与内存
- **Scope**: `Python 3.11–3.15` | **Applicability**: 批量读写数据库或调 HTTP 的地方；个位数的小量操作不必为批量而批量，支付类逐条确认按契约来。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Use executemany/bulk APIs and reuse connections/sessions; per-item round trips dominate latency at scale.


**正式条款** (`handbook/rules/PY-PER-002.md`)

**【参考】** 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用。

1. 批量写入用 `executemany`/批量 API，批量读取用 `IN`/预取，不应循环里逐条往返数据库或 HTTP。
2. HTTP/数据库连接复用会话与连接池，不应每请求新建连接；池大小与超时显式配置。
3. 批大小有上限并可调，超大批量分片提交，兼顾吞吐、锁持有与失败重做成本。

**适用边界与例外**

1. 强一致逐条确认的支付类操作按契约逐条，但仍复用连接。
2. 小量（个位数）操作不必为批量而批量，保持代码简单。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot count runtime round trips; batch-size effects on lock hold time and redo cost depend on volume.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#insert_users_batched` — insert_users_batched writes a batch of users with one executemany, collapsing N round trips into one.
- Compliant: `examples/patterns/extended_rules.py#insert_users_chunked` — Batch writes in capped chunks; returns chunk count.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#insert_users_one_by_one_unsafe` — insert_users_one_by_one_unsafe executes row by row in a loop, stacking round-trip latency as rows grow.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#insert_users_unbounded_batch_unsafe` — Counterexample for PY-PER-002: one giant batch, no chunk cap.
- Test: `tests/test_extended_rules.py#test_py_per_002_batched_insert`

### PY-LLM-001: 模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认

- **English Title**: Validate LLM Outputs Deterministically as Untrusted Input with Count Conservation and Human Approval for High-Risk Actions
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第23章 AI 应用工程实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有消费大语言模型结构化输出或执行 AI 工具调用（Tool Calling）的业务应用。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing.


**正式条款** (`handbook/rules/PY-LLM-001.md`)

**【强制】** 大语言模型生成的文本、JSON 或工具调用参数在信任等级上等同于**外部不可信输入**，进入业务状态变更前必须满足四项约束：

1. **独立确定性结构校验**：不盲信模型 JSON Mode 或提示词约束，必须经过独立的严格类型与范围校验（遵守 PY-VAL-001）；
2. **候选数量守恒**：对模型返回的每一条候选（含空白/空串候选）必须有明确去向——校验通过计为有效，未通过计为拒绝，允许跳过时显式计数，保证 `输入候选总数 == 有效数 + 拒绝数 + 明确跳过数`，绝不静默丢弃；
3. **权威主数据与权限复核**：通过 JSON 结构校验**不等于**业务合法——必须另行核对目标实体是否真实存在（如 SKU 主数据白名单）及服务端真实认证租户权限；
4. **不可逆或高风险副作用强制人工确认**：涉及大额写入、删除、资金变动或外部不可逆通知时，必须经有权限的用户显式确认后再执行。确认应绑定作用域、操作和具体内容。写入前复核当前权限与主数据，审批后变更的内容须重新确认。数量阈值按一批有效候选的**总量**判断，不能按单条算——拆成多条小候选绕过确认门槛是同一个风险。白名单参数必须是集合，传字符串会被子串匹配蒙混，入口直接拒绝。

**适用边界与例外**

1. **普通 JSONL 物理文件的空行跳过契约保持不变**：`examples/replenishment/importer.py` 在导入磁盘 JSONL 文件时跳过物理空行属于既定文件契约；而在 AI 候选列表审计场景中需显式选择 `blank_policy="reject"` 或 `blank_policy="skip"` 并记录计数。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy verifies authoritative domain lookups, candidate count conservation, or human-in-the-loop gates for high-risk tool calls.
- Passing structural schema validation does NOT prove a SKU exists, caller authorization holds, or persistence is safe.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/data_and_ai.py#process_ai_extraction_candidates` — Reuses strict JSON parsing, enforces candidate count conservation under explicit blank policy, checks an authoritative SKU allowlist, and flags high-risk writes for human confirmation.
- Compliant: `examples/patterns/data_and_ai.py#submit_reviewed_extraction` — Recheck store, reviewer, preview and current SKU permissions before submission.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#process_ai_candidates_drops_blanks_bug` — Drops blank candidates silently when `parse_replenishment_line` returns `None`, violating count conservation and skipping SKU catalog checks.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate`
- Test: `tests/test_order_workflow.py#test_confirm_only_reviewed_candidates_in_current_scope`

### PY-LLM-002: 提示词与模型配置应版本化管理，变更须跑固定评测集

- **English Title**: Version Prompts and Model Config; Gate Changes on a Fixed Evaluation Set
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第23章 AI 应用工程实践
- **Scope**: `Python 3.11–3.15` | **Applicability**: 提示词和模型配置要上线的地方；探索阶段可快速试，用户自带提示词记录哈希与来源即可。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters.


**正式条款** (`handbook/rules/PY-LLM-002.md`)

**【推荐】** 提示词与模型配置应版本化管理，变更须跑固定评测集。

1. 提示词、模型名、温度等参数进版本库与代码一起评审，不散落在控制台或环境变量里口口相传。
2. 改提示词/换模型前跑固定评测集对比，记录通过率与典型失败；评测集与调参集分离，防过拟合。
3. 线上请求记录提示词版本与模型版本，出问题能回溯是哪一版引入的。

**适用边界与例外**

1. 探索阶段可快速试，但上线版本必须落库并评测。
2. 用户自带提示词的场景记录其哈希与来源，不强行版本化。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether the eval set represents real traffic or a one-line prompt change regressed quality.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#PromptVersion` — PromptVersion freezes prompt, model name, temperature, and version in one immutable object, so changes go through review.
- Compliant: `examples/patterns/extended_rules.py#prompt_eval_gate` — A prompt/model change ships only if evals hold up.
- Compliant: `examples/patterns/extended_rules.py#prompt_request_log_fields` — What each request records so it can be traced.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#prompt_config_unsafe` — prompt_config_unsafe keeps the prompt in a loose dict with model 'latest', so a provider update silently changes production behavior.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#promote_prompt_unsafe` — Counterexample for PY-LLM-002: ships without looking at evals.
- Test: `tests/test_extended_rules.py#test_py_llm_002_prompt_versioning`

### PY-AGT-001: AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界

- **English Title**: Verify Target Python Version and Workspace State Before Edits; Report Tested Evidence Separately from Unverified Scope
- **Level**: Reference (`【参考】`) | **Chapter**: 第24章 AI Coding Agent 协同规约
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 研发仓库中所有参与编码、重构、文档更新与验收报告的 AI Coding Agent 协同工作流。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately.


**正式条款** (`handbook/rules/PY-AGT-001.md`)

**【参考】** AI Coding Agent 在 Python 仓库中开展开发或维护工作时，应遵循两段核心协同纪律：

1. **修改前核查（Step-0）**：先读取目标仓库的 `pyproject.toml`、锁文件与现有未提交改动，确认源码最低目标 Python 版本、检查器配置与授权边界，不盲猜版本、不覆盖他人工作、不越权执行 Git/发布/全局安装操作；
2. **诚实证据交付**：交付结论必须绑定真实运行的命令、精确 CPython 正式版本号与实际测试统计；**严禁**根据相邻版本通过推断未测次版本（如由 3.11 与 3.14 推断 3.12/3.13 通过），也不得以预发布版（RC/Beta/Alpha）、静态检查通过或本地模拟冒充完整正式验收。


例如，`itertools.batched` 在 Python 3.12 新增，3.11 没有这个 API。对仍支持 3.11 的项目，可用 `itertools.islice` 在同一迭代器上逐批取值，并在最低版本实际测试空输入、整批和尾批。仅执行 `pytest --collect-only` 无法证明用例通过。

**适用边界与例外**

1. **纯概念讨论或离线评审任务**：在不修改代码且无须运行测试的纯方案问答场景，无需强行执行全套测试矩阵，但仍须明确声明未实跑验证。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Whether an AI coding agent respected authorization boundaries and reported honest verification evidence requires independent reproduction and human review.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/engineering_contracts.py#build_verification_evidence_summary` — Deterministically computes unverified minor versions from executed commands and exact final versions while rejecting pre-release tags.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#agent_infers_untested_minors_bug` — Falsely infers untested intermediate minors (3.12, 3.13) as verified solely because 3.11 and 3.14 passed.
- Test: `tests/test_stage3_security_web_data_ai.py#test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`
- Test: `tests/test_stage3_security_web_data_ai.py#test_metadata_and_report_recognize_only_supported_evidence`

### PY-AGT-002: AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出

- **English Title**: AI Edits Stay Minimal: Touch Only Task-Related Files; Propose Refactors Separately
- **Level**: Reference (`【参考】`) | **Chapter**: 第24章 AI Coding Agent 协同规约
- **Scope**: `Python 3.11–3.15` | **Applicability**: AI 代理改代码的每一次任务；任务本身是全仓格式化或批量迁移时按任务范围执行，仍单独提交。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Keep diffs scoped to the task; unrelated formatting/refactors go in separate changes with their own verification.


**正式条款** (`handbook/rules/PY-AGT-002.md`)

**【参考】** AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出。

1. AI 代理只改任务必需的文件与行；发现的无关问题（格式、命名、疑似 bug）列出来报告，不顺手改。
2. 确需重构才能完成任务时，先说明范围与理由，单独提交并单独验证。
3. 提交前自查 diff：每一处改动都能对应到任务要求，对应不上的撤掉。范围核对要先规范化路径再比前缀，`src/../secret.py` 这种带 `..` 的路径不能靠前缀蒙混过关。

**适用边界与例外**

1. 任务本身就是全仓格式化/批量迁移时按任务范围执行，仍单独提交。
2. 改动牵连的生成文件、锁文件同步属于任务范围。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can measure diff size, but which hunks are task-essential versus drive-by refactoring needs checking against the task.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#diff_scope_ok` — diff_scope_ok normalizes paths before checking scope, rejecting same-prefix impostors like src_evil and traversals like src/../secret.py.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#diff_scope_ok_unsafe` — diff_scope_ok_unsafe accepts any scope, so drive-by changes flood the diff beyond what reviewers can check.
- Test: `tests/test_extended_rules.py#test_py_agt_002_diff_scope`
