# PY-WEB-001 Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）

## 规则元数据

```toml
id = "PY-WEB-001"
title_zh = "Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）"
title_en = "Separate Web API Schemas and Distinguish HTTP `If-Match` Precondition Failures (`412`) from Business Conflicts (`409`)"
level = "recommended"
level_zh = "推荐"
chapter_number = 21
chapter_zh = "第21章 Web API 与框架实践"
chapter_en = "Chapter 21 · Web APIs and Framework Practices"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下实现条件更新（ETag / `If-Match`）、业务乐观锁与幂等键冲突裁决的 HTTP/REST Web API。"
applicability_en = "Applies across Python 3.11–3.15 to HTTP/REST APIs handling conditional writes (`If-Match`), optimistic version conflicts, and idempotency keys."
summary_en = "Separate HTTP request/response models from ORM entities; per RFC 9110, refuse writes and return `412 Precondition Failed` when strong `If-Match` comparison evaluates false (with the standard `2xx` exception when the exact state change already succeeded), while reserving `409 Conflict` for application-level version or idempotency-key payload conflicts."
verified_date = "2026-12-26"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判定 HTTP 路由是否按 RFC 9110 正确区分 `412 Precondition Failed` 与 `409 Conflict`，也无法验证请求/响应模型是否泄漏了内部 ORM 字段。",
  "独立集成套件核对 FastAPI 与 Django 的指定场景，未覆盖生产鉴权、真实网络和异步 SQLAlchemy 会话。",
]
not_covered_en = [
  "Neither Ruff nor mypy verifies RFC 9110 `412` vs `409` semantics or whether response DTOs omit private ORM fields.",
  "Separate FastAPI and Django integration checks exclude production authorization, network transport and asynchronous SQLAlchemy sessions.",
]

[[examples.compliant]]
path = "examples/patterns/security_and_web.py"
symbol = "evaluate_order_update_request"
description_zh = "准确区分 `If-Match` 不匹配（`412` 且零写入）、已确认先前成功的重放例外（`200` 且零写入）、同幂等键异参冲突（`409` 且零写入）与普通业务版本冲突（`409`）。"
description_en = "Distinguishes failed `If-Match` (`412`, 0 writes), already-succeeded replay (`200`, 0 writes), idempotency-key mismatch (`409`), and body version conflict (`409`)."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "evaluate_if_match_returns_409_bug"
description_zh = "将评估为假的 HTTP `If-Match` 前置条件错误映射为 `409 Conflict`，且忽略了已成功重放的 RFC 9110 标准例外。"
description_en = "Maps a false HTTP `If-Match` precondition to `409 Conflict` and ignores the RFC 9110 already-succeeded exception."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409"
description_zh = "逐场景验证 `412`、`200` 已成功重放例外、同键异参 `409`、业务版本 `409` 与正常匹配 `200` 写入决策。"

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_web_001_strong_lists_and_zero_write_decisions"
description_zh = "列表、弱标签、通配符、畸形输入与离线写入计数。"

[[sources]]
title = "RFC 9110 — HTTP Semantics (Sections 8.8.3.2 and 13.1.1 If-Match, Section 13.2.2, Section 15.5.10 409, Section 15.5.13 412)"
url = "https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1"
kind = "tool-docs"
verified_date = "2026-12-17"
note_zh = "RFC 9110 规定 `If-Match` 评估为假时禁止执行目标方法并返回 `412 Precondition Failed`，除非服务端可确认相同状态变更此前已成功反映在当前资源状态上。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Business Conflict 409 & Schema Separation"
ref = "handbook/chapters/21-web-apis-and-frameworks.md"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版 API 工程约定：请求体业务版本号冲突与同幂等键异参冲突返回 `409 Conflict`（属于应用契约设计，并非 HTTP 协议唯一强制规定）。"
[agent]
priority = 2
trigger_terms = ["PY-WEB-001", "Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）", "第21章 Web API 与框架实践", "HTTP API", "If-Match", "412", "409", "ETag", "幂等键冲突", "分页上限", "Web 路由", "请求响应模型分开", "乐观锁冲突", "版本冲突返回", "条件请求更新", "前置条件失败", "request response model"]
preflight_zh = ["区分请求、响应、持久化模型和认证授权边界。", "列出 If-Match、业务版本、幂等键同键异参和分页上限的状态码预期。"]
required_evidence_zh = ["运行隔离验证，验证 If-Match 失败零写入并返回 412，业务版本或同键异参冲突返回 409。", "核对认证、并发、分页、持久化终态和重复请求的独立状态。"]
stop_conditions_zh = ["认证授权、版本权威或写入结果未知且无对账路径时停止。", "只看 HTTP 响应而未核对持久化状态时不得宣称契约正确。"]
human_decision_zh = ["需要改变状态码、公共 API、幂等键或兼容响应时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** HTTP Web API 应将外部请求模型、外部响应模型与底层 ORM 持久化实体分离，并在并发控制与幂等写接口上遵循清晰的 HTTP 语义分层：

1. **HTTP 条件头 `If-Match` 评估为假（RFC 9110 §13.1.1 / §15.5.13）**：**禁止**执行本次写操作，应返回 **`412 Precondition Failed`**；
2. **标准已成功例外（RFC 9110 §13.1.1）**：当 `If-Match` 因前一次相同请求已成功而变得过期，且服务端能够确证本次重复请求的目标状态变更**此前已成功反映在当前资源上**时，允许返回 `2xx`（不再重复写入）而非 `412`；
3. **应用层业务版本冲突与幂等键同键异参冲突（团队 API 工程决策）**：在不使用条件头或涉及请求体 `expected_version` 失配、同 `Idempotency-Key` 提交不同业务载荷时，零写入并返回 **`409 Conflict`** 附带稳定机器可读错误码。

---

## 设计理由

1. **严格对齐 RFC 9110 协议分工**：`412` 表达 HTTP 条件请求头（`If-Match` / `If-Unmodified-Since`）未满足，网关与标准 HTTP 客户端依赖此状态码识别前置条件失效；而 `409` 表达应用层资源状态冲突。混用二者会破坏标准 HTTP 语义。
2. **明确区分协议规定与团队习惯**：对 `If-Match` 失败返回 `412`（含已成功重放例外）来自 RFC 9110 标准；而业务体版本号与同键异参冲突选用 `409 Conflict` 属于清晰的团队 API 契约实践，不包装为 HTTP 协议唯一规定。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `evaluate_if_match_returns_409_bug`）。把 `If-Match` 失败直接写成 `409` 且未区分已成功重放。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#evaluate_if_match_returns_409_bug -->
```python
def evaluate_if_match_returns_409_bug(
    current: OrderResourceState,
    req: OrderUpdateRequest,
) -> int:
    """Counterexample for PY-WEB-001 (A6): conflates failed ``If-Match`` with HTTP 409."""
    if req.if_match is not None and req.if_match != current.etag:
        return 409
    return 200
