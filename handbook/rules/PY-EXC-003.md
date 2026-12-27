# PY-EXC-003 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试

## 规则元数据

```toml
id = "PY-EXC-003"
title_zh = "领域异常应成层次：基类统一捕获，子类区分可重试与不可重试"
title_en = "Domain Exceptions Form a Hierarchy: One Base to Catch, Subtypes for Retryability"
level = "recommended"
level_zh = "推荐"
chapter_number = 9
chapter_zh = "第9章 异常处理与错误模型"
chapter_en = "Chapter 9 · Exception Handling and Error Models"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed."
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
symbol = "DomainError"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "raise_bare_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_exc_003_exception_hierarchy"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — exceptions"
url = "https://docs.python.org/3/library/exceptions.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-EXC-003", "领域异常应成层次：基类统一捕获，子类区分可重试与不可重试", "第9章 异常处理与错误模型", "异常层次", "领域异常", "可重试异常", "exception hierarchy", "异常分类", "哪些异常能重试", "自定义异常基类", "retryable error", "non-retryable", "业务异常分层", "异常基类"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 领域异常应成层次：基类统一捕获，子类区分可重试与不可重试。

1. 项目定义领域异常基类，业务错误继承它；边界层统一捕获基类转换响应，不满天飞裸 `ValueError`/`RuntimeError`。
2. 瞬时失败（超时、限流、连接重置）与永久失败（校验、权限、不存在）在类型上区分，重试逻辑只对瞬时类生效。
3. 异常携带机器可读字段（错误码、实体 ID），文案给人看、字段给程序判断。

---

## 设计理由

1. 没有层次时调用方只能靠文案匹配判断能不能重试，文案一改重试就错。
2. 基类统一捕获让边界转换只有一处，漏转的内部异常不会直达用户。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `raise_bare_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#raise_bare_unsafe -->
```python
def raise_bare_unsafe() -> None:
    """Counterexample for PY-EXC-003: bare RuntimeError, no semantics."""
    raise RuntimeError("something failed")
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `DomainError`）。

<!-- sync-code: examples/patterns/extended_rules.py#DomainError -->
```python
class DomainError(Exception):
    """Base for domain failures. Ref: PY-EXC-003."""

    retryable = False
    code = "domain_error"
```

---

## 适用边界与例外

1. 小工具可直接用标准异常，但跨模块公共接口建议领域异常。
2. 编程错误（TypeError 等）不包装成领域异常，让它暴露。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_exc_003_exception_hierarchy` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — exceptions](https://docs.python.org/3/library/exceptions.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
