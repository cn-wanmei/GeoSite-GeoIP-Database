# GeoSite 标签映射候选注册表报告

- CI：Run 52990324520 / Job 164070984277，completed / success。
- 单元测试：92/92 tests passed。
- 固定 Source archive：\`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`。
- 输入：v2fly include-expanded 125,286 contributions + sing stable/unstable 258,044 records。
- 输出：2,032 个候选映射，全部为 \`candidate-review\`。
- 1,569 个同名基础标签映射候选。
- 463 个 sing \`base@attribute\` 到 v2fly \`base label + rule attribute\` 候选。
- v2fly 独有基础标签 3 个：\`kingdee\`、\`nfnews\`、\`xinhua\`。
- v2fly 独有属性组合 21 个；sing-only base label 0；sing-only attribute pair 0。
- 102,193 个跨来源 exact candidate groups，涉及 1,536 个标签；属性变体规则精确重叠 7,028 条。
- 每条候选均保留双方规则计数、精确重叠数、双方独有规则计数和候选状态。
- \`approved_mapping_count=0\`；未自动合并；\`public_export_allowed=false\`。

完整 2,032 行候选清单与 JSON 位于 Actions Artifact 18340840953（22,369,179 bytes，SHA256 \`0cc72e47b6f1cde6bcf8b74b48abcc08694c092b2dd8e5ba870e4e08957db5ed\`），保留至 2027-03-31。

## 处理边界
候选映射不是已批准语义映射。即使名称相同或规则有精确重叠，也不能推断两个上游许可证、维护策略和语义范围完全相同。人工审核完成前，Database 不向 Rules 交付公开规则。


## 候选差异分层（Artifact 18380612957 实际 JSON 统计）
| 映射类型 | exact-set | partial-overlap | disjoint | 合计 |
|---|---:|---:|---:|---:|
| 同名基础标签 | 1,097 | 439 | 33 | 1,569 |
| 属性变体 | 304 | 82 | 77 | 463 |
| **总计** | **1,401** | **521** | **110** | **2,032** |

定义：exact-set 表示 v2fly 与 sing 当前比较器下的规则签名集合完全相同；partial-overlap 表示存在重叠且双方仍有独有规则；disjoint 表示没有精确重叠。该分层仅用于安排人工审查优先级，不构成语义/许可证批准。
- 最新全量重建 Run 53087818452 success，92/92 tests。
- 最新 Artifact 18380612957，22,369,179 bytes，SHA256 \`f543acf29cb24c217906132d82a311fc285a3eaed723c35b551d392db0a01a98\`。
