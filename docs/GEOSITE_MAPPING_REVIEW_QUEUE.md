# GeoSite 映射人工审查队列

## 目的
将 2,032 个跨源 mapping candidates 转为可追溯的人工审查队列。该队列提供候选分层、差异计数和少量定位样本，不批准映射、不自动合并、不开放公开导出。

## 分类和优先级
- \`disjoint\` / high：双方规则签名没有精确重叠，优先核实标签定义、matcher 类型、属性含义和来源范围。
- \`partial-overlap\` / normal：存在重叠但双方仍有独有规则，需要审查差异。
- \`exact-set\` / low：当前比较器定义的规则签名集合相同；仍须审核来源许可证、标签定义、维护状态和 provenance。

## 比较语义
- 同名基础标签比较 matcher type/value、label attribute、rule attributes、logical context、invert。
- sing \`base@attribute\` 从 v2fly 基础标签筛选含目标 attribute 的规则；比较 matcher type/value、logical context 和 invert。样本保留 v2fly 原始完整 rule attributes。
- stable/unstable sing 快照在 canonical candidates 阶段合并相同语义记录，但双快照 provenance 保留。

## 输出
- JSON：完整队列、双方差异样本、源快照摘要。
- JSON summary：机器可读计数、输入 SHA256 和源快照。
- Markdown：按优先级排序的 2,032 项人工审查表。
- 完整文件随 canonical candidate Actions artifact 上传。

## 审批边界
每项包含 label-definition、attribute-semantics、rule-content-differences、source-license、upstream-maintenance、provenance-completeness 审查维度。初始 review_status=pending、review_decision=null、decision_evidence=[]、public_export_allowed=false。只有人工审核记录、证据引用、许可批准和测试齐备后才可更新映射状态。


## 最新全量 CI 证据
- Run 53088664433 success，99/99 tests。
- Artifact 18380389283，SHA256 \`e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5\`。
- 2,032 条 queue：exact-set 1,401 / partial-overlap 521 / disjoint 110；approved=0，public export=false。
