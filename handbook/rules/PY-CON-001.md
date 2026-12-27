# PY-CON-001 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证

## 规则元数据

```toml
id = "PY-CON-001"
title_zh = "跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证"
title_en = "Protect Cross-Thread Mutable State Invariants Explicitly; Never Rely on the GIL for Business Thread Safety"
level = "mandatory"
level_zh = "强制"
chapter_number = 13
chapter_zh = "第13章 线程、进程与共享状态"
chapter_en = "Chapter 13 · Threads, Processes, and Shared State"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下常规带 GIL CPython 与自由线程构建（3.13+ 实验 / 3.14+ 官方支持）的所有多线程共享可变状态。"
applicability_en = "Applies across Python 3.11–3.15 on both standard GIL CPython and free-threaded builds whenever multiple threads share mutable business state."
summary_en = "Never assume the GIL makes compound check-then-act or read-modify-write operations thread-safe; wrap the entire business invariant in `threading.Lock` (or avoid shared mutation via immutable snapshots / `queue.Queue`)."
verified_date = "2026-12-26"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法检测竞态条件、锁粒度是否覆盖完整业务不变量、锁顺序死锁或自由线程 C 扩展兼容性。",
  "八线程库存竞争只验证样板的容量和回执守恒，无法证明第三方扩展兼容性或生产负载下的吞吐量。",
]
not_covered_en = [
  "Neither Ruff nor mypy can detect race conditions, insufficient lock granularity around compound invariants, lock-order deadlocks, or free-threaded C extension issues.",
  "The eight-worker test compares receipts with capacity. It does not establish compatibility of native extensions or production throughput.",
]

[[examples.compliant]]
path = "examples/patterns/concurrency_and_net.py"
symbol = "BoundedInventoryCounter"
description_zh = "在单把 `threading.Lock` 临界区内原子完成“校验上限 + 扣减/预留累加”，严格守住 `max_boxes` 业务不变量。"
description_en = "Wraps both cap validation and increment inside one `threading.Lock` critical section to uphold `max_boxes`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "UnsafeBoundedInventoryCounter"
description_zh = "未加锁的检查-后更新操作：借助 `threading.Barrier` 确定性交错即可复现两线程同时越过上限并丢失更新。"
description_en = "Unlocked check-then-act counter whose cap breach and lost update are deterministically reproduced via `threading.Barrier`."

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots"
description_zh = "使用 `threading.Barrier` 确定性验证无锁反例超卖并丢更新，而加锁正例严格只放行一次且最终值准确。"

[[tests]]
path = "tests/test_stage3_concurrency_and_net.py"
symbol = "test_py_con_001_contended_reservations_match_independent_receipts"
description_zh = "八线程竞争 4001 个名额，核对 8000 次请求的成功数与最终库存，并在自由线程构建中检查 GIL。"

[[sources]]
title = "Python 3.15 Standard Library — threading (Lock Objects)"
url = "https://docs.python.org/3.15/library/threading.html#lock-objects"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "标准库提供 `threading.Lock` 配合 `with` 上下文管理器保障临界区互斥与异常释放。"

[[sources]]
title = "PEP 703 — Making the Global Interpreter Lock Optional in CPython & PEP 779 — Criteria for supported status for free-threaded Python"
url = "https://peps.python.org/pep-0779/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "PEP 703（Final，Python 3.13）与 PEP 779（Final，Python 3.14）正式确立自由线程 CPython 支持，进一步消除了对 GIL 隐式串行化的侥幸空间。"
[agent]
priority = 1
trigger_terms = ["PY-CON-001", "跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证", "第13章 线程、进程与共享状态", "线程安全", "共享可变状态", "竞态", "race condition", "锁保护", "GIL", "多线程改同一个", "线程之间抢数据", "threading.Lock", "数据竞争", "data race", "线程不安全", "check-then-act"]
preflight_zh = ["列出跨线程共享变量、不变量、读写临界区和锁的所有权。", "设计至少一个真实竞争时序和无竞争对照。"]
required_evidence_zh = ["运行隔离验证，用屏障或受控调度重复触发竞争并核对最终不变量。", "验证锁、队列或原子操作覆盖完整业务步骤且不会死锁。"]
stop_conditions_zh = ["同步原语、锁顺序或跨进程边界不清时停止。", "只依赖 GIL 或单次偶然通过时不得宣称线程安全。"]
human_decision_zh = ["需要跨进程锁、数据库锁或改变并发语义时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 当多个线程需要读写同一可变业务状态时，**必须**通过 `threading.Lock` / `RLock` 保护**完整的业务不变量临界区**（或通过不可变快照与 `queue.Queue` 消除共享可变状态），**严禁**依赖常规 CPython 的 GIL 作为业务操作的原子性保证。

---

## 设计理由

1. **GIL 从不保护复合业务操作**：即便在带 GIL 的 CPython 中，“读取当前预留量 → 判断是否超过上限 → 写回新值”由多条字节码组成，任意切换点或中间调用都可能被打断；在普通 GIL 环境下竞态未必每次都会随机出现，但一旦发生就会超卖或丢更新。
2. **面向自由线程 Python（PEP 703 / PEP 779，均为 Final）**：自由线程构建移除了 GIL，原本偶发隐藏的无锁共享写缺陷会直接暴露。
3. **测试并发缺陷应使用确定性同步**：用 `threading.Barrier` / `Event` 精确控制交错顺序来证明缺陷与修复，而非依赖脆弱的 `time.sleep` 碰运气。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（类 `UnsafeBoundedInventoryCounter`）。通过 `Barrier` 显式构造交错后，两个各申请 4 箱的线程在上限为 5 时双双返回 `True`，同时最终计数却因丢失更新停留在 `4`。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#UnsafeBoundedInventoryCounter -->
```python
class UnsafeBoundedInventoryCounter:
    """Counterexample for PY-CON-001: unlocked check-then-act allows deterministic overshoot."""

    def __init__(self, max_boxes: int) -> None:
        self.max_boxes = max_boxes
        self.reserved_boxes = 0

    def try_reserve_interleaved(
        self,
        delta: int,
        barrier: threading.Barrier,
    ) -> bool:
        """Deterministically interleave two threads between check and write."""
        if self.reserved_boxes + delta > self.max_boxes:
            return False
        snapshot = self.reserved_boxes
        barrier.wait(timeout=5.0)
        self.reserved_boxes = snapshot + delta
        return True
