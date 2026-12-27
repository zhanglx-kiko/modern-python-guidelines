# 第12章 时间、数值与精度

> **本章关联正式规则**：
> - [PY-TIM-001 持久化与跨服务时刻必须使用带时区 UTC 且超时预算必须使用单调时钟](../rules/PY-TIM-001.md)（【强制】，已配套可执行正反例与自动化行为测试；Ruff `DTZ005` 已启用并核对诊断位置）
> - [PY-NUM-001 金额与精确十进制结算必须使用 Decimal 或整数最小单位并显式约定舍入策略](../rules/PY-NUM-001.md)（【强制】，已配套可执行正反例与自动化行为测试）

## 1. 本章解决什么工程问题

时间与数值错误往往在单元测试里看不出端倪，一到跨时区用户、夏令时切换、NTP 校时或账务对账日就集中爆发：

1. **混用 naive 与 aware `datetime`**：直接调用 `datetime.now()` 却假设它是 UTC 或服务器本地时区，一旦服务器时区切换或跨区服务对接，时间直接偏移 8 小时甚至抛出 `TypeError: can't compare offset-naive and offset-aware datetimes`。
2. **用墙钟时间计算超时与耗时**：用 `time.time()` 或 `datetime.now()` 做差判断超时，遇到系统 NTP 回拨或闰秒调整，超时瞬间跳变或永久不触发。
3. **用二进制浮点数 `float` 计算金额、费率与税额**：`0.1 + 0.2 == 0.30000000000000004` 导致对账差 1 分钱，或用 `Decimal(0.1)` 把二进制浮点误差带进十进制对象。
4. **未按业务合同明确舍入时机与舍入模式**：随意调用内置 `round()`（银行家舍入 `ROUND_HALF_EVEN`），或者混淆“逐行舍入再汇总”与“汇总后一次性舍入”，产生系统间财务差异。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 的账务、订单、定时调度、超时控制与数据分析应用。
- **关键版本与平台事实（2026-12-16 核验）**：
  - `datetime.UTC` 是 `datetime` 模块级常量（等价于 `datetime.timezone.utc`，非 `datetime.datetime` 类属性），自 **Python 3.11** 正式引入，兼容本仓库基线；
  - `datetime.utcnow()` 与 `datetime.utcfromtimestamp()` 自 **Python 3.12** 起正式废弃（它们返回不含时区信息的 naive `datetime`，极易引发歧义），应统一使用 `from datetime import UTC, datetime`，并调用 `datetime.now(UTC)` 与 `datetime.fromtimestamp(ts, tz=UTC)`；
  - 标准库 `zoneinfo.ZoneInfo`（PEP 615，Python 3.9+）依赖操作系统 IANA 时区数据库；**在 Windows 上默认没有系统 tzdata**，部署使用 `ZoneInfo("Asia/Shanghai")` 等具名时区的 Windows 工程必须按官方文档引入官方维护的 `tzdata` 包（或显式提供时区数据）。

---

## 3. 核心工程决策

### 3.1 Aware vs Naive `datetime`、UTC 与业务时区

1. **内部存储、持久化与跨服务传输一律使用带时区的 UTC（aware `datetime`）**：
   - 获取当前时刻：`datetime.now(UTC)`（或通过注入的 `Clock` 抽象获取，便于测试固定时间）；
   - 序列化为 ISO 8601 字符串（如 `2026-12-16T06:30:00+00:00` 或带 `Z` 后缀），拒绝不带时区偏移的模糊字符串用于跨系统事件时刻。
2. **业务展示、按“自然日”切账与定时规则使用 `zoneinfo.ZoneInfo` 明确业务时区**：
   - 例如账单日按 `ZoneInfo("Asia/Shanghai")` 计算自然日边界，再转为 UTC 存储和比较；
   - **夏令时（DST）边界**：在存在夏令时的时区（如 `America/New_York`、`Europe/London`），春季跳变会出现“不存在的本地时间”，秋季回拨会出现同一本地时间发生两次（需用 `datetime.fold` 区分 `0`/`1`）。因此**绝对时刻的加减（如“2 小时后超时”）应先转 UTC 计算**，而**日历语义加减（如“明天同一本地时间 09:00”）应按本地时区逻辑计算并核对 DST 语义**。
3. **何时才允许使用 naive `datetime` / `date`**：仅当表达“无特定时区的纯日历概念”（例如生日 `date(1995, 5, 1)` 或“各地当地时间 09:00 开门”的营业时刻模板），且不得与 aware 绝对时间戳混算。

### 3.2 时间戳单位与单调时钟

