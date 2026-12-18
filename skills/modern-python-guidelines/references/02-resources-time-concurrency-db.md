# Resources, Files/Encoding, Time/Money, Concurrency, Net & DB (Ch. 10-16)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 10–16
- **Rules in Slice**: 10
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- |
| `PY-RES-001` | Mandatory (`【强制】`) | Ch. 10 | `Python 3.11–3.15` | `manual` | Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections. |
| `PY-FIO-001` | Mandatory (`【强制】`) | Ch. 11 | `Python 3.11–3.15` | `manual` | Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit. |
| `PY-NUM-001` | Mandatory (`【强制】`) | Ch. 12 | `Python 3.11–3.15` | `manual` | Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate). |
| `PY-TIM-001` | Mandatory (`【强制】`) | Ch. 12 | `Python 3.11–3.15` | `manual` | Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time. |
| `PY-CON-001` | Mandatory (`【强制】`) | Ch. 13 | `Python 3.11–3.15` | `manual` | Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`). |
| `PY-ASY-001` | Mandatory (`【强制】`) | Ch. 14 | `Python 3.11–3.15` | `manual` | Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent. |
| `PY-ASY-002` | Recommended (`【推荐】`) | Ch. 14 | `Python 3.11–3.15` | `manual` | Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N). |
| `PY-NET-001` | Mandatory (`【强制】`) | Ch. 15 | `Python 3.11–3.15` | `manual` | Bound each dispatch by the remaining monotonic budget. Retry uncertain writes only with server-guaranteed replay of the same key and payload. Preserve unresolved outcomes for reconciliation. |
| `PY-DBT-001` | Mandatory (`【强制】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection. |
| `PY-DBT-002` | Mandatory (`【强制】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement. |

## Detailed Guardrails

### PY-RES-001: 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源

- **English Title**: Enforce Clear Resource Ownership: Deterministically Release Owned Resources Without Closing Borrowed Handles
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第10章 日志、上下文与资源生命周期
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下管理文件句柄、数据库连接、网络会话、临时目录与多资源组合的同步/异步代码。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Static tools cannot track resource ownership across callers or verify that borrowed streams stay open while owned handles close on exceptions.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/resources_and_io.py#count_non_empty_lines_owned` — Uses `contextlib.ExitStack` to close self-opened files on error while keeping caller-owned `TextIO` open.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#count_lines_closes_borrowed_stream` — Unconditionally closes a caller-borrowed stream in `finally`, breaking caller ownership.
- Test: `tests/test_stage3_resources_time_money.py#test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file`

### PY-FIO-001: 文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误

- **English Title**: Specify Explicit UTF-8 Encoding for Text Files and Subprocesses; Never Mask Errors with `errors="ignore"`
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第11章 文件、路径、编码与序列化
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有跨平台文本文件读写、子进程输出解码及重要状态文件替换操作。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit.

**Tool Support**:
- `ruff` (`PLW1514`, `candidate`): In Ruff 0.17.7, `PLW1514` (`unspecified-encoding`) is a preview-only candidate rule (no effect without preview mode); combine `python -X warn_default_encoding` with cross-encoding tests.

**Blind Spots (Must Check Manually / In Tests)**:
- In pinned `Ruff 0.17.7`, `PLW1514` (`unspecified-encoding`) remains preview-only (no effect without `preview = true`), so neither root `pyproject.toml` nor stable downstream templates enable it; pair `python -X warn_default_encoding` with cross-encoding tests.
- Static checks do not prevent silent data loss via `errors='ignore'` or verify atomic replacement boundaries across filesystems and Windows file locks.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/resources_and_io.py#read_utf8_lines_strict` — Reads text with explicit `encoding='utf-8'`, raising `UnicodeDecodeError` on corrupt bytes.
- Compliant: `examples/patterns/resources_and_io.py#write_text_atomic_utf8` — Writes UTF-8 LF text into a sibling temp file and replaces via `os.replace` with failure cleanup.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#read_utf8_ignoring_errors_bug` — Silently drops invalid UTF-8 bytes via `errors='ignore'`, masking data corruption.
- Test: `tests/test_stage3_resources_time_money.py#test_py_fio_001_explicit_utf8_strict_and_atomic_replace`

### PY-NUM-001: 金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略

- **English Title**: Use `Decimal` or Integer Minor Units with Explicit Contract Rounding for Money and Tax Calculations
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第12章 时间、数值与精度
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有涉及金额、单价、税额、折扣、汇率与对账清结算的业务代码。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate).

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- mypy rejects passing `float` directly to `Decimal` parameters, yet cannot catch `Decimal(0.1)` construction drift or verify whether a contract requires per-line vs aggregate rounding.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/time_and_money.py#calculate_tax_per_line` — Quantizes each line with explicit contract scale and rounding mode before summing (3 x 10.08 @ 7% -> 2.13).
- Compliant: `examples/patterns/time_and_money.py#calculate_tax_aggregate` — Sums line bases first then quantizes once (3 x 10.08 @ 7% -> 2.12), demonstrating that rounding granularity is a contract choice.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#calculate_tax_with_float_bug` — Computes tax using binary `float` and built-in `round()`, introducing IEEE 754 drift and implicit rounding policy.
- Test: `tests/test_stage3_resources_time_money.py#test_py_num_001_decimal_rounding_policies_and_float_rejection`
- Test: `tests/test_stage3_resources_time_money.py#test_nonfinite_timing_and_tax_parameters`

