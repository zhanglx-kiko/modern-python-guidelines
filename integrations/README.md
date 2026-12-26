# 框架与关系型数据库集成验证

从仓库根目录运行。这里验证第 21 章的部分框架行为，以及订单更新、事务和唯一约束的实际效果。测试使用独立环境，不修改手册根目录的依赖与锁。`python -m tools.verify` 不会代跑本组测试。

## 复现

准备 uv 0.13.15、CPython 3.14.11 正式版和一个未占用的虚拟环境目录。运行全部测试时，需要本地 Linux 容器引擎、Docker CLI 以及预先取得的 `mysql:8.4.11` 和 `postgres:16-alpine` 镜像。仅运行 Django 时可省略 Docker。首次同步依赖需要访问 PyPI 或使用已备好的受控缓存。

以下命令适用于 PowerShell 7。`uv` 应解析到受控版本。已有缓存时可给 `uv pip sync` 追加 `--offline`。其他平台的虚拟环境解释器位于 `bin/python`，运行结果须在各平台分别确认。

```powershell
$ErrorActionPreference = 'Stop'
$env:UV_CACHE_DIR = Join-Path (Get-Location) 'target/integration-cache'
$venv = 'target/integration-venv'
if (Test-Path -LiteralPath $venv) { throw '请选择空闲的新目录' }
uv venv --no-project --no-python-downloads --python 3.14.11 $venv
if ($LASTEXITCODE) { throw '请检查解释器和 uv 版本' }
$python = Join-Path $venv 'Scripts/python.exe'
uv pip sync --python $python --only-binary :all: --require-hashes --strict integrations/requirements.txt
if ($LASTEXITCODE) { throw '独立依赖同步失败' }
& $python -B -X utf8 -m integrations all
if ($LASTEXITCODE) { throw "集成验证未通过，退出码 $LASTEXITCODE" }
```

将 `all` 换成 `django`、`mysql` 或 `postgres` 可单独复现。入口检查隔离解释器、正式补丁版本、断言开关和锁内包版本。退出码 0 表示所选测试实际执行完毕。退出码 2 表示参数错误或环境预检未通过。测试错误、镜像缺失、数据库启动失败或容器清理未确认时返回 1。部分套件通过不能代替其余套件的结果。

## 验收条件

- [Django](./check_django.py) 用异步测试客户端调用视图，借助 `sync_to_async` 执行同步事务，再用 `aget` 读取。第二个请求先插入新行，再触发重复主键。独立 SQLite 连接只能读到第一次请求的两行。额外检查查询集求值次数和异步上下文中误用同步 ORM 的异常。
- [FastAPI 路由](./orders.py) 通过 HTTPX 的 ASGI 内存传输调用，复用手册中 `evaluate_order_update_request` 的规则判断。Pydantic 严格拒绝布尔、字符串、小数、越界箱数和多余字段。响应模型过滤内部字段。该样板假定已授权的单个调用者和已存在的订单，仅保留最后一次成功回执供重放。
- [两种数据库上的行为检查](./check_orders.py) 核对格式错误 400、条件失败 412、版本冲突 409、校验失败 422、同键同参重放和同键改量拒绝。两个会话读到同一版本后才允许竞争更新，只有一次更新和一条对应变更记录。另以两个独立事务并发插入同一主键，必须恰有一个提交、一个重复键错误。
- SQLAlchemy 分别在父表更新后触发外键和重复键错误。MySQL 错误码应为 1452 和 1062，PostgreSQL SQLSTATE 应为 23503 和 23505。每次失败后从新的物理连接读出完整订单和变更记录，核对前序修改已回滚。

[数据库启动器](./databases.py) 串行创建独立容器，拒绝外部连接串和远程 Docker 上下文，只绑定本机回环随机端口，数据目录使用临时内存文件系统。每次生成独立凭据，通过进程环境传入，不写进命令行或报告。可管理 Docker 的本机用户仍可访问容器配置，限在可信测试机使用。启动器不拉取镜像、不挂载宿主数据，退出时按本次容器完整 ID 和归属标签核对清理。主机中断后按输出的容器名、ID、`handbook.owner` 标签和端口重新核实，避免清理其他实例。不要公开容器环境、完整配置或未脱敏日志。

## 依赖与维护

[直接依赖](./requirements.in) 仅用于集成环境。FastAPI、Pydantic 和 SQLAlchemy 使用 MIT 许可，Django 与 HTTPX 使用 BSD-3-Clause，PyMySQL 使用 MIT，Psycopg 使用 LGPL-3.0-only。PyMySQL 的 RSA 额外依赖支持 MySQL 身份验证，Psycopg 的 binary 额外依赖提供 PostgreSQL 驱动二进制。框架、驱动和传递依赖均不进入 AI 分发包。若重新分发二进制文件需另核随包许可。

从 PyPI 核查发行元数据后，可用隔离环境重建[带摘要的锁文件](./requirements.txt)。只在有意更新依赖时运行下列命令，并核对版本、来源、许可证和差异，之后在新环境重跑全部三组测试。

```powershell
uv pip compile --python $python --only-binary :all: --generate-hashes --no-header --no-annotate --output-file integrations/requirements.txt integrations/requirements.in
```

参考 [FastAPI 异步调度](https://fastapi.tiangolo.com/async/)、[Pydantic 严格模式](https://docs.pydantic.dev/latest/concepts/strict_mode/)、[Django 异步支持](https://docs.djangoproject.com/en/6.1/topics/async/) 和 [SQLAlchemy 会话](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)。具体行为以所选版本和运行证据为准。

## 本次验证范围

2026-12-26 在 Windows 的 CPython 3.14.11 正式版中运行三个套件，使用 Django 6.1.4、FastAPI 0.163.2、Pydantic 2.14.4、SQLAlchemy 2.0.59、HTTPX 0.29.0、PyMySQL 1.2.4 和 Psycopg 3.3.11。Django 临时 SQLite 验证通过。MySQL 8.4.11 的 `REPEATABLE READ` 和 PostgreSQL 16.15 的 `READ COMMITTED` 均通过上述检查，容器和端口已回收。缺失框架依赖和关闭断言分别触发退出码 2。

这些结果限定于所列组合。镜像标签可能变化，复测时应记录实际服务端版本与隔离级别。尚未覆盖公网传输、业务鉴权、异步 SQLAlchemy 会话、其他隔离级别和生产迁移。
