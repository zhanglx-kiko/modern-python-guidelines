# PY-TYP-003 用 Literal、Final、NewType 把取值域与标识类型写进类型

## 规则元数据

```toml
id = "PY-TYP-003"
title_zh = "用 Literal、Final、NewType 把取值域与标识类型写进类型"
title_en = "Encode Value Domains and Identifier Types with Literal, Final, and NewType"
level = "reference"
level_zh = "参考"
chapter_number = 7
chapter_zh = "第7章 类型注解与公共接口"
chapter_en = "Chapter 7 · Type Annotations and Public Interfaces"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "取值集合封闭、常量不想被误改、同为 str/int 的不同标识容易传错的地方；外部动态取值不用 Literal 锁死。"
applicability_en = "Closed value sets, constants that must not be reassigned, and same-typed identifiers that are easy to swap; externally driven values stay unlocked."
summary_en = "Literal for closed value sets, Final for constants, NewType to stop mixing up same-shaped IDs."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查能按 Literal/NewType 拦错，但取值域是不是真封闭、标识该不该区分，要人判断。",
]
not_covered_en = [
  "Type checkers enforce Literal/NewType, but whether a value set is truly closed or ids deserve distinction is a human call.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "status_label"
description_zh = "status_label 的入参是 Literal[open, paid, shipped]，拼错状态在静态检查期就暴露，不等运行时。"
description_en = "status_label takes Literal[open, paid, shipped], so a misspelled status fails type checking instead of runtime."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "greeting_for_user"
description_zh = "NewType 区分同为 str 的用户 ID 与订单 ID。"
description_en = "NewType keeps user and order ids apart statically."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "status_label_unsafe"
description_zh = "status_label_unsafe 接受任意字符串，paied 这种拼写错误只会默默落到未知分支。"
description_en = "status_label_unsafe accepts any string, so a typo like paied silently falls into the unknown branch."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "greeting_for_id_unsafe"
description_zh = "裸 str 标识张冠李戴，静态检查拦不住。"
description_en = "Counterexample for PY-TYP-003: order id passes where user id belongs."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_typ_003_literal_status"
description_zh = "合法状态返回对应标签，反例传拼错的状态只得到未知，差别在错误暴露的时机。"

[[sources]]
title = "Python Typing Specification"
url = "https://typing.python.org/en/latest/spec/"
kind = "typing-spec"
verified_date = "2026-12-27"
note_zh = "typing 规范里 Literal、Final、NewType 的定义：零运行时成本把取值域写进类型。"
[agent]
priority = 3
trigger_terms = ["第7章 类型注解与公共接口", "PY-TYP-003", "用 Literal、Final、NewType 把取值域与标识类型写进类型", "Literal 类型", "NewType", "Final 常量", "类型别名", "字面量类型", "只能取几个值", "强类型 ID", "用户 ID 类型", "Literal 取值", "Final 不可变"]
preflight_zh = ["先确认取值集合是不是真封闭：会不会从配置或外部系统动态扩展，会的话改运行时校验别锁死。", "同为 str/int 的标识列一遍（用户 ID、订单 ID），公共接口上优先用 NewType 分开。"]
required_evidence_zh = ["mypy 运行后对拼错的 Literal 值、传错位的 NewType 参数确实报错，有输出为证。", "模块常量标了 Final，读代码的人一眼知道它不是可配置项。"]
stop_conditions_zh = ["取值域还在频繁增删、锁 Literal 会让每次加值都改一串签名时停下，先确认稳定程度。"]
human_decision_zh = ["哪些标识值得 NewType、内部脚本省到什么程度，由负责人结合接口面定。"]
```

---

## 规则正文

**【参考】** 用 Literal、Final、NewType 把取值域与标识类型写进类型。

1. 取值集合封闭时用 `Literal["open", "done"]`，拼错在静态检查期就暴露，不等运行时。
2. 模块常量标 `Final`，防误改也防误读为可配置项。
3. 同为 str/int 的不同标识（用户 ID、订单 ID）用 `NewType` 区分，传错参数静态检查直接拦。

---

## 设计理由

1. 这些都是零运行时成本的护栏：`Literal` 拦拼写，`NewType` 拦张冠李戴——后者在真实项目里一点不少见。
2. 类型写清取值域，读代码的人不用去翻校验逻辑。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `status_label_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#status_label_unsafe -->
```python
def status_label_unsafe(status: str) -> str:
    """Counterexample for PY-TYP-003: any string accepted, typos slip."""
    return {"open": "待支付", "paid": "已支付"}.get(status, "未知")
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#greeting_for_id_unsafe -->
```python
def greeting_for_id_unsafe(any_id: str, name_by_id: dict[str, str]) -> str:
    """Counterexample for PY-TYP-003: order id passes where user id belongs."""
    return f"hello {name_by_id[any_id]}"
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `status_label`）。

<!-- sync-code: examples/patterns/extended_rules.py#status_label -->
```python
def status_label(status: OrderStatus) -> str:
    """Closed value set checked statically. Ref: PY-TYP-003."""
    return {"open": "待支付", "paid": "已支付", "shipped": "已发货"}[status]
```

<!-- sync-code: examples/patterns/extended_rules.py#greeting_for_user -->
```python
def greeting_for_user(user_id: UserId, name_by_id: Mapping[UserId, str]) -> str:
    """NewType keeps user and order ids apart statically. Ref: PY-TYP-003."""
    return f"hello {name_by_id[user_id]}"
```

---

## 适用边界与例外

1. 取值来自外部配置/动态扩展时不用 Literal 锁死，改运行时校验。
2. 内部小脚本可省略 NewType，公共接口优先。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查能按 Literal/NewType 拦错，但取值域是不是真封闭、标识该不该区分，要人判断。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_typ_003_literal_status`：合法状态返回对应标签，反例传拼错的状态只得到未知，差别在错误暴露的时机。

---

## 权威来源

- [Python Typing Specification](https://typing.python.org/en/latest/spec/)（`typing-spec`，核验日期：`2026-12-27`）
