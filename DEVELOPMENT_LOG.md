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
- 新增 `docs/SOURCE_MANIFEST_CONTRACT.md`，规定 Database 必须消费 file-level manifest，记录 commit、路径、blob/tree SHA、SHA256、provenance、license_review 和 collection_policy。
- review/restricted/blocked 不得进入默认可分发视图；approved-with-obligations 必须履行所有义务。
- 混合数据中任何未放行输入都会阻止整体发布；GeoLite2 不得进入永久历史数据库快照。

## 2026-12-31：非 Git Feed 输入约束同步
- Source Manifest schema 已支持 `live-feed` / `url`，Git commit SHA 和 tree/blob SHA 对非 Git Feed 可为空，不得伪造版本号。
- 非 Git Feed 必须记录 captured_at；实际抓取后仍需计算内容 SHA256，ETag/Last-Modified 仅为辅助证据。
- Source Actions Run 52930595879 成功：16 项 catalog 校验通过，8 项测试通过。
- Database 当前仅定义输入契约，尚未消费真实 file-level manifest；schema validator、数据库表、parser、normalizer、冲突处理和 CI 均未实现。

### 下一步
Source 完成 file-level manifest 生成和固定版本采集 dry-run 后，Database 再实现 schema 兼容性校验、来源关联表、许可约束表和最小解析流水线。


## 2026-12-31：Database 许可义务与来源快照追溯设计补强

- 更新 `docs/DATA_MODEL.md`：增加 source snapshot 独立实体字段，包含 source_id、snapshot_id、file manifest、captured_at、content_sha256、record locator、license evidence、attribution、obligation refs 和 retention/delete policy。
- 明确记录去重合并时必须合并 provenance refs，不得丢弃来源义务；多来源按最严格义务组合。
- 以 DB-IP Lite 为字段示例：`IP Geolocation by DB-IP — https://db-ip.com`，CC BY 4.0 链接，以及 Web 展示/使用页面回链义务。说明仅有 sidecar 不自动代表所有场景均满足许可。
- 更新 `docs/PIPELINE.md`：要求 obligation coverage report，review/restricted/blocked、provenance 缺失或义务未解决时阻断公开构建。
- 更新 `DEVELOPMENT_PLAN.md` 和本日志。
- 本轮仅设计文档，无 Schema/代码/CI 变更；不得声称已实现数据库义务验证器。
- 本轮无执行错误。
- 后续：将设计转为版本化 JSON Schema、样例 fixture、校验器和单元测试；与 Source file-level manifest 字段对齐。
