# 第13章 线程、进程与共享状态

> **本章关联正式规则**：
> - [PY-CON-001 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证](../rules/PY-CON-001.md)（【强制】）
> - [PY-CON-002 生产者消费者队列应有界，满时背压而非无限堆积](../rules/PY-CON-002.md)（【推荐】）

## 1. 本章解决什么工程问题

Python 并发代码中最危险的误解是“Python 有 GIL，所以多线程写业务不用加锁”，以及在多进程环境下盲目依赖 POSIX `fork` 导致死锁或资源损坏：

1. **误信 GIL 等于业务线程安全**：即使在传统带 GIL 的 CPython 中，复合操作（读-改-写 `counter += 1`、检查后再插入字典 `if k not in d: d[k] = ...`、多步库存扣减）都不能凭 GIL 推断为原子操作。读写之间一旦发生线程切换，就可能产生竞态条件与数据丢失。
2. **自由线程构建下暴露未加锁隐患**：自由线程构建在关闭 GIL 时允许多个线程并行执行 Python 代码。缺少同步的读写可能产生冲突，即使测试偶尔通过也不能证明线程安全。
3. **在多线程或异步进程中误用 `fork`**：父进程已启动线程池、日志锁或底层 C 库后台线程时调用 `fork()`，子进程只复制当前线程却继承了被其他线程锁死的互斥锁，导致子进程随机永久挂起。
4. **CPU 密集与阻塞 I/O 混用失当**：在单进程常规 CPython 下用多线程硬扛纯 Python CPU 计算无法利用多核，或向进程池传递巨大的不可序列化对象导致 IPC 开销反超计算本身。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 多线程、多进程与并发工作池场景。
- **必须明确区分三个技术层次（2026-12-16 核验）**：
  1. **Python 语言保证**：Python 语言本身**从不保证**复合业务操作在多线程下原子执行；同步共享状态必须显式依赖 `threading.Lock`/`RLock`、`queue.Queue` 或进程隔离。
  2. **常规 CPython 构建（带 GIL）**：持有同一把 GIL 的线程中，同一时刻只有一个能执行 Python 字节码，主要用于保护 CPython 内部对象内存管理，**不等同于业务操作线程安全**；阻塞 I/O 与部分释放 GIL 的 C 扩展（如压缩、哈希、部分 NumPy 运算）仍会并发执行。
  3. **自由线程 CPython 构建（Free-Threaded，[PEP 703](https://peps.python.org/pep-0703/) & [PEP 779](https://peps.python.org/pep-0779/)）**：在 Python `3.13` 作为实验特性引入，在 **Python `3.14` 达到官方支持状态**（需显式选用自由线程构建，如 `3.14t`，当前仍非默认构建；运行时仍可重新启用 GIL）。（实测依据：Windows `CPython 3.14.11t` 关闭 GIL 跑过第 4 节的八线程库存竞争测试；其他解释器和平台见[版本策略](../version-policy.md)。）
- **`multiprocessing` 默认启动方式版本差异（2026-12-16 核验）**：
  - Windows 与 macOS：默认为 **`spawn`**；
  - Linux 等 POSIX 平台：Python `3.11–3.13` 默认为 `fork`，**自 Python `3.14` 起正式切换为 `forkserver`**，以消除多线程父进程直接 `fork` 引发的死锁风险（[Python 3.14 What's New](https://docs.python.org/3.14/whatsnew/3.14.html)）。

---

## 3. 核心工程决策

### 3.1 线程、进程与异步的适用场景

| 工作负载特征 | 推荐并发模型 | 核心取舍与边界 |
| --- | --- | --- |
| 高并发网络 I/O（数千并发连接，生态有成熟异步驱动） | `asyncio`（见 [第14章](./14-async-and-structured-concurrency.md)） | 单线程低内存开销，但要求全链路非阻塞 |
| 中等并发阻塞 I/O（调用同步 SDK、阻塞数据库驱动、文件 I/O） | `concurrent.futures.ThreadPoolExecutor` | 实现直观，避免事件循环被阻塞；必须设定有界 `max_workers` |
| 纯 Python CPU 密集计算（常规带 GIL CPython） | `concurrent.futures.ProcessPoolExecutor`（或释放 GIL 的原生扩展） | 绕开 GIL 真正利用多核，但需承担进程启动与参数序列化（pickle）成本 |
| 纯 Python CPU 密集计算（自由线程构建 `3.14t+`） | 在核验全部第三方 C 扩展兼容无 GIL 后评估多线程 | 必须严格加锁或隔离可变状态，并验证原生扩展不会重新激活 GIL |

### 3.2 共享状态、锁与消息队列

1. **优先消除共享可变状态，而非处处加锁**：
   - 在线程间传递不可变快照（`@dataclass(frozen=True, slots=True)` 配合 `tuple`）或通过线程安全的 `queue.Queue`（设置 `maxsize` 提供背压）传递消息，把“共享内存同步”转化为“消息所有权移交”。
2. **确需共享可变状态时严守加锁纪律**：
   - 使用 `with lock:` 上下文管理器保证异常路径释放锁；
   - 保护**完整的业务不变量临界区**（例如“检查库存 + 扣减库存 + 记录流水”在同一把锁内），不要把一个业务动作拆成两次独立加锁；
   - 锁内禁止执行耗时的网络/磁盘 I/O 或调用未知回调（防止死锁与性能雪崩）；
   - 如必须获取多把锁，在全模块内规定固定的加锁顺序。
3. **不要宣称“GIL 保护了这段业务代码”**：无论运行在常规 CPython 还是自由线程构建上，任何跨线程共享的可变业务状态都必须有显式同步机制。

### 3.3 线程池与进程池的生命周期治理

1. **始终使用 `with ThreadPoolExecutor(max_workers=...) as pool:` 管理生命周期**（或在应用关闭钩子中显式 `shutdown(wait=True)`）。线程池的工作线程不是 daemon 线程，解释器退出时会等它们跑完手头的任务——忘了关池子，进程可能迟迟退不出去，看起来像挂死；反过来，任务还没写完就强杀进程，写一半的数据就留下了。两种都不好，关停顺序要自己定好。
2. **明确收集并处理 `Future` 异常**：提交给 `pool.submit(...)` 的任务如果抛出异常，**不会自动打印到主线程**，直到调用 `future.result()` 或 `future.exception()` 才会暴露！必须对所有提交的 `Future` 集中收集结果并检查异常。
3. **有界并发与队列上限**：不要无限调用 `pool.submit()` 把百万条任务一次性塞进执行器内部无界队列导致 OOM；结合 `as_completed` 与滑动窗口控制同时在途的任务数量。

### 3.4 `multiprocessing` 启动方式、跨平台与 IPC 约束

1. **显式指定上下文，不依赖平台隐式默认**：需要跨版本（3.11 与 3.14+）和跨平台（Windows/Linux/macOS）一致行为时，使用 `ctx = multiprocessing.get_context("spawn")`（或 Linux 上显式 `forkserver`），并在模块入口用 `if __name__ == "__main__":` 严密保护启动代码。
2. **分清什么能传、什么不能传**：`spawn` 和 `forkserver` 要把目标函数与参数 `pickle` 后送进子进程，子进程还会重新导入目标模块。`threading` 的锁、事件这类同步原语和活跃的数据库连接、打开的文件句柄都 pickle 不了，也传不过去——每个子进程在初始化函数（`initializer`）里各自建自己的连接和句柄。真需要跨进程同步，用 `multiprocessing` 自己的原语：先由上下文创建（`ctx = multiprocessing.get_context("spawn")`，再 `ctx.Lock()` / `ctx.Event()` / `ctx.Queue()`），然后在启动子进程时作为参数传入；进程跑起来之后再想塞进去就不行了。大型对象能传但要付序列化与拷贝的账，能拆小或走共享内存就别整包塞。
3. **注意子进程共享内存与管道死锁**：使用 `multiprocessing.Queue` 时，如果子进程向已满的管道写入大量数据而父进程先调用 `process.join()` 不读取队列，双方会互相等待造成永久死锁——应先排空队列再 `join()`，且确保关闭并清理 `SharedMemory`。

---

## 4. 实战案例：有界库存预占的并发超卖与显式锁保护（关联 `PY-CON-001`）

库存只剩 5 箱，两笔预占各要 4 箱——都放行就超卖了。下面是 [PY-CON-001](../rules/PY-CON-001.md) 的正反例对照：

- **无锁反例**。`try_reserve_interleaved` 在检查与写回之间等待屏障。两个线程都从 0 开始，各自同意预占 4 箱，合计承诺 8 箱，超过 5 箱上限。计数器却只留下 4。只看计数器没有超限就会漏掉这次丢失更新。
- **正例源码**：`BoundedInventoryCounter` 用 `with self._lock:` 将“检查上限 + 累加更新”封装为完整临界区，即便在并发交错下也保证总预占严格 `<= max_boxes`、成功与失败返回准确；
- [多线程压力对照](../../tests/test_stage3_concurrency_and_net.py)用屏障同时放行 8 个线程，合计尝试预留 8000 次。容量为 4001 时，成功数和最终预留量都应为 4001，之后再申请应被拒绝。自由线程构建还在每个工作线程执行前后核验 GIL 已关闭。该测试不衡量生产吞吐量。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 池对象与 `Future` 类型签名、任务函数参数类型 | mypy `strict = true` 静态核对 | 竞态条件、锁顺序死锁、未收集 `Future` 异常、`fork` 多线程死锁、自由线程 C 扩展兼容性 |
| 并发正确性验证 | 需通过可确定同步的并发测试（使用 `threading.Barrier`/`Event` 构造交错，避免纯随机 `sleep`）与压力测试验证 | 无法单靠静态 linter 证明线程安全 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-CON-001](../rules/PY-CON-001.md) · [PY-CON-002](../rules/PY-CON-002.md)
- [第2章 模块、导入与文档字符串](./02-imports-and-docstrings.md)：模块顶层无副作用是 `spawn`/`forkserver` 安全运行的前提。
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：线程池上下文传递与锁资源释放。
- [第14章 异步编程与结构化并发](./14-async-and-structured-concurrency.md)：I/O 密集高并发场景的 `asyncio` 替代方案与 `asyncio.to_thread`。

---

## 7. 权威来源

- [Python 3.15 Standard Library — threading & concurrent.futures](https://docs.python.org/3.15/library/concurrent.futures.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — multiprocessing (Contexts and start methods)](https://docs.python.org/3.15/library/multiprocessing.html#contexts-and-start-methods)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 HOWTO — Python support for free threading](https://docs.python.org/3.15/howto/free-threading-python.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 703 — Making the Global Interpreter Lock Optional in CPython](https://peps.python.org/pep-0703/)（`pep`，状态：`Final`，Python 3.13）与 [PEP 779 — Criteria for supported status for free-threaded Python](https://peps.python.org/pep-0779/)（`pep`，状态：`Final`，Python 3.14 官方支持，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 跨线程访问的可变状态是否都有显式锁保护或改为 `queue.Queue` / 不可变快照，而非寄望于“有 GIL”？
2. 所有 `Executor.submit()` 返回的 `Future` 是否都被追踪并在恰当时机调用 `result()` 暴露异常？
3. 使用 `multiprocessing` 时是否显式选择启动方式（`spawn` / `forkserver`），并保护了 `if __name__ == "__main__":`？
4. 持锁期间是否绝对避免了网络请求、磁盘阻塞或递归调用外部回调？
5. 若目标部署在自由线程构建（`3.14t+`），是否已实测核对关键第三方 C 扩展的线程安全与 GIL 状态？

---

## 补充：常用写法与取舍

无界队列是把过载从「变慢」升级成「内存爆掉」的经典设计。算笔账：生产者每秒塞 5000 条、消费者每秒处理 3000 条，每条 1KB，积压就是每秒 2MB，一小时 7GB。延迟先高到不可用，最后 OOM，进程被杀时队列里没处理的全丢。给队列设上限，满了就阻塞生产者、降级或丢低优先级任务，策略提前写明；深度进监控，持续打满就是扩容或限流的信号。

有界的代价要提前想清。阻塞生产者可能把上游一起拖住，如果生产者和消费者共用同一个线程池，还可能互相等死；丢弃策略意味着数据真的会丢，业务上能不能接受要先确认；队列开得太大也不行——攒一万条、每秒只处理一百条，最后一条要等一百秒，早就过期了还不如早点拒绝。关闭流程同样要定好：已接受的任务是排空还是限时放弃，不能悄悄丢。

相关正式规则：[PY-CON-002](../rules/PY-CON-002.md)。
