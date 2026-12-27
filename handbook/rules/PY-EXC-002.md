# PY-EXC-002 禁止裸 `except:` 与静默吞掉业务异常或系统控制信号

## 规则元数据

```toml
id = "PY-EXC-002"
title_zh = "禁止裸 `except:` 与静默吞掉业务异常或系统控制信号"
title_en = "Forbid Bare `except:` Clauses and Silent Suppression of Business Errors or Control Signals"
level = "mandatory"
level_zh = "强制"
chapter_number = 9
chapter_zh = "第9章 异常处理与错误模型"
chapter_en = "Chapter 9 · Exception Handling and Error Models"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有业务异常处理、边界兜底与资源清理代码。"
applicability_en = "Applies across Python 3.11–3.15 to all exception handling, top-level boundaries, and cleanup code."
summary_en = "Never write bare `except:` (caught by Ruff `E722`, already active via `E7`) or swallow `BaseException` control signals (`KeyboardInterrupt`, `SystemExit`, `asyncio.CancelledError`); catch only expected narrow exception types, or re-raise unchanged after cleanup."
verified_date = "2026-12-16"

[automation]
coverage = "partial"
requires_human_review = true
not_covered_zh = [
  "Ruff `E722`（通过根配置既有 `E7` 规则组生效）仅拦截语法上的裸 `except:`，无法拦截显式写成 `except BaseException: return 0` 或过度宽泛的 `except Exception: return None` 静默吞错。",
  "区分“清理/回滚后原样 `raise` 的合法 `except BaseException:`”与“吞掉控制信号的违规写法”，仍依赖行为测试与人工评审。",
]
not_covered_en = [
  "Ruff `E722` (already active via `E7` in root `pyproject.toml`) catches syntax-level bare `except:` only, not explicit `except BaseException: return 0` or overly broad `except Exception: return None`.",
  "Distinguishing legitimate cleanup-and-reraise `except BaseException:` blocks from signal-swallowing bugs requires behavioral tests and code review.",
]

[[automation.tools]]
tool = "ruff"
codes = ["E722"]
config_status = "configured"
diagnostic_fixture = "fixtures/violations/bare_except.py"
diagnostic_symbol = "parse_boxes_bare_except_violation"
diagnostic_location = "bare_except"
expected_count = 1
scope_note_zh = "Ruff `E722`（`bare-except`）已由根仓库既有 `pyproject.toml` 中的 `E7` 规则组启用（非新增配置），可精确拦截语法上的裸 `except:`，不覆盖显式 `except BaseException:` 吞错。"
scope_note_en = "Ruff `E722` (`bare-except`) is already active via the existing `E7` group in root `pyproject.toml` and catches bare `except:` syntax, but does not catch explicit `except BaseException:` swallowing."

[[examples.compliant]]
path = "examples/patterns/resources_and_io.py"
symbol = "parse_box_count_safe_errors"
description_zh = "仅捕获预期内的 `ValueError`，不捕获也不吞掉 `BaseException` 控制信号及其他未预期异常。"
description_en = "Catches only expected `ValueError` while allowing control signals and unexpected errors to propagate."

[[examples.violations]]
path = "fixtures/violations/bare_except.py"
symbol = "parse_boxes_bare_except_violation"
description_zh = "使用裸 `except:` 捕获包括 `KeyboardInterrupt`/`SystemExit` 在内的全部异常，触发 Ruff `E722`。"
description_en = "Uses bare `except:` catching `BaseException`, caught statically by Ruff `E722`."

[[examples.violations]]
path = "fixtures/counterexamples/stage3_patterns.py"
symbol = "parse_boxes_swallowing_all_exceptions"
description_zh = "显式写 `except BaseException: return 0` 绕过 `E722`，在运行期静默吞掉 `KeyboardInterrupt`。"
description_en = "Explicitly writes `except BaseException: return 0`, bypassing `E722` and silently swallowing `KeyboardInterrupt`."

[[tests]]
path = "tests/test_stage3_resources_time_money.py"
symbol = "test_py_exc_002_narrow_except_propagates_control_signals"
description_zh = "验证窄范围 `except ValueError:` 正常处理非法文本，对比 `except BaseException:` 静默吞掉 `KeyboardInterrupt` 的缺陷。"

[[sources]]
title = "PEP 8 — Programming Recommendations (Bare except)"
url = "https://peps.python.org/pep-0008/#programming-recommendations"
kind = "pep"
verified_date = "2026-12-16"
note_zh = "PEP 8 明确建议捕获具体异常并避免裸 `except:` 掩盖 `SystemExit` 与 `KeyboardInterrupt`。"

[[sources]]
title = "Python 3.15 Standard Library — Built-in Exceptions Hierarchy"
url = "https://docs.python.org/3.15/builtins/exceptions.html#exception-hierarchy"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "`KeyboardInterrupt`、`SystemExit` 与 `asyncio.CancelledError` 均直接继承自 `BaseException` 而非 `Exception`。"

[[sources]]
title = "Ruff Rule E722 — bare-except"
url = "https://docs.astral.sh/ruff/rules/bare-except/"
kind = "tool-docs"
verified_date = "2026-12-16"
note_zh = "核实 Ruff 0.17.7 中 `E722` 已通过根配置 `E7` 启用及精确诊断位置。"
[agent]
priority = 1
trigger_terms = ["第9章 异常处理与错误模型", "PY-EXC-002", "禁止裸 `except:` 与静默吞掉业务异常或系统控制信号", "裸 except", "吞掉异常", "KeyboardInterrupt", "SystemExit", "CancelledError", "异常传播", "except: pass", "报错被吞了", "出错一声不吭", "bare except", "异常被吃掉", "静默失败", "except Exception pass"]
preflight_zh = ["列出可恢复业务异常与必须传播的系统控制信号。", "设计正常错误、取消、中断和未知异常的分流。"]
required_evidence_zh = ["运行隔离验证，分别注入业务异常、KeyboardInterrupt、SystemExit、CancelledError 和未知异常。", "核对资源清理、日志和上层可见结果没有被静默吞掉。"]
stop_conditions_zh = ["异常归属、控制信号或清理责任不清时停止。", "存在裸 except 或无证据的 pass 时不得宣称错误隔离。"]
human_decision_zh = ["需要吞掉控制信号、改变重试或改变进程退出语义时由负责人裁决。"]
```

