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
applicability_zh = "自定义值对象要进 dict/set 或作键的时候；按身份比较的实体对象不重写 __eq__ 就不归这条管。"
applicability_en = "Custom value objects that go into dicts/sets or serve as keys; identity-compared entities that never override __eq__ are exempt."
summary_en = "Equal objects must hash equal; mutable value objects should be unhashable or frozen before use as dict keys/set members."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能提醒重写了 __eq__ 没配 __hash__，但相等语义该包含哪些字段是业务判断。",
]
not_covered_en = [
  "Tools can warn about __eq__ without __hash__, but which fields define equality is a domain decision.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "MoneyKey"
description_zh = "MoneyKey 是 frozen dataclass，eq 和 hash 一起生成且字段不可变，放进 set 查得回来。"
description_en = "MoneyKey is a frozen dataclass with eq/hash generated together and immutable fields, so set lookups stay reliable."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "MoneyKeyUnsafe"
description_zh = "MoneyKeyUnsafe 字段可变而哈希跟着字段走，放进 set 后改一下 cents 就再也查不到自己。"
description_en = "MoneyKeyUnsafe has mutable fields feeding its hash; change cents after inserting into a set and it can no longer find itself."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_obj_003_eq_hash_consistency"
description_zh = "两个相等的 MoneyKey 哈希相同且在 set 里只占一份，反例改字段后在 set 里查不到。"

[[sources]]
title = "Python Standard Library — dataclasses"
url = "https://docs.python.org/3/library/dataclasses.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "dataclasses 文档：frozen=True 同时生成 eq 与 hash 并冻结字段，是本条推荐的省心写法。"
[agent]
priority = 2
trigger_terms = ["第3章 对象模型、数据类型与引用语义", "PY-OBJ-003", "定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合", "__eq__ __hash__", "哈希一致", "frozen dataclass", "对象相等", "unhashable type", "放进 set 去重", "用作字典键", "哈希值变了", "set 里找不到", "eq hash 一致"]
preflight_zh = ["先定相等语义：哪些字段算数、这个对象是值还是实体，实体就别重写 __eq__。", "对象会不会进 set 或作 dict 键、字段事后会不会改，先确认再决定 frozen 还是只哈希标识字段。"]
required_evidence_zh = ["相等对象哈希相等的测试用例在，set 去重和 dict 查找行为都验过。", "__eq__ 遇到不相关类型返回 NotImplemented，而不是直接 False 把对方的比较机会堵死。"]
stop_conditions_zh = ["业务要求对象可变又必须作键、且没有不可变标识字段时停下，先定标识方案别硬上。"]
human_decision_zh = ["相等语义包含哪些字段、要不要为兼容旧数据保留旧哈希，由负责人定。"]
```

---

## 规则正文

**【推荐】** 定义相等语义时 eq 与 hash 必须一致，可变对象应慎入集合。其中 eq/hash 一致是语言不变量，不随本条等级打折；其余是推荐做法。

1. 重写 `__eq__` 必须同步考虑 `__hash__`：相等对象哈希必须相等，否则 dict/set 查找行为错乱。优先用 `@dataclass(frozen=True)` 一并生成。
2. 可变对象应避免作 dict 键/set 元素：字段改了哈希变了，对象在集合里就找不回来了。
3. `__eq__` 对不相关类型应返回 `NotImplemented` 而非直接 False，保留对方类型的比较机会。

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

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能提醒重写了 __eq__ 没配 __hash__，但相等语义该包含哪些字段是业务判断。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_obj_003_eq_hash_consistency`：两个相等的 MoneyKey 哈希相同且在 set 里只占一份，反例改字段后在 set 里查不到。

---

## 权威来源

- [Python Standard Library — dataclasses](https://docs.python.org/3/library/dataclasses.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
