# PY-PKG-002 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖

## 规则元数据

```toml
id = "PY-PKG-002"
title_zh = "依赖应最小化：能用标准库不引第三方，可选功能做可选依赖"
title_en = "Minimize Dependencies: Prefer the Standard Library; Optional Features Get Optional Dependencies"
level = "reference"
level_zh = "参考"
chapter_number = 18
chapter_zh = "第18章 环境、包管理与构建发布"
chapter_en = "Chapter 18 · Environments, Packaging, and Release"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "optional_feature_hint"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "optional_feature_hint_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_pkg_002_optional_dependency_hint"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Packaging User Guide — dependency specifiers"
url = "https://packaging.python.org/en/latest/specifications/dependency-specifiers/"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 3
trigger_terms = ["PY-PKG-002", "依赖应最小化：能用标准库不引第三方，可选功能做可选依赖", "第18章 环境、包管理与构建发布", "依赖最小化", "可选依赖", "extras", "第三方库选型", "标准库能不能做", "引入第三方库", "少装一个包", "依赖太重", "optional dependency", "新增一个依赖"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【参考】** 依赖应最小化：能用标准库不引第三方，可选功能做可选依赖。

1. 引入第三方依赖前先确认标准库确实不够；每个依赖都是供应链、升级与漏洞响应成本。
2. 重型或小众功能做成可选依赖（extras），未安装时给清晰错误与安装提示，不让核心功能被拖下水。
3. 依赖版本范围与锁文件策略见 PY-PKG-001；定期清理不再使用的依赖。

---

## 设计理由

1. 依赖树膨胀是 Python 项目维护成本的大头：一个小工具拖进半个生态，升级时全员陪绑。
2. 可选依赖让大多数用户只装需要的部分，安装失败面也小。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `optional_feature_hint_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#optional_feature_hint_unsafe -->
```python
def optional_feature_hint_unsafe(module_name: str) -> str:
    """Counterexample for PY-PKG-002: cryptic failure for missing extra."""
    return "error"
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `optional_feature_hint`）。

<!-- sync-code: examples/patterns/extended_rules.py#optional_feature_hint -->
```python
def optional_feature_hint(module_name: str) -> str:
    """Actionable hint when an optional dependency is missing. Ref: PY-PKG-002."""
    return f"install the extra providing {module_name} to enable this feature"
```

---

## 适用边界与例外

1. 成熟库明显优于自研（密码学、日期时区数据、HTTP）时直接用，不为最小化而造轮子。
2. 内部平台统一栈可放宽，但仍登记用途。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_pkg_002_optional_dependency_hint` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Packaging User Guide — dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)（`tool-docs`，核验日期：`2026-12-27`）
