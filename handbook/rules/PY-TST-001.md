# PY-TST-001 自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过

## 规则元数据

```toml
id = "PY-TST-001"
title_zh = "自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过"
title_en = "Require Verified Test Execution Evidence and Config Integrity in Quality Gates; Never Treat Collect-Only as Passing"
level = "mandatory"
level_zh = "强制"
chapter_number = 19
chapter_zh = "第19章 测试与工程质量门禁"
chapter_en = "Chapter 19 · Testing and Quality Gates"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有工程测试验收入口、CI 质量门禁脚本与缺陷回归验证流程。"
applicability_en = "Applies across Python 3.11–3.15 to automated test gates, CI verification scripts, and regression proof pipelines."
summary_en = "Never judge a test gate solely by `pytest` exit code `0`; verify real collected/executed/passed/failed/skipped/deselected counts (including teardown skips), prevent collect-only or silent filter bypasses, and keep read-only gates from mutating repository files."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "原生 `pytest` 在 `--collect-only` 或 `python_functions` 过滤掉核心失败用例时仍会返回退出码 `0`；必须由受控审计钩子（如本仓库 `tools/_pytest_audit_plugin.py`）与隔离负向门禁测试共同把关。",
]
not_covered_en = [
  "Vanilla `pytest` exits `0` on `--collect-only` or when `python_functions` silently hides a failing test; structured execution auditing and negative gate regressions are required.",
]

[[examples.compliant]]
path = "examples/patterns/engineering_contracts.py"
symbol = "verify_test_gate_evidence"
description_zh = "校验结构化执行证据：拒绝零收集、零执行（`--collect-only`）、意外跳过、意外筛除以及计数不一致。"
description_en = "Validates structured test execution evidence, rejecting zero execution (`--collect-only`), unexpected skips, deselections, and count mismatches."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "audit_exit_code_only_false_green"
description_zh = "仅依据进程退出码为 `0` 即判为通过，面对 `PYTEST_ADDOPTS=--collect-only`（0 条测试执行）产生虚假绿灯。"
description_en = "Relies solely on exit code `0`, producing a false green when `executed_count == 0` under `--collect-only`."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts"
description_zh = "验证门禁证据校验拒绝 `executed_count == 0` 的虚假绿灯。"

[[tests]]
path = "tests/test_verification_guards.py"
symbol = "test_pytest_audit_rejects_collect_only_and_env_addopts"
description_zh = "本仓库真实隔离回归测试：在临时副本中注入 `--collect-only` 与 `PYTEST_ADDOPTS` 验证完整门禁真实拦截。"

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_invalid_gate_counts_cannot_prove_success"
description_zh = "拒绝负计数和伪装成数字的布尔值。"

[[sources]]
title = "pytest Documentation — Exit Codes & Writing Hook Functions"
url = "https://docs.pytest.org/en/stable/reference/exit-codes.html"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "pytest 官方退出码与钩子文档说明退出码 `0` 并不自动证明全部预期测试经过完整三阶段执行。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Anti-False-Green Audit Gate"
ref = "tools/_pytest_audit_plugin.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版门禁工程决定：测试验收必须提供可机器核验的收集、执行、通过、跳过与节点唯一性证据。"
[agent]
priority = 1
trigger_terms = ["第19章 测试与工程质量门禁", "PY-TST-001", "自动化质量门禁必须核验真实测试执行证据与配置完整性，禁止将仅收集或静默筛选误报为通过", "测试门禁", "collect-only", "测试收集", "测试统计", "静默筛选", "pytest 退出码", "只读验收", "测试到底跑没跑", "只收集没执行", "测试假通过", "pytest 没跑到", "测试数量对不上", "CI 假绿"]
preflight_zh = ["确认测试入口、配置、过滤器、插件和报告目录均在授权范围内。", "定义收集、执行、通过、失败、跳过、筛除和清理的预期统计。"]
required_evidence_zh = ["运行真实测试门禁并核对收集、执行、通过、失败、跳过和筛除计数。", "检查配置、stderr、环境变量和只读路径没有静默改变门禁或写入正式文件。"]
stop_conditions_zh = ["只有 collect-only、静态检查或零执行结果时停止通过判定。", "配置、过滤器或报告产物来源无法核对时不得宣称门禁通过。"]
human_decision_zh = ["需要改变质量门禁、豁免、跳过或发布准入标准时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 自动化质量门禁**严禁**仅凭工具进程退出码为 `0` 判定验证通过。测试与静态检查验收必须：

1. 核验真实测试执行计数（收集数、实际执行数、干净通过数、失败数、跳过数含 teardown 跳过、筛除数），拒绝 `--collect-only`、零执行、无理由跳过或静默筛选丢弃必跑用例；
2. 检查工具配置完整性与 stderr 异常（例如 mypy 拼错选项在 exit 0 时仅输出 stderr 告警，或局部覆盖静默削弱核心规则）；
3. 保证只读验收路径不会触发自动修复或向仓库正式文件写入报告产物。

---

## 设计理由

1. **退出码 `0` 存在多类真实假绿漏洞**：外部注入 `PYTEST_ADDOPTS=--collect-only`、修改 `[tool.pytest.ini_options].python_functions` 过滤掉失败用例、或在 `teardown` 阶段静默 `pytest.skip` 均可能让朴素门禁错误报绿。
2. **保护门禁本身的可信度**：对重要规则和门禁，应保留“先在隔离副本复现故障、修复后转绿”的负向回归测试（参见本仓库 [`tests/test_verification_guards.py`](../../tests/test_verification_guards.py)）。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `audit_exit_code_only_false_green`）。忽略 `executed_count == 0` 直接把退出码 `0` 判为通过。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#audit_exit_code_only_false_green -->
```python
def audit_exit_code_only_false_green(exit_code: int, executed_count: int) -> bool:
    """Counterexample for PY-TST-001: treats ``exit_code == 0`` as passed when 0 tests ran."""
    del executed_count
    return exit_code == 0
