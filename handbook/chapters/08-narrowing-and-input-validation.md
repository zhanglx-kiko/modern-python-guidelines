# 第8章 类型收窄与输入校验

> **本章关联正式规则**：
> - [PY-VAL-001 外部输入进入业务逻辑前必须按契约校验](../rules/PY-VAL-001.md)（【强制】）
> - [PY-VAL-002 批量输入校验应聚合报告全部错误，单条命令快速失败](../rules/PY-VAL-002.md)（【推荐】）

## 1. 本章解决什么工程问题

绝大多数生产级数据损坏、账实不符与静默逻辑错乱，都发生在**外部不可信数据进入内部领域逻辑的那一道边界**。Python 在这层边界上有四个尤为隐蔽的陷阱：

1. **`bool` 是 `int` 的子类**：`isinstance(True, int)` 为 `True` 且 `True > 0` 为 `True`，导致 JSON 里的 `{"boxes": true}` 绕过常见整型判断被当成 `1` 箱放行。
2. **反序列化边界返回 `Any` 且默认行为过于宽松**：标准库 `json.loads` 在 typeshed 中返回 `Any`，同时默认接受非标准数值常量 `NaN`/`Infinity`、静默覆盖同对象重复键，且在超长整数和超深嵌套上分别可能抛出 `ValueError` 或 `RecursionError`。
3. **缺失、`None`、空串、零值混为一谈**：把未传字段、显式 `null`、`""`、`"   "` 和 `0` 全部折叠进同一条 `if not x:` 分支，导致错误码失真或误删合法零值。
4. **未经契约授权的静默类型强转**：遇到 `"3"` 或 `3.0` 时悄悄调 `int(value)`，掩盖上游协议错误，最终在出现 `"3.5"`、`"03"` 或布尔值时引发严重故障。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 中所有处理外部输入（JSON/YAML/CSV、HTTP/RPC、消息队列、CLI、环境变量、文件）的服务与工具。
- **类型收窄原语版本差异（2026-12-16 核验）**：
  - `isinstance`、`type(x) is T`、显式 `is None` / `is not None`、`match/case` 结构化模式匹配：Python `3.11–3.15` 全线可用；
  - `typing.TypeGuard`（PEP 647，Python `3.10+`）：仅在返回 `True` 的分支将变量收窄为目标类型，`False` 分支**不会**从原联合类型中排除目标类型；
  - `typing.TypeIs`（[PEP 742](https://peps.python.org/pep-0742/)，Final，Python `3.13+`，取代已撤回的 [PEP 724](https://peps.python.org/pep-0724/)）：提供双向收窄（`True` 分支收窄为交集，`False` 分支自动排除目标类型），且要求目标类型与入参类型兼容。兼容 Python `3.11` 的通用源码若需使用 `TypeIs`，需通过 `typing_extensions` 或直接编写显式返回目标类型的校验函数（如 `validate_boxes(value: object) -> int`），后者的跨版本兼容性最好且直接产出强类型结果。

---

## 3. 核心工程决策

### 3.1 `isinstance` 收窄与 `bool`/`int` 边界

1. **常规多态收窄首选 `isinstance`**：在内部类型体系中，优先用 `isinstance(x, Mapping)`、`isinstance(x, str)` 与 `collections.abc` 协议收窄。
2. **整数契约必须显式排除 `bool`**：
   - 在 JSON 等严格内置整数契约边界（不允许任何 `int` 子类），使用 `type(value) is int`（如本仓库 [`validate_boxes`](../../examples/replenishment/importer.py)）；
   - 在需要兼容合法整数子类（如 `enum.IntEnum`）但仍拒绝布尔值的场景，使用 `isinstance(value, int) and not isinstance(value, bool)`；
   - **不要**只写 `isinstance(value, int) and value > 0` 去校验外部数量、页码或金额分。

### 3.2 区分缺失、`None`、空值与零值

在解析外部结构（如 JSON 对象 `dict[str, object]`）时，四类状态应分清层次：

| 输入形态 | 语义判断方式 | 推荐处理策略 |
| --- | --- | --- |
| 字段缺失（`key not in payload`） | `if "boxes" not in payload:` | 必填字段返回 `missing_boxes`；可选字段走明确默认值 |
| 显式 `null`（`payload["boxes"] is None`） | `if value is None:` | 非空必填字段返回 `invalid_boxes`；显式清空语义需协议明文约定 |
| 空串或纯空白（`""` / `"   "`） | `isinstance(value, str) and not value.strip()` | 标识符字段（如 SKU）显式拒绝，避免入库不可见空白键 |
| 数值零或负数（`0` / `-1`） | 显式区间比较 `1 <= value <= upper` | 明确区分“非法数量”与“合法的零余额/零折扣” |

### 3.3 外部输入与内部领域模型的单向转换（Parse, Don't Scatter Validation）

- **在系统入口一次性校验并构造强类型领域对象**：把原始 `dict[str, object]` 解析为不可变领域模型（如 `@dataclass(frozen=True, slots=True)` 的 [`ReplenishmentRecord`](../../examples/replenishment/importer.py)）。
- **收益**：内部核心函数（如 `calculate_units(boxes: int) -> int`）无需在每一层重复防御性重检，逻辑聚焦于业务规则，同时避免漏检或不同层校验口径不一致。
- **拒绝未经授权的静默强转**：
  - JSON 契约要求整数时，拒绝 `"3"` 与 `3.0`；
  - 若协议本身基于纯文本通道（如环境变量、HTTP Query String、CSV 列）且**明确约定**接收十进制整数文本，则编写专门的显式解析函数（定义是否允许前后空白、符号、前导零，并拒绝科学计数法和超范围值），不要把 `int(raw)` 或 `bool(raw)` 随手散落在业务中（注意 `bool("false")` 在 Python 中是 **`True`**！）。

### 3.4 JSON 反序列化与序列化全链路边界

仅调用默认 `json.loads(raw_line)` 存在四个常被忽视的工程缺口，在本仓库补货单样板中均已给出可执行示范：

1. **非标准数值常量**：Python `json.loads` 默认把 `NaN`、`Infinity`、`-Infinity` 解析为特殊 `float`；在严格 JSON（RFC 8259）契约下，应传入 `parse_constant` 回调显式拒绝，并在输出端设置 `json.dumps(..., allow_nan=False)`。
2. **同一对象内重复键**：默认 `json.loads` 会静默保留后出现的键值，可能导致前后系统解析不一致甚至校验绕过；通过 `object_pairs_hook` 显式检测并拒绝重复键。
3. **整数十进制位数限制与孤立 Unicode 代理项**：CPython 默认限制超过 4300 位的整数与十进制字符串互转（抛出 `ValueError`）；JSON 转义序列 `\ud800` 可能通过 `json.loads` 生成含孤立代理项的 `str`，在后续 UTF-8 编码输出时触发 `UnicodeEncodeError`。入口校验须同时把关业务数值上下界与无代理项合法 Unicode 字符串，且不要通过放宽全局 `sys.set_int_max_str_digits` 或 `sys.setrecursionlimit` 来“回避”恶意或异常输入。
4. **超深嵌套的解释器差异隔离**：不同 CPython 版本（如 3.11 与 3.14/3.15）对极端深度 JSON 是否触发 `RecursionError` 存在实现差异；批量逐行解析入口应按单条记录捕获并隔离 `RecursionError`，确保单条畸形记录不拖垮整批合法记录。

### 3.5 Pydantic 等校验框架的职责边界

在 Web API、配置中心或复杂嵌套报文项目中，使用 Pydantic v2 等专业校验库能大幅减少手写解析样板，但必须清醒认识其默认行为与边界（2026-12-16 核验自 [Pydantic Strict Mode 文档](https://docs.pydantic.dev/latest/concepts/strict_mode/)）：

1. **Pydantic v2 默认处于 Lax（宽松）模式**：默认会尝试将 `"123"` 转为 `int`、把 `"true"`/`1`/`0` 转为 `bool`，且在宽松模式下 `bool` 也可能被隐式转为 `int`；若业务契约要求严格 JSON 类型（拒绝 `"3"` 和 `true` 充当整数），必须显式开启 `ConfigDict(strict=True)`、字段级 `Field(strict=True)` / `StrictInt` / `StrictBool`，或调用 `model_validate(data, strict=True)`。
2. **框架校验不等于全部业务不变量**：跨字段业务规则、唯一性约束、外部状态合法性与错误码契约仍需由领域校验逻辑和自动化边界测试明确承担。
3. [独立集成验证](../../integrations/README.md)通过 FastAPI 入口运行 Pydantic 严格校验。布尔值、浮点数、数字字符串、越界值或额外字段都应返回 422，订单和明细保持不变。根环境不安装 Pydantic。

---

## 4. 实战案例：补货单逐行导入的输入校验全过程

本仓库的补货单逐行导入样板完整示范了 [PY-VAL-001](../rules/PY-VAL-001.md) 的落地方式：

- **反例 1（仅依赖类型注解）**：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py) 中的 `parse_boxes_relying_on_annotation_only` 信任 `json.loads` 返回值，对 `"3"` 返回 `"33"`，对 `true` 返回 `2`。
- **反例 2（仅用 `isinstance(value, int)`）**：同文件的 `parse_boxes_isinstance_int_only` 因 `bool` 继承自 `int`，将 `True` 静默当作 `1` 箱算出 `2` 件。
- **合规实现**：[`examples/replenishment/importer.py`](../../examples/replenishment/importer.py) 通过 `parse_replenishment_line`、`validate_sku` 与 `validate_boxes` 隔离畸形 JSON、非标准常量、重复键、超长整数、孤立代理项、`bool`、零/负数、超业务上限（`1_000_000`）与缺失字段，为每条坏记录返回稳定错误码（如 `invalid_boxes`）而不中断后续合法行。
- **真实数据与测试**：[`examples/data/mixed.jsonl`](../../examples/data/mixed.jsonl) 的 5 行混合数据在 CLI 下稳定产出 `succeeded_count = 2`、`failed_count = 3` 与退出码 `3`；[`tests/test_rule_py_val_001.py`](../../tests/test_rule_py_val_001.py) 与 [`tests/test_replenishment_importer.py`](../../tests/test_replenishment_importer.py) 覆盖全部正反边界。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 业务输入契约（正整数范围、拒绝 `bool`、无代理项 SKU、重复键与 NaN 拒绝） | **静态工具无法自动覆盖**（[PY-VAL-001](../rules/PY-VAL-001.md) 为 `manual` 覆盖） | 必须由显式边界校验代码、正反边界单测（含反例对照）与 Code Review 共同保证 |
| 校验函数自身返回值与调用方类型匹配 | mypy `strict = true` 可验证校验函数之后的强类型流转 | 校验函数内部逻辑是否正确排除了 `bool`、空白串、越界值 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-VAL-001](../rules/PY-VAL-001.md) · [PY-VAL-002](../rules/PY-VAL-002.md)
- **互补规则**：[PY-TYP-001 已知类型的调用应满足声明的参数契约](../rules/PY-TYP-001.md)
- [第9章 异常处理与错误模型](./09-exceptions-and-error-models.md)：逐行错误隔离与领域异常转换。
- [第11章 文件、路径、编码与序列化](./11-files-encoding-and-serialization.md)：文件级解码失败与记录级校验失败的区分。
- [第21章 Web API 与框架实践](./21-web-apis-and-frameworks.md)：Pydantic / FastAPI / Django 请求边界校验实践。

