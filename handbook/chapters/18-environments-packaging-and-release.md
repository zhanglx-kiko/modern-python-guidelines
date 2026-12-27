# 第18章 环境、包管理与构建发布

> **本章关联正式规则**：
> - [PY-PKG-001 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖](../rules/PY-PKG-001.md)（【推荐】，本章侧重隔离环境复现；下游配置模板见 [`configs/`](../../configs/README.md)）
> - [PY-PKG-002 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖](../rules/PY-PKG-002.md)（【参考】）

## 1. 本章解决什么工程问题

Python 项目最常消耗新人和 CI 时间的不是写业务，而是环境漂移与依赖地狱：

1. **污染系统公共 Python**：直接运行全局 `pip install`，把多个项目的冲突依赖混装进系统 `site-packages`，甚至破坏系统自带脚本或不同版本的工具链。
2. **缺少锁文件导致“今天能跑、明天构建炸了”**：只写了宽松的 `requirements.txt` 范围，上游传递依赖发了一个破坏性小版本，生产镜像和本地测试瞬间不一致。
3. **混淆公共库与应用服务的依赖约束**：公共库把依赖和 `requires-python` 死锁成窄范围（甚至加上无依据的版本上限 `<3.15`），导致下游用户无法升级 Python 或与其他库共存；反过来，部署应用却不锁传递依赖。
4. **误用预发布版或系统随机解释器充当验收基线**：以为测的是 Python 3.15 正式版，实际跑在旧工具缓存里的 `3.15.0rc2` 或系统旧版 `3.11.9` 上。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的应用服务、工具工程与公共分发库。
- **关键打包与工具标准（2026-12-16 核验）**：
  - `pyproject.toml` 核心项目元数据（[PEP 621](https://peps.python.org/pep-0621/) / [Declaring project metadata](https://packaging.python.org/en/latest/specifications/declaring-project-metadata/)）与 SPDX 许可证表达式（[PEP 639](https://peps.python.org/pep-0639/)，如本仓库 `license = "Apache-2.0"`、`license-files = ["LICENSE"]`）；
  - 开发与测试依赖组（[PEP 735](https://peps.python.org/pep-0735/) `[dependency-groups]`，被 `uv` 等现代工具原生支持，区别于面向包消费者的 `[project.optional-dependencies]`）；
  - 跨工具标准化锁文件规范 [PEP 751 `pylock.toml`](https://packaging.python.org/en/latest/specifications/pylock-toml/) 正在生态普及；同时 `uv.lock` 作为 `uv` 的成熟多平台锁文件格式用于本仓库锁定可复现环境。

---

## 3. 核心工程决策

### 3.1 隔离虚拟环境与受控解释器选择

1. **一项目（及一目标 Python 版本）一隔离虚拟环境**：
   - 不要向系统公共 Python 的 `site-packages` 安装项目依赖，不要修改系统全局 `PATH` 或注册表来迎合单个项目；
   - 虚拟环境目录（`.venv/`、`target/venvs/py-3.14.11/` 等）与本地工具缓存必须写入 `.gitignore`。
2. **核验解释器精确身份而非只看次版本号**：正式多版本验收必须核实解释器实现（`CPython`）、精确补丁号（如 `3.14.11`）和 `sys.version_info.releaselevel == "final"`，拒绝 RC / Beta / Alpha 冒充正式版（详见 [Python 版本策略与验证范围](../version-policy.md)）。
3. **区分 `python-build-standalone` 与 Python.org 官方安装包**：使用 `uv python install` 下载的托管解释器来自 `python-build-standalone`，极适合自动化隔离验收；涉及系统级安装程序或特定平台二进制行为时应明确标明解释器来源。

### 3.2 `pyproject.toml` 与两类项目的依赖策略

| 维度 | 部署应用 / 服务端 / 本仓库类验证工程 | 对外发布的公共库 / SDK |
| --- | --- | --- |
| `requires-python` | 声明最低兼容版本（如 `>=3.11`），不随意向公开规范传播私有上限；实际支持与验收版本在文档与 CI 矩阵中明确声明 | 声明最低兼容版本（如 `>=3.11`），**通常不设人为版本上限**，避免阻塞下游升级 |
| 运行依赖 `[project]` 下的 `dependencies = [...]` | 声明直接依赖范围，并通过锁文件（`uv.lock` / 锁定导出清单）精确固定全部传递依赖与哈希 | 仅声明必要下限与明确已知不兼容上限，**不发布硬锁死版本**，由下游应用统一锁版本 |
| 开发/测试工具 | 放入 `[dependency-groups] dev`，由锁文件锁定精确版本（如本仓库 `ruff==0.17.7`、`mypy==2.4.1`、`pytest==9.2.0`） | 同左，确保所有贡献者与 CI 使用完全一致的检查器版本 |
| 可选特性依赖 | 按需使用 `[project.optional-dependencies]`（extras） | 将重量级可选集成（如 `[postgres]`、`[pandas]`）放入 extras |

### 3.3 `uv`、`pip`、`venv` 的清晰职责

- **`venv` + `pip`**：Python 标准库与基础安装器组合，在任何无额外工具的受限环境中均可托底运行；配合 `pip install --require-hashes -r requirements.lock` 或 `pylock.toml` 也可实现确定性安装。
- **`uv`（本仓库锁定 `>=0.13.15`）**：统一承担 Python 托管解释器获取、多平台依赖解析、锁文件校验（`uv lock --check`）与快速严格同步（`uv sync --locked`）。
- **验证职责分离原则**（本仓库实践）：
  - **外层复现**：由 `uv lock --check --python <ver>` 与 `uv sync --locked --python <ver>` 校验 `pyproject.toml` 与 `uv.lock` 零漂移并构建干净隔离虚拟环境；
  - **内层验收**：显式调用目标虚拟环境内的 `<venv-python> -m tools.verify --expected-python <ver>` 执行只读检查，不要在内层验收中静默联网安装依赖或偷偷改写 `uv.lock`。

### 3.4 构建产物（sdist / wheel）与安装验收

面向需要打包分发的项目（`package = true`）：
1. 在 `pyproject.toml` 中明确声明 `[build-system]`（例如 `hatchling`、`setuptools`、`flit_core`、`uv_build` 等稳定后端，并约束构建依赖版本）；
2. 同时产出并检查 **sdist（源码包 `.tar.gz`）** 与 **wheel（二进制/纯 Python 分发包 `.whl`）**：确认包含 `LICENSE`、`py.typed` 与必要数据文件，且**不包含** `.env`、测试临时缓存、私钥或本地开发配置；
3. **安装后干净验收**：将构建出的 `.whl` 安装到一个全新无源码目录干扰的虚拟环境中，执行导入与关键功能烟雾测试，防止因“在源码根目录跑测试”掩盖打包遗漏。

### 3.5 多版本测试、升级治理与私有源边界

1. **多版本矩阵诚实报告**：通用源码以最低目标版本为静态检查基线（`ruff target-version = "py311"`、`mypy python_version = "3.11"`），并在覆盖最低基线、主力基线与最新正式版的真实隔离环境中分别运行验收；**任何缺少执行证据的版本均标为未验证，不要外推**。
2. **依赖与工具升级单独评审**：升级 `ruff`、`mypy`、`pytest` 或运行依赖应独立成变更，核查发布说明、Python 兼容范围、许可证与新增诊断影响，禁止在业务功能改动中顺手升级无关依赖。
3. **私有仓库源与本机路径隔离**：
   - `pyproject.toml`、README 与共享脚本中**禁止写死个人本机绝对路径**（如 `C:\Users\alice\local-tools\...` 或 `/Users/alice/...`）及带明文凭据的私有 PyPI URL；
   - 私有索引认证通过环境变量、系统密钥环或 CI Secret 注入，并注意防止依赖混淆攻击（Dependency Confusion，私有包优先限定明确索引源，不与公共 PyPI 无序混查）。

---

## 4. 实战案例：本仓库跨平台可复现多版本同步流程

本仓库 `pyproject.toml` 声明 `[tool.uv] package = false`、`required-version = ">=0.13.15"`、`requires-python = ">=3.11"`，并在 `[dependency-groups] dev` 中精确锁定 `mypy==2.4.1`、`pytest==9.2.0`、`ruff==0.17.7`（由 `uv.lock` 锁定全部传递依赖与哈希）。

任何贡献者在任意平台复现指定目标版本（以 `3.14.11` 为例）只需两步：

```bash
# 1. 外层校验锁文件并同步到隔离环境（可通过 UV_PROJECT_ENVIRONMENT 指定独立 venv 目录）
uv lock --check --python 3.14.11
uv sync --locked --python 3.14.11

# 2. 显式调用该虚拟环境内的 Python 执行全量只读验收
<venv-python> -m tools.verify --expected-python 3.14.11
```

按[版本策略](../version-policy.md)为各个目标分别创建环境。Windows 上应分别核对默认编码及显式 UTF-8 模式下的结果。验收自由线程构建时，三条命令都使用同一带 `t` 后缀的版本号，并检查运行时 GIL 已关闭。此外，[`examples/patterns/engineering_contracts.py`](../../examples/patterns/engineering_contracts.py) 中的 `audit_library_pyproject_metadata`（[PY-PKG-001](../rules/PY-PKG-001.md)，测试见 [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)）仅筛查简单版本比较式是否声明下限、是否硬锁消费端依赖和许可证字符串是否存在。标记表达式的比较不算固定依赖版本，复杂约束交人工判断。它不验证 SPDX 语法，也不证明版本区间可解。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `pyproject.toml` 与 `uv.lock` 一致性及哈希校验 | `uv lock --check` + `uv sync --locked` 精确覆盖 | 依赖许可证合规审查、私有包防混淆策略、升级后的业务语义回归 |
| 静态目标版本与宿主解释器正式版检查 | Ruff `target-version`、mypy `python_version` 与 `tools.verify --expected-python` | 未纳入实测矩阵的 Python 次版本或操作系统（如 Linux/macOS 若仅在 Windows 实测） |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-PKG-001](../rules/PY-PKG-001.md) · [PY-PKG-002](../rules/PY-PKG-002.md)
- **配套模板**：[下游项目工程配置模板目录](../../configs/README.md)
- [Python 版本策略与验证范围](../version-policy.md)：官方生命周期、凌霄版基线定位与解释器来源说明。
- [第17章 项目结构与模块边界](./17-project-structure-and-boundaries.md)：`src` layout 与分发包边界。
- [第20章 安全编码及配置管理](./20-security-and-configuration.md)：依赖供应链安全、凭据注入与许可治理。

---

## 7. 权威来源

- [Python Packaging User Guide — Writing `pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)（官方打包指南，核验日期：`2026-12-16`）
- [Python Packaging Specifications — `pylock.toml` (PEP 751) & Project Metadata (PEP 621 / 639)](https://packaging.python.org/en/latest/specifications/pylock-toml/)（官方规范，核验日期：`2026-12-16`）
- [PEP 735 — Dependency Groups in `pyproject.toml`](https://peps.python.org/pep-0735/)（`pep`，Final，核验日期：`2026-12-16`）
- [uv Documentation — Projects, Locking & Syncing](https://docs.astral.sh/uv/concepts/projects/sync/)（`tool-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 项目是否锁定了开发与部署依赖，且安装流程不污染系统公共 Python？
2. 面向公共消费者的库是否避免了无依据的 `requires-python` 版本上限与过窄依赖锁定？
3. `pyproject.toml` 或文档中是否不小心硬编码了个人本机路径或含凭据的私有源 URL？
4. 升级工具或依赖是否核查了许可证、兼容范围，并通过了干净虚拟环境的 `uv lock --check` 与全套测试？
5. 多版本验收报告是否明确区分了“已实测正式版”与“未实测版本”？

---

## 补充：常用写法与取舍

每个第三方依赖都是长期的账。为了省事引一个小工具，它拖进来半个生态；两年后其中某个传递依赖报了高危漏洞，周末全员陪着升级，还可能跟现有版本打架。引入前先确认标准库真的不够——日期解析、简单重试这类，标准库加几十行往往就够了。重型或小众功能做成可选依赖，未装时给一句能照着做的安装提示。

但最小化不是目的本身。密码学、HTTP、时区这类成熟库该用就用，自己造轮子省下的依赖，会以安全漏洞和边界 bug 的形式加倍还回来。可选依赖也有维护成本：装与不装是两条代码路径，CI 要多跑组合，没测到的那条路径往往在用户机器上才第一次执行。判断标准是这笔账划不划算：它替你省下的工作，够不够付它带来的供应链风险和升级陪绑。

相关正式规则：[PY-PKG-002](../rules/PY-PKG-002.md)。
