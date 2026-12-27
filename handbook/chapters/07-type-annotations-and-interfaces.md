# 第7章 类型注解与公共接口

> **本章关联正式规则**：
> - [PY-TYP-001 已知类型的调用应满足声明的参数契约](../rules/PY-TYP-001.md)（【强制】，mypy `arg-type` 局部覆盖）
> - [PY-TYP-002 未知结构的外部载荷应优先标注为 `object` 并显式收窄，避免 `Any` 向核心逻辑扩散](../rules/PY-TYP-002.md)（【推荐】）
> - [PY-TYP-003 用 Literal、Final、NewType 把取值域与标识类型写进类型](../rules/PY-TYP-003.md)（【参考】）

## 1. 本章解决什么工程问题

Python 是动态类型语言，类型注解本身不会改变普通 CPython 的运行期分派行为。类型系统在工程中常见的失灵模式包括：

1. **把注解当成运行期强校验**：在函数签名写了 `boxes: int`，便认为传入字符串 `"3"` 会在运行时抛错，结果普通 CPython 静默算出 `"3" * 2 == "33"`。
2. **用 `Any`、`cast` 或裸 `# type: ignore` 消灭报错**：遇到类型检查器告警，不是修正契约或收窄类型，而是随手标成 `Any` 或屏蔽整行，导致静态防线形同虚设。
3. **混淆宿主 Python 版本与静态目标版本**：在 CPython 3.14 环境下直接写出仅 3.12+ 才合法的 PEP 695 `type` 语句，导致 3.11 存量环境直接 `SyntaxError`。
4. **混淆 `Optional[T]` 与缺省参数**：把“参数可省略”和“参数允许显式传 `None`”混为一谈，导致接口语义二义。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15`；本仓库静态目标版本固定为 `3.11`（`pyproject.toml` 中 `[tool.mypy] python_version = "3.11"`）。
- **类型规范与版本演进（2026-12-16 核验）**：
  - 当前 Python 静态类型体系的权威活规范为 **[Python Typing Specification](https://typing.python.org/en/latest/spec/index.html)**（由 [PEP 729](https://peps.python.org/pep-0729/) 治理），早期的 [PEP 484](https://peps.python.org/pep-0484/)（Final，Python 3.5）规范条款已被 Typing Specification 承接演进；
  - **Python 3.11 基线可用语法**：内置泛型 `list[int]` / `dict[str, object]`（[PEP 585](https://peps.python.org/pep-0585/)，Final，3.9）、联合运算符 `X | Y`（[PEP 604](https://peps.python.org/pep-0604/)，Final，3.10）、`Self`（PEP 673，3.11）、`TypeGuard`（PEP 647，3.10）、`ParamSpec`（PEP 612，3.10）；
  - **Python 3.12+ 专项语法（3.11 通用源码禁止直接使用）**：[PEP 695](https://peps.python.org/pep-0695/) 类型参数语法（`def first[T](xs: Sequence[T]) -> T:`、`type Alias = ...`，Final，3.12）、`@typing.override`（PEP 698，3.12）；
  - **Python 3.13+ 专项语法**：`typing.TypeIs`（[PEP 742](https://peps.python.org/pep-0742/)，Final，3.13；取代已撤回的 [PEP 724](https://peps.python.org/pep-0724/)）、类型参数默认值（PEP 696，3.13）；
  - **Python 3.14+ 注解求值语义变革**：[PEP 649](https://peps.python.org/pep-0649/) 与 [PEP 749](https://peps.python.org/pep-0749/)（Final，Python 3.14）以描述符延迟求值与标准库 `annotationlib` 正式取代 [PEP 563](https://peps.python.org/pep-0563/)（Superseded，`from __future__ import annotations`）。需兼容 `3.11–3.13` 的模块当前仍可保留 `from __future__ import annotations`（避免前向引用在 3.11 求值失败），同时留意运行期读取注解的框架（如 Pydantic / FastAPI）对字符串化注解的交互边界。

---

## 3. 核心工程决策

### 3.1 类型注解与运行期行为的严格分界（关联 `PY-TYP-001`）

- **语言事实**：Python 标准库 `typing` 文档（3.11 与 3.15）明确说明，普通 CPython 运行时**不会**基于函数参数或返回值注解执行自动类型校验。
- **三层防线**：类型注解负责声明契约；静态检查器（mypy / Pyright）在合并与发布前拦截静态已知类型的违约（[PY-TYP-001](../rules/PY-TYP-001.md)）；运行期边界校验负责拦截来自 JSON、文件、HTTP 与环境变量的外部不可信数据（[PY-VAL-001](../rules/PY-VAL-001.md)）。

### 3.2 公共函数签名、入参宽出参严原则

1. **所有公共函数、方法与测试辅助的签名应完整注解参数与返回值**：应清晰区分 mypy 中三个不同层面的机制——
   - **签名完整性约束**：`disallow_untyped_defs` 与 `disallow_incomplete_defs`（错误码 `no-untyped-def`）直接禁止省略参数或返回值注解；
   - **未注解函数体检查**：`check_untyped_defs`（**包含在 `strict = true` 中**）开启后，mypy 仍会检查未注解函数体内的赋值和字面量类型错误（如 `assignment`），并不是“未注解就完全跳过函数体”；
   - **隐式 `Any` 盲区**：即便启用了 `check_untyped_defs`，未注解参数自身仍默认视为 `Any`，导致对入参执行错误属性访问或传参时形成静态盲区。因此完整注解签名仍是必要前提。
2. **输入抽象、输出具体（变型与易用性平衡）**：
   - 入参优先接收最小所需协议：只读遍历用 `Iterable[T]`、需要索引或多次遍历用 `Sequence[T]`、只读查表用 `Mapping[K, V]`（注意 `list[int]` 不可变型，无法传入要求 `list[int | str]` 的参数，但可以传入 `Sequence[int | str]`）；
   - 返回值优先返回具体类型（如 `list[ReplenishmentRecord]`、`tuple[str, ...]`、`dict[str, int]`），让调用方清晰知晓自己获得的所有权和能力。

### 3.3 `object` 与 `Any` 的根本区别

这是 Python 静态类型实践中最关键的分水岭：

- **`Any` 是“关闭类型检查”的逃生舱**：`Any` 既能赋值给任意类型，也能接受任意类型，对它访问任何不存在的属性或方法都不会报错——它会像病毒一样传染整条调用链（`json.loads` 返回 `Any` 正是典型风险源）。
- **`object` 是类型层次的真正顶层类型**：任何对象都可以赋给 `object`，但在把 `object` 交给业务函数或访问特定方法之前，静态检查器**强制要求先做显式类型收窄**（`isinstance`、`type(x) is int` 等）。
- **工程约定（关联 [PY-TYP-002](../rules/PY-TYP-002.md)）**：凡是未知结构的外部数据、通用反序列化载荷或异质字典值，统一优先标注为 `object`（如 `payload: object = json.loads(...)`、`def validate_boxes(value: object) -> int:`、`extract_sku_from_unknown_payload(payload: object)`），不要滥用 `Any`。

### 3.4 `T | None`（Optional）与缺省参数的区别

- `def f(limit: int | None) -> ...` 表示参数**必填**，但调用方可以显式传入 `None`（例如“不设上限”）；
- `def f(limit: int | None = None) -> ...` 表示参数**可省略**，省略时默认取 `None`；
- 禁止依赖旧式隐式 Optional（如 `def f(limit: int = None)`），该写法在 mypy 默认开启的 `no_implicit_optional` 下已被明确拒绝。
- 当“省略参数”与“显式传 `None`”含义不同（例如 PATCH 更新接口区分“不修改该字段”与“将该字段清空为 `None`”）时，使用专用哨兵类型（如单值 `Enum` 配合 `Literal[_Unset.UNSET]`）让静态类型检查器准确收窄。

### 3.5 `Protocol`、`TypedDict`、`Literal` 与类型别名

| 类型工具 | 解决的工程问题 | 典型用法 |
| --- | --- | --- |
| `Protocol` | 结构化接口，调用方只依赖所需操作 | 在 `Clock(Protocol)` 中声明 `def now(self) -> datetime: ...` |
| `TypedDict` | 为外部 JSON / 字典负载提供键级类型检查（支持 `Required`/`NotRequired`） | 仅用于贴近字典协议的边界层，内部核心领域优先 `dataclass` |
| `Literal` | 约束有限离散字面量集合，配合穷尽检查 | `mode: Literal["strict", "lenient"]`；业务状态码优先 `StrEnum` |
| `TypeAlias` / `type` | 提升复杂嵌套签名可读性 | 兼容 3.11 用 `PayloadDict: TypeAlias = dict[str, object]`；仅 3.12+ 仓库可用 PEP 695 `type PayloadDict = dict[str, object]` |

### 3.6 mypy 与 Pyright 的职责定位与差异

- **检查器的判断可能不同**。遇到推断差异时，把调用点、注解和目标版本缩小为可运行样本，按 Typing Specification 核对。外部载荷先绑定到 `object` 能限制静态使用方式，运行时仍是原值，需要继续校验。
- **团队治理原则**：一个仓库应选定**一个主门禁静态类型检查器**作为 CI 裁决标准（本仓库当前采用 `mypy 2.4.1`），不强迫每条代码同时迁就两套检查器的私有非标准行为；若团队同时在 IDE 中使用 Pyright/Pylance，可将差异点通过标准 Typing Specification 写法对齐，而不是堆叠互相打架的 `# type: ignore`。
- **准确理解 mypy 配置生效边界**：正如 [PY-TYP-001](../rules/PY-TYP-001.md) 明确记录的，`arg-type` 属于 mypy 默认检查能力，而 mypy `2.4.1` 的 `strict = true` 启用的是 13 项特定严格配置选项（其中已包含 `check_untyped_defs`、`disallow_untyped_defs`、`disallow_any_generics`、`no_implicit_reexport`、`warn_unused_ignores`、`warn_redundant_casts` 等；而 `strict_optional`、`no_implicit_optional`、`warn_no_return`、`strict_bytes` 属于默认已开启的配置选项，不能把配置选项名与错误码混为一谈）。单靠一条 `no-untyped-def` 探针不足以证明所有严格检查项均未被局部配置削弱，因此还需配合配置白名单审查与 stderr 配置错误检测。

