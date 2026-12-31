# 开发日志

## 2026-12-31：仓库初始化
- 创建并核验 `cn-wanmei/GeoSite-GeoIP-Database`，Public，默认分支 main。
- 初始化 README、开发规划、开发日志、数据模型和处理流程文档。
- 尚未实现 parser、normalizer、去重、冲突处理或数据库构建。

## 2026-12-31：上游审查依赖同步
- 明确 Database 必须消费 Source 固定版本的 manifest，而不是直接抓取浮动分支。
- GeoSite 同名规则不能覆盖；sing 属性变体必须保留原始标签、属性和 provenance。
- GeoIP 聚合数据存在多种第三方输入，不能按单一聚合仓库 LICENSE 推断所有数据可分发。

## 2026-12-31：Source Manifest 输入契约
### 本次目标
建立 Database 对 Source file-level manifest 的输入要求和准入门禁。

### 实际变更
新增 `docs/SOURCE_MANIFEST_CONTRACT.md`，要求 Database 消费：
- 固定 upstream commit、原始路径和 blob/tree SHA；
- Source 计算的 SHA256 和内容留存策略；
- 完整 provenance 输入关系；
- license_review 状态、证据和义务；
- collection_policy 的获取、留存、公开分发和期限字段。

### 数据准入规则
- review/restricted/blocked 不得进入默认可分发视图。
- approved-with-obligations 必须履行署名、回链、ShareAlike、下游合同和时间限制。
- 混合数据中任何未放行输入都会阻止整体发布。
- GeoLite2 不得进入永久历史数据库快照。

### 验证结果
新增文件已写入并通过 GitHub Tree 回读验证。当前仅完成契约文档，schema validator、数据模型、parser、数据库表、质量门禁和 CI 均未实现。

### 下一步
Source 的 file-level manifest 和 schema validator 完成后，建立 Database schema、来源关联表、许可约束表及最小解析流水线。