### PY-TIM-001: 跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟

- **English Title**: Use Timezone-Aware UTC `datetime` for Persisted/Cross-System Timestamps and Monotonic Clocks for Timeouts
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第12章 时间、数值与精度
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有事件时间戳存储、跨服务时间传输、耗时测量与截止超时计算。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time.

**Tool Support**:
- `ruff` (`DTZ005`, `candidate`): Ruff 0.17.7 provides candidate rule `DTZ005` (and the `DTZ` family) to flag naive `datetime.now()`, validated in downstream configs.

**Blind Spots (Must Check Manually / In Tests)**:
- Ruff `DTZ005` (`call-datetime-now-without-tzinfo`) is recorded as a candidate rule (verified in downstream configs) and not enabled in root `pyproject.toml`.
- Static checks cannot reliably detect wall-clock `time.time()` misuse in timeout calculations or DST business-rule defects.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/time_and_money.py#utc_now` — Returns timezone-aware UTC timestamps via `datetime.now(UTC)`.
- Compliant: `examples/patterns/time_and_money.py#DeadlineBudget` — Tracks timeout budgets via injectable `time.monotonic`, immune to wall-clock NTP jumps.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#naive_local_timestamp_bug` — Calls naive `datetime.now()` without `tz=UTC`, creating ambiguous timestamps.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#compute_remaining_with_wall_clock_bug` — Computes remaining timeout from wall-clock seconds, causing backward clock jumps to inflate deadlines.
- Test: `tests/test_stage3_resources_time_money.py#test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget`
- Test: `tests/test_stage3_resources_time_money.py#test_nonfinite_timing_and_tax_parameters`

### PY-CON-001: 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证

