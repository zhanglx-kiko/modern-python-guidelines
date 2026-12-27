# PY-OBJ-003 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合

## 规则元数据

```toml
id = "PY-OBJ-003"
title_zh = "定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合"
title_en = "Keep __eq__ and __hash__ Consistent; Be Careful Putting Mutable Objects in Sets"
level = "recommended"
level_zh = "推荐"
chapter_number = 3
chapter_zh = "第3章 对象模型、数据类型与引用语义"
chapter_en = "Chapter 3 · Object Model, Data Types, and Reference Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members."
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
symbol = "MoneyKey"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "MoneyKeyUnsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_obj_003_eq_hash_consistency"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — dataclasses"
url = "https://docs.python.org/3/library/dataclasses.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-OBJ-003", "定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合", "第3章 对象模型、数据类型与引用语义", "__eq__ __hash__", "哈希一致", "frozen dataclass", "对象相等", "unhashable type", "放进 set 去重", "用作字典键", "哈希值变了", "set 里找不到", "eq hash 一致"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合。

1. 重写 `__eq__` 必须同步考虑 `__hash__`：相等对象哈希必须相等，否则 dict/set 查找行为错乱。优先用 `@dataclass(frozen=True)` 一并生成。
2. 可变对象不要作 dict 键/set 元素：字段改了哈希变了，对象在集合里就找不回来了。
3. `__eq__` 对不相关类型返回 `NotImplemented` 而非直接 False，保留对方类型的比较机会。

---

## 设计理由

1. 这类 bug 不报错、只是查不到，排查时极费时间。frozen dataclass 把一致性交给生成代码最省心。
2. 可变键是经典坑：放进 set 时一个哈希，改完字段再查是另一个。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `MoneyKeyUnsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#MoneyKeyUnsafe -->
```python
class MoneyKeyUnsafe:
    """Counterexample for PY-OBJ-003: hash follows a mutable field."""

    def __init__(self, currency: str, cents: int) -> None:
        self.currency = currency
        self.cents = cents

    def __eq__(self, other: object) -> bool:
        return isinstance(other, MoneyKeyUnsafe) and (self.currency, self.cents) == (
            other.currency,
            other.cents,
        )

    def __hash__(self) -> int:
        return hash((self.currency, self.cents))
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `MoneyKey`）。

<!-- sync-code: examples/patterns/extended_rules.py#MoneyKey -->
```python
@dataclass(frozen=True)
class MoneyKey:
    """Frozen value object: eq/hash generated consistently. Ref: PY-OBJ-003."""

    currency: str
    cents: int
```

---

## 适用边界与例外

1. 按身份比较的实体对象不重写 `__eq__`，默认身份语义即正确。
2. 确需可变且可哈希时，哈希只基于不可变标识字段并文档化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_obj_003_eq_hash_consistency` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — dataclasses](https://docs.python.org/3/library/dataclasses.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
