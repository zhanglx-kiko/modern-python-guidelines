# PY-ARC-001 核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖

## 规则元数据

```toml
id = "PY-ARC-001"
title_zh = "核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖"
title_en = "Decouple Core Business Logic from CLI/Web Adapters and Infrastructure via Structured Return Values or `Protocol`"
level = "recommended"
level_zh = "推荐"
chapter_number = 17
chapter_zh = "第17章 项目结构与模块边界"
chapter_en = "Chapter 17 · Project Structure and Module Boundaries"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有兼具核心业务规则与 CLI / Web / 批处理入口的工程项目。"
applicability_en = "Applies across Python 3.11–3.15 to projects combining domain logic with CLI, Web API, or batch entry points."
summary_en = "Keep domain logic free of `print()`, `sys.exit()`, `argparse`, or Web framework types; return typed structured data and inject external dependencies via `Protocol` so the same core runs cleanly under CLI, HTTP, and unit tests."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查器无法衡量架构分层边界是否合理或核心模块是否被耦合到框架细节中。",
]
not_covered_en = [
  "Static tools cannot evaluate whether domain boundaries stay cleanly decoupled from CLI/Web adapters.",
]

[[examples.compliant]]
path = "examples/replenishment/importer.py"
symbol = "import_replenishment_lines"
description_zh = "核心业务函数接收抽象行流并返回含可变列表的结构化 `ImportReport`，内部零 `print()`、零 `sys.exit()`、零 CLI 参数耦合。"
description_en = "Pure domain importer consumes an iterable of lines and returns a typed `ImportReport` with zero `print`/`sys.exit` coupling."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "monolithic_import_prints_directly"
description_zh = "对照反例：把解析校验与面向终端的文本拼接混在一起，导致上层 API 或统计调用方不得不反向解析文本行。"
description_en = "Couples domain parsing directly to terminal-formatted output lines, obstructing reuse by APIs or structured callers."

[[tests]]
path = "tests/test_stage3_security_web_data_ai.py"
symbol = "test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts"
description_zh = "对比验证结构化 `ImportReport` 返回值与耦合文本拼接实现的调用差异。"

[[sources]]
title = "Python Packaging User Guide — src layout vs flat layout"
url = "https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "官方说明项目布局应匹配分发形态与可测试性目标，而非机械套用单一模板。"

[[sources]]
title = "Lingxiao Edition Engineering Decision — Library Core & Thin CLI/Web Adapter Separation"
ref = "examples/replenishment/__main__.py"
kind = "lingxiao-decision"
verified_date = "2026-12-16"
note_zh = "凌霄版推荐架构：业务核与薄入口分层，不引入无意义的 Java 式空壳接口与深层目录。"
[agent]
priority = 2
trigger_terms = ["第17章 项目结构与模块边界", "PY-ARC-001", "核心业务逻辑应与 CLI/Web 适配层及具体基础设施解耦，通过结构化返回值或 `Protocol` 保持单向依赖", "架构分层", "核心业务逻辑", "CLI 适配层", "Web 适配层", "依赖方向", "Protocol", "领域服务", "业务和框架解耦", "核心别依赖框架", "不要反向依赖", "业务逻辑绑死框架", "hexagonal architecture", "ports and adapters", "domain logic decoupled"]
preflight_zh = ["画出适配层、核心逻辑和基础设施的依赖方向。", "确认核心函数输入、结构化结果和外部副作用的所有权。"]
required_evidence_zh = ["从 CLI、Web 或测试入口调用核心逻辑并核对结构化结果。", "提供导入依赖检查和适配层、核心层行为回归结果。"]
stop_conditions_zh = ["公共调用方或边界职责不清时停止大范围抽象重构。", "需要改变对外接口或跨层副作用时先请求契约决策。"]
human_decision_zh = ["需要改变公共 API、模块归属或长期兼容承诺时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 核心业务校验与计算逻辑应与命令行解析（`argparse` / `sys.exit` / `stdout`）、Web 请求/响应对象及具体数据库或 HTTP 驱动解耦：核心函数接收强类型参数或抽象协议（`Protocol`）并返回结构化领域结果，由外层薄适配层负责参数解析、序列化输出与退出码/状态码映射。

---

## 设计理由

1. **同一业务核同时服务多入口与高速单元测试**：本仓库的补货单样板中，`examples/replenishment/importer.py` 既支撑 CLI（`__main__.py`），也被离线 AI 校验样板（`examples/patterns/data_and_ai.py`）和纯内存单元测试直接复用。
2. **避免过度设计**：小型工具只需“核心业务模块 + 薄入口模块”两层，不必为了形式照搬 Java 的四层目录与单一实现接口后缀。

---

## 违规反例

对照反例：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `monolithic_import_prints_directly`）。将解析逻辑与输出格式硬编码耦合。

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#monolithic_import_prints_directly -->
```python
def monolithic_import_prints_directly(lines: Iterable[str]) -> list[str]:
    """Counterexample for PY-ARC-001: couples parsing directly to formatted text output."""
    output_lines: list[str] = []
    for idx, raw in enumerate(lines, start=1):
        outcome = parse_replenishment_line(idx, raw)
        if isinstance(outcome, ReplenishmentRecord):
            output_lines.append(f"OK {outcome.sku} {outcome.units}")
        elif isinstance(outcome, ImportErrorRecord):
            output_lines.append(f"ERR {outcome.line_number} {outcome.code.value}")
    return output_lines
```

---

## 合规正例

源码位置：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py)（函数 `import_replenishment_lines`，外层薄 CLI 见 [`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)）。

<!-- sync-code: examples/replenishment/importer.py#import_replenishment_lines -->
```python
def import_replenishment_lines(
    lines: Iterable[str],
    source: str = "<memory>",
) -> ImportReport:
    """Import replenishment records line by line into an aggregated ``ImportReport``.

    Reads input lazily one line at a time, while accumulating all accepted
    ``records`` and rejected ``errors`` in memory (O(N) report size) to satisfy
    the CLI full-summary JSON output contract. For unbounded datasets requiring
    bounded memory, stream and emit records/errors incrementally per batch.
    """
    records: list[ReplenishmentRecord] = []
    errors: list[ImportErrorRecord] = []

    for line_number, raw_line in enumerate(lines, start=1):
        outcome = parse_replenishment_line(line_number, raw_line)
        if outcome is None:
            continue
        if isinstance(outcome, ReplenishmentRecord):
            records.append(outcome)
        else:
            errors.append(outcome)

    return ImportReport(source=source, records=records, errors=errors)
```

---

## 适用边界与例外

1. **一次性短小运维脚本**：几十行仅供本地一次运行且无复用预期的临时脚本，不必强行拆分多个模块。

---

## 检查工具与覆盖边界

- **工具映射**：`coverage = "manual"`，`requires_human_review = true`。

---

## 对应自动化测试

- [`tests/test_stage3_security_web_data_ai.py`](../../tests/test_stage3_security_web_data_ai.py)（`test_py_arc_001_pkg_001_tst_001_agt_001_engineering_contracts`）及 [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py)。

---

## 权威来源

- [Python Packaging User Guide — src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)（`tool-docs`，核验日期：`2026-12-16`）
- 凌霄版业务核心与薄入口解耦实践：[`examples/replenishment/__main__.py`](../../examples/replenishment/__main__.py)（`lingxiao-decision`，核验日期：`2026-12-16`）