1. **时间戳字段必须标明单位**：POSIX 时间戳有秒（`int`/`float`）、毫秒（`ms`）、微秒（`us`）、纳秒（`ns`）多种惯例。变量名和协议字段必须显式标出单位（如 `created_at_ms`、`expires_at_epoch_seconds`），避免把 13 位毫秒传入期望秒的 `datetime.fromtimestamp()` 导致 `ValueError` 或 `OSError`。
2. **超时控制、限流窗口与耗时测量一律使用单调时钟**：
   - 使用 `time.monotonic()`（或纳秒整数 `time.monotonic_ns()`）计算截止时间 `deadline = time.monotonic() + timeout_seconds`；
   - 性能基准微测可用 `time.perf_counter()` / `time.perf_counter_ns()`；
   - **严禁**用 `time.time()` 或 `datetime.now()` 相减判断超时或等待时长，因为系统时钟可能因 NTP 校准或手动修改而向前/向后跳变。

### 3.3 `float`、`Decimal` 与整数最小单位选型

| 数值载体 | 适用场景 | 禁止或风险场景 |
| --- | --- | --- |
| `int`（最小货币单位，如分/厘） | 单币种定标度账务、库存件数、计数、协议精确整数 | 涉及多币种不同小数位或高精度汇率乘除时需谨慎跟踪标度 |
| `decimal.Decimal` | 多小数位金额、税率、清结算、金融费率、需要可控十进制舍入模式的业务 | 误用 `Decimal(0.1)` 从 `float` 构造（带入二进制误差）；或未设置上下文精度与显式舍入 |
| `float`（IEEE 754 二进制浮点） | 科学计算、统计近似值、权重得分、监控百分位与耗时秒数 | 金额、账务对账、精确十进制单价与直接用 `==` 判等 |

**`Decimal` 四条实用底线**：
1. **构造来源**：只能从十进制字符串（`Decimal("19.90")`）、整数（`Decimal(1990) / Decimal(100)`）或已有 `Decimal` 构造，先校验 `is_finite()`，**禁止** `Decimal(19.90)` 从 `float` 构造；
2. **显式量化与舍入**：使用 `.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`（具体舍入模式**必须取自业务/清算合同**，禁止开发人员或 AI 擅自假设）；
3. **避免修改全局 `decimal.getcontext()`**：需要定制上下文精度或陷阱（如捕获 `InvalidOperation`）时，使用 `with decimal.localcontext() as ctx:` 隔离当前上下文；
4. **比较与序列化**：注意 `Decimal("1.0") == Decimal("1.00")` 为 `True`，但 `str(Decimal("1E+2"))` 或 `normalize()` 后可能输出科学计数法（如 `"1E+2"`），跨系统传输精确十进制文本时可显式按定点格式输出（如 `format(amount, "f")` 或 `f"{amount:.2f}"`），并警惕特殊值 `Decimal("NaN")`、`Decimal("Infinity")`（调用 `.is_finite()` 防御）。

### 3.4 浮点数比较

涉及 `float` 数值近似比较时，不要写 `a == b`，使用标准库 `math.isclose(a, b, rel_tol=..., abs_tol=...)` 并根据量纲设定容差（尤其是与 `0.0` 比较时必须显式提供 `abs_tol`，因为默认 `abs_tol=0.0` 下任何非零数都不接近 `0.0`）。

---

## 4. 实战案例：逐行舍入与汇总舍入的金额差异（关联 `PY-NUM-001` / `PY-TIM-001`）

本案例已落地为正式规则 [PY-NUM-001](../rules/PY-NUM-001.md) 与 [PY-TIM-001](../rules/PY-TIM-001.md) 的真实可运行源码（[`examples/patterns/time_and_money.py`](../../examples/patterns/time_and_money.py) 与 [`tests/test_stage3_resources_time_money.py`](../../tests/test_stage3_resources_time_money.py)），完整演示两种合法但结果不同的财务舍入策略以及单调时钟超时预算：

```python
# 对应 examples/patterns/time_and_money.py 中的真实可运行函数
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
TAX_RATE = Decimal("0.07")

# 组 1（差异组）：3 条单价 10.08 元、税率 7%
# - 逐行 ROUND_HALF_UP：每行 10.08 * 0.07 = 0.7056 -> 0.71，3 行合计 2.13 元
# - 汇总 ROUND_HALF_UP：合计 30.24 * 0.07 = 2.1168 -> 2.12 元（相差 0.01 元）
diff_lines = (Decimal("10.08"), Decimal("10.08"), Decimal("10.08"))
tax_per_line = sum(
    ((amt * TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP) for amt in diff_lines),
    start=Decimal("0.00"),
)
tax_aggregate = (sum(diff_lines, start=Decimal("0.00")) * TAX_RATE).quantize(
    CENT, rounding=ROUND_HALF_UP
)
assert tax_per_line == Decimal("2.13")
assert tax_aggregate == Decimal("2.12")

# 组 2（对照组）：3 条单价 10.01 元、税率 7%
# - 逐行：每行 0.7007 -> 0.70，合计 2.10 元；汇总：30.03 * 0.07 = 2.1021 -> 2.10 元
same_lines = (Decimal("10.01"), Decimal("10.01"), Decimal("10.01"))
```

