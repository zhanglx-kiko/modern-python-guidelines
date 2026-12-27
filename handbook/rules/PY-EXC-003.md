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
applicability_zh = "跨模块的公共接口和要重试的调用链；小工具可直接用标准异常，编程错误不要包装成领域异常。"
applicability_en = "Cross-module public interfaces and retrying call chains; small tools may use standard exceptions, and programming errors stay unwrapped."
summary_en = "Define a domain base exception; mark transient vs permanent failures so callers retry only what can succeed."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出哪类失败值得重试，异常码划分和文案分工要结合调用方怎么处理。",
]
not_covered_en = [
  "Tools cannot tell which failures deserve retries; error-code design depends on how callers react.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "DomainError"
description_zh = "DomainError 作基类统一捕获，TransientError 用 retryable 和 code 标明可重试，程序靠字段判断不靠文案。"
description_en = "DomainError is the catch-all base; TransientError marks itself retryable with a code, so callers branch on fields, not message text."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "PermanentError"
description_zh = "永久失败单独成类，重试逻辑只对瞬时类生效。"
description_en = "Retrying will not help (validation, permission)."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "should_retry"
description_zh = "能不能重试看类型，不看文案。"
description_en = "Retry decided by type, never by message text."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "domain_error_fields"
description_zh = "边界转换读机器可读字段，不解析 prose。"
description_en = "Boundary conversion reads fields, not prose."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "raise_bare_unsafe"
description_zh = "raise_bare_unsafe 抛裸 RuntimeError 只带一句 something failed，调用方无从判断能不能重试。"
description_en = "raise_bare_unsafe raises a bare RuntimeError saying 'something failed', leaving callers unable to decide on retries."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "should_retry_unsafe"
description_zh = "靠文案里有没有 timeout 决定重试，文案一改就错。"
description_en = "Counterexample for PY-EXC-003: retry decided by matching prose."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_exc_003_exception_hierarchy"
description_zh = "TransientError 是 DomainError 子类且 retryable 为真、code 正确，基类则默认不可重试。"

[[sources]]
title = "Python Standard Library — exceptions"
url = "https://docs.python.org/3/builtins/exceptions.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "标准库异常层次的组织方式：基类统一捕获、子类区分语义，本条把这套搬到领域异常上。"
[agent]
priority = 2
trigger_terms = ["第9章 异常处理与错误模型", "PY-EXC-003", "领域异常应成层次：基类统一捕获，子类区分可重试与不可重试", "异常层次", "领域异常", "可重试异常", "exception hierarchy", "异常分类", "哪些异常能重试", "自定义异常基类", "retryable error", "non-retryable", "业务异常分层", "异常基类"]
preflight_zh = ["先列失败种类并分瞬时与永久：超时限流连接重置可重试，校验权限不存在重试也没用。", "边界层在哪统一捕获转响应先定好，别让裸 ValueError 一路飞到用户面前。"]
required_evidence_zh = ["重试逻辑只对瞬时类生效有测试覆盖，永久失败不会被重试放大。", "异常带机器可读的 code 和实体 ID，文案改了调用方的判断不受影响。"]
stop_conditions_zh = ["失败到底算瞬时还是永久说不清、重试可能重复扣款或重复下单时停下，先定幂等再谈重试。"]
human_decision_zh = ["异常层次划几层、错误码词表谁维护，由负责人结合调用方需求定。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#should_retry_unsafe -->
```python
def should_retry_unsafe(exc: Exception) -> bool:
    """Counterexample for PY-EXC-003: retry decided by matching prose."""
    return "timeout" in str(exc)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `DomainError`）。

<!-- sync-code: examples/patterns/extended_rules.py#DomainError -->
```python
class DomainError(Exception):
    """Base for domain failures. Ref: PY-EXC-003.

    Carries machine-readable fields (``code`` on the class,
    ``entity_id`` per instance); the message is for humans.
    """

    retryable = False
    code = "domain_error"

    def __init__(self, message: str, *, entity_id: str | None = None) -> None:
        super().__init__(message)
        self.entity_id = entity_id
```

<!-- sync-code: examples/patterns/extended_rules.py#PermanentError -->
```python
class PermanentError(DomainError):
    """Retrying will not help (validation, permission). Ref: PY-EXC-003."""

    retryable = False
    code = "permanent_error"
```

<!-- sync-code: examples/patterns/extended_rules.py#should_retry -->
```python
def should_retry(exc: Exception) -> bool:
    """Retry decided by type, never by message text. Ref: PY-EXC-003."""
    return isinstance(exc, DomainError) and exc.retryable
```

<!-- sync-code: examples/patterns/extended_rules.py#domain_error_fields -->
```python
def domain_error_fields(exc: DomainError) -> dict[str, object]:
    """Boundary conversion reads fields, not prose. Ref: PY-EXC-003."""
    return {"code": exc.code, "retryable": exc.retryable, "entity_id": exc.entity_id}
```

---

## 适用边界与例外

1. 小工具可直接用标准异常，但跨模块公共接口建议领域异常。
2. 编程错误（TypeError 等）不包装成领域异常，让它暴露。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出哪类失败值得重试，异常码划分和文案分工要结合调用方怎么处理。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_exc_003_exception_hierarchy`：TransientError 是 DomainError 子类且 retryable 为真、code 正确，基类则默认不可重试。

---

## 权威来源

- [Python Standard Library — exceptions](https://docs.python.org/3/builtins/exceptions.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
