# GeoSite 2,032 项映射候选统一审计矩阵 003

> **历史版本 / 已被许可证状态纠正取代：** 本报告或产物使用的 sing-geosite Source manifest 曾将 GPL-3.0-or-later 标为 approved。Source 已将该状态更正为 review；请等待新 canonical artifact 与重新生成的 license evidence。不得据此进行公开分发或映射批准。

审计日期：2027-01-01
Canonical Artifact：18389848552（Run 53110042532）
Canonical JSONL SHA256：8a000cb7919ea3d59db009a2a9a062ba0d134b84043988e9fa8905d35bd2bdd4

## 当前总体进度

| 队列类别 | 候选数 | 批量技术审计 | 当前批准 |
|---|---:|---|---:|
| disjoint | 24 | 已完成（Run 53110557940） | 0 |
| exact-set | 1,654 | 已完成（Run 53110765362，matrix job） | 0 |
| partial-overlap | 354 | 已完成（Run 53110765362，matrix job） | 0 |
| **合计** | **2,032** | **2,032/2,032** | **0** |

说明：这里的“技术审计完成”是指基于完整 canonical records 复算 matcher/value/属性上下文集合，并对候选涉及的唯一 Source 文件按固定 commit 重新校验大小、SHA256、Git blob SHA 和 provenance；不代表法律批准、映射批准或公开导出。

## 分组审计统计

### 1. disjoint（24 项）

- v2fly 规则记录：1,545
- sing 规则记录：1,543
- matcher/value 同值重叠：616
- typed matcher/value 重叠：616
- 完整语义签名交集：0（该组按 queue review_class=disjoint 定义）
- include provenance 引用：429
- 去重 Source 文件：112
- 完整证据：reports/GEOSITE_DISJOINT_REVIEW_BATCH_003.md
- 逐项证据：reports/geosite-mapping-review-evidence-v2/

### 2. exact-set（1,654 项）

- v2fly 候选侧规则：22,725
- sing 候选侧规则：22,725
- 完整语义签名交集：22,725
- v2fly residual：0
- sing residual：0
- include provenance 引用：8,727
- 去重 Source 文件：4,761
- 机器报告：reports/geosite-mapping-review-batch-004/exact-set.md
- 机器明细：reports/geosite-mapping-review-batch-004/exact-set.json

Exact-set 仅说明当前规范化语义签名集合相等。来源标签、许可证适用范围、来源维护责任和属性解释仍须单独审批；不能因规则相等而自动 alias。

### 3. partial-overlap（354 项）

- v2fly 候选侧规则：108,013
- sing 候选侧规则：104,754
- 完整语义签名交集：92,766
- v2fly residual：15,247
- sing residual：11,988
- include provenance 引用：82,154
- 去重 Source 文件：2,228
- 机器报告：reports/geosite-mapping-review-batch-004/partial-overlap.md
- 机器明细：reports/geosite-mapping-review-batch-004/partial-overlap.json

Partial-overlap 必须保留共同子集及两侧 residual；不得把整个标签按部分交集折叠为同一 alias。

## 来源许可证与公开门禁

- v2fly/domain-list-community：MIT，固定快照 commit a54b319844636541ebe75d7b0d35cf390cd631a6。
- sing-geosite stable/unstable：Source manifest 当前引用独立 LICENSE commit dd64ae0ebf2ee69166c0510042b3e96c085f27df，声明 GPL-3.0-or-later；两个固定数据快照本身没有 LICENSE 文件。许可证文本与独立 commit provenance 已记录，但历史快照的适用范围仍需单独确认。
- 所有 2,032 项：pending；approved=0；override=0；production merge=0；public_export_allowed=false。

## 下一阶段工作

1. 为 354 个 partial-overlap 候选生成可复现的共同子集/两侧 residual 数据，不改变生产 canonical database。
2. 为 1,654 个 exact-set 候选建立可逆 label mapping proposal，保留双来源 provenance；不得自动批准。
3. 完成 label_attribute、rule_attributes 与 include attributes 的语义模型和传递属性验证。
4. 对 sing GPL-3.0-or-later 的历史数据适用范围完成正式审查。
5. 只有全部技术、属性、provenance、许可证门禁通过后，才可将明确候选提交人工批准；Rules public export 继续关闭。

