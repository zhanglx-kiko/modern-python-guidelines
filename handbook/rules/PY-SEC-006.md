# PY-SEC-006 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较

## 规则元数据

```toml
id = "PY-SEC-006"
title_zh = "口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较"
title_en = "Hash Passwords with Dedicated KDFs, Generate Tokens with secrets, Compare in Constant Time"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "自研存口令、发令牌验证码会话 ID、比对签名的地方；已有统一身份系统管口令时，本条只管自研的那部分。"
applicability_en = "Home-grown password storage, token/OTP/session generation, and secret comparison; with a central IdP it covers only the home-grown parts."
summary_en = "Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具能拦 random 生成令牌这类字面写法，但迭代次数够不够、盐存没存对、旧哈希怎么迁移都得人判断。",
]
not_covered_en = [
  "Tools can flag random-based tokens, but iteration counts, salt storage, and legacy-hash migration need human judgment.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "hash_password"
description_zh = "hash_password 用 pbkdf2_hmac 跑 60 万轮加盐存口令，verify_password 用 compare_digest 比对，令牌走 secrets。"
description_en = "hash_password stores passwords via salted pbkdf2_hmac at 600k rounds, verify_password compares with compare_digest, tokens come from secrets."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "hash_password_new_salt"
description_zh = "hash_password_new_salt 用 secrets.token_bytes(16) 给每个口令生成独立盐，盐和摘要一起存。"
description_en = "hash_password_new_salt generates a per-password salt with secrets.token_bytes(16); store salt and digest together."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "verify_password"
description_zh = "verify_password 用 hmac.compare_digest 做恒定时间比对，空口令或空盐直接拒绝。"
description_en = "verify_password compares digests in constant time via hmac.compare_digest and rejects empty password or salt."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "hash_password_fast_unsafe"
description_zh = "hash_password_fast_unsafe 用无盐 SHA-256 存口令，算得快又可预计算，拖库后离线爆破几乎不设防。"
description_en = "hash_password_fast_unsafe stores passwords as unsalted SHA-256 — fast and precomputable, so a leaked DB cracks easily."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_006_password_hash_and_token"
description_zh = "对口令算对、错口令验不过、两次生成的令牌长度达标，并对照无盐快哈希同输入同输出的问题。"

[[sources]]
title = "Python Standard Library — hashlib"
url = "https://docs.python.org/3/library/hashlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "hashlib 文档：pbkdf2_hmac/scrypt 是口令专用慢哈希，快速哈希不适合存口令。"

[[sources]]
title = "Python Standard Library — secrets"
url = "https://docs.python.org/3/library/secrets.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "secrets 文档：令牌、盐这类不可预测随机值该用它生成，不用 random。"

[[sources]]
title = "Python Standard Library — hmac.compare_digest"
url = "https://docs.python.org/3/library/hmac.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "hmac 文档：compare_digest 做恒定时间比较，避免秘密比对的时序侧信道。"
[agent]
priority = 1
trigger_terms = ["第20章 安全编码及配置管理", "PY-SEC-006", "口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较", "密码哈希", "口令存储", "token 生成", "secrets 模块", "恒定时间比较", "password hashing", "密码怎么存", "密码明文存储", "bcrypt 哈希", "argon2 哈希", "compare_digest", "随机令牌生成"]
preflight_zh = ["先分清手里的是口令、令牌还是文件校验：口令要慢哈希加盐，令牌要 secrets，完整性校验才轮得到快哈希。", "存量口令现在是什么格式、登录时能不能顺手升级重哈希，先摸清再定迁移路径。"]
required_evidence_zh = ["库里存的是带盐的慢哈希串、看不到明文也看不到裸 SHA-256，测试里同一口令两次注册存出的值不一样。", "令牌生成和秘密比较的代码里分别是 secrets 与 compare_digest，搜不到 random 和 == 比秘密。"]
stop_conditions_zh = ["要动存量口令的哈希格式、或者迭代次数想调低保性能时停下，这类取舍先过安全评审。"]
human_decision_zh = ["慢哈希选 pbkdf2/scrypt 还是引 argon2、参数定多高，由负责人在安全与登录延迟之间拍板。"]
```

---

## 规则正文

**【强制】** 口令与令牌必须使用专用哈希与密码学随机源，比较秘密必须用恒定时间比较。

1. 口令存储用专用慢哈希（`hashlib.pbkdf2_hmac`、`hashlib.scrypt` 或 argon2/bcrypt 库）加随机盐，禁止明文、禁止 MD5/SHA-256 等快速哈希直接存口令。盐每个口令单独生成并和摘要一起存（正例 `hash_password_new_salt` 用 `secrets.token_bytes(16)` 生成盐），验证走 `verify_password`；空口令、空盐直接拒绝，别让没设防的输入混进来。
2. 令牌、验证码、会话 ID 用 `secrets` 模块生成，禁止 `random` 模块（可预测）。
3. 比较令牌、签名等秘密用 `hmac.compare_digest`，避免 `==` 的时序侧信道。

---

## 设计理由

1. 慢哈希抬高离线爆破成本，盐防彩虹表与跨用户预计算；快速哈希对口令几乎不设防。
2. `random` 是确定性 PRNG，种子或输出被观察后可预测后续令牌。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `hash_password_fast_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#hash_password_fast_unsafe -->
```python
def hash_password_fast_unsafe(password: str) -> str:
    """Counterexample for PY-SEC-006: fast unsalted hash for passwords."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `hash_password`）。

<!-- sync-code: examples/patterns/extended_rules.py#hash_password -->
```python
def hash_password(password: str, salt: bytes) -> bytes:
    """Hash a password with PBKDF2-HMAC-SHA256. Ref: PY-SEC-006."""
    if not password:
        raise ValueError("password must not be empty")
    if not salt:
        raise ValueError("salt must not be empty; generate one per password")
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)
```

盐生成与验证的入口：

<!-- sync-code: examples/patterns/extended_rules.py#hash_password_new_salt -->
```python
def hash_password_new_salt(password: str) -> tuple[bytes, bytes]:
    """Hash with a fresh random salt; store (salt, digest). Ref: PY-SEC-006."""
    salt = secrets.token_bytes(16)
    return salt, hash_password(password, salt)
```

<!-- sync-code: examples/patterns/extended_rules.py#verify_password -->
```python
def verify_password(password: str, salt: bytes, expected: bytes) -> bool:
    """Constant-time digest comparison. Ref: PY-SEC-006."""
    return hmac.compare_digest(hash_password(password, salt), expected)
```

---

## 适用边界与例外

1. 非秘密的随机抽样、测试数据可用 `random`；文件完整性校验可用快速哈希（目的不是抗爆破）。
2. 已有统一身份系统时口令哈希由其负责，本条约束自研存储与令牌生成。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具能拦 random 生成令牌这类字面写法，但迭代次数够不够、盐存没存对、旧哈希怎么迁移都得人判断。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_006_password_hash_and_token`：对口令算对、错口令验不过、两次生成的令牌长度达标，并对照无盐快哈希同输入同输出的问题。

---

## 权威来源

- [Python Standard Library — hashlib](https://docs.python.org/3/library/hashlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
- [Python Standard Library — secrets](https://docs.python.org/3/library/secrets.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
- [Python Standard Library — hmac.compare_digest](https://docs.python.org/3/library/hmac.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
