# 现代 Python 开发手册（凌霄版）

**简体中文** · [English](./README_EN.md)

<!-- handbook-version -->
**手册版本** `1.0.0`

[变更记录](./CHANGELOG.md) · [发布与校验](./RELEASE.md) · [Apache License 2.0](./LICENSE) · [GitHub Actions](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml)

这是一本面向开发者和代码评审者的**完整 Python 工程手册**。24 章从命名、函数和对象语义讲到并发、数据库、Web API、数据处理与 AI 应用，也讨论项目结构、测试和发布。读正文了解设计取舍与版本差异，做评审时按规则 ID 查适用条件、例外、正反例和行为测试。

## 从你要做的事开始

1. **阅读手册**。按[角色和任务](./handbook/README.md)进入 24 章，遇到分歧先查[约束等级与裁决顺序](./handbook/conventions.md)。中文正式规则是唯一依据。
2. **用于 AI 编码与审查**。从[五分钟接入](./ai/README.md)开始，按工具选一份常驻模板，并把[执行协议](./ai/agent-protocol.md)与[项目画像](./ai/profiles.toml)放到业务项目根目录。协议负责确定性规则路由、验证证据和停止条件，按任务再查同版 [Agent Skill](./skills/modern-python-guidelines/SKILL.md) 或中文正式规则，核对例外并运行项目测试。
3. **验证示例或选择工程配置**。先用本页的隔离环境运行[补货单](./examples/replenishment/importer.py)。下游项目可单独选用[配置模板](./configs/README.md)，阅读无需安装工具。

维护本仓库请读[贡献指南](./CONTRIBUTING.md)。下列验收命令用于本仓库，CI 在 Windows、Ubuntu 与 macOS 检查 Python，在 Ubuntu 构建文档站。

---

## 快速入口

| 日常开发问题 | 从这里开始 |
| --- | --- |
| 为什么第二次调用还能看到上一次的列表内容？ | [第 5 章 · 默认参数](./handbook/chapters/05-functions-and-call-semantics.md) |
| JSONL 遇到坏行，什么时候可以继续读？ | [第 11 章 · 文件和记录的错误边界](./handbook/chapters/11-files-encoding-and-serialization.md) |
| 逐行算税与汇总算税为什么差一分钱？ | [第 12 章 · 金额精度与舍入时机](./handbook/chapters/12-time-numbers-and-precision.md) |

- **阅读全书 24 章与 7 条角色阅读路径**：[handbook/README.md](./handbook/README.md)
- **凡例、三级约束与冲突裁决**：[handbook/conventions.md](./handbook/conventions.md)
- **Python 版本策略与验证边界**：[handbook/version-policy.md](./handbook/version-policy.md)
- **英文规则速查（自动生成）**：[generated/rules.en.md](./generated/rules.en.md)
- **结构化规则字典（自动生成）**：[generated/rules.json](./generated/rules.json)
- **可运行业务与工程样板**：[补货单逐行导入样板](./examples/replenishment/importer.py) · [mixed.jsonl](./examples/data/mixed.jsonl) · [全书核心规则模式样板](./examples/patterns/)
- **下游工程配置模板**：[configs/README.md](./configs/README.md)（新项目 / 公共库 / 存量渐进接入 / EditorConfig）
- **下游 AI 模板与执行层**：[ai/README.md](./ai/README.md) · [ai/agent-protocol.md](./ai/agent-protocol.md) · [ai/profiles.toml](./ai/profiles.toml) · [skills/modern-python-guidelines/SKILL.md](./skills/modern-python-guidelines/SKILL.md) · [复制开发与审核任务](./ai/tasks.md) · [离线评测](./ai/evaluation.md)
- **静态文档站与持续集成**：[site/README.md](./site/README.md) · [.github/workflows/verify.yml](./.github/workflows/verify.yml)
- **贡献与维护流程**：[CONTRIBUTING.md](./CONTRIBUTING.md) · **开源许可证**：[Apache License 2.0](./LICENSE)

---

## 已实现的正式规则

下表按规则 ID 排序。每条规则都在 `handbook/rules/*.md` 中唯一定义，并关联可执行的正反例和行为测试。按主题查阅请用[全书 24 章导航](./handbook/README.md)。

