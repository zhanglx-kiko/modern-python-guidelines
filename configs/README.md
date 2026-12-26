# 下游 Python 工程配置模板（`configs/`）

本目录提供面向**下游业务 Python 仓库与公共库**的可复用配置模板，覆盖 Ruff Linter、Ruff Formatter、mypy、pytest、uv 开发依赖组与 `.editorconfig`。

> **重要命名说明**：为遵守本规范仓库的防子目录配置遮蔽约束（根验证器禁止在仓内子目录出现同名 `pyproject.toml` 或 `ruff.toml`），模板文件统一以 `*.pyproject.toml` 与 `editorconfig.template` 命名。对新项目，复制到下游仓库根目录后重命名为 `pyproject.toml` 与 `.editorconfig` 并按项目元信息调整。对存量项目只合并适用项。

---

## 模板选型指南

| 模板文件 | 适用项目类型 | 核心规则与检查策略 | 复制到下游后的目标文件名 |
| --- | --- | --- | --- |
| [`new-project.pyproject.toml`](./new-project.pyproject.toml) | 新建 Python `3.11+` 应用、服务、批处理或 CLI 工程 | Ruff `E4/E7/E9/F/I/B006/B008/B023/B904/DTZ/S301/S602` + Formatter（88 列、双引号、LF）+ mypy `strict = true` + `warn_unreachable = true` + pytest | `pyproject.toml` |
| [`library.pyproject.toml`](./library.pyproject.toml) | 需构建 wheel / sdist 对外发布的公共库或 SDK | `src/` layout + `hatchling` 构建后端 + 仅声明最低版本 `requires-python = ">=3.11"`（不设人为上限）+ SPDX `Apache-2.0` + `py.typed` 约定 + 与新项目一致的严格静态门禁 | `pyproject.toml` |
| [`legacy-adoption.pyproject.toml`](./legacy-adoption.pyproject.toml) | 存量中大型 Python 工程渐进接入 | Ruff 基础高信噪比基线（`E4/E7/E9/F/I/B006`）+ mypy 面向新模块分步启用严格模式（附模块级渐进示例与退出说明，禁止全局关闭检查） | `pyproject.toml` |
| [`editorconfig.template`](./editorconfig.template) | 全部 Python 工程 | UTF-8 无 BOM、统一 LF（`.bat`/`.cmd` 除外）、`.py` 4 空格、配置文件 2 空格、保留末尾换行 | `.editorconfig` |

---

## 与本规范仓库根 `pyproject.toml` 的差异说明

本手册仓库根目录的 [`pyproject.toml`](../pyproject.toml) 刻意保持精简核心检查集（`E4`、`E7`、`E9`、`F`、`I`、`B006`、`B023`、`B904`、`DTZ005`），以稳定验证规范文档、教学正反例与门禁工具链本身；而在 [`new-project.pyproject.toml`](./new-project.pyproject.toml) 与 [`library.pyproject.toml`](./library.pyproject.toml) 中，还启用了 `B008`、其余 `DTZ` 检查和部分安全检查。下表列出重叠项和额外项。

| Ruff 规则代码 | 对应手册正式规则 | 说明 |
| --- | --- | --- |
| `B006` | [PY-FUN-001](../handbook/rules/PY-FUN-001.md) | 拦截字面量可变默认参数 |
| `B008` | 第5章 函数、参数与调用语义 | 拦截默认参数中的函数调用（如 `datetime.now()`；FastAPI `Depends()` 场景需按框架约定精细配置） |
| `B023` | [PY-FUN-002](../handbook/rules/PY-FUN-002.md) | 辅助拦截循环内闭包延迟绑定循环变量 |
| `B904` | [PY-EXC-001](../handbook/rules/PY-EXC-001.md) | 拦截 `except` 内未写 `from exc` / `from None` 的异常重抛 |
| `E711` | [PY-OBJ-002](../handbook/rules/PY-OBJ-002.md) | 拦截 `== None` / `!= None`（已包含在 `E7` 中） |
| `E722` | [PY-EXC-002](../handbook/rules/PY-EXC-002.md) | 拦截裸 `except:`（已包含在 `E7` 中） |
| `F403` | [PY-MOD-002](../handbook/rules/PY-MOD-002.md) | 拦截通配符导入 `from module import *`（已包含在 `F` 中） |
| `DTZ` | [PY-TIM-001](../handbook/rules/PY-TIM-001.md) | 拦截无时区 `datetime.now()` / `utcnow()` |
| `S301`、`S602` | 第20章 安全编码及配置管理 | 拦截 `pickle` 反序列化与 `subprocess(..., shell=True)` |

> **关于 `PLW1514`（`unspecified-encoding`）的锁定版本实测说明**：经 Ruff `0.17.7` 实机验证，`PLW1514` 当前仍属于 Ruff preview 规则（未启用 `preview = true` 时写入 `select` 会输出告警且不生效）。为避免在生产模板中引入 preview 不稳定语义或无效果规则，模板未将其列入稳定 `select`，建议配合 CPython 内置 `python -X warn_default_encoding`（如 `pytest -W error::EncodingWarning`）与跨编码行为测试落实 [PY-FIO-001](../handbook/rules/PY-FIO-001.md)。

**格式化零冲突说明**：上述规则集刻意不启用与 Ruff Formatter 冲突的纯版式规则（如 `E501`、`W191`、`COM812`、`ISC001`），可与 `ruff format --check` 无冲突共存。

---

## 快速验证方式（下游项目）

新建项目时把所选模板复制为根 `pyproject.toml`。存量项目先在独立分支或副本中合并工具配置与开发依赖，保留原项目名称、构建后端、Python 范围、运行依赖和已有测试配置。不要整文件覆盖或重复定义 TOML 表。

首次创建锁时运行 `uv sync` 并评审新锁。已有锁时先运行 `uv lock --check`，通过后执行 `uv sync --locked`。合并配置造成锁过期时，单独评审并授权更新，再重走已有锁路径。后续从项目根运行，保持配置和锁不变。

```bash
uv run ruff format --check .
uv run ruff check --no-fix --no-fix-only .
```

根据实际源码目录选用一条类型检查命令。将占位包名替换为项目包名，保证源码和测试目录已经存在。公共库示例使用 `src/your_package`，同时准备项目声明的 `README.md`、`LICENSE` 和包内 `py.typed`。

| 模板 | 目录示例 | 类型检查 |
| --- | --- | --- |
| 新应用 | `app/`、`tests/` | `uv run mypy app tests` |
| 存量应用 | `app/core/`、`tests/` | `uv run mypy app tests` |
| 公共库 | `src/your_package/`、`tests/` | `uv run mypy src tests` |

最后运行 `uv run pytest`，确认实际收集并执行测试。两套非打包应用模板用 pytest 的 `pythonpath = ["."]` 支持从项目根导入 `app`。存量项目已有路径设置时按布局合并。公共库还应确认导入的是当前项目。仓内[下游冒烟测试](../tests/test_stage3_companions.py)演示了如何在新应用副本中比对合规代码与故意违规的诊断结果。

工具用法见 [uv 项目同步](https://docs.astral.sh/uv/concepts/projects/sync/)、[Ruff](https://docs.astral.sh/ruff/)、[mypy](https://mypy.readthedocs.io/en/stable/running_mypy.html) 与 [pytest](https://docs.pytest.org/en/stable/how-to/usage.html)（2026-12-17 核验）。
