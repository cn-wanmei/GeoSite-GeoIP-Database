# GeoSite-GeoIP-Database

> 多源 GeoSite / GeoIP 规则解析、标准化、合并、分类与质量审计项目。

## 项目职责

Database 接收 Source 提供的固定版本输入，完成解析、规范化、去重、合并、补充、分类、冲突检测、人工修正和质量审计，为 Rules 输出统一、可追溯的数据模型。

## 核心原则

- 每条标准化记录必须保留来源追溯信息。
- 相同内容可以去重，但不得删除来源证据或来源许可义务。
- 不同来源发生冲突时进入冲突审查，不静默覆盖。
- GeoSite 与 GeoIP 分开处理。
- 未通过授权门禁的数据不得进入公开分发构建。

## 当前进度（历史里程碑，当前真值见文末「当前状态」）

- [x] 来源快照 / provenance / obligation coverage Schema 1.0.0、validator 与公开发布许可门禁。
- [x] GeoSite 标签索引 Schema 1.0.0、validator、合成 fixture 与全量 metadata-only 导入。
- [x] v2fly 固定版本全量规则解析：1,572 个文件、43,754 条原始规则记录；include graph 1,572 节点 / 1,836 边，0 missing / 0 cycles；选择性展开 125,286 contributions。
- [x] sing-geosite stable/unstable 全量解码：4,064 个 SRS、258,044 条规则；两个快照语义相同，但许可证状态现为 review，必须隔离公开输出。
- [x] MetaCubeX 配置依赖审计：36 个定义、34 个唯一键、4 include edges、0 unresolved；effective license approved 29 / review 7。
- [x] canonical candidates：383,330 输入 -> 251,107 canonical records，保留全部 provenance。
- [x] matcher 语义修复后重建 2,032 项队列：disjoint 24、exact-set 1,654、partial-overlap 354；旧 110 项 disjoint 队列作废。
- [x] 2,032/2,032 项来源级技术审计已并行完成；exact-set 22,725 组语义完全相同；partial-overlap 共同子集 92,766 条、v2fly residual 15,247 条、sing residual 11,988 条。
- [x] exact-set proposals 与 partial common/residual 已保真物化为可审查 artifact（当时全部 pending；现 active 2,005、pending 30，见文末当前状态）。
- [ ] sing-geosite GPL-3.0-or-later 对两个固定历史数据快照的适用范围仍待独立确认；Source 当前 license_status=review，旧 approved artifact 已作废，必须重建当前许可证证据。
- [x] include provenance 独立回查已完成（历史失败与修复见 DEVELOPMENT_LOG）。
- [x] 阶段 1 内部生产 snapshot 已本地全量生成（build_id `20270101-4e4359531611fc91`，`public_export=false`，数据不进 Git）；GeoIP 全量导入已跑通；Rules 已消费该 snapshot 生成 internal Egern 产物（未公开、未 App 真机实测）。CI snapshot artifact（设计 PR-4）因 GitHub App 缺 workflows 写权限（403）未完成，属阶段 1 遗留。

## GeoIP 输入状态

Source 已归档 ipverse 四个 CC0 产品共 294,806 个数据文件、172,032,760 bytes；Database 已完成正式导入与标准化并本地全量跑通：规范化记录 **1,701,814** 条（as-ip-blocks 625,935、as-metadata 126,882、country-ip-blocks 250,989、geo-ip-blocks 698,008），294,806 个文件逐文件 size/SHA256/Git blob SHA 校验通过。Source 校验记录数 1,828,696 与规范化数之差恰为 as.json 未规范化口径差：**1,828,696 = 1,701,814 + 126,882**（as.csv 与 as.json 为等价导出，parser 按设计只规范化 as.csv，as.json 仅 hash 校验并保留在 inventory，CSV parity 门禁其后已落地，见 DEVELOPMENT_LOG）。这不是数据缺失。

语义隔离保持：country-ip-blocks = RIR 注册国家、geo-ip-blocks = 网络注册国家、as-ip-blocks = ASN 起源前缀，均不冒充真实 IP 地理位置。DB-IP Country Lite 仍受 CC BY 4.0 署名义务约束，其他 review/restricted 来源继续隔离。

内部生产 snapshot 与内部合并 snapshot（185,655 条）已生成（见文末「当前状态」）；公开导出保持关闭，尚无公开正式数据库产物。

## GeoSite 处理报告

