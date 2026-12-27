# PY-LLM-001 模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认

## 规则元数据

```toml
id = "PY-LLM-001"
title_zh = "模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认"
title_en = "Validate LLM Outputs Deterministically as Untrusted Input with Count Conservation and Human Approval for High-Risk Actions"
level = "mandatory"
level_zh = "强制"
chapter_number = 23
chapter_zh = "第23章 AI 应用工程实践"
chapter_en = "Chapter 23 · AI Application Engineering"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有消费大语言模型结构化输出或执行 AI 工具调用（Tool Calling）的业务应用。"
applicability_en = "Applies across Python 3.11–3.15 to all applications consuming LLM structured outputs or dispatching AI tool calls."
summary_en = "Treat LLM outputs as untrusted external data: validate schema and authoritative domain constraints (e.g., SKU allowlists), enforce explicit blank-candidate handling so `total == valid + rejected + explicitly_skipped`, and bind human confirmation to the exact action, scope and payload before high-risk writes. Recheck current permissions and master data before writing."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断模型输出是否经过了权威主数据校验、是否静默丢弃了空白候选，也无法验证高危工具是否落实人工审批门禁。",
  "通过字段结构校验仅能证明格式与数值类型合法，不能证明 SKU 真实存在、数据已获租户授权或数据库写入安全正确。",
]
not_covered_en = [
  "Neither Ruff nor mypy verifies authoritative domain lookups, candidate count conservation, or human-in-the-loop gates for high-risk tool calls.",
  "Passing structural schema validation does NOT prove a SKU exists, caller authorization holds, or persistence is safe.",
]

[[examples.compliant]]
path = "examples/patterns/data_and_ai.py"
symbol = "process_ai_extraction_candidates"
description_zh = "复用严格 JSON 校验、显式配置空白候选策略（拒绝或显式计数跳过）确保总数守恒、核验受控 SKU 白名单，并对超阈值写入标记需人工确认。"
description_en = "Reuses strict JSON parsing, enforces candidate count conservation under explicit blank policy, checks an authoritative SKU allowlist, and flags high-risk writes for human confirmation."

[[examples.compliant]]
path = "examples/patterns/data_and_ai.py"
symbol = "submit_reviewed_extraction"
description_zh = "复查门店、审核人和完整预览，拒绝未授权或变更后的副作用。"
description_en = "Recheck store, reviewer, preview and current SKU permissions before submission."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "process_ai_candidates_drops_blanks_bug"
description_zh = "忽略 `parse_replenishment_line` 对空白行返回 `None` 的分支导致静默丢失候选计数，且未核对权威 SKU 列表。"
description_en = "Drops blank candidates silently when `parse_replenishment_line` returns `None`, violating count conservation and skipping SKU catalog checks."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate"
description_zh = "离线验证严格拒绝空白与显式跳过空白两种模式下的计数守恒、未知 SKU 拦截、超阈值人工确认标记以及反例静默丢候选缺陷。"

[[tests]]
path = "tests/test_order_workflow.py"
symbol = "test_confirm_only_reviewed_candidates_in_current_scope"
description_zh = "未授权、变更和撤权时零写入，重复确认仅落一单。"

[[sources]]
title = "OWASP Top 10 for Large Language Model Applications"
url = "https://owasp.org/www-project-top-10-for-large-language-model-applications/"
kind = "style-guide"
verified_date = "2026-12-16"
note_zh = "行业安全实践参考：不安全输出处理（Improper Output Handling）与过度代理权限（Excessive Agency）是生产 AI 应用核心风险。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — AI Output Validation & Count Conservation"
ref = "examples/patterns/data_and_ai.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版 AI 应用工程决策：离线可测的模型输出边界、候选计数守恒与高危副作用人工确认门禁。"
[agent]
priority = 1
trigger_terms = ["第23章 AI 应用工程实践", "PY-LLM-001", "模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认", "模型输出", "大语言模型", "LLM", "提示词", "prompt", "工具调用", "人工确认", "模型驱动写入", "模型返回不可信", "模型说啥就执行", "返回格式没校验", "结构化输出校验", "model output validation", "候选数量对不上", "高风险先让人确认"]
preflight_zh = ["把模型输出视为不可信外部输入，明确 schema、主数据、权限和副作用边界。", "写出每条候选的有效、拒绝或显式跳过去向以及审批绑定字段。"]
required_evidence_zh = ["运行隔离验证，用非法结构、未知主数据、空候选和重复候选核对守恒计数。", "在写入前重新核对权限、主数据、人工确认内容和最终载荷。"]
stop_conditions_zh = ["模型输出会直接触发高风险副作用或无法重核权限时停止。", "用模型结果自身作为预期或校验依据时不得宣称通过。"]
human_decision_zh = ["高风险写入、审批身份或主数据归属不清时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 大语言模型生成的文本、JSON 或工具调用参数在信任等级上等同于**外部不可信输入**，进入业务状态变更前必须满足四项约束：

1. **独立确定性结构校验**：不盲信模型 JSON Mode 或提示词约束，必须经过独立的严格类型与范围校验（遵守 [PY-VAL-001](./PY-VAL-001.md)）；
2. **候选数量守恒**：对模型返回的每一条候选（含空白/空串候选）必须有明确去向——校验通过计为有效，未通过计为拒绝，允许跳过时显式计数，保证 `输入候选总数 == 有效数 + 拒绝数 + 明确跳过数`，绝不静默丢弃；
3. **权威主数据与权限复核**：通过 JSON 结构校验**不等于**业务合法——必须另行核对目标实体是否真实存在（如 SKU 主数据白名单）及服务端真实认证租户权限；
4. **不可逆或高风险副作用强制人工确认**：涉及大额写入、删除、资金变动或外部不可逆通知时，必须经有权限的用户显式确认后再执行。确认应绑定作用域、操作和具体内容。写入前复核当前权限与主数据，审批后变更的内容须重新确认。数量阈值按一批有效候选的**总量**判断，不能按单条算——拆成多条小候选绕过确认门槛是同一个风险。白名单参数必须是集合，传字符串会被子串匹配蒙混，入口直接拒绝。

---

## 设计理由

1. **复用 JSONL 文件解析器的边界陷阱**：文件级 `parse_replenishment_line` 为保留物理行号对空行返回 `None`；若直接套用到 AI 候选列表却漏处理 `None` 分支，两个空白候选就会凭空消失，破坏离线评测和线上审计的计数守恒。
2. **结构合法不等于业务正确**：模型很容易生成语法和类型完全合法的 `{"sku": "UNLISTED-999", "boxes": 5}`（幻觉 SKU）；若不校验受控主数据与权限，就会把虚构单据写进核心账本。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `process_ai_candidates_drops_blanks_bug`）。输入 6 条候选（含 2 条空白与 1 条未登记 SKU）时，既静默弄丢了 2 条空白候选，又错误放行了未登记 SKU。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#process_ai_candidates_drops_blanks_bug -->
```python
def process_ai_candidates_drops_blanks_bug(
    candidates: Iterable[str],
) -> tuple[list[ReplenishmentRecord], list[ImportErrorRecord]]:
    """Counterexample for PY-LLM-001 (B6): silently loses blank candidates & skips SKU check."""
    valid: list[ReplenishmentRecord] = []
    rejected: list[ImportErrorRecord] = []
    for idx, line in enumerate(candidates, start=1):
        outcome = parse_replenishment_line(idx, line)
        if isinstance(outcome, ReplenishmentRecord):
            valid.append(outcome)
        elif isinstance(outcome, ImportErrorRecord):
            rejected.append(outcome)
    return valid, rejected
