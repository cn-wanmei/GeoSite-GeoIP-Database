# pending 30 收尾结论（2027-01-02，pin 2027-01-02）

mapping 候选 2,035 项中 active 2,005、pending 30。本次逐项给出
归档结论：**不新批准任何一项**（批准数 0），pending 总数不变，
但每项结论与重开条件明确，不再是「未审查」状态。逐项明细（标签、
计数、理由）只存内部存储（R4 决策 A），公开摘要在
`reports/mapping-approvals/pending30-closure-summary.json`
（只计数/哈希，内部明细以 SHA256 标识）。

## 结论分布

| 分档 | 项数 | 结论 | 理由摘要 |
|---|---:|---|---|
| P2 全前导点 TLD 集 | 6 | **永久分开** | sing 侧全部为前导点形式（仅子域），v2fly 为裸根（本身+子域）；形式不等价，批准等于整集扩大裸根覆盖。 |
| P4 双向真实差异 | 2 | **永久分开** | 归一化后两侧均有独有 matcher，合并必然改变任一侧语义。 |
| P3 large | 21 | 保持 pending | sing matcher 集为 v2fly 子集，但归一化差异超 small 阈值（>20 或 >5%）；批准等于以一侧口径收窄/扩大标签语义，大类须逐项语义审查而非整批。 |
| P3 small-expanding | 1 | 保持 pending | 仍有未被 sing 集 host-cover 的 v2fly-only matcher，批准会扩大覆盖。 |

合计：永久分开 8、保持 pending 22、新批准 0。

## 与 sing A+C 的关系

用户已决策 sing 数据不放行（A），变体类别由 v2fly MIT 数据派生
补齐（C，见 `docs/ATTRIBUTE_VARIANT_DERIVATION.md`）。因此 pending
30 的 mapping 结论只影响内部合并 snapshot 的去重口径，不影响公开
分发内容；sing 侧记录继续 `license_status=review`、
`public_export_allowed=false` 隔离，v2fly 侧同名类别按 MIT 正常
分发。永久分开不等于删除任何一侧数据。

## 重开条件

结论绑定 pin 2027-01-02 与 semantic-signature/2 +
canonical-leading-dot/1。上游 pin 升级时须重新取证、全量复算分类
后逐项复核；永久分开 8 项默认不重开，除非上游语义/形式定义变化
并经用户新决策。保持 pending 22 项在新证据下若落入既有可批分档，
仍须走既有批量批准策略（证据+抽样审计），不得自动批准。
