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
applicability_zh = "对外列表接口，尤其是数据会涨、会边写边读的集合；确有界的字典表可全量返回但要写明上界。"
applicability_en = "List endpoints, especially collections that grow or are read while written; provably bounded lookup tables may return everything with the bound documented."
summary_en = "Cap page size server-side, return continuation cursors for large or changing datasets, and keep ordering stable."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了表会涨到多大、排序键稳不稳定，分页上限合不合理要看数据量和调用方。",
]
not_covered_en = [
  "Tools cannot judge how large the table will grow or whether the sort key is stable; caps depend on data volume and callers.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "paginate"
description_zh = "paginate 按 (created_at, id) 做游标分页并把 limit 截到 100 以内，还回传下一页游标。"
description_en = "paginate does keyset paging on (created_at, id), caps limit at 100, and returns the next cursor."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "paginate_unsafe"
description_zh = "paginate_unsafe 客户端传多大 limit 就返回多少，一次请求能把全表拖回来。"
description_en = "paginate_unsafe returns whatever limit the client asks for, so one request can drag back the whole table."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_002_pagination_cap_and_cursor"
description_zh = "传超大 limit 只拿到上限条数，拿游标翻第二页接得上且不重不漏，反例则一次返回全部。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：上限加游标是本手册对列表接口的默认姿势，深偏移的重漏问题在设计理由里写了。"
[agent]
priority = 2
trigger_terms = ["第21章 Web API 与框架实践", "PY-WEB-002", "列表接口应分页并设上限，游标分页优于深偏移", "分页", "游标分页", "page size", "pagination", "列表接口上限", "列表返回太多", "翻页查询", "每页多少条", "翻到后面很慢", "limit offset", "游标翻页"]
preflight_zh = ["先估这张表现在和一年后各多大、写入频不频繁，再决定偏移还是游标、默认页大小和上限各多少。", "排序键必须唯一稳定，单用 created_at 会撞，确认有没有 id 之类的第二键兜底。"]
required_evidence_zh = ["传 limit=10000 实际只回来上限条数，响应里带下一页游标或 has_more。", "边插入边翻页的测试用例不重不漏，或者明确说明该接口为何可以接受偏移分页。"]
stop_conditions_zh = ["调用方坚持要任意跳页加精确总数、数据量又大到深偏移扛不住时停下，先谈需求取舍再选方案。"]
human_decision_zh = ["页大小上限、是否提供总数、导出走不走异步任务，由负责人在体验与成本之间拍板。"]
```

---

## 规则正文

**【推荐】** 列表接口应分页并设上限，游标分页优于深偏移。

1. 列表接口服务端应设分页上限，客户端传再大也截断到上限；不应无界返回全表。`limit <= 0` 或非整数是调用方传错了，直接报错，别静默改成 1 假装没事（与 PY-VAL-001 的入口校验一致）；只有超过上限才截断。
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
    """Keyset-paginate by (created_at, id) with a server-side cap. Ref: PY-WEB-002.

    A limit above the cap is truncated to the cap; a non-positive or
    non-int limit is a caller bug and raises rather than being clamped.
    """
    if type(limit) is not int or limit <= 0:
        raise ValueError("limit must be a positive int")
    capped = min(limit, 100)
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

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了表会涨到多大、排序键稳不稳定，分页上限合不合理要看数据量和调用方。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_002_pagination_cap_and_cursor`：传超大 limit 只拿到上限条数，拿游标翻第二页接得上且不重不漏，反例则一次返回全部。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
