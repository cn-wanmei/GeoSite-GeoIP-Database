# 跨仓版本对应与记录级勾稽审计（ChatGPT 强制审计第 1 项）

日期：2027-01-01。工具：`tools/audit_cross_repo_reconciliation.py`；测试：
`tests/test_audit_cross_repo_reconciliation.py`；公开摘要报告：
`reports/cross-repo-reconciliation/version-correspondence.json` 与
`reports/cross-repo-reconciliation/audit-summary.json`（只含计数、哈希、
批次 ID，不含逐项 mapping 明细、pending label 或记录值）。

底线不变：公开导出关闭（`public_export=false`），sing 保持
`license_status=review` 隔离，明细只存内部存储。本审计不授权任何公开分发。

## 版本对应（Source → Database → Rules）

| 环节 | 绑定 |
|---|---|
| Source 仓库（snapshot 绑定提交） | `cn-wanmei/GeoSite-GeoIP-Source` @ `750735a81f13f42cc97d17de410604e6f332dc0e` |
| Database 仓库（snapshot 绑定提交） | `cn-wanmei/GeoSite-GeoIP-Database` @ `4d4da8bb951120dd3e866085443085c640eccc0f` |
| 基础 snapshot | `internal-production`，build_id `20270101-4e4359531611fc91`，manifest SHA256 `e30ed882…feb34bd`，`public_export=false` |
| 基础 snapshot 上游 | v2fly `a54b3198…`（MIT/approved）；ipverse 四源（CC0-1.0/approved，提交见 correspondence JSON）；无 sing 源 |
| canonical-full | 251,107 条（v2fly 122,085 + sing 129,022），SHA256 `89defd3d…967d48` |
| evidence（semantic-signature/2） | 候选 2,032（exact-set 1,465 / partial-overlap 443 / disjoint 124），evidence_sha256 `e67c2628…3603c`，文件 SHA256 `f81ce4f3…cd64b`；sing 上游 stable `5bc90412…` / unstable `8faf0060…`（GPL-3.0-or-later/review） |
| 批准 registry | 文件 SHA256 `297167b7…b775`，canonical-JSON SHA256 `4c1fde29…51df`（merged manifest 绑定后者） |
| alias 层 | 1,484 项，文件 SHA256 `a2620e3f…e135` |
| merged snapshot | `geosite-merged-internal`，manifest SHA256 `b76e3b11…93458`，绑定 base build_id 与 canonical/evidence/registry 哈希，`license_status=review`、`public_export=false` |
| Rules 内部产物 | Mihomo 7,684 文件 / sing-box 5,130 / Egern 3,433；三者 product-manifest 的 build_id 与 snapshot_manifest_sha256 均与基础 snapshot 一致，attribution 只含 approved 白名单源，逐文件 SHA256/size 全量复验通过 |
| 审计时三仓 main | Source `c58065a1…`、Database `fc020dcf…`、Rules `47db3419…`（Rules 产物构建提交 `68d071ed…`） |

已知对应缺口（如实记录，后续修复）：Rules product-manifest 未内嵌 Rules
仓库提交；merged manifest 无自身 build_id 与仓库提交。当前靠
correspondence JSON + build_id/哈希链建立对应，建议后续在产物 manifest
中内嵌构建提交。

## 批准范围与 234,737 的含义

- active 批准 1,484 = exact-set 1,465（批次
  `stage2-exact-set-v2-20270101`，items_sha256 `3786c476…`）+
  attribute-subset 19（批次 `stage2-attribute-subset-v2-20270101`，
  items_sha256 `fa247910…`）。审计逐项复核：active 项只能是 exact-set
  或已机器证明的 attribute 子集（sing_only=0、overlap 哈希 == sing
  哈希）；disjoint 项无一被批准。
- pending 548 = partial-overlap 424（small-diff 4 + other 420）+
  disjoint 124。active + pending = 候选 2,032，label 集不交。
- 三字段解耦保持：`mapping_decision=approved`、
  `license_status=review`、`public_export_allowed=false`。批准 mapping
  不等于许可证放行，更不等于允许公开分发。
