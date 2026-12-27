# PY-SEC-006 口令与令牌应使用专用哈希与密码学随机源，比较秘密用恒定时间比较

## 规则元数据

```toml
id = "PY-SEC-006"
title_zh = "口令与令牌应使用专用哈希与密码学随机源，比较秘密用恒定时间比较"
title_en = "Hash Passwords with Dedicated KDFs, Generate Tokens with secrets, Compare in Constant Time"
level = "mandatory"
level_zh = "强制"
chapter_number = 20
chapter_zh = "第20章 安全编码及配置管理"
chapter_en = "Chapter 20 · Secure Coding and Configuration Management"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Use hashlib.pbkdf2_hmac/scrypt or a password hashing library, secrets for tokens, and hmac.compare_digest for secret comparison."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "hash_password"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "hash_password_fast_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_sec_006_password_hash_and_token"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — hashlib / secrets"
url = "https://docs.python.org/3/library/hashlib.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 1
trigger_terms = ["PY-SEC-006", "口令与令牌应使用专用哈希与密码学随机源，比较秘密用恒定时间比较", "第20章 安全编码及配置管理", "密码哈希", "口令存储", "token 生成", "secrets 模块", "恒定时间比较", "password hashing", "密码怎么存", "密码明文存储", "bcrypt 哈希", "argon2 哈希", "compare_digest", "随机令牌生成"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 口令与令牌应使用专用哈希与密码学随机源，比较秘密用恒定时间比较。

1. 口令存储用专用慢哈希（`hashlib.pbkdf2_hmac`、`hashlib.scrypt` 或 argon2/bcrypt 库）加随机盐，禁止明文、禁止 MD5/SHA-256 等快速哈希直接存口令。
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
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)
```

---

## 适用边界与例外

1. 非秘密的随机抽样、测试数据可用 `random`；文件完整性校验可用快速哈希（目的不是抗爆破）。
2. 已有统一身份系统时口令哈希由其负责，本条约束自研存储与令牌生成。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_sec_006_password_hash_and_token` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — hashlib](https://docs.python.org/3/library/hashlib.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
- [Python Standard Library — secrets](https://docs.python.org/3/library/secrets.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
- [Python Standard Library — hmac.compare_digest](https://docs.python.org/3/library/hmac.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
