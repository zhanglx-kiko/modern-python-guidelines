# PY-SEC-001 启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值

## 规则元数据

```toml
id = "PY-SEC-001"
title_zh = "启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值"
title_en = "Fail Fast on Startup Config Validation Without Leaking Raw Values in Errors, Logs, or Default Tracebacks"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有读取环境变量、密钥配置与输出启动/拒绝日志的安全边界代码。"
applicability_en = "Applies across Python 3.11–3.15 to startup configuration loaders, secret holders, and error/log redaction boundaries."
summary_en = "Validate required startup config upfront into a typed immutable dataclass (using `field(repr=False)` on secrets), reject missing secrets instead of falling back to hardcoded defaults, and raise redacted errors with `from None` so neither `str(err)` nor default `traceback.format_exception` echoes raw values."
verified_date = "2026-12-16"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法判断某条异常消息、异常链回溯（`from exc`）或日志语句是否间接回显了敏感配置原值。",
  "`from None` 仅将 `__suppress_context__` 设为 `True` 以抑制默认 traceback 展示，不会删除对象上的 `__context__` 属性；`field(repr=False)` 也仅控制数据类 `repr` 表示。外部接口严禁直接序列化异常对象或采集原始帧局部变量。",
]
not_covered_en = [
  "Neither Ruff nor mypy detects secret values echoed through chained tracebacks (`from exc`), error messages, or logs.",
  "`from None` suppresses default traceback formatting without erasing `__context__`, and `field(repr=False)` controls dataclass `repr` only; external boundaries must never serialize exception internals or frame locals.",
]

[[examples.compliant]]
path = "examples/patterns/security_and_web.py"
symbol = "load_service_config"
description_zh = "启动期一次性校验 HTTPS 地址、必填令牌与有限超时范围；解析失败使用 `raise ConfigValidationError(...) from None`，仅暴露配置键名与安全原因。"
description_en = "Validates HTTPS base URL, required token, and finite timeout bounds upfront, raising `ConfigValidationError(...) from None` with key name and safe reason only."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "load_service_config_leaking_cause"
description_zh = "解析 `float(raw_timeout)` 失败时使用 `from exc` 链接原始 `ValueError`，外层 `str(err)` 虽无原值，但标准 `traceback.format_exception` 仍会暴露原始配置内容。"
description_en = "Chains `from exc` on `float(raw_timeout)` failure; while `str(err)` hides the value, standard `traceback.format_exception` still exposes the raw configuration input."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_sec_001_a2_config_redaction_and_from_none_boundary"
description_zh = "使用虚构敏感标记验证外层消息、标准格式化回溯、`repr(cfg)` 与对外日志均零泄露，并复现 `from exc` 反例在回溯中的真实泄露。"

[[sources]]
title = "Python 3.15 Standard Library — Built-in Exceptions (`__suppress_context__` & Exception context)"
url = "https://docs.python.org/3.15/builtins/exceptions.html#exception-context"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方说明 `raise ... from None` 设置 `__suppress_context__ = True` 抑制默认回溯展示，但不清除 `__context__` 引用。"

[[sources]]
title = "Python 3.15 Standard Library — dataclasses (`field(repr=False)`)"
url = "https://docs.python.org/3.15/library/dataclasses.html#dataclasses.field"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "说明 `repr=False` 仅控制生成的 `__repr__` 字符串，不替代外部序列化与日志脱敏。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Config Redaction & Fail-Fast Boundary"
ref = "examples/patterns/security_and_web.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版安全红线：配置报错只留键名与安全原因，用虚构标记验证消息、默认回溯与对外日志均不泄露原值。"
[agent]
priority = 1
trigger_terms = ["第20章 安全编码及配置管理", "PY-SEC-001", "启动期配置必须强类型快速失败校验，且错误消息、日志与默认异常展示边界不得泄露敏感配置原值", "敏感配置", "环境变量密钥", "秘密泄露", "脱敏日志", "from None", "硬编码密码", "配置校验", "密钥写死在代码", "密码写在代码里", "启动时校验配置", "环境变量没配", "hardcoded secret", "密钥打进日志"]
preflight_zh = ["列出敏感配置来源、类型、必填项、范围和日志边界。", "确认错误消息、异常链、repr、序列化和对外响应各自的泄露面。"]
required_evidence_zh = ["运行隔离验证，用缺失、非法和边界配置核对快速失败、脱敏消息和标准回溯输出。", "检查 dataclass repr、日志、异常上报和外部响应不会回显原值。"]
stop_conditions_zh = ["秘密来源、日志采集器或异常展示边界无法确认时停止。", "只看 str(err) 而未核对 traceback、repr 和上报器时不得宣称脱敏。"]
human_decision_zh = ["需要改变秘密轮换、配置来源或安全错误契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 应用与工具在启动阶段**必须**将配置一次性解析并校验为强类型不可变配置对象，缺失必需秘密配置时必须立即快速失败（**严禁**回退到硬编码默认口令或测试密钥）；同时在安全展示边界必须满足：

1. **报错仅保留配置键名与安全拒绝原因**：不得把原始环境变量值、令牌片段或错误输入原串拼进异常消息或对外日志；
2. **敏感解析失败使用 `from None` 阻断默认异常链回显**：例如 `float(raw)` / `int(raw)` 的内置 `ValueError` 会携带原始输入字符串，若直接 `from exc` 会通过完整异常链泄露输入内容；
3. **认清技术手段的精确边界**：`from None` 仅抑制标准回溯展示而不删除异常对象上的 `__context__`；`field(repr=False)` 仅控制 `repr(cfg)` 输出；外部响应、日志采集器与错误上报切勿直接序列化异常对象内部字段或自动抓取敏感局部帧变量。

---

## 设计理由

1. **隐蔽的回溯泄露**：即便外层异常写成 `ConfigValidationError("APP_TIMEOUT_SECONDS", "must be a valid decimal float")` 不含原值，只要链了 `from exc`，调用 `traceback.format_exception(err)` 或日志框架记录 `exc_info=True` 时，原始 `ValueError: could not convert string to float: 'bad-SECRET...'` 依然会被完整打进日志！
2. **保持足够排障信息**：脱敏不是“什么都不报”——明确报告失败的配置键名（如 `APP_TIMEOUT_SECONDS`）与合法约束范围，既可快速定位配置错误，又绝不外泄值内容。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `load_service_config_leaking_cause`）。使用 `from exc` 链接了携带原始字符串的底层 `ValueError`。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#load_service_config_leaking_cause -->
```python
def load_service_config_leaking_cause(env: Mapping[str, str]) -> ServiceConfig:
    """Counterexample for PY-SEC-001 (A2): ``from exc`` exposes raw value in traceback."""
    base_url = env.get("APP_API_BASE_URL", "").strip()
    token = env.get("APP_API_TOKEN", "").strip()
    raw_timeout = env.get("APP_TIMEOUT_SECONDS", "5.0").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError as exc:
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be a valid decimal float",
        ) from exc
    if not math.isfinite(timeout):
        raise ConfigValidationError("APP_TIMEOUT_SECONDS", "must be finite")
    return ServiceConfig(
        api_base_url=base_url,
        api_token=token,
        timeout_seconds=timeout,
    )