---

## 4. 实战案例：已知 `str` 传入 `int` 契约与 `Any` 边界逃逸

对应 [PY-TYP-001](../rules/PY-TYP-001.md)，正反例对照如下：

1. **静态已知违约（mypy 精确拦截）**：[`fixtures/violations/wrong_argument.py`](../../fixtures/violations/wrong_argument.py) 中的 `invoke_calculate_units_with_str` 将 `raw_boxes: str = "3"` 传入 `calculate_units(boxes: int) -> int`。mypy 在原始项目配置下精确报出 `arg-type`；而在普通 CPython 运行期执行它不会抛异常，而是静默返回字符串 `"33"`（[`tests/test_rule_py_typ_001.py`](../../tests/test_rule_py_typ_001.py)）。
2. **外部 `Any` 边界逃逸（静态盲区）**：[`fixtures/counterexamples/runtime_validation_gaps.py`](../../fixtures/counterexamples/runtime_validation_gaps.py) 中的 `parse_boxes_relying_on_annotation_only` 直接将 `json.loads` 返回的 `Any` 赋给 `boxes: int`，可通过严格 mypy，但在运行时遇 `'{"boxes":"3"}'` 照样返回 `"33"`。
3. **运行时收窄**：将未知输入视为 `object`，先验证映射结构，再验证箱数是正整数并显式排除 `bool`。反例漏掉布尔值检查，`True` 就能冒充一箱。

