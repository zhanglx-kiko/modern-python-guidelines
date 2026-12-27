# PY-AGT-001 AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界

## 规则元数据

```toml
id = "PY-AGT-001"
title_zh = "AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界"
title_en = "Verify Target Python Version and Workspace State Before Edits; Report Tested Evidence Separately from Unverified Scope"
level = "reference"
level_zh = "参考"
chapter_number = 24
chapter_zh = "第24章 AI Coding Agent 协同规约"
chapter_en = "Chapter 24 · AI Coding Agent Collaboration"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 研发仓库中所有参与编码、重构、文档更新与验收报告的 AI Coding Agent 协同工作流。"
applicability_en = "Applies across Python 3.11–3.15 to AI coding agents participating in authoring, refactoring, documentation, and verification reporting."
summary_en = "Before editing, inspect `pyproject.toml`, lockfiles, target Python version, and workspace state; on delivery, report real commands, exact final CPython versions, and outcomes without inferring untested minor versions or mistaking pre-releases for final builds. Use a current-only product baseline only after confirmation of non-use, disposable data and no old-version support. Keep runtime commitments. Check real effects, scope rechecks to evidence and judge each stage separately."
verified_date = "2026-12-26"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "AI Coding Agent 的指令遵守度、是否越权执行外部/Git 操作以及交付摘要是否诚实对应真实运行输出，最终必须由独立复现审核与人类负责人把关。",
]
not_covered_en = [
  "Whether an AI coding agent respected authorization boundaries and reported honest verification evidence requires independent reproduction and human review.",
]

[[examples.compliant]]
path = "examples/patterns/engineering_contracts.py"
symbol = "build_verification_evidence_summary"
description_zh = "根据实际执行的命令与精确正式版本自动推导未验证次版本，拒绝空命令声明与预发布版冒充正式版。"
description_en = "Deterministically computes unverified minor versions from executed commands and exact final versions while rejecting pre-release tags."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "agent_infers_untested_minors_bug"
description_zh = "反例：仅因 3.11 与 3.14 通过，就擅自把未实际测试的中间版本 3.12 与 3.13 推断为已验证通过。"
description_en = "Falsely infers untested intermediate minors (3.12, 3.13) as verified solely because 3.11 and 3.14 passed."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts"
description_zh = "验证诚实验证边界摘要准确标出未测次版本并拒绝 `3.15.0rc2` 等预发布标记。"

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_metadata_and_report_recognize_only_supported_evidence"
description_zh = "版本下限、依赖标记与命令记录的判定边界。"

[[sources]]
title = "Python 3.12 Standard Library — itertools.batched"
url = "https://docs.python.org/3.12/library/itertools.html#itertools.batched"
kind = "python-stdlib-docs"
verified_date = "2026-12-26"
note_zh = "核对新增版本，并在 CPython 3.11.18、3.12.16 上分别核验可用性。"

[[sources]]
title = "PEP 20 — The Zen of Python"
url = "https://peps.python.org/pep-0020/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "显式优于隐式、面对歧义拒绝猜测的原则同样适用于人机协同工程验收。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — AI Coding Agent Pre-Flight & Honest Reporting"
ref = "handbook/conventions.md"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版 AI 协同核心约定：先读真实配置、支持范围与工作区，按候选和阶段核对证据，区分已实测与未验证项。"
[agent]
priority = 3
trigger_terms = ["PY-AGT-001", "AI Coding Agent 修改代码前应核查目标版本与工作区现状，交付时必须区分已实测证据与未验证边界", "第24章 AI Coding Agent 协同规约", "修改前核查", "工作区现状", "目标 Python 版本", "验证证据", "未验证", "版本矩阵", "AI 编码", "现有改动别覆盖", "哪些测过哪些没测", "没测就说修好了", "先确认 Python 版本", "dirty worktree", "not yet verified", "别没跑就交付"]
preflight_zh = ["确认目标 Python 版本、项目边界、授权范围和当前工作区差异。", "区分本轮候选、已有记录和需要独立复现的证据。"]
required_evidence_zh = ["运行实际入口或行为测试，报告命令、解释器、退出码和统计。", "列出未执行的版本、工具、环境验收和仍未验证的边界。"]
stop_conditions_zh = ["目标版本、授权或数据保留义务无法确认时停止受影响写入。", "只有静态判断、收集结果或历史记录时不得宣称运行通过。"]
human_decision_zh = ["规则例外、兼容承诺冲突或不可逆外部影响交由负责人裁决。"]
```

---

## 规则正文

**【参考】** AI Coding Agent 在 Python 仓库中开展开发或维护工作时，应遵循两段核心协同纪律：

