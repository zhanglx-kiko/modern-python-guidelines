# PY-ITR-002 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期

## 规则元数据

```toml
id = "PY-ITR-002"
title_zh = "生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期"
title_en = "Close Generators and Iterators Explicitly; Prefer Context Managers for Lifecycles"
level = "recommended"
level_zh = "推荐"
chapter_number = 4
chapter_zh = "第4章 集合、迭代器与生成器"
chapter_en = "Chapter 4 · Collections, Iterators, and Generators"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically."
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
symbol = "iter_lines_closing"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "iter_lines_unclosed_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_itr_002_generator_closing"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — contextlib"
url = "https://docs.python.org/3/library/contextlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-ITR-002", "生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期", "第4章 集合、迭代器与生成器", "生成器关闭", "closing", "迭代器资源", "generator close", "生成器没关闭", "GeneratorExit", "yield 后清理", "关闭迭代器", "generator cleanup", "关闭生成器"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期。

1. 持有文件、连接、锁的生成器必须有确定关闭路径：用 `contextlib.closing`、上下文管理器，或在 `finally` 中 `close()`，不靠垃圾回收时机。
2. 消费方提前 break 时同样要关闭；把生成器交给 `with` 管理是最省事的写法。
3. 生成器内部用 `try/finally` 释放自有资源，`GeneratorExit` 时不得再 yield。

---

## 设计理由

1. 生成器不读完就不执行尾部清理，文件句柄何时释放全看 GC，Windows 上还会锁文件删不掉。
2. 显式关闭让资源生命周期和代码块对齐，评审一眼能核。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `iter_lines_unclosed_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#iter_lines_unclosed_unsafe -->
```python
def iter_lines_unclosed_unsafe(lines: Iterable[str]) -> Generator[str, None, None]:
    """Counterexample for PY-ITR-002: inner generator never closed on break."""
    for line in lines:
        stripped = line.strip()
        if stripped:
            yield stripped
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `iter_lines_closing`）。

<!-- sync-code: examples/patterns/extended_rules.py#iter_lines_closing -->
```python
def iter_lines_closing(lines: Iterable[str]) -> Generator[str, None, None]:
    """Yield stripped non-empty lines; closing propagates inward. Ref: PY-ITR-002."""
    iterator = iter(lines)
    try:
        for line in iterator:
            stripped = line.strip()
            if stripped:
                yield stripped
    finally:
        close = getattr(iterator, "close", None)
        if callable(close):
            close()
```

---

## 适用边界与例外

1. 纯内存计算的生成器无需关闭仪式。
2. 框架托管生命周期的迭代器（如请求上下文内）按框架约定。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_itr_002_generator_closing` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — contextlib](https://docs.python.org/3/library/contextlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
