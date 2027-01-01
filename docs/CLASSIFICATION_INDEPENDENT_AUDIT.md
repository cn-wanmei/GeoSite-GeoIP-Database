# 分类独立审计（第二实现复算）

日期：2027-01-02。工具：`tools/audit_mapping_classification.py`；测试：
`tests/test_classification_audit_buildid.py`；公开摘要：
`reports/classification-audit/summary.json`（只含计数、批次 ID、哈希）；
逐项明细只存内部存储并以 SHA256 引用（R4）。本审计不改变任何批准
状态，不授权公开导出；sing 保持 `license_status=review` 隔离。

## 方法

独立于批准/分类实现（不 import `tools/mapping_approval.py`）的第二
实现，从 canonical-full 记录（251,107 条）按冻结定义复算全部 2,032
候选：semantic-signature/2 语义集与 evidence 的 review_class / 计数 /
三组语义哈希；matcher 恒等（type/value/logical_context/invert）与残差
属性方向（按 matcher 并集比较，sing 超集/不可比为不合格）；P2/P3
可批档收紧门禁（P2 前导点 1–8 条、全单标签根、占标签 <50%；P3
v2fly-only 1–20 条且 ≤5%、overlap 证明 uncovered=0、全单标签根）。
分类优先级构成全集划分：exact-set → attribute-subset → P1（原始
matcher 相等）→ P2（前导点归一化后相等）→ P3（归一化后 sing 真子集）
→ P4（其余双向真实差异）。

## 结论（2027-01-02 全量实测，13 项检查全过）

- 分类划分：exact-set 1,465 / attribute-subset 19 / P1 430 / P2 54
  （可批 48 + 全前导点 TLD 集不可批 6）/ P3 62（可批 25 + 小规模
  扩大 11 + 大规模 26）/ P4 2，合计 2,032；与内部 classification
  文件（原 pending 548 池的 P1–P4 与 P2/P3 分档）逐项一致，0 不一致。
- 批准范围：active 1,987 = 五批（exact-set 1,465、attribute-subset
  19、matcher-equal-residual 430、leading-dot-single-label 48、
  matcher-subset-small 25）；无误批（每个 active 项的分类与其
  approval_class 证明一致，P2/P3 active 全为可批档）；无漏批
  （可批全集恰等于 active，可批未批 0、多批 0）。
- pending 45 构成：P2 6（全前导点 TLD 集）/ P3 37（小规模扩大 11 +
  大规模 26）/ P4 2（永久分开）；按 review_class 为 partial-overlap
  38 + disjoint 7。pending 后续处置（TLD 集是否永久分开、P3 扩大档
  是否接受语义增量）待用户决策，本审计不预判。
- alias 1,987 项与 active 范围逐项一致，三字段解耦
  （approved / review / public_export_allowed=false）保持。
- 绑定哈希：canonical `89defd3d…`、evidence `e67c2628…`、registry
  文件 `90ed7d78…`、alias 文件 `b3300c49…`、classification 文件
  `41ba0dd1…`、内部明细 `81d220c5…`（完整值见公开摘要）。

工具 fail-closed：任一复算不一致退出码 2；公开摘要写入前扫描
pending label token，命中拒绝输出；逐项明细拒绝写入任何 `reports/`
树。运行方式（内部路径按实际存储替换）：

```bash
python3 tools/audit_mapping_classification.py \
  --canonical-full <canonical-full.jsonl> \
  --evidence <evidence-v2.json> --registry <registry.json> \
  --alias <alias.json> --classification <classification-p2p3.json> \
  --output-detail <internal detail.json> \
  --output-summary reports/classification-audit/summary.json
```