1. **修改前核查（Step-0）**：先读取目标仓库的 `pyproject.toml`、锁文件与现有未提交改动，确认源码最低目标 Python 版本、检查器配置与授权边界，不盲猜版本、不覆盖他人工作、不越权执行 Git/发布/全局安装操作；
2. **诚实证据交付**：交付结论必须绑定真实运行的命令、精确 CPython 正式版本号与实际测试统计；**严禁**根据相邻版本通过推断未测次版本（如由 3.11 与 3.14 推断 3.12/3.13 通过），也不得以预发布版（RC/Beta/Alpha）、静态检查通过或本地模拟冒充完整正式验收。


例如，`itertools.batched` 在 Python 3.12 新增，3.11 没有这个 API。对仍支持 3.11 的项目，可用 `itertools.islice` 在同一迭代器上逐批取值，并在最低版本实际测试空输入、整批和尾批。仅执行 `pytest --collect-only` 无法证明用例通过。

---

## 工程实践与验收

以下为凌霄版工程建议，供项目在约束中采纳。产品历史格式与 Python 解释器支持范围分别判断。保留 `requires-python` 对外承诺和适用的多版本验证。

**未投用项目只维护当前基线。** 仅当用户明确确认尚未正式投用、原有数据可舍弃且无需支持旧版本时启用。未确认时遵守已有支持承诺。正式投用、数据须保留或新增外部承诺时重新确认支持和保护范围。在确认前保护数据，不自行增加兼容。

- 直接修订当前需求、契约、模型、配置、初始化定义和种子，允许破坏性调整。一次更新所有受控调用方。删除只为旧版保留的入口、接口、字段、别名、配置、协议与解析、探测、兼容分支、双读双写、桥接、回退及运行时补结构逻辑。
- 删除跨版本升级、迁移、回填、补录、接管、转换、旧数据校正及恢复旧结构的脚本、参数、命令、依赖和入口。同步清理各端、数据库、SDK、生成代码、示例、测试、夹具、模拟数据、模板、部署、CI、质量检查、打包和交付物。删除旧样本与跨版专项验收，禁止用改名、注释、空壳、废弃标记、开关或归档保留旧实现。
- 正式文档只写现行设计、契约、操作和验收。清理旧架构、迁移路线、版本对照、旧版兼容矩阵、旧命令和格式说明及其目录和引用。无需不兼容声明或删除清单，后续任务不得要求恢复。保留当前业务所需的审计、操作记录、幂等、权限、事务、密钥轮换、重试、补偿与同版本恢复，严禁削弱功能、安全和断言。
- 核对源码、调用链和实际产物，按影响验证干净首装、当前种子、同版本中断恢复、重复保护、非法输入拒绝与业务终态，无需验证旧版升级或导入。清库、删卷、删除外部资料、改写 Git 历史与实际重建须另获授权。先查目标、归属、使用方及影响，遇真实数据、共享资源或归属不清时停止对应操作。安装器不得默认清空数据。

**开发、审核与验收。** 开工确定目标、支持范围、排除项、基线与候选修订、授权和各阶段通过条件。验收期间固定口径，变更须写清依据、影响和重验范围。审核默认只读。

- 提炼业务不变量、权威数据、决策归属、状态转换、事务边界和恢复责任。从真实入口按风险覆盖正常、非法输入、权限不足、重复、并发、乱序、超时、中断、部分成功和恢复。真实组件行为须用隔离的真实依赖验证，证明故障或竞争确实发生。
- 依据契约独立确定预期，核对终态及副作用，必要时直查持久数据、文件、回执和审计。禁止用被测代码算预期，或只凭返回成功、日志、空队列、构建或测试数量判定结果。
- 首轮集中反馈，按根因给稳定编号，区分实测缺陷、静态可证明缺陷、强制规范偏差、模型或测试偏差、存量债务、未验证项、环境缺项和建议。逐项列依据、触发、实际与预期、影响、证据位置、修复目标和关闭条件。推测不作缺陷，无发现直说。
- 先留失败用例，再验原反例、正常对照及受影响链路。同根因连续两次修复回交仍失败时复核判据和差异，给出最小复现，查状态归属、重复裁决和边界设计。连续漏检分支时集中查状态组合。禁止堆补丁、按行数机械拆分或降低门禁。
- 通过即关闭。默认一次完整初审、一次定向复审。只复核未结项、实际差异、受影响依赖和必要回归。仅相关实现或条件变化、证据失效或具体新反例可重开，说明原结论、证据、影响与关闭判据。重大新风险单列，建议和无关债务不阻塞。轮数不能代替验收。
- 分开判定开发验证、测试部署、环境验收和正式发布。部署后证据不前置。授权内补齐工具、环境、数据或脚本并复测，禁止降载、放宽断言、跳检或替换候选制造通过。只阻断受已证实缺陷或当期必要条件缺失影响的步骤，写清恢复条件和下一步，继续独立工作。不额外授权部署、付费、对外发送或删除数据。
- 结论绑定候选、产物、环境，区分独立实测、他人记录和静态判断，分列通过、失败、未执行、不适用和剩余风险。缺证只要求补证，必要证据不全不得宣称完成。条件满足即结案。