- [Canonical candidate snapshot](reports/GEOSITE_CANONICAL_CANDIDATE_SNAPSHOT.md)
- [Cross-source candidate audit](reports/GEOSITE_CROSS_SOURCE_CANDIDATE_AUDIT.md)
- [v2fly include expansion](reports/GEOSITE_V2FLY_INCLUDE_EXPANSION.md)
- [sing stable/unstable diff](reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md)

## 文档入口

- 开发规划：DEVELOPMENT_PLAN.md
- 开发日志：DEVELOPMENT_LOG.md
- 输入 Manifest Schema：docs/DATABASE_INPUT_MANIFEST_SCHEMA.md
- 统一数据模型：docs/DATA_MODEL.md
- GeoSite 标签索引：docs/GEOSITE_LABEL_INDEX.md
- 数据处理流水线：docs/PIPELINE.md

当前尚无公开正式数据库产物；内部 snapshot 仅供内部验证、不公开分发。测试中的 DB-IP 公开样例是合成数据，不代表真实数据分发已经获准；所有来源仍受 Source 许可状态约束。


## GeoSite 全量标签元数据导入报告

- [导入报告](reports/GEOSITE_LABEL_INDEX_IMPORT.md)
- [机器可读导入摘要](reports/geosite-label-index-import-summary.json)
- [GitHub Actions Run 52976238093](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/runs/52976238093)
- Artifact ID：18333947250（287,645 bytes，90 天保留）。


- [历史记录，已作废] mapping review queue 旧分层 exact-set 1,401、partial-overlap 521、disjoint 110（Run 53088664433）为 canonicalizer 把 sing `domain` 误映射为 `domain_suffix` 时期的产物，**已作废**；其后 /1 分层 exact-set 1,654、partial-overlap 354、disjoint 24 亦已被 semantic-signature/2 重新分类取代；当前真值见文末「当前状态」：active 2,005、pending 30。


## 阶段 1 收口状态（2027-01-01，历史记录）

以下为阶段 1 当时真值，已被文末「当前状态（2027-01-02）」取代，保留作历史追溯；其中「全部 pending、未批量批准、134 tests」等表述不再代表现状。

- **mapping 队列真值**：exact-set **1,654**、partial-overlap **354**、disjoint **24**，合计 2,032，**全部 pending**（approved=0、override=0、production merge=0、public_export_allowed=false）。旧 1,401/521/110 为 matcher 语义错误时期产物，已作废。未批量批准任何 mapping；批量批准策略仍待用户决策。
- **sing 隔离**：sing-geosite license_status=review，stable/unstable 保持隔离，未进入阶段 1 snapshot 与任何客户端产物；旧 approved artifact 已作废。
- **GeoIP 全量导入**：本地全量跑通，规范化 1,701,814 条；1,828,696 = 1,701,814 + 126,882（as.json 未规范化口径差，见上）。
- **内部生产 snapshot**：build_id `20270101-4e4359531611fc91`，`public_export=false`、`publication_target=internal`，来源仅 v2fly（MIT）+ ipverse 四产品（CC0-1.0），固定 Source 数据 commit `750735a81f13f42cc97d17de410604e6f332dc0e`（远端 Source main `be28524` 仅多接管日志提交，数据不变）。计数零偏差：v2fly canonical 122,085（1,572 文件 / 43,754 原始 / 1,836 include / 125,286 contributions / 1,572 labels）；ipverse 1,701,814。snapshot 数据不进 Git（约 1.35GB 未压缩），manifest 副本见 `reports/internal-snapshot-manifest.json`；构建走 staging + 原子发布 + `current` 切换，失败保留上一版。excluded_from_client 登记 asn-origin-prefix 528,156 与 country-metadata 491。
- **Rules 消费对账**：Rules 适配层已对该 snapshot 全量生成 internal Egern 产物（本地、不进 Git、不公开）：3,433 个 YAML（geosite base 1,858、attribute 变体 607、rir-country 470、network-registration-country 496、asn 2），YAML 值合计 1,306,659；excluded asn-origin-prefix 528,156、country-metadata 491；无 geoip_set 文件；两次生成 3,436 个文件（含 INTERNAL_ONLY 与两份 manifest）逐文件 sha256 一致；独立复算（不复用 renderer 分组代码）与产物逐文件值集合精确匹配。
- **测试与 CI**：本地 134 tests OK。阶段 1 Database PR #3（manifest schema+validator）合并 `4d4da8b`，CI Run 53127516970 success；PR #4（snapshot 构建编排器）合并 `7307886`，CI Run 53129568289 success。
- **遗留（当时）**：CI snapshot workflow 因 GitHub App 缺 workflows 写权限被 403 阻塞（至今未解）；Egern App 真机抽查未做（至今 research）。as.json/as.csv parity 门禁其后已落地；旧拼写文档更名见 2027-01-02 文档治理记录。
- 公开导出门禁保持关闭；开启公开导出须用户单独批准。

