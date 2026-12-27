# 《现代 Python 开发手册（凌霄版）》中文规范手册

<!-- handbook-version -->
**手册版本** `1.1.0`

- [变更记录](../CHANGELOG.md) · [五分钟接入 AI 编码与审查](../ai/README.md)

这本**完整 Python 工程手册**面向日常开发、设计和代码评审。初学者可按角色选一条阅读路径，熟悉 Python 的读者可以直接查问题或按章浏览。24 章正文讲解常见写法、取舍、版本差异与验证方法。评审时再查章节关联的中文正式规则，核对约束等级、适用范围和例外。AI 编码助手按任务读取相关条款。

## 按日常问题查阅

| 遇到的问题 | 如何排查 |
| --- | --- |
| 两次操作为什么会改到同一份列表？ | 多次调用同一函数，查[第 5 章的默认参数](./chapters/05-functions-and-call-semantics.md)。新建两个实例后仍共享，查[第 6 章的类属性和默认工厂](./chapters/06-classes-and-data-models.md)。复制后仍共享嵌套内容，查[第 3 章的浅拷贝](./chapters/03-object-model-and-references.md)。 |
| 导入 JSONL 时碰到坏行，该跳过还是停止？ | 在[第 8 章](./chapters/08-narrowing-and-input-validation.md)确定字段契约，用[第 11 章](./chapters/11-files-encoding-and-serialization.md)区分单条记录错误和文件级失败，再看[第 17 章](./chapters/17-project-structure-and-boundaries.md)怎样通过输出流与退出码报告结果。 |
| 三笔税额相加为什么差一分钱？ | [第 12 章](./chapters/12-time-numbers-and-precision.md)对比逐行舍入的 `2.13` 与汇总舍入的 `2.12`。先按合同确定舍入时机与模式，再依[第 19 章](./chapters/19-testing-and-quality-gates.md)的做法用独立预期写测试。 |

## 配套材料

- **英文规则速查（自动生成）**：[generated/rules.en.md](../generated/rules.en.md)
- **结构化规则字典（自动生成）**：[generated/rules.json](../generated/rules.json)
- **配套可运行样板**：[补货单逐行导入样板](../examples/replenishment/importer.py) · [核心语言、并发、事务、安全与 AI 样板](../examples/patterns/)
- **工程配套**包括[可选配置](../configs/README.md)、[Agent Skill](../skills/modern-python-guidelines/SKILL.md) 与[本地静态文档站](../site/README.md)。

---

## 基础体系文档

- [凡例、约束等级与冲突裁决](./conventions.md)：定义两层手册体例、规则 ID 格式、三级约束、来源分类、工具覆盖边界、存量接入策略与 AI Agent 前置核查原则。
- [Python 版本策略与验证范围](./version-policy.md)：记录官方生命周期核验事实、凌霄版工程基线定位、解释器构建来源差异以及规划范围与实际验证环境的边界。

---

## 按角色与场景推荐阅读路径

