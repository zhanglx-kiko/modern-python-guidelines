# PY-NET-001 外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试

## 规则元数据

```toml
id = "PY-NET-001"
title_zh = "外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试"
title_en = "Enforce Per-Call Timeouts and Monotonic Total Budgets; Never Blindly Retry Non-Idempotent Writes on Unknown Outcome"
level = "mandatory"
level_zh = "强制"
chapter_number = 15
chapter_zh = "第15章 网络请求与外部调用"
chapter_en = "Chapter 15 · Networking and External Calls"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有发起外部 HTTP/HTTPS、RPC 或第三方服务调用的同步与异步客户端适配层。"
applicability_en = "Applies across Python 3.11–3.15 to outbound HTTP/RPC/third-party service clients and retry wrappers."
summary_en = "Bound attempts and jittered backoff by a monotonic deadline. After any uncertain order write, retry only if the server guarantees replay for the same scope, key and payload throughout the retry window. Keep it pending until authoritative reconciliation or confirmed success."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断某个外部写入接口是否具备服务端幂等键保护，也无法校验整体超时预算与退避策略是否符合 SLA。",
  "本仓库示例基于离线协议桩与可注入时钟验证策略逻辑，真实网络抖动与下游幂等协议需在集成环境中另行验证。",
]
not_covered_en = [
  "Neither Ruff nor mypy can determine whether a remote endpoint enforces idempotency keys or whether retry budgets match SLA requirements.",
  "Repository tests verify policy logic with offline protocol stubs and injectable clocks; live network/TLS behavior requires integration testing.",
]

[[examples.compliant]]
path = "examples/patterns/concurrency_and_net.py"
symbol = "submit_order_with_policy"
description_zh = "结合单次超时、单调整体预算、永久错误快速失败与无幂等键读取超时即停止（返回 `unknown_pending_reconcile`）的策略包装。"
description_en = "Enforces per-call timeout, overall monotonic budget, no retry on permanent rejection, and pending reconciliation unless replay is safe and confirmed."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "blind_retry_on_read_timeout_bug"
description_zh = "对无幂等键保护的写接口在 `GatewayReadTimeoutError` 后盲目自动重试，造成重复下单/重复扣款风险。"
description_en = "Blindly retries a non-idempotent write after `GatewayReadTimeoutError`, risking duplicate side effects."

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_net_001_timeout_budget_and_non_idempotent_read_timeout_guard"
description_zh = "使用离线模拟网关与可注入时钟验证无幂等键超时停重、服务端保证幂等时安全重试、永久错误零重试及总预算熔断。"

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_net_001_uncertainty_survives_later_failures"
description_zh = "同键同载荷重放、抖动、剩余超时及未知结果保持。"

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_net_001_reject_invalid_policy_before_dispatch"
description_zh = "拒绝非法次数和非有限参数，确认未调用网关。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_receipt_loss_reconcile_and_safe_replay"
description_zh = "先在 SQLite 提交再丢回执，对照待对账与安全重放。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_empty_receipt_is_unresolved"
description_zh = "空白回执不能作为确认成功的依据。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/concurrency_and_net.py"
kind = "lingxiao-decision"
verified_date = "2026-12-18"
note_zh = "订单重放范围、回执判据与待对账状态属于本样例协议。"

[[sources]]
title = "RFC 9110 — HTTP Semantics (Safe & Idempotent Methods, Section 9.2)"
url = "https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2"
kind = "tool-docs"
verified_date = "2026-12-17"
note_zh = "HTTP 标准严格区分安全方法、幂等方法与非幂等写方法的重放语义。"

[[sources]]
title = "Python 3.15 Standard Library — time.monotonic"
url = "https://docs.python.org/3.15/library/time.html#time.monotonic"
kind = "python-stdlib-docs"
verified_date = "2026-12-17"
note_zh = "使用单调时钟管控端到端整体截止预算。"
[agent]
priority = 1
trigger_terms = ["第15章 网络请求与外部调用", "PY-NET-001", "外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试", "网络重试", "结果未知", "请求超时", "幂等重放", "重试预算", "HTTP 写入", "接口调用超时", "请求挂住不动", "超时要不要重试", "失败自动重试", "重试会不会重复", "request timed out", "HTTP 请求 timeout", "网络调用 retry", "timeout 重试预算"]
preflight_zh = ["确认单次超时、整体预算、重试次数和下游幂等协议。", "区分确知未发送、明确拒绝、已成功和结果未知四种状态。"]
required_evidence_zh = ["运行隔离验证，注入超时、连接失败、明确拒绝和结果未知，并核对单调预算。", "验证重试仅在同作用域、同键、同载荷可重放且有查单或对账路径时发生。"]
stop_conditions_zh = ["结果未知且没有权威回执、查单、幂等或对账依据时停止重试。", "只凭后续失败或日志推断前一次未成功时不得宣称安全。"]
human_decision_zh = ["需要改变重试、幂等、对账或外部写入策略时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 所有外部网络调用**必须**设置显式单次超时并受单调时钟整体超时预算（`deadline`）约束；错误重试必须区分错误类别与幂等前提：

1. **已知永久拒绝**。停止发送。若此前已经有未决写入，当前拒绝不能推翻较早一次可能的成功。
2. **订单写入结果未知**。读取超时、发送后断线或缺少有效回执时转入待对账。只有服务端在整个重试窗口保证同作用域、同键、同载荷安全重放，才可在预算内重试。仅生成一个键不满足条件。后续失败或耗尽预算都要保留未知状态，直至取得权威回执或核对结果。
3. **确认未生效的瞬时故障**。所有尝试都已确定未生效时，可以按剩余预算有限退避重试。单次超时与含抖动的退避都要受剩余时间约束。

---

## 设计理由

1. **读取超时不代表服务端失败**：请求载荷可能已送达服务端并完成写库，只是响应回包超时；此时对非幂等 `POST` 自动重试会直接制造重复扣款或双倍订单。
2. **防止重试放大拖垮 SLA**：无整体预算约束的“3 次重试 × 10 秒单次超时”会悄悄把接口延迟拉长到 30 秒以上并引发上游级联超时。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `blind_retry_on_read_timeout_bug`）。对没有 `idempotency_key` 的写请求发生读取超时后直接循环重发。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#blind_retry_on_read_timeout_bug -->
```python
def blind_retry_on_read_timeout_bug(
    gateway: OrderGateway,
    req: SubmitOrderRequest,
    *,
    max_attempts: int = 3,
) -> int:
    """Counterexample for PY-NET-001: blindly retries non-idempotent write after timeout."""
    attempts = 0
    while attempts < max_attempts:
        attempts += 1
        try:
            gateway.submit(req, timeout_seconds=5.0)
            return attempts
        except GatewayReadTimeoutError:
            continue
    return attempts