```

---

## 合规正例

源码位置：[`examples/patterns/engineering_contracts.py`](../../examples/patterns/engineering_contracts.py)（函数 `verify_test_gate_evidence`；本仓库完整三阶段 `pytest` 原生钩子实现见 [`tools/_pytest_audit_plugin.py`](../../tools/_pytest_audit_plugin.py)）。

<!-- sync-code: examples/patterns/engineering_contracts.py#verify_test_gate_evidence -->
```python
def verify_test_gate_evidence(evidence: GateExecutionEvidence) -> list[str]:
    """Verify real test execution evidence instead of trusting exit code 0 alone.

    Ref: PY-TST-001. Rejects zero-collected, collect-only (``executed_count == 0``),
    deselected subsets, unexpected skips, and count mismatches even when exit
    code is ``0``.
    """
    errors: list[str] = []
    if any(
        type(value) is not int or value < 0
        for value in (
            evidence.exit_code,
            evidence.collected_count,
            evidence.executed_count,
            evidence.passed_count,
            evidence.failed_count,
            evidence.skipped_count,
            evidence.deselected_count,
        )
    ):
        return ["gate evidence must contain non-negative integer counts and status"]
    if evidence.exit_code != 0:
        errors.append(f"non-zero exit code: {evidence.exit_code}")
    if evidence.collected_count < 1:
        errors.append("no tests collected")
    if evidence.executed_count < 1:
        errors.append("zero tests executed (collect-only or aborted run)")
    if evidence.deselected_count > 0:
        errors.append(f"unexpected deselected tests: {evidence.deselected_count}")
    if evidence.skipped_count > 0:
        errors.append(f"unexpected skipped tests: {evidence.skipped_count}")
    if evidence.failed_count > 0:
        errors.append(f"failed tests present: {evidence.failed_count}")
    if evidence.executed_count != evidence.collected_count:
        errors.append(
            f"executed_count ({evidence.executed_count}) != "
            f"collected_count ({evidence.collected_count})"
        )
    if evidence.passed_count != evidence.executed_count:
        errors.append(
            f"passed_count ({evidence.passed_count}) != "
            f"executed_count ({evidence.executed_count})"
        )
    return errors
```

---

## 适用边界与例外

1. **受控开发期局部快速自测**：开发者在本地编写单测过程中使用 `pytest -k foo` 加速迭代完全正常，但合并前与交付验收必须执行完整门禁并如实报告范围。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`（本仓库通过 `tools.verify` 与 `tools/_pytest_audit_plugin.py` 落实门禁自检）。

---

## 对应自动化测试

- [`test_invalid_gate_counts_cannot_prove_success`](../../tests/test_stage3_security_web_data_ai.py) 拒绝负计数和伪装成数字的布尔值。

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`）与 [`tests/test_verification_guards.py`](../../tests/test_verification_guards.py)（`test_pytest_audit_rejects_collect_only_and_env_addopts` 等全套门禁负向回归）。

---

## 权威来源

- [pytest Documentation — Exit Codes](https://docs.pytest.org/en/stable/reference/exit-codes.html)（`tool-docs`，核验日期：`2026-12-16`）
- 本仓库三阶段测试审计实现：[`tools/_pytest_audit_plugin.py`](../../tools/_pytest_audit_plugin.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
