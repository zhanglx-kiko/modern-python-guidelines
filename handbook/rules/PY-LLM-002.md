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
applicability_zh = "提示词和模型配置要上线的地方；探索阶段可快速试，用户自带提示词记录哈希与来源即可。"
applicability_en = "Prompts and model configs going to production; exploration may move fast, and user-supplied prompts need only hash and source recorded."
summary_en = "Treat prompts as code: version, review, and evaluate against a frozen set before rollout; record model and parameters."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具判断不了评测集代不代表真实流量、改一句话提示词的回归有没有被测出来。",
]
not_covered_en = [
  "Tools cannot tell whether the eval set represents real traffic or a one-line prompt change regressed quality.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "PromptVersion"
description_zh = "PromptVersion 把提示词、模型名、温度和版本号冻在一个不可变对象里，变更走代码评审。"
description_en = "PromptVersion freezes prompt, model name, temperature, and version in one immutable object, so changes go through review."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "prompt_eval_gate"
description_zh = "改提示词或换模型先过固定评测集再上线。"
description_en = "A prompt/model change ships only if evals hold up."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "prompt_request_log_fields"
description_zh = "线上请求记录提示词与模型版本，出问题能回溯。"
description_en = "What each request records so it can be traced."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "prompt_config_unsafe"
description_zh = "prompt_config_unsafe 提示词散在字典里、模型写 latest，供应商一更新就不知道线上跑的是哪版。"
description_en = "prompt_config_unsafe keeps the prompt in a loose dict with model 'latest', so a provider update silently changes production behavior."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "promote_prompt_unsafe"
description_zh = "不看评测直接上线。"
description_en = "Counterexample for PY-LLM-002: ships without looking at evals."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_llm_002_prompt_versioning"
description_zh = "版本化配置的版本号、提示词、模型都可断言，反例的模型是 latest 这种不可追溯写法。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：提示词与模型配置进版本库、变更跑固定评测集、线上记录版本，是本手册的 LLM 变更纪律。"
[agent]
priority = 2
trigger_terms = ["第23章 AI 应用工程实践", "PY-LLM-002", "提示词与模型配置应版本化管理，变更须跑固定评测集", "提示词版本", "prompt 版本管理", "模型评测集", "prompt evaluation", "提示词改版", "改提示词没跑评测", "提示词回归测试", "模型配置版本化", "固定评测集", "eval dataset"]
preflight_zh = ["先确认评测集在哪、和调参集分没分开，改之前先跑一遍拿到基线通过率。", "线上请求记录提示词版本和模型版本没有，没记录先补记录再改提示词。"]
required_evidence_zh = ["变更说明里有运行固定评测集得到的前后通过率和典型失败样本，不是只说感觉变好了。", "出问题时能从日志定位到是哪一版提示词和模型引入的。"]
stop_conditions_zh = ["没有固定评测集就想换模型或大改提示词上线时停下，先建最小评测集再改。"]
human_decision_zh = ["评测通过率门槛、模型升级节奏、温度等参数谁能改，由负责人拍板。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#promote_prompt_unsafe -->
```python
def promote_prompt_unsafe(candidate_passed: int, total: int) -> bool:
    """Counterexample for PY-LLM-002: ships without looking at evals."""
    return True
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `PromptVersion`）。

<!-- sync-code: examples/patterns/extended_rules.py#PromptVersion -->
```python
@dataclass(frozen=True)
class PromptVersion:
    """Versioned prompt + model config. Ref: PY-LLM-002.

    ``model="latest"`` is rejected: it names whatever the provider
    serves today, so a past request could never be traced back.
    """

    name: str
    version: int
    prompt: str
    model: str
    temperature: float

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version < 1:
            raise ValueError("version must be a positive int")
        if not self.prompt.strip():
            raise ValueError("prompt must not be blank")
        if not self.model.strip() or self.model == "latest":
            raise ValueError("model must name a pinned model, not 'latest'")
        if not math.isfinite(self.temperature) or self.temperature < 0:
            raise ValueError("temperature must be a finite, non-negative number")
```

<!-- sync-code: examples/patterns/extended_rules.py#prompt_eval_gate -->
```python
def prompt_eval_gate(
    *, candidate_passed: int, total: int, baseline_rate: float
) -> bool:
    """A prompt/model change ships only if evals hold up. Ref: PY-LLM-002."""
    if type(total) is not int or total <= 0:
        raise ValueError("total must be a positive int")
    if not 0 <= candidate_passed <= total:
        raise ValueError("candidate_passed must be within 0..total")
    return candidate_passed / total >= baseline_rate
```

<!-- sync-code: examples/patterns/extended_rules.py#prompt_request_log_fields -->
```python
def prompt_request_log_fields(config: PromptVersion) -> dict[str, object]:
    """What each request records so it can be traced. Ref: PY-LLM-002."""
    return {
        "prompt_name": config.name,
        "prompt_version": config.version,
        "model": config.model,
    }
```

---

## 适用边界与例外

1. 探索阶段可快速试，但上线版本必须落库并评测。
2. 用户自带提示词的场景记录其哈希与来源，不强行版本化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具判断不了评测集代不代表真实流量、改一句话提示词的回归有没有被测出来。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_llm_002_prompt_versioning`：版本化配置的版本号、提示词、模型都可断言，反例的模型是 latest 这种不可追溯写法。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
