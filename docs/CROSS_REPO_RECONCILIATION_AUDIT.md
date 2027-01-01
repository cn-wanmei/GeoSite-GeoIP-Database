# 跨仓版本对应与记录级勾稽审计（ChatGPT 强制审计第 1 项）

日期：2027-01-01。工具：`tools/audit_cross_repo_reconciliation.py`；测试：
`tests/test_audit_cross_repo_reconciliation.py`；公开摘要报告：
`reports/cross-repo-reconciliation/version-correspondence.json` 与
`reports/cross-repo-reconciliation/audit-summary.json`（只含计数、哈希、
批次 ID，不含逐项 mapping 明细、pending label 或记录值）。

底线不变：公开导出关闭（`public_export=false`），sing 保持
`license_status=review` 隔离，明细只存内部存储。本审计不授权任何公开分发。

计数口径（动态推导，不写死）：active / pending / merged 等计数一律由审计
从 registry、evidence 与各 manifest 实时推导并交叉勾稽，工具内不硬编码
任何 active/pending/merged 总数作为门禁。本文表格与下节数字是
2027-01-01 P1 批准前全量实测的历史状态；每批新批准后重跑审计并更新
correspondence 摘要，数字随之更新。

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
| merged snapshot | `geosite-merged-internal`（manifest schema 1.1.0），自身 build_id `20270101-4f7d51d50c0cf45b`（2027-01-02 起，内容派生），manifest SHA256 `d146ce11…cd36`，version-correspondence/1 块绑定 base manifest 哈希与双仓 provenance 提交，另绑定 canonical/evidence/registry 哈希，`license_status=review`、`public_export=false` |
| Rules 内部产物 | Mihomo 7,684 文件 / sing-box 5,130 / Egern 3,433；三者 product-manifest 的 build_id 与 snapshot_manifest_sha256 均与基础 snapshot 一致，attribution 只含 approved 白名单源，逐文件 SHA256/size 全量复验通过 |
| 审计时三仓 main | Source `c58065a1…`、Database `fc020dcf…`、Rules `47db3419…`（Rules 产物构建提交 `68d071ed…`） |

对应缺口处置（2027-01-02，version-correspondence/1，见
docs/VERSION_CORRESPONDENCE.md）：merged manifest 已有自身派生 build_id
与契约块，审计复算校验、旧版 fail-closed；Rules product-manifest 契约
已定版并由本审计严格校验（内嵌块时），存量产物无块如实记为
`legacy-gap` 并以 correspondence JSON 的 product_build_commit +
build_id/哈希链对应，Rules 渲染侧下次改动内嵌块后转 `bound`。

## 批准范围（按 approval_class 独立复算证明）与 merged 含义

批准范围检查 `approval.scope_proven_by_approval_class` 不再只允许
exact-set + attribute-subset，而是对每个 active 项按其 `approval_class`
（item 级或 batch 级声明，两者不一致即失败；旧批次未声明时只能按
evidence 形状推断为 exact-set / attribute-subset，绝不静默推断为
matcher 类别）从 canonical-full 记录独立复算机器证明：

| approval_class | 复算证明 |
|---|---|
| `exact-set` | semantic-signature/2 双侧语义集相等且非空 |
| `attribute-subset` | sing 语义集为 v2fly 语义集的真子集 |
| `matcher-equal-residual`（P1） | 原始 typed matcher 集完全相等（仅前导点归一化后相等不算，P2 形状由此被拒），且每条 sing 记录都被同 matcher、相同 logical_context/invert 的 v2fly 记录残差支配（v2fly 残差属性为 sing 残差的超集；sing 超集或不可比方向失败），且语义集尚未相等 |
| `matcher-subset-small`（P3 小规模档，2027-01-02 收紧后批准 25 项） | sing matcher 集经 domain_suffix 前导点归一化后为归一化 v2fly matcher 集的真子集，`1 <= norm_v2fly_only <= 20` 且 `norm_v2fly_only <= 归一化 v2fly matcher 数的 5%`，且每条 v2fly-only matcher 已被 sing 主机集覆盖（overlap 证明 uncovered=0），且归一化 matcher 匹配下残差支配方向同上 |
| `leading-dot-single-label`（P2，2027-01-02 批准 48 项） | 归一化 matcher 集相等，前导点规则 1–8 条、根全单标签、前导点规则占标签 <50%，归一化匹配下残差支配；全前导点 TLD 集标签不合规 |