- **English Title**: Protect Cross-Thread Mutable State Invariants Explicitly; Never Rely on the GIL for Business Thread Safety
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第13章 线程、进程与共享状态
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下常规带 GIL CPython 与自由线程构建（3.13+ 实验 / 3.14+ 官方支持）的所有多线程共享可变状态。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`).

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can detect race conditions, insufficient lock granularity around compound invariants, lock-order deadlocks, or free-threaded C extension issues.
- This repository's verified matrix tests standard GIL CPython (3.11.18, 3.14.11, 3.15.3); dedicated free-threaded (`3.14t`) stress testing is not executed here.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/concurrency_and_net.py#BoundedInventoryCounter` — Wraps both cap validation and increment inside one `threading.Lock` critical section to uphold `max_boxes`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#UnsafeBoundedInventoryCounter` — Unlocked check-then-act counter whose cap breach and lost update are deterministically reproduced via `threading.Barrier`.
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots`

### PY-ASY-001: 异步任务被取消时必须完成必要资源清理并允许取消向上传播

- **English Title**: Complete Necessary Cleanup and Propagate Cancellation When Async Tasks Are Cancelled
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第14章 异步编程与结构化并发
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有运行在 `asyncio` 事件循环、`asyncio.TaskGroup` 或 `asyncio.timeout` 内的协程与异步资源管理逻辑。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy verifies that async coroutines release acquired resources on cancellation or refrain from swallowing `asyncio.CancelledError` via fallback returns.
- Cancellation propagation and `TaskGroup` interaction must be verified with deterministic event-loop tests using primitives such as `asyncio.Event`.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/async_cancellation.py#run_cancellable_batch_step` — Acquires a tracked slot, waits deterministically via `asyncio.Event`, releases the slot in `finally`, and re-raises `asyncio.CancelledError`.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#run_swallowing_cancellation` — Catches `asyncio.CancelledError` and returns a fallback string without re-raising, causing the task to report `task.cancelled() is False`.
- Test: `tests/test_rule_py_asy_001.py#test_compliant_cancellation_runs_cleanup_and_propagates_cancelled_error`
- Test: `tests/test_rule_py_asy_001.py#test_compliant_task_group_cancels_sibling_cleanly_on_error`
- Test: `tests/test_rule_py_asy_001.py#test_compliant_normal_completion_path_succeeds_and_releases_slot`
- Test: `tests/test_rule_py_asy_001.py#test_counterexample_swallowing_cancellation_hides_cancelled_state`
- Test: `tests/test_rule_py_asy_001.py#test_a3_swallowing_cancellation_inside_task_group_still_exits_but_distorts_state`
- Test: `tests/test_rule_py_asy_001.py#test_a3_cancelling_single_task_in_task_group_lets_sibling_finish`
- Test: `tests/test_rule_py_asy_001.py#test_a3_swallowing_cancellation_distorts_asyncio_timeout_contract`

### PY-ASY-002: 异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞

- **English Title**: Bound Both Active Concurrency and Created Task Count in Async Batches; Avoid Event-Loop Blocking
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第14章 异步编程与结构化并发
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下需要对大批量或流式输入发起异步并发处理的 `asyncio` 任务管道。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N).

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can detect unbounded task pre-allocation or indirect synchronous blocking I/O inside `async def` call chains.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/concurrency_and_net.py#run_bounded_async_batch` — Uses a fixed worker pool consuming a bounded `asyncio.Queue` inside `TaskGroup`, bounding both active concurrency and task allocation.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#run_unbounded_task_fanout` — Applies `Semaphore` while still pre-creating all N tasks upfront, which exhausts memory on large streams.
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count`
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_asy_002_cancel_or_fault_drains_pool`
- Test: `tests/test_stage3_concurrency_and_net.py#test_gather_returns_distinct_failure_and_control_results`

### PY-NET-001: 外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试