| 读者角色 / 工程场景 | 推荐阅读顺序 |
| --- | --- |
| **Python 开发基础（新人 / 语言迁移）** | [凡例](./conventions.md) → [1 命名与格式](./chapters/01-naming-and-formatting.md) → [2 模块与导入](./chapters/02-imports-and-docstrings.md) → [3 对象与引用](./chapters/03-object-model-and-references.md) → [4 集合与迭代](./chapters/04-collections-and-iterators.md) → [5 函数与参数](./chapters/05-functions-and-call-semantics.md) → [6 类与数据模型](./chapters/06-classes-and-data-models.md) → [9 异常处理](./chapters/09-exceptions-and-error-models.md) |
| **企业后端与 Web API** | [7 类型注解](./chapters/07-type-annotations-and-interfaces.md) → [8 输入校验](./chapters/08-narrowing-and-input-validation.md) → [9 异常处理](./chapters/09-exceptions-and-error-models.md) → [10 日志与资源](./chapters/10-logging-context-and-resources.md) → [15 网络调用](./chapters/15-networking-and-external-calls.md) → [16 事务与缓存](./chapters/16-databases-transactions-and-cache.md) → [20 安全与配置](./chapters/20-security-and-configuration.md) → [21 Web 接口](./chapters/21-web-apis-and-frameworks.md) |
| **通用应用、脚本与 CLI** | [2 模块与导入](./chapters/02-imports-and-docstrings.md) → [8 输入校验](./chapters/08-narrowing-and-input-validation.md) → [10 日志与资源](./chapters/10-logging-context-and-resources.md) → [11 文件与编码](./chapters/11-files-encoding-and-serialization.md) → [17 模块边界](./chapters/17-project-structure-and-boundaries.md) → [18 环境与打包](./chapters/18-environments-packaging-and-release.md) |
| **公共库与 SDK** | [1 命名与格式](./chapters/01-naming-and-formatting.md) → [2 模块与导入](./chapters/02-imports-and-docstrings.md) → [5 函数与参数](./chapters/05-functions-and-call-semantics.md) → [6 类与数据模型](./chapters/06-classes-and-data-models.md) → [7 类型注解](./chapters/07-type-annotations-and-interfaces.md) → [9 异常处理](./chapters/09-exceptions-and-error-models.md) → [17 模块边界](./chapters/17-project-structure-and-boundaries.md) → [18 环境与打包](./chapters/18-environments-packaging-and-release.md) |
| **异步并发与数据库** | [10 日志与资源](./chapters/10-logging-context-and-resources.md) → [12 时间与数值](./chapters/12-time-numbers-and-precision.md) → [13 线程与进程](./chapters/13-threads-processes-and-state.md) → [14 异步并发](./chapters/14-async-and-structured-concurrency.md) → [15 网络调用](./chapters/15-networking-and-external-calls.md) → [16 事务与缓存](./chapters/16-databases-transactions-and-cache.md) |
| **数据处理与 AI 应用** | [4 集合与迭代](./chapters/04-collections-and-iterators.md) → [8 输入校验](./chapters/08-narrowing-and-input-validation.md) → [11 文件与编码](./chapters/11-files-encoding-and-serialization.md) → [12 时间与数值](./chapters/12-time-numbers-and-precision.md) → [22 性能与内存](./chapters/22-data-performance-and-memory.md) → [23 AI 应用](./chapters/23-ai-application-engineering.md) |
| **团队质量门禁与 AI Coding Agent** | [凡例](./conventions.md) → [版本策略](./version-policy.md) → [18 环境与打包](./chapters/18-environments-packaging-and-release.md) → [19 测试与质量门禁](./chapters/19-testing-and-quality-gates.md) → [20 安全与配置](./chapters/20-security-and-configuration.md) → [24 智能体协作](./chapters/24-ai-coding-agents.md) |

---

## 全书 24 章完整导航

下表按章列出主题与关联规则。