---

## 设计理由

1. **消除“自信幻觉”带来的隐藏回归**：AI 极易在宿主机高版本 Python 上生成低版本不兼容语法，或把局部自测包装成全量通过；建立显式的 Step-0 核查与证据分级清单可大幅降低返工与审核风险。
2. **为何定为【参考】**：不同团队使用的 AI 客户端、审核流程与权限体系各不相同，本规则作为可裁剪嵌入下游 `ai/` 模板与 Agent Skill 的协同工程参考框架，具体强约束由各仓库 `AGENTS.md` 明确落地。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `agent_infers_untested_minors_bug`）。看到 `3.11` 与 `3.14` 通过就直接把计划清单里的全部版本都标成已验证。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#agent_infers_untested_minors_bug -->
```python
def agent_infers_untested_minors_bug(
    planned_minors: Iterable[str],
    verified_minors: Iterable[str],
) -> tuple[str, ...]:
    """Counterexample for PY-AGT-001: falsely marks untested intermediate minors as verified."""
    verified_set = set(verified_minors)
    if "3.11" in verified_set and "3.14" in verified_set:
        return tuple(planned_minors)
    return tuple(sorted(verified_set))
```

---

## 合规正例

这里只校验报告格式和申报范围，接受计划内精确的三段数字版本与非空命令记录。版本字符串不能证明解释器是正式构建，命令文本也不能证明已执行。交付时须另附运行时 `releaselevel`、实际命令、退出码及测试结果。

源码位置：[`examples/patterns/engineering_contracts.py`](../../examples/patterns/engineering_contracts.py)（函数 `build_verification_evidence_summary`）。

<!-- sync-code: examples/patterns/engineering_contracts.py#build_verification_evidence_summary -->
```python
def build_verification_evidence_summary(
    *,
    planned_minors: Sequence[str],
    verified_interpreters: Sequence[str],
    commands_executed: Sequence[str],
) -> AgentVerificationReport:
    """PY-AGT-001. Validate reported scope and syntax. Execution needs separate evidence."""
    if not commands_executed or any(
        not command.strip() for command in commands_executed
    ):
        raise ValueError("expected non-empty command records")
    minor_pattern = r"[1-9][0-9]*\.(?:0|[1-9][0-9]*)"
    if not planned_minors or any(
        not re.fullmatch(minor_pattern, m) for m in planned_minors
    ):
        raise ValueError("expected planned MAJOR.MINOR versions")
    verified_minors: set[str] = set()
    for entry in verified_interpreters:
        match = re.fullmatch(rf"({minor_pattern})\.(?:0|[1-9][0-9]*)", entry)
        if not match:
            raise ValueError(
                "expected exact MAJOR.MINOR.MICRO without pre-release or suffix"
            )
        if match[1] not in planned_minors:
            raise ValueError("verified interpreter outside planned scope")
        verified_minors.add(match[1])

    unverified = tuple(
        minor for minor in planned_minors if minor not in verified_minors
    )
    return AgentVerificationReport(
        planned_minors=tuple(planned_minors),
        verified_interpreters=tuple(verified_interpreters),
        unverified_minors=unverified,
        commands_executed=tuple(commands_executed),
    )
```

---

## 适用边界与例外

1. **纯概念讨论或离线评审任务**：在不修改代码且无须运行测试的纯方案问答场景，无需强行执行全套测试矩阵，但仍须明确声明未实跑验证。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`test_metadata_and_report_recognize_only_supported_evidence`](../../tests/test_stage3_security_web_data_ai.py) 验证版本下限、依赖标记与命令记录的判定边界。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`）。

---

## 权威来源

- [Python 3.12 标准库 itertools.batched](https://docs.python.org/3.12/library/itertools.html#itertools.batched)（2026-12-26 核验）

- [PEP 20 — The Zen of Python](https://peps.python.org/pep-0020/)（`pep`，Active，核验日期：`2026-12-16`）
- 凌霄版 AI Agent 前置核查原则：[`handbook/conventions.md`](../conventions.md)（`lingxiao-decision`，核验日期：`2026-12-16`）