> **实测依据** [PY-TYP-002](../rules/PY-TYP-002.md) · [`extract_positive_box_count`](../../examples/patterns/api_and_modules.py) · [`extract_boxes_skipping_bool_check`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_typ_002_object_narrowing_rejects_bool_and_non_mappings`](../../tests/test_stage3_foundations.py)

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 已知类型实参不匹配（`arg-type`）、未注解定义（`no-untyped-def`）、不可达分支（`warn_unreachable`） | mypy `2.4.1`（本仓库已启用 `strict = true` + 精确诊断验收） | 经 `Any`、动态 `getattr`、`json.loads` 进入的外部输入；普通 CPython 运行时完全不强制注解 |
| 滥用 `cast` 或 `# type: ignore` | mypy `warn_redundant_casts` / `warn_unused_ignores` 可捕获多余用法 | 强行用合法但错误的 `cast` 或精准错误码 `# type: ignore[arg-type]` 绕过真实类型缺陷 |
| 公共库 API 长期向后兼容性 | 静态类型检查器仅验证当前仓库内部一致性 | 需由契约测试与人工评审确保参数变型与兼容演进 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-TYP-001](../rules/PY-TYP-001.md) · [PY-TYP-002](../rules/PY-TYP-002.md) · [PY-TYP-003](../rules/PY-TYP-003.md)
- **互补规则**：[PY-VAL-001 外部输入进入业务逻辑前必须按契约校验](../rules/PY-VAL-001.md)
- [第8章 类型收窄与输入校验](./08-narrowing-and-input-validation.md)：如何把 `object` 安全收窄为内部强类型模型。
- [Python 版本策略与验证范围](../version-policy.md)：工具宿主版本与静态目标版本的区别。

