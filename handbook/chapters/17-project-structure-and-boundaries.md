# 第17章 项目结构与模块边界

> **本章关联正式规则**：[PY-ARC-001 核心业务逻辑应与 CLI/Web 框架入口解耦并通过稳定数据契约与退出码交付](../rules/PY-ARC-001.md)（【推荐】，已配套补货单库核心与 CLI 分离源码及子进程契约测试）。

## 1. 本章解决什么工程问题

Python 项目目录结构表面自由，实则极易在增长到几十个模块后失控：

1. **盲目套用单一模板**：不管写的是 300 行 CLI、对外发布的 PyPI SDK 还是大型 Web 服务，强行套用同一套深层目录树（或照搬 Java 的 `controller/service/impl/dao/dto/vo`），造成大量样板和循环依赖。
2. **业务逻辑与框架死耦合**：把核心计算和校验直接写在 FastAPI 路由函数、Django View、Click 命令函数或 ORM 模型方法里，导致不启动 Web 服务或数据库就跑不了核心单元测试。
3. **flat layout 隐藏“未安装即可导入”的打包缺陷**：发布到 PyPI 的库在本地 `pytest` 时因为根目录在 `sys.path` 而全绿，打包成 wheel 安装后却漏掉了子包或数据文件。
4. **CLI 协议混乱**：错误信息和 JSON 数据全混打在 `stdout` 里，失败时仍然返回退出码 `0`，下游脚本完全无法自动化串联。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的通用应用、Web 服务、公共库/SDK 与 CLI 工具。
- **核心原则**：**严禁强制所有 Python 项目采用同一种目录结构**；目录结构应直接反映项目交付形态（发布包 vs 非发布应用）与依赖方向。

---

## 3. 核心工程决策

### 3.1 四类项目形态的结构差异与 `src` vs `flat` 选型

| 项目形态 | 推荐布局 | 目录关注点 |
| --- | --- | --- |
| **对外公共库 / SDK（需构建 wheel 发布）** | **优先 `src/<pkg>/` layout** | 强制测试运行在已安装的分发包之上，及早暴露 `pyproject.toml` 漏打包文件、相对路径或隐式导入根目录的问题 |
| **非发布业务应用 / 规范验证工程（如本仓库）** | `flat` layout 或按域组织顶层包均可 | `[tool.uv] package = false` 时，`flat` layout（如 `examples/`、`tools/`、`tests/`）直接清晰、少一层目录嵌套 |
| **Web 服务 / 微服务** | 按业务领域分包（`orders/`、`inventory/`）加独立 `api/`、`infra/` 适配层 | 避免按技术名词横切（把 50 个业务全塞进一个巨型 `views.py` 和 `models.py`） |
| **独立 CLI 工具** | 核心库模块 + 薄 `__main__.py` / `cli.py` + `pyproject.toml` `[project.scripts]` | 业务不依赖 `argparse`/`sys.exit`，既可命令行调用也可作为库导入 |

### 3.2 模块职责与单向依赖原则

无论目录如何组织，模块之间的依赖方向必须保持**单向、清晰、可测试**：

```text
入口与外部适配层（CLI / HTTP 路由 / 消息消费者）
        │  解析外部输入 -> 强类型内部对象（PY-VAL-001）
        ▼
应用用例编排层（事务边界、流程协调、端口接口 Protocol）
        │
        ▼
核心领域与纯计算层（不依赖 Web 框架、CLI、具体数据库驱动）
        ▲
基础设施实现层（SQLite/SQLAlchemy 仓储、HTTP 客户端、配置加载，实现端口 Protocol）
```

- **不要为了分层而制造空壳透传**：如果一个小型脚本或工具只有纯解析与计算，直接采用“业务模块 + 薄入口模块”两层即可，不必硬造四层文件夹。
- **基础设施边界**：环境变量读取、数据库连接创建与日志初始化集中在应用组装入口（Composition Root），向下以参数或构造器注入，避免底层业务模块到处偷读 `os.environ` 或全局单例。

### 3.3 公共 API 兼容性与 SDK 设计

编写供其他团队或外部用户使用的 Python 库/SDK 时：

1. **明确公共 API 面**：通过顶层 `__init__.py` 的 `__all__` 与文档定义受支持的公共入口；内部模块与辅助函数以单下划线 `_internal` / `_helper` 标识。
2. **签名向后兼容演进**：
   - 新增可选参数放到仅关键字区（`*` 之后）并提供合理默认值；
   - 不轻易收紧已有入参类型或放宽已有返回值类型；
   - 必须变更或下线公共接口时，先发 `DeprecationWarning` 并在文档中注明替代方案与移除周期。
