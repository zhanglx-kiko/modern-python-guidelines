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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Additive changes within a version; removals/renames/semantic changes require versioning and a deprecation window."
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
symbol = "serialize_user_v1"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "serialize_user_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_web_004_additive_fields_keep_compatibility"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 3
trigger_terms = ["PY-WEB-004", "接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本", "第21章 Web API 与框架实践", "接口版本", "API 兼容", "字段废弃", "api versioning", "破坏性变更", "接口改了老客户端", "删字段会不会挂", "向后兼容接口", "老版本客户端", "加字段兼容", "breaking change"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本。

1. 同版本内只做兼容新增：加可选字段、加新端点；删字段、改名、改类型、改语义都是破坏性变更，走新版本或双写过渡。
2. 废弃先标记并公告下线窗口，监控旧字段/旧版本调用量归零后再移除。
3. 客户端忽略未知字段、服务端默认忽略未知请求字段以便客户端先行升级，但写入类接口须用白名单字段绑定，禁止把请求体整体塞进模型（防批量赋值）；选择拒绝未知字段的须文档化并返回 422，为演进留空间。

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

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `serialize_user_v1`）。

<!-- sync-code: examples/patterns/extended_rules.py#serialize_user_v1 -->
```python
def serialize_user_v1(user_id: str, name: str) -> dict[str, str]:
    """Additive evolution: new fields join, old ones stay. Ref: PY-WEB-004."""
    return {"id": user_id, "name": name, "display_name": name}
```

---

## 适用边界与例外

1. 未对外发布的内部接口可直接改，但须同步全部调用方并同批发布。
2. 安全原因必须立即下线的接口走应急流程并通知消费者。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_web_004_additive_fields_keep_compatibility` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
