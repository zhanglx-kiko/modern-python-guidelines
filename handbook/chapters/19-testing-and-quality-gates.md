# 第19章 测试与工程质量门禁

> **本章关联正式规则**：
> - [PY-TST-001 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过](../rules/PY-TST-001.md)（【强制】，本章侧重防假绿灯）
> - [PY-TST-002 测试应彼此独立：不共享可变状态、不依赖执行顺序与外部环境](../rules/PY-TST-002.md)（【推荐】）
> - [PY-TST-003 边界与异常路径应参数化覆盖：空、零、极值、非法输入各有其例](../rules/PY-TST-003.md)（【推荐】）
> - [PY-TST-004 替身只应替换外部边界，核心逻辑用真实对象验证](../rules/PY-TST-004.md)（【参考】）

## 1. 本章解决什么工程问题

许多团队明明配置了 linter、类型检查和 pytest，却依然不断把低级故障带进主干，根源往往不是“没工具”，而是**质量门禁存在虚假绿灯**：

1. **只测快乐路径，不测边界与反例**：测试了 `boxes = 3` 却漏测 `True`、`0`、`"3"`、`1_000_000` 上限与孤立代理项。
2. **过度 Mock 把测试写成实现复读机**：把数据库、文件解析和核心校验全部 Mock 掉，结果改坏真实 SQL 或事务回滚时，Mock 测试依然全绿。
3. **工具配置弱化或失效却静默通过**：`pyproject.toml` 拼错 mypy 选项（如 `warn_unreachble = true`）、局部 override 关掉 `arg-type`、子目录 `ruff.toml` 忽略 `F401`、或者 `PYTEST_ADDOPTS=--collect-only` 导致一条测试都没跑却退出码为 `0`！
4. **混淆只读验收与自动写入**：在“只读检查”入口意外启用 `ruff --fix`、mypy `junit_xml` 或 pytest `--junitxml`，静默篡改或覆盖仓库正式文件。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 工程的测试体系设计与自动化质量门禁建设。
- **本仓库实测工具基线**：`Ruff 0.17.7`、`mypy 2.4.1`、`pytest 9.2.0`、`uv 0.13.15`（在 `CPython 3.11.18`、`3.14.11`、`3.15.3` 实机验证）。

---

## 3. 核心工程决策

### 3.1 单元测试、集成测试与契约测试的分工

| 测试层次 | 验证目标 | 依赖策略 | 本仓库真实案例 |
| --- | --- | --- | --- |
| **单元测试** | 纯函数计算、类型收窄、边界值、异常链、状态隔离 | 零外部网络，优先真实对象与纯内存数据 | [`tests/test_rule_py_val_001.py`](../../tests/test_rule_py_val_001.py)、[`tests/test_rule_py_fun_001.py`](../../tests/test_rule_py_fun_001.py) |
| **局部真实依赖集成测试** | 真实文件系统编码、真实临时 SQLite 持久化回滚、真实子进程 CLI 行为 | 使用 `tmp_path` 隔离临时目录与临时数据库，**禁止**写入共享/生产环境 | [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py)、[`tests/test_rule_py_dbt_001.py`](../../tests/test_rule_py_dbt_001.py) |
| **契约与门禁回归测试** | 派生文档一致性、工具精确诊断命中、只读防覆盖、审计插件防绕过 | 在隔离副本目录注入故障，验证门禁**确实拒绝坏状态且不修改正式文件** | [`tests/test_generate.py`](../../tests/test_generate.py)、[`tests/test_check_diagnostics.py`](../../tests/test_check_diagnostics.py)、[`tests/test_verification_guards.py`](../../tests/test_verification_guards.py) |

### 3.2 `pytest` 实践：Fixture、参数化与绝对隔离

1. **优先 `tmp_path` 与独立加载，拒绝测试顺序依赖**：
   - 每个测试在自己的 `tmp_path` 中读写临时文件与临时数据库；
   - 测试带有全局/默认状态污染的反例（如 [`tests/test_rule_py_fun_001.py`](../../tests/test_rule_py_fun_001.py)）时，通过独立模块加载保证用例之间互不污染，调换执行顺序依然稳定通过。
2. **用 `@pytest.mark.parametrize` 覆盖边界矩阵，且断言独立于被测实现常量**：
   - 例如校验补货箱数上限时，不仅用参数化覆盖 `[1, 2, 3, 50, 10_000, 999_999, 1_000_000]`，还保留独立于 `MAX_BOXES_PER_RECORD` 常量的契约断言（`999_999`、`1_000_000` 通过，`1_000_001` 拒绝），防止有人同时改坏常量和实现却让测试照样通过。
3. **测试可重复性与确定性同步**：
   - 异步与并发测试使用 `asyncio.Event` / `threading.Barrier` 精确同步状态，避免靠 `time.sleep(0.2)` 制造偶发抖动（Flaky Test）；
   - 涉及时间或随机数时注入可控时钟或固定种子；
   - 不要通过无限放大 timeout、无理由 `@pytest.mark.skip` / `xfail` 或削弱断言来换取“全绿”。

