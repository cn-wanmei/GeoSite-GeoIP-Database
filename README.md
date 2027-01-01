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

- [x] 来源快照 / provenance / obligation coverage Schema 1.0.0。
- [x] Python manifest validator 与公开发布许可门禁。
- [x] internal review、DB-IP attribution 合成 fixture。
- [x] GeoSite label index Schema 1.0.0、validator、三类合成 fixture。
- [x] Source 不可变 Raw JSONL 交接与 Database 全量 metadata-only 标签导入。
- [x] GitHub Actions Run 52976238093：实际导入 5,636 条标签元数据，26/26 tests passed，artifact 18333947250。
- [x] Source file-level manifest 全量 metadata-only 标签导入（5,636 条）；v2fly 与 sing-geosite 规则内容全量解析已完成。
- [x] v2fly 固定版本全量规则解析：1,572 个文件通过 SHA256 / Git blob SHA 校验，解析 43,754 条规则记录；Run 52982610604 success，37/37 tests。
- [x] sing-geosite stable/unstable 全量解码：4,064 个 SRS、258,044 条规则；Run 52983369772 success，47/47 tests。
- [x] MetaCubeX 34 个配置键首轮人工依赖审计。
- [x] MetaCubeX YAML 自动审计通过：2 配置文件、36 个定义、34 唯一键、4 include edges、0 unresolved；effective license status approved 29 / review 7。
- [x] 36 条 generator-config-key 元数据已接入 GeoSite label index 生成流程；Run 52986406816 success，74/74 tests。
- [x] v2fly include graph 全量审计：1,572 节点、1,836 边、0 missing、0 cycles。
- [x] 按上游 selective inclusion 语义全量展开 v2fly include：125,286 contributions，0 missing / 0 cycles。
- [x] sing stable/unstable 语义比较：各 129,022 条规则，129,022 条共同，0 新增 / 0 删除 / 0 变化标签。
- [x] v2fly include graph 与选择性展开：1,836 引用展开为 125,286 contributions，0 missing / 0 cycles。
- [x] sing stable/unstable 语义比较：两侧各 129,022 条规则，语义完全相同，0 新增 / 0 删除 / 0 变化标签。
- [x] MetaCubeX 36 个 generator-config-key 元数据记录入库验证，34 个唯一键，effective license status approved 29 / review 7。
- [x] GeoSite canonical candidate 全量构建通过：383,330 输入 -> 251,107 候选记录，合并 132,223 重复贡献，保留全部 provenance。
- [x] 首轮跨来源精确候选重叠：102,193 组，涉及 1,536 个标签；domain_suffix 101,862、domain_regex 331；不自动合并。
- [x] Run 53087818452 success：92/92 tests，重新全量构建 2,032 条 label mapping candidates；1,401 exact-set、521 partial-overlap、110 disjoint，全部 candidate-review，批准数 0；ResourceWarning 已修复。
- [ ] 冲突队列、生产 Database snapshot 和 Rules handoff。
- [ ] 生产级数据库快照、质量报告和 Rules 下游接口。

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


## 最终 CI 状态（2027-01-01）
- Database Actions：67 total / 49 success / 18 historical failure。
- 最新 GeoSite pipeline：Run 53088664433 success，99/99 tests；Artifact 18380389283。
- Mapping review queue：2,032 items，approved=0，public_export_allowed=false。
