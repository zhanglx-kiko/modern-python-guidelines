# Resources, Files/Encoding, Time/Money, Concurrency, Net & DB (Ch. 10-16)

<!-- Generated automatically by `python -m tools.generate`. Do not edit manually. -->

- **Handbook version** `1.0.0`
- **Source of Truth**: `handbook/rules/*.md` in *Modern Python Guidelines (Lingxiao Edition)*
- **Chapter Range**: Ch. 10–16
- **Rules in Slice**: 21
- **Back to Entry**: [SKILL.md](../SKILL.md) · [Full Rule & Chapter Index](./04-rule-index-and-chapters.md)

## Quick Summary Table

| Rule ID | Priority | Level | Chapter | Python Scope | Coverage | Summary |
| --- | --- | --- | --- | --- | --- | --- |
| `PY-LOG-001` | P2 | Recommended (`【推荐】`) | Ch. 10 | `Python 3.11–3.15` | `manual` | Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation. |
| `PY-LOG-002` | P1 | Mandatory (`【强制】`) | Ch. 10 | `Python 3.11–3.15` | `manual` | Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging. |
| `PY-LOG-003` | P3 | Reference (`【参考】`) | Ch. 10 | `Python 3.11–3.15` | `manual` | Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics. |
| `PY-RES-001` | P1 | Mandatory (`【强制】`) | Ch. 10 | `Python 3.11–3.15` | `manual` | Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections. |
| `PY-FIO-001` | P1 | Mandatory (`【强制】`) | Ch. 11 | `Python 3.11–3.15` | `manual` | Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit. |
| `PY-FIO-002` | P2 | Recommended (`【推荐】`) | Ch. 11 | `Python 3.11–3.15` | `manual` | Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target. |
| `PY-NUM-001` | P1 | Mandatory (`【强制】`) | Ch. 12 | `Python 3.11–3.15` | `manual` | Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate). |
| `PY-TIM-001` | P1 | Mandatory (`【强制】`) | Ch. 12 | `Python 3.11–3.15` | `partial` | Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time. |
| `PY-TIM-002` | P3 | Reference (`【参考】`) | Ch. 12 | `Python 3.11–3.15` | `manual` | Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo. |
| `PY-CON-001` | P1 | Mandatory (`【强制】`) | Ch. 13 | `Python 3.11–3.15` | `manual` | Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`). |
| `PY-CON-002` | P2 | Recommended (`【推荐】`) | Ch. 13 | `Python 3.11–3.15` | `manual` | Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal. |
| `PY-ASY-001` | P1 | Mandatory (`【强制】`) | Ch. 14 | `Python 3.11–3.15` | `manual` | Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent. |
| `PY-ASY-002` | P2 | Recommended (`【推荐】`) | Ch. 14 | `Python 3.11–3.15` | `manual` | Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N). |
| `PY-ASY-003` | P2 | Recommended (`【推荐】`) | Ch. 14 | `Python 3.11–3.15` | `manual` | Wrap awaits with asyncio.timeout; use timeout.expired() or a dedicated exception to tell your own deadline from an inner TimeoutError, and let external cancellation propagate. |
| `PY-NET-001` | P1 | Mandatory (`【强制】`) | Ch. 15 | `Python 3.11–3.15` | `manual` | Bound attempts and jittered backoff by a monotonic deadline. After any uncertain order write, retry only if the server guarantees replay for the same scope, key and payload throughout the retry window. Keep it pending until authoritative reconciliation or confirmed success. |
| `PY-NET-002` | P2 | Recommended (`【推荐】`) | Ch. 15 | `Python 3.11–3.15` | `manual` | Create one client/session per service with pool limits and timeouts; do not create a client per request. |
| `PY-DBT-001` | P1 | Mandatory (`【强制】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection. |
| `PY-DBT-002` | P1 | Mandatory (`【强制】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Validate one immutable request snapshot before writing. Validate the original order number, creator, SKUs and counts on input and readback. Compare text exactly and preserve line order. Reject invalid data and conflicting replays without mutation. Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement. |
| `PY-DBT-003` | P2 | Recommended (`【推荐】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key. |
| `PY-DBT-004` | P2 | Recommended (`【推荐】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix. |
| `PY-DBT-005` | P2 | Recommended (`【推荐】`) | Ch. 16 | `Python 3.11–3.15` | `manual` | Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys. |

## Detailed Guardrails

### PY-LOG-001: 日志应带结构化上下文与关联 ID，消息模板与参数分离

- **English Title**: Log with Structured Context and Correlation IDs; Keep Message Templates Separate from Arguments
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第10章 日志、上下文与资源生命周期
- **Scope**: `Python 3.11–3.15` | **Applicability**: 长期运行的服务和批处理里打日志的地方；一次性脚本用 print 不归这条管。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Use lazy %-style logging arguments and attach request/task correlation fields via LoggerAdapter or extra, not string concatenation.


**正式条款** (`handbook/rules/PY-LOG-001.md`)

**【推荐】** 日志应带结构化上下文与关联 ID，消息模板与参数分离。

1. 日志调用传模板与参数（`logger.info("order %s done", oid)`）或结构化字段，禁止先用 f-string 拼好整串再记录——级别关闭时也白拼，且破坏聚合检索。
2. 请求/任务级关联 ID、用户/租户标识等上下文通过 `LoggerAdapter` 或 `extra` 注入；用 `contextvars` 存上下文时须配 `logging.Filter` 把值写进日志记录，它本身不会自动注入，不靠每条日志手写前缀。
3. 字段名在全项目保持稳定词表（如 `order_id`、`duration_ms`），同一概念不换名，方便检索与告警。

**适用边界与例外**

1. 一次性脚本可用 `print`；但进入服务或长期运行的批处理应切换到 logging。
2. 极高频热路径可先判 `isEnabledFor` 再构造昂贵参数。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can spot f-string log calls, but not whether field names are consistent project-wide or correlation IDs survive async hops.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#log_order_done` — log_order_done keeps the message as 'order completed' and puts order_id/duration_ms in extra fields for search and aggregation.
- Compliant: `examples/patterns/extended_rules.py#bind_request_id` — Attach a correlation id once, not per log line.
- Compliant: `examples/patterns/extended_rules.py#log_order_template` — Template + lazy args, not a pre-built string.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#log_order_done_unsafe` — log_order_done_unsafe pre-formats the order id into the string — wasted work when disabled, and only full-text search afterwards.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#log_prefixed_unsafe` — Counterexample for PY-LOG-001: hand-written prefix, pre-built string.
- Test: `tests/test_extended_rules.py#test_py_log_001_template_keeps_fields`

### PY-LOG-002: 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志

- **English Title**: Log Exceptions with Tracebacks and Redaction; Never Log Secrets or Personal Data
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第10章 日志、上下文与资源生命周期
- **Scope**: `Python 3.11–3.15` | **Applicability**: 凡是会把异常和用户数据写进日志的地方，尤其是处理异常的边界层；本地调试的临时日志合入前要删掉。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Use logger.exception at handling boundaries; redact tokens, passwords and personal data before logging.


**正式条款** (`handbook/rules/PY-LOG-002.md`)

**【强制】** 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志。

1. 在真正处理/吞掉异常的边界用 `logger.exception(...)` 或 `exc_info=True` 保留堆栈，只记 `str(exc)` 会丢掉定位信息。
2. 口令、令牌、完整证件号、支付信息等不得进入日志；确需定位时只记固定占位和长度，不留原值任何一段——前几位、后几位都不留，留了就能拼、能猜。
3. 同一异常只在处理边界记一次，逐层重复记录会淹没信号；上抛层不记、处理层记。

**适用边界与例外**

1. 预期内的业务拒绝（如校验失败）记结构化原因即可，不必堆栈。
2. 本地调试临时日志在合入前移除，不进生产。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether a variable holds a token or ID number, nor whether the same exception got logged repeatedly.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#mask_secret` — mask_secret keeps only the length (*** plus length) — enough to locate, with no fragment of the original in the log.
- Compliant: `examples/patterns/extended_rules.py#log_failure_once` — Log at the handling boundary, with stack, secret masked.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#describe_secret_unsafe` — describe_secret_unsafe formats the raw token into the string; once logged, the secret is copied to everyone with log access.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#log_failure_unsafe` — Counterexample for PY-LOG-002: no stack, secret in plain text.
- Test: `tests/test_extended_rules.py#test_py_log_002_masking_hides_secret`

### PY-LOG-003: 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭

- **English Title**: Choose Log Levels by Actionability: ERROR Requires Action, DEBUG Stays Off by Default
- **Level**: Reference (`【参考】`) | **Chapter**: 第10章 日志、上下文与资源生命周期
- **Scope**: `Python 3.11–3.15` | **Applicability**: 给服务定日志级别和告警规则时用；审计日志独立成体系，不按这条分级。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Reserve ERROR for failures needing intervention, WARNING for degradation, INFO for lifecycle events, DEBUG for diagnostics.


**正式条款** (`handbook/rules/PY-LOG-003.md`)

**【参考】** 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭。

1. `ERROR` 表示需要人介入的失败；可自动恢复或预期内的拒绝用 `WARNING`/`INFO`，否则告警会被噪声淹没到无人看。
2. `INFO` 记生命周期与关键业务节点；`DEBUG` 记诊断细节且生产默认关闭，可按模块临时开启。
3. 级别语义全项目一致并写进运维手册，告警规则按级别与事件名配置而非全文匹配。

**适用边界与例外**

1. 短期故障排查可临时调高某模块级别，事后恢复并记录。
2. 审计日志独立于运行日志，不按本条分级。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether a failure truly needs a human; level choices are judged by on-call experience and alert noise.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#level_for_outcome` — level_for_outcome grades by actionability: ERROR only when a human must act, WARNING when auto-recovered, INFO for normal milestones.
- Compliant: `examples/patterns/extended_rules.py#diagnostic_level` — DEBUG only when explicitly switched on.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#level_for_outcome_unsafe` — level_for_outcome_unsafe returns ERROR for everything, so alerts drown in noise until nobody looks.
- Test: `tests/test_extended_rules.py#test_py_log_003_levels_by_actionability`

### PY-RES-001: 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源

- **English Title**: Enforce Clear Resource Ownership: Deterministically Release Owned Resources Without Closing Borrowed Handles
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第10章 日志、上下文与资源生命周期
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下管理文件句柄、数据库连接、网络会话、临时目录与多资源组合的同步/异步代码。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections.


**正式条款** (`handbook/rules/PY-RES-001.md`)

**【强制】** 函数或对象必须清晰界定资源所有权（**谁创建，谁负责释放**）：

1. 自身打开的文件、锁、客户端会话或连接，必须通过 `with` / `async with`、`contextlib.closing` 或 `contextlib.ExitStack` 在正常与异常路径下确定释放，不得依赖垃圾回收器 `__del__`；
2. 对调用方传入的已打开流、连接或会话（借入资源），**不得**在未明确约定移交所有权的情况下擅自关闭。

**适用边界与例外**

1. **明确约定所有权转移的包装器**：如 `io.TextIOWrapper` 或带显式 `close_on_exit: bool` 文档契约的工厂包装类，必须在签名与文档字符串中明确说明所有权移交规则。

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
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Always pass explicit `encoding='utf-8'` (and `newline='\n'` for canonical LF files), never silently discard corrupt bytes with `errors='ignore'`, and use same-directory temp file + `os.replace` for atomic updates where platform locks permit.


**正式条款** (`handbook/rules/PY-FIO-001.md`)

**【强制】** 凡需兼容 Python `3.11–3.15` 及跨平台环境的文本文件读写与子进程管道处理，**必须**显式指定协议编码（默认 `encoding="utf-8"`，写出规范文本文件时同时指定 `newline="\n"`），**严禁**依赖操作系统默认区域代码页，也**严禁**使用 `errors="ignore"` 静默丢弃无法解码的字节流。对重要状态或配置文件的更新，应采用“同目录临时文件 + `os.replace`”防止半写入损坏。

**适用边界与例外**

1. **明确遵循非 UTF-8 外部协议**：例如读取外部明确约定为 GB18030 或带 BOM UTF-8（Excel CSV）的文件时，应显式声明对应编码（`encoding="gb18030"` 或 `encoding="utf-8-sig"`），而非省略参数。
2. **受限终端日志展示**：仅在向编码受限的控制台管道打印诊断文本时，可采用无损可逆转义（`errors="backslashreplace"`，参见本仓库 `tools/_common.py` `sanitize_console_text`），绝不在数据解析路径使用 `errors="ignore"`。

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

### PY-FIO-002: 文件写入应原子化：写临时文件后 os.replace，防半成品

- **English Title**: Write Files Atomically via Temp File plus os.replace
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第11章 文件、路径、编码与序列化
- **Scope**: `Python 3.11–3.15` | **Applicability**: 覆盖写配置、状态文件这类写一半会出事的文件；追加日志走追加模式，超大文件要评估双倍磁盘。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Write to a temp file in the same directory, fsync when durability matters, then os.replace over the target.


**正式条款** (`handbook/rules/PY-FIO-002.md`)

**【推荐】** 文件写入应原子化：写临时文件后 os.replace，防半成品。

1. 覆盖写文件先写同目录临时文件，写完 `os.replace` 原子替换目标；进程中途崩溃不会留下写一半的文件。
2. 需要断电不丢时，替换前对临时文件 `fsync`，替换后对目录 `fsync`（平台支持范围内）。
3. 临时文件命名带随机后缀并在失败时清理，不覆盖他人正在写的文件。文本写入同时写明 `encoding="utf-8"` 与 `newline="\n"`（与 PY-FIO-001 对齐）；`mkstemp` 建出的临时文件是 0600，替换已有文件时把原权限位带过去，别悄悄把文件改成只有属主能读。

**适用边界与例外**

1. 追加日志类文件用追加模式，不走原子替换。
2. 超大文件复制评估磁盘双倍占用，可分片或流式方案替代。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell how bad losing this file is or whether fsync-level durability is required.
- Atomic replace swaps the inode: the example preserves permission bits only, not owner, ACLs, xattrs, or hard links.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#write_text_atomic` — write_text_atomic writes a same-directory temp file then os.replace, so readers see old or new, never half; failures clean up.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#write_text_direct_unsafe` — write_text_direct_unsafe overwrites the target directly; a crash mid-write destroys the original.
- Test: `tests/test_extended_rules.py#test_py_fio_002_atomic_write`

### PY-NUM-001: 金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略

- **English Title**: Use `Decimal` or Integer Minor Units with Explicit Contract Rounding for Money and Tax Calculations
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第12章 时间、数值与精度
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有涉及金额、单价、税额、折扣、汇率与对账清结算的业务代码。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never compute money or tax with IEEE 754 binary `float` or `Decimal(float_val)`; use `Decimal` (from str/int) or integer minor units and explicitly codify the contract's rounding mode and granularity (per-line vs aggregate).


**正式条款** (`handbook/rules/PY-NUM-001.md`)

**【强制】** 金额、税额、费率与清结算运算**严禁**使用 IEEE 754 二进制 `float`（也禁止通过 `Decimal(float_val)` 间接带入浮点误差）。必须使用十进制 `decimal.Decimal`（仅从字符串、整数或已有 `Decimal` 构造，并校验 `.is_finite()`）或整数最小币种单位（如“分”），并在代码中按**业务/财务合同**显式声明量化标度、舍入模式（如 `ROUND_HALF_UP` / `ROUND_HALF_EVEN`）以及逐行舍入与汇总舍入的口径选择。金额入口收到 `float` 要抛清晰的 `TypeError` 并指路解析函数，别让它在内部炸成 `AttributeError`。正例的计税金额拒绝负数：退款、冲正走各自的单据和流程，不用负金额硬塞进计税入口；通用解析函数可以返回负数，但符号合不合法由具体场景校验。

**适用边界与例外**

1. **非账务的统计、评分与监控指标**：如吞吐率、P99 耗时、推荐权重或科学计算近似值，适合直接使用 `float` 并在比较时配合 `math.isclose(...)`。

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
- **Coverage**: `partial` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Always construct UTC event timestamps via `datetime.now(UTC)` and `datetime.fromtimestamp(ts, tz=UTC)` (never naive `datetime.now()` or deprecated `utcnow()`), and compute timeouts/durations using `time.monotonic()` rather than wall-clock time.


**正式条款** (`handbook/rules/PY-TIM-001.md`)

**【强制】** 所有用于持久化存储、日志审计与跨服务传输的绝对事件时刻，**必须**使用带时区信息的 UTC `datetime`（统一采用 `from datetime import UTC, datetime` 后的 `datetime.now(UTC)` 与 `datetime.fromtimestamp(ts, tz=UTC)`），禁止使用 naive `datetime.now()` 或已废弃的 `datetime.utcnow()` / `datetime.utcfromtimestamp()`；所有耗时测量、限流窗口与超时截止判断，**必须**使用单调时钟（`time.monotonic()` / `time.monotonic_ns()` / `time.perf_counter()`），禁止使用墙钟时间相减。

**适用边界与例外**

1. **纯日历概念允许使用 `datetime.date` 或明确标注的 naive 本地时刻模板**：例如出生日期 `date(1995, 5, 1)` 或“各门店当地时间 09:00 开门”，但不得与绝对 UTC 时间戳混算；涉及具体自然日切账须通过 `zoneinfo.ZoneInfo` 明确业务时区（注意 Windows 默认不含系统 tzdata，需按需安装官方 `tzdata` 包）。

**Tool Support**:
- `ruff` (`DTZ005`, `configured`): Ruff 0.17.7 DTZ005 Checks a bare datetime.now() call. Review an explicit time zone against the UTC contract.

**Blind Spots (Must Check Manually / In Tests)**:
- Static checks cannot reliably detect wall-clock `time.time()` misuse in timeout calculations or DST business-rule defects.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/time_and_money.py#utc_now` — Returns timezone-aware UTC timestamps via `datetime.now(UTC)`.
- Compliant: `examples/patterns/time_and_money.py#DeadlineBudget` — Tracks timeout budgets via injectable `time.monotonic`, immune to wall-clock NTP jumps.
- Counterexample / Violation: `fixtures/violations/naive_time.py#naive_local_timestamp_bug` — Calls naive `datetime.now()` without `tz=UTC`, creating ambiguous timestamps.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#compute_remaining_with_wall_clock_bug` — Computes remaining timeout from wall-clock seconds, causing backward clock jumps to inflate deadlines.
- Test: `tests/test_stage3_resources_time_money.py#test_py_tim_001_utc_aware_datetime_and_monotonic_deadline_budget`
- Test: `tests/test_stage3_resources_time_money.py#test_nonfinite_timing_and_tax_parameters`

### PY-TIM-002: 时区转换只在系统边界做，内部统一 UTC 存储与计算

- **English Title**: Convert Time Zones Only at System Boundaries; Store and Compute in UTC Internally
- **Level**: Reference (`【参考】`) | **Chapter**: 第12章 时间、数值与精度
- **Scope**: `Python 3.11–3.15` | **Applicability**: 跨时区存储、比较、按自然日分组的代码；纯本地单机工具可全程本地时间，但仍要用 aware datetime。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P3` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Persist aware UTC datetimes; convert to local zones for display/input parsing at the edges with zoneinfo.


**正式条款** (`handbook/rules/PY-TIM-002.md`)

**【参考】** 时区转换只在系统边界做，内部统一 UTC 存储与计算。

1. 内部存储、比较、计算统一带时区 UTC；本地时区只出现在输入解析与展示两个边界。
2. 用 `zoneinfo.ZoneInfo` 按 IANA 名称转换，不手写固定偏移冒充时区（夏令时必错）。判断时间是否带时区要查 `utcoffset() is not None`，只看 `tzinfo` 不为空不够——有些 tzinfo 的偏移就是 None。
3. 按自然日分组等本地语义在边界明确转换并写清时区来源，不默认服务器时区。

**适用边界与例外**

1. 纯本地单机工具可全程本地时间，但仍用 aware datetime。
2. 历史数据无时区信息时按来源约定补齐并记录假设。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools can flag naive datetimes, but which zone defines the business day and how legacy data was stored need human confirmation.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#to_shanghai_date` — to_shanghai_date converts at the display boundary with ZoneInfo(Asia/Shanghai) and rejects naive datetimes instead of guessing.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#to_new_york_date_fixed_offset_unsafe` — to_new_york_date_fixed_offset_unsafe uses a fixed -5 for New York — right in winter, a day off near midnight once DST (EDT, -4) kicks in.
- Test: `tests/test_extended_rules.py#test_py_tim_002_zoneinfo_boundary`

### PY-CON-001: 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证

- **English Title**: Protect Cross-Thread Mutable State Invariants Explicitly; Never Rely on the GIL for Business Thread Safety
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第13章 线程、进程与共享状态
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下常规带 GIL CPython 与自由线程构建（3.13+ 实验 / 3.14+ 官方支持）的所有多线程共享可变状态。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`).


**正式条款** (`handbook/rules/PY-CON-001.md`)

**【强制】** 当多个线程需要读写同一可变业务状态时，**必须**通过 `threading.Lock` / `RLock` 保护**完整的业务不变量临界区**（或通过不可变快照与 `queue.Queue` 消除共享可变状态），**严禁**依赖常规 CPython 的 GIL 作为业务操作的原子性保证。

**适用边界与例外**

1. **不可变对象只读共享**：真正不可变对象（如不含可变成员的 `@dataclass(frozen=True, slots=True)`、`tuple`、`str`、`int`）可安全跨线程只读共享，无需加锁。
2. **跨进程状态隔离**：多进程之间不共享常规内存对象，跨进程共享计数或库存应交由数据库条件更新、Redis 原子指令或受控 IPC 负责。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can detect race conditions, insufficient lock granularity around compound invariants, lock-order deadlocks, or free-threaded C extension issues.
- The eight-worker test compares receipts with capacity. It does not establish compatibility of native extensions or production throughput.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/concurrency_and_net.py#BoundedInventoryCounter` — Wraps both cap validation and increment inside one `threading.Lock` critical section to uphold `max_boxes`.
- Counterexample / Violation: `fixtures/counterexamples/stage3_patterns.py#UnsafeBoundedInventoryCounter` — Unlocked check-then-act counter whose cap breach and lost update are deterministically reproduced via `threading.Barrier`.
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots`
- Test: `tests/test_stage3_concurrency_and_net.py#test_py_con_001_contended_reservations_match_independent_receipts`

### PY-CON-002: 生产者消费者队列应有界，满时背压而非无限堆积

- **English Title**: Producer-Consumer Queues Must Be Bounded with Backpressure
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第13章 线程、进程与共享状态
- **Scope**: `Python 3.11–3.15` | **Applicability**: 线程或任务之间传工作的队列；确有界的小批量可用无界队列但要写明上界，可丢的遥测数据才许丢弃策略。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Bound queue size, block or shed load explicitly when full, and monitor depth as a health signal.


**正式条款** (`handbook/rules/PY-CON-002.md`)

**【推荐】** 生产者消费者队列应有界，满时背压而非无限堆积。

1. 线程/任务间队列设 `maxsize` 上限；满时生产者阻塞、降级或丢弃低优先级任务，策略写明，不无限堆积吃内存。
2. 队列深度纳入监控：持续打满说明消费端跟不上，是扩容或限流信号。
3. 关闭流程明确：停止生产、发哨兵或 `join` 等待消费完，不丢已接受任务（除非契约允许）。

**适用边界与例外**

1. 确有界的小批量任务集合可用无界队列，写明上界。
2. 丢弃策略适用于可丢的遥测类数据，业务数据默认阻塞或报错。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot see producer/consumer rate mismatch or whether full should block or shed; queue-depth monitoring is invisible to them.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#make_bounded_queue` — make_bounded_queue requires a positive maxsize and rejects 0-as-unbounded, so producers feel backpressure.
- Compliant: `examples/patterns/extended_rules.py#BoundedWorkQueue` — Bounded queue with a stated full/close policy.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#make_unbounded_queue_unsafe` — make_unbounded_queue_unsafe uses the default unbounded queue; under overload work piles up until slow becomes OOM.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#DroppingQueueUnsafe` — Counterexample for PY-CON-002: shutdown drops accepted work.
- Test: `tests/test_extended_rules.py#test_py_con_002_bounded_queue`

### PY-ASY-001: 异步任务被取消时必须完成必要资源清理并允许取消向上传播

- **English Title**: Complete Necessary Cleanup and Propagate Cancellation When Async Tasks Are Cancelled
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第14章 异步编程与结构化并发
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有运行在 `asyncio` 事件循环、`asyncio.TaskGroup` 或 `asyncio.timeout` 内的协程与异步资源管理逻辑。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent.


**正式条款** (`handbook/rules/PY-ASY-001.md`)

**【强制】** 运行在 `asyncio` 事件循环中的协程在等待点收到取消信号（`asyncio.CancelledError`）时，**必须**通过 `try...finally` 或 `async with` 完成已申请资源的必要释放，并让 `asyncio.CancelledError` 继续向上传播，**严禁**在业务协程中吞掉 `CancelledError` 并伪装为正常返回。

具体要求：

1. **资源释放放进 `finally` / `async with`**：保证正常完成、业务异常与任务取消三条路径都能确定归还连接、信号量、文件句柄或内存槽位；
2. **捕获 `CancelledError` 时末尾必须 `raise`**：仅当需要在取消路径额外记录取消事件或触发补偿回滚时才显式编写 `except asyncio.CancelledError:`，且处理完毕必须原样重新抛出 `raise`；
3. **测试取消行为应确定性同步**：编写异步取消测试时，使用 `asyncio.Event` 等确定性握手原语确认任务确实已进入预期等待点后再调用 `task.cancel()`，避免依赖脆弱的 `asyncio.sleep(...)` 竞态时序。

**适用边界与例外**

1. **调度方收尾**。可以接收自己取消的子任务的取消结果，但必须让调度方自身收到的取消继续传播。`Task.cancelling()` 表示尚未抵消的取消请求数，不能证明来源。收尾时可用 `await asyncio.gather(worker, return_exceptions=True)` 并逐项检查结果，调用方自身被取消时仍向上传播。
2. **`asyncio.timeout()` 的边界转换**：`async with asyncio.timeout(5.0):` 内部会先向块内注入 `CancelledError`，待块内传播出该上下文边界后，由 `timeout` 管理器自身将其转换为 `TimeoutError`（前提恰恰是块内协程没有提前吞掉 `CancelledError`！）。
3. **清理阶段本身包含异步 `await`**：若 `finally` 中的资源关闭（如发送网络关闭帧）需要 `await`，必须设定有界超时防止清理挂死，避免无界阻塞停机。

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
- Test: `tests/test_rule_py_asy_001.py#test_timeout_cancels_started_child_releases_slot_and_allows_reuse`

### PY-ASY-002: 异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞

- **English Title**: Bound Both Active Concurrency and Created Task Count in Async Batches; Avoid Event-Loop Blocking
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第14章 异步编程与结构化并发
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下需要对大批量或流式输入发起异步并发处理的 `asyncio` 任务管道。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Recognize that `asyncio.Semaphore` alone only caps critical-section concurrency without limiting pre-created task count; pair fixed workers inside `asyncio.TaskGroup` with a bounded `asyncio.Queue` for backpressure. Abort and drain the batch on cancellation or failure. Retaining all results costs O(N).


**正式条款** (`handbook/rules/PY-ASY-002.md`)

**【推荐】** 批量异步处理不确定规模的输入流时，应同时控制**并发执行槽位**与**已创建的协程/任务总数**：使用固定数量 Worker 配合有界 `asyncio.Queue(maxsize=...)` 与 `asyncio.TaskGroup` 形成背压，并在异步路径中避免直接调用阻塞 I/O 或重 CPU 计算（必要时经 `asyncio.to_thread` / 进程池卸载）。

**适用边界与例外**

1. **明确小规模固定集合**：例如对 2–10 个独立下游并发聚合查询，直接使用 `TaskGroup` 即可，不必强行引入生产者-消费者队列。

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

### PY-ASY-003: 异步超时应用 asyncio.timeout 并区分超时与外部取消

- **English Title**: Use asyncio.timeout for Async Deadlines and Distinguish Timeout from External Cancellation
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第14章 异步编程与结构化并发
- **Scope**: `Python 3.11–3.15` | **Applicability**: Python 3.11+ 的异步调用设期限时；无期限长连接靠心跳和空闲超时，不套总期限。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Wrap awaits with asyncio.timeout; use timeout.expired() or a dedicated exception to tell your own deadline from an inner TimeoutError, and let external cancellation propagate.


**正式条款** (`handbook/rules/PY-ASY-003.md`)

**【推荐】** 异步超时应用 asyncio.timeout 并区分超时与外部取消。

1. 异步操作设期限用 `async with asyncio.timeout(...)`（3.11+），不用手写竞速任务拼超时。
2. 捕获时别只看异常类型：被等待的代码自己也可能抛 `TimeoutError`，光凭类型分不清是不是自家期限到了。用 `timeout.expired()` 核对，或像正例那样把自家期限转成专用异常（如 `DeadlineExceededError`）；`CancelledError` 是调用方取消，必须向上传播（见 PY-ASY-001），不吞成超时处理。
3. 超时预算逐层递减：外层期限要留足内层预算：串行内层按耗时求和，并行子任务按最慢的一个算留余量，不让内层先把外层耗光。

**适用边界与例外**

1. 低于 3.11 的环境不在本条作用域内；确需 `wait_for` 时另行核对取消语义差异。
2. 无期限的长连接靠心跳与空闲超时管理，不套总期限。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether a caught CancelledError is your own timeout or external cancellation, nor how budgets nest.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#fetch_with_deadline` — fetch_with_deadline wraps the wait in asyncio.timeout; its own expiry raises DeadlineExceededError while inner TimeoutError and external cancellation propagate untouched.
- Compliant: `examples/patterns/extended_rules.py#nested_deadline_budget` — Inner budgets must fit inside the outer one.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#fetch_no_deadline_unsafe` — fetch_no_deadline_unsafe waits forever on a stuck peer, hanging shutdown along with it.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#inner_budget_unsafe` — Counterexample for PY-ASY-003: each inner gets the whole budget.
- Test: `tests/test_extended_rules.py#test_py_asy_003_timeout_distinguished`

### PY-NET-001: 外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试

- **English Title**: Enforce Per-Call Timeouts and Monotonic Total Budgets; Never Blindly Retry Non-Idempotent Writes on Unknown Outcome
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第15章 网络请求与外部调用
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有发起外部 HTTP/HTTPS、RPC 或第三方服务调用的同步与异步客户端适配层。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Bound attempts and jittered backoff by a monotonic deadline. After any uncertain order write, retry only if the server guarantees replay for the same scope, key and payload throughout the retry window. Keep it pending until authoritative reconciliation or confirmed success.


**正式条款** (`handbook/rules/PY-NET-001.md`)

**【强制】** 所有外部网络调用**必须**设置显式单次超时并受单调时钟整体超时预算（`deadline`）约束；错误重试必须区分错误类别与幂等前提：

1. **已知永久拒绝**。停止发送。若此前已经有未决写入，当前拒绝不能推翻较早一次可能的成功。
2. **订单写入结果未知**。读取超时、发送后断线或缺少有效回执时转入待对账。只有服务端在整个重试窗口保证同作用域、同键、同载荷安全重放，才可在预算内重试。仅生成一个键不满足条件。后续失败或耗尽预算都要保留未知状态，直至取得权威回执或核对结果。
3. **确认未生效的瞬时故障**。所有尝试都已确定未生效时，可以按剩余预算有限退避重试。单次超时与含抖动的退避都要受剩余时间约束。

**适用边界与例外**

1. **只读请求与重放窗口**。安全读取可在预算内对瞬时故障有限重试。遵守 `Retry-After`，若等不起就停止。`429` 和 `503` 不能证明订单未落库。服务端重放窗口已过或载荷已变时，改走查单，不能换键再发。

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
- Test: `tests/test_order_workflow.py#test_receipt_loss_reconcile_and_safe_replay`
- Test: `tests/test_order_workflow.py#test_empty_receipt_is_unresolved`

### PY-NET-002: HTTP 客户端应复用会话与连接池并显式配置池上限

- **English Title**: Reuse HTTP Sessions and Connection Pools with Explicit Limits
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第15章 网络请求与外部调用
- **Scope**: `Python 3.11–3.15` | **Applicability**: 长期运行服务里调 HTTP 的地方；一次性脚本可单请求单客户端，多租户隔离分池要设总上限。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Create one client/session per service with pool limits and timeouts; do not create a client per request.


**正式条款** (`handbook/rules/PY-NET-002.md`)

**【推荐】** HTTP 客户端应复用会话与连接池并显式配置池上限。

1. HTTP 客户端/会话按服务单例复用，连接池与 TLS 会话靠复用摊薄成本，复用也避免反复做 DNS 解析（主流客户端本身不缓存 DNS）；禁止每请求新建客户端。
2. 池上限、连接超时、读取超时显式配置（超时总则见 PY-NET-001），池打满行为（等待/报错）写明。上限须是正整数，`True` 这类 bool 冒充的 1 直接拒绝。
3. 客户端生命周期与应用一致，关停时显式关闭释放连接。

**适用边界与例外**

1. 一次性脚本可单请求单客户端。
2. 多租户隔离要求分池时按租户建池并设总上限。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot tell whether clients are recreated per request or whether pool limits match downstream capacity.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#ClientPoolConfig` — ClientPoolConfig makes max_connections an explicit positive bound instead of an unmanaged default.
- Compliant: `examples/patterns/extended_rules.py#SharedHttpClient` — One client reused for the application's life.
- Compliant: `examples/patterns/extended_rules.py#PoolExhaustedError` — Pool is full and the configured policy is to error.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#pool_config_unbounded_unsafe` — pool_config_unbounded_unsafe leaves the pool bound unset — effectively unbounded, so a slow downstream piles up connections.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#new_client_per_request_unsafe` — Counterexample for PY-NET-002: fresh client (and handshake) per call.
- Test: `tests/test_extended_rules.py#test_py_net_002_pool_limits`

### PY-DBT-001: 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态

- **English Title**: Ensure Multi-Step Database Writes Roll Back Completely on Failure and Verify Final Persisted State
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下所有包含多条关联写入（如主表与明细表）的关系型数据库持久化用例与事务集成测试。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Execute dependent multi-step database writes inside a single explicit atomic transaction that rolls back completely on any failure, always close connections deterministically (note that `with sqlite3.connect(...)` does NOT close the connection), and verify final persisted state via an independent connection.


**正式条款** (`handbook/rules/PY-DBT-001.md`)

**【强制】** 当单个业务用例需要对关系型数据库执行多条存在一致性依赖的写入操作（例如写入订单主表与多条订单明细）时，**必须**将全部关联写入纳入同一个显式原子事务边界内，在任意步骤失败时完整执行回滚，并确保数据库连接在正常与异常路径下都确定释放。

同时必须遵守三项配套工程纪律：

1. **禁止在子步骤中提前零散 `commit()`**：事务的开启、提交与回滚由业务用例编排边界统一拥有；
2. **区分“结束事务”与“关闭连接”**：标准库 `sqlite3` 中 `with sqlite3.connect(...) as conn:` **只提交或回滚事务，不会关闭连接**，必须配合 `contextlib.closing(conn)` 或外层 `try...finally: conn.close()` 确保释放文件与连接资源；
3. **测试事务原子性必须用独立连接读盘验证**：验证正常提交与中途失败回滚时，应在事务结束并关闭写连接后，新开一条**独立连接**查询最终持久化状态，证明成功数据完整可见、失败回滚零半完成脏行。

**适用边界与例外**

补货单的幂等入口在写入前校验整单。验证回滚时直接调用原子写入函数，让第二行的 0 箱触发数据库 `CHECK (boxes > 0)`。此时主表和第一行已经执行插入。核对错误码 `SQLITE_CONSTRAINT_CHECK`，再用独立连接直查两张表均为空，最后用同一单号重试。只测入口拒绝无法证明中途回滚。

1. **严禁将 SQLite 行为直接外推为其他数据库保证**：SQLite 采用库级单写锁且不同编译构建的外键默认状态不尽一致（需每连接在无活动事务时显式 `PRAGMA foreign_keys = ON` 并读回确认等于 `1`）；PostgreSQL、MySQL（InnoDB）等客户端-服务器数据库在 MVCC 隔离级别、行锁/间隙锁、DDL 隐式提交（如 MySQL DDL 会触发隐式提交）及连接池超时方面与 SQLite 存在本质差异。使用这些数据库的生产服务必须在目标同款数据库上额外执行集成验证。
2. **仅面向 Python 3.12+ 项目的 `sqlite3` 外键与 `autocommit=False` 初始化顺序**：如果项目最低版本已升至 `>=3.12` 并准备使用 PEP 249 事务模式，**不要**先用 `sqlite3.connect(db_path, autocommit=False)` 建连后再执行 `PRAGMA foreign_keys = ON`（此时连接已处于活动事务 `in_transaction == True`，SQLite 会静默忽略外键 PRAGMA，开关保持原值，可能为 `0` 或 `1`）。正确顺序是先在无活动事务状态下（例如 `autocommit=True`）执行 `PRAGMA foreign_keys = ON` 并读回验证等于 `1`，再切换 `conn.autocommit = False`（完整实现与回归测试见 PY-DBT-002）。
3. **跨独立批次或有意落盘审计回执的场景**：若业务契约明确要求记录一条“拒绝/审计回执”并在拒绝主操作的同时持久化该回执（或大批量导入按固定批次分段提交以便断点续传），应将每段原子边界设计为独立的显式事务，并保证重跑幂等，而不是把失败半成品留在主业务表中。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy can verify whether dependent SQL writes share a single atomic transaction, roll back cleanly on failure, or properly close `sqlite3.Connection` handles.
- Isolated SQLite tests prove local transaction orchestration on SQLite only and must not be extrapolated as concurrency or isolation-level guarantees for PostgreSQL or MySQL.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/sqlite_transactions.py#save_replenishment_order_atomic` — Uses `contextlib.closing` for deterministic closing and explicit `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` across order header and all line items, rolling back completely on any error.
- Compliant: `examples/patterns/sqlite_transactions.py#read_persisted_order_snapshot` — Reads both tables independently of the writer, rejecting invalid text or box counts and retaining orphan lines for inspection.
- Compliant: `examples/patterns/sqlite_transactions.py#reserve_inventory` — Roll back the entire reservation on a shortage.
- Compliant: `examples/patterns/sqlite_transactions.py#_insert_order` — Both write paths bind the frozen values in a single transaction.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#save_replenishment_order_partial_commit` — Commits after inserting the header and each line item, leaving an orphaned order header and first line persisted when the second line violates `CHECK (boxes > 0)`.
- Test: `tests/test_rule_py_dbt_001.py#test_compliant_atomic_order_commit_persists_header_and_all_lines`
- Test: `tests/test_rule_py_dbt_001.py#test_compliant_atomic_order_rolls_back_completely_when_second_line_fails`
- Test: `tests/test_rule_py_dbt_001.py#test_counterexample_partial_commit_leaves_corrupt_orphan_rows`
- Test: `tests/test_rule_py_dbt_001.py#test_a4_primary_key_conflict_rolls_back_and_preserves_existing_order`
- Test: `tests/test_order_workflow.py#test_stock_race_and_multi_line_rollback`
- Test: `tests/test_rule_py_dbt_001.py#test_atomic_writer_rejects_invalid_input`
- Test: `tests/test_rule_py_dbt_001.py#test_new_table_rejects_invalid_boxes_even_with_direct_sql`
- Test: `tests/test_order_workflow.py#test_invalid_order_text_cannot_create_or_replay`
- Test: `tests/test_rule_py_dbt_001.py#test_atomic_order_preserves_unicode_and_bytes_like_text`

### PY-DBT-002: 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认

- **English Title**: Enforce Uniqueness and Idempotency via Database Constraints and Verify SQLite `PRAGMA foreign_keys` Outside Active Transactions
- **Level**: Mandatory (`【强制】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 适用于 Python 3.11 至 3.15 下依赖关系型数据库维护唯一性、外键参照完整性与重复提交幂等裁决的持久化层。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P1` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Validate one immutable request snapshot before writing. Validate the original order number, creator, SKUs and counts on input and readback. Compare text exactly and preserve line order. Reject invalid data and conflicting replays without mutation. Rely on database `PRIMARY KEY`/`UNIQUE` and foreign-key constraints rather than racy pre-SELECTs; for SQLite, execute `PRAGMA foreign_keys = ON` ONLY while `in_transaction` is `False` (before switching `autocommit=False` on Python 3.12+) and read back `1` to confirm enforcement.


**正式条款** (`handbook/rules/PY-DBT-002.md`)

**【强制】** 业务唯一性、参照完整性与重复提交幂等必须由数据库 `PRIMARY KEY` / `UNIQUE` 与外键约束兜底（不可仅靠应用层先 `SELECT` 再 `INSERT`）；当重复提交命中既有幂等键时，**必须**比对核心业务载荷，同键同参返回原结果，同键异参显式拒绝并保持原记录不变。

写入前必须校验请求，写入和重放比对使用同一份不可变快照。读回的核心字段也要按契约校验。任一侧数据不合规时，拒绝请求并保留原记录，禁止通过有损转换判定相等或在重放时补写明细。

使用标准库 `sqlite3` 时，**必须**遵守以下外键初始化纪律：

1. 不依赖不同平台 SQLite 构建的默认外键开关状态；
2. 仅在 `conn.in_transaction == False`（无活动事务）时执行 `PRAGMA foreign_keys = ON`，并立即读回 `PRAGMA foreign_keys` 确认值为 `1`；
3. 在仅面向 Python `3.12+` 并选用 PEP 249 `autocommit=False` 的代码中，**必须**先以 `autocommit=True` 建连、执行并读回 `PRAGMA foreign_keys == 1` 后，再切换 `conn.autocommit = False`（Python `3.11` 不得传入不支持的 `autocommit` 参数）。

**适用边界与例外**

本样板的订单号、创建人和 SKU 必须是非空、非纯空白、无代理项的 Unicode 文本。保留首尾空白、大小写和原始字符序列。箱数按 PY-VAL-001 接受 1 至 1,000,000 的内置整数。请求或匹配到的存量字段不合规时抛出 `ValueError`，合法载荷与原单不同才抛出 `IdempotencyConflictError`。

SQLite 可能把整数订单号 `19` 存成文本 `"19"`。单凭已存文本无法追溯提交时的类型，必须在绑定参数前校验。新表检查 `typeof(boxes)` 和范围，但 SQLite 可能在检查前把输入转成整数。已存为整数 1 的值无法反推出调用者是否传过 `True`，因此提交前仍要校验原值。建表语句也不会替既有表补上约束。若已有同单号明细却缺少主表，插入主表不会触发键冲突。样板在事务内发现这类残留就回滚，保留现场供核查。

1. **禁止将 SQLite 行为外推至 PostgreSQL / MySQL**：本规则的 `PRAGMA foreign_keys` 初始化顺序专属于 SQLite；PostgreSQL、MySQL（InnoDB）等生产数据库需在对应目标库上独立验证外键、隔离级别与唯一索引并发冲突语义。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Neither Ruff nor mypy detects silent no-op `PRAGMA foreign_keys = ON` inside active SQLite transactions or verifies database-enforced idempotency conflicts.
- Static checks cannot establish storage classes or lossless readback. SQLite behavioral tests prove SQLite semantics only and must not be extrapolated to PostgreSQL or MySQL.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/sqlite_transactions.py#open_sqlite_foreign_keys_verified` — Enables `PRAGMA foreign_keys = ON` outside any active transaction and reads back `1` (3.11–3.15 compatible; sibling helper covers 3.12+ PEP 249 order).
- Compliant: `examples/patterns/sqlite_transactions.py#submit_order_idempotent_sqlite` — Enforces idempotency via DB PRIMARY KEY: identical replays return persisted state while payload mismatches raise `IdempotencyConflictError`.
- Compliant: `examples/patterns/sqlite_transactions.py#read_persisted_order_detail` — Check both stored keys and validate the raw creator, SKUs and counts. Never stringify bytes or truncate a REAL count.
- Compliant: `examples/patterns/sqlite_transactions.py#_order_text` — Validate nonblank Unicode order numbers and creators without rewriting their spelling.
- Counterexample / Violation: `fixtures/counterexamples/stage2_rule_gaps.py#enable_sqlite_fk_inside_active_tx_bug` — Explicitly starts with foreign keys OFF and attempts to enable them inside BEGIN, leaving foreign keys disabled (`0`) and allowing orphan child inserts.
- Test: `tests/test_rule_py_dbt_001.py#test_a1_sqlite_foreign_key_ordering_and_enforcement`
- Test: `tests/test_rule_py_dbt_001.py#test_a1_counterexample_pragma_foreign_keys_inside_active_tx_is_ignored`
- Test: `tests/test_rule_py_dbt_001.py#test_py_dbt_002_idempotent_submission_same_vs_conflicting_payload`
- Test: `tests/test_rule_py_dbt_001.py#test_fk_enabled_cannot_be_disabled_inside_transaction`
- Test: `tests/test_order_workflow.py#test_persist_and_compare_one_payload_snapshot`
- Test: `tests/test_order_workflow.py#test_invalid_boxes_cannot_create_or_replay_an_order`
- Test: `tests/test_order_workflow.py#test_invalid_stored_boxes_block_readback_and_replay`
- Test: `tests/test_order_workflow.py#test_concurrent_order_replay_requires_same_creator_and_ordered_lines`
- Test: `tests/test_order_workflow.py#test_order_submission_never_adopts_orphan_lines`
- Test: `tests/test_order_workflow.py#test_invalid_order_text_cannot_create_or_replay`
- Test: `tests/test_order_workflow.py#test_invalid_stored_text_blocks_both_readers_and_replay`
- Test: `tests/test_order_workflow.py#test_sql_equality_does_not_validate_stored_order_numbers`
- Test: `tests/test_order_workflow.py#test_real_text_round_trips_without_normalization`

### PY-DBT-003: 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序

- **English Title**: Queries Should Use Indexes and Avoid N+1: Batch Fetch, Select Needed Columns, Stable Ordering
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 查数据库的热点路径：列表拼关联数据、分页、导出；小字典表全量进内存和一次性修复脚本是例外。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Batch related lookups with IN/joins, verify plans for hot queries, and paginate with a unique stable sort key.


**正式条款** (`handbook/rules/PY-DBT-003.md`)

**【推荐】** 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序。

1. 循环里逐条查关联数据（N+1）应改为一次批量查询（`IN`/JOIN）后在内存组装；ORM 场景显式预加载。
2. 热点查询用 `EXPLAIN` 核对执行计划（小表或低选择性列全表扫描本就是对的计划，不必硬走索引）；只查所需列，禁止无界 `SELECT *` 拉回大字段再丢弃。
3. 分页与导出查询带唯一稳定排序键，避免翻页重漏；大表扫描类任务走离线或分批游标。

**适用边界与例外**

1. 小字典表全量加载进内存可接受，写明规模上界。
2. 一次性数据修复脚本可全表扫描，但须限速并避开高峰。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot count queries actually issued at runtime or whether the plan uses an index under real data distribution.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#fetch_names_batched` — fetch_names_batched fetches all names for a batch of ids in one IN query, then assembles a dict in memory.
- Compliant: `examples/patterns/extended_rules.py#recent_users` — Only needed columns, stable order, bounded rows.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#fetch_names_n_plus_1_unsafe` — fetch_names_n_plus_1_unsafe queries once per id in a loop, so round trips and latency grow linearly with the batch.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#recent_users_unsafe` — Counterexample for PY-DBT-003: SELECT * with no order and no bound.
- Test: `tests/test_extended_rules.py#test_py_dbt_003_batched_fetch`

### PY-DBT-004: 数据库迁移应可回滚或向前修复，结构变更走 expand-contract

- **English Title**: Migrations Must Be Reversible or Forward-Fixable; Use Expand-Contract for Schema Changes
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 已上线数据库的结构变更：改名、删列、拆表；还没上线的表随便调整，不归这条管。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Add nullable/new structures first, backfill, switch reads, then contract; every migration states rollback or forward-fix.


**正式条款** (`handbook/rules/PY-DBT-004.md`)

**【推荐】** 数据库迁移应可回滚或向前修复，结构变更走 expand-contract。

1. 结构变更分步：先加新列/新表（expand），双写或回填，切换读路径，确认无旧调用后再删旧结构（contract）；禁止一步到位改名/删列与新代码同批上线。
2. 每个迁移写明回滚方式或向前修复方案，并评估锁表时长与数据量；大表变更用在线工具或分批。
3. 迁移脚本幂等或有版本记录，重复执行不重复改数据；上线前在类生产数据量副本演练。

**适用边界与例外**

1. 未上线新表可直接调整；已确认无消费者的结构可加速 contract，但须留调用量证据。
2. 紧急修复可走向前修复，事后补迁移记录与复盘。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot judge which code versions run during a rolling deploy, how long backfill takes, or lock impact.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#migration_plan` — migration_plan splits a rename into add column, backfill with dual-write, switch reads, then drop the old column, with a failure stop point.
- Compliant: `examples/patterns/extended_rules.py#apply_migration_steps` — Idempotent migration runner with a version record.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#migration_plan_unsafe` — migration_plan_unsafe renames in place in the same release as new code, so old instances break during rolling deploy.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#rerun_migration_unsafe` — Counterexample for PY-DBT-004: every step re-runs, record or not.
- Test: `tests/test_extended_rules.py#test_py_dbt_004_expand_contract_order`

### PY-DBT-005: 缓存应有失效策略与容量上限，防穿透、击穿与雪崩

- **English Title**: Caches Need Invalidation, Capacity Bounds, and Protection against Penetration, Stampede, and Avalanche
- **Level**: Recommended (`【推荐】`) | **Chapter**: 第16章 数据库、事务与缓存一致性
- **Scope**: `Python 3.11–3.15` | **Applicability**: 给热点数据加缓存的时候：进程内缓存、Redis 之类都算；强一致读要么不走缓存要么读穿透校验。
- **Coverage**: `manual` | **Human Review Required**: `True`
- **AI Priority**: `P2` | **Routing card**: [05-agent-routing.md](./05-agent-routing.md)

**Rule Summary**: Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys.


**正式条款** (`handbook/rules/PY-DBT-005.md`)

**【推荐】** 缓存应有失效策略与容量上限，防穿透、击穿与雪崩。

1. 每份缓存写明失效方式：TTL、主动失效或版本键；不应使用无过期时间的进程内无界缓存。
2. TTL 加随机抖动防同批过期雪崩，抖动只向下（或以基准值为上限），别抖过新鲜度承诺；空结果短缓存防穿透；热点键并发回源用锁/单飞合并防击穿。基准 TTL 须为正数，负数和 0 直接拒绝。
3. 缓存键包含租户与版本维度，容量有上限并监控命中率；缓存不可用时降级回源而非报错（除强一致场景）。

**适用边界与例外**

1. 强一致读不走缓存或用读穿透校验，须写明一致性要求。
2. 进程内条目数有明确上限（如不超过数百条）且有重载机制的小字典缓存静态配置可无 TTL，但须有重载机制。

**Tool Support**:
- No static linter rule covers this business contract completely; verify via runtime code, behavioral tests, and review.

**Blind Spots (Must Check Manually / In Tests)**:
- Tools cannot see stampede pressure on hot keys or whether the invalidation policy matches freshness requirements.

**Canonical Examples & Tests (Reference Paths)**:
- Compliant: `examples/patterns/extended_rules.py#ttl_with_jitter` — ttl_with_jitter jitters TTL downward by up to 20% so keys written together spread out without ever outliving the freshness bound.
- Compliant: `examples/patterns/extended_rules.py#BoundedTtlCache` — Capacity-bounded cache with negative caching.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#ttl_fixed_unsafe` — ttl_fixed_unsafe gives every key the same fixed TTL, so a warmed batch expires at once and stampedes the database.
- Counterexample / Violation: `fixtures/counterexamples/extended_rules.py#UnboundedCacheUnsafe` — Counterexample for PY-DBT-005: no expiry, no capacity, no negative TTL.
- Test: `tests/test_extended_rules.py#test_py_dbt_005_ttl_jitter_spreads_expiry`
