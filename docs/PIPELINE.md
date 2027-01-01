# 数据处理流水线

```text
Source manifest
    ↓ 固定输入版本与授权门禁
Ingestion
    ↓ 原始格式解析
Parsing
    ↓ 规范化与结构校验
Normalization
    ↓ 精确去重并保留来源
Deduplication
    ↓ 合并、补充、分类
Enrichment / Classification
    ↓ 冲突识别与人工修正
Conflict Review / Overrides
    ↓ 质量审计
Validation & Reports
    ↓
Versioned Database Snapshot + Manifest
    ↓
Rules
```

## 失败保护

所有阶段输出到临时构建目录。阶段失败、强制校验失败或授权门禁失败时，构建标记为失败，不替换最后有效数据库版本。

## 可复现性

每次构建记录 Source manifest、schema 版本、处理配置版本、工具版本和构建时间。相同固定输入与配置应产生可解释且可比较的结果。


## 许可义务传递

Ingestion 阶段必须同时读取 Source Catalog 与 file-level manifest；Parsing / Normalization / Deduplication 不得丢弃 source snapshot、content hash、record locator 或 obligation references。Database snapshot manifest 应列出全部输入来源和许可义务，并生成机器可检查的 obligation coverage report。任何未解析的义务、来源状态 review/restricted/blocked、或 provenance 缺失，都必须阻断默认公开构建，而不是只产生 warning。


## 自动化 Manifest / 许可门禁（Schema 1.0.0）

- Schema：schemas/database-input-manifest.schema.json。
- 校验器：tools/validate_database_manifest.py，先执行 JSON Schema Draft 2020-12 校验，再执行跨对象语义校验。
- 单元测试：python -m unittest discover -s tests -v。
- 本地校验示例：python tools/validate_database_manifest.py tests/fixtures/database_manifest_internal_review.json。
- CI：.github/workflows/validate-database-manifest.yml，在 schema、工具、测试或依赖变更时执行。
- 公开构建不仅检查 snapshot 许可状态和公开分发开关，还要求每个 obligation coverage 存在、状态非 pending 且具有 evidence_ref。
- 每条记录必须携带其来源快照的全部 obligation IDs，防止去重或合并时静默丢弃许可义务。

当前仅有合成 fixture；CI 结果以 GitHub Actions 实际运行记录为准。DB-IP fixture 的履约证据路径是测试数据，不可作为真实客户端或网页已完成履约的证明。

## GeoSite 标签元数据索引阶段（新增）

在规则内容 Parsing 前新增 Label Index Ingestion：从 Source file-level manifests 读取固定版本文件路径、Git blob SHA、许可状态和 provenance，建立 metadata-only 标签索引。此阶段只登记标签名称、属性变体和 generator-config-key，不声称已下载或解析规则内容。

- Schema：`schemas/geosite-label-index.schema.json`。
- Validator：`tools/validate_geosite_label_index.py`。
- CLI：`python tools/validate_geosite_label_index.py tests/fixtures/geosite_label_index.json`。
- 所有记录 `public_export_allowed=false`；标签目录不能直接作为 Rules 分发输入。
- 下一阶段再实现 Source manifest ingestion，验证索引记录中的 source_id、commit、path、blob SHA 和 license status 与 Source 实际清单一致。



## Source GeoSite file-level manifest ingestion（初版）

- 工具：`tools/import_source_geosite_labels.py`。
- 输入为 Source `build_file_manifest.py` 生成的 JSONL；输出通过 `geosite-label-index.schema.json` 与语义 validator。
- 目前只解析文件路径命名：v2fly `data/<label>` 与 sing-geosite `geosite-<label>[@attribute].srs`。不解析 SRS 二进制内容。
- 未支持的 GeoSite source_id 会明确输出 SKIP；不将 review 来源或 generator-config 自动转成基础标签。
- approved-with-obligations 缺少稳定 obligation IDs 时失败关闭；内容未采集时不填充内容 SHA256。
- CI 已运行 CLI，导入 2 条支持记录并跳过 1 条 xishang review fixture；Source 已发布不可变 commit-scoped Raw JSONL；Database Run 52976238093 已实际导入 5,636 条标签元数据（v2fly 1,572、sing stable 2,032、sing unstable 2,032），并生成 artifact 18333947250。仍未解析域名规则内容，所有内容 SHA256 为空，公开导出关闭。

## 内部生产 Snapshot 阶段（阶段 1 已落地）

