# Database Input Manifest Schema 1.0.0

本文件说明 schemas/database-input-manifest.schema.json 的字段语义与校验边界。该契约用于 Database 内部构建输入及其来源追溯，不替代 Source 的上游 file-level manifest，也不代表任何来源获得新的许可。

## 顶层结构

- schema_version：固定为 1.0.0。
- build_id、generated_at：本次输入清单的标识与生成时间。
- publication_target：internal 或 public。公开目标触发额外许可门禁。
- source_snapshots：本次构建使用的不可变来源快照集合。
- records：标准化记录及其一条或多条 provenance 引用。
- obligation_coverage：每一项来源义务的履行状态与证据定位。

## 来源快照字段

每个 source snapshot 必须具有 source_id、snapshot_id、source_manifest_id、source_url、captured_at、content_sha256、许可状态与证据、义务数组、保留策略和公开分发开关。

snapshot_id 是来源版本标识；content_sha256 是实际内容摘要，两者不能互相替代。Git blob SHA 也不能当作 SHA-256。非 Git feed 不得伪造 commit SHA。

license_evidence_ref 应指向 Source 许可审查记录或书面许可证据。obligations 中的每项义务有稳定 obligation_id、描述及适用场景。

## Provenance 与去重

每条记录的 provenance 引用必须能解析到 (source_id, snapshot_id)。引用必须保留该快照的全部 obligation IDs；未知来源、未知义务或丢弃义务均校验失败。去重只能合并记录，不得丢弃 provenance。

## 公开发布门禁

publication_target=public 时：

1. 所有来源许可状态必须为 approved 或 approved-with-obligations。
2. 每个来源快照的 public_distribution_allowed 必须为 true。
3. 每个来源义务都必须有唯一 coverage 项；pending、缺失证据或未登记 coverage 均阻断发布。
4. review、restricted、blocked 永远不能通过公开目标校验。

DB-IP fixture 展示了 CC BY 4.0 attribution 与 Web 页面回链两项独立义务。fixture 中的 fulfilled 状态仅是合成测试数据，不是对真实 Rules 输出已履约的声明。

## 保留策略

- retain-immutable：允许按已审查政策保留不可变快照。
- temporary-processing-only：必须提供 delete_after。
- metadata-only：只保留来源元数据，不代表可保存原始内容。
- reference-only：仅保留引用信息。

## 本次实现范围

Schema、Python validator、合成 fixture、单元测试和 GitHub Actions workflow 已建立。当前尚未接入真实 Source file-level manifest 批量导入，也未实现数据库解析、规范化、去重或生产级 snapshot builder。