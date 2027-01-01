# 内部映射元数据公开暴露评估（审查 R4）与执行记录

> 2027-01-01 ChatGPT 独立审查 R4：内部 alias/registry 已进入公开仓库，
> `public_export=false` 只是产物字段、不是访问控制。§1–§5 为评估与选项
> （原文保留）；用户已于 2027-01-01 决策选 A（公开仓库只留计数/哈希/摘要，
> alias/evidence 明细转内部存储），执行记录见 §6。本文本身不含任何映射明细。

## 1. 现状：什么已经公开

Database 仓库为公开仓库。以下文件已合并进远端 main（PR #10，合并提交
398a82b），任何人可经 GitHub 网页/Raw/clone 读取，`public_export=false`
不构成任何访问限制：

| 文件 | 公开内容 |
|---|---|
| `reports/mapping-approvals/registry.json`（远端版） | exact-set 批次 1,654 项：sing 标签名、v2fly base 标签名、attribute、mapping_type、rule_count、语义集合 SHA256；批次绑定 evidence/canonical hash、上游 source_snapshots（含 sing stable/unstable commit、许可证字段）、抽样样本清单与审计结论、批准人/日期 |
| `reports/mapping-approvals/alias.json`（远端版） | 1,654 条 alias：同上标签对 + rule_count、semantic_sha256、批次 id、mapping_decision/license_status/public_export_allowed 字段 |
| `reports/mapping-approvals/evidence-summary.json` | 候选/分类计数、canonical 记录数与 hash、source_snapshots、抽样审计摘要 |
| `reports/mapping-approvals/partial-disjoint-report.json` | partial 354 分档与 disjoint 24 的标签名、双方计数、matcher 计数、决策状态 |

本地工作副本另有未合并的 attribute-subset 21 项批次（registry/alias 合计
1,675），**尚未 push、未公开**；其是否入库与本评估的推荐直接相关。

未公开的内容：规则本身（域名/关键词等 matcher_value）不在上述文件中；
sing 规则数据、合并 snapshot、canonical 全量文件均未进入公开仓库。
公开的是「映射元数据」：标签对关系、规则计数与语义集合哈希。

## 2. 风险评估

1. **许可证语义风险（主要）**：sing-geosite 为 GPL-3.0-or-later 且项目内
   license_status=review（未放行）。公开标签对+计数+哈希不等于分发 sing
   规则数据本身，标签名与计数通常属事实性元数据；但「哪两个标签语义
   等价」是本项目对 sing 数据的派生结论，在许可证审查未完成前公开，
   可能被解读为已实质利用/再分发 review 数据的派生信息，且与项目底线
   「review 数据不得进入公开分发」的字面表述存在张力。是否构成许可证
   义务触发，须用户/法律判断，本文不下结论。
2. **不可撤回性**：Git 历史、fork、clone、缓存使已公开内容无法真正
   收回；删除文件或改写历史只能降低后续可见性，不能消除已传播副本，
   且改写公开仓库历史会破坏所有引用（提交 SHA、PR 记录、审计链）。
3. **完整性/误读风险**：第三方可能把 alias 当作已放行的公开映射直接
   使用，绕过 license_status=review 与 public_export=false 的门禁语义；
   字段声明对机器消费者无强制力。
4. **低风险面**：不含规则值、不含凭据/个人信息；哈希不可逆推规则集合
   （但可被持有上游数据者用于比对确认等价关系，这正是其审计用途）。

## 3. 选项与代价

### A. 维持现状 + 明确公开元数据范围（文档化接受）
- 做法：承认 registry/alias 为公开审计元数据，在 README/决策包写明
  公开范围仅限标签对/计数/哈希、规则数据与合并产物不公开；
  `public_export=false` 语义收窄为「客户端规则产物不公开分发」。
- 代价：许可证语义风险由用户显式承担；底线表述须同步修订，避免
  「说一套做一套」。收益：审计链完整、可复现性最强、零迁移成本。

### B. 后续批次只留 hash，明细迁私有存储（推荐，见 §4）
- 做法：已公开的 1,654 不动（见不可撤回性）；自下一批次起，公开仓库
  只提交批次级承诺：batch_id、item_count、items_sha256、evidence/
  canonical hash、source_snapshots、抽样审计结论与样本 hash——足以
  防篡改与对账，但不含逐项标签对。逐项 registry/alias 明细存私有
  存储（私有仓库或对象存储，访问控制+备份），CI/构建以只读凭据拉取，
  校验 items_sha256 后使用。
