# GeoSite 标签索引模型 1.0.0

## 1. 目的与范围

本模型用于接收 Source 的 GeoSite 标签级元数据，先建立来源可追溯的标签目录，再逐步推进标签规范化、域名规则解析和跨源对齐。

本版本是 **metadata-only label index**，不是域名规则数据库，不包含完整域名列表，不生成客户端规则，也不授予任何公开分发权。

机器契约：
- Schema：`schemas/geosite-label-index.schema.json`
- Validator：`tools/validate_geosite_label_index.py`
- Fixture：`tests/fixtures/geosite_label_index.json`

## 2. 标签记录类型

| record_kind | 含义 | 例子 |
|---|---|---|
| base-label | 上游基础标签 | v2fly `google` |
| attribute-variant | 带属性的 sing-geosite 变体 | `google@ads` |
| generator-config-key | 生成器配置定义的输出键 | MetaCubeX `biliintl` |
| derived-label | 后续经规则和证据确认的派生标签 | 未来由多源规则组合得到 |

必须保留 source_label 原值。属性变体同时保存 base_label 和 attribute，不允许将 `google@ads` 静默折叠为 `google`。

## 3. 来源快照字段

每条标签记录绑定一个不可变上游文件定位：

- source_id：Source Catalog 中的稳定 ID。
- snapshot_id：不可变快照 ID。
- upstream_repository / upstream_commit：上游仓库和完整 40 位 commit。
- source_path：上游文件路径。
- git_blob_sha：上游 Git blob identity。
- content_sha256：实际文件内容 SHA256；未下载内容时必须为 null。
- content_state：not-collected、collected 或 derived。
- license_status / license_scope / license_evidence_refs：继承 Source 许可审查结果。

Git blob SHA 不能冒充内容 SHA256。当前标签索引 fixture 的 content_state 均为 not-collected，content_sha256 为 null。

## 4. 规范化映射

mapping.status 可为：
- not-applicable：配置键等非基础 GeoSite 标签对象，不参与标签映射。
- unmapped：尚未建立规范化关系。
- candidate：存在候选映射，尚未批准。
- approved：映射已批准，必须提供 normalized_label_id、normalized_label 和 evidence_refs。
- conflict：存在冲突，等待审查。

仅标签名称相同不能作为语义等价证据。跨源合并必须检查规则内容、属性、来源版本和适用范围。

## 5. 许可证与发布门禁

- 标签索引记录只用于内部目录和审计。
- Schema 将 public_export_allowed 固定为 false。
- generator-config-key 不得被当作域名规则内容公开导出。
- review / restricted / blocked 许可状态必须继续隔离。
- approved-with-obligations 必须保留 obligation IDs。
- 未来规则内容公开发布必须使用独立的规则数据模型，并重新执行 Source manifest 许可义务覆盖检查；不能修改本索引字段来绕过门禁。

## 6. 当前审计证据

Source 在固定 commit 下的名称审计结果：
- v2fly：1,572 个基础标签。
- sing-geosite stable / unstable：各 1,569 个基础标签、463 个属性变体。
- v2fly 独有：kingdee、nfnews、xinhua。
- sing 属性：cn、ads、telemetry、!cn。
- MetaCubeX 两份配置去重后 34 个键，其中 13 个未与 v2fly 标签同名。

完整报告见 Source 仓库 `reports/GEOSITE_LABEL_COVERAGE.md`。

## 7. 尚未实现

- Source file-level manifest 自动导入与 source snapshot 映射。
- [x] 已从 Source 固定 commit JSONL 导入 v2fly 1,572 条、sing stable 2,032 条、sing unstable 2,032 条，共 5,636 条 metadata-only 标签记录。
- SRS 内容解析、v2fly 域名规则解析、属性语义核验。
- 跨源内容去重、语义映射、冲突审查、人工 override。
- 生产数据库快照和 Rules 客户端分发。

本轮 3 条 fixture 仅用于验证基础标签、属性变体和生成器配置键三种记录形态，不代表全量索引已导入。


## 8. Source file-level manifest importer（初版）

- 工具：`tools/import_source_geosite_labels.py`。
- 输入：Source `build_file_manifest.py` 生成的 file-level JSONL（重复传入 `--input` 可组合多个 JSONL）。
- 输出：符合本 Schema 的 metadata-only label index JSON。
- 当前支持：v2fly `data/<label>` 基础标签；sing-geosite `geosite-<label>[@attribute].srs` 文件名和属性变体。
- 当前不支持：MetaCubeX generator-config-key、dnsmasq/GFWList/WindowsSpyBlocker 等非 GeoSite 标签文件、SRS 内容解析。遇到未支持 source_id 会打印 SKIP 并跳过，不会将其错误转为规则标签。
- 对 approved-with-obligations，如果 Source manifest 没有稳定 obligation IDs，导入会失败关闭；不能把自由文本义务描述伪造成 ID。
- CLI 示例：

```bash
python tools/import_source_geosite_labels.py \
  --input reports/file-manifests/geosite.v2fly.domain-list-community.jsonl \
  --input reports/file-manifests/geosite.sagernet.sing-geosite-stable.jsonl \
  --output reports/geosite-label-index.json
```

Source 已将固定 commit 的 file-level JSONL 发布到不可变 Raw 路径；Database Run 52976238093 成功下载并导入真实 5,636 条标签元数据，按来源计数 1,572 / 2,032 / 2,032。生成 artifact 18333947250（287,645 bytes，保留至 2027-03-31）。本次导入仍不包含域名规则内容，content_sha256 全部为空，public_export_allowed 全部为 false；这不是生产规则数据库。