### 3.3 Mock 与真实依赖的适用边界

- **何时应该用真实依赖**：文件系统（`tmp_path`）、JSON 序列化、标准库 `sqlite3` 事务、本仓库子进程 CLI 与校验函数——用真实对象跑起来极快，而且能捕获编码、SQL 约束和退出码等 Mock 永远模拟不出来的真实缺陷。
- **何时适合用 Fake / 轻量替身 / `monkeypatch`**：外部付费 API、第三方不稳定 HTTP 服务、难以在每台机器触发的极端底层异常（例如 [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py) 在实测完真实 2500 层嵌套 JSON 后，另用 `monkeypatch` 确定性验证所有 Python 版本上的 `RecursionError` 隔离分支）。
- **警惕“验证调用次数胜过验证结果”**：过度断言 `mock.assert_called_once_with(...)` 会把测试绑定到内部私有实现细节上，一重构就碎，却测不出真实业务输出是否正确。

### 3.4 覆盖率的价值与局限

- **价值**：行覆盖率与分支覆盖率（如 `coverage.py` 的 `branch = true`）非常适合用来**发现完全未测到的错误处理分支和死代码**。
- **局限**：**100% 行覆盖率不代表没有 Bug！** 仅调用一次 `validate_boxes(3)` 就能覆盖核心路径，却完全测不出 `isinstance(True, int)` 的布尔放行缺陷或 `1_000_000` 边界越界。因此高风险路径必须围绕**输入等价类、边界值、异常与恢复状态**设计用例，而不是为了凑百分比写无断言的“刷覆盖率测试”。

### 3.5 四类质量工具的职责划分与“反虚假绿灯”机制

| 工具 | 核心职责 | 无法替代的领域 |
| --- | --- | --- |
| **Ruff Formatter** | 统一缩进、引号、换行与 88 列宽机械版式 | 语义命名、逻辑结构 |
| **Ruff Linter** | 高速静态 AST 规则（语法、未用导入、导入排序、局部 `B006` 等） | 跨函数类型推断、动态运行时语义与业务契约 |
| **mypy（strict）** | 跨模块静态类型契约检查（`arg-type`、`no-untyped-def`、`warn_unreachable` 等） | `Any` 边界、外部 JSON/HTTP 运行期校验、并发/事务语义 |
| **pytest** | 运行期业务行为、正反例对比、异常边界、事务持久性与工具回归验证 | 未编写用例的隐蔽分支 |

**门禁防假绿的三个做法**（本仓库 CI 就这么跑的）：
1. **统一前置只读预检**：在启动任何检查器或测试子进程前，先核验工具配置白名单、子目录配置层级与外部覆盖环境变量（如 `RUFF_OUTPUT_FILE`、`PYTEST_ADDOPTS`、`junit_xml`、`fix = true`），阻断任何可能覆盖正式文件的只读违约；
2. **工具精确诊断正反例验收（[`tools/check_diagnostics.py`](../../tools/check_diagnostics.py)）**：不仅检查合规源码零告警，还以规则元数据为唯一事实源验证故意违规夹具在精确 AST 跨度上命中预期错误码，同时证明运行期语义反例在静态检查下为零告警（如实揭示静态工具边界）；
3. **三阶段 `pytest` 执行审计（[`tools/_pytest_audit_plugin.py`](../../tools/_pytest_audit_plugin.py)）**：不单凭退出码 `0` 判定通过，而是通过原生钩子核对 `setup`/`call`/`teardown` 三阶段状态、完整参数化 `nodeid` 唯一性、独立 AST 测试发现数量以及零 `collect-only`/零意外跳过（含 `teardown` 跳过）。

### 3.6 CI、失败证据与缺陷回归闭环

- **每个线上 Bug 或审核缺陷都必须写成“先复现失败、修复后通过”的自动化回归测试**；
- **交付验收证据要具体可核验**：记录实际命令、Python 精确正式版本、工具锁定版本、退出码、收集/执行/通过/失败/跳过统计与耗时，明确区分已验证项与未验证项，不要把“构建通过”或“静态检查通过”包装成完整行为验收。

---

## 4. 为什么测试进程成功仍可能没有完成验收

CI 绿了，你就敢发版吗？先看一份只有计数的报告：收集、执行、通过都是 1，失败却是 -1——只判断 `failed_count > 0` 的门禁会把这份报告放行。把失败改成 0 再看：要是实际跑的是另一个同名测试，计数照样对得上，绿灯照样亮。所以计数对不上只是最粗的一层，门禁还得逐个核对跑的是哪些测试、各阶段有没有真执行、和预期集合差没差（[计数样例](../../examples/patterns/engineering_contracts.py)先把负数和布尔值这类不可能的计数拒掉）。

下面四种假绿都真实发生过，现在各自有一条隔离的负向回归测试盯着（[`tests/test_verification_guards.py`](../../tests/test_verification_guards.py)、[`tests/test_check_diagnostics.py`](../../tests/test_check_diagnostics.py)）：

