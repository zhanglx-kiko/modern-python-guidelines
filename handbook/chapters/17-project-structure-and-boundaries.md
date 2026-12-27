# 第17章 项目结构与模块边界

> **本章关联正式规则**：
> - [PY-ARC-001 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖](../rules/PY-ARC-001.md)（【推荐】，CLI 退出码交付见 §3.4）
> - [PY-CLI-001 CLI 应分离 stdout 与 stderr 并用退出码表达结果类别](../rules/PY-CLI-001.md)（【推荐】）
> - [PY-CLI-002 CLI 参数应在入口快速校验并给出可行动的用法提示](../rules/PY-CLI-002.md)（【参考】）

## 1. 本章解决什么工程问题

Python 项目目录结构表面自由，实则极易在增长到几十个模块后失控：

1. **盲目套用单一模板**：不管写的是 300 行 CLI、对外发布的 PyPI SDK 还是大型 Web 服务，强行套用同一套深层目录树（或照搬 Java 的 `controller/service/impl/dao/dto/vo`），造成大量样板和循环依赖。
2. **业务逻辑与框架死耦合**：把核心计算和校验直接写在 FastAPI 路由函数、Django View、Click 命令函数或 ORM 模型方法里，导致不启动 Web 服务或数据库就跑不了核心单元测试。
3. **flat layout 隐藏“未安装即可导入”的打包缺陷**：发布到 PyPI 的库在本地 `pytest` 时因为根目录在 `sys.path` 而全绿，打包成 wheel 安装后却漏掉了子包或数据文件。
4. **CLI 协议混乱**：错误信息和 JSON 数据全混打在 `stdout` 里，失败时仍然返回退出码 `0`，下游脚本完全无法自动化串联。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的通用应用、Web 服务、公共库/SDK 与 CLI 工具。
- **核心原则**：没有一种目录结构适合所有项目；目录结构应直接反映项目交付形态（发布包 vs 非发布应用）与依赖方向。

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
2. **退出码按下表分工，并写进 `--help` 或文档**（与 [PY-CLI-001](../rules/PY-CLI-001.md) 同一口径）：

   | 退出码 | 含义 | 典型情形 |
   | --- | --- | --- |
   | `0` | 成功 | 全部处理完成，包括空输入 |
   | `2` | 用法/参数错误 | 参数缺失、未知选项、取值非法；这正是 `argparse` 解析失败时的默认退出码，别再把它改映射成别的码 |
   | `1` | 运行失败 | 文件读不了、解码失败、依赖服务不可用等程序级失败 |
   | `3` | 部分记录失败 | 批处理跑完了，但有记录被逐条拒绝；报告照常输出，调用方靠这个码决定要不要人工介入 |

   不是每个工具都需要 `3`：没有「部分成功」语义的工具用 `0`/`1`/`2` 就够了。但只要区分，部分失败就用 `3`，不要占用 `2`——`2` 留给用法错误，脚本才能分清「我参数写错了」和「数据有几行坏了」。
3. **编码鲁棒性**：面向跨平台管道输出结构化 JSON 时，考虑使用 `ensure_ascii=True` 保证默认本地代码页与 UTF-8 管道均无损解析（如 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）。
4. **支持 `python -m <package>` 与可注入 `argv`**：入口函数签名为 `def main(argv: Sequence[str] | None = None) -> int:`，测试既可进程内直调也可子进程端到端调用。

---

## 4. 实战案例：同一补货业务函数分别由库接口与 CLI 调用

本仓库的补货单样板是“业务核与入口解耦”的直接示范：

- **可复用库核心**：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 提供纯内存流接口 `import_replenishment_lines(lines: Iterable[str])` 与文件入口 `import_replenishment_file(path: Path | str)`，返回汇总报告 `ImportReport`（字段冻结，内部两个列表仍可变），内部零 `print()`、零 `sys.exit()`、零 `argparse` 依赖。任何上层 Web 接口、批处理作业或单元测试都可以直接调用它。
- **稳定包导出**：[`examples/replenishment/__init__.py`](../../examples/replenishment/__init__.py) 通过 `__all__` 显式暴露公共符号，供外部按包名导入。
- **薄 CLI 适配层**：[`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py) 只负责解析命令行参数、捕获文件/解码级异常写 `stderr`、将 `ImportReport` 序列化为 ASCII 安全 JSON 输出到 `stdout`，最后把结果类别映射成退出码。映射就这么几行，单独抽出来最好测：

```python
def exit_code(*, usage_error: bool, runtime_error: bool, failed_count: int) -> int:
    if usage_error:  # argparse 解析失败默认就是 2，捕获 SystemExit 时原样保留
        return 2
    if runtime_error:  # 文件读不了、解码失败等程序级失败
        return 1
    return 3 if failed_count else 0  # 跑完了，但有记录被逐条拒绝
```

> 说明：仓库里的补货单样板目前还是旧口径（用法错误归 `1`、部分记录失败返回 `2`），与上表不一致。样板迁移到新口径时，`__main__.py` 的模块文档、README 的预期退出码和相关测试要一起改；新写的工具直接按上表来。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `__all__` 显式重导出、接口签名一致性 | mypy `strict = true`（`no_implicit_reexport`） | 业务是否与框架耦合、目录布局是否匹配项目交付形态、CLI `stdout`/`stderr`/退出码契约是否合理 |
| CLI 行为与退出码 | 须通过子进程端到端测试（如 [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py)）验证 | 静态检查器无法验证退出码与流分离 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-ARC-001](../rules/PY-ARC-001.md) · [PY-CLI-001](../rules/PY-CLI-001.md) · [PY-CLI-002](../rules/PY-CLI-002.md)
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

CLI 是给脚本和人共用的接口。§3.4 的流分离和退出码表之外，再补一条：参数在入口就校验完，非法输入在产生任何副作用之前失败，报错要能照着改（哪个参数、期望什么、实际给了什么），而不是甩一句「invalid argument」。自动化靠退出码判断成败、不靠解析文案，所以文案可以改，码的含义不能悄悄变。

`--dry-run` 是个好东西，但它和真实执行是两条代码路径，迟早漂移：dry-run 说没问题，真跑时权限不够照样失败，所以它只能当预检、不能当保证。危险操作默认要确认，自动化场景再用显式的 `--yes` 放行，别为了图省事默认静默执行。还有个细节：给人看的进度和给机器看的 JSON 最好分开模式，混在一起两边都不讨好。

相关正式规则：[PY-CLI-001](../rules/PY-CLI-001.md)、[PY-CLI-002](../rules/PY-CLI-002.md)。
