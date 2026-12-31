# 开发日志

## 2026-12-31：仓库初始化

### 本次目标
建立 Database 仓库根文档，固定处理边界和数据质量原则。

### 执行结果
- 已确认 `cn-wanmei/GeoSite-GeoIP-Database` 存在。
- 默认分支：`main`；可见性：Public。
- 当前连接具有 admin / push 权限。
- 仓库根目录此前为空。
- 已初始化项目说明、开发规划、开发日志、数据模型和处理流程文档。

### 成功项
基础文档初始化成功。

### 未完成项
尚未实现 parser、normalizer、deduplicator、conflict engine、数据库产物或 CI。

### 风险与处理
跨来源去重不得丢失来源关系；冲突必须进入审核；授权不明确的输入不得进入公开产物。

### 下一步
等待 Source 完成 P0 审查和 manifest 契约，再建立 schema 与最小可测试流水线。

## 2026-12-31：上游审查依赖同步

### 本次目标
同步 Source 首轮上游核验发现，明确 Database 的输入边界。

### 执行结果
- Source 已核验 v2fly GeoSite、sing-geosite（含 rule-set / rule-set-unstable）、MetaCubeX meta-rules-dat、MetaCubeX geo，以及 v2fly/geoip、Loyalsoldier/geoip、P3TERX GeoLite 镜像等候选来源。
- GeoSite 同名规则在不同上游之间不能覆盖；sing 属性变体需要保留原始标签与属性。
- GeoIP 聚合来源包含 DB-IP、MaxMind GeoLite2、China Operator IP、Tor、Cloudflare、Google、AWS、Fastly、Telegram 等不同输入，必须按来源拆分 provenance。
- 当前来源均未整体获批，Database 不得把 review 数据视为已授权输入。

### 成功项
已明确 Database 必须消费带有来源、commit、文件哈希和许可证状态的固定 manifest，而不是直接抓取浮动分支。

### 未完成项
尚未实现 schema、解析器、去重、冲突审计或数据库构建；P0 仍未完成。

### 下一步
等待 Source 发布稳定 manifest 契约；Database 再据此实现可追溯的数据模型和质量门禁。

## 2026-12-31：GeoIP 许可约束补充

### 本次目标
将第二轮 GeoIP 输入许可核验结果纳入 Database 数据准入规则。

### 执行结果
- DB-IP Lite 官方许可确认为 CC BY 4.0，允许在履行署名等义务后使用和再分发；付费数据库不适用此结论。
- MaxMind GeoLite2 EULA 要求向下游传递相同或实质相似义务，并在新版本发布后 30 天内销毁旧版本；与永久快照策略存在冲突，Source 已标记 restricted。
- China Operator IP 的仓库元数据为 MIT，但仍需记录 BGP/RIR 原始输入和生成 provenance。
- Tor、Cloudflare、Google、AWS、Fastly、Telegram 官方 Feed 暂列 review，不能只因公开端点而推断可再分发。

### 成功项
明确 Database 的数据准入状态必须支持 `approved-with-obligations`、`restricted` 和 `review`，并可表达到期销毁义务。

### 未完成项
尚未实现 schema 和自动化许可门禁；GeoIP 全量来源审查仍未完成。

### 下一步
设计可表达多源许可、署名、ShareAlike、下游条款、版本到期/销毁期限的 manifest 与数据库字段，再开始实现。