未知 approval_class、声明不一致、或证明复算不成立的批准项（包括无已证
类别的 disjoint 项）一律使审计失败（fail-closed）。报告
`approval_scope` 动态给出 candidates / active /
active_by_approval_class / pending / pending_by_class；公开摘要泄漏检查
与公开反向扫描的 pending label 集同样由 evidence − active 动态推导，
新批次批准后自动缩小，无需改工具。

历史状态（2027-01-01 P1 批准前全量实测）：active 1,484 = exact-set
1,465（批次 `stage2-exact-set-v2-20270101`）+ attribute-subset 19
（批次 `stage2-attribute-subset-v2-20270101`）；pending 548 =
partial-overlap 424 + disjoint 124；active + pending = 候选 2,032，
label 集不交。

本批决策（用户批准，门禁收紧）：只批准 P1 430 项
`matcher-equal-residual` 成批；P3（含小规模档 36 项）暂缓，P2 54 项
保持 pending，P4 2 项永久分开。批准后预期 active = 1,484 + 430 =
1,914，pending = 118（P2 54 + P3 62 + P4 2）。以上为预期值，审计以
registry/evidence 动态推导为准，不把预期写死为门禁。

三字段解耦保持：`mapping_decision=approved`、
`license_status=review`、`public_export_allowed=false`。批准 mapping
不等于许可证放行，更不等于允许公开分发。

merged 恒等式（动态）：merged = canonical-full − active 批准 mapping
下被 alias 层代表而去除的 sing 记录；保留的 sing 记录 label 集恰等于
pending label 集。记录级全量验证：merged 的 canonical_id 集恰等于
canonical 全集减去已批准 sing 记录集。历史实测（P1 前）：251,107 −
16,370 = 234,737（v2fly 122,085 + sing 112,652）；P1 批准后 sing
去除增加 23,825，merged 预期 234,737 − 23,825 = 210,912。merged 中
保留的 sing 部分正是 pending 范围，属内部 review 数据，绝不进入公开
产物。

## 记录级勾稽（P1 前全量实测，35 项检查全过；检查项随批次动态增减）

1. 基础 snapshot：kind/公开关闭/双仓提交绑定/源白名单（approved、无
   sing）；全部 data_files 逐文件 SHA256/size/record_count 复验。
2. evidence：/2 签名、evidence_sha256 自洽、候选与分类计数；从
   canonical-full 独立重算全部 2,032 候选的双侧语义集、计数、三组
   语义哈希与分类，0 不一致；sing 记录被候选完整划分
   （Σ sing_rule_count = 129,022）。
3. registry/alias：批次 items_sha256、active 批次绑定
   evidence/canonical/签名版本、批准范围按 approval_class 独立复算
   证明、active 项无重复、alias 与 active 范围及声明的
   approval_class 逐项一致。
4. merged：manifest 绑定链、data_files 复验、上述记录级恒等式与
   计数勾稽（canonical − dropped = merged，计数动态推导）。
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
- pending mapping 泄漏（pending 集由 evidence − active 动态推导，
  本批批准后即 P2/P3/P4 共 118 项）：无 v2fly 对应名的 pending label 出现在文件名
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

## 后续补强项（PR #14 审查提出，本批未做）

以下为已列明的后续补强，不在本批范围；本批只完成 approval_class
证明适配与动态计数：

1. ~~分类独立审计~~ 已完成（2027-01-02）：第二实现
   `tools/audit_mapping_classification.py` 全量复算 2,032 候选分类与
   批准状态，0 误批/0 漏批，见 docs/CLASSIFICATION_INDEPENDENT_AUDIT.md
   与 `reports/classification-audit/summary.json`。
2. 反向扫描二进制盲区：当前反向扫描对非 UTF-8 文件跳过内容检查
   （靠 manifest 哈希覆盖身份），二进制产物（如 .srs/.dat）内的
   pending label / sing 来源标记尚无内容级扫描。
3. manifest 全集校验：校验产物树文件全集与 manifest 清单全集一致
   （当前只校验清单内文件存在且哈希相符，未校验清单外多余文件）。
4. ~~build_id 统一~~ 已完成（2027-01-02）：version-correspondence/1
   统一字段（source/database/rules commit、snapshot_manifest_sha256、
   renderer_version、build_id），merged 已落地并重建，Rules 契约 +
   审计校验落地（存量产物 legacy-gap 如实记录），见
   docs/VERSION_CORRESPONDENCE.md。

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
