# Python 版本策略与验证范围

- **官方版本事实核验日期**：`2026-12-15`
- **核验依据**：
  - Python Developer's Guide — Status of Python versions：<https://devguide.python.org/versions/>
  - 发布计划 PEP：PEP 745（Python 3.14，Active：<https://peps.python.org/pep-0745/>）、PEP 790（Python 3.15，Active：<https://peps.python.org/pep-0790/>）、PEP 826（Python 3.16，Active：<https://peps.python.org/pep-0826/>）、PEP 686（Make UTF-8 mode default，Final，Python 3.15：<https://peps.python.org/pep-0686/>）
  - Python.org 发布说明：Python 3.11.18（<https://www.python.org/downloads/release/python-31118/>）、Python 3.14.11（<https://www.python.org/downloads/release/python-31411/>）、Python 3.15.3（<https://www.python.org/downloads/release/python-3153/>）

---

## 1. Python 官方生命周期（2026-12-15 核验事实）

CPython 采用年度发布周期（每个次版本约 5 年维护期：前段 bugfix 阶段、后段仅安全修复 security 阶段），**Python 官方并不存在类似 Java 的官方 LTS（Long-Term Support）制度**。截至 `2026-12-15`，官方维护分支状态如下：

| 分支 | 发布计划 | 官方状态 | 首个正式发布日 | 计划停止维护（EOL） | 参考补丁与说明（不表示最新） |
| --- | --- | --- | --- | --- | --- |
| `3.11` | PEP 664 | `security`（仅源码安全更新） | `2022-10-24` | `2027-10` | `3.11.18`（`2026-10-25`） |
| `3.12` | PEP 693 | `security` | `2023-10-02` | `2028-10` | `3.12.16` |
| `3.13` | PEP 719 | `security` | `2024-10-07` | `2029-10` | `3.13.18` |
| `3.14` | PEP 745 | `bugfix` | `2025-10-07` | `2030-10` | `3.14.11`（`2026-12-08`） |
| `3.15` | PEP 790 | `bugfix` | `2026-10-09` | `2031-10` | `3.15.3`（`2026-12-08`；按 PEP 686 默认启用 UTF-8 Mode） |
| `3.16`（`main`） | PEP 826 | `feature`（开发中） | 计划 `2027-10`（见注） | 计划 `2032-10` | 尚未正式发布，以后续官方发布计划为准 |