```

---

## 合规正例

网关按协议区分确知未生效、已发送但结果未知、明确拒绝与已确认成功。只有确知未生效才可按瞬时故障处理。`429`、`503` 本身不能证明写入未发生。写入结果未知后，只有服务端在整个重试窗口内保证同作用域、同键、同载荷重放，并且键符合本例非空可见 ASCII 约定，才能重复发送。后续超时、拒绝、退避或预算耗尽都保留待对账状态，直至取得权威成功回执。

单次超时取配置上限和剩余预算的较小值。网关须实际执行超时，调用侧不能强制中断阻塞的同步函数。退避用非负基数加 `[0, 基数]` 的抖动，睡前和下一次发送前都检查剩余时间。零基数仅用于无需等待的受控场景。

源码位置：[`examples/patterns/concurrency_and_net.py`](../../examples/patterns/concurrency_and_net.py)（函数 `submit_order_with_policy`）。

<!-- sync-code: examples/patterns/concurrency_and_net.py#submit_order_with_policy -->
```python
def submit_order_with_policy(
    gateway: OrderGateway,
    req: SubmitOrderRequest,
    *,
    per_call_timeout_seconds: float,
    total_budget_seconds: float,
    max_attempts: int = 3,
    backoff_seconds: float = 0.1,
    server_guarantees_replay: bool = False,
    jitter_fn: Callable[[float], float] = _jitter,
    clock: Callable[[], float] = time.monotonic,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> SubmitOrderOutcome:
    """Budget dispatches. The gateway must enforce each timeout and classify delivery.

    PY-NET-001. The server guarantee covers the same key, scope and frozen
    payload for the full retry window. Only a confirmed receipt clears doubt.
    """
    if type(max_attempts) is not int or max_attempts < 1:
        raise ValueError("max_attempts must be a positive integer")
    if (
        isinstance(per_call_timeout_seconds, bool)
        or not math.isfinite(per_call_timeout_seconds)
        or per_call_timeout_seconds <= 0
    ):
        raise ValueError("per-call timeout must be finite and positive")
    if (
        isinstance(backoff_seconds, bool)
        or not math.isfinite(backoff_seconds)
        or backoff_seconds < 0
    ):
        raise ValueError("backoff must be finite and non-negative")

    budget = DeadlineBudget.start(total_budget_seconds, clock=clock)
    key = req.idempotency_key
    replay_safe = (
        server_guarantees_replay is True
        and isinstance(key, str)
        and bool(key)
        and all("!" <= ch <= "~" for ch in key)
    )
    attempts = 0
    unknown = False
    reason = "attempt limit reached"
    while attempts < max_attempts:
        remaining = budget.remaining_seconds()
        if remaining <= 0:
            reason = "deadline reached"
            break
        attempts += 1
        try:
            receipt = gateway.submit(
                req, timeout_seconds=min(per_call_timeout_seconds, remaining)
            )
        except PermanentClientError:
            if not unknown:
                return SubmitOrderOutcome(
                    SubmitStatus.PERMANENT_FAILURE, attempts, reason="request rejected"
                )
            reason = "later rejection did not resolve prior write"
            break
        except GatewayReadTimeoutError:
            unknown = True
            if not replay_safe:
                reason = "no safe replay agreement"
                break
        except TransientGatewayError:
            pass  # This attempt was not applied. Do not reset prior uncertainty.
        else:
            if not receipt.strip():
                unknown = True
                reason = "missing authoritative receipt"
                break
            return SubmitOrderOutcome(
                SubmitStatus.SUCCEEDED, attempts, receipt_id=receipt
            )

        if attempts == max_attempts:
            break
        jitter = jitter_fn(backoff_seconds)
        delay = backoff_seconds + jitter
        if not math.isfinite(delay) or not 0 <= jitter <= backoff_seconds:
            reason = "invalid jitter or delay"
            break
        if budget.remaining_seconds() <= delay:
            reason = "insufficient budget for backoff"
            break
        if delay:
            sleep_fn(delay)

    status = (
        SubmitStatus.UNKNOWN_PENDING_RECONCILE
        if unknown
        else SubmitStatus.BUDGET_EXHAUSTED
    )
    return SubmitOrderOutcome(status, attempts, reason=reason)
```

---

## 适用边界与例外

1. **只读请求与重放窗口**。安全读取可在预算内对瞬时故障有限重试。遵守 `Retry-After`，若等不起就停止。`429` 和 `503` 不能证明订单未落库。服务端重放窗口已过或载荷已变时，改走查单，不能换键再发。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_empty_receipt_is_unresolved`](../../tests/test_order_workflow.py) 空白回执不能作为确认成功的依据。

