# PY-PKG-001 应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖

## 规则元数据

```toml
id = "PY-PKG-001"
title_zh = "应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖"
title_en = "Lock Reproducible Environments for Apps; Avoid Arbitrary `requires-python` Caps or Hard-Pinned Deps in Public Libraries"
level = "recommended"
level_zh = "推荐"
chapter_number = 18
chapter_zh = "第18章 环境、包管理与构建发布"
chapter_en = "Chapter 18 · Environments, Packaging, and Release"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有应用服务、验证工程与对外发布公共库/SDK 的 `pyproject.toml` 与依赖锁定治理。"
applicability_en = "Applies across Python 3.11–3.15 to `pyproject.toml` metadata and lockfile strategy for both applications and publishable libraries."
summary_en = "Pin full transitive dependency graphs via lockfiles (e.g., `uv.lock`) for applications and CI/verification repos inside isolated venvs, while public libraries should declare a `requires-python` floor without arbitrary upper caps and avoid hard-pinning consumer runtime dependencies."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "`uv lock --check` 与 `uv sync --locked` 保证锁文件一致性，但无法判断某个对外公共库是否误加了无依据的 `requires-python` 上限或过窄运行依赖约束。",
]
not_covered_en = [
  "`uv lock --check` verifies lockfile parity but does not judge whether a public library imposes arbitrary `requires-python` caps or overly tight runtime pins.",
]

[[examples.compliant]]
path = "examples/patterns/engineering_contracts.py"
symbol = "audit_library_pyproject_metadata"
description_zh = "基于标准库 `tomllib` 核验公共库 `pyproject.toml` 是否声明最低版本下限、避免无依据上限、避免硬锁 `==` 消费依赖并声明 SPDX 许可证。"
description_en = "Audits library `pyproject.toml` via stdlib `tomllib` for floor-only `requires-python`, non-pinned runtime deps, and SPDX license."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "accept_arbitrary_library_upper_cap"
description_zh = "对照反例：不做区分地放行公共库写死 `>=3.11,<3.15` 上限，阻塞下游用户平滑升级 Python。"
description_en = "Blindly approves arbitrary upper caps such as `<3.15` in public library metadata, blocking downstream upgrades."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts"
description_zh = "验证合规公共库元数据通过检查，含 `<3.15` 上限、硬锁 `==` 依赖与缺 SPDX 许可的配置被全部检出。"

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_metadata_and_report_recognize_only_supported_evidence"
description_zh = "版本下限、依赖标记与命令记录的判定边界。"

[[sources]]
title = "PyPA — Dependency specifiers"
url = "https://packaging.python.org/en/latest/specifications/dependency-specifiers/"
kind = "tool-docs"
verified_date = "2026-12-17"
note_zh = "版本约束和环境标记属于不同的语法位置。"

[[sources]]
title = "Python Packaging User Guide — Writing `pyproject.toml`"
url = "https://packaging.python.org/en/latest/guides/writing-pyproject-toml/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "官方打包指南说明标准 `[project]` 元数据与 `requires-python` 声明规范。"

[[sources]]
title = "PEP 639 — Improving License Clarity with Better Package Metadata"
url = "https://peps.python.org/pep-0639/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "PEP 639（Final）确立 SPDX 许可证表达式。"

[[sources]]
title = "PEP 735 — Dependency Groups in pyproject.toml"
url = "https://peps.python.org/pep-0735/"
kind = "pep"
verified_date = "2026-12-27"
note_zh = "PEP 735（Final）确立开发依赖组 `[dependency-groups]`，与运行依赖分开声明。"

[[sources]]
title = "uv Documentation — Locking and Syncing"
url = "https://docs.astral.sh/uv/concepts/projects/sync/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "说明 `uv lock --check` 与 `uv sync --locked` 的外层环境复现机制。"
[agent]
priority = 2
trigger_terms = ["第18章 环境、包管理与构建发布", "PY-PKG-001", "应用与验证工程应通过锁文件固定隔离环境，公共库不应无依据设置 `requires-python` 上限或硬锁消费者依赖", "依赖锁定", "uv.lock", "requires-python", "虚拟环境", "传递依赖", "公共库依赖", "锁文件", "poetry.lock", "环境复现不了", "换机器装不上", "lockfile", "依赖版本固定"]
preflight_zh = ["识别应用、验证工程或公共库形态，确认最低 Python 和锁文件。", "检查依赖来源、版本约束、许可证和是否存在个人路径或凭据。"]
required_evidence_zh = ["运行锁文件一致性、隔离安装、构建和最低版本检查。", "分别核对公共库 requires-python 与运行依赖，以及应用的完整传递依赖。"]
stop_conditions_zh = ["支持范围、依赖来源或锁文件归属不清时停止。", "只看当前宿主安装而未核对干净隔离环境时不得宣称可复现。"]
human_decision_zh = ["需要改变支持版本、锁文件、许可证或发布依赖策略时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 必须按交付形态区分依赖管理策略，且一律在**隔离虚拟环境**中安装依赖（禁止向系统公共 Python `site-packages` 安装项目包）：

1. **部署应用、服务端与开发/验证仓库**：使用锁文件（如 `uv.lock` 或 `pylock.toml`）锁定全部传递依赖与校验摘要，并通过 `[dependency-groups]` 锁定开发检查工具版本；
2. **对外发布的公共库 / SDK**：在 `[project]` 中声明最低兼容下限（如 `requires-python = ">=3.11"`）与 SPDX 许可证表达式，**不应**仅凭当前测试矩阵上限添加人为 `requires-python` 上限（如 `<3.15`），也不应在 `[project]` 的 `dependencies` 数组 中用 `==` 硬锁死消费者运行依赖（除非上游存在已证实的破坏性不兼容）。

---

## 设计理由

1. **避免传播私有上限造成依赖解析冲突**：当某个流行基础库随意写上 `requires-python = ">=3.11,<3.15"`，所有下游团队即使已验证自身代码兼容 Python 3.15，也会被包解析器卡住无法升级。
2. **保证应用构建可复现**：服务端部署与质量门禁恰好相反——必须通过锁文件固定精确构建版本与哈希，杜绝昨天能跑、今天上游发小版本后突然破坏 CI。

---

## 违规反例

对照反例：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `accept_arbitrary_library_upper_cap`）。未区分应用锁文件与公共库边界。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#accept_arbitrary_library_upper_cap -->
```python
def accept_arbitrary_library_upper_cap(requires_python: str) -> bool:
    """Counterexample for PY-PKG-001: blindly approves arbitrary upper Python caps."""
    return bool(requires_python.strip())
