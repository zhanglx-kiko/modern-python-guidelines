# 变更记录

手册版本由 [HANDBOOK_VERSION](./HANDBOOK_VERSION) 指定。是否已发布及发布时间以 [GitHub Release](https://github.com/zhanglx-kiko/modern-python-guidelines/releases) 记录为准。发布前按[发布清单](./RELEASE.md)核对候选提交、材料来源与校验值。

## Unreleased

- 明确完整 Python 工程手册的定位，补充按日常问题查阅章节、设计取舍和验证方法的入口。
- 离线评测样本补齐同版正式规则源，可在样本内独立复核路由和单条提取。客户端发现记录与四题只读审核分开核验。
- `route-benchmark` 单列固定回归集的命中、召回、误报和三种读取方式的字节对照。未参与调词的新题单独评测。
- AI 按 `fast-path`、`standard`、`high-risk` 分级并核对版本策略。允许执行时优先用 `route.py` 路由、按需用 `rule.py` 提取。脚本受限时用路由卡和主题切片，高风险任务还须核对完整规则元数据。
- 扩展 Python 验证矩阵，加入 3.12、3.13、3.14 自由线程构建及 macOS 作业。增加线程竞争和 GIL 状态核验。
- 根仓按源码位置核对闭包捕获、异常转换、无时区调用及通配符导入。重复诊断不能代替缺失位置。
- 增加[框架与数据库集成套件](./integrations/README.md)，单独验证 HTTP 契约、事务回滚、约束及并发结果。
- 增加[离线评测](./ai/evaluation.md)的样本准备与评分命令，区分显式阅读、自动发现和回答质量。
- 文档站增加框架验证入口和项目图标，检查子路径下的资源与搜索索引。

## 1.0.0

- **首版范围**。手册包含 24 章、33 条正式规则，采用 [Apache License 2.0](./LICENSE)，对应标签为 `v1.0.0`。
- **阅读与查证**。按[角色和任务](./handbook/README.md)进入 24 章，按规则 ID 查看中文条款、适用范围、例外、正反例与测试。可用[英文速查](./generated/rules.en.md)和[结构化索引](./generated/rules.json)定位原文。
- **AI 编码与只读审查**。新建与已有仓库可按[接入指南](./ai/README.md)选用四种常驻模板之一，结合完整 Skill、11 类任务与 4 道离线评测。分发包附文件清单与校验值。
- **验证与站点**。使用[隔离环境](./CONTRIBUTING.md)核对示例行为、诊断和版本一致性，在[本地文档站](./site/README.md)检查双语导航、规则深链与搜索索引。
