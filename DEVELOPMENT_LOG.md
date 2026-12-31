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