```

---

## 合规正例

本例处理已鉴权、资源存在、字段已合并且长度已受限的请求。`*` 匹配现存资源。列表中至少一个强标签与当前强 ETag 逐字相同才匹配，弱标签之间不构成强匹配。同文件的 `matches_existing_if_match` 保留引号内逗号，容忍空列表成员。整字段为空、混用星号和列表或语法损坏时，本接口返回 `400`。普通业务冲突先于条件求值处理。仅当同一调用方、同一资源的成功记录与请求键、载荷及当前状态相符时才重放成功。计数桩验证的是决策驱动的写入次数，真实存储仍需原子检查并更新。

源码位置：[`examples/patterns/security_and_web.py`](../../examples/patterns/security_and_web.py)（函数 `evaluate_order_update_request`）。

<!-- sync-code: examples/patterns/security_and_web.py#evaluate_order_update_request -->
```python
def evaluate_order_update_request(
    current: OrderResourceState,
    req: OrderUpdateRequest,
) -> HttpUpdateDecision:
    """PY-WEB-001. Decide for an authorized request and an existing order.

    The last successful key and payload are scoped to this caller and order.
    This offline decision assumes an atomic check and write by its caller.
    """
    try:
        matches = req.if_match is None or matches_existing_if_match(
            req.if_match, current.etag
        )
    except ValueError:
        return HttpUpdateDecision(400, False, "invalid_if_match", "correct_condition")

    if (
        req.idempotency_key is not None
        and req.idempotency_key == current.last_idempotency_key
    ):
        if not req.idempotency_key.strip() or (req.new_boxes, req.expected_version) != (
            current.last_idempotency_boxes,
            current.last_expected_version,
        ):
            return HttpUpdateDecision(
                409, False, "idempotency_key_payload_mismatch", "review_request"
            )
        if req.new_boxes == current.boxes:
            return HttpUpdateDecision(
                200, False, None, "replay_cached_success_response"
            )
        return HttpUpdateDecision(409, False, "replay_state_changed", "reconcile_order")

    # Normal request checks precede evaluation of HTTP preconditions (§13.2).
    if req.expected_version is not None and req.expected_version != current.version:
        return HttpUpdateDecision(
            409, False, "order_version_conflict", "reload_latest_version_and_resubmit"
        )
    if not matches:
        return HttpUpdateDecision(
            412,
            False,
            "precondition_failed",
            "refresh_resource_etag_and_reconcile_before_retry",
        )
    return HttpUpdateDecision(200, True, None, "apply_update")
```

---

## 适用边界与例外

1. **纯非 HTTP RPC 或既有公开接口兼容**：已对外承诺既有状态码的存量接口应遵循向后兼容演进，不要在无版本过渡下突然改变既有客户端依赖的错误码。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。须通过契约测试覆盖响应状态码、零写入断言与客户端下一步指引。

---

## 对应自动化测试

- [`test_py_web_001_strong_lists_and_zero_write_decisions`](../../tests/test_stage3_security_web_data_ai.py) 验证列表、弱标签、通配符、畸形输入与离线写入计数。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_web_001_a6_if_match_412_vs_already_succeeded_vs_business_409`）。

---

## 权威来源

- [RFC 9110 — Section 13.1.1 `If-Match`](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)（`tool-docs`，核验日期：`2026-12-17`）
- [RFC 9110 — Section 15.5.10 `409 Conflict` & Section 15.5.13 `412 Precondition Failed`](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.13)（`tool-docs`，核验日期：`2026-12-17`）
- 凌霄版 Web API 契约约定：[`handbook/chapters/21-web-apis-and-frameworks.md`](../chapters/21-web-apis-and-frameworks.md)（`lingxiao-decision`，核验日期：`2026-12-16`）