<!-- derived: rules -->
| 规则 ID | 约束等级 | 所属章节 | 版本作用域 | 中文标题 | 自动化与评审边界 |
| --- | --- | --- | --- | --- | --- |
| [PY-AGT-001](./handbook/rules/PY-AGT-001.md) | 【参考】 | 第24章 | Python 3.11–3.15 | AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界 | 行为测试 + 人工评审 |
| [PY-AGT-002](./handbook/rules/PY-AGT-002.md) | 【参考】 | 第24章 | Python 3.11–3.15 | AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出 | 行为测试 + 人工评审 |
| [PY-ARC-001](./handbook/rules/PY-ARC-001.md) | 【推荐】 | 第17章 | Python 3.11–3.15 | 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖 | 行为测试 + 人工评审 |
| [PY-ASY-001](./handbook/rules/PY-ASY-001.md) | 【强制】 | 第14章 | Python 3.11–3.15 | 异步任务被取消时必须完成必要资源清理并允许取消向上传播 | 行为测试 + 人工评审 |
| [PY-ASY-002](./handbook/rules/PY-ASY-002.md) | 【推荐】 | 第14章 | Python 3.11–3.15 | 异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞 | 行为测试 + 人工评审 |
| [PY-ASY-003](./handbook/rules/PY-ASY-003.md) | 【推荐】 | 第14章 | Python 3.11–3.15 | 异步超时应用 asyncio.timeout 并区分超时与外部取消 | 行为测试 + 人工评审 |
| [PY-CLI-001](./handbook/rules/PY-CLI-001.md) | 【推荐】 | 第17章 | Python 3.11–3.15 | CLI 应分离 stdout 与 stderr 并用退出码表达结果类别 | 行为测试 + 人工评审 |
| [PY-CLI-002](./handbook/rules/PY-CLI-002.md) | 【参考】 | 第17章 | Python 3.11–3.15 | CLI 参数应在入口快速校验并给出可行动的用法提示 | 行为测试 + 人工评审 |
| [PY-CLS-001](./handbook/rules/PY-CLS-001.md) | 【强制】 | 第6章 | Python 3.11–3.15 | 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory` | 行为测试 + 人工评审 |
| [PY-CLS-002](./handbook/rules/PY-CLS-002.md) | 【参考】 | 第6章 | Python 3.11–3.15 | 按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol` | 行为测试 + 人工评审 |
| [PY-CLS-003](./handbook/rules/PY-CLS-003.md) | 【推荐】 | 第6章 | Python 3.11–3.15 | 优先组合与 Protocol 接口，深继承层级须有明确理由 | 行为测试 + 人工评审 |
| [PY-CON-001](./handbook/rules/PY-CON-001.md) | 【强制】 | 第13章 | Python 3.11–3.15 | 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证 | 行为测试 + 人工评审 |
| [PY-CON-002](./handbook/rules/PY-CON-002.md) | 【推荐】 | 第13章 | Python 3.11–3.15 | 生产者消费者队列应有界，满时背压而非无限堆积 | 行为测试 + 人工评审 |
| [PY-DBT-001](./handbook/rules/PY-DBT-001.md) | 【强制】 | 第16章 | Python 3.11–3.15 | 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态 | 行为测试 + 人工评审 |
| [PY-DBT-002](./handbook/rules/PY-DBT-002.md) | 【强制】 | 第16章 | Python 3.11–3.15 | 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认 | 行为测试 + 人工评审 |
| [PY-DBT-003](./handbook/rules/PY-DBT-003.md) | 【推荐】 | 第16章 | Python 3.11–3.15 | 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序 | 行为测试 + 人工评审 |
| [PY-DBT-004](./handbook/rules/PY-DBT-004.md) | 【推荐】 | 第16章 | Python 3.11–3.15 | 数据库迁移应可回滚或向前修复，结构变更走 expand-contract | 行为测试 + 人工评审 |
| [PY-DBT-005](./handbook/rules/PY-DBT-005.md) | 【推荐】 | 第16章 | Python 3.11–3.15 | 缓存应有失效策略与容量上限，防穿透、击穿与雪崩 | 行为测试 + 人工评审 |
| [PY-EXC-001](./handbook/rules/PY-EXC-001.md) | 【强制】 | 第9章 | Python 3.11–3.15 | 在异常边界转换为领域异常时必须显式保留或裁决原始原因链 | ruff `B904`（configured） + 行为测试 + 人工评审 |
| [PY-EXC-002](./handbook/rules/PY-EXC-002.md) | 【强制】 | 第9章 | Python 3.11–3.15 | 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号 | ruff `E722`（configured） + 行为测试 + 人工评审 |
| [PY-EXC-003](./handbook/rules/PY-EXC-003.md) | 【推荐】 | 第9章 | Python 3.11–3.15 | 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试 | 行为测试 + 人工评审 |
| [PY-FIO-001](./handbook/rules/PY-FIO-001.md) | 【强制】 | 第11章 | Python 3.11–3.15 | 文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误 | ruff `PLW1514`（candidate） + 行为测试 + 人工评审 |
| [PY-FIO-002](./handbook/rules/PY-FIO-002.md) | 【推荐】 | 第11章 | Python 3.11–3.15 | 文件写入应原子化：写临时文件后 os.replace，防半成品 | 行为测试 + 人工评审 |
| [PY-FUN-001](./handbook/rules/PY-FUN-001.md) | 【强制】 | 第5章 | Python 3.11–3.15 | 避免默认参数导致意外共享可变状态 | ruff `B006`（configured） + 行为测试 + 人工评审 |
| [PY-FUN-002](./handbook/rules/PY-FUN-002.md) | 【强制】 | 第5章 | Python 3.11–3.15 | 循环内构建延迟执行的闭包时必须显式捕获当次迭代值 | ruff `B023`（configured） + 行为测试 + 人工评审 |
| [PY-FUN-003](./handbook/rules/PY-FUN-003.md) | 【推荐】 | 第5章 | Python 3.11–3.15 | 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘 | 行为测试 + 人工评审 |
| [PY-ITR-001](./handbook/rules/PY-ITR-001.md) | 【强制】 | 第4章 | Python 3.11–3.15 | 一次性迭代器不得在未明确物化或重放契约下被重复消费 | 行为测试 + 人工评审 |
| [PY-ITR-002](./handbook/rules/PY-ITR-002.md) | 【推荐】 | 第4章 | Python 3.11–3.15 | 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期 | 行为测试 + 人工评审 |
| [PY-LLM-001](./handbook/rules/PY-LLM-001.md) | 【强制】 | 第23章 | Python 3.11–3.15 | 模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认 | 行为测试 + 人工评审 |
| [PY-LLM-002](./handbook/rules/PY-LLM-002.md) | 【推荐】 | 第23章 | Python 3.11–3.15 | 提示词与模型配置应版本化管理，变更须跑固定评测集 | 行为测试 + 人工评审 |
| [PY-LOG-001](./handbook/rules/PY-LOG-001.md) | 【推荐】 | 第10章 | Python 3.11–3.15 | 日志应带结构化上下文与关联 ID，消息模板与参数分离 | 行为测试 + 人工评审 |
| [PY-LOG-002](./handbook/rules/PY-LOG-002.md) | 【强制】 | 第10章 | Python 3.11–3.15 | 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志 | 行为测试 + 人工评审 |
| [PY-LOG-003](./handbook/rules/PY-LOG-003.md) | 【参考】 | 第10章 | Python 3.11–3.15 | 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭 | 行为测试 + 人工评审 |
| [PY-MEM-001](./handbook/rules/PY-MEM-001.md) | 【参考】 | 第22章 | Python 3.11–3.15 | 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期 | 行为测试 + 人工评审 |
| [PY-MOD-001](./handbook/rules/PY-MOD-001.md) | 【强制】 | 第2章 | Python 3.11–3.15 | 公共与可复用模块在导入阶段不得产生不可控的外部副作用 | 行为测试 + 人工评审 |
| [PY-MOD-002](./handbook/rules/PY-MOD-002.md) | 【强制】 | 第2章 | Python 3.11–3.15 | 生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界 | ruff `F403`（configured） + 行为测试 + 人工评审 |
| [PY-MOD-003](./handbook/rules/PY-MOD-003.md) | 【推荐】 | 第2章 | Python 3.11–3.15 | 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖 | 行为测试 + 人工评审 |
| [PY-NAM-001](./handbook/rules/PY-NAM-001.md) | 【推荐】 | 第1章 | Python 3.11–3.15 | 对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数 | 行为测试 + 人工评审 |
| [PY-NAM-002](./handbook/rules/PY-NAM-002.md) | 【参考】 | 第1章 | Python 3.11–3.15 | 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数 | 行为测试 + 人工评审 |
| [PY-NET-001](./handbook/rules/PY-NET-001.md) | 【强制】 | 第15章 | Python 3.11–3.15 | 外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试 | 行为测试 + 人工评审 |
| [PY-NET-002](./handbook/rules/PY-NET-002.md) | 【推荐】 | 第15章 | Python 3.11–3.15 | HTTP 客户端应复用会话与连接池并显式配置池上限 | 行为测试 + 人工评审 |
| [PY-NUM-001](./handbook/rules/PY-NUM-001.md) | 【强制】 | 第12章 | Python 3.11–3.15 | 金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略 | 行为测试 + 人工评审 |
| [PY-OBJ-001](./handbook/rules/PY-OBJ-001.md) | 【强制】 | 第3章 | Python 3.11–3.15 | 复制含嵌套可变状态的业务对象时必须明确保证隔离边界 | 行为测试 + 人工评审 |
| [PY-OBJ-002](./handbook/rules/PY-OBJ-002.md) | 【强制】 | 第3章 | Python 3.11–3.15 | 判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器 | ruff `E711`（configured） + 行为测试 + 人工评审 |
| [PY-OBJ-003](./handbook/rules/PY-OBJ-003.md) | 【推荐】 | 第3章 | Python 3.11–3.15 | 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合 | 行为测试 + 人工评审 |
| [PY-PER-001](./handbook/rules/PY-PER-001.md) | 【推荐】 | 第22章 | Python 3.11–3.15 | 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化 | 行为测试 + 人工评审 |
| [PY-PER-002](./handbook/rules/PY-PER-002.md) | 【参考】 | 第22章 | Python 3.11–3.15 | 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用 | 行为测试 + 人工评审 |
| [PY-PKG-001](./handbook/rules/PY-PKG-001.md) | 【推荐】 | 第18章 | Python 3.11–3.15 | 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖 | 行为测试 + 人工评审 |
| [PY-PKG-002](./handbook/rules/PY-PKG-002.md) | 【参考】 | 第18章 | Python 3.11–3.15 | 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖 | 行为测试 + 人工评审 |
| [PY-RES-001](./handbook/rules/PY-RES-001.md) | 【强制】 | 第10章 | Python 3.11–3.15 | 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源 | 行为测试 + 人工评审 |
| [PY-SEC-001](./handbook/rules/PY-SEC-001.md) | 【强制】 | 第20章 | Python 3.11–3.15 | 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值 | 行为测试 + 人工评审 |
| [PY-SEC-002](./handbook/rules/PY-SEC-002.md) | 【强制】 | 第20章 | Python 3.11–3.15 | SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本 | 行为测试 + 人工评审 |
| [PY-SEC-003](./handbook/rules/PY-SEC-003.md) | 【强制】 | 第20章 | Python 3.11–3.15 | 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串 | 行为测试 + 人工评审 |
| [PY-SEC-004](./handbook/rules/PY-SEC-004.md) | 【强制】 | 第20章 | Python 3.11–3.15 | 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入 | 行为测试 + 人工评审 |
| [PY-SEC-005](./handbook/rules/PY-SEC-005.md) | 【强制】 | 第20章 | Python 3.11–3.15 | 外部路径必须规范化后校验仍在允许根目录内，防路径穿越 | 行为测试 + 人工评审 |
| [PY-SEC-006](./handbook/rules/PY-SEC-006.md) | 【强制】 | 第20章 | Python 3.11–3.15 | 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较 | 行为测试 + 人工评审 |
| [PY-TIM-001](./handbook/rules/PY-TIM-001.md) | 【强制】 | 第12章 | Python 3.11–3.15 | 跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟 | ruff `DTZ005`（configured） + 行为测试 + 人工评审 |
| [PY-TIM-002](./handbook/rules/PY-TIM-002.md) | 【参考】 | 第12章 | Python 3.11–3.15 | 时区转换只在系统边界做，内部统一 UTC 存储与计算 | 行为测试 + 人工评审 |
| [PY-TST-001](./handbook/rules/PY-TST-001.md) | 【强制】 | 第19章 | Python 3.11–3.15 | 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过 | 行为测试 + 人工评审 |
| [PY-TST-002](./handbook/rules/PY-TST-002.md) | 【推荐】 | 第19章 | Python 3.11–3.15 | 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境 | 行为测试 + 人工评审 |
| [PY-TST-003](./handbook/rules/PY-TST-003.md) | 【推荐】 | 第19章 | Python 3.11–3.15 | 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例 | 行为测试 + 人工评审 |
| [PY-TST-004](./handbook/rules/PY-TST-004.md) | 【参考】 | 第19章 | Python 3.11–3.15 | 替身只应替换外部边界，核心逻辑用真实对象验证 | 行为测试 + 人工评审 |
| [PY-TYP-001](./handbook/rules/PY-TYP-001.md) | 【强制】 | 第7章 | Python 3.11–3.15 | 已知类型的调用应满足声明的参数契约 | mypy `arg-type`（configured） + 行为测试 + 人工评审 |
| [PY-TYP-002](./handbook/rules/PY-TYP-002.md) | 【推荐】 | 第7章 | Python 3.11–3.15 | 未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散 | 行为测试 + 人工评审 |
| [PY-TYP-003](./handbook/rules/PY-TYP-003.md) | 【参考】 | 第7章 | Python 3.11–3.15 | 用 Literal、Final、NewType 把取值域与标识类型写进类型 | 行为测试 + 人工评审 |
| [PY-VAL-001](./handbook/rules/PY-VAL-001.md) | 【强制】 | 第8章 | Python 3.11–3.15 | 外部输入进入业务逻辑前必须按契约校验 | 行为测试 + 人工评审 |
| [PY-VAL-002](./handbook/rules/PY-VAL-002.md) | 【推荐】 | 第8章 | Python 3.11–3.15 | 批量输入校验应聚合报告全部错误，单条命令快速失败 | 行为测试 + 人工评审 |
| [PY-WEB-001](./handbook/rules/PY-WEB-001.md) | 【推荐】 | 第21章 | Python 3.11–3.15 | Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`） | 行为测试 + 人工评审 |
| [PY-WEB-002](./handbook/rules/PY-WEB-002.md) | 【推荐】 | 第21章 | Python 3.11–3.15 | 列表接口应分页并设上限，游标分页优于深偏移 | 行为测试 + 人工评审 |
| [PY-WEB-003](./handbook/rules/PY-WEB-003.md) | 【推荐】 | 第21章 | Python 3.11–3.15 | 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确 | 行为测试 + 人工评审 |
| [PY-WEB-004](./handbook/rules/PY-WEB-004.md) | 【参考】 | 第21章 | Python 3.11–3.15 | 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本 | 行为测试 + 人工评审 |
<!-- /derived -->

---

## Python 版本规划与实际验证范围

截至 `2026-12-26`（详细官方生命周期与凌霄版工程定位见 [handbook/version-policy.md](./handbook/version-policy.md)）：

| 维度 | 约定与实测状态 |
| --- | --- |
| 通用源码最低兼容版本 | `Python 3.11`（静态检查目标 `py311` / `3.11`） |
| 规划支持定位（凌霄版工程决策，Python 官方无 LTS 制度） | `3.11` 最低存量维护；`3.12`、`3.13` 存量维护；`3.14` 主力生产基线；`3.15` 新版本正式能力；`3.16` 开发版本观察 |
| 当前实测验证解释器 | `CPython 3.11.18`、`CPython 3.12.16`、`CPython 3.13.18`、`CPython 3.14.11`、`CPython 3.14.11t`、`CPython 3.15.3`（Windows，均为 `final`，`t` 表示自由线程构建且 GIL 关闭） |
| 当前未实际验证范围 | `Python 3.16` 开发版未实测。其他系统按同一提交的 CI 结果逐项确认 |

---

## 依赖安装与隔离环境

本仓库是非发布开发验证工程（`pyproject.toml` 中 `[tool.uv] package = false`），开发依赖通过 `[dependency-groups] dev` 与 `uv.lock` 锁定，**不要向系统公共 Python 执行全局 `pip install`**。静态文档站（`site/`）的 Node.js 依赖独立隔离在 `site/package.json` 与 `site/package-lock.json` 中，不污染根 Python 环境。

### 核心工具基线

| 工具 | 锁定 / 最低版本要求 | 说明 |
| --- | --- | --- |
| `uv` | `>=0.13.15` | 正式包含 CPython `3.11.18`、`3.14.11`、`3.15.3` 下载清单；早期版本如 `0.12.14` 仅含 `3.15.0rc2` |
| `ruff` | `0.17.7` | Linter（`E4`、`E7`、`E9`、`F`、`I`、`B006`、`B023`、`B904`、`DTZ005`）与 Ruff Formatter（`line-length = 88`） |
| `mypy` | `2.4.1` | 静态类型检查（`python_version = "3.11"`、`strict = true`、`show_error_codes = true`、`warn_unreachable = true`） |
| `pytest` | `9.2.0` | 行为与工具回归测试 |

### 在隔离虚拟环境中同步依赖（跨平台）

从仓库根目录执行（可通过 `UV_PROJECT_ENVIRONMENT` 为不同 Python 版本分别指定隔离虚拟环境目录，例如 `target/venvs/py-3.14.11`）：

```bash
# 1. 外层 uv 职责：校验 uv.lock 与 pyproject.toml 一致
uv lock --check --python 3.14.11

