# PY-OBJ-001 复制含嵌套可变状态的业务对象时必须明确保证隔离边界

## 规则元数据

```toml
id = "PY-OBJ-001"
title_zh = "复制含嵌套可变状态的业务对象时必须明确保证隔离边界"
title_en = "Ensure Explicit Isolation Boundaries When Copying Objects with Nested Mutable State"
level = "mandatory"
level_zh = "强制"
chapter_number = 3
chapter_zh = "第3章 对象模型、数据类型与引用语义"
chapter_en = "Chapter 3 · Object Model, Data Types, and Reference Semantics"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有基于已有业务对象（含嵌套 list、dict、set 或可变子对象）派生独立副本以便后续修改的场景。"
applicability_en = "Applies across Python 3.11–3.15 whenever deriving an independent mutable copy from an object containing nested mutable containers or sub-objects."
summary_en = "Do not rely on shallow copy (`copy.copy`, `list.copy`, `dict.copy`, `dataclasses.replace`) when mutating nested containers or child objects must stay isolated from the original; explicitly clone nested mutable state or model immutable value objects instead."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断某次 `copy.copy()`、`dict.copy()` 或 `dataclasses.replace()` 在业务上是否需要隔离嵌套可变成员。",
  "`@dataclass(frozen=True)` 仅阻止顶层字段重绑定，无法阻止嵌套 `list`/`dict` 被原地修改。",
]
not_covered_en = [
  "Neither Ruff nor mypy can determine whether a shallow copy (`copy.copy`, `dict.copy`, `dataclasses.replace`) is intended to share or isolate nested mutable state.",
  "`@dataclass(frozen=True)` prevents top-level attribute rebinding only and does not prevent in-place mutation of nested lists or dicts.",
]

[[examples.compliant]]
path = "examples/patterns/core_patterns.py"
symbol = "clone_order_draft_isolated"
description_zh = "显式重建嵌套 `lines` 列表、每个 `OrderLine` 及其 `tags` 列表与 `notes` 字典，保证副本改单不污染原始订单草稿。"
description_en = "Explicitly clones the nested `lines` list, each `OrderLine` with its `tags` list, and the `notes` dict so edits to the copy never mutate the original draft."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "clone_order_draft_shallow"
description_zh = "仅调用 `copy.copy(draft)` 执行浅拷贝，修改副本明细箱数、标签或备注时会直接篡改原始订单草稿。"
description_en = "Uses `copy.copy(draft)`, leaving nested `lines`, line items, and `notes` shared so mutations on the copy corrupt the original order draft."

[[tests]]
path = "tests/test_rule_py_obj_001.py"
symbol = "test_shallow_copy_counterexample_mutates_original_order_lines_and_notes"
description_zh = "证明浅拷贝反例在修改副本明细箱数、标签与备注时会篡改原始订单对象。"

[[tests]]
path = "tests/test_rule_py_obj_001.py"
symbol = "test_compliant_isolated_clone_preserves_original_nested_state"
description_zh = "证明合规显式隔离复制在副本修改全部嵌套结构后仍保持原订单完整不变。"

[[tests]]
path = "tests/test_rule_py_obj_001.py"
symbol = "test_compliant_isolated_clone_handles_empty_draft"
description_zh = "验证空草稿复制后新建的容器同样彼此独立。"

[[tests]]
path = "tests/test_rule_py_obj_001.py"
symbol = "test_intentional_shared_readonly_reference_table_and_frozen_snapshot"
description_zh = "验证有意共享只读参考表（`MappingProxyType`）与全链路不可变快照（`FrozenOrderSnapshot`）的边界行为。"

[[sources]]
title = "Python 3.15 Standard Library — copy (Shallow and deep copy operations)"
url = "https://docs.python.org/3.15/library/copy.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方明确区分浅拷贝（仅构造外层容器并插入原对象引用）与深拷贝（递归复制子对象）。"

[[sources]]
title = "Python 3.11 Standard Library — copy"
url = "https://docs.python.org/3.11/library/copy.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "确认 Python 3.11 具备相同的浅拷贝与深拷贝对象引用语义。"

[[sources]]
title = "Python 3.15 Language Reference — Data model (Objects, values and types)"
url = "https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types"
kind = "python-language-reference"
verified_date = "2026-12-16"
note_zh = "明确对象身份、类型与值，以及不可变容器仍可能持有可变对象引用的语言模型。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Explicit Domain Cloning vs Unconditional deepcopy"
ref = "examples/patterns/core_patterns.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程决策：对结构明确的领域对象优先显式结构化克隆或不可变值模型，不要求所有复制一律无条件调用 copy.deepcopy。"
[agent]
priority = 1
trigger_terms = ["第3章 对象模型、数据类型与引用语义", "PY-OBJ-001", "复制含嵌套可变状态的业务对象时必须明确保证隔离边界", "深拷贝", "浅拷贝", "嵌套可变状态", "对象隔离", "copy.deepcopy", "复制对象", "副本影响原对象", "拷贝互相影响", "嵌套字典复制", "copy.copy", "shallow copy", "deep copy"]
preflight_zh = ["画出对象中需要共享和需要隔离的引用层级。", "确认返回对象、输入对象和后续修改的所有权。"]
required_evidence_zh = ["运行隔离验证，复制后修改每一层嵌套可变值并核对输入、原对象和副本。", "覆盖空嵌套、共享只读对象和大对象性能对照。"]
stop_conditions_zh = ["嵌套所有权或复制成本不清时停止选择浅拷贝或深拷贝。", "只核对顶层身份而未修改嵌套对象时不得宣称隔离。"]
human_decision_zh = ["需要改变复制语义、性能预算或共享对象契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 当需要基于已有业务对象（包含嵌套 `list`、`dict`、`set` 或其他可变子对象）派生一份预期独立修改的副本时，**严禁**仅使用浅拷贝（如 `copy.copy()`、`list.copy()`、`dict.copy()`、切片 `[:]` 或 `dataclasses.replace()`）而隐式共享将被修改的嵌套可变状态。

合规实现应当按场景选择清晰可控的隔离边界：

1. **结构明确的领域对象（默认首选）**：编写显式结构化克隆方法/函数，重建外层对象与需要隔离的嵌套可变层级；或直接将无需修改的快照建模为不可变值对象（如 `@dataclass(frozen=True, slots=True)` 配合 `tuple` 字段）；
2. **动态嵌套纯数据树**：当对象为来自 JSON 等动态层级的纯数据字典/列表且确认不含锁、连接或文件句柄等非数据资源时，可使用 `copy.deepcopy()` 并在边界处校验结构；
3. **禁止一刀切**：本规则**不要求**所有复制操作一律调用 `copy.deepcopy()`，核心要求是明确对象图中每一可变层的所有权与隔离边界。

---

## 设计理由

1. **浅拷贝只复制顶层引用**：根据 Python 标准库 `copy` 文档，浅拷贝只分配新的最外层复合对象，并将原对象的子引用原样填入。因此 `cloned is not original` 成立，但 `cloned.lines is original.lines` 依然成立。
2. **业务数据静默串改风险**：在改单试算、租户配置覆写、回滚前快照或重试请求构造场景中，修改副本里的某条订单明细或嵌套字典会同步篡改原始订单或缓存基线，导致账实不符且问题难以追溯。
3. **为何不能机械要求“一律 `deepcopy`”**：`copy.deepcopy` 在对象图深大时存在显著性能与内存开销，且当对象挂有不可复制或不应复制的运行时资源（锁、连接池、文件句柄、单例配置）时会抛 `TypeError` 或造成危险的资源句柄复制。显式结构化克隆或不可变数据模型更清晰、更快、更易由静态类型检查。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `clone_order_draft_shallow`）。该函数能通过 Ruff 与严格 mypy，但修改副本的 `lines[0].boxes`、`lines[0].tags` 或 `notes` 会直接破坏原始 `OrderDraft`。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#clone_order_draft_shallow -->
```python
def clone_order_draft_shallow(
    draft: OrderDraft,
    *,
    new_order_no: str,
) -> OrderDraft:
    """Counterexample for PY-OBJ-001: shallow copy shares nested mutable containers.

    ``copy.copy(draft)`` allocates a new top-level ``OrderDraft`` but reuses the
    exact same ``lines`` list, ``OrderLine`` instances, and ``notes`` dictionary.
    """
    cloned = copy.copy(draft)
    cloned.order_no = new_order_no
    return cloned