```

---

## 合规正例

源码位置：[`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py)（函数 `process_ai_extraction_candidates`）。

<!-- sync-code: examples/patterns/data_and_ai.py#process_ai_extraction_candidates -->
```python
def process_ai_extraction_candidates(
    candidates: Iterable[str],
    *,
    allowed_skus: AbstractSet[str],
    blank_policy: Literal["reject", "skip"] = "reject",
    high_risk_write_threshold_boxes: int = 100,
) -> AiExtractionReport:
    """Validate untrusted AI-generated JSON candidates with count conservation and gates.

    Ref: PY-LLM-001 (B6).
    - Reuses ``parse_replenishment_line`` for strict JSON & type/range validation.
    - Handles blank candidates explicitly via ``blank_policy`` (never silently
      dropping candidates: ``total_candidates == len(valid) + len(rejected) + explicitly_skipped``).
    - Verifies SKU membership against authoritative ``allowed_skus`` because
      structural JSON validity alone does not prove a SKU exists or is authorized.
    - Flags ``requires_human_confirmation`` when the total boxes across all
      accepted candidates meets or exceeds
      ``high_risk_write_threshold_boxes``, so splitting one large write
      into many small candidates cannot dodge the gate.
    """
    allowed_obj: object = allowed_skus
    if isinstance(allowed_obj, (str, bytes, bytearray)):
        raise TypeError("allowed_skus must be a set of SKUs, not a string")
    if blank_policy not in ("reject", "skip"):
        raise ValueError("invalid blank policy")
    if (
        type(high_risk_write_threshold_boxes) is not int
        or high_risk_write_threshold_boxes < 1
    ):
        raise ValueError("invalid confirmation threshold")
    total = 0
    valid: list[ReplenishmentRecord] = []
    rejected: list[ImportErrorRecord] = []
    skipped = 0

    for idx, candidate_line in enumerate(candidates, start=1):
        total += 1
        outcome = parse_replenishment_line(idx, candidate_line)
        if outcome is None:
            if blank_policy == "skip":
                skipped += 1
            else:
                rejected.append(
                    ImportErrorRecord(
                        line_number=idx,
                        code=ImportErrorCode.INVALID_RECORD,
                        detail="blank AI candidate rejected under strict blank_policy",
                    )
                )
            continue

        if isinstance(outcome, ImportErrorRecord):
            rejected.append(outcome)
            continue

        if outcome.sku not in allowed_skus:
            rejected.append(
                ImportErrorRecord(
                    line_number=idx,
                    code=ImportErrorCode.INVALID_SKU,
                    detail="unknown or unauthorized sku",
                )
            )
            continue

        valid.append(outcome)

    needs_human = sum(rec.boxes for rec in valid) >= high_risk_write_threshold_boxes
    return AiExtractionReport(
        total_candidates=total,
        valid=tuple(valid),
        rejected=tuple(rejected),
        explicitly_skipped=skipped,
        requires_human_confirmation=needs_human,
    )
```

