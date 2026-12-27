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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Move shared types/constants to a leaf module or invert with Protocol/callbacks; local imports are a last resort with a comment."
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
symbol = "shared_status_label"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "status_label_with_local_import_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_mod_003_shared_helper"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — import system"
url = "https://docs.python.org/3/reference/import.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-MOD-003", "循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖", "第2章 模块、导入与文档字符串", "循环导入", "circular import", "import 循环", "延迟导入", "互相导入", "模块互相依赖", "循环依赖", "导入死循环", "partially initialized module", "import cycle"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖。

1. 出现循环导入先看结构：把双方共享的类型、常量、异常抽到无依赖的叶子模块，两边都依赖它。
2. 行为互相调用时用依赖倒置：上层定义 `Protocol` 或回调，下层实现，运行时注入。
3. 函数内延迟导入只作最后手段并注释原因；它把问题推迟到运行期，掩盖结构问题且拖慢首次调用。

---

## 设计理由

1. 循环导入多半是模块边界划错的信号。硬用延迟导入绕过，下次加功能还会撞上。
2. 叶子模块 + 倒置让依赖图回到单向，导入顺序不再是玄学。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `status_label_with_local_import_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#status_label_with_local_import_unsafe -->
```python
def status_label_with_local_import_unsafe(status: str) -> str:
    """Counterexample for PY-MOD-003: local import hides a cycle."""
    # The import lives inside the function only to dodge a circular import
    # between this module and the label table module; the cycle is still
    # there, just harder to see and paid for on every call.
    from json import dumps

    return dumps({"status": status}, ensure_ascii=False)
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

---

## 适用边界与例外

1. 插件/注册表模式下框架要求的延迟加载可接受，写明机制。
2. 仅类型标注的循环用 `TYPE_CHECKING` 导入是正当做法，不算掩盖。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_mod_003_shared_helper` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — import system](https://docs.python.org/3/reference/import.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