**工程裁决**：没有“放之四海而皆准的唯一算法”——发票系统、电商分账、支付清结算各有明确财务口径。必须在需求规格与接口契约中白纸黑字确定（1）最小币种标度、（2）舍入模式（`ROUND_HALF_UP` / `ROUND_HALF_EVEN` / `ROUND_DOWN` 等）、（3）逐行还是汇总舍入以及尾差归属规则，并用固定测试夹具锁定。同时，超时与重试剩余时间必须经由 `time.monotonic()` 计算（参考同文件 `DeadlineBudget.remaining_seconds()`），避免系统时钟回拨造成超时失效。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| `datetime.now()` 缺 `tz` 参数（[PY-TIM-001](../rules/PY-TIM-001.md)） | Ruff `DTZ` / `DTZ005`（根仓启用 `DTZ005`，已在 [`configs/new-project.pyproject.toml`](../../configs/new-project.pyproject.toml) 启用）可捕获部分裸调用 | 业务时区选型、DST 边界正确性、单调时钟 vs 墙钟误用 |
| `float` 混入金额计算、舍入口径是否符合财务合同（[PY-NUM-001](../rules/PY-NUM-001.md)） | mypy 可阻止 `float` 直接传给 `Decimal` 参数 | 内部仍可能用 `Decimal(float_val)` 注入误差；财务合同口径必须靠边界测试与评审核对 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-TIM-001](../rules/PY-TIM-001.md) · [PY-NUM-001](../rules/PY-NUM-001.md)
- [第8章 类型收窄与输入校验](./08-narrowing-and-input-validation.md)：拒绝 JSON 中的 `NaN`/`Infinity` 与非法浮点数充当整数。
- [第15章 网络请求与外部调用](./15-networking-and-external-calls.md)：基于 `time.monotonic()` 的端到端超时预算管理。
- [第22章 数据工程、性能与内存](./22-data-performance-and-memory.md)：数值精度与科学计算边界。

---

## 7. 权威来源

- [Python 3.15 Standard Library — datetime](https://docs.python.org/3.15/library/datetime.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — zoneinfo](https://docs.python.org/3.15/library/zoneinfo.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — time (`monotonic`, `perf_counter`)](https://docs.python.org/3.15/library/time.html#time.monotonic)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — decimal](https://docs.python.org/3.15/library/decimal.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 是否存在无 `tz` 参数的 `datetime.now()` 或已废弃的 `datetime.utcnow()` 用于持久化或跨服务传输？
2. 超时截止判断和耗时统计是否使用了 `time.monotonic()` / `time.perf_counter()` 而非 `time.time()`？
3. 金额与费率计算中是否任何环节经过了 `float` 或 `Decimal(float_value)`？
4. 是否显式指定了符合业务合同的舍入模式与舍入时机，还是依赖了默认 `round()` 或全局 `decimal.getcontext()`？
5. 在 Windows 环境使用 `ZoneInfo` 时，是否核对过 IANA 时区数据源（`tzdata`）依赖？

---

## 补充：常用写法与取舍

时区问题大多出在混用：服务器一个时区、容器一个、用户一个，内部还存本地时间，对账时怎么都对不上。内部统一带时区 UTC 存储和计算，本地时区只出现在输入解析和展示两个边界。转换用 `zoneinfo` 按 IANA 名称，别拿固定 +08:00 冒充时区——国内没有夏令时看似没事，一接海外业务就翻车：比如纽约 11 月初回拨那天，凌晨 1 点半会出现两次，固定偏移分不清是哪一次，定时任务可能重复跑或漏跑。

UTC 存内部也有不便：查库时看到的时间和业务人员的直觉差几小时，日报按自然日分组还得把业务时区带上，所以时区来源要写在边界代码里、别散落各处。还有一类根本不该转换：生日、账期、合同生效日这种纯日期，硬套时区反而会因为转换挪到前一天。先分清存的是「时刻」还是「日期」，再谈时区。

相关正式规则：[PY-TIM-002](../rules/PY-TIM-002.md)。
