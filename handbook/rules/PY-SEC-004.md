# PY-SEC-004 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入

## 规则元数据

```toml
id = "PY-SEC-004"
title_zh = "禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入"
title_en = "Never Deserialize Untrusted Data with pickle or Unsafe YAML Loaders"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation."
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
symbol = "parse_settings_json"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "parse_settings_pickle_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_004_json_parsing_rejects_code_payload"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — pickle (warning on untrusted data)"
url = "https://docs.python.org/3/library/pickle.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-004", "禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入", "第20章 安全编码及配置管理", "反序列化", "pickle 安全", "yaml.load", "unsafe deserialization", "不安全加载", "pickle.loads", "yaml.safe_load", "恶意 pickle 文件", "加载不可信数据", "pickle 加载数据", "不可信数据加载"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入。

1. `pickle.loads`、`marshal`、`shelve`、PyYAML 非 safe 的 `yaml.load`、`eval`/`exec` 解析外部数据等同执行对方代码，**严禁**处理不可信输入。
2. 外部数据交换使用 JSON 等纯数据格式，解析后按契约校验类型与范围（见 PY-VAL-001），不信任解析结果的结构。
3. 确需 pickle 时只允许本进程自产自销且存储可信的数据，并注明来源；跨信任边界传输须改纯数据格式或加签名校验后再解析。

---

## 设计理由

1. pickle 的 `__reduce__` 等机制在反序列化时即执行任意代码，事后校验来不及。
2. 纯数据格式把解析与执行分离，校验失败只是数据错误而非代码执行。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `parse_settings_pickle_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#parse_settings_pickle_unsafe -->
```python
def parse_settings_pickle_unsafe(raw: bytes) -> object:
    """Counterexample for PY-SEC-004: unpickling untrusted bytes runs code."""
    return pickle.loads(raw)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `parse_settings_json`）。

<!-- sync-code: examples/patterns/extended_rules.py#parse_settings_json -->
```python
def parse_settings_json(raw: bytes) -> dict[str, object]:
    """Parse external settings as pure data, then validate. Ref: PY-SEC-004."""
    data: object = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("settings must be a JSON object")
    return {str(k): v for k, v in data.items()}
```

---

## 适用边界与例外

1. 本机缓存、进程间自有队列等同信任域内数据可用 pickle，但须评估存储被篡改的后果并优先纯数据格式。
2. 签名（HMAC）校验通过的数据可按可信处理，但密钥管理与轮换须单独评审。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_004_json_parsing_rejects_code_payload` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — pickle (warning on untrusted data)](https://docs.python.org/3/library/pickle.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