---

## 7. 权威来源

- [Python Typing Specification — Index & Meta](https://typing.python.org/en/latest/spec/index.html)（`typing-spec`，核验日期：`2026-12-16`）
- [Python 3.15 Library Reference — typing](https://docs.python.org/3.15/library/typing.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [PEP 484 — Type Hints](https://peps.python.org/pep-0484/)（`pep`，Final，3.5）、[PEP 563](https://peps.python.org/pep-0563/)（Superseded）、[PEP 585](https://peps.python.org/pep-0585/)（Final，3.9）、[PEP 604](https://peps.python.org/pep-0604/)（Final，3.10）、[PEP 649](https://peps.python.org/pep-0649/) & [PEP 749](https://peps.python.org/pep-0749/)（Final，3.14）、[PEP 695](https://peps.python.org/pep-0695/)（Final，3.12）、[PEP 729](https://peps.python.org/pep-0729/)（Active）（核验日期：`2026-12-16`）
- [mypy Documentation — Configuration & Error Codes](https://mypy.readthedocs.io/en/stable/error_code_list.html)（`tool-docs`，核验日期：`2026-12-16`）
- [Pyright Configuration Documentation](https://github.com/microsoft/pyright/blob/main/docs/configuration.md)（`tool-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 业务代码中是否为了“让 mypy 通过”而引入了无依据的 `Any`、`cast(...)` 或裸 `# type: ignore`？
2. 接收 `json.loads`、环境变量或未定型字典的代码，是否第一时间绑定为 `object` 再收窄？
3. 在声明 `requires-python = ">=3.11"` 的项目中，是否误用了仅 `3.12+` 才支持的 PEP 695 `type` 语句或 `@typing.override`？
4. 公共函数入参是否过度限制为 `list`/`dict`（导致只读调用方被迫拷贝），而返回值是否恰当具体？
5. 是否存在局部 `[[tool.mypy.overrides]]` 静默关闭了核心业务包的 `arg-type` 或 `strict` 检查？

---

## 补充：常用写法与取舍

`refund(user_id, order_id)` 两个参数都是 str，调用处传反了，退款退到了另一个人头上——这种张冠李戴靠人眼评审很难次次抓住。`NewType` 把两种 ID 分开，传反时检查器直接报错；状态字段写 `Literal["open", "paid"]`，拼错在检查期就拦下；常量标 `Final`，没人会误以为它可配置。这类护栏几乎零运行成本，适合用在钱、权限、状态这类错了就出事的地方。

但要清楚它们的边界：`NewType` 和 `Literal` 都只是静态标注，运行时不校验，外部传进来的脏数据照样得在边界上验；到处 `cast` 绕过检查，护栏就成了摆设。取值来自外部配置、由别的服务下发的枚举，别用 Literal 锁死——对方加个新状态，你这边先崩了。内部一次性的小脚本也不必层层标注，标注的收益要对得起它占的版面。

相关正式规则：[PY-TYP-003](../rules/PY-TYP-003.md)。