---

## 规则正文

**【强制】** **严禁**编写裸 `except:` 子句，也**严禁**以 `except BaseException:` 或无边界 `except Exception: pass` 静默吞掉业务异常或系统控制信号（`KeyboardInterrupt`、`SystemExit`、`asyncio.CancelledError`）。异常处理必须尽量缩小 `try` 范围并只捕获预期可恢复的具体异常类型。

---

## 设计理由

1. **避免拦截系统退出与取消信号**：裸 `except:` 等价于 `except BaseException:`，会把用户中断（`Ctrl+C`）、进程退出请求与异步取消信号一并截断，导致程序无法优雅停机或超时语义失真。
2. **避免掩盖真实逻辑缺陷**：无条件返回默认值的宽泛捕获会把 `AttributeError`、`TypeError`、`KeyError` 等代码 Bug 静默伪装成正常结果。

---

## 违规反例

静态违规夹具：[`fixtures/violations/bare_except.py`](../../fixtures/violations/bare_except.py)（函数 `parse_boxes_bare_except_violation`），触发根配置既有 `E7` 组中的 Ruff `E722`：

<!-- sync-code: fixtures/violations/bare_except.py#parse_boxes_bare_except_violation -->
```python
def parse_boxes_bare_except_violation(raw: str) -> int:
    """Intentional violation of PY-EXC-002: bare ``except:`` catches BaseException."""
    try:
        return int(raw)
    except:
        return 0
```

运行期反例：[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py)（函数 `parse_boxes_swallowing_all_exceptions`），绕过 `E722` 却在运行期吞掉 `KeyboardInterrupt`：

<!-- sync-code: fixtures/counterexamples/stage3_patterns.py#parse_boxes_swallowing_all_exceptions -->
```python
def parse_boxes_swallowing_all_exceptions(raw: str) -> int:
    """Counterexample for PY-EXC-002: broad ``except BaseException`` suppresses signals."""
    try:
        if raw == "INTERRUPT":
            raise KeyboardInterrupt("simulated Ctrl-C")
        return int(raw)
    except BaseException:
        return 0
```

---

## 合规正例

源码位置：[`examples/patterns/resources_and_io.py`](../../examples/patterns/resources_and_io.py)（函数 `parse_box_count_safe_errors`）。仅捕获精确的 `ValueError`，其余异常与控制信号自然向上传播。

<!-- sync-code: examples/patterns/resources_and_io.py#parse_box_count_safe_errors -->
```python
def parse_box_count_safe_errors(raw: str) -> int | None:
    """Parse an integer string while narrowing ``except`` strictly to ``ValueError``.

    Ref: PY-EXC-002. Never uses a bare ``except:`` or ``except BaseException:``,
    so system control signals (``KeyboardInterrupt``, ``SystemExit``,
    ``asyncio.CancelledError``) and unexpected bugs propagate untouched.
    """
    try:
        parsed = int(raw.strip())
    except ValueError:
        return None
    return parsed if parsed >= 1 else None
```

---

## 适用边界与例外

1. **资源清理与事务回滚后原样重抛（合法 `except BaseException:`）**：当需要在**所有**异常路径（包括 `KeyboardInterrupt` 或取消）下执行数据库 `ROLLBACK`、删除半写入临时文件或关闭刚打开的连接句柄时，允许使用 `except BaseException:` 执行清理并在末尾无条件执行裸 `raise` 原样重抛（例如 [`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py) 与 [`examples/patterns/resources_and_io.py`](../../examples/patterns/resources_and_io.py) 中的 `write_text_atomic_utf8`）。
2. **CLI 最外层退出码边界**：CLI 入口可专门捕获 `argparse` 触发的 `SystemExit` 转换为约定整数退出码，或捕获 `Exception` 写 `stderr` 并返回非零码，但绝不应静默吞错返回 `0`。

---

## 检查工具与覆盖边界

- **局部自动覆盖（`partial`）**：Ruff `E722`（通过根配置既有 `E7` 组启用，非本轮新增配置）已接入 `tools.check_diagnostics` 精确 AST 跨度验收，可靠拦截裸 `except:`。
- **无法覆盖的盲区**：显式 `except BaseException: return ...` 与宽泛 `except Exception: pass` 吞错必须依靠行为测试与评审识别。

---

## 对应自动化测试

- [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)（`test_py_exc_002_narrow_except_propagates_control_signals`）及 `tools.check_diagnostics` 对 `fixtures/violations/bare_except.py` 的 `E722` 精确跨度验证。

---

## 权威来源

- [PEP 8 — Programming Recommendations](https://peps.python.org/pep-0008/#programming-recommendations)（`pep`，Active，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — Exception Hierarchy](https://docs.python.org/3.15/builtins/exceptions.html#exception-hierarchy)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Ruff Rule E722](https://docs.astral.sh/ruff/rules/bare-except/)（`tool-docs`，核验日期：`2026-12-16`）