1. **仅收集不执行假绿**：设置 `PYTEST_ADDOPTS=--collect-only` 时，原生 `pytest` 返回退出码 `0`，但一条测试都没跑；通过三阶段审计插件 + 环境变量预检可靠阻断；
2. **自定义发现过滤隐藏失败用例**：在 `[tool.pytest.ini_options]` 中用 `python_functions` 过滤掉失败的 CLI 测试，原生 `pytest` 依然退出 `0`；通过独立 AST 必跑测试发现与配置白名单可靠拦截；
3. **mypy 拼错配置项仍返回 0**：将 `warn_unreachable` 拼错为 `warn_unreachble` 时，mypy 仅向 `stderr` 打印 `Unrecognized option` 但退出码仍为 `0`；通过严格配置白名单与非 `LOG:` stderr 分类可靠阻断；
4. **只读验收意外写入文件**：配置 `fix = true`、`[tool.mypy].junit_xml = "uv.lock"` 或 `RUFF_OUTPUT_FILE=uv.lock` 会在检查过程中覆盖正式文件；通过统一前置门禁 + 子进程环境隔离可靠阻断。

---

## 5. 工具覆盖与验证边界

- 本仓库使用 `Ruff 0.17.7`、`mypy 2.4.1` 和 `pytest 9.2.0`。[验证工作流](../../.github/workflows/verify.yml) 在 Ubuntu 和 Windows 上运行 `tools.generate --check`、`tools.check_diagnostics` 和 `tools.verify`，并在 Ubuntu 上构建文档站、核对页面。请在 [GitHub Actions](https://github.com/zhanglx-kiko/modern-python-guidelines/actions/workflows/verify.yml) 中按提交核对各任务的结果。
- 当前工作流未配置 `coverage.py` 覆盖率阈值或第三方漏洞扫描。

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-TST-001](../rules/PY-TST-001.md) · [PY-TST-002](../rules/PY-TST-002.md) · [PY-TST-003](../rules/PY-TST-003.md) · [PY-TST-004](../rules/PY-TST-004.md)
- [凡例第 7 节：工具覆盖程度与验证状态分离](../conventions.md#7-工具覆盖程度与验证状态分离)
- [第24章 AI Coding Agent 协同规约](./24-ai-coding-agents.md)：AI 交付前真实命令验证与禁止虚构测试结果。
- [CONTRIBUTING.md](../../CONTRIBUTING.md)：本仓库的干净隔离环境复现流程。

---

## 7. 权威来源

- [pytest Documentation — Exit Codes, Hooks & Writing Plugins](https://docs.pytest.org/en/stable/reference/exit-codes.html)（`tool-docs`，核验日期：`2026-12-16`）
- [Coverage.py Documentation — Branch Coverage measurement](https://coverage.readthedocs.io/en/latest/branch.html)（`tool-docs`，核验日期：`2026-12-16`）
- [Ruff Linter & Formatter Documentation](https://docs.astral.sh/ruff/linter/)（`tool-docs`，核验日期：`2026-12-16`）
- [mypy Documentation — Config File & Command Line](https://mypy.readthedocs.io/en/stable/config_file.html)（`tool-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 新增功能与缺陷修复是否同时覆盖了正常路径、关键边界值、非法输入与异常恢复路径？
2. 断言是否验证了真实业务结果或持久化状态，而非仅用过度 Mock 验证内部私有调用顺序？
3. 是否存在无正当理由的 `skip`/`xfail`、随意 `sleep` 同步或彼此依赖执行顺序的测试？
4. CI 与本地只读验收命令是否防止了 `--collect-only`、局部配置弱化或覆盖仓库文件？
5. 静态检查无法覆盖的规则（如业务校验、事务回滚、取消传播）是否都有配对的行为测试托底？

---

## 补充：常用写法与取舍

测试最怕假绿灯。共享可变状态、依赖执行顺序的测试，单独跑全过、并行跑随机红；红几次之后大家就不看结果了，门禁形同虚设，真回归混进来也没人拦。算一下：两千个测试、每个只有 1% 的概率偶发失败，一次全量跑几乎必然有红的。每个测试自备状态，时间、随机、网络注入或冻结。边界用参数化表铺开：空、零、极值、非法输入各一例，期望值独立写，别拿实现算期望。

隔离和真实之间要找平衡。每个测试都起真实数据库，套件慢到没人愿意本地跑，最后大家绕过它提交；全 mock 又测不出迁移脚本和真实 SQL 的问题。替身只替换外部边界、核心逻辑用真实对象，是个可操作的切分。冻结时间也有盲区：夏令时切换、跨月这类真实时钟行为，冻结了就永远测不到，关键路径留一两条不冻结的。mock 内部实现等于把实现抄进测试，重构即全红，还测不出真问题。

相关正式规则：[PY-TST-002](../rules/PY-TST-002.md)、[PY-TST-003](../rules/PY-TST-003.md)、[PY-TST-004](../rules/PY-TST-004.md)。
