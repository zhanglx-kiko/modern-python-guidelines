# PY-LLM-002 提示词与模型配置应版本化管理，变更须跑固定评测集

## 规则元数据

```toml
id = "PY-LLM-002"
title_zh = "提示词与模型配置应版本化管理，变更须跑固定评测集"
title_en = "Version Prompts and Model Config; Gate Changes on a Fixed Evaluation Set"
level = "recommended"
level_zh = "推荐"
chapter_number = 23
chapter_zh = "第23章 AI 应用工程实践"
chapter_en = "Chapter 23 · AI Application Engineering"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters."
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
symbol = "PromptVersion"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "prompt_config_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_llm_002_prompt_versioning"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "本手册基于工程风险与可维护性作出的约定，样板见合规正例。"
[agent]
priority = 2
trigger_terms = ["PY-LLM-002", "提示词与模型配置应版本化管理，变更须跑固定评测集", "第23章 AI 应用工程实践", "提示词版本", "prompt 版本管理", "模型评测集", "prompt evaluation", "提示词改版", "改提示词没跑评测", "提示词回归测试", "模型配置版本化", "固定评测集", "eval dataset"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 提示词与模型配置应版本化管理，变更须跑固定评测集。

1. 提示词、模型名、温度等参数进版本库与代码一起评审，不散落在控制台或环境变量里口口相传。
2. 改提示词/换模型前跑固定评测集对比，记录通过率与典型失败；评测集与调参集分离，防过拟合。
3. 线上请求记录提示词版本与模型版本，出问题能回溯是哪一版引入的。

---

## 设计理由

1. 提示词改一句话效果天差地别，没有版本与评测就是盲改，回归了也不知道。
2. 模型供应商会静默更新，记录版本是事后归因的唯一线索。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `prompt_config_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#prompt_config_unsafe -->
```python
def prompt_config_unsafe() -> dict[str, str]:
    """Counterexample for PY-LLM-002: unversioned prompt in a dict."""
    return {"prompt": "summarize this", "model": "latest"}
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `PromptVersion`）。

<!-- sync-code: examples/patterns/extended_rules.py#PromptVersion -->
```python
@dataclass(frozen=True)
class PromptVersion:
    """Versioned prompt + model config. Ref: PY-LLM-002."""

    name: str
    version: int
    prompt: str
    model: str
    temperature: float
```

---

## 适用边界与例外

1. 探索阶段可快速试，但上线版本必须落库并评测。
2. 用户自带提示词的场景记录其哈希与来源，不强行版本化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_llm_002_prompt_versioning` 覆盖合规路径与反例差异。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