```

---

## 合规正例

样板通过同文件的 `_constraints` 仅筛查简单数字版本、比较符与 `==` / `!=` 的尾部通配符。`<4` 没有下限，`==2.*` 是前缀匹配。依赖按分号分开环境标记，标记中的 `==` 不算固定发行版本。对直接引用、extras、复杂版本等返回 `undetermined` 交人工判断。样板不求解约束、不校验标记语法或 SPDX 表达式合法性。

源码位置：[`examples/patterns/engineering_contracts.py`](../../examples/patterns/engineering_contracts.py)（函数 `audit_library_pyproject_metadata`）。

<!-- sync-code: examples/patterns/engineering_contracts.py#audit_library_pyproject_metadata -->
```python
def audit_library_pyproject_metadata(raw_toml: str) -> list[str]:
    """PY-PKG-001. Screen simple specifiers, without solving ranges or evaluating markers.

    Report unsupported forms for review. Check license presence only.
    """
    project = tomllib.loads(raw_toml).get("project")
    if not isinstance(project, dict):
        return ["missing [project] table"]
    issues: list[str] = []
    req_py = project.get("requires-python")
    if not isinstance(req_py, str) or not req_py.strip():
        issues.append("missing requires-python declaration")
    elif (bounds := _constraints(req_py)) is None:
        issues.append("undetermined requires-python bounds")
    else:
        if not any(op in (">=", ">", "==") for op, _ in bounds):
            issues.append("missing requires-python lower bound")
        if any(op in ("<=", "<", "==") for op, _ in bounds):
            issues.append("review upper requires-python cap")

    deps = project.get("dependencies", [])
    if not isinstance(deps, list):
        issues.append("undetermined dependencies")
    else:
        for index, item in enumerate(deps):
            # Direct references and extras are outside this example's grammar.
            spec = item.partition(";")[0].strip() if isinstance(item, str) else ""
            match = _DEPENDENCY.fullmatch(spec)
            if match and not match[1]:
                continue
            clauses = _constraints(match[1]) if match else None
            if clauses is None:
                issues.append(f"undetermined dependency at index {index}")
            elif ("==", False) in clauses:
                issues.append(f"hard-pinned runtime dependency at index {index}")

    lic = project.get("license")
    if not isinstance(lic, str) or not lic.strip():
        issues.append("missing SPDX license string in [project].license")

    return issues
```

---

## 适用边界与例外

1. **已证实存在二进制/ABI 硬不兼容的原生扩展包**：若 C/Rust 扩展库明确尚未支持新版本 CPython C-API，可临时限定已核实的兼容边界并在支持后及时解除。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。外层环境一致性由 `uv lock --check` 与 `uv sync --locked` 保障。

---

## 对应自动化测试

- [`test_metadata_and_report_recognize_only_supported_evidence`](../../tests/test_stage3_security_web_data_ai.py) 验证版本下限、依赖标记与命令记录的判定边界。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`）：验证公共库元数据审计器通过合规配置并准确标出上限、硬锁与缺失许可问题。

---

## 权威来源

- [Python Packaging User Guide — Writing `pyproject.toml`](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)（`tool-docs`，核验日期：`2026-12-16`）
- [PEP 639](https://peps.python.org/pep-0639/)（`pep`，Final，核验日期：`2026-12-16`）
- [PEP 735](https://peps.python.org/pep-0735/)（`pep`，Final，核验日期：`2026-12-27`）
- [uv Documentation — Locking and Syncing](https://docs.astral.sh/uv/concepts/projects/sync/)（`tool-docs`，核验日期：`2026-12-16`）
- [PyPA — Dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)（`tool-docs`，核验日期：`2026-12-17`）
