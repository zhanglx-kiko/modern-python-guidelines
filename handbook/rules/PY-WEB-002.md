# PY-WEB-002 列表接口应分页并设上限，游标分页优于深偏移

## 规则元数据

```toml
id = "PY-WEB-002"
title_zh = "列表接口应分页并设上限，游标分页优于深偏移"
title_en = "List Endpoints Must Paginate with Caps; Prefer Cursor Pagination over Deep Offsets"
level = "recommended"
level_zh = "推荐"
chapter_number = 21
chapter_zh = "第21章 Web API 与框架实践"
chapter_en = "Chapter 21 · Web APIs and Framework Practices"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "paginate"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "paginate_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_002_pagination_cap_and_cursor"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-WEB-002", "列表接口应分页并设上限，游标分页优于深偏移", "第21章 Web API 与框架实践", "分页", "游标分页", "page size", "pagination", "列表接口上限", "列表返回太多", "翻页查询", "每页多少条", "翻到后面很慢", "limit offset", "游标翻页"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 列表接口应分页并设上限，游标分页优于深偏移。

1. 列表接口服务端应设分页上限，客户端传再大也截断到上限；不应无界返回全表。
2. 数据量大或边写边读时用游标（keyset）分页，排序键须唯一稳定（如 `(created_at, id)`）；偏移分页只适合小数据与需要跳页的后台。
3. 响应带下一页游标/是否有更多，不必为每页算全表总数；确需总数时单独评估成本。

---

## 设计理由

1. 无界列表是性能与可用性事故源：一次请求拖垮数据库与内存。
2. 深偏移在数据库端仍扫描跳过行，且并发写入时翻页会重漏。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `paginate_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#paginate_unsafe -->
```python
def paginate_unsafe(items: list[int], *, limit: int) -> list[int]:
    """Counterexample for PY-WEB-002: no cap, client can request everything."""
    return items[:limit]
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `paginate`）。

<!-- sync-code: examples/patterns/extended_rules.py#paginate -->
```python
def paginate(
    items: list[tuple[str, int]], *, cursor: tuple[str, int] | None, limit: int
) -> tuple[list[tuple[str, int]], tuple[str, int] | None]:
    """Keyset-paginate by (created_at, id) with a server-side cap. Ref: PY-WEB-002."""
    capped = max(1, min(limit, 100))
    ordered = sorted(items)
    rest = [row for row in ordered if cursor is None or row > cursor]
    page = rest[:capped]
    nxt = page[-1] if len(rest) > capped else None
    return page, nxt
```

---

## 适用边界与例外

1. 字典表等确有界小集合可全量返回，但须写明上界依据。
2. 导出场景走异步任务生成文件，不用分页接口硬扛。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_002_pagination_cap_and_cursor` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
