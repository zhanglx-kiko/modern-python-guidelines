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
applicability_zh = "持有文件、连接、锁的生成器和迭代器；纯内存计算的生成器不用搞关闭仪式。"
applicability_en = "Generators and iterators holding files, connections, or locks; pure in-memory generators need no closing ceremony."
summary_en = "Wrap resource-holding generators in contextlib.closing or context managers so files/connections release deterministically."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出消费方会不会提前 break、框架托管的生命周期到底谁负责关。",
]
not_covered_en = [
  "Tools cannot tell whether consumers break early or who owns closing under a framework-managed lifecycle.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "iter_lines_closing"
description_zh = "iter_lines_closing 在 finally 里把关闭传给内层迭代器，消费方提前停也能释放资源。"
description_en = "iter_lines_closing propagates close to the inner iterator in a finally block, so early stops still release resources."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "managed_lines"
description_zh = "用 closing 管理生成器，提前 break 也确定关闭。"
description_en = "``closing`` wrapper: break still closes the source."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "iter_lines_unclosed_unsafe"
description_zh = "iter_lines_unclosed_unsafe 只管 yield 不管关，提前 break 后内层资源悬在那等 GC。"
description_en = "iter_lines_unclosed_unsafe yields without closing; after an early break the inner resource dangles until GC."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_itr_002_generator_closing"
description_zh = "取一行后显式 close，内层迭代器的关闭标志被置上；反例同样操作则没关。"

[[sources]]
title = "Python Standard Library — contextlib"
url = "https://docs.python.org/3/library/contextlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "contextlib 文档的 closing：把生成器交给 with 管理，是本条最省事的确定关闭路径。"
[agent]
priority = 2
trigger_terms = ["第4章 集合、迭代器与生成器", "PY-ITR-002", "生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期", "生成器关闭", "closing", "迭代器资源", "generator close", "生成器没关闭", "GeneratorExit", "yield 后清理", "关闭迭代器", "generator cleanup", "关闭生成器"]
preflight_zh = ["先确认这个生成器握着什么资源、谁负责关：生产方 finally、消费方 with，还是框架托管。", "消费方有没有提前 break、异常跳出的路径，这些路径上关闭还走不走得到。"]
required_evidence_zh = ["提前 break 和抛异常两种情况下资源都被释放，测试里有标志或句柄状态能证明，不靠等 GC。", "生成器内部 try/finally 释放自有资源，GeneratorExit 时不再 yield。"]
stop_conditions_zh = ["资源所有权在框架和自家代码之间说不清、关早了怕断流关晚了怕泄漏时停下，先确认托管约定。"]
human_decision_zh = ["接口是返回生成器还是直接收回调/上下文管理器，由负责人结合调用方习惯定。"]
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

<!-- sync-code: examples/patterns/extended_rules.py#managed_lines -->
```python
@contextlib.contextmanager
def managed_lines(lines: Iterable[str]) -> Iterator[Generator[str, None, None]]:
    """``closing`` wrapper: break still closes the source. Ref: PY-ITR-002."""
    gen = iter_lines_closing(lines)
    with contextlib.closing(gen):
        yield gen
```

---

## 适用边界与例外

1. 纯内存计算的生成器无需关闭仪式。
2. 框架托管生命周期的迭代器（如请求上下文内）按框架约定。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出消费方会不会提前 break、框架托管的生命周期到底谁负责关。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_itr_002_generator_closing`：取一行后显式 close，内层迭代器的关闭标志被置上；反例同样操作则没关。

---

## 权威来源

- [Python Standard Library — contextlib](https://docs.python.org/3/library/contextlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