> **关于 Python 3.16 计划日期的来源差异说明（2026-12-15 核验）**：Python 3.16 尚处于开发中计划阶段，截至 `2026-12-15`，[PEP 826](https://peps.python.org/pep-0826/) 将 `3.16.0 final` 计划日列为 `2027-10-05`，而 [Python Developer's Guide](https://devguide.python.org/versions/) 列为 `2027-10-06`。本手册统一表述为“计划 2027 年 10 月（开发中计划，以后续正式更新为准）”，不将尚未完成的计划日期写成已发布事实。

---

## 2. 凌霄版工程定位决策

以下分级属于**《现代 Python 开发手册（凌霄版）》的工程决策**（`lingxiao-decision`），用于指导企业与团队选型，不等同于 Python 官方维护制度：

- **Python 3.11**：最低存量维护基线（已进入 `security` 阶段，预计 `2027-10` 停止维护，新项目不再推荐以此起手）。
- **Python 3.12、3.13**：存量维护范围（均已进入 `security` 阶段，支持存量服务平稳维护与向上迁移）。
- **Python 3.14**：主力生产基线（处于活跃 `bugfix` 维护阶段；本仓库核心工具链 `uv 0.13.15`、`Ruff 0.17.7`、`mypy 2.4.1`、`pytest 9.2.0` 已在 `CPython 3.14.11` 实测可用，具体业务第三方生态依赖仍以项目实测为准）。
- **Python 3.15**：新版本正式能力（最新 `bugfix` 分支，纳入前瞻验收与新能力演进）。
- **Python 3.16**：开发版本观察（仅跟踪语言与标准库演进，不作为生产基线）。

---

## 3. 通用源码最低目标版本

本仓库的通用源码（`examples/`、`tools/`、`tests/`、`fixtures/`）统一以 **Python 3.11** 为最低兼容基线：

- 允许使用 Python 3.11 正式具备的标准库与语法，例如 `tomllib`、`enum.StrEnum`、`X | Y` 联合类型语法（PEP 604）、内置泛型 `list[int]`（PEP 585）、`@dataclass(frozen=True, slots=True)`、`asyncio.TaskGroup`、`ExceptionGroup` / `except*`。
- **禁止**在面向全版本验证的通用源码中直接使用仅 Python 3.12+（如 PEP 695 `type` 语句、`@typing.override`、`itertools.batched`）或仅 Python 3.14+ / 3.15+ 才具备的语法与标准库 API。
- 本仓库 `pyproject.toml` 声明 `requires-python = ">=3.11"` 且**不设置人为上限（如 `<3.16`）**。因为本仓库是开发验证用途的非发布工程（`[tool.uv] package = false`），同时在规范设计上遵循 Python 打包社区实践：不向公共库使用者传播基于私有测试上限的 `requires-python` 版本上限策略。

---

## 4. 工具宿主 Python 版本与静态目标版本的区别

在多版本验证中必须明确区分两个概念：

- **工具宿主 Python 版本（Host Python）**：实际运行 `uv sync` 创建的虚拟环境以及执行 `python -m ruff`、`python -m mypy`、`python -m pytest` 的解释器版本（按第 6 节分别建环境，区分常规构建与自由线程构建）。
- **静态目标 Python 版本（Target Python）**：检查器对源码语法和标准库可用性进行判定的最低目标版本。本仓库在 `pyproject.toml` 中显式锁定：
  - `[tool.ruff] target-version = "py311"`
  - `[tool.mypy] python_version = "3.11"`

这意味着即使在 CPython `3.14.11` 或 `3.15.3` 宿主环境下运行检查，Ruff 与 mypy 仍按 Python `3.11` 的语言与类型基线审视通用源码，防止无意引入 3.12+ 语法或 API 导致 3.11 环境失效。

---

## 5. 解释器构建来源、默认编码差异与正式版校验要求

- **`python-build-standalone` vs Python.org 官方安装程序**：通过 `uv python install` 获取的托管解释器来自 Astral 维护的 `python-build-standalone` 预编译构建（源码同属官方 CPython，但打包形态、自包含 OpenSSL/pip 及非注册表隔离方式与 Python.org 官方安装包不同）。该渠道适合跨版本自动化验收与无污染隔离，但在涉及安装程序行为或系统级发行差异时必须明确区分两者来源。
- **Windows 默认文本编码跨版本差异（PEP 686）**：CPython `3.11–3.14` 在未启用 UTF-8 模式时，默认文本文件编码通常取决于本地代码页（如 GBK）。CPython `3.15` 起按 [PEP 686](https://peps.python.org/pep-0686/) 默认启用 UTF-8 模式。`PYTHONIOENCODING` 调整标准流的编码，不能替代文件读写时显式指定 `encoding`。因此跨版本工具和 CLI 不得假设调用方环境已默认启用 UTF-8。
- **严禁以预发布版本冒充正式版**：例如早期 `uv 0.12.14` 的 Windows x64 下载清单中，Python 3.15 最高仅提供 `3.15.0rc2`，不得将其作为 Python 3.15 正式版验收。`uv 0.13.15`（2026-12-12 发布）起正式包含 CPython `3.11.18`、`3.14.11` 与 `3.15.3` 构建。
- **验收脚本显式核对**：多版本验收除打印版本字符串外，还须核对 `platform.python_implementation() == "CPython"`、精确主次微版本号以及 `sys.version_info.releaselevel == "final"`。

---

## 6. 规划支持范围与当前实际验证边界

本手册严格区分“规划支持范围”与“已实际验证环境”，并与 `README.md`、`README_EN.md` 保持一致口径：

| Python 系列 | 规划定位 | 当前验证边界 | 说明 |
| --- | --- | --- | --- |
| `3.11` | 最低存量维护基线 | 当前实测目标：`CPython 3.11.18 (final)` | 覆盖最低源码兼容底线 |
| `3.12` | 存量维护范围 | 当前实测目标：`CPython 3.12.16 (final)` | 单独复验 SQLite 新事务模式 |
| `3.13` | 存量维护范围 | 当前实测目标：`CPython 3.13.18 (final)` | 独立执行完整套件 |
| `3.14` | 主力生产基线 | 当前实测目标：`CPython 3.14.11 (final)`、`CPython 3.14.11t (final)` | 分开核验常规构建和禁用 GIL 的自由线程构建 |
| `3.15` | 新版本正式能力 | 当前实测目标：`CPython 3.15.3 (final)` | 覆盖最新正式版本与默认 UTF-8 行为 |
| `3.16` | 开发版本观察 | 不纳入当前实测 | 尚未正式发布 |

本表列出 Windows 上的验证目标。第 1 节的日期用于标明官方生命周期资料的核验时间，具体工程验收以各候选按下述条件取得的运行记录为准。`t` 是 uv 选择自由线程构建的后缀。验收时要求 `Py_GIL_DISABLED == 1` 且 `sys._is_gil_enabled()` 返回 `False`，执行并发测试及 pytest 结束时再检查 GIL。常规构建和自由线程构建不能互相替代。

只读工作流为 Windows、Ubuntu、macOS 分别配置这六种解释器。按同一提交逐项核对实际命令、退出码和通过、失败、跳过数。矩阵配置不能证明目标平台已经通过。框架及数据库验证有独立环境，见[第 21 章](./chapters/21-web-apis-and-frameworks.md)。

---

## 7. 版本退出与后续迁移原则

1. **随官方 EOL 退出维护基线**：当 Python 3.11 于 `2027-10` 到达官方 EOL 后，手册应评估将最低存量维护基线前移至仍在支持期内的最低分支，并在迁移时同步更新 `pyproject.toml` 中的 `requires-python`、Ruff `target-version`、mypy `python_version` 与验证矩阵。
2. **保留历史规则适用边界**：未来新增仅适用于 3.12+ / 3.14+ / 3.15+ 的专项规则（如 PEP 695 泛型语法、PEP 649/749 延迟求值注解、PEP 703/779 自由线程等）时，将在规则元数据中显式标注最小与最大适用版本，不静默破坏仍需支持旧版本的通用条款。