# 2. 外层 uv 职责：按锁文件同步隔离虚拟环境（默认 .venv 或 UV_PROJECT_ENVIRONMENT）
uv sync --locked --python 3.14.11
```

> **切勿在 `uv sync` 后误用系统 Python**：运行下列所有 `python -m ...` 命令时，请显式使用对应虚拟环境解释器（Linux/macOS：`<venv>/bin/python`，Windows PowerShell：`<venv>\Scripts\python.exe`，或 `uv run --locked --no-sync python -m ...`）。

---

## 实际运行与验证命令

以下命令均在**仓库根目录**执行，并严格区分**只读验收命令**与**派生文件重新生成命令**。

### 1. 统一只读验证入口

```bash
# 运行全量只读验证
<venv-python> -m tools.verify

# 多版本正式验收时显式校验精确 CPython 正式版补丁版本（以 3.14.11 为例）
<venv-python> -m tools.verify --expected-python 3.14.11
```

**入口职责、执行顺序与只读边界**（更完整的内部白名单细则与维护步骤见 [CONTRIBUTING.md](./CONTRIBUTING.md)）：

- **外层 `uv` vs 内层 Python 验收**：外层 `uv lock --check` 与 `uv sync --locked` 负责锁文件与依赖环境复现；内层 `tools.verify` 与 `tools.check_diagnostics` 属于只读验收包装入口，不修改 `uv.lock`、不安装依赖、不自动修复源码、不重写派生文件。
- **`tools.verify` 执行顺序与统一预检范围**：
  1. 先依次运行纯 Python 只读检查：步骤 1 `interpreter-check`、步骤 2 `text-hygiene-and-links`（覆盖 24 章、正式规则、根文档与 `configs/`/`ai/`/`skills/`/`integrations/`/`site/README.md` 的离线本地链接与锚点）、步骤 3 `generate-check`（生成物与 Skill 引用切片只读漂移检查）；
  2. 在启动任何外部工具或测试子进程前，执行覆盖 Ruff、mypy 与 pytest 的统一只读预检（配置白名单、子目录 Ruff 配置层级、外部工具覆盖变量）；若任一项不合规，则统一阻断步骤 4–8（`ruff-check`、`ruff-format-check`、`mypy-check`、`fixture-diagnostics`、`pytest`），确保不启动可能覆盖正式文件的工具与测试进程；
  3. 最后运行步骤 9 `replenishment-cli-and-docs`（补货单 CLI 实测与中英文文档结构化契约、`LICENSE` SHA-256 校验）。
- **`tools.check_diagnostics` 独立职责范围**：仅负责 Ruff、mypy 及其子目录配置层级、Ruff/mypy 外部环境变量（`RUFF_OUTPUT_FILE`、`RUFF_OUTPUT_FORMAT`、`RUFF_CACHE_DIR`、`MYPY_CACHE_DIR`）与全量 `fixtures/` 精确诊断验收，**不承担** pytest 完整配置审计职责（后者由 `tools.verify` / `run_audited_pytest` 负责）。
- **环境变量的三层处理边界**：
  1. **入口预检拒绝（脱敏日志）**：受控入口在启动子进程前拒绝禁止的外部覆盖变量与非法 `PYTEST_ADDOPTS` / `extra_pytest_args`，拒绝信息仅保留变量名、可信选项名称与拒绝原因，不回显完整路径、路径末段文件名或任意不可信选项值，并在 Windows 默认编码与 UTF-8 模式下均安全输出；
  2. **子进程默认剔除**：`tools._common.run_utf8_subprocess` 与 `build_utf8_python_env` 默认在所有子进程与测试孙进程中剔除 6 个工具覆盖变量（`RUFF_OUTPUT_FILE`、`RUFF_OUTPUT_FORMAT`、`RUFF_CACHE_DIR`、`MYPY_CACHE_DIR`、`PYTEST_ADDOPTS`、`PYTEST_PLUGINS`）；
  3. **已验证安全参数显式传递**：仅在 `run_audited_pytest` 对 `PYTEST_ADDOPTS` 完成只读显示白名单校验后，才显式传递该安全值。
- **直接运行原生工具前提**：下方分项原生 `ruff` / `mypy` / `pytest` 命令假定根目录 `pyproject.toml` 干净且未注入可写外部变量；需要强预检保护与隔离临时目录时，请始终使用 `tools.verify` 或 `tools.check_diagnostics`。

### 2. 分项只读检查命令

```bash
<venv-python> -m tools.generate --check
<venv-python> -m ruff check --no-fix --no-fix-only --config pyproject.toml examples tools tests integrations
<venv-python> -m ruff format --check --config pyproject.toml examples tools tests fixtures integrations
<venv-python> -m mypy --config-file pyproject.toml examples tools tests
<venv-python> -m tools.check_diagnostics
<venv-python> -m pytest
```

### 3. 更新派生文件（写入）

```bash
# 规则、引用符号或 HANDBOOK_VERSION 变更后，同步规则字典、英文速查、Skill 和 README 的版本行与索引
<venv-python> -m tools.generate
```

### 4. 本地构建静态文档站（独立 Node.js 依赖）

```bash
npm --prefix site ci
npm --prefix site run docs:build
<venv-python> -m tools.check_site
```

### 5. 运行补货单逐行导入样板 CLI

```bash
<venv-python> -m examples.replenishment examples/data/mixed.jsonl
```

#### 混合样本预期结果（`examples/data/mixed.jsonl`）

每箱固定 `2` 件，样本共 `5` 行 UTF-8 JSON Lines，预期 `succeeded_count = 2`、`failed_count = 3`：

| 原始行号 | 原始输入 | 预期状态 | 预期结果 / 稳定错误码 |
| --- | --- | --- | --- |
| `1` | `{"sku":"A001","boxes":3}` | `ok` | `A001`，`6` 件 |
| `2` | `{"sku":"B002","boxes":true}` | `error` | `invalid_boxes` |
| `3` | `{"sku":"C003","boxes":2}` | `ok` | `C003`，`4` 件 |
| `4` | `{"sku":"D004","boxes":"3"}` | `error` | `invalid_boxes` |
| `5` | `{"sku":"E005","boxes":0}` | `error` | `invalid_boxes` |

CLI 输出标准 ASCII 安全 JSON（`ensure_ascii=True`，`allow_nan=False`），在 UTF-8 与 Windows 默认本地代码页下均可无损解析；本样本单行箱数上限为 `1_000_000`（样板业务边界，非通用 Python 规则）。

#### CLI 退出码契约

| 退出码 | 含义 |
| --- | --- |
| `0` | 全部记录合法（包含空文件或仅含空行的输入） |
| `2` | 命令行参数错误（用法错误） |
| `1` | 输入文件不存在/不可读或 UTF-8 解码失败等程序级失败 |
| `3` | 完成逐行导入，但存在至少一条记录级校验错误 |

---

## 正反例诊断验收与自动化覆盖边界

- **唯一事实源驱动**：`tools.check_diagnostics` 直接消费 `handbook/rules/*.md` 的已配置规则映射，并对全量 `fixtures/` 执行 Ruff 与 mypy 扫描，拒绝未登记的额外诊断。
- **静态违规夹具（`fixtures/violations/`）**：
  - `mutable_default.py` → Ruff `B006`（业务规则 `PY-FUN-001`）
  - `none_comparison.py` → Ruff `E711`（业务规则 `PY-OBJ-002`）
  - `bare_except.py` → Ruff `E722`（业务规则 `PY-EXC-002`）
  - `late_binding.py` → Ruff `B023`（业务规则 `PY-FUN-002`）
  - `exception_chain.py` → Ruff `B904`（业务规则 `PY-EXC-001`，分别核对两个位置）
  - `naive_time.py` → Ruff `DTZ005`（业务规则 `PY-TIM-001`）
  - `star_import.py` → Ruff `F403`（业务规则 `PY-MOD-002`）
  - `wrong_argument.py` → mypy `arg-type`（业务规则 `PY-TYP-001`，属于 mypy 默认检查能力）
  - `untyped_function.py` → mypy `no-untyped-def`（独立纯配置探针 `CONFIG-MYPY-STRICT`，确认 `disallow_untyped_defs` 生效，不单独代表 `strict = true` 全部 13 项开关）。
- **运行期语义反例（`fixtures/counterexamples/`）**：`runtime_validation_gaps.py`、`stage2_rule_gaps.py` 与 `stage3_patterns.py` 在当前根基线 Ruff 与严格 mypy 下均为零静态诊断，由 `pytest` 证明其运行期缺陷（如 `json.loads` `Any` 逃逸、`isinstance(True, int)`、`items or []`、浅拷贝污染、迭代器耗尽、泄漏敏感配置原值、吞掉 `CancelledError`、SQLite 活动事务内开启外键失效、无锁并发超卖、非幂等盲目重试、Web `412`/`409` 混淆及 LLM 输出未守恒/越权写入）。
- 根仓对 8 条规则提供局部静态检查，另外 63 条依靠行为测试和人工评审。各条边界见规则索引。[下游新项目模板](./configs/new-project.pyproject.toml)另启用 `B008`、`S301`、`S602` 等检查。

---

## 验证边界与发布授权

- 本地结果限 Windows。macOS 与 Ubuntu 的当前候选结果需单独核验，[查看各平台运行记录](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml)。
- 可在本地构建[静态文档站](./site/README.md)。[Pages 工作流](./.github/workflows/pages.yml)仅支持手动触发，线上地址以通过验收的部署结果为准。
- [独立集成套件](./integrations/README.md)覆盖 FastAPI、Pydantic、Django、SQLAlchemy 及 MySQL、PostgreSQL 的指定场景。根验证命令不运行这些集成测试。
- 定版、创建标签、发布 GitHub Release 和部署站点须分别取得授权。发布状态与时间以 [GitHub Release](https://github.com/zhanglx-kiko/modern-python-guidelines/releases) 记录为准。

---

## 贡献与开源许可

- 参与章节精修、规则维护或验证工具开发，请先阅读 [贡献指南](./CONTRIBUTING.md) 与 [仓库维护规则](./AGENTS.md)。
- **开源许可**按 **Apache License 2.0** 执行，详见根目录 [LICENSE](./LICENSE)。
