# PY-DBT-005 缓存应有失效策略与容量上限，防穿透、击穿与雪崩

## 规则元数据

```toml
id = "PY-DBT-005"
title_zh = "缓存应有失效策略与容量上限，防穿透、击穿与雪崩"
title_en = "Caches Need Invalidation, Capacity Bounds, and Protection against Penetration, Stampede, and Avalanche"
level = "recommended"
level_zh = "推荐"
chapter_number = 16
chapter_zh = "第16章 数据库、事务与缓存一致性"
chapter_en = "Chapter 16 · Databases, Transactions, and Cache Consistency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "给热点数据加缓存的时候：进程内缓存、Redis 之类都算；强一致读要么不走缓存要么读穿透校验。"
applicability_en = "When caching hot data, in-process or Redis alike; strongly consistent reads skip cache or validate on read-through."
summary_en = "Set TTL with jitter, bound size, cache negative results briefly, and coalesce concurrent misses for hot keys."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具看不出热点键的并发回源压力、失效策略和业务新鲜度要求对不对得上。",
]
not_covered_en = [
  "Tools cannot see stampede pressure on hot keys or whether the invalidation policy matches freshness requirements.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "ttl_with_jitter"
description_zh = "ttl_with_jitter 把 TTL 向下抖动最多 20%，同批键错开过期，又不会活过新鲜度上限。"
description_en = "ttl_with_jitter jitters TTL downward by up to 20% so keys written together spread out without ever outliving the freshness bound."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "BoundedTtlCache"
description_zh = "容量有上限、空结果短缓存防穿透、热点键单飞合并回源。"
description_en = "Capacity-bounded cache with negative caching."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "ttl_fixed_unsafe"
description_zh = "ttl_fixed_unsafe 所有键同一个固定 TTL，批量预热后到点齐刷刷过期，回源瞬间打满数据库。"
description_en = "ttl_fixed_unsafe gives every key the same fixed TTL, so a warmed batch expires at once and stampedes the database."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "UnboundedCacheUnsafe"
description_zh = "无过期无容量，条目只进不出。"
description_en = "Counterexample for PY-DBT-005: no expiry, no capacity, no negative TTL."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_dbt_005_ttl_jitter_spreads_expiry"
description_zh = "多次取 TTL 得到多个不同值且都不超过基准值，反例永远返回同一个数，负基准被拒绝。"

[[sources]]
title = "凌霄版工程约定"
ref = "examples/patterns/extended_rules.py"
kind = "lingxiao-decision"
verified_date = "2026-12-27"
note_zh = "凌霄版约定：失效方式、容量上限、防穿透击穿雪崩三件套，是本手册给缓存的最低配置。"
[agent]
priority = 2
trigger_terms = ["第16章 数据库、事务与缓存一致性", "PY-DBT-005", "缓存应有失效策略与容量上限，防穿透、击穿与雪崩", "缓存失效", "缓存穿透", "缓存雪崩", "TTL 抖动", "cache stampede", "缓存老是不更新", "缓存一直是旧的", "stale cache", "cache invalidation", "缓存击穿", "缓存没过期时间", "热点 key 过期"]
preflight_zh = ["先定这份数据能旧多久：TTL 多长、主动失效还是版本键，强一致的直接别进缓存。", "缓存键带不带租户和版本维度、容量上限多少、满了淘汰谁，先写清再写代码。"]
required_evidence_zh = ["测试里同批写入的键过期时间是散开的，空结果有短缓存，热点键并发回源有锁或单飞合并。", "缓存不可用时降级回源而不是报错（强一致场景除外），命中率和容量有监控可看。"]
stop_conditions_zh = ["业务要求读到强一致数据又坚持要缓存加速时停下，先把一致性要求写明再选方案。"]
human_decision_zh = ["TTL 长短、容量上限、降级时宁可慢还是宁可错，由负责人结合业务容忍度拍板。"]
```

---

## 规则正文

**【推荐】** 缓存应有失效策略与容量上限，防穿透、击穿与雪崩。

1. 每份缓存写明失效方式：TTL、主动失效或版本键；不应使用无过期时间的进程内无界缓存。
2. TTL 加随机抖动防同批过期雪崩，抖动只向下（或以基准值为上限），别抖过新鲜度承诺；空结果短缓存防穿透；热点键并发回源用锁/单飞合并防击穿。基准 TTL 须为正数，负数和 0 直接拒绝。
3. 缓存键包含租户与版本维度，容量有上限并监控命中率；缓存不可用时降级回源而非报错（除强一致场景）。