<!-- derived: chapters -->
| 章节 | 主题（点击阅读正文） | 关联正式规则 | 当前状态说明 |
| --- | --- | --- | --- |
| 第1章 | [命名、布局与格式](./chapters/01-naming-and-formatting.md) | [PY-NAM-001](./rules/PY-NAM-001.md)、[PY-NAM-002](./rules/PY-NAM-002.md) | 正式规则 2 条 |
| 第2章 | [模块、导入与文档字符串](./chapters/02-imports-and-docstrings.md) | [PY-MOD-001](./rules/PY-MOD-001.md)、[PY-MOD-002](./rules/PY-MOD-002.md)、[PY-MOD-003](./rules/PY-MOD-003.md) | 正式规则 3 条 |
| 第3章 | [对象模型、数据类型与引用语义](./chapters/03-object-model-and-references.md) | [PY-OBJ-001](./rules/PY-OBJ-001.md)、[PY-OBJ-002](./rules/PY-OBJ-002.md)、[PY-OBJ-003](./rules/PY-OBJ-003.md) | 正式规则 3 条 |
| 第4章 | [集合、迭代器与生成器](./chapters/04-collections-and-iterators.md) | [PY-ITR-001](./rules/PY-ITR-001.md)、[PY-ITR-002](./rules/PY-ITR-002.md) | 正式规则 2 条 |
| 第5章 | [函数、参数与调用语义](./chapters/05-functions-and-call-semantics.md) | [PY-FUN-001](./rules/PY-FUN-001.md)、[PY-FUN-002](./rules/PY-FUN-002.md)、[PY-FUN-003](./rules/PY-FUN-003.md) | 正式规则 3 条 |
| 第6章 | [类、数据模型与组合设计](./chapters/06-classes-and-data-models.md) | [PY-CLS-001](./rules/PY-CLS-001.md)、[PY-CLS-002](./rules/PY-CLS-002.md)、[PY-CLS-003](./rules/PY-CLS-003.md) | 正式规则 3 条 |
| 第7章 | [类型注解与公共接口](./chapters/07-type-annotations-and-interfaces.md) | [PY-TYP-001](./rules/PY-TYP-001.md)、[PY-TYP-002](./rules/PY-TYP-002.md)、[PY-TYP-003](./rules/PY-TYP-003.md) | 正式规则 3 条 |
| 第8章 | [类型收窄与输入校验](./chapters/08-narrowing-and-input-validation.md) | [PY-VAL-001](./rules/PY-VAL-001.md)、[PY-VAL-002](./rules/PY-VAL-002.md) | 正式规则 2 条 |
| 第9章 | [异常处理与错误模型](./chapters/09-exceptions-and-error-models.md) | [PY-EXC-001](./rules/PY-EXC-001.md)、[PY-EXC-002](./rules/PY-EXC-002.md)、[PY-EXC-003](./rules/PY-EXC-003.md) | 正式规则 3 条 |
| 第10章 | [日志、上下文与资源生命周期](./chapters/10-logging-context-and-resources.md) | [PY-LOG-001](./rules/PY-LOG-001.md)、[PY-LOG-002](./rules/PY-LOG-002.md)、[PY-LOG-003](./rules/PY-LOG-003.md)、[PY-RES-001](./rules/PY-RES-001.md) | 正式规则 4 条 |
| 第11章 | [文件、路径、编码与序列化](./chapters/11-files-encoding-and-serialization.md) | [PY-FIO-001](./rules/PY-FIO-001.md)、[PY-FIO-002](./rules/PY-FIO-002.md) | 正式规则 2 条 |
| 第12章 | [时间、数值与精度](./chapters/12-time-numbers-and-precision.md) | [PY-NUM-001](./rules/PY-NUM-001.md)、[PY-TIM-001](./rules/PY-TIM-001.md)、[PY-TIM-002](./rules/PY-TIM-002.md) | 正式规则 3 条 |
| 第13章 | [线程、进程与共享状态](./chapters/13-threads-processes-and-state.md) | [PY-CON-001](./rules/PY-CON-001.md)、[PY-CON-002](./rules/PY-CON-002.md) | 正式规则 2 条 |
| 第14章 | [异步编程与结构化并发](./chapters/14-async-and-structured-concurrency.md) | [PY-ASY-001](./rules/PY-ASY-001.md)、[PY-ASY-002](./rules/PY-ASY-002.md)、[PY-ASY-003](./rules/PY-ASY-003.md) | 正式规则 3 条 |
| 第15章 | [网络请求与外部调用](./chapters/15-networking-and-external-calls.md) | [PY-NET-001](./rules/PY-NET-001.md)、[PY-NET-002](./rules/PY-NET-002.md) | 正式规则 2 条 |
| 第16章 | [数据库、事务与缓存一致性](./chapters/16-databases-transactions-and-cache.md) | [PY-DBT-001](./rules/PY-DBT-001.md)、[PY-DBT-002](./rules/PY-DBT-002.md)、[PY-DBT-003](./rules/PY-DBT-003.md)、[PY-DBT-004](./rules/PY-DBT-004.md)、[PY-DBT-005](./rules/PY-DBT-005.md) | 正式规则 5 条 |
| 第17章 | [项目结构与模块边界](./chapters/17-project-structure-and-boundaries.md) | [PY-ARC-001](./rules/PY-ARC-001.md)、[PY-CLI-001](./rules/PY-CLI-001.md)、[PY-CLI-002](./rules/PY-CLI-002.md) | 正式规则 3 条 |
| 第18章 | [环境、包管理与构建发布](./chapters/18-environments-packaging-and-release.md) | [PY-PKG-001](./rules/PY-PKG-001.md)、[PY-PKG-002](./rules/PY-PKG-002.md) | 正式规则 2 条 |
| 第19章 | [测试与工程质量门禁](./chapters/19-testing-and-quality-gates.md) | [PY-TST-001](./rules/PY-TST-001.md)、[PY-TST-002](./rules/PY-TST-002.md)、[PY-TST-003](./rules/PY-TST-003.md)、[PY-TST-004](./rules/PY-TST-004.md) | 正式规则 4 条 |
| 第20章 | [安全编码及配置管理](./chapters/20-security-and-configuration.md) | [PY-SEC-001](./rules/PY-SEC-001.md)、[PY-SEC-002](./rules/PY-SEC-002.md)、[PY-SEC-003](./rules/PY-SEC-003.md)、[PY-SEC-004](./rules/PY-SEC-004.md)、[PY-SEC-005](./rules/PY-SEC-005.md)、[PY-SEC-006](./rules/PY-SEC-006.md) | 正式规则 6 条 |
| 第21章 | [Web API 与框架实践](./chapters/21-web-apis-and-frameworks.md) | [PY-WEB-001](./rules/PY-WEB-001.md)、[PY-WEB-002](./rules/PY-WEB-002.md)、[PY-WEB-003](./rules/PY-WEB-003.md)、[PY-WEB-004](./rules/PY-WEB-004.md) | 正式规则 4 条 |
| 第22章 | [数据工程、性能与内存](./chapters/22-data-performance-and-memory.md) | [PY-MEM-001](./rules/PY-MEM-001.md)、[PY-PER-001](./rules/PY-PER-001.md)、[PY-PER-002](./rules/PY-PER-002.md) | 正式规则 3 条 |
| 第23章 | [AI 应用工程实践](./chapters/23-ai-application-engineering.md) | [PY-LLM-001](./rules/PY-LLM-001.md)、[PY-LLM-002](./rules/PY-LLM-002.md) | 正式规则 2 条 |
| 第24章 | [AI Coding Agent 协同规约](./chapters/24-ai-coding-agents.md) | [PY-AGT-001](./rules/PY-AGT-001.md)、[PY-AGT-002](./rules/PY-AGT-002.md) | 正式规则 2 条 |
<!-- /derived -->