在 Validation & Reports 之后、Rules 之前，新增内部生产 snapshot 阶段（仅 v2fly MIT + ipverse 四产品 CC0；sing review 数据不进入）：

- 构建器：`tools/build_internal_snapshot.py`，子进程依次调用 parse_v2fly → validate_geosite_rule_records → expand_v2fly → canonicalize（v2fly-only，不传 `--sing`）→ validate_geosite_canonical_candidates → parse_ipverse（四产品）；六来源 upstream pin 写死在构建器常量，漂移即拒绝，变更 pin 须走 PR。
- 契约：`schemas/internal-snapshot-manifest.schema.json` + `tools/validate_internal_snapshot.py`。manifest 中 `publication_target` const `internal`、`public_export` const `false`；登记固定 Source/Database commit、六来源 license、每数据文件 record_count/size_bytes/sha256、counts、excluded_from_client 与生成命令。开启公开导出必须升 schema 版本并经用户单独决策，不能改 flag。
- 发布语义：staging 目录构建、manifest 最后写、全量校验通过后原子 rename 发布、`current` 符号链接原子切换、保留最近 2 版；任一步失败保留上一版且 `current` 不动。构建目录不得放在 /tmp（tmpfs 容量不足），启动做空间预检。
- 数据不进 Git：snapshot 约 1.35GB 未压缩，只提交 manifest 副本 `reports/internal-snapshot-manifest.json` 供审计。首个全量 snapshot build_id `20270101-4e4359531611fc91`，计数零偏差（v2fly canonical 122,085；ipverse 规范化 1,701,814；1,828,696 = 1,701,814 + 126,882 为 as.json 未规范化口径差）。
- Rules handoff：Rules 适配层以 manifest 为门禁消费 snapshot，生成 internal Egern 产物（3,433 个 YAML（geosite base 1,858、attribute 变体 607、rir-country 470、network-registration-country 496、asn 2），YAML 值合计 1,306,659；excluded asn-origin-prefix 528,156、country-metadata 491；无 geoip_set 文件；两次生成 3,436 个文件（含 INTERNAL_ONLY 与两份 manifest）逐文件 sha256 一致；独立复算（不复用 renderer 分组代码）与产物逐文件值集合精确匹配）；产物不公开、未 App 真机实测。
- 遗留：CI workflow 构建 snapshot 并上传 artifact（设计 PR-4）因 GitHub App 缺 workflows 写权限（403）未完成。

## Mapping 治理与内部合并 Snapshot（阶段 2 已落地，2027-01-02 状态）

- mapping 候选 2,032 项经 semantic-signature/2 重新分类与分批批准：active 1,987（exact-set 1,465、attribute-subset 19、P1 430、P2 48、P3 25）、pending 45（P2 TLD 集 6、P3 37、P4 2）；分类经第二实现独立审计逐项一致，公开树只保留计数/哈希/摘要，逐项明细内部存储。
- 内部合并 snapshot 190,553 条（canonical 251,107 − 去重 60,554），build_id `20270101-4f7d51d50c0cf45b`（version-correspondence/1），`public_export=false`，只存内部、不进 Git。批准不等于许可证放行：sing 侧 license_status=review、public_export_allowed=false 不变，合并产物不进入公开分发。
- Rules 阶段 3/4 九客户端内部适配已完成（消费 approved 基础 snapshot）；公开导出保持关闭，开启须用户单独批准。

## china-list 类别阶段（2027-01-02 新增）

用户批准新增 `china-list` 类别、WTFPL 仅对 felixonmars/dnsmasq-china-list
放行。解析器 `tools/parse_china_list.py` 把
`accelerated-domains.china.conf` 的 `server=/<domain>/<resolver>` 行解析为
`domain_suffix` 规则（类别 `china-list`，与 cn/geolocation-cn 明确区分、
永不合并），经 `schemas/china-list-rule-record.schema.json` 校验后由
`canonicalize_geosite_candidates.py --china-list` 独立去重，产物
`geosite/china-list-canonical.jsonl` 并入内部 snapshot（manifest schema
1.1.0、六来源 allowlist、`counts.china_list` 勾稽、WTFPL 仅此来源门禁）。
pin `1353593d…` 逐条对账：107,651 行 = 6 注释 + 107,645 解析 =
107,645 唯一 = 107,645 canonical，重复 0。接口约定与底线见
`docs/CHINA_LIST.md`；canonical-full（mapping evidence）不含 china-list。
