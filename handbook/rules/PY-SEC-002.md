# PY-SEC-002 SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本

## 规则元数据

```toml
id = "PY-SEC-002"
title_zh = "SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本"
title_en = "Use Parameterized SQL Queries; Never Interpolate External Input into SQL Text"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "Python 3.11–3.15 下一切拼 SQL 的地方：原生驱动、ORM 的 text()、动态条件与 IN 列表都算，纯静态 DDL 除外。"
applicability_en = "Any Python 3.11–3.15 code that builds SQL — raw drivers, ORM text(), dynamic conditions and IN lists; purely static DDL is exempt."
summary_en = "Bind every external value as a query parameter; table/column identifiers come from a fixed allowlist, never from input."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "ruff/mypy 看不出某个值到底来自外部输入还是代码常量，表名列名是不是白名单映射也要人盯着数据流核。",
]
not_covered_en = [
  "Ruff/mypy cannot tell whether a value came from external input or a code constant, nor whether identifiers come from an allowlist mapping.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "find_user_name"
description_zh = "find_user_name 把 user_id 用 ? 占位符绑进查询，输入里带引号也只当普通字符串比对。"
description_en = "find_user_name binds user_id through a ? placeholder, so quotes in the input are compared as plain text."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "sorted_users"
description_zh = "标识符只能从代码内白名单映射里选，外部输入选不了列名。"
description_en = "Sort by a whitelisted identifier; values stay bound."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "search_users"
description_zh = "动态条件只拼固定骨架，值仍然逐个绑定。"
description_en = "Dynamic condition: fixed skeleton, value still bound."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "find_user_name_unsafe"
description_zh = "find_user_name_unsafe 用 f-string 把 user_id 拼进 SQL，' OR '1'='1 这类输入能改掉语句语义。"
description_en = "find_user_name_unsafe interpolates user_id with an f-string, letting input like ' OR '1'='1 change the statement's meaning."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "sorted_users_unsafe"
description_zh = "把外部输入直接拼进 ORDER BY，标识符注入。"
description_en = "Counterexample for PY-SEC-002: external input becomes an identifier."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_002_parameterized_query_blocks_injection"
description_zh = "用注入字符串查不到人、正常 id 能查到 alice，并对照反例被同一载荷骗出 alice。"

[[sources]]
title = "Python Standard Library — sqlite3 (placeholders)"
url = "https://docs.python.org/3/library/sqlite3.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "sqlite3 文档的占位符一节：? 绑定把值和语句结构分开，是本条参数化写法的依据。"
[agent]
priority = 1
trigger_terms = ["第20章 安全编码及配置管理", "PY-SEC-002", "SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本", "SQL 注入", "参数化查询", "拼接 SQL", "sql injection", "parameterized query", "execute 拼接", "SQL 拼接", "拼 SQL 语句", "f-string 拼 SQL", "字符串拼查询", "占位符查询", "绑定参数查询"]
preflight_zh = ["先分清这条 SQL 里哪些是外部进来的值、哪些是表名列名排序方向这类标识符，后者只能查代码里的白名单映射。", "动态条件先列全：哪些 WHERE 片段会出现、IN 列表最长多少，骨架固定后每个值仍逐个绑定。"]
required_evidence_zh = ["在测试里拿 ' OR '1'='1 之类的注入串跑一遍查询，返回空或无匹配才算过，正常 id 还得查得到。", "贴出改完的 SQL 文本，肉眼能确认里面只有占位符和白名单标识符、没有外部值。"]
stop_conditions_zh = ["业务非要让用户自选表名或排序列、又给不出可枚举的白名单时停下，先请人定白名单范围再写代码。"]
human_decision_zh = ["排序字段、表名这类标识符开放到什么程度由负责人拍板，开放清单定了才好做映射。"]
```

---

## 规则正文

**【强制】** SQL 必须使用参数化查询，禁止把外部输入拼进 SQL 文本。

