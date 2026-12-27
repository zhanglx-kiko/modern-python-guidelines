# PY-MOD-003 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖

## 规则元数据

```toml
id = "PY-MOD-003"
title_zh = "循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖"
title_en = "Break Import Cycles by Extracting Shared Modules or Inverting Dependencies"
level = "recommended"
level_zh = "推荐"
chapter_number = 2
chapter_zh = "第2章 模块、导入与文档字符串"
chapter_en = "Chapter 2 · Modules, Imports, and Docstrings"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "模块之间互相 import 报循环、或想用函数内延迟导入绕过去的时候；仅类型标注的循环走 TYPE_CHECKING。"
applicability_en = "When modules import each other in a cycle or a local import is about to paper over it; annotation-only cycles use TYPE_CHECKING."
summary_en = "Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能画出导入图，但共享部分该抽到哪、依赖方向该朝哪边，是结构判断。",
]
not_covered_en = [
  "Tools can draw the import graph, but where shared code belongs and which way dependencies should point is a structural call.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "shared_status_label"
description_zh = "shared_status_label 是无回头依赖的叶子模块式小函数，两边都 import 它，谁也不用等谁。"
description_en = "shared_status_label is a leaf-style helper with no back-dependencies; both sides import it and neither waits on the other."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "OrderService"
description_zh = "行为靠注入的 Protocol 倒置依赖，不在内部构造具体类。"
description_en = "Dependency inverted: the notifier is injected."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "status_label_local_import_unsafe"
description_zh = "status_label_local_import_unsafe 结果和正例一模一样，只是把 import 藏进函数里躲循环，依赖关系从模块图上消失了。"
description_en = "status_label_local_import_unsafe returns exactly what the compliant helper returns; only the import is hidden inside the function, erasing the dependency from the module graph."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "OrderServiceHardwiredUnsafe"
description_zh = "具体依赖写死在内部，换实现只能改源码。"
description_en = "Counterexample for PY-MOD-003: concrete dependency built inside."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_mod_003_shared_helper"
description_zh = "共享小函数对已知和未知状态都返回预期标签，证明抽出去的逻辑本身没坏。"

[[sources]]
title = "Python Language Reference — The import system"
url = "https://docs.python.org/3/reference/import.html"
kind = "python-language-reference"
verified_date = "2026-12-27"
note_zh = "import 系统文档对循环导入的说明：部分初始化的模块正是报错来源，拆叶子模块是根治办法。"
[agent]
priority = 2
trigger_terms = ["第2章 模块、导入与文档字符串", "PY-MOD-003", "循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖", "循环导入", "circular import", "import 循环", "延迟导入", "互相导入", "模块互相依赖", "循环依赖", "导入死循环", "partially initialized module", "import cycle"]
preflight_zh = ["先画清谁 import 谁、共享的到底是类型常量异常还是行为：前者抽叶子模块，后者考虑 Protocol 倒置。", "确认这处循环是不是只有类型标注需要，是的话 TYPE_CHECKING 就够了，别动结构。"]
required_evidence_zh = ["改完后运行导入检查，模块顶层 import 一次过，依赖图单向，函数里没有为躲循环藏的延迟导入。", "确需延迟导入的（插件注册等）旁边有注释写明机制和原因。"]
stop_conditions_zh = ["拆分会牵动公开 API 或包结构、影响面说不清时停下，先把依赖图和迁移步骤列出来请人定。"]
human_decision_zh = ["共享模块放哪一层、包边界怎么划，由负责人结合整体结构拍板。"]
```

---

## 规则正文

**【推荐】** 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖。

1. 出现循环导入先看结构：把双方共享的类型、常量、异常抽到无依赖的叶子模块，两边都依赖它。
2. 行为互相调用时用依赖倒置：上层定义 `Protocol` 或回调，下层实现，运行时注入。
3. 函数内延迟导入只作最后手段并注释原因；它把问题推迟到运行期并掩盖结构问题。重复导入已加载模块只是查 `sys.modules` 表、不会重新执行，别拿“每次调用都付导入开销”当理由，真正的代价是依赖关系看不见。

---

## 设计理由

1. 循环导入多半是模块边界划错的信号。硬用延迟导入绕过，下次加功能还会撞上。
2. 叶子模块 + 倒置让依赖图回到单向，导入顺序不再是玄学。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `status_label_local_import_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#status_label_local_import_unsafe -->
```python
def status_label_local_import_unsafe(status: str) -> str:
    """Counterexample for PY-MOD-003: local import hides a cycle.

    Same result as the compliant shared helper; the only difference is
    where the import sits. Re-importing an already-loaded module is just
    a sys.modules lookup, not a re-execution, so the real cost here is
    structural: the dependency (and any cycle behind it) stays hidden
    from the module's top-level import graph.
    """
    from examples.patterns.extended_rules import shared_status_label

    return shared_status_label(status)
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#OrderServiceHardwiredUnsafe -->
```python
class OrderServiceHardwiredUnsafe:
    """Counterexample for PY-MOD-003: concrete dependency built inside."""

    def __init__(self) -> None:
        self._notifier = _HardwiredNotifierUnsafe()

    def place_order(self, order_id: str) -> str:
        self._notifier.notify(f"order {order_id} placed")
        return order_id
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `shared_status_label`）。

<!-- sync-code: examples/patterns/extended_rules.py#shared_status_label -->
```python
def shared_status_label(status: str) -> str:
    """Leaf-module style helper with no imports back. Ref: PY-MOD-003."""
    return {"open": "待处理", "done": "已完成"}.get(status, status)
```

<!-- sync-code: examples/patterns/extended_rules.py#OrderService -->
```python
class OrderService:
    """Dependency inverted: the notifier is injected. Ref: PY-MOD-003.

    The service neither imports nor constructs a concrete notifier, so
    no import cycle can form through it.
    """

    def __init__(self, notifier: Notifier) -> None:
        self._notifier = notifier

    def place_order(self, order_id: str) -> str:
        self._notifier.notify(f"order {order_id} placed")
        return order_id
```

---

## 适用边界与例外

1. 插件/注册表模式下框架要求的延迟加载可接受，写明机制。
2. 仅类型标注的循环用 `TYPE_CHECKING` 导入是正当做法，不算掩盖。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能画出导入图，但共享部分该抽到哪、依赖方向该朝哪边，是结构判断。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_mod_003_shared_helper`：共享小函数对已知和未知状态都返回预期标签，证明抽出去的逻辑本身没坏。

---

## 权威来源

- [Python Language Reference — The import system](https://docs.python.org/3/reference/import.html)（`python-language-reference`，核验日期：`2026-12-27`）
