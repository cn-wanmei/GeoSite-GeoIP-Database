# 统一数据模型草案

本文件定义数据模型原则。来源快照、记录 provenance 与义务覆盖的机器字段以 schemas/database-input-manifest.schema.json 1.0.0 为准；其他 GeoSite / GeoIP 业务记录字段仍待后续 schema 化。

## GeoSite 记录

建议包含：

- 稳定内部 ID、原始标签名、规范化标签键。
- 服务实体 ID、分类 ID、区域属性。
- 域名规则类型与原始规则值。
- 来源引用数组（source_id、snapshot_id、原始文件、原始行或记录定位）。
- 处理状态、冲突状态、人工修正引用。
- schema_version。

## GeoIP 记录

建议包含：

- 网络段（CIDR）及地址族。
- 国家/地区、ASN、组织名称和网络类型。
- 来源引用数组、采集版本和时间。
- 授权状态、置信度及冲突状态。
- schema_version。

## 来源追溯

标准化记录可以合并等价内容，但来源引用必须完整保留。来源引用不可只保留一个“主来源”而丢弃其余证据。

## 冲突策略

- 完全相同：可归并为一条标准化记录并合并 provenance。
- 语义相近但不等价：保留独立记录。
- 同一键值出现相互矛盾的分类或归属：生成冲突记录，等待策略或人工裁决。
- 人工 override 必须有理由、证据、创建时间和适用范围。


## 来源快照与许可义务模型（新增约束）

来源追溯不应只保存一个字符串 source_id。建议将来源快照建模为独立实体，并由每条规范化记录引用一个或多个来源快照：

- `source_id`：Source Catalog 中稳定的来源标识。
- `snapshot_id`：不可变快照标识。
- `source_manifest_id`：file-level manifest 的稳定引用。
- `source_url`：原始文件或 feed URL。
- `captured_at`：实际采集时间（UTC）。
- `content_sha256`：实际输入内容摘要；缺失时不得声称输入内容已固定。
- `record_locator`：原始文件路径、行号、JSON Pointer、记录键或 CIDR 等定位信息。
- `license_status`、`license_evidence_ref`：采集时采用的许可判定及证据版本。
- `attribution_text`、`license_url`、`obligation_ids`：需要下游履行的署名和许可义务。
- `retention_policy`、`delete_after`：若上游条款存在期限或删除义务，必须可机器检查。

### 许可义务不得在去重时丢失

- 合并相同 CIDR 或域名记录时，合并 provenance refs，而不是只保留“主来源”。
- 每个 provenance ref 独立携带其 source snapshot 和 obligation references。
- 多来源输入的许可义务按最严格的适用义务组合执行；不能因某个来源允许公开分发而覆盖另一个来源的限制。
- `review`、`restricted`、`blocked` 来源记录不得进入默认公开 Database snapshot。
- `approved-with-obligations` 必须携带完整义务记录；下游 Rules 必须能够验证每项义务是否已落实。

### DB-IP Lite 示例（仅作为字段约束）

Source 当前对 DB-IP Country Lite 标记为 `approved-with-obligations`，允许受控获取和保留，但公开分发仍关闭，直到下游全部格式落实署名义务。来源快照应携带：

- `attribution_text`: `IP Geolocation by DB-IP — https://db-ip.com`
- `license_url`: `https://creativecommons.org/licenses/by/4.0/`
- obligations：在数据使用/分发时署名并保留许可证与来源链接；Web 应用展示或使用数据库结果的页面提供 DB-IP 链接。

该示例不代表 Rules 已完成适配，也不代表仅添加 sidecar 文件就自动满足所有场景的 CC BY 4.0 义务。


## GeoSite 标签索引模型 1.0.0

GeoSite 标签元数据先独立建立 source label index，不与域名规则内容混为一张表。详细字段与状态见 `docs/GEOSITE_LABEL_INDEX.md` 和 `schemas/geosite-label-index.schema.json`。

- `base-label`：原始基础标签。
- `attribute-variant`：原始属性变体，分别保存 source_label、base_label、attribute。
- `generator-config-key`：生成器配置输出键，不等于上游基础标签或规则内容。
- `derived-label`：未来只有在存在构建证据时才建立。

每条记录保留 source_id、snapshot_id、upstream commit、source_path、Git blob SHA、内容 SHA256 状态和许可证据。未采集文件内容时 content_sha256 必须为 null。标签名相同不证明规则内容相同；规范化映射 approved 必须提供证据引用。