```

---

## 合规正例

源码位置：[`examples/patterns/security_and_web.py`](../../examples/patterns/security_and_web.py)（函数 `load_service_config`，配合同文件 `ServiceConfig` 的 `field(repr=False)` 与 `format_public_config_error`）。

<!-- sync-code: examples/patterns/security_and_web.py#load_service_config -->
```python
def load_service_config(env: Mapping[str, str]) -> ServiceConfig:
    """Parse and fail-fast validate startup configuration without leaking raw values.

    Ref: PY-SEC-001. Uses ``raise ConfigValidationError(...) from None`` when
    parsing fails so neither ``str(err)`` nor default ``traceback.format_exception``
    echoes raw secret or untrusted configuration values. Note that ``from None``
    sets ``__suppress_context__ = True`` for default formatting rather than
    deleting ``__context__``; external boundaries must never inspect/serialize
    exception internals or frame locals.
    """
    base_url = env.get("APP_API_BASE_URL", "").strip()
    if not base_url.startswith("https://"):
        raise ConfigValidationError("APP_API_BASE_URL", "must use https://")

    token = env.get("APP_API_TOKEN", "").strip()
    if not token:
        raise ConfigValidationError("APP_API_TOKEN", "missing required secret value")

    raw_timeout = env.get("APP_TIMEOUT_SECONDS", "5.0").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError:
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be a valid decimal float",
        ) from None

    if not math.isfinite(timeout) or not (0.1 <= timeout <= 60.0):
        raise ConfigValidationError(
            "APP_TIMEOUT_SECONDS",
            "must be finite and between 0.1 and 60.0",
        )

    return ServiceConfig(
        api_base_url=base_url,
        api_token=token,
        timeout_seconds=timeout,
    )
```

---

## 适用边界与例外

1. **受控内部纯非敏感业务解析**：对已知不含秘密的公开业务数据文件（如补货单 JSONL 中的 SKU/箱数），仍应默认遵循 [PY-EXC-001](./PY-EXC-001.md) 使用 `from exc` 保留完整根因链，不要把所有内部排障异常都一刀切改成 `from None`。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。必须通过虚构敏感标记的脱敏回归测试核验 `str(err)`、`traceback.format_exception`、`repr(cfg)` 与对外日志均无泄露。

---

## 对应自动化测试

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_sec_001_a2_config_redaction_and_from_none_boundary`）与 [`tests/test_verification_guards.py`](../../tests/test_verification_guards.py)（`test_stage2_p2_redaction_and_gbk_console_safety`）。

---

## 权威来源

- [Python 3.15 Standard Library — Exception context](https://docs.python.org/3.15/builtins/exceptions.html#exception-context)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — `dataclasses.field`](https://docs.python.org/3.15/library/dataclasses.html#dataclasses.field)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- 凌霄版配置脱敏工程决策：[`examples/patterns/security_and_web.py`](../../examples/patterns/security_and_web.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
