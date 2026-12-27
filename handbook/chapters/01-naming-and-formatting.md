# 第1章 命名、布局与格式

> **本章关联正式规则**：[PY-NAM-001 公共接口命名须携带清晰语义与关键量纲且避免歧义布尔表达](../rules/PY-NAM-001.md)（【推荐】，已配套可执行正反例与自动化行为测试；基础版式与导入排序已通过根 `pyproject.toml` 启用 Ruff `E4`/`E7`/`E9`/`F`/`I` 与 Ruff Formatter 门禁）。

## 1. 本章解决什么工程问题

命名与版式不是审美偏好，而是团队沟通成本、代码审查效率与 API 长期演进成本的直接来源。在缺乏统一约定的 Python 代码库中，常见问题集中在四类：

1. **命名含糊导致契约误读**：把超时写成 `timeout=30` 却不标单位，调用方无法判断是秒还是毫秒；把布尔标志写成 `flag` 或双重否定 `not_disabled`，审查者必须跳转实现才能理解条件反转。
2. **公私边界不清引发脆弱耦合**：调用方直接依赖模块内部辅助函数或属性，后续重构不得不为内部实现承担兼容性包袱。
3. **风格争论消耗评审精力**：团队在单双引号、尾随逗号、多行参数换行上反复争执，却忽略了真正的业务状态与并发缺陷。
4. **把格式化器当成设计工具**：依赖工具机械折行，放任超长表达式和无意义缩写留在核心业务逻辑中。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的通用应用、服务端 API、命令行工具、数据处理脚本与对外公共库。
- **区分标准来源**：
  - 命名与基础可读性约定源自 [PEP 8](https://peps.python.org/pep-0008/)（Python 官方建议，非语法强制）；
  - 88 列宽、双引号与由 Ruff Formatter 统一裁决机械版式属于**凌霄版工程决策**（`lingxiao-decision`），参考了 Ruff Formatter / Black 社区主流实践；
  - 存量项目增量改造时，遵守 [凡例第 8 节：存量工程渐进接入](../conventions.md#8-存量工程渐进接入)，不在业务 PR 中对无关存量文件做全量重排。

---

## 3. 核心工程决策

### 3.1 模块、包、类、函数、变量与常量命名

按 [PEP 8 命名约定](https://peps.python.org/pep-0008/#naming-conventions) 建立一致的视觉词法分层：

| 代码元素 | 命名风格 | 工程示例 | 避免写法 |
| --- | --- | --- | --- |
| 包与模块 | 全小写简短单词，必要时用下划线（`snake_case`）；包名尽量不带下划线 | `replenishment`, `order_parser.py` | `OrderParser.py`, `my-pkg` |
| 类与异常 | `CapWords`（大驼峰）；异常以 `Error` 结尾（除非属于非错误控制信号） | `ReplenishmentRecord`, `ReplenishmentParseError` | `replenishment_record`, `BadInputExc` |
| 函数、方法与局部变量 | `snake_case`；函数名以动词或动词短语体现行为或查询语义 | `validate_boxes`, `calculate_units` | `calcUnits`, `doData` |
| 模块级常量 | `UPPER_SNAKE_CASE`，配合 `typing.Final` 表达不可重绑定意图 | `UNITS_PER_BOX: Final[int] = 2` | `unitsPerBox = 2` |
| 类型变量（TypeVar / PEP 695） | 短大驼峰，带语义后缀（如 `T_co` 或具体领域词 `RecordT`） | `RecordT = TypeVar("RecordT")` | `t`, `x` |

**决策原则**：避免把 Java 的分层后缀机械照搬进 Python（例如为每个普通数据结构硬造 `OrderServiceImpl`、`OrderManagerHelper`、`IOrderRepository`）。Python 模块本身就是命名空间，优先用清晰模块路径加领域名词表达职责（如 `examples/replenishment/importer.py` 中的 `ImportReport`、`parse_replenishment_line`）。

### 3.2 公共 API 与内部实现的命名边界

Python 没有编译期 `private` 关键字，封装边界主要通过命名约定与导出清单共同表达：

1. **单前导下划线 `_name`**：表示模块或类内部实现细节。`from module import *` 默认不导入单前导下划线名称，IDE 与代码审查也将其视为不稳定内部成员。对外公共库若调整 `_helper`，不视为破坏公共 API；反之，外部调用方不应直接导入其他模块的单下划线符号。
2. **双前导下划线 `__name`（名称改写 Name Mangling）**：仅用于**预期被子类继承且需要避免子类属性名冲突**的类成员（Python 语言参考规定，类体内以至少两个下划线开头且至多一个下划线结尾的标识符会被改写为 `_ClassName__name`）。不要把 `__attr` 当成通用的“更强私有修饰符”——它反而会让调试、测试与反射访问变复杂；绝大多数内部状态使用单下划线 `_attr` 即可。
3. **双下划线包裹 `__dunder__`**：专用于 Python 语言数据模型协议（如 `__init__`、`__repr__`、`__enter__`、`__aiter__`）。**禁止**在业务代码中发明自定义的双下划线魔法方法名，以免与未来 Python 版本新增协议发生冲突。
4. **独立单下划线 `_` 与单后缀下划线 `name_`**：`_` 表示明确丢弃的值（如解包占位 `sku, _ = pair`）；仅当名称与 Python 保留字或高频内置名冲突时使用单后缀下划线（如 `type_`、`class_`），切勿随意拼错单词（如写成 `klass` 或 `typ`）。

### 3.3 缩写、布尔变量、单位与语义明确性

1. **单位显式入名**：涉及时长、容量、金额最小单位、比例或批大小的标识符，若类型系统无法独立表达量纲，建议把单位放进名称中，例如 `timeout_seconds`、`retry_delay_ms`、`max_payload_bytes`、`amount_cents`、`discount_bps`。
2. **布尔值使用正向陈述**：布尔变量和返回布尔值的查询函数采用 `is_`、`has_`、`can_`、`should_`、`allow_` 等正向谓词（如 `is_active`、`has_pending_items`、`requires_human_review`）。Python 的 `dataclass` 与 JSON 序列化不像 Java Bean 那样对 `is` 前缀产生访问器冲突，使用 `is_valid` 往往比裸名词 `valid` 更清晰；但应避免 `is_not_disabled`、`disable_skip_check` 这类双重否定。
3. **谨慎使用缩写**：仅使用行业普遍共识缩写（`sku`、`http`、`url`、`json`、`utf8`、`id`、`db`），并在同一项目内保持大小写一致（在 `CapWords` 中推荐 `HttpClient` / `JsonPayload` 或全项目统一的 `HTTPClient`，不要在同一模块混写 `HttpClient` 与 `HTTPResponse`）。严禁自造拼音缩写或晦涩首字母缩写（如 `bh_cnt`、`chk_flg`）。
4. **集合变量体现业务与映射关系**：使用复数名词表达集合（`valid_records`、`failed_lines`），使用 `value_by_key` 表达字典映射（如 `units_by_sku`、`error_by_line`），避免 `data`、`info`、`res`、`list1`、`map2`。

### 3.4 换行、缩进、空格与 Ruff Formatter 职责边界

- **基础机械格式全部交由 Ruff Formatter 裁决**：本仓库在 `pyproject.toml` 锁定 `line-length = 88`、`quote-style = "double"`、`indent-style = "space"`（4 空格）、`line-ending = "lf"`。禁止使用 Tab 缩进，禁止在代码中手写奇特对齐空格去对抗格式化器。
- **PEP 8 与项目格式化决策的区别**：PEP 8 提出 79 字符传统行宽建议，同时也明确说明团队在达成共识后可将代码行宽放宽至 99 等值；本手册采用 88 列宽（Ruff Formatter / Black 默认值）作为**凌霄版工程决策**，在并排 Diff 对比与现代宽屏可读性之间取得平衡。
- **格式化器不能代替人工判断**：格式化器只能把超长嵌套表达式机械拆成多行，无法判断这段表达式是否应该拆分为具名中间变量或独立辅助函数。当一条语句折行后仍然超过 4–5 行、嵌套三层以上条件或推导式时，应当通过提取具名变量或提前返回改善语义结构，而不是任由自动折行掩盖复杂度。
- **合理利用尾随逗号**：在多行函数参数、列表、字典或导入括号内保留尾随逗号，可让 Ruff Formatter 稳定保持多行布局，并让后续新增元素只产生 1 行纯净 Git Diff。

---

## 4. 实战案例：对外 SDK 参数命名改造与调用方兼容（关联 `PY-NAM-001`）

本案例已落地为正式规则 [PY-NAM-001](../rules/PY-NAM-001.md) 的可运行样板（[`examples/patterns/api_and_modules.py`](../../examples/patterns/api_and_modules.py)、[`fixtures/counterexamples/stage3_patterns.py`](../../fixtures/counterexamples/stage3_patterns.py) 与 [`tests/test_stage3_foundations.py`](../../tests/test_stage3_foundations.py)），演示接口命名演进与平滑弃用策略。

### 4.1 含糊命名引发的真实误用

```python
# 教学反例：缩写、缺单位、布尔语义不透明、位置参数容易传错顺序
def fetch(u: str, t: int = 30, f: bool = False, retry: int = 3) -> bytes:
    """Fetch remote payload."""
    ...
```

调用方写出 `fetch("https://api.example.invalid/orders", 5000, True, 0)` 时：
- 审查者无法判断 `5000` 是 5000 毫秒还是 5000 秒（若实现按秒处理，一次超时会卡住 83 分钟）；
- `True` 含义不明（是强制刷新缓存，还是忽略 TLS 校验？）；
- 任何参数顺序调整都会静默破坏位置调用方。

### 4.2 语义清晰且兼顾存量兼容的改造方案

```python
# 教学正例：明确动词、量纲、仅关键字可选参数，并用过渡期包装平滑兼容旧调用方
import warnings


def fetch_order_payload(
    url: str,
    *,
    timeout_seconds: float = 30.0,
    bypass_cache: bool = False,
    max_retries: int = 3,
) -> bytes:
    """Fetch an order payload with explicit timeout units and keyword-only options."""
    ...


def fetch(u: str, t: int = 30, f: bool = False, retry: int = 3) -> bytes:
    """Deprecated compatibility shim scheduled for removal in next major release."""
    warnings.warn(
        "fetch() is deprecated; call fetch_order_payload() with explicit keyword arguments",
        DeprecationWarning,
        stacklevel=2,
    )
    return fetch_order_payload(
        u,
        timeout_seconds=float(t),
        bypass_cache=f,
        max_retries=retry,
    )
```

**演进取舍**：如果这是尚未发布的内部函数，直接重命名并同步更新全部调用点（不留兼容壳）；如果这是已对外发布的 SDK 公共入口，则保留一个带 `DeprecationWarning` 且写明下线版本的薄包装层，确保旧调用方在过渡期内平滑迁移。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 缩进、引号、空行、尾随空白、88 列宽 | Ruff Formatter（`ruff format --check`）高可靠覆盖 | 过度复杂的嵌套表达式、不合理的逻辑拆分 |
| 导入排序、未使用导入、基础语法布局 | Ruff Linter（本仓库已启用 `E4`/`E7`/`E9`/`F`/`I`） | 语义缩写是否清晰、单位是否入名、布尔谓词是否双重否定 |
| 命名风格检查（如 `pep8-naming` `N` 规则集） | Ruff 支持可选启用 `N` 规则（本仓库基础配置未强制开启） | 领域术语准确性、模块公私边界设计、兼容弃用策略 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-NAM-001 公共接口命名须携带清晰语义与关键量纲且避免歧义布尔表达](../rules/PY-NAM-001.md)
- [第2章 模块、导入与文档字符串](./02-imports-and-docstrings.md)：模块导出 `__all__` 与公共文档契约。
- [第5章 函数、参数与调用语义](./05-functions-and-call-semantics.md)：仅关键字参数与函数签名设计。
- [第17章 项目结构与模块边界](./17-project-structure-and-boundaries.md)：SDK 与公共 API 兼容演进。
- [凡例、约束等级与工程裁决原则](../conventions.md)：存量代码接入与冲突裁决顺序。

---

## 7. 权威来源

- [PEP 8 — Style Guide for Python Code](https://peps.python.org/pep-0008/)（`pep`，状态：`Active`，核验日期：`2026-12-16`）
- [Python 3.15 Language Reference — Private name mangling](https://docs.python.org/3.15/reference/expressions.html#private-name-mangling)（`python-language-reference`，核验日期：`2026-12-16`）
- [Ruff Formatter Documentation](https://docs.astral.sh/ruff/formatter/)（`tool-docs`，核验日期：`2026-12-16`）
- [Google Python Style Guide — 3.16 Naming](https://google.github.io/styleguide/pyguide.html#316-naming)（`style-guide`，企业实践参考，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 公共函数和配置项中涉及时长、字节数、金额、阈值时，名称或类型是否无歧义地标明了单位？
2. 是否存在仅靠注释或调用位置才能猜出含义的单字母/自造缩写参数或裸布尔参数？
3. 模块内部辅助符号是否用单下划线 `_` 隔离，是否误把 `__name` 当成常规私有属性？
4. 是否把纯格式变动与业务逻辑修改混在同一提交中，导致 Diff 难以审查？
5. 若修改了既有对外接口名称，是否按契约范围评估了调用方迁移与弃用提示？

---

## 补充：常用写法与取舍

凌晨排查一个冻结账户还能下单的问题，最后发现判断写的是 `if account.active:`，而 `active` 存的其实是状态字符串——`"suspended"` 是非空字符串，真值判断照样通过。名字没说清类型，评审时谁都不会多看一眼。布尔写 `is_active`、集合用复数、字典写 `name_by_id` 这类方向提示，都是在替读者省一次跳定义。否定命名更别扭：`if not not_ready` 读到一半就得停下来在脑子里取反，改成 `is_ready` 顺手就解决了。

代价也不是没有。外部接口的字段就叫 `active`、数据库列也这么叫时，内部硬改名会多一层映射，查问题时还得在两套名字之间对来对去。合理的做法是在边界处转换一次：DTO 保留原名，进了领域代码就用自明的名字。纯内部变量、活不过十行的那种，也不必字字斟酌——命名投入要花在会被反复读、会被误读的地方。

相关正式规则：[PY-NAM-002](../rules/PY-NAM-002.md)。
