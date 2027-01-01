# build_id / 版本对应统一（version-correspondence/1）

日期：2027-01-02。实现：`tools/version_correspondence.py`；schema：
`schemas/version-correspondence.schema.json`（通用块）与
`schemas/geosite-merged-internal-snapshot-manifest.schema.json`（1.1.0）；
校验：`tools/audit_cross_repo_reconciliation.py`。本文解决跨仓审计记录的
两个对应缺口：merged manifest 无自身 build_id、Rules product-manifest
未内嵌仓库提交。底线不变：公开导出关闭，sing `license_status=review`
隔离；本契约不授权任何公开分发。

## 统一字段

每种产物 manifest（基础 snapshot / merged snapshot / Rules 客户端产物）
统一携带（或按下方 legacy 口径对应）同一形状的块：

```json
"version_correspondence": {
  "contract_version": "version-correspondence/1",
  "artifact_kind": "base-snapshot | merged-snapshot | rules-product",
  "build_id": "YYYYMMDD-<16 hex>",
  "snapshot_manifest_sha256": "<基础 snapshot manifest 的 SHA256>",
  "source_repository":   {"repository": "cn-wanmei/GeoSite-GeoIP-Source",   "commit_sha": "<40 hex>"},
  "database_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Database", "commit_sha": "<40 hex>"},
  "rules_repository":    {"repository": "cn-wanmei/GeoSite-GeoIP-Rules",    "commit_sha": "<40 hex>"} ,
  "renderer_version": "<渲染器/客户端固定版本字符串>"
}
```

语义（不自引用、不虚报）：

- `source_repository` / `database_repository` 是基础
  internal-production snapshot manifest 中绑定的来源（provenance）提交。
  产物无法内嵌引入其构建代码的那个 PR 的合并提交，构建器身份由
  `contract_version` + 内容派生的 `build_id` 标识。
- `rules_repository` 是渲染时检出的 Rules 仓库提交（渲染前已知，内嵌
  精确）；`renderer_version` 是产物所针对的固定客户端/渲染器版本
  （如 `mihomo v1.19.36`、`sing-box 1.14.13`）。两者仅
  `rules-product` 必填，snapshot 类产物必须为 `null`。
- `snapshot_manifest_sha256` 绑定基础 snapshot manifest 文件哈希；
  基础 snapshot 自身的该字段只能由 correspondence 报告回填（文件无法
  内嵌自身哈希），其 manifest 已有统一格式 `build_id` 与双仓提交。

## build_id 派生

统一格式 `YYYYMMDD-<16 hex>`。日期前缀继承基础 snapshot build_id；
后缀为 SHA256（canonical JSON：contract_version + artifact_kind +
base_build_id + 输入绑定哈希/计数）的前 16 hex。相同输入重建得到相同
build_id，任一输入漂移即改变。merged 的输入绑定为 canonical / evidence /
registry 哈希与 approved / dropped / merged 计数。

## 落地状态（2027-01-02）

- merged snapshot：manifest 升至 schema 1.1.0，新增自身
  `build_id=20270101-4f7d51d50c0cf45b`（基础
  `20270101-4e4359531611fc91`）与 version-correspondence/1 块
  （snapshot_manifest_sha256 `e30ed882…`、Source `750735a8…`、
  Database `4d4da8bb…`，rules/renderer 为 null）；数据文件逐字节不变
  （merged-canonical `02116ece…`、alias `b3300c49…`，190,553 条），
  manifest SHA256 更新为 `d146ce11…`。审计
  `merged.build_id_and_version_correspondence` 复算派生并严格校验块，
  旧版无 build_id 的 merged manifest 将 fail-closed，须用当前 builder
  重建。builder 新增 `--base-snapshot-manifest-sha256` /
  `--source-commit` / `--database-commit` 参数。
- Rules 产物：契约已定版并由 Database 审计校验——product-manifest
  内嵌块时严格校验（artifact_kind、build_id 与基础 snapshot 一致、
  snapshot_manifest_sha256、双仓 provenance、Rules 仓库名与提交格式、
  renderer_version 非空），非法块使审计失败；契约落地前构建的存量
  产物（Mihomo/sing-box/Egern 现有内部产物）无此块，审计如实记为
  `legacy-gap` 并继续以 correspondence JSON 的 product_build_commit +
  build_id/哈希链对应，绝不冒充已绑定。Rules 渲染侧下次改动时按本
  契约内嵌块即可转 `bound`，无需改 Database 审计。
- correspondence 摘要
  `reports/cross-repo-reconciliation/version-correspondence.json` 已刷新
  至当前状态（active 1,987 / pending 45、merged 新哈希与 build_id、
  三仓审计时 main），`expect` 含 merged_build_id 与 contract_version，
  审计逐项核对。

## 校验测试

`tests/test_classification_audit_buildid.py`：build_id 派生确定性与内容
绑定、rules-product 块合法/缺字段、snapshot 块 renderer 必须 null、
schema 接受/拒绝、跨仓审计对 Rules 产物 bound / legacy-gap / invalid
三态。跨仓审计全量 43 项检查通过（含新增 merged 契约与三客户端
契约记录），四棵内部产物树反向扫描均 reject。