```

---

## 合规正例

源码位置：[`examples/patterns/concurrency_and_net.py`](../../examples/patterns/concurrency_and_net.py)（类 `BoundedInventoryCounter`）。用 `with self._lock:` 将校验上限与累加合并为一个原子临界区。

<!-- sync-code: examples/patterns/concurrency_and_net.py#BoundedInventoryCounter -->
```python
class BoundedInventoryCounter:
    """Thread-safe bounded box reservation counter protecting a compound invariant.

    Ref: PY-CON-001. Protects the full check-and-increment critical section with
    ``threading.Lock`` so neither standard GIL CPython nor free-threaded builds
    can lose updates or exceed ``max_boxes``.
    """

    def __init__(self, max_boxes: int) -> None:
        if max_boxes < 0:
            raise ValueError("max_boxes must be >= 0")
        self._lock = threading.Lock()
        self._max_boxes = max_boxes
        self._reserved_boxes = 0

    def try_reserve(self, delta: int) -> bool:
        """Atomically reserve ``delta`` boxes if total stays within ``max_boxes``."""
        if delta < 1:
            raise ValueError("delta must be >= 1")
        with self._lock:
            if self._reserved_boxes + delta > self._max_boxes:
                return False
            self._reserved_boxes += delta
            return True

    def snapshot(self) -> int:
        with self._lock:
            return self._reserved_boxes
```

---

## 适用边界与例外

1. **不可变对象只读共享**：真正不可变对象（如不含可变成员的 `@dataclass(frozen=True, slots=True)`、`tuple`、`str`、`int`）可安全跨线程只读共享，无需加锁。
2. **跨进程状态隔离**：多进程之间不共享常规内存对象，跨进程共享计数或库存应交由数据库条件更新、Redis 原子指令或受控 IPC 负责。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [八线程库存竞争](../../tests/test_stage3_concurrency_and_net.py)在每个工作线程检查自由线程运行状态，并将成功回执总数与最终预留量分别对照容量。

- [`tests/test_stage3_concurrency_and_net.py`](../../tests/test_stage3_concurrency_and_net.py)（`test_py_con_001_locked_counter_enforces_cap_while_interleaved_unlocked_overshoots`）：确定性验证并发上限不变量与无锁超卖对照。

---

## 权威来源

- [Python 3.15 Standard Library — threading](https://docs.python.org/3.15/library/threading.html#lock-objects)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 703](https://peps.python.org/pep-0703/)（`pep`，Final，Python 3.13，核验日期：`2026-12-16`）
- [PEP 779](https://peps.python.org/pep-0779/)（`pep`，Final，Python 3.14，核验日期：`2026-12-16`）
