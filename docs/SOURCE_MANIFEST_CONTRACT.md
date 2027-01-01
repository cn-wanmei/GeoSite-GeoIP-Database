# Source Manifest 输入契约

Database 只接受 Source 提供的 file-level Manifest，不直接跟随上游浮动分支。

## 必须消费的字段
- `schema_version`、`source_id`、`dataset_kind`
- `upstream.repository/web_url/ref_type/ref_name/commit_sha/source_path`
- `snapshot.immutable/captured_at/tree_or_blob_sha/etag/last_modified`
- `artifact.sha256/sha256_status/content_retention`
- `provenance[]`
- `license_review.status/evidence_urls/obligations`
- `collection_policy.fetch_allowed/retain_allowed/public_distribution_allowed/retention_days`

## Git 与非 Git 来源
- Git 上游必须绑定 commit SHA、原始路径和 blob SHA。
- 非 Git 官方 Feed 使用 `ref_type=live-feed` 或 `url`，commit SHA/tree SHA 可为 null；必须记录 captured_at，并在实际获取内容后计算 SHA256。
- ETag、Last-Modified 可作为辅助快照证据，但不能替代实际内容 SHA256。
- 非 Git Feed 在许可证仍为 review 时只能登记来源元数据，不得自动抓取、留存或公开。

## 数据准入
1. `review`、`restricted`、`blocked` 数据不得进入默认 Database 可分发视图。
2. `approved-with-obligations` 必须保留署名、回链、ShareAlike、下游条款和时间限制；缺少履行条件时降级为不可发布。
3. 多源合并结果必须记录所有输入 source_id；其中任何一个输入未放行，合并结果整体不得放行。
4. 数据库规范化不得覆盖原始标签、原始内容哈希和来源记录。
5. GeoLite2 需要单独处理删除期限，不得进入永久历史数据库快照。
6. Source Manifest schema 版本变化时，Database 必须显式迁移并记录兼容性测试。

## 当前状态
契约文档已建立；parser、schema validator、数据库表和 CI 门禁尚未实现。Source 的 source-level catalog 不可当作 file-level 数据输入。

## 当前许可证政策版本指针（2027-01-01）

Source 的不可变 file-level manifest 现采用双重版本身份：
- 数据快照身份：`source_id` + `upstream.commit_sha`。
- 许可政策身份：`policy_revision`，由 `license_review`、`collection_policy` 和 license status tags 规范化计算。
- 不可变 manifest 文件名：`source_id@commit.policy-<revision>.jsonl`。
- Source `manifests/generated/geosite/license-policy-index.json` 是当前有效政策指针，包含 source_id、upstream_commit、policy_revision、manifest_path、license_status、public_distribution_allowed。

**Database 消费强制规则：**
1. 不能仅按 source_id + commit 读取历史 manifest；必须先读取 current license-policy-index 并按 manifest_path 定位。
2. 必须验证 manifest 文件中的每条记录 source_id、upstream.commit_sha、license_review.status 与 collection_policy.public_distribution_allowed 和 index 一致。
3. index 指向 review / restricted / blocked 时，即使历史不可变 manifest 仍保留 approved，也必须按 index 当前状态拒绝默认视图和公开导出。
4. policy revision 变化只创建新的不可变 manifest；历史文件保留作审计证据，不代表当前授权。
5. 当前 Database 对 policy index 的机器校验尚未实现；在该校验落地前，sing-geosite 历史 approved manifest 一律按 review 隔离，不得用于公开导出。