---

## 7. 权威来源

- [Python 3.15 Standard Library — Built-in Types (`bool` & integer string conversion limit)](https://docs.python.org/3.15/builtins/stdtypes.html#boolean-type-bool)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — json](https://docs.python.org/3.15/library/json.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 742 — Narrowing types with TypeIs](https://peps.python.org/pep-0742/)（`pep`，Final，Python 3.13；取代 Withdrawn 的 [PEP 724](https://peps.python.org/pep-0724/)，核验日期：`2026-12-16`）
- [Pydantic v2 Documentation — Strict Mode](https://docs.pydantic.dev/latest/concepts/strict_mode/)（`tool-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 所有整型外部输入校验是否显式排除了 `bool`（不使用裸 `isinstance(v, int)`）？
2. 是否存在把 `json.loads` 返回值直接塞入带类型注解变量而跳过运行期结构校验的代码？
3. 是否对非标准 JSON 常量（`NaN`/`Infinity`）、重复键、孤立代理项与数值上下界做出了与业务契约匹配的处置？
4. 解析外部字符串为布尔值时，是否误用了 `bool(raw_str)`（`bool("false")` 为 `True`）？
5. 使用 Pydantic 等验证库时，是否明确确认了 Lax 隐式强转与 Strict 模式哪一种才符合接口契约？

---

## 补充：常用写法与取舍

导入一万行数据，只报第一行错；用户改好重传，又报第二行。来回几十轮之后，用户要么放弃，要么开始乱改数据。批量输入的校验应该聚合：全部行、全部字段查完，错误带行号和字段名一次返回，改一轮就够。反过来，单条命令和状态转移要快速失败——第一步就错了还往下走，只会把错误状态写进库里，事后更难收拾。

聚合也不是无上限地攒。一万行全错时，把一万条错误塞进响应既没人看、又可能把内部字段细节全暴露出去，常见做法是截断到前一百条再附总数。还有依赖关系的检查要跳过：日期都解析不出来，就别再报「日期超出范围」，噪音错误会把真错误淹掉。选哪种策略，看继续执行还有没有意义、会不会扩大损失。

相关正式规则：[PY-VAL-002](../rules/PY-VAL-002.md)。
