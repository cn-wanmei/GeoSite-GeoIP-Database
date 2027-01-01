# GeoSite exact/partial 映射候选保真物化结果

> **历史版本 / 已被许可证状态纠正取代：** 此物化产物的 sing-geosite source snapshots 曾记录 license_status=approved；Source 已更正为 review，必须等待新 canonical artifact 和重新物化。

- canonical Artifact：18389848552 / Run 53110042532
- canonical JSONL SHA256：8a000cb7919ea3d59db009a2a9a062ba0d134b84043988e9fa8905d35bd2bdd4；records：251107
- exact-set proposals：1,654 candidates -> 22,725 source-paired proposal records。
- partial-overlap：354 candidates -> 92,766 common pairs + 15,247 v2fly residuals + 11,988 sing residuals。
- 每条物化记录保留 canonical_id、matcher、属性、logical context、invert、source snapshots 与 provenance。
- 所有输出仅为 review proposal；不合并、不覆盖 canonical database、不批准 alias、不开放 public export。

## 输出文件

- exact-set-proposals.jsonl.gz
- partial-common-pairs.jsonl.gz
- partial-v2fly-residuals.jsonl.gz
- partial-sing-residuals.jsonl.gz
- summary.json

## 后续门禁

必须完成属性语义、include provenance、许可证适用范围和维护责任审查后，才能提出正式批准。
