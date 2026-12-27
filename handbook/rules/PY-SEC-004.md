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
applicability_zh = "处理外部字节流的地方：请求体、上传文件、消息队列、缓存里读回来的数据，凡是来源不可信的反序列化都归这条管。"
applicability_en = "Any deserialization of untrusted bytes — request bodies, uploads, queue messages, cache read-backs."
summary_en = "Treat pickle/eval-style loaders as code execution; parse external data with JSON or safe loaders plus schema validation."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能搜到 pickle.loads 字样，但判断不了这份字节到底可不可信、签名校验是不是真在解析之前做。",
]
not_covered_en = [
  "Tools can grep for pickle.loads but cannot judge whether the bytes are trusted or signature checks truly run before parsing.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "parse_settings_json"
description_zh = "parse_settings_json 严格解析 JSON：拒 NaN/Infinity、重复键和溢出成无穷的数，结果只是纯数据、执行不了代码。"
description_en = "parse_settings_json parses strict JSON, rejecting NaN/Infinity, duplicate keys and overflow floats; external data stays data and cannot run code."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "validate_settings_fields"
description_zh = "解析完还要按契约校验字段类型与范围，不信任解析结果。"
description_en = "Check parsed settings against the contract."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "parse_settings_pickle_unsafe"
description_zh = "parse_settings_pickle_unsafe 直接 pickle.loads 外部字节，构造好的 __reduce__ 在解析当下就执行任意代码。"
description_en = "parse_settings_pickle_unsafe feeds external bytes to pickle.loads, where a crafted __reduce__ runs code during parsing."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "settings_fields_unchecked_unsafe"
description_zh = "解析完直接信，端口是字符串也放行。"
description_en = "Counterexample for PY-SEC-004: parsed JSON trusted as-is."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_004_json_parsing_rejects_code_payload"
description_zh = "正常 JSON 能解析成 dict，NaN、重复键等严格性用例被拒；同一份恶意 pickle 载荷喂正例入口只报错不执行，喂反例则确实触发副作用。"

[[sources]]
title = "Python Standard Library — pickle (warning on untrusted data)"
url = "https://docs.python.org/3/library/pickle.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "pickle 文档开头的警告写得很直白：不要反序列化不可信数据，本条就是把这句落成禁令。"
[agent]
priority = 1
trigger_terms = ["第20章 安全编码及配置管理", "PY-SEC-004", "禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入", "反序列化", "pickle 安全", "yaml.load", "unsafe deserialization", "不安全加载", "pickle.loads", "yaml.safe_load", "恶意 pickle 文件", "加载不可信数据", "pickle 加载数据", "不可信数据加载"]
preflight_zh = ["先追这份字节的来源：谁写的、经过哪些存储和传输、中间有没有可能被换掉，答不上来就按不可信处理。", "确认替代格式够不够用：JSON 装不下的类型（datetime、Decimal）先定好编码约定，别解析到一半再想。"]
required_evidence_zh = ["代码里搜不到对外部数据的 pickle/marshal/非 safe yaml.load，入口处是纯数据格式加结构校验。", "拿一份构造过的恶意载荷在测试里试入口，得到的是解析或校验错误，而不是载荷被执行。"]
stop_conditions_zh = ["存量数据只有 pickle 格式、又说不清当初是谁写的时停下，先定迁移或签名方案，别直接 loads 读生产数据。"]
human_decision_zh = ["同信任域内是否允许继续用 pickle、HMAC 密钥谁管怎么轮换，由负责人定。"]
```

---

## 规则正文

**【强制】** 禁止反序列化不可信数据：pickle 与不安全 YAML 加载不得处理外部输入。

1. `pickle.loads`、`marshal`、`shelve`、PyYAML 非 safe 的 `yaml.load`、`eval`/`exec` 解析外部数据等同执行对方代码，**严禁**处理不可信输入。
2. 外部数据交换使用 JSON 等纯数据格式，解析要严格：`NaN`/`Infinity` 这类非标准常量、重复键、溢出成无穷的数字都拒绝（Python 的 `json` 默认会放行）；解析后还要按契约校验各字段类型与范围（见 PY-VAL-001），不信任解析结果的结构。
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#settings_fields_unchecked_unsafe -->
```python
def settings_fields_unchecked_unsafe(data: dict[str, object]) -> dict[str, object]:
    """Counterexample for PY-SEC-004: parsed JSON trusted as-is."""
    return data
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `parse_settings_json`）。

<!-- sync-code: examples/patterns/extended_rules.py#parse_settings_json -->
```python
def parse_settings_json(raw: bytes) -> dict[str, object]:
    """Parse external settings as strict JSON pure data. Ref: PY-SEC-004.

    Rejects the non-standard constants NaN/Infinity/-Infinity, duplicate
    object keys at any depth, and floats that overflow to infinity. The
    result is only guaranteed to be plain JSON data; checking each field
    against the settings contract is still the caller's job.
    """

    def reject_constant(name: str) -> object:
        raise ValueError(f"non-standard JSON constant: {name}")

    def finite_float(text: str) -> float:
        value = float(text)
        if not math.isfinite(value):
            raise ValueError(f"non-finite JSON number: {text}")
        return value

    def no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        obj: dict[str, object] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key!r}")
            obj[key] = value
        return obj

    data: object = json.loads(
        raw,
        parse_constant=reject_constant,
        parse_float=finite_float,
        object_pairs_hook=no_duplicate_keys,
    )
    if not isinstance(data, dict):
        raise ValueError("settings must be a JSON object")
    for value in data.values():
        if not isinstance(value, (str, int, float, bool, list, dict, type(None))):
            raise ValueError("settings values must be plain JSON data")
    return data
```

<!-- sync-code: examples/patterns/extended_rules.py#validate_settings_fields -->
```python
def validate_settings_fields(data: dict[str, object]) -> dict[str, object]:
    """Check parsed settings against the contract. Ref: PY-SEC-004.

    Parsing as strict JSON is only half the job; field types and ranges
    are checked before anything trusts the values.
    """
    port = data.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be an int in 1..65535")
    debug = data.get("debug", False)
    if not isinstance(debug, bool):
        raise ValueError("debug must be a bool")
    return {"port": port, "debug": debug}
```

---

## 适用边界与例外

1. 本机缓存、进程间自有队列等同信任域内数据可用 pickle，但须评估存储被篡改的后果并优先纯数据格式。
2. 签名（HMAC）校验通过的数据可按可信处理，但密钥管理与轮换须单独评审。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能搜到 pickle.loads 字样，但判断不了这份字节到底可不可信、签名校验是不是真在解析之前做。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_004_json_parsing_rejects_code_payload`：正常 JSON 能解析成 dict，NaN、重复键等严格性用例被拒；同一份恶意 pickle 载荷喂正例入口只报错不执行，喂反例则确实触发副作用。

---

## 权威来源

- [Python Standard Library — pickle (warning on untrusted data)](https://docs.python.org/3/library/pickle.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