3. **提供 `py.typed` 标记文件（[PEP 561](https://peps.python.org/pep-0561/)）**：带完整类型注解的公共分发包应在包根目录放入空的 `py.typed` 文件，使下游用户的 mypy / Pyright 能直接读取库的类型签名。

### 3.4 CLI 参数、输出流与退出码契约

一个工程级 Python CLI 必须遵守四条基本协议：

1. **`stdout` 与 `stderr` 职责分离**：机器可解析的数据输出（如 JSON、CSV、表格结果）写往 `stdout`；人类诊断日志、警告与错误消息写往 `stderr`，确保调用方可以安全地 `mycli input.jsonl | jq ...`。
2. **退出码稳定可文档化**：`0` 表示完全成功；非零区分“参数/环境/文件级程序失败（如 `1`）”与“部分记录业务校验失败（如 `2`）”，并在文档和自动化测试中锁定。
3. **编码鲁棒性**：面向跨平台管道输出结构化 JSON 时，考虑使用 `ensure_ascii=True` 保证默认本地代码页与 UTF-8 管道均无损解析（如 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）。
4. **支持 `python -m <package>` 与可注入 `argv`**：入口函数签名为 `def main(argv: Sequence[str] | None = None) -> int:`，测试既可进程内直调也可子进程端到端调用。

---

## 4. 实战案例：同一补货业务函数分别由库接口与 CLI 调用

本仓库的补货单样板是“业务核与入口解耦”的直接示范：

- **可复用库核心**：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 提供纯内存流接口 `import_replenishment_lines(lines: Iterable[str])` 与文件入口 `import_replenishment_file(path: Path | str)`，返回汇总报告 `ImportReport`（字段冻结，内部两个列表仍可变），内部零 `print()`、零 `sys.exit()`、零 `argparse` 依赖。任何上层 Web 接口、批处理作业或单元测试都可以直接调用它。
- **稳定包导出**：[`examples/replenishment/__init__.py`](../../examples/replenishment/__init__.py) 通过 `__all__` 显式暴露公共符号，供外部按包名导入。
- **薄 CLI 适配层**：[`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) 仅负责解析命令行参数、捕获文件/解码级异常写 `stderr` 并返回 `1`、将 `ImportReport` 序列化为 ASCII 安全 JSON 输出到 `stdout`，并按 `report.failed_count` 返回 `0` 或 `2`。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `__all__` 显式重导出、接口签名一致性 | mypy `strict = true`（`no_implicit_reexport`） | 业务是否与框架耦合、目录布局是否匹配项目交付形态、CLI `stdout`/`stderr`/退出码契约是否合理 |
| CLI 行为与退出码 | 须通过子进程端到端测试（如 [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py)）验证 | 静态检查器无法验证退出码与流分离 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-ARC-001 核心业务逻辑应与 CLI/Web 框架入口解耦并通过稳定数据契约与退出码交付](../rules/PY-ARC-001.md)
- [第2章 模块、导入与文档字符串](./02-imports-and-docstrings.md)：`__main__`、`__all__` 与消除循环依赖。
- [第18章 环境、包管理与构建发布](./18-environments-packaging-and-release.md)：`src` layout 构建 wheel/sdist 与安装验证。
- [第21章 Web API 与框架实践](./21-web-apis-and-frameworks.md)：Web 路由层与业务核心分离实践。

---

## 7. 权威来源

- [Python Packaging User Guide — src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)（官方打包指南，核验日期：`2026-12-16`）
- [PEP 561 — Distributing and Packaging Type Information](https://peps.python.org/pep-0561/)（`pep`，Final，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — argparse & `__main__`](https://docs.python.org/3.15/library/__main__.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 核心业务校验与计算逻辑是否脱离了 Web 框架、CLI 参数解析与全局环境变量，能够直接编写纯单元测试？
2. 对外发布的包是否评估了 `src` layout 与 `py.typed`，并通过 `__all__` 划定公共边界？
3. 是否存在为了追求“整齐目录”而创建的空目录、空壳模块或无意义透传包装层？
4. CLI 入口是否严格区分了 `stdout`（数据）与 `stderr`（错误），并定义了稳定退出码？
5. 是否存在底层业务模块反向导入顶层入口或基础设施具体实现类的依赖倒置？

---

## 补充：常用写法与取舍

CLI 是给脚本和人共用的接口，两个约定最重要。结果写 stdout、诊断写 stderr——进度信息混进 stdout，`tool export | jq` 当场解析失败，半夜的定时任务就这么挂的；退出码分工明确，0 成功、参数错误（惯例是 2）和运行失败用不同非零码，自动化靠它判断成败，不靠解析文案。参数在入口就校验完，非法输入在产生任何副作用之前失败。

`--dry-run` 是个好东西，但它和真实执行是两条代码路径，迟早漂移：dry-run 说没问题，真跑时权限不够照样失败，所以它只能当预检、不能当保证。危险操作默认要确认，自动化场景再用显式的 `--yes` 放行，别为了图省事默认静默执行。还有个细节：给人看的进度和给机器看的 JSON 最好分开模式，混在一起两边都不讨好。

相关正式规则：[PY-CLI-001](../rules/PY-CLI-001.md)、[PY-CLI-002](../rules/PY-CLI-002.md)。