- 234,737 = canonical-full 251,107 − 已批准 mapping 下被 alias 层代表
  而去除的 sing 记录 16,370；构成 = v2fly 122,085 + sing 112,652。
  记录级恒等式已全量验证：merged 的 canonical_id 集恰等于 canonical
  全集减去已批准 sing 记录集；保留的 sing 记录 label 集恰等于 548 项
  pending 的 label 集。也就是说，merged 中保留的 sing 部分正是 pending
  范围，属内部 review 数据，绝不进入公开产物。

## 记录级勾稽（全量实测，35 项检查全过）

1. 基础 snapshot：kind/公开关闭/双仓提交绑定/源白名单（approved、无
   sing）；全部 data_files 逐文件 SHA256/size/record_count 复验。
2. evidence：/2 签名、evidence_sha256 自洽、候选与分类计数；从
   canonical-full 独立重算全部 2,032 候选的双侧语义集、计数、三组
   语义哈希与分类，0 不一致；sing 记录被候选完整划分
   （Σ sing_rule_count = 129,022）。
3. registry/alias：批次 items_sha256、active 批次绑定
   evidence/canonical/签名版本、批准范围合法性、alias 与 active
   范围逐项一致。
4. merged：manifest 绑定链、data_files 复验、上述记录级恒等式与
   计数勾稽（251,107 − 16,370 = 234,737）。
5. 公开摘要：`reports/mapping-approvals/` 四文件均为 summary-only，
   无 pending label 明细泄漏。
6. Rules 产物：三客户端 build_id/snapshot 哈希/attribution 白名单/
   accounting 恒等式（input = rendered + unsupported + excluded，
   input 1,823,899）/逐文件哈希全量复验。

## 公开产物反向扫描门禁

`--scan-public-candidate <dir>` 把任意目录当作拟公开产物反向扫描，
以下任一命中即拒绝（fail-closed，违规只报类别与计数，不报 label）：

- 未显式授权公开导出（默认拒绝；`--public-export-authorized` 只是
  必要条件，不是充分条件）；
- pending mapping 泄漏：无 v2fly 对应名的 pending label 出现在文件名
  或内容中；与 v2fly 同名的 pending label 出现在 sing/mapping/alias/
  pending 语境行；结构化 mapping 明细字段
  （`sing_source_label`/`mapping_decision`）；
- sing/review 来源：sing 上游标识、`license_status=review/restricted/
  blocked`；
- 内部路径/标记：`/home/`、`hidden_files`、`workspace/goals`、
  `INTERNAL ONLY`、`internal-production`、`geosite-merged-internal` 等；
- attribution 缺失、build_id 不一致、或含非白名单/未 approved 源；
- manifest 缺失、build_id 或 snapshot_manifest_sha256 与期望不一致、
  `public_export` 非 true、或清单文件哈希不符。

全量实测：merged snapshot 与 Mihomo/sing-box/Egern 三个内部产物树
（共扫描 16,284 文件）作为拟公开候选均被拒绝（未授权、内部标记、
公开关闭标记等；merged 另含 sing 来源与 review 状态）。合成干净且
已授权的候选可通过，合成 pending/sing/内部路径/manifest 不一致
候选均被拒绝（见单元测试）。

## 运行方式

内部全量审计（路径按内部存储实际位置替换，明细不入公开树）：

```bash
python3 tools/audit_cross_repo_reconciliation.py \
  --base-snapshot-dir <internal-production snapshot> \
  --merged-snapshot-dir <merged-geosite-internal> \
  --canonical-full <canonical-full.jsonl> \
  --evidence <evidence-v2.json> --registry <registry.json> \
  --alias <alias.json> \
  --public-summaries-dir reports/mapping-approvals \
  --rules-internal-root <internal client products root> \
  --correspondence reports/cross-repo-reconciliation/version-correspondence.json \
  --scan-public-candidate <candidate tree> \
  --output reports/cross-repo-reconciliation/audit-summary.json
```

退出码 0 = 全部勾稽通过；2 = 任一不一致（fail-closed）。
