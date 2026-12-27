# Architecture, Packaging, Testing, Security, Web API, Memory & AI (Ch. 17-24)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Handbook version** `1.0.0`
- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 17–24
- **Rules in Slice**: 8
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Priority | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- | --- |
| `PY-ARC-001` | P2 | Recommended (`【推荐】`) | Ch. 17 | `Python 3.11–3.15` | `manual` | Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests. |
| `PY-PKG-001` | P2 | Recommended (`【推荐】`) | Ch. 18 | `Python 3.11–3.15` | `manual` | Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies. |
| `PY-TST-001` | P1 | Mandatory (`【强制】`) | Ch. 19 | `Python 3.11–3.15` | `manual` | Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files. |
| `PY-SEC-001` | P1 | Mandatory (`【强制】`) | Ch. 20 | `Python 3.11–3.15` | `manual` | Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values. |
| `PY-WEB-001` | P2 | Recommended (`【推荐】`) | Ch. 21 | `Python 3.11–3.15` | `manual` | Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts. |
| `PY-MEM-001` | P3 | Reference (`【参考】`) | Ch. 22 | `Python 3.11–3.15` | `manual` | Do not equate line-by-line input reading with bounded total memory when results/errors accumulate in O(N) lists; use bounded batch flushing for large streams, and understand `lru_cache` strong-reference eviction vs `cached_property` writable-`__dict__` requirements. |
| `PY-LLM-001` | P1 | Mandatory (`【强制】`) | Ch. 23 | `Python 3.11–3.15` | `manual` | Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing. |
| `PY-AGT-001` | P3 | Reference (`【参考】`) | Ch. 24 | `Python 3.11–3.15` | `manual` | Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately. |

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
4. **不可逆或高风险副作用强制人工确认**：涉及大额写入、删除、资金变动或外部不可逆通知时，必须经有权限的用户显式确认后再执行。确认应绑定作用域、操作和具体内容。写入前复核当前权限与主数据，审批后变更的内容须重新确认。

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
