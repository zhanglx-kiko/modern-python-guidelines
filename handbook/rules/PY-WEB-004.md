# PY-WEB-004 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本

## 规则元数据

```toml
id = "PY-WEB-004"
title_zh = "接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本"
title_en = "Evolve APIs Compatibly: Add Fields, Do Not Remove; Breaking Changes Need a New Version"
level = "reference"
level_zh = "参考"
chapter_number = 21
chapter_zh = "第21章 Web API 与框架实践"
chapter_en = "Chapter 21 · Web APIs and Framework Practices"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "已经有外部消费者的接口演进；没对外发布的内部接口可直接改，但要同步全部调用方同批发布。"
applicability_en = "Evolving APIs that already have external consumers; unpublished internal APIs may change directly if all callers ship together."
summary_en = "Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具不知道谁在消费旧字段、调用量还剩多少，删字段安不安全要靠监控数据说话。",
]
not_covered_en = [
  "Tools cannot know who still consumes an old field or how much traffic remains; safe removal needs monitoring data.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "serialize_user_v1"
description_zh = "serialize_user_v1 保留 id 和 name 又新增 display_name，老客户端读旧字段、新客户端用新字段互不影响。"
description_en = "serialize_user_v1 keeps id and name while adding display_name, so old and new clients both work."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "bind_user_update"
description_zh = "写入用字段白名单绑定，未知字段忽略，防批量赋值。"
description_en = "Whitelist binding: unknown fields ignored, never assigned."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "read_user_response"
description_zh = "客户端忽略响应里的未知字段，新旧版本能先后升级。"
description_en = "Client side: ignore response fields it does not know."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "serialize_user_unsafe"
description_zh = "serialize_user_unsafe 把 id 改名成 user_id，老客户端当场读不到字段，属于同版本内的破坏性变更。"
description_en = "serialize_user_unsafe renames id to user_id, breaking old clients on the spot — a breaking change inside one version."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "bind_user_update_unsafe"
description_zh = "请求体整体赋值，客户端编的 is_admin 直接生效。"
description_en = "Counterexample for PY-WEB-004: whole body assigned, is_admin included."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_004_additive_fields_keep_compatibility"
description_zh = "新响应里旧字段 id 还在且值不变，反例改名后 id 直接消失。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：同版本只做兼容新增、破坏性变更走新版本，废弃要公告窗口并看调用量归零。"
[agent]
priority = 3
trigger_terms = ["第21章 Web API 与框架实践", "PY-WEB-004", "接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本", "接口版本", "API 兼容", "字段废弃", "api versioning", "破坏性变更", "接口改了老客户端", "删字段会不会挂", "向后兼容接口", "老版本客户端", "加字段兼容", "breaking change"]
preflight_zh = ["先查这个接口有哪些消费者、旧字段调用量多少，没有数据就先加监控再谈下线。", "分清这次改动是加字段还是删改语义，后者直接按新版本或双写过渡规划，别混在小改动里。"]
required_evidence_zh = ["旧客户端的契约测试在新响应上照样绿，新字段是可选的、缺省不影响老逻辑。", "废弃字段有公告和下线窗口，移除前有调用量归零的监控截图或数据。"]
stop_conditions_zh = ["安全原因必须立刻下线某个字段或版本时停下，走应急流程并通知消费者，不要悄悄删。", "写入接口想把请求体整体绑进模型图省事时停下，先定字段白名单防批量赋值。"]
human_decision_zh = ["下线窗口留多长、新版本何时切、未知字段拒绝还是忽略，由负责人结合消费者节奏拍板。"]
```

---

## 规则正文

**【参考】** 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本。

1. 同版本内只做兼容新增：加可选字段、加新端点；删字段、改名、改类型、改语义都是破坏性变更，走新版本或双写过渡。
2. 废弃先标记并公告下线窗口，监控旧字段/旧版本调用量归零后再移除。
3. 未知字段默认忽略：客户端忽略响应里的未知字段，服务端默认忽略请求里的未知字段，这样新旧版本能先后升级。写入类接口同时用白名单字段绑定，只取认识的字段赋值、其余忽略，禁止把请求体整体塞进模型（防批量赋值）。拒绝未知字段是例外选择：须显式决策、写进文档并返回 422，同时想清演进代价——客户端加字段前必须等服务端先上线，灰度和回滚的顺序都被绑死。

---

## 设计理由

1. 接口消费者不受你控制，破坏性变更的成本在对方；兼容新增让双方独立发布。
2. 无窗口下线把可计划的迁移变成线上事故。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `serialize_user_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#serialize_user_unsafe -->
```python
def serialize_user_unsafe(user_id: str, name: str) -> dict[str, str]:
    """Counterexample for PY-WEB-004: renames id, breaking old clients."""
    return {"user_id": user_id, "name": name}
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#bind_user_update_unsafe -->
```python
def bind_user_update_unsafe(payload: dict[str, object]) -> dict[str, object]:
    """Counterexample for PY-WEB-004: whole body assigned, is_admin included."""
    return dict(payload)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `serialize_user_v1`）。

<!-- sync-code: examples/patterns/extended_rules.py#serialize_user_v1 -->
```python
def serialize_user_v1(user_id: str, name: str) -> dict[str, str]:
    """Additive evolution: new fields join, old ones stay. Ref: PY-WEB-004."""
    return {"id": user_id, "name": name, "display_name": name}
```

<!-- sync-code: examples/patterns/extended_rules.py#bind_user_update -->
```python
def bind_user_update(payload: Mapping[str, object]) -> dict[str, object]:
    """Whitelist binding: unknown fields ignored, never assigned.

    Ref: PY-WEB-004. Copying the whole request body into a model is
    how an ``is_admin`` field a client invents becomes real.
    """
    allowed = ("name", "display_name")
    return {key: payload[key] for key in allowed if key in payload}
```

<!-- sync-code: examples/patterns/extended_rules.py#read_user_response -->
```python
def read_user_response(payload: Mapping[str, object]) -> tuple[str, str]:
    """Client side: ignore response fields it does not know. Ref: PY-WEB-004."""
    return str(payload["id"]), str(payload["name"])
```

---

## 适用边界与例外

1. 未对外发布的内部接口可直接改，但须同步全部调用方并同批发布。
2. 安全原因必须立即下线的接口走应急流程并通知消费者。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具不知道谁在消费旧字段、调用量还剩多少，删字段安不安全要靠监控数据说话。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_004_additive_fields_keep_compatibility`：新响应里旧字段 id 还在且值不变，反例改名后 id 直接消失。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
