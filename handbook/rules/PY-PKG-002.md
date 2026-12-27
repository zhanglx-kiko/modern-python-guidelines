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
applicability_zh = "给项目加第三方依赖、或把重型小众功能做成可选依赖时；密码学、时区数据、HTTP 这类成熟库直接用不算违规。"
applicability_en = "Adding third-party dependencies or making heavy niche features optional; mature libraries for crypto, tz data, and HTTP are exempt."
summary_en = "Each dependency is supply-chain and upgrade cost; gate heavy/optional features behind extras with clear errors."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具列得出依赖树，但标准库够不够用、这个包的维护与漏洞响应靠不靠谱，要人评估。",
]
not_covered_en = [
  "Tools can list the dependency tree, but whether the stdlib suffices and a package is well maintained needs human judgment.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "optional_feature_hint"
description_zh = "optional_feature_hint 在可选依赖缺失时给出能照着做的安装提示，而不是甩一个裸 ImportError。"
description_en = "optional_feature_hint gives an actionable install hint when an optional dependency is missing instead of a bare ImportError."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "load_optional_feature"
description_zh = "可选依赖缺失时给安装提示，核心功能不受拖累。"
description_en = "Import an optional dependency or explain how to get it."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "parse_config_with_stdlib"
description_zh = "标准库够用就不引第三方。"
description_en = "Standard library first: JSON needs no third-party parser."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "optional_feature_hint_unsafe"
description_zh = "optional_feature_hint_unsafe 只回一个 error，用户根本不知道缺什么、装什么。"
description_en = "optional_feature_hint_unsafe returns just 'error' — users learn neither what is missing nor what to install."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "import_optional_unsafe"
description_zh = "裸导入，缺包时只有一句看不懂的报错。"
description_en = "Counterexample for PY-PKG-002: bare import, cryptic failure."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_pkg_002_optional_dependency_hint"
description_zh = "可选依赖缺失时报错带 extras 安装命令、核心功能照常工作，标准库够用就不引第三方；反例裸导入只剩看不懂的报错。"

[[sources]]
title = "Python Packaging User Guide — dependency specifiers"
url = "https://packaging.python.org/en/latest/specifications/dependency-specifiers/"
kind = "tool-docs"
verified_date = "2026-12-27"
note_zh = "Python Packaging 指南的依赖声明与 extras：可选功能做可选依赖的机制出处。"
[agent]
priority = 3
trigger_terms = ["第18章 环境、包管理与构建发布", "PY-PKG-002", "依赖应最小化：能用标准库不引第三方，可选功能做可选依赖", "依赖最小化", "可选依赖", "extras", "第三方库选型", "标准库能不能做", "引入第三方库", "少装一个包", "依赖太重", "optional dependency", "新增一个依赖"]
preflight_zh = ["先确认标准库确实不够：缺的是功能还是只是少写几行，少写几行不值得拖进一棵依赖树。", "这个依赖谁维护、多久没更新、许可证合不合规、拖进来多少传递依赖，先看一遍再引入。"]
required_evidence_zh = ["没装可选依赖时核心功能照常运行，缺失提示写清装哪个 extra。", "依赖清单里每个包都能说清用途，不再用的已经清掉。"]
stop_conditions_zh = ["引入的包会成为核心路径的硬依赖、且维护状态可疑时停下，先评估替代或自研成本。"]
human_decision_zh = ["哪些功能做 extras、内部平台统一栈放宽到什么程度，由负责人定。"]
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

<!-- sync-code: fixtures/counterexamples/extended_rules.py#import_optional_unsafe -->
```python
def import_optional_unsafe(module_name: str) -> object:
    """Counterexample for PY-PKG-002: bare import, cryptic failure."""
    import importlib

    return importlib.import_module(module_name)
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

<!-- sync-code: examples/patterns/extended_rules.py#load_optional_feature -->
```python
def load_optional_feature(module_name: str, extra: str) -> ModuleType:
    """Import an optional dependency or explain how to get it.

    Ref: PY-PKG-002. The core package keeps working without the extra;
    only the feature that needs it fails, and it fails with the
    install command instead of a bare ``ModuleNotFoundError``.
    """
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            f"this feature needs the {extra!r} extra: "
            f"install it with `pip install 'app[{extra}]'`"
        ) from exc
```

<!-- sync-code: examples/patterns/extended_rules.py#parse_config_with_stdlib -->
```python
def parse_config_with_stdlib(raw: str) -> dict[str, object]:
    """Standard library first: JSON needs no third-party parser.

    Ref: PY-PKG-002.
    """
    data: object = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    return data
```

---

## 适用边界与例外

1. 成熟库明显优于自研（密码学、日期时区数据、HTTP）时直接用，不为最小化而造轮子。
2. 内部平台统一栈可放宽，但仍登记用途。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具列得出依赖树，但标准库够不够用、这个包的维护与漏洞响应靠不靠谱，要人评估。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_pkg_002_optional_dependency_hint`：可选依赖缺失时报错带 extras 安装命令、核心功能照常工作，标准库够用就不引第三方；反例裸导入只剩看不懂的报错。

---

## 权威来源

- [Python Packaging User Guide — dependency specifiers](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)（`tool-docs`，核验日期：`2026-12-27`）