- **English Title**: Enforce Per-Call Timeouts and Monotonic Total Budgets; Never Blindly Retry Non-Idempotent Writes on Unknown Outcome
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第15章 网络请求与外部调用
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有发起外部 HTTP/HTTPS、RPC 或第三方服务调用的同步与异步客户端适配层。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Bound each dispatch by the remaining monotonic budget. Retry uncertain writes only with server-guaranteed replay of the same key and payload. Preserve unresolved outcomes for reconciliation.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can determine whether a remote endpoint enforces idempotency keys or whether retry budgets match SLA requirements.
- Repository tests verify policy logic with offline protocol stubs and injectable clocks; live network/TLS behavior requires integration testing.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/concurrency_and_net.py#submit_order_with_policy` — Enforces per-call timeout, overall monotonic budget, no retry on permanent rejection, and pending reconciliation unless replay is safe and confirmed.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#blind_retry_on_read_timeout_bug` — Blindly retries a non-idempotent write after `GatewayReadTimeoutError`, risking duplicate side effects.
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_net_001_timeout_budget_and_non_idempotent_read_timeout_guard`
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_net_001_uncertainty_survives_later_failures`
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_net_001_reject_invalid_policy_before_dispatch`

### PY-DBT-001: 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态

- **English Title**: Ensure Multi-Step Database Writes Roll Back Completely on Failure and Verify Final Persisted State
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有包含多条关联写入（如主表与明细表）的关系型数据库持久化用例与事务集成测试。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can verify whether dependent SQL writes share a single atomic transaction, roll back cleanly on failure, or properly close `sqlite3.Connection` handles.
- Isolated SQLite tests prove local transaction orchestration on SQLite only and must not be extrapolated as concurrency or isolation-level guarantees for PostgreSQL or MySQL.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/sqlite_transactions.py#save_replenishment_order_atomic` — Uses `contextlib.closing` for deterministic closing and explicit `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` across order header and all line items, rolling back completely on any error.
- Compliant: `examples/patterns/sqlite_transactions.py#read_persisted_order_snapshot` — Opens an independent SQLite connection to inspect final persisted rows in `orders` and `order_lines`.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#save_replenishment_order_partial_commit` — Commits after inserting the header and each line item, leaving an orphaned order header and first line persisted when the second line violates `CHECK (boxes > 0)`.
- Test: `tests/test_rule_py_dbt_001.py#test_compliant_atomic_order_commit_persists_header_and_all_lines`
- Test: `tests/test_rule_py_dbt_001.py#test_compliant_atomic_order_rolls_back_completely_when_second_line_fails`
- Test: `tests/test_rule_py_dbt_001.py#test_counterexample_partial_commit_leaves_corrupt_orphan_rows`
- Test: `tests/test_rule_py_dbt_001.py#test_a4_primary_key_conflict_rolls_back_and_preserves_existing_order`

### PY-DBT-002: 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认

- **English Title**: Enforce Uniqueness and Idempotency via Database Constraints and Verify SQLite `PRAGMA foreign_keys` Outside Active Transactions
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下依赖关系型数据库维护唯一性、外键参照完整性与重复提交幂等裁决的持久化层。
- **Coverage**: `manual` | **Human Review Required**: `True`

**Rule Summary**: Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement.

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy detects silent no-op `PRAGMA foreign_keys = ON` inside active SQLite transactions or verifies database-enforced idempotency conflicts.
- SQLite behavioral tests prove SQLite semantics only and must not be extrapolated to PostgreSQL or MySQL.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/sqlite_transactions.py#open_sqlite_foreign_keys_verified` — Enables `PRAGMA foreign_keys = ON` outside any active transaction and reads back `1` (3.11–3.15 compatible; sibling helper covers 3.12+ PEP 249 order).
- Compliant: `examples/patterns/sqlite_transactions.py#submit_order_idempotent_sqlite` — Enforces idempotency via DB PRIMARY KEY: identical replays return persisted state while payload mismatches raise `IdempotencyConflictError`.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#enable_sqlite_fk_inside_active_tx_bug` — Explicitly starts with foreign keys OFF and attempts to enable them inside BEGIN, leaving foreign keys disabled (`0`) and allowing orphan child inserts.
- Test: `tests/test_rule_py_dbt_001.py#test_a1_sqlite_foreign_key_ordering_and_enforcement`
- Test: `tests/test_rule_py_dbt_001.py#test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored`
- Test: `tests/test_rule_py_dbt_001.py#test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload`
- Test: `tests/test_rule_py_dbt_001.py#test_fk_enabled_cannot_be_disabled_inside_transaction`