本版索引 Schema 固定 `public_export_allowed=false`，不包含域名规则内容。Source 的 review / restricted / blocked 来源继续隔离，MetaCubeX 配置键不得被当作可直接分发的域名规则。


## Matcher / attribute 来源语义约束（2027-01-01）

GeoSite canonical matcher 必须按来源区分映射：v2fly 的 `full` -> `domain`、`domain` -> `domain_suffix`；sing-box 的 `domain` -> `domain`、`domain_suffix` -> `domain_suffix`。两来源字段名相同不意味着语义相同，sing-box `domain` 不得降格为 `domain_suffix`。

`label_attribute`、`rule_attributes` 与 include 指令上的属性必须分层保存，不允许去重时静默折叠。详细规范与合并门禁见 `docs/GEOSITE_MATCHER_ATTRIBUTE_SEMANTICS.md`。


属性来源分层规范见 `docs/GEOSITE_ATTRIBUTE_SEMANTICS.md`；label_attribute、rule_attributes 与 include_chain.attributes 不得折叠。

## GeoIP Source Record Schema 1.0.0（2027-01-01）

机器规范见 `schemas/geoip-source-record.schema.json`，解析器见 `tools/parse_ipverse_geoip.py`。

| Source product | semantics | 主记录 | 语义边界 |
|---|---|---|---|
| ipverse/as-ip-blocks | `asn-origin-prefix` | ASN + IPv4/IPv6 prefix + ASN metadata | BGP/origin prefix，不等同于注册分配国家或实际用户位置 |
| ipverse/country-ip-blocks | `rir-delegated-country` | countryCode + delegationStatus + prefix | RIR allocation/delegation country |
| ipverse/geo-ip-blocks | `network-registration-country` | countryCode + prefix | network registration country，不是流量地理定位 |
| ipverse/as-metadata/as.csv | `asn-registration-metadata` | ASN + handle + description + country-code | ASN 注册元数据；不直接生成 prefix |

每条记录携带 source_id、product、repository、commit SHA、source_path、license 与 scope、captured_at、tree SHA、LICENSE/README SHA 证据、原始文件 Git blob SHA、SHA256 和 size。不同 product 即使 prefix 相同也保留独立 provenance 与 semantics，不在 ingestion 阶段跨产品合并。

as.json 当前仅验证原始文件完整性并保留；待 schema 和 CSV 一致性检查完成后再纳入标准化 ASN metadata。

## GeoIP 规范化存储布局（2027-01-01 更新）

为避免 170 万条 prefix / ASN metadata 记录重复存储相同的文件哈希与许可证证据，Database 将输入文件和标准化记录拆为两层：

- `*.source-files.jsonl`：一条 Source 原始文件一条记录，保留 source_file_id、source_id、product、repository、commit、source_path、Git blob SHA、SHA256、size、license/scope、captured_at、tree SHA、LICENSE/README hash。
- `*.records.jsonl`：每条规范化 prefix 或 ASN metadata 只保留确定性 `source_file_id`，并保留 product-specific semantics；不复制文件级 hash。
- `source-snapshots.json`：记录每个产品固定 commit/tree、许可证、数据文件数量、总字节、warning count、inventory 与 normalized records 文件名及实际处理数量。

Schema：`schemas/geoip-source-file.schema.json`、`schemas/geoip-source-record.schema.json`。Parser：`tools/parse_ipverse_geoip.py`。四产品小型端到端 fixture 已在 Run 53119444470 验证通过；尚未执行全量 Source 数据导入。

## GeoIP metadata record 语义补充（2027-01-01）

ipverse JSON 文件不仅包含 prefix arrays，还携带一条 ASN 或 country 级 metadata。Database 在每个结构化 JSON 中输出一条独立 metadata record，再输出 IPv4/IPv6 prefix records；TXT 替代文件只做 inventory 与 hash 校验，不生成重复 prefix。

| 产品 | metadata record semantics | prefix record semantics |
|---|---|---|
| as-ip-blocks | asn-origin-metadata | asn-origin-prefix |
| country-ip-blocks | rir-delegated-country-metadata | rir-delegated-country |
| geo-ip-blocks | network-registration-country-metadata | network-registration-country |
| as-metadata CSV | asn-registration-metadata | 不产生 prefix |

该拆分使 normalized record count 与 Source validation_record_count 对齐，同时不混淆 ASN metadata、RIR country、network registration country 和实际 IP geolocation。