---

## 跟一张补货单走完五个故障场景

在仓库根目录按[隔离环境说明](../README.md)同步依赖，用对应虚拟环境运行 `python -m examples.replenishment examples/data/mixed.jsonl`。预期退出码为 3。完整回归用 `python -m tools.verify`。下面的案例复用同一业务语境，各有独立入口。CLI 只生成报告，后续数据库操作由测试显式调用。

1. **五行中有三行失败，还能继续吗？** 第 1、3 行分别得到 6 件和 4 件。第 2、4、5 行的布尔值、字符串和零均被拒绝。[输入契约](./rules/PY-VAL-001.md)说明为什么类型提示不够。[分批导入](./rules/PY-MEM-001.md)在首行提交后中断，重读相同不可变批次，以批号和原行号去重。文件改版要换批次，不能拿新文件套用旧行号。
2. **订单已提交，客户端没拿到回执。** 先查[重试条件](./rules/PY-NET-001.md)，再看[唯一约束和冲突](./rules/PY-DBT-002.md)。[离线网关测试](../tests/test_order_workflow.py)约定单店、单 SKU、键等于订单号。无重放保证时只发一次并查单，有保证时重放取得同一回执。回包丢失由桩模拟，落库和查单使用独立 SQLite 连接。
3. **库存只有五箱，两笔各要四箱。** 对比[进程内锁](./rules/PY-CON-001.md)与[数据库事务](./rules/PY-DBT-001.md)。两个线程读到相同余量后，条件更新只允许一笔成功。另一次多行预占在第二行失败，首行扣减和请求记录一起回滚。重复预占报冲突，与订单返回旧回执的契约不同。
4. **导入任务超时，槽位还在占用吗？** 从[取消传播](./rules/PY-ASY-001.md)到[槽位复用测试](../tests/test_rule_py_asy_001.py)，先确认子任务已经占用资源，再触发超时。外层应得到 `TimeoutError`，子任务已取消，槽位归零且可复用。这里用真实事件循环和计数器模拟资源池。
5. **AI 提取的订单可以直接写吗？** [候选校验与确认](./rules/PY-LLM-001.md)要求逐条交代去向。对比批量导入允许部分成功的约定，[审批样例](../examples/patterns/data_and_ai.py)要求整批合格、当前有权、人工确认与预览一致。[行为测试](../tests/test_order_workflow.py)覆盖撤权、改量和重复确认，未接入真实身份系统或模型。

---

## 正式规则索引

以下全部正式规则均以 `handbook/rules/*.md` 为唯一事实源，配套真实可执行正反例、自动化行为测试及（适用范围内的）静态诊断验收，并自动生成 [英文规则速查](../generated/rules.en.md)、[JSON 规则字典](../generated/rules.json) 与 [Agent Skill 引用切片](../skills/modern-python-guidelines/references/04-rule-index-and-chapters.md)：

