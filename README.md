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

## 当前进度（2027-01-01）

- [x] 来源快照 / provenance / obligation coverage Schema 1.0.0、validator 与公开发布许可门禁。
- [x] GeoSite 标签索引 Schema 1.0.0、validator、合成 fixture 与全量 metadata-only 导入。
- [x] v2fly 固定版本全量规则解析：1,572 个文件、43,754 条原始规则记录；include graph 1,572 节点 / 1,836 边，0 missing / 0 cycles；选择性展开 125,286 contributions。
- [x] sing-geosite stable/unstable 全量解码：4,064 个 SRS、258,044 条规则；两个快照语义相同，但许可证状态现为 review，必须隔离公开输出。
- [x] MetaCubeX 配置依赖审计：36 个定义、34 个唯一键、4 include edges、0 unresolved；effective license approved 29 / review 7。
- [x] canonical candidates：383,330 输入 -> 251,107 canonical records，保留全部 provenance。
- [x] matcher 语义修复后重建 2,032 项队列：disjoint 24、exact-set 1,654、partial-overlap 354；旧 110 项 disjoint 队列作废。
- [x] 2,032/2,032 项来源级技术审计已并行完成；exact-set 22,725 组语义完全相同；partial-overlap 共同子集 92,766 条、v2fly residual 15,247 条、sing residual 11,988 条。
- [x] exact-set proposals 与 partial common/residual 已保真物化为可审查 artifact；所有 mapping 仍 pending，approved=0、override=0、production merge=0、public export=false。
- [ ] sing-geosite GPL-3.0-or-later 对两个固定历史数据快照的适用范围仍待独立确认；Source 当前 license_status=review，旧 approved artifact 已作废，必须重建当前许可证证据。
- [ ] include provenance 独立回查脚本正在修复；第一次因 artifact 子目录路径错误失败，第二次暴露 Python global/nonlocal 计数器作用域错误，已修复并等待最新 CI。
- [ ] 生产 canonical database snapshot、GeoIP 专属导入/处理、质量报告和 Rules handoff 尚未完成。

## GeoIP 输入状态

Source 已归档 ipverse 四个 CC0 产品共 294,806 个数据文件、172,032,760 bytes；Database 尚未实现这些 GeoIP 产品的正式导入和标准化。DB-IP Country Lite 仍受 CC BY 4.0 署名义务约束，其他 review/restricted 来源继续隔离。

当前没有正式生产数据库快照；所有公开导出保持关闭。

## GeoSite 处理报告

- [Canonical candidate snapshot](reports/GEOSITE_CANONICAL_CANDIDATE_SNAPSHOT.md)
- [Cross-source candidate audit](reports/GEOSITE_CROSS_SOURCE_CANDIDATE_AUDIT.md)
- [v2fly include expansion](reports/GEOSITE_V2FLY_INCLUDE_EXPANSION.md)
- [sing stable/unstable diff](reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md)

## 文档入口

- 开发规划：DEVELOPMENT_PLAN.md
- 开发日志：DEVELOPMENT_LOG.md
- 输入 Manifest Schema：docs/DATABASE_INPUT_MANIFEST_SCHEMA.md
- 统一数据模型：docs/DATA_MODEL.md
- GeoSite 标签索引：docs/GEOSITE_LABEL_INDEX.md
- 数据处理流水线：docs/PIPELINE.md

当前尚无正式数据库产物。测试中的 DB-IP 公开样例是合成数据，不代表真实数据分发已经获准；所有来源仍受 Source 许可状态约束。


## GeoSite 全量标签元数据导入报告

- [导入报告](reports/GEOSITE_LABEL_INDEX_IMPORT.md)
- [机器可读导入摘要](reports/geosite-label-index-import-summary.json)
- [GitHub Actions Run 52976238093](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/runs/52976238093)
- Artifact ID：18333947250（287,645 bytes，90 天保留）。


- [x] mapping review queue 全量 CI 验收：Run 53088664433 success，99/99 tests；2,032 条候选分为 exact-set 1,401、partial-overlap 521、disjoint 110；全部待人工审查，批准数 0。


## 最新审计与 CI 状态（2027-01-01）

- Matcher 修复后的 2,032 项候选技术审计：24 disjoint + 1,654 exact-set + 354 partial-overlap，均已完成并行审计。
- exact-set：22,725 组语义签名完全对应；partial-overlap：共同 92,766，v2fly residual 15,247，sing residual 11,988。
- 所有 mapping 仍 pending：approved=0、override=0、production merge=0、public_export_allowed=false。
- Source sing-geosite stable/unstable 的 license_status 已降为 review；旧 license_status=approved 的 canonical artifact 已作废，需重新构建并刷新所有审计证据。
- 最新 Validate Database manifest：Run 53113727229，completed/success。
- include provenance 独立回查：Run 53113727274 正在运行；前三次失败的根因和修复均记录于 DEVELOPMENT_LOG.md，尚未报告通过。
- Source 已完成 ipverse 四产品全量归档；Database GeoIP importer、生产 snapshot 和 Rules handoff 尚未完成。

公开导出门禁保持关闭；本仓库尚无正式生产数据库快照。

## GeoIP Database 实施状态（2027-01-01）

- [x] Source current license-policy index 已在 Database CI 在线下载并验证（Run 53118615942、53118954493 success）。
- [x] ipverse GeoIP source record schema 与 parser 第一版已提交；Run 53118954493：115/115 tests。
- [ ] 尚未执行四个产品的真实全量导入；尚无 production GeoIP snapshot。
- [ ] as.json 标准化、全量前缀质量审计、跨产品语义隔离报告和 Rules 输出待推进。
- 公开导出仍关闭。

## GeoIP importer 最新状态（2027-01-01）

- [x] GeoIP Source file inventory 与 normalized records 分层 Schema 1.0.0。
- [x] 四个 ipverse 产品 parser CLI 和 source-file hash 校验。
- [x] 四产品端到端 fixture 验证通过；Run 53119444470 success，118/118 tests；Source policy index 在线校验通过。
- [ ] 全量导入 294,806 个 Source 文件及 170 万级规范化记录尚未运行。
- [ ] as.json 一致性复核、prefix 冲突/重复审计、正式 GeoIP snapshot 和 Rules 输出尚未完成。

## GeoIP 全量导入运行状态（2027-01-01）

- [x] 固定 Source commit 的 sparse-checkout 导入工作流已提交。
- [ ] Run 53119692827 正在运行；当前仍在 Source checkout 阶段，尚未确认全量解析成功。
- [ ] 预期导入 294,806 个文件，完整性与 prefix count reconciliation 成功后才会上传 artifact。
- as.json 暂不标准化，仅验证 hash 并保留在 source file inventory。

## GeoSite canonical build 最新状态（2027-01-01）

- [x] canonical build 已改为固定读取最新 Source policy revision commit，并增加 sing review preflight。
- [ ] Run 53120388894 已排队，等待重新生成候选与 2,032 项 review queue。
- 公开审批仍为 0，自动跨源合并关闭。

## GeoIP 导入计数模型更新（2027-01-01）

- 每个结构化 JSON 产生一条 ASN / country metadata record，加上其 IPv4/IPv6 prefix records。
- TXT 是同产品的替代导出，只做 file inventory 与 hash verification。
- 当前 parser 已补齐 per-file metadata records；等待新一轮 294,806 文件全量验证。
- as.json 仍只做原始文件完整性验证，不进入规范化记录。
