# GeoSite canonical candidate snapshot 报告

- 最新 CI：Run 52990324520 / Job 164070984277，completed / success；92/92 tests。
- 固定输入：Source commit \`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`；v2fly commit \`a54b319844636541ebe75d7b0d35cf390cd631a6\`；sing stable \`5bc9041258ec02e28d4a92d26524bdb3cbb3097f\`；sing unstable \`8faf00604aab4e74f42767c5d8a221d75e1c47c6\`。

| 指标 | 数值 |
|---|---:|
| v2fly include-expanded contributions | 125,286 |
| sing stable + unstable parsed records | 258,044 |
| 输入记录合计 | 383,330 |
| canonical candidates | 251,107 |
| 合并重复贡献 | 132,223 |
| snapshot references | 380,255 |
| provenance references | 383,330 |
| v2fly canonical family | 122,085 |
| sing canonical family | 129,022 |
| 跨来源 exact candidate groups（仅审计，不合并） | 102,193 |
| label mapping candidates | 2,032 |

v2fly 和 sing 保持来源族隔离。stable/unstable 相同语义规则合并时，保留两套独立 snapshot references。所有候选 public_export_allowed=false。

Mapping registry 分为 1,569 个同名基础标签候选和 463 个属性变体候选；全部 candidate-review，approved_mapping_count=0。

Artifact：18340840953，22,369,179 bytes，SHA256 digest \`0cc72e47b6f1cde6bcf8b74b48abcc08694c092b2dd8e5ba870e4e08957db5ed\`，expires 2027-03-31。