- [`test_receipt_loss_reconcile_and_safe_replay`](../../tests/test_order_workflow.py) 先在 SQLite 提交再丢回执，对照待对账与安全重放。

- [`test_py_net_001_uncertainty_survives_later_failures`](../../tests/test_stage3_concurrency_and_net.py) 验证同键同载荷重放、抖动、剩余超时及未知结果保持。
- [`test_py_net_001_reject_invalid_policy_before_dispatch`](../../tests/test_stage3_concurrency_and_net.py) 验证拒绝非法次数和非有限参数，确认未调用网关。

- [`tests/test_stage3_concurrency_and_net.py`](../../tests/test_stage3_concurrency_and_net.py)（`test_py_net_001_timeout_budget_and_non_idempotent_read_timeout_guard`）：覆盖非幂等读取超时禁止重试、有服务端幂等保证时重试成功、永久错误零重试与总预算耗尽保护。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/concurrency_and_net.py)（`lingxiao-decision`，2026-12-18 核验）。订单重放范围、回执判据与待对账状态属于本样例协议。

- [RFC 9110 — HTTP Semantics Section 9.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2)（`tool-docs`，核验日期：`2026-12-17`）
- [Python 3.15 Standard Library — `time.monotonic`](https://docs.python.org/3.15/library/time.html#time.monotonic)（`python-stdlib-docs`，核验日期：`2026-12-17`）