```

---

## 合规正例

源码位置：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（函数 `clone_order_draft_isolated`）。显式重建外层 `OrderDraft`、`lines` 列表、每个 `OrderLine` 及其 `tags` 列表与 `notes` 字典，保证原单与副本彻底隔离。

<!-- sync-code: examples/patterns/core_patterns.py#clone_order_draft_isolated -->
```python
def clone_order_draft_isolated(
    draft: OrderDraft,
    *,
    new_order_no: str,
) -> OrderDraft:
    """Create an isolated draft copy without sharing nested mutable lines or notes.

    Ref: PY-OBJ-001. Explicitly clones nested mutable containers and line objects
    so subsequent edits to the revised draft never mutate the original snapshot.
    """
    return OrderDraft(
        order_no=new_order_no,
        lines=[
            OrderLine(sku=line.sku, boxes=line.boxes, tags=list(line.tags))
            for line in draft.lines
        ],
        notes=dict(draft.notes),
    )
```

---

## 适用边界与例外

1. **单层扁平不可变元素容器**：当容器仅包含不可变元素（例如 `list[int]`、`dict[str, str]`、`set[str]`）且没有嵌套可变子对象时，`list(items)` / `dict(mapping)` 的浅拷贝本身即构成完整隔离，无需调用 `deepcopy`。
2. **有意共享的只读参考数据或受控共享状态**：例如多个任务对象共同引用同一份只读价格表（建议用 `types.MappingProxyType` 或不可变 `tuple` 表达只读契约）、或有意共享同一协作者/连接池/追踪器实例时，共享引用属于显式设计契约，应在类型或文档中标明所有权与并发约束，不得误用 `deepcopy` 复制共享资源句柄。
3. **不可变对象与持久化结构**：当对象及其全部嵌套字段均为真正不可变类型（例如 `@dataclass(frozen=True, slots=True)` 仅含 `str`/`int`/`Decimal`/`tuple`）时，可安全共享引用，仅需替换顶层变更字段（`dataclasses.replace`）即可。

---

## 检查工具与覆盖边界

- **工具映射**：无完整自动化静态检查器替代（`coverage = "manual"`，`requires_human_review = true`）。
- **明确边界**：`fixtures/counterexamples/stage2_rule_gaps.py` 中的 `clone_order_draft_shallow` 在 Ruff 与严格 mypy 下均为零告警，证明静态检查无法判定对象拷贝的嵌套隔离意图，必须依赖隔离行为测试与 Code Review。

---

## 对应自动化测试

- [`tests/test_rule_py_obj_001.py`](../../tests/test_rule_py_obj_001.py)：对比验证浅拷贝反例篡改原对象嵌套明细与备注，合规隔离克隆在常规草稿与空草稿下的独立性，以及有意共享只读参考表（`MappingProxyType`）与真正不可变快照（`FrozenOrderSnapshot`）的边界行为。

---

## 权威来源

- [Python 3.15 Standard Library — copy](https://docs.python.org/3.15/library/copy.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — copy](https://docs.python.org/3.11/library/copy.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Language Reference — Data model](https://docs.python.org/3.15/reference/datamodel.html#objects-values-and-types)（`python-language-reference`，核验日期：`2026-12-16`）
- 凌霄版显式领域克隆工程决策：[`examples/patterns/core_patterns.py`](../../examples/patterns/core_patterns.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