<!-- derived: rules -->
| 规则 ID | 约束等级 | 所属章节 | 版本作用域 | 中文标题 | 工具覆盖程度 |
| --- | --- | --- | --- | --- | --- |
| [PY-AGT-001](./rules/PY-AGT-001.md) | 【参考】 | 第24章 AI Coding Agent 协同规约 | Python 3.11–3.15 | AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界 | 行为测试 + 人工评审 |
| [PY-AGT-002](./rules/PY-AGT-002.md) | 【参考】 | 第24章 AI Coding Agent 协同规约 | Python 3.11–3.15 | AI 修改代码应最小范围：只改任务相关文件，顺手重构单独提出 | 行为测试 + 人工评审 |
| [PY-ARC-001](./rules/PY-ARC-001.md) | 【推荐】 | 第17章 项目结构与模块边界 | Python 3.11–3.15 | 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖 | 行为测试 + 人工评审 |
| [PY-ASY-001](./rules/PY-ASY-001.md) | 【强制】 | 第14章 异步编程与结构化并发 | Python 3.11–3.15 | 异步任务被取消时必须完成必要资源清理并允许取消向上传播 | 行为测试 + 人工评审 |
| [PY-ASY-002](./rules/PY-ASY-002.md) | 【推荐】 | 第14章 异步编程与结构化并发 | Python 3.11–3.15 | 异步批量并发应同时限制并发执行槽位与任务创建规模，禁止无界扇出或在事件循环中直接阻塞 | 行为测试 + 人工评审 |
| [PY-ASY-003](./rules/PY-ASY-003.md) | 【推荐】 | 第14章 异步编程与结构化并发 | Python 3.11–3.15 | 异步超时应用 asyncio.timeout 并区分超时与外部取消 | 行为测试 + 人工评审 |
| [PY-CLI-001](./rules/PY-CLI-001.md) | 【推荐】 | 第17章 项目结构与模块边界 | Python 3.11–3.15 | CLI 应分离 stdout 与 stderr 并用退出码表达结果类别 | 行为测试 + 人工评审 |
| [PY-CLI-002](./rules/PY-CLI-002.md) | 【参考】 | 第17章 项目结构与模块边界 | Python 3.11–3.15 | CLI 参数应在入口快速校验并给出可行动的用法提示 | 行为测试 + 人工评审 |
| [PY-CLS-001](./rules/PY-CLS-001.md) | 【强制】 | 第6章 类、数据模型与组合设计 | Python 3.11–3.15 | 禁止以可变对象作普通类属性在实例间共享，数据类可变默认值必须使用 `default_factory` | 行为测试 + 人工评审 |
| [PY-CLS-002](./rules/PY-CLS-002.md) | 【参考】 | 第6章 类、数据模型与组合设计 | Python 3.11–3.15 | 按值语义、不可变性与解耦需求选择 `dataclass`、`NamedTuple`、`TypedDict` 或 `Protocol` | 行为测试 + 人工评审 |
| [PY-CLS-003](./rules/PY-CLS-003.md) | 【推荐】 | 第6章 类、数据模型与组合设计 | Python 3.11–3.15 | 优先组合与 Protocol 接口，深继承层级须有明确理由 | 行为测试 + 人工评审 |
| [PY-CON-001](./rules/PY-CON-001.md) | 【强制】 | 第13章 线程、进程与共享状态 | Python 3.11–3.15 | 跨线程共享可变状态必须使用显式同步保护完整业务不变量，不得依赖 GIL 作为业务线程安全保证 | 行为测试 + 人工评审 |
| [PY-CON-002](./rules/PY-CON-002.md) | 【推荐】 | 第13章 线程、进程与共享状态 | Python 3.11–3.15 | 生产者消费者队列应有界，满时背压而非无限堆积 | 行为测试 + 人工评审 |
| [PY-DBT-001](./rules/PY-DBT-001.md) | 【强制】 | 第16章 数据库、事务与缓存一致性 | Python 3.11–3.15 | 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态 | 行为测试 + 人工评审 |
| [PY-DBT-002](./rules/PY-DBT-002.md) | 【强制】 | 第16章 数据库、事务与缓存一致性 | Python 3.11–3.15 | 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认 | 行为测试 + 人工评审 |
| [PY-DBT-003](./rules/PY-DBT-003.md) | 【推荐】 | 第16章 数据库、事务与缓存一致性 | Python 3.11–3.15 | 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序 | 行为测试 + 人工评审 |
| [PY-DBT-004](./rules/PY-DBT-004.md) | 【推荐】 | 第16章 数据库、事务与缓存一致性 | Python 3.11–3.15 | 数据库迁移应可回滚或向前修复，结构变更走 expand-contract | 行为测试 + 人工评审 |
| [PY-DBT-005](./rules/PY-DBT-005.md) | 【推荐】 | 第16章 数据库、事务与缓存一致性 | Python 3.11–3.15 | 缓存应有失效策略与容量上限，防穿透、击穿与雪崩 | 行为测试 + 人工评审 |
| [PY-EXC-001](./rules/PY-EXC-001.md) | 【强制】 | 第9章 异常处理与错误模型 | Python 3.11–3.15 | 在异常边界转换为领域异常时必须显式保留或裁决原始原因链 | ruff `B904`（configured） + 行为测试 + 人工评审 |
| [PY-EXC-002](./rules/PY-EXC-002.md) | 【强制】 | 第9章 异常处理与错误模型 | Python 3.11–3.15 | 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号 | ruff `E722`（configured） + 行为测试 + 人工评审 |
| [PY-EXC-003](./rules/PY-EXC-003.md) | 【推荐】 | 第9章 异常处理与错误模型 | Python 3.11–3.15 | 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试 | 行为测试 + 人工评审 |
| [PY-FIO-001](./rules/PY-FIO-001.md) | 【强制】 | 第11章 文件、路径、编码与序列化 | Python 3.11–3.15 | 文本文件与子进程管道读写必须显式声明 UTF-8 编码协议并禁止用 `errors="ignore"` 掩盖解码错误 | ruff `PLW1514`（candidate） + 行为测试 + 人工评审 |
| [PY-FIO-002](./rules/PY-FIO-002.md) | 【推荐】 | 第11章 文件、路径、编码与序列化 | Python 3.11–3.15 | 文件写入应原子化：写临时文件后 os.replace，防半成品 | 行为测试 + 人工评审 |
| [PY-FUN-001](./rules/PY-FUN-001.md) | 【强制】 | 第5章 函数、参数与调用语义 | Python 3.11–3.15 | 避免默认参数导致意外共享可变状态 | ruff `B006`（configured） + 行为测试 + 人工评审 |
| [PY-FUN-002](./rules/PY-FUN-002.md) | 【强制】 | 第5章 函数、参数与调用语义 | Python 3.11–3.15 | 循环内构建延迟执行的闭包时必须显式捕获当次迭代值 | ruff `B023`（configured） + 行为测试 + 人工评审 |
| [PY-FUN-003](./rules/PY-FUN-003.md) | 【推荐】 | 第5章 函数、参数与调用语义 | Python 3.11–3.15 | 纯计算与副作用应分离：核心逻辑可单测，IO 放在边缘 | 行为测试 + 人工评审 |
| [PY-ITR-001](./rules/PY-ITR-001.md) | 【强制】 | 第4章 集合、迭代器与生成器 | Python 3.11–3.15 | 一次性迭代器不得在未明确物化或重放契约下被重复消费 | 行为测试 + 人工评审 |
| [PY-ITR-002](./rules/PY-ITR-002.md) | 【推荐】 | 第4章 集合、迭代器与生成器 | Python 3.11–3.15 | 生成器与迭代器资源应显式关闭，优先用上下文管理器管理生命周期 | 行为测试 + 人工评审 |
| [PY-LLM-001](./rules/PY-LLM-001.md) | 【强制】 | 第23章 AI 应用工程实践 | Python 3.11–3.15 | 模型输出必须按外部不可信输入执行独立确定性校验，保持候选计数守恒且高风险副作用须人工确认 | 行为测试 + 人工评审 |
| [PY-LLM-002](./rules/PY-LLM-002.md) | 【推荐】 | 第23章 AI 应用工程实践 | Python 3.11–3.15 | 提示词与模型配置应版本化管理，变更须跑固定评测集 | 行为测试 + 人工评审 |
| [PY-LOG-001](./rules/PY-LOG-001.md) | 【推荐】 | 第10章 日志、上下文与资源生命周期 | Python 3.11–3.15 | 日志应带结构化上下文与关联 ID，消息模板与参数分离 | 行为测试 + 人工评审 |
| [PY-LOG-002](./rules/PY-LOG-002.md) | 【强制】 | 第10章 日志、上下文与资源生命周期 | Python 3.11–3.15 | 异常日志必须保留堆栈并脱敏，禁止把秘密与个人数据写进日志 | 行为测试 + 人工评审 |
| [PY-LOG-003](./rules/PY-LOG-003.md) | 【参考】 | 第10章 日志、上下文与资源生命周期 | Python 3.11–3.15 | 按可行动性选择日志级别：ERROR 须有人处理，DEBUG 默认关闭 | 行为测试 + 人工评审 |
| [PY-MEM-001](./rules/PY-MEM-001.md) | 【参考】 | 第22章 数据工程、性能与内存 | Python 3.11–3.15 | 大规模记录处理应区分逐行读取、有界分批写出与全量结果累计的内存边界，缓存需明确淘汰与对象生命周期 | 行为测试 + 人工评审 |
| [PY-MOD-001](./rules/PY-MOD-001.md) | 【强制】 | 第2章 模块、导入与文档字符串 | Python 3.11–3.15 | 公共与可复用模块在导入阶段不得产生不可控的外部副作用 | 行为测试 + 人工评审 |
| [PY-MOD-002](./rules/PY-MOD-002.md) | 【强制】 | 第2章 模块、导入与文档字符串 | Python 3.11–3.15 | 生产代码禁止通配符导入并应通过 `__all__` 明确公共导出边界 | ruff `F403`（configured） + 行为测试 + 人工评审 |
| [PY-MOD-003](./rules/PY-MOD-003.md) | 【推荐】 | 第2章 模块、导入与文档字符串 | Python 3.11–3.15 | 循环导入应通过拆分共享模块或依赖倒置消除，不靠延迟导入掩盖 | 行为测试 + 人工评审 |
| [PY-NAM-001](./rules/PY-NAM-001.md) | 【推荐】 | 第1章 命名、布局与格式 | Python 3.11–3.15 | 对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数 | 行为测试 + 人工评审 |
| [PY-NAM-002](./rules/PY-NAM-002.md) | 【参考】 | 第1章 命名、布局与格式 | Python 3.11–3.15 | 布尔与集合命名应自明：布尔用 is/has/can 前缀，集合用复数 | 行为测试 + 人工评审 |
| [PY-NET-001](./rules/PY-NET-001.md) | 【强制】 | 第15章 网络请求与外部调用 | Python 3.11–3.15 | 外部网络调用必须设置单次超时与单调时钟整体预算，非幂等写入在结果未知时严禁盲目自动重试 | 行为测试 + 人工评审 |
| [PY-NET-002](./rules/PY-NET-002.md) | 【推荐】 | 第15章 网络请求与外部调用 | Python 3.11–3.15 | HTTP 客户端应复用会话与连接池并显式配置池上限 | 行为测试 + 人工评审 |
| [PY-NUM-001](./rules/PY-NUM-001.md) | 【强制】 | 第12章 时间、数值与精度 | Python 3.11–3.15 | 金额、税率与清结算计算必须使用 `Decimal` 或最小整数单位并显式声明业务合同舍入策略 | 行为测试 + 人工评审 |
| [PY-OBJ-001](./rules/PY-OBJ-001.md) | 【强制】 | 第3章 对象模型、数据类型与引用语义 | Python 3.11–3.15 | 复制含嵌套可变状态的业务对象时必须明确保证隔离边界 | 行为测试 + 人工评审 |
| [PY-OBJ-002](./rules/PY-OBJ-002.md) | 【强制】 | 第3章 对象模型、数据类型与引用语义 | Python 3.11–3.15 | 判空必须使用 `is None` / `is not None` 且避免以真值测试混淆 `None`、`0` 与空容器 | ruff `E711`（configured） + 行为测试 + 人工评审 |
| [PY-OBJ-003](./rules/PY-OBJ-003.md) | 【推荐】 | 第3章 对象模型、数据类型与引用语义 | Python 3.11–3.15 | 定义相等语义时 eq 与 hash 必须一致，可变对象慎入集合 | 行为测试 + 人工评审 |
| [PY-PER-001](./rules/PY-PER-001.md) | 【推荐】 | 第22章 数据工程、性能与内存 | Python 3.11–3.15 | 性能优化应先测量定位热点，再改并复测，禁止凭感觉优化 | 行为测试 + 人工评审 |
| [PY-PER-002](./rules/PY-PER-002.md) | 【参考】 | 第22章 数据工程、性能与内存 | Python 3.11–3.15 | 批量操作应合并往返：批量写、预取与连接复用优先于逐条调用 | 行为测试 + 人工评审 |
| [PY-PKG-001](./rules/PY-PKG-001.md) | 【推荐】 | 第18章 环境、包管理与构建发布 | Python 3.11–3.15 | 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖 | 行为测试 + 人工评审 |
| [PY-PKG-002](./rules/PY-PKG-002.md) | 【参考】 | 第18章 环境、包管理与构建发布 | Python 3.11–3.15 | 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖 | 行为测试 + 人工评审 |
| [PY-RES-001](./rules/PY-RES-001.md) | 【强制】 | 第10章 日志、上下文与资源生命周期 | Python 3.11–3.15 | 明确资源所有权并在正常与异常路径下确定释放自有资源，不得误关调用方借入资源 | 行为测试 + 人工评审 |
| [PY-SEC-001](./rules/PY-SEC-001.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值 | 行为测试 + 人工评审 |
| [PY-SEC-002](./rules/PY-SEC-002.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本 | 行为测试 + 人工评审 |
| [PY-SEC-003](./rules/PY-SEC-003.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | 子进程必须以参数列表调用并禁用 shell，外部输入不得拼进命令字符串 | 行为测试 + 人工评审 |
| [PY-SEC-004](./rules/PY-SEC-004.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入 | 行为测试 + 人工评审 |
| [PY-SEC-005](./rules/PY-SEC-005.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | 外部路径必须规范化后校验仍在允许根目录内，防路径穿越 | 行为测试 + 人工评审 |
| [PY-SEC-006](./rules/PY-SEC-006.md) | 【强制】 | 第20章 安全编码及配置管理 | Python 3.11–3.15 | 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较 | 行为测试 + 人工评审 |
| [PY-TIM-001](./rules/PY-TIM-001.md) | 【强制】 | 第12章 时间、数值与精度 | Python 3.11–3.15 | 跨系统与持久化事件时刻必须使用带时区的 UTC `datetime`，耗时与超时预算必须使用单调时钟 | ruff `DTZ005`（configured） + 行为测试 + 人工评审 |
| [PY-TIM-002](./rules/PY-TIM-002.md) | 【参考】 | 第12章 时间、数值与精度 | Python 3.11–3.15 | 时区转换只在系统边界做，内部统一 UTC 存储与计算 | 行为测试 + 人工评审 |
| [PY-TST-001](./rules/PY-TST-001.md) | 【强制】 | 第19章 测试与工程质量门禁 | Python 3.11–3.15 | 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过 | 行为测试 + 人工评审 |
| [PY-TST-002](./rules/PY-TST-002.md) | 【推荐】 | 第19章 测试与工程质量门禁 | Python 3.11–3.15 | 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境 | 行为测试 + 人工评审 |
| [PY-TST-003](./rules/PY-TST-003.md) | 【推荐】 | 第19章 测试与工程质量门禁 | Python 3.11–3.15 | 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例 | 行为测试 + 人工评审 |
| [PY-TST-004](./rules/PY-TST-004.md) | 【参考】 | 第19章 测试与工程质量门禁 | Python 3.11–3.15 | 替身只应替换外部边界，核心逻辑用真实对象验证 | 行为测试 + 人工评审 |
| [PY-TYP-001](./rules/PY-TYP-001.md) | 【强制】 | 第7章 类型注解与公共接口 | Python 3.11–3.15 | 已知类型的调用应满足声明的参数契约 | mypy `arg-type`（configured） + 行为测试 + 人工评审 |
| [PY-TYP-002](./rules/PY-TYP-002.md) | 【推荐】 | 第7章 类型注解与公共接口 | Python 3.11–3.15 | 未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散 | 行为测试 + 人工评审 |
| [PY-TYP-003](./rules/PY-TYP-003.md) | 【参考】 | 第7章 类型注解与公共接口 | Python 3.11–3.15 | 用 Literal、Final、NewType 把取值域与标识类型写进类型 | 行为测试 + 人工评审 |
| [PY-VAL-001](./rules/PY-VAL-001.md) | 【强制】 | 第8章 类型收窄与输入校验 | Python 3.11–3.15 | 外部输入进入业务逻辑前必须按契约校验 | 行为测试 + 人工评审 |
| [PY-VAL-002](./rules/PY-VAL-002.md) | 【推荐】 | 第8章 类型收窄与输入校验 | Python 3.11–3.15 | 批量输入校验应聚合报告全部错误，单条命令快速失败 | 行为测试 + 人工评审 |
| [PY-WEB-001](./rules/PY-WEB-001.md) | 【推荐】 | 第21章 Web API 与框架实践 | Python 3.11–3.15 | Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`） | 行为测试 + 人工评审 |
| [PY-WEB-002](./rules/PY-WEB-002.md) | 【推荐】 | 第21章 Web API 与框架实践 | Python 3.11–3.15 | 列表接口应分页并设上限，游标分页优于深偏移 | 行为测试 + 人工评审 |
| [PY-WEB-003](./rules/PY-WEB-003.md) | 【推荐】 | 第21章 Web API 与框架实践 | Python 3.11–3.15 | 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确 | 行为测试 + 人工评审 |
| [PY-WEB-004](./rules/PY-WEB-004.md) | 【参考】 | 第21章 Web API 与框架实践 | Python 3.11–3.15 | 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本 | 行为测试 + 人工评审 |
<!-- /derived -->