## 当前状态（2027-01-02，单一事实源）

以下为当前真值，取代上方阶段 1 收口段及此前各段中与此冲突的旧结论（旧段保留为历史记录）：

- **上游 pin（2027-01-02 同批次升级）**：v2fly `6b562c47662274fd1c274e0ff6add469d31e3d14`、sing stable `7eae2783c9cbb5e1e8fbf69e65f13f8935583ec9` / unstable `2d2ed8f6def9c5f8b125098806f66ead18343435`（各 2,035 个 SRS）、ipverse 四产品新 pin（数据在 Source 不可变 Release 资产 r2，Git 只留 summary）。三上游许可证文本无变化；sing 仍 `license_status=review` 隔离，公开树只留计数/哈希/摘要，逐项明细内部存储。
- **mapping 批准状态**：active **2,005**、pending **30**（P2 全前导点 TLD 集 6 永久分开、P3 小规模扩大 1 逐项审查后保持 pending、P3 大规模 21 保持 pending、P4 永久分开 2），合计候选 2,035。换 pin 使旧五批形式失效，已 append-only revoke 并按新 evidence（`6a8054de…`）整批重跑证据、重新 5% 抽样审计后重批：exact-set 1,475（含新 sing 标签 kingdee/nfnews/xinhua，均 same-name exact）、attribute-subset 12、P1 matcher-equal-residual 435、P2 leading-dot 53、P3 matcher-subset-small-covered 30；分类经第二实现独立审计 13 项全过（reports/classification-audit/summary.json）。三字段解耦：`mapping_decision=approved` 不等于许可证放行，sing 侧 `license_status=review`、`public_export_allowed=false` 不变。
- **内部生产 snapshot**：v2fly canonical 122,094 + ipverse normalized 1,698,102（as-ip-blocks 625,709、as-metadata 126,896、country-ip-blocks 250,989、geo-ip-blocks 694,508），`public_export=false`，只存内部、不进 Git、不公开分发。
- **china-list 类别（2027-01-02 用户批准）**：felixonmars/dnsmasq-china-list `accelerated-domains.china.conf`（pin `1353593d…`，WTFPL 仅此来源 approved）解析为独立类别 `china-list`（domain_suffix，107,645 条，重复 0），与 cn/geolocation-cn 明确区分、永不合并；并入内部 snapshot（manifest schema 1.1.0、六来源），`public_export=false` 不变。接口与对账见 docs/CHINA_LIST.md。
- **内部合并 snapshot**：**185,655** 条（canonical 251,556 − 去重 65,901），build_id `20270101-ad617660e628d81f`（version-correspondence/1，见 docs/VERSION_CORRESPONDENCE.md），`public_export=false`，只存内部、不进 Git、不公开分发；公开树只保留计数/哈希/摘要，逐项明细内部存储。
- **sing 隔离**：sing-geosite license_status=review。已批准 mapping 的合并结果仅进入内部 snapshot；未批准 30 项与 sing 原始数据不进入任何公开产物，公开导出门禁保持关闭，开启须用户单独批准。
- **下游适配**：Rules 九客户端内部适配按新 snapshot 重生成并全量对账，产物不公开、无订阅地址；真机抽查未做，iOS 客户端保持 research。
- **许可证**：根目录 `LICENSE` 为 MIT（Copyright cn-wanmei），仅覆盖本仓库自有代码与文档，不重新许可任何上游数据，review/restricted 数据不因该文件获得额外权利。
- **测试**：本地 242 tests OK（2027-01-02 china-list 批次，含新增 13 项）；跨仓勾稽 43/43 全过（china-list 并入后的勾稽待下轮 snapshot 重建时刷新）。
- **遗留**：pending 30（TLD 6 + P4 2 永久分开、P3 22 保持 pending 待后续决策）、真机抽查、旧拼写报告文件待 workflow 同步后删除（见 DEVELOPMENT_PLAN 2027-01-02 节）。