- 代价：私有存储的可用性/备份/凭据管理成为构建依赖；外部复现者无法
  独立核对逐项映射（只能核对 hash 承诺）；本地未合并的 21 项明细
  不再进公开仓库，须先建私有存储再继续批准流程。

### C. 全部迁私有 + 公开仓库删除明细并改写历史
- 做法：同 B，且对公开仓库做 history rewrite（filter-repo）移除
  registry/alias 明细，force-push。
- 代价：破坏全部历史引用与审计链、所有 clone/fork 失效、已传播副本
  仍存在（收益仅为降低可见性）；与 append-only 治理原则冲突。
  **不推荐**，除非用户/法律明确要求。

### D. 仓库转私有
- 代价：与项目「最终 GitHub Raw 公开分发」目标冲突，且同样收不回
  已公开内容。**不推荐**。

## 4. 推荐

**B + A 的文档化部分**：

1. 已公开 1,654 项明细不删除、不改写历史（不可撤回，删除只损审计链）；
   在决策包/README 明确其为公开审计元数据、公开范围以 §1 为界，
   规则数据与合并产物继续隔离——此点须用户确认接受许可证语义风险。
2. 自下一批次（含本地 21 项与 `/2` 重新验证批次）起执行 B：公开仓库
   只留批次 hash 承诺与审计摘要，逐项明细进私有存储；私有存储选型
   （私有 GitHub 仓库 vs 对象存储）与 CI 凭据方案由用户批准后另行实施。
3. 在 B 落地前，暂停向公开仓库新增逐项映射明细（与 partial 21 项、
   LICENSE 暂停合并的既有决定一致）；本地明细文件保留不动。
4. `public_export=false` 字段保留，但文档明确其非访问控制；真正的
   访问控制只能来自仓库可见性与私有存储权限。

## 5. 待用户决策

- 是否接受 §1 已公开元数据的许可证语义风险（选项 A 部分）；
- 私有存储选型与是否授权创建（选项 B 部分）；
- 若法律意见要求更强处置，再评估 C 的历史改写代价。

## 6. 执行记录（2027-01-01，用户决策 A，本地准备、未 push）

用户决策 A 对应本文 §3 选项 B 的做法并更进一步：当前树明细也摘要化
（不只后续批次）。执行结果：

1. **当前树摘要化**：`reports/mapping-approvals/` 四个文件全部改为
   `summary_only` 摘要，只留计数、批次 id、哈希与结论——alias 摘要
   （alias_count 1,675；批次 exact-set 1,654 / attribute-subset 21 及
   各自 aliases_sha256）、registry 摘要（2 批次、active 1,675、逐批
   items_sha256/抽样计数与 sample_keys_sha256/审计结论，无 items、
   无抽样键清单）、partial-disjoint 摘要（三档计数 21/3/330、
   disjoint 24 及决策计数）、evidence-summary（本已是计数/哈希/审计
   摘要，保留原文并加 R4 追溯字段）。每份摘要以
   `internal_detail_file.sha256` 标识内部明细文件，不写内部路径细节。
2. **明细内部存储**：四份完整明细原样保存于项目内部存储（goal
   hidden_files 下的 internal-mapping-details，含 MANIFEST.json 记录
   每文件 sha256、来源批次、保存日期 2027-01-01）。内部 registry 为
   权威明细，`validate-registry` 对其校验通过（active 1,675）。
3. **历史不可抹除（如实记录）**：exact-set 1,654 明细已随 PR #10 进入
   公开仓库，Git 历史、fork、clone 与缓存中的副本无法通过摘要化当前
   树抹除；本次不删历史、不改写历史、不 force-push。attribute-subset
   21 明细此前仅在本地、从未 push，摘要化后亦不进入公开树。
   `reports/` 下其他历史审计报告不在本次范围，未改动。
4. **门禁**：`tools/mapping_approval.py` 新增 `summarize-public`
   （由内部明细生成公开摘要）、`check-public-summaries`（扫描公开树，
   逐项明细字段/序列化映射键一律拒绝）；明细类命令（evidence/sample/
   audit/approve/alias/report-partial-disjoint）的输出与 approve 的
   registry 路径若指向 `reports/mapping-approvals/` 直接拒绝。测试
   `tests/test_public_mapping_summaries.py` 固化该门禁。
5. **后续 PR 规则**：公开仓库只写摘要；新批次明细先入内部存储并更新
   MANIFEST，再以 `summarize-public` 生成摘要提交。公开导出继续关闭、
   sing 保持 license_status=review 隔离，本决策不改变许可证结论。
