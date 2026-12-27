# PY-NAM-002 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数

## 规则元数据

```toml
id = "PY-NAM-002"
title_zh = "布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数"
title_en = "Name Booleans with is/has/can and Collections in the Plural"
level = "reference"
level_zh = "参考"
chapter_number = 1
chapter_zh = "第1章 命名、布局与格式"
chapter_en = "Chapter 1 · Naming, Layout, and Formatting"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "新写或改名的布尔、集合、函数命名；与外部协议字段同名的保留原名，在转换层映射。"
applicability_en = "Naming new or renamed booleans, collections, and functions; external protocol fields keep their names and map at the boundary."
summary_en = "Boolean names read as predicates; collection names are plural; avoid negated boolean names."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能挑否定命名这类字面问题，但名字和实际语义对不对得上、查询函数有没有副作用，查不出来。",
]
not_covered_en = [
  "Tools can flag negated names literally, but not whether a name matches its semantics or a query function secretly mutates.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "can_checkout"
description_zh = "can_checkout 读起来就是判断句，is_active 一眼知道是布尔，item_count 也标明了是计数。"
description_en = "can_checkout reads as a predicate, is_active is obviously boolean, and item_count says it is a count."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "index_users_by_id"
description_zh = "集合复数、字典带键值提示 name_by_id。"
description_en = "Plural collection in, ``name_by_id`` mapping out."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "checkout_flag_unsafe"
description_zh = "checkout_flag_unsafe 用 not_disabled 这种否定命名，条件里再取反就成了双重否定，谁看谁愣。"
description_en = "checkout_flag_unsafe uses the negated not_disabled; negating it again in a condition makes a double negative nobody parses at a glance."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "get_user_unsafe"
description_zh = "名字叫 get 却在改入参，查询带副作用误导调用方。"
description_en = "Counterexample for PY-NAM-002: a 'get' that mutates its input."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_nam_002_boolean_naming"
description_zh = "can_checkout 在激活且有商品时为真、未激活时为假，名字和行为对得上。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：布尔用 is/has/can、集合用复数、字典可带 name_by_id 式提示，是本手册的命名词表。"
[agent]
priority = 3
trigger_terms = ["第1章 命名、布局与格式", "PY-NAM-002", "布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数", "布尔命名", "is_ 前缀", "布尔值命名", "集合复数命名", "has_ 前缀", "can_ 前缀", "变量名看不懂", "boolean naming"]
preflight_zh = ["先看这个名字在条件里怎么读：if 后面跟它像不像一句判断，取反之后还读不读得通。", "改名先搜全引用面：序列化字段、数据库列、外部协议同名的不能顺手一起改。"]
required_evidence_zh = ["改完的名字在调用处读起来自明，相关测试全绿，集合是复数、单元素是单数，字典带键值提示。", "查询类函数名不带 update_/process_ 这类暗示副作用的动词，或已确认它确实有副作用。"]
stop_conditions_zh = ["名字牵着对外协议或存量数据格式、改名等于改契约时停下，先定映射层或版本方案。"]
human_decision_zh = ["领域记号和自明命名冲突时听谁的，由负责人结合团队习惯定。"]
```

---

## 规则正文

**【参考】** 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数。

1. 布尔变量/属性用 `is_`、`has_`、`can_`、`should_` 前缀，读起来像判断句；避免 `not_ready` 这类否定命名，取反时双重否定极易读错。
2. 集合用复数（`users`、`order_ids`），单元素用单数；字典可带键值提示如 `name_by_id`。
3. 函数名用动词短语，查询不带副作用的函数不以 `update_`/`process_` 命名误导调用方。

---

## 设计理由

1. 名字是每天被读最多的文档。`if user.active:` 还要猜 active 是布尔还是状态枚举，`is_active` 一眼定性。
2. 否定命名在条件取反时最坑：`if not not_ready` 谁看谁愣。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `checkout_flag_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#checkout_flag_unsafe -->
```python
def checkout_flag_unsafe(*, not_disabled: bool, items: int) -> bool:
    """Counterexample for PY-NAM-002: negated boolean, unclear collection."""
    return not_disabled and items > 0
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#get_user_unsafe -->
```python
def get_user_unsafe(users: dict[str, str], user_id: str) -> str:
    """Counterexample for PY-NAM-002: a 'get' that mutates its input."""
    return users.setdefault(user_id, "unknown")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `can_checkout`）。

<!-- sync-code: examples/patterns/extended_rules.py#can_checkout -->
```python
def can_checkout(*, is_active: bool, item_count: int) -> bool:
    """Predicate-style boolean naming. Ref: PY-NAM-002."""
    return is_active and item_count > 0
```

<!-- sync-code: examples/patterns/extended_rules.py#index_users_by_id -->
```python
def index_users_by_id(users: Sequence[tuple[str, str]]) -> dict[str, str]:
    """Plural collection in, ``name_by_id`` mapping out. Ref: PY-NAM-002."""
    name_by_id = {user_id: name for user_id, name in users}
    return name_by_id
```

---

## 适用边界与例外

1. 与外部协议字段同名时保留原名，在内部转换层映射。
2. 数学/算法代码可沿用领域记号，但对外接口仍用自明命名。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能挑否定命名这类字面问题，但名字和实际语义对不对得上、查询函数有没有副作用，查不出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_nam_002_boolean_naming`：can_checkout 在激活且有商品时为真、未激活时为假，名字和行为对得上。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
