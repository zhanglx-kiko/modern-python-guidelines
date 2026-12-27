# PY-RES-001 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源

## 规则元数据

```toml
id = "PY-RES-001"
title_zh = "明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源"
title_en = "Enforce Clear Resource Ownership: Deterministically Release Owned Resources Without Closing Borrowed Handles"
level = "mandatory"
level_zh = "强制"
chapter_number = 10
chapter_zh = "第10章 日志、上下文与资源生命周期"
chapter_en = "Chapter 10 · Logging, Context, and Resource Lifecycles"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下管理文件句柄、数据库连接、网络会话、临时目录与多资源组合的同步/异步代码。"
applicability_en = "Applies across Python 3.11–3.15 to code opening, borrowing, or composing file handles, DB connections, sockets, and context managers."
summary_en = "Own resources via `with` / `contextlib.ExitStack` (or `AsyncExitStack`) so self-opened handles close deterministically on both normal and error paths, while never closing caller-supplied streams or connections."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态工具无法跟踪函数参数是自有打开还是外部借入的流，也无法保证异常路径下 Windows 文件锁及时释放。",
]
not_covered_en = [
  "Static tools cannot track resource ownership across callers or verify that borrowed streams stay open while owned handles close on exceptions.",
]

[[examples.compliant]]
path = "examples/patterns/resources_and_io.py"
symbol = "count_non_empty_lines_owned"
description_zh = "利用 `contextlib.ExitStack` 仅接管函数内部 `open()` 出的文件句柄，对外部借入的 `TextIO` 保持不关闭。"
description_en = "Uses `contextlib.ExitStack` to close self-opened files on error while keeping caller-owned `TextIO` open."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "count_lines_closes_borrowed_stream"
description_zh = "在 `finally` 中无条件关闭调用方传入的流对象，破坏外部调用方对流的后续控制权。"
description_en = "Unconditionally closes a caller-borrowed stream in `finally`, breaking caller ownership."

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file"
description_zh = "验证自有文件异常后句柄立刻关闭可删除，借入 `StringIO` 异常后仍保持未关闭，对比反例误关借入流。"

[[sources]]
title = "Python 3.15 Standard Library — contextlib (`ExitStack`, `AsyncExitStack`, `closing`)"
url = "https://docs.python.org/3.15/library/contextlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "标准库提供 `ExitStack` 与 `closing` 实现条件性资源注册与后进先出（LIFO）确定释放。"
[agent]
priority = 1
trigger_terms = ["第10章 日志、上下文与资源生命周期", "PY-RES-001", "明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源", "资源释放", "with open", "连接池", "文件句柄", "借入资源", "资源所有权", "文件没关", "连接没关", "资源泄漏", "谁负责关闭", "context manager", "异常时关闭资源"]
preflight_zh = ["标记每个文件、连接、流、锁和任务的创建者、借用者与释放者。", "列出正常、异常、取消和部分成功路径的资源终态。"]
required_evidence_zh = ["运行隔离验证，在正常、异常和取消路径核对自有资源已释放且借入资源未被关闭。", "检查文件描述符、连接池、锁和任务的真实状态。"]
stop_conditions_zh = ["资源所有权或释放责任不清时停止。", "只测正常返回而未测异常和取消时不得宣称无泄漏。"]
human_decision_zh = ["需要改变资源生命周期、连接池或借用契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 函数或对象必须清晰界定资源所有权（**谁创建，谁负责释放**）：

1. 自身打开的文件、锁、客户端会话或连接，必须通过 `with` / `async with`、`contextlib.closing` 或 `contextlib.ExitStack` 在正常与异常路径下确定释放，不得依赖垃圾回收器 `__del__`；
2. 对调用方传入的已打开流、连接或会话（借入资源），**不得**在未明确约定移交所有权的情况下擅自关闭。

---

## 设计理由

1. **防止句柄耗尽与 Windows 文件锁冲突**：异常路径未关闭文件或数据库连接会耗尽描述符，在 Windows 上还会直接导致临时文件无法被删除或重命名。
2. **避免破坏调用方生命周期**：若公共处理函数无条件关闭调用方传入的 `StringIO`、共享日志流或外层事务连接，会导致调用方后续读取或提交意外崩溃。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `count_lines_closes_borrowed_stream`）。无论调用方是否还要继续使用该流，都被强行关闭。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#count_lines_closes_borrowed_stream -->
```python
def count_lines_closes_borrowed_stream(stream: TextIO) -> int:
    """Counterexample for PY-RES-001: closes a caller-owned stream unconditionally."""
    try:
        return sum(1 for line in stream if line.strip())
    finally:
        stream.close()
```

---

## 合规正例

源码位置：[`examples/patterns/resources_and_io.py`](../../examples/patterns/resources_and_io.py)（函数 `count_non_empty_lines_owned`）。借助 `ExitStack` 只登记内部打开的句柄，借入的流直接借用而不入栈。

<!-- sync-code: examples/patterns/resources_and_io.py#count_non_empty_lines_owned -->
```python
def count_non_empty_lines_owned(source: Path | TextIO) -> int:
    """Count non-empty lines while respecting strict resource ownership boundaries.

    Ref: PY-RES-001. When given a ``Path``, opens the file with explicit UTF-8
    encoding and guarantees closure via ``ExitStack`` even if an error is raised
    mid-stream. When given an already-open ``TextIO``, borrows it without closing
    the caller's stream.
    """
    with ExitStack() as stack:
        if isinstance(source, Path):
            stream: TextIO = stack.enter_context(source.open("r", encoding="utf-8"))
        else:
            stream = source

        count = 0
        for line in stream:
            stripped = line.strip()
            if stripped == "CORRUPT_TRIGGER":
                raise ValueError("corrupt sentinel encountered")
            if stripped:
                count += 1
        return count
```

---

## 适用边界与例外

1. **明确约定所有权转移的包装器**：如 `io.TextIOWrapper` 或带显式 `close_on_exit: bool` 文档契约的工厂包装类，必须在签名与文档字符串中明确说明所有权移交规则。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。Ruff `SIM115`（未在根仓启用）仅提示裸 `open()`，无法判断所有权与异常清理行为。

---

## 对应自动化测试

- [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)（`test_py_res_001_exit_stack_preserves_borrowed_stream_and_closes_owned_file`）：覆盖自有文件异常释放、借入流保持未关闭以及误关反例对照。

---

## 权威来源

- [Python 3.15 Standard Library — contextlib](https://docs.python.org/3.15/library/contextlib.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
