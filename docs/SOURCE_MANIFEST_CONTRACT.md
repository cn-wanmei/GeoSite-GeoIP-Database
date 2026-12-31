# Source Manifest 输入契约

Database 只接受 Source 提供的 file-level Manifest，不直接跟随上游浮动分支。

## 必须消费的字段

- `schema_version`、`source_id`、`dataset_kind`
- `upstream.repository/ref_name/commit_sha/source_path`
- `snapshot.tree_or_blob_sha/captured_at`
- `artifact.sha256/sha256_status/content_retention`
- `provenance[]`
- `license_review.status/evidence_urls/obligations`
- `collection_policy.fetch_allowed/retain_allowed/public_distribution_allowed/retention_days`

## 数据准入

1. `review`、`restricted`、`blocked` 数据不得进入默认 Database 可分发视图。
2. `approved-with-obligations` 必须保留署名、回链、ShareAlike、下游条款和时间限制；缺少履行条件时降级为不可发布。
3. 多源合并结果必须记录所有输入 source_id；其中任何一个输入未放行，合并结果整体不得放行。
4. 数据库规范化不得覆盖原始标签、原始内容哈希和来源记录。
5. GeoLite2 需要单独处理删除期限，不得进入永久历史数据库快照。
6. Source Manifest schema 版本变化时，Database 必须显式迁移并记录兼容性测试。

## 当前状态

契约文档已建立；parser、schema validator、数据库表和 CI 门禁尚未实现。Source 的 source-level catalog 不可当作 file-level 数据输入。