---

## 设计理由

1. 无失效缓存把数据错误变成永久错误；无上限缓存把内存变成定时炸弹。
2. 穿透/击穿/雪崩是缓存层最常见的三类线上事故，都有成熟对策。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `ttl_fixed_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#ttl_fixed_unsafe -->
```python
def ttl_fixed_unsafe(base_seconds: int) -> float:
    """Counterexample for PY-DBT-005: identical TTLs expire together."""
    return float(base_seconds)
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#UnboundedCacheUnsafe -->
```python
class UnboundedCacheUnsafe:
    """Counterexample for PY-DBT-005: no expiry, no capacity, no negative TTL."""

    def __init__(self) -> None:
        self._entries: dict[str, object] = {}

    def get_or_load(self, key: str, load: object) -> object:
        assert callable(load)
        if key not in self._entries:
            self._entries[key] = load()
        return self._entries[key]

    def __len__(self) -> int:
        return len(self._entries)
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `ttl_with_jitter`）。

<!-- sync-code: examples/patterns/extended_rules.py#ttl_with_jitter -->
```python
def ttl_with_jitter(base_seconds: int, rand: random.Random) -> float:
    """TTL jittered downward by up to 20%. Ref: PY-DBT-005.

    Jitter only shortens the TTL, so a key never lives past the freshness
    bound that ``base_seconds`` promises, while keys written together
    still expire at spread-out times.
    """
    if type(base_seconds) is not int or base_seconds <= 0:
        raise ValueError("base_seconds must be a positive int")
    return base_seconds * rand.uniform(0.8, 1.0)
```

<!-- sync-code: examples/patterns/extended_rules.py#BoundedTtlCache -->
```python
class BoundedTtlCache:
    """Capacity-bounded cache with negative caching. Ref: PY-DBT-005.

    Positive entries live ``ttl`` seconds missing keys are
    remembered only briefly so a flood of lookups for absent data does
    not all fall through to the store, and the oldest entry is evicted
    once ``maxsize`` is reached. The clock is injected for tests.
    """

    def __init__(
        self,
        *,
        maxsize: int,
        ttl: float,
        negative_ttl: float,
        clock: Callable[[], float],
    ) -> None:
        if type(maxsize) is not int or maxsize <= 0:
            raise ValueError("maxsize must be a positive int")
        if ttl <= 0 or negative_ttl <= 0 or negative_ttl > ttl:
            raise ValueError("need 0 < negative_ttl <= ttl")
        self._maxsize = maxsize
        self._ttl = ttl
        self._negative_ttl = negative_ttl
        self._clock = clock
        self._entries: dict[str, tuple[object, float]] = {}
        self._lock = threading.Lock()

    def get_or_load(self, key: str, load: Callable[[], object]) -> object:
        """Return the cached value, loading once under the lock.

        Holding the lock across ``load`` is the single-flight part: a
        hot key expiring does not send every waiter to the store.
        ``None`` from ``load`` means "absent" and is cached briefly.
        """
        with self._lock:
            now = self._clock()
            hit = self._entries.get(key)
            if hit is not None and hit[1] > now:
                return hit[0]
            value = load()
            lifetime = self._negative_ttl if value is None else self._ttl
            self._entries.pop(key, None)
            while len(self._entries) >= self._maxsize:
                self._entries.pop(next(iter(self._entries)))
            self._entries[key] = (value, now + lifetime)
            return value

    def __len__(self) -> int:
        return len(self._entries)
```

---

## 适用边界与例外

1. 强一致读不走缓存或用读穿透校验，须写明一致性要求。
2. 进程内条目数有明确上限（如不超过数百条）且有重载机制的小字典缓存静态配置可无 TTL，但须有重载机制。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具看不出热点键的并发回源压力、失效策略和业务新鲜度要求对不对得上。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_dbt_005_ttl_jitter_spreads_expiry`：多次取 TTL 得到多个不同值且都不超过基准值，反例永远返回同一个数，负基准被拒绝。

---

## 权威来源

- [凌霄版工程约定](../../examples/patterns/extended_rules.py)（`lingxiao-decision`，2026-12-27 核验）
