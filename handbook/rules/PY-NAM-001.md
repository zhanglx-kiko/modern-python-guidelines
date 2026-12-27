# PY-NAM-001 对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数

## 规则元数据

```toml
id = "PY-NAM-001"
title_zh = "对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数"
title_en = "Include Explicit Units and Use Keyword-Only Arguments for Multi-Option Public APIs"
level = "recommended"
level_zh = "推荐"
chapter_number = 1
chapter_zh = "第1章 命名、布局与格式"
chapter_en = "Chapter 1 · Naming, Layout, and Formatting"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下跨模块或对外暴露、带有时长/容量/重试次数等量纲参数或多项可选布尔开关的公共函数与方法。"
applicability_en = "Applies across Python 3.11–3.15 to public and cross-module functions carrying unit-bearing numeric parameters or multiple optional boolean/tuning switches."
summary_en = "Name unit-bearing parameters with explicit units (e.g., `timeout_seconds`) and place optional flags after `*` as keyword-only parameters so call sites stay self-documenting and resilient to future parameter additions."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断 `timeout` 参数的语义单位究竟是秒还是毫秒，也无法自动裁决哪些可选布尔开关应放入仅关键字区。",
  "对外接口的命名改造与弃用过渡策略必须结合调用方范围通过代码评审与兼容测试验证。",
]
not_covered_en = [
  "Neither Ruff nor mypy can infer whether a parameter like `timeout` represents seconds or milliseconds, nor decide which optional flags should be keyword-only.",
  "Public API evolution and deprecation shims require behavioral compatibility tests and code review.",
]

[[examples.compliant]]
path = "examples/patterns/api_and_modules.py"
symbol = "fetch_order_payload"
description_zh = "使用 `timeout_seconds` 显式表达单位，并通过 `*` 将可选开关与重试参数限定为仅关键字参数。"
description_en = "Uses explicit units (`timeout_seconds`) and enforces keyword-only options via `*`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "fetch_ambiguous_positional"
description_zh = "使用单字母缩写 `u`/`t`/`f` 且无单位标注，允许按位置误传超时与布尔开关。"
description_en = "Uses opaque abbreviations (`u`, `t`, `f`) without units and accepts error-prone positional flags."

[[tests]]
path = "tests/test_stage3_foundations.py"
symbol = "test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim"
description_zh = "验证仅关键字显式单位接口、非法参数校验以及过渡期 `DeprecationWarning` 兼容包装。"

[[sources]]
title = "PEP 8 — Naming Conventions"
url = "https://peps.python.org/pep-0008/#naming-conventions"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "Python 官方风格指南强调可读性与明确命名约定。"

[[sources]]
title = "PEP 3102 — Keyword-Only Arguments"
url = "https://peps.python.org/pep-3102/"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "正式确立 `*` 之后的仅关键字参数语法，提升调用点自解释性与演进安全性。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Explicit Units & Keyword-Only Options"
ref = "examples/patterns/api_and_modules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版工程推荐：对外接口涉及量纲与多开关时优先显式单位与仅关键字参数。"
[agent]
priority = 2
trigger_terms = ["PY-NAM-001", "对外与跨模块参数涉及单位或多项可选开关时应显式标明单位并使用仅关键字参数", "第1章 命名、布局与格式", "参数单位", "秒和毫秒", "金额单位", "关键字参数", "keyword-only", "可选开关", "timeout_ms", "秒还是毫秒", "分还是元", "单位没写清", "参数带单位", "布尔开关参数", "只能关键字传"]
preflight_zh = ["识别跨模块参数的单位、默认值和可选开关组合。", "确认调用方能从签名和名称区分秒、毫秒、金额或计数。"]
required_evidence_zh = ["运行隔离验证，以错误单位、关键字和位置参数对照调用并核对实际效果。", "搜索全部调用方和序列化边界，验证命名与单位一致。"]
stop_conditions_zh = ["参数单位、默认值或组合语义不清时停止。", "只改定义而未核对跨模块调用方时不得宣称兼容。"]
human_decision_zh = ["需要改变公共参数、单位或默认开关时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 当公共或跨模块函数包含**时长、大小、金额最小单位或阈值**等带量纲参数，或包含**多个可选开关/布尔参数**时，应在参数名中显式标明单位（如 `timeout_seconds`、`retry_delay_ms`、`max_payload_bytes`），并使用 `*` 将可选配置参数限定为**仅关键字参数**。

---

## 设计理由

1. **消除单位误读引发的生产故障**：调用方写出 `fetch(url, 5000, True, 0)` 时，评审者无法判断 `5000` 是秒还是毫秒；若接口按秒解析，一次超时可能挂起超过 80 分钟。
2. **提升调用点可读性与前向兼容性**：仅关键字参数强制调用方写出 `bypass_cache=True`，避免相邻布尔或整型参数调序后静默传错值，同时允许未来安全追加新的可选参数。
3. **为何定为【推荐】而非【强制】**：小型内部私有辅助函数、数学二元函数或需兼容既有外部位置调用协议的包装器在权衡后可保持位置调用，本规则要求的是面向跨模块与公共接口的默认工程首选。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `fetch_ambiguous_positional`）。该写法在语法与类型检查下完全合法，但存在单位不明、缩写晦涩与位置布尔参数易混淆等维护隐患。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#fetch_ambiguous_positional -->
```python
def fetch_ambiguous_positional(
    u: str,
    t: int = 30,
    f: bool = False,
    retry: int = 3,
) -> dict[str, object]:
    """Counterexample for PY-NAM-001: cryptic names, unitless timeout, positional flags."""
    return {"u": u, "t": t, "f": f, "retry": retry}