1. 所有来自请求、文件、环境或上游系统的**值**必须通过驱动的参数占位符绑定（如 sqlite3 的 `?`、psycopg 的 `%s`），禁止用 f-string、`%`、`+` 或 `format` 把值拼进 SQL 文本。
2. 表名、列名、排序方向等**标识符**不能参数化，必须来自代码内固定白名单映射，禁止直接使用外部输入作标识符。
3. 动态条件只允许拼接固定的 SQL 片段骨架（如 `WHERE a = ? AND b = ?` 的有无），每个值仍逐个绑定；`IN` 列表按元素个数生成等量占位符。

---

## 设计理由

1. 参数绑定让驱动把值与语句结构分离，输入中的引号、分号无法改变语句语义，从根源消除注入而非靠转义清单。
2. 白名单标识符把不可参数化的部分收敛到可枚举集合，评审时一眼可核。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `find_user_name_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#find_user_name_unsafe -->
```python
def find_user_name_unsafe(conn: sqlite3.Connection, user_id: str) -> str | None:
    """Counterexample for PY-SEC-002: interpolates input into SQL text."""
    sql = f"SELECT name FROM users WHERE id = '{user_id}'"
    row = conn.execute(sql).fetchone()
    return None if row is None else str(row[0])
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#sorted_users_unsafe -->
```python
def sorted_users_unsafe(conn: sqlite3.Connection, sort_key: str) -> list[str]:
    """Counterexample for PY-SEC-002: external input becomes an identifier."""
    rows = conn.execute(f"SELECT name FROM users ORDER BY {sort_key}").fetchall()
    return [str(r[0]) for r in rows]
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `find_user_name`）。

<!-- sync-code: examples/patterns/extended_rules.py#find_user_name -->
```python
def find_user_name(conn: sqlite3.Connection, user_id: str) -> str | None:
    """Look up a user by id with a bound parameter. Ref: PY-SEC-002."""
    row = conn.execute("SELECT name FROM users WHERE id = ?", (user_id,)).fetchone()
    return None if row is None else str(row[0])
```

<!-- sync-code: examples/patterns/extended_rules.py#sorted_users -->
```python
def sorted_users(conn: sqlite3.Connection, sort_key: str) -> list[str]:
    """Sort by a whitelisted identifier; values stay bound. Ref: PY-SEC-002.

    Column names cannot be bound parameters, so the external key only
    ever selects from a fixed mapping written in code.
    """
    columns = {"name": "name", "id": "id"}
    column = columns.get(sort_key)
    if column is None:
        raise ValueError(f"unknown sort key: {sort_key!r}")
    rows = conn.execute(f"SELECT name FROM users ORDER BY {column}").fetchall()
    return [str(r[0]) for r in rows]
```

<!-- sync-code: examples/patterns/extended_rules.py#search_users -->
```python
def search_users(conn: sqlite3.Connection, name: str | None) -> list[str]:
    """Dynamic condition: fixed skeleton, value still bound. Ref: PY-SEC-002."""
    if name is None:
        rows = conn.execute("SELECT name FROM users ORDER BY id").fetchall()
    else:
        rows = conn.execute(
            "SELECT name FROM users WHERE name = ? ORDER BY id", (name,)
        ).fetchall()
    return [str(r[0]) for r in rows]
```

---

## 适用边界与例外

1. 完全静态、无任何外部值的 DDL/迁移语句可直接执行，但仍应与参数化查询在代码形态上区分。
2. ORM 的 `text()`/原生 SQL 同样受本条约束；ORM 表达式构造的查询视为参数化。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。ruff/mypy 看不出某个值到底来自外部输入还是代码常量，表名列名是不是白名单映射也要人盯着数据流核。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_002_parameterized_query_blocks_injection`：用注入字符串查不到人、正常 id 能查到 alice，并对照反例被同一载荷骗出 alice。

---

## 权威来源

- [Python Standard Library — sqlite3 (placeholders)](https://docs.python.org/3/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