---

[`submit_reviewed_extraction`](../../examples/patterns/data_and_ai.py) 复查门店、审核人和完整预览，拒绝未授权或变更后的副作用。 运行边界见[跨步骤测试](../../tests/test_order_workflow.py)。

<!-- sync-code: examples/patterns/data_and_ai.py#submit_reviewed_extraction -->
```python
def submit_reviewed_extraction(
    db_path: Path,
    request: ReviewRequest,
    *,
    current_store: str,
    actor: str,
    reviewers: AbstractSet[str],
    allowed_skus: AbstractSet[str],
    approved: ReviewRequest | None,
) -> IdempotentOrderResult:
    """Offline example. One database per store, every order needs manual approval.

    The trusted application supplies the current identity, permissions, preview
    and human decision. Never populate these from the model or request body.
    Only complete, validated batches are eligible. Revalidate before insertion.
    """
    allowed_obj: object = allowed_skus
    reviewers_obj: object = reviewers
    if isinstance(allowed_obj, (str, bytes, bytearray)) or isinstance(
        reviewers_obj, (str, bytes, bytearray)
    ):
        raise TypeError("allowed_skus and reviewers must be sets, not strings")
    report = request.report
    if (
        not actor.strip()
        or actor not in reviewers
        or not current_store.strip()
        or current_store != request.store
        or approved is None
        or approved != request
    ):
        raise PermissionError("missing or stale approval")
    if (
        not request.order_no.strip()
        or not report.valid
        or report.rejected
        or report.explicitly_skipped
        or report.total_candidates != len(report.valid)
    ):
        raise ValueError("incomplete extraction")
    lines: list[OrderLineInput] = []
    for row in report.valid:
        if row.sku not in allowed_skus:
            raise PermissionError("SKU no longer allowed")
        lines.append(OrderLineInput(validate_sku(row.sku), validate_boxes(row.boxes)))
    return submit_order_idempotent_sqlite(db_path, request.order_no, actor, lines)
```

---

## 适用边界与例外

1. **普通 JSONL 物理文件的空行跳过契约保持不变**：`examples/replenishment/importer.py` 在导入磁盘 JSONL 文件时跳过物理空行属于既定文件契约；而在 AI 候选列表审计场景中需显式选择 `blank_policy="reject"` 或 `blank_policy="skip"` 并记录计数。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。核心校验与预算逻辑应通过离线桩与确定性测试覆盖，不依赖付费线上模型。

---

## 对应自动化测试

- [`test_confirm_only_reviewed_candidates_in_current_scope`](../../tests/test_order_workflow.py) 未授权、变更和撤权时零写入，重复确认仅落一单。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_llm_001_b6_candidate_conservation_sku_allowlist_and_approval_gate`）。

---

## 权威来源

- [OWASP Top 10 for Large Language Model Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)（`style-guide`，核验日期：`2026-12-16`）
- 凌霄版离线 AI 候选校验样板：[`examples/patterns/data_and_ai.py`](../../examples/patterns/data_and_ai.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