```

---

## 合规正例

源码位置：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（函数 `fetch_order_payload`）。显式标明 `timeout_seconds` 单位并通过 `*` 要求可选参数以关键字传递；如需兼容既有对外位置调用方，可另设带 `DeprecationWarning` 的过渡包装函数（同文件 `fetch_order_legacy`）。

<!-- sync-code: examples/patterns/api_and_modules.py#fetch_order_payload -->
```python
def fetch_order_payload(
    url: str,
    *,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    bypass_cache: bool = False,
    max_retries: int = 3,
) -> dict[str, object]:
    """Build a normalized request descriptor with explicit units and keyword-only flags.

    Ref: PY-NAM-001. Requires keyword arguments for optional switches and carries
    explicit units (``timeout_seconds``) so callers cannot silently swap positional
    arguments or misread seconds as milliseconds.
    """
    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    if max_retries < 0:
        raise ValueError("max_retries must be non-negative")
    return {
        "url": url,
        "timeout_seconds": timeout_seconds,
        "bypass_cache": bypass_cache,
        "max_retries": max_retries,
    }
```

---

## 适用边界与例外

1. **已有强类型量纲对象时可省略重复单位后缀**：例如参数类型已是 `datetime.timedelta`，则 `timeout: timedelta` 本身已无单位歧义。
2. **明确的位置调用惯例**：单参数核心转换函数、比较器或标准协议回调（如 `key`、`__getitem__`）无需强行加入 `*`。
3. **存量对外 SDK 演进**：已发布的公共函数不得直接破坏位置调用兼容性，应通过新增推荐入口并保留带 `DeprecationWarning` 的兼容包装完成平滑迁移。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。
- **覆盖边界**：Ruff（如未在根仓启用的 `FBT` 布尔位置参数线索）仅能提供有限启发，无法判断业务量纲语义或外部接口兼容策略，须结合测试与评审把关。

---

## 对应自动化测试

- [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)（`test_py_nam_001_keyword_only_explicit_units_and_deprecation_shim`）：验证显式单位参数、非法超时拒绝及旧位置调用包装的 `DeprecationWarning` 行为。

---

## 权威来源

- [PEP 8 — Naming Conventions](https://peps.python.org/pep-0008/#naming-conventions)（`pep`，Active，核验日期：`2026-12-16`）
- [PEP 3102 — Keyword-Only Arguments](https://peps.python.org/pep-3102/)（`pep`，Final，核验日期：`2026-12-16`）
- 凌霄版接口命名与仅关键字参数工程决策：[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
