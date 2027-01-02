# README 历史段落归档（2027-01-02 清理前）

> 2027-01-02 README 现代化时迁入：以下段落为当时 README 中的历史里程碑与阶段收口记录，逐字保留、未改写；其中计数与状态多已被 README「当前状态（2027-01-02，单一事实源）」取代，**不得作为当前真值引用**。当前真值见根目录 `README.md`。迁入时仅把相对链接前缀由 `reports/` 调整为 `../../reports/` 以免断链，正文其余逐字保留。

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

## GeoSite 全量标签元数据导入报告

- [导入报告](../../reports/GEOSITE_LABEL_INDEX_IMPORT.md)
- [机器可读导入摘要](../../reports/geosite-label-index-import-summary.json)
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
