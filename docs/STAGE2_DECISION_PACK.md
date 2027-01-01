# 阶段 2 决策包

> 状态：**§1 mapping 批量批准策略已于 2027-01-01 获用户批准并开始执行**（exact-set 1,654 项
> 按机器证据标准批量批准 + 首批 5% 分层抽样审计；partial-overlap 354 分三档、disjoint 24
> 逐项审查）。§3 其余待决策项（LICENSE、公开导出时机、存储策略等）仍为提案，未单独批准。
> 底线不变：不开启公开导出（public_export=false）、sing-geosite 保持 review 隔离、
> 合并产物只进内部 snapshot。
> 数字来源：阶段 1 全量对账实测（mapping 真值 exact-set 1,654 / partial-overlap 354 / disjoint 24）
> 与 2027-01-01 as.json/as.csv parity 实测（见 §2）。

## 1. mapping 批量批准策略提案

### 1.1 核心解耦：批准 mapping ≠ 允许公开分发

必须先讲清三件互相独立的事，任何一件通过都不自动带动另外两件：

| 决策 | 含义 | 当前状态 | 谁批准 |
|---|---|---|---|
| mapping 批准 | 技术上认定 v2fly 与 sing 同名标签规则集等价/可合并，允许进入内部 canonical 合并 | 全部 pending | 用户批准本策略后按策略执行 |
| 许可证放行 | sing-geosite 数据的许可证状态从 review 变为 approved / approved-with-obligations | review，未决 | 用户（许可证风险决策） |
| 公开导出 | 产物进入 GitHub Raw 等公开分发，public_export=true | 关闭 | 用户单独批准 |

因此：即使 exact-set 批量批准通过，合并产物仍只能停留在内部 snapshot，
`public_export_allowed` 仍为 false，直到许可证放行与公开导出分别获批。
实现上须用独立字段表达（`mapping_decision` / `license_status` / `public_export_allowed`），
构建门禁逐项检查，禁止用一个 approved 字段串联三件事。

### 1.2 分层策略

**exact-set（1,654 项）— 建议批量批准，附证据门槛与抽样审计**

批量批准的前提是每一项都机器可验证地满足证据标准，而不是“看起来一样”：

1. 双方规则签名集合严格相等：matcher type/value、label attribute、rule attributes、
   logical context、invert 全部纳入签名（沿用现比较器语义；旧版 1,401/521/110
   即因 matcher 语义错误被作废，证明签名定义必须冻结并版本化）。
2. 输入快照固定：v2fly 与 sing stable/unstable 均为固定 commit，manifest hash 对账通过；
   stable 与 unstable 结论一致（不一致的项自动降级到人工队列）。
3. provenance 完整：每条规则可回溯 source_file_id 与上游 commit。
4. 标签定义无冲突信号：label 名、attribute 语义在两源文档中无已知分歧记录。
5. 批量批准以“策略版本 + 输入快照 hash + 证据清单 hash”为单位留痕，
   任一输入变化（上游更新、比较器变更）使旧批准自动失效、回到 pending 重审。

**抽样审计**：批量批准前随机抽样人工复核，建议比例：
- 首批：5%（约 83 项）且不少于 50 项，按 label 前缀/attribute 分层抽样；
- 抽样发现 1 项实质错误 → 整批暂停，定位根因后扩大到 15% 重抽；
- 后续增量批次（上游更新后新增/变化项）：2% 且不少于 30 项。
抽样结果（样本清单、复核人、结论）随批准记录一并归档。

**partial-overlap（354 项）— 不批量批准，分三档处理**

- 差异仅为 attribute 子集关系且可机器证明（sing = v2fly 某 attribute 子集）：
  可按 exact-set 同等证据标准单独成批，但须用户另行批准该子类策略；
- 差异为少量规则增删（建议阈值：差异 ≤ 双方较小集合的 1% 且 ≤ 10 条）：
  逐项人工审查，批量生成差异报告辅助，结论逐项留痕；
- 其余：保持 pending，内部 snapshot 继续只用 v2fly 单源，不阻塞主线。

**disjoint（24 项）— 逐项人工审查**：数量小，逐项核实标签定义、matcher 类型与来源范围；
结论可以是“确认不等价、永久分开维护”，这同样是有效决策，记录后不再反复排队。

### 1.3 回滚与审计留痕

- 批准记录 append-only：每批一条记录（策略版本、输入 hash、项清单 hash、抽样结果、
  批准人、时间），不修改历史记录；撤销 = 新增一条 revoke 记录。
- 合并产物带 `mapping_batch_id`，回滚 = 以撤销批次重建 snapshot，
  旧 snapshot 保留至新版校验通过（沿用阶段 1 staging/原子切换/失败保留上一版）。
- 每次上游更新后自动重跑分类：exact-set 集合变化即触发增量审查，
  不允许旧批准静默覆盖新数据。

### 1.4 许可证前提

- 本策略只解决“技术等价”问题。sing 许可证未决期间，批准后的合并数据
  仍带 `license_status=review`，内部使用、禁止公开分发。
- 若最终许可证结论为不可合并/不可分发，mapping 批准记录保留为技术结论，
  产物继续 v2fly 单源，不产生返工债务。
- 反之许可证放行后，也仍需公开导出单独批准才可分发。

**需用户批准**：是否接受 exact-set 批量批准 + 5% 首批抽样审计；
partial 子集子类是否另行成批；disjoint 逐项审查的结论权限。

## 2. as.json / as.csv parity review（实测）

对象：Source 归档 ipverse as-metadata（commit 目录 88e78870…），
as.csv 6,297,901 bytes（sha256 76f3e3e5…），as.json 72,698,436 bytes（sha256 684f384d…）。

| 检查 | 结果 |
|---|---|
| 行数 | CSV 126,882 = JSON 126,882 |
| ASN 集合 | 完全相等，无重复，无单边缺失，顺序一致 |
| handle / description | 126,882 项逐项完全一致，零差异 |
| country-code vs countryCode | 305 项差异：CSV 为 `XX`，JSON 为 null（且 country 同为 null）；其余 126,577 项一致 |
| 国家代码种类 | 两边均 241 种（CSV 含 XX，JSON 以 null 表达未知） |

结论：**双格式等价**，唯一差异是未知国家的表达方式（CSV `XX` ↔ JSON null），
不是数据冲突。JSON 额外携带 CSV 没有的字段：metadata.country / origin
（authoritative 122,320、inferred 4,462、overlaid 90、none 10）/ category /
networkRole / registered / geofeeds（非空 4,733）/ lastModified，
以及 stats（36,990 项为 null）与 lastAnnounced（33,702 项为 null）。

建议（阶段 2 执行，需用户确认口径）：
1. 维持只规范化 as.csv 为 `asn-registration-metadata`（现状），as.json 继续 inventory+hash；
2. 新增 parity 校验步骤进导入流水线：行数/ASN 集合/handle/description 严格相等，
   country 允许 `XX↔null` 映射，不符即失败——把本次人工结论变成自动门禁；
3. JSON 独有字段（category、origin、geofeeds 等）是否规范化为新 dataset，
   作为独立决策：价值在 ASN 分类与 geofeed 线索，代价是 schema 与语义治理新增一层；
   建议阶段 2 只做 parity 门禁，字段规范化留阶段 3 按客户端需求定。

## 3. 待决策项（选项 + 推荐 + 代价）

### 3.1 snapshot 存储 / 保留期
现状：本地 snapshot 约 1.35GB/版（hidden_files/work/snapshots/），数据不进 Git；
CI artifact 因 workflow 权限未落地。
- A（推荐）：本地保留最近 3 版 + CI artifact retention 30 天（workflow 权限解决后）；
  manifest 与 summary 进 Git 长期留痕。代价：本地磁盘约 4GB，历史版不可无限回溯。
- B：对象存储/Release 长期归档每版。代价：新增外部依赖与发布面，公开性需单独治理。
- C：只保留 current 1 版。代价：回滚窗口最小，审计复现弱。不推荐。

### 3.2 asn-origin-prefix 呈现方式
现状：528,156 条保留在 snapshot，Egern 内部产物 excluded（逐 ASN 出文件约 19 万个）。
- A（推荐，阶段 3 定）：按需生成——只为用户实际使用的 ASN 出文件，其余保留数据层；
  或提供 union 合并文件 + asn_set 索引。代价：需客户端侧使用习惯输入。
- B：逐 ASN 全量文件。代价：约 19 万文件，仓库/Raw 分发与客户端更新都沉重。
- C：永不呈现，只保留 asn_set。代价：放弃“某 ASN 全部前缀”这类规则能力。

### 3.3 根目录 LICENSE（自身代码许可证）
现状：三仓库均无根 LICENSE，代码默认保留所有权利，他人不可合法复用。
- A（推荐）：MIT，与 v2fly 上游一致、与 CC0 数据不冲突，生态最友好。
  代价：放弃对代码的排他控制（数据许可证不受影响）。
- B：Apache-2.0。代价：多专利条款与 NOTICE 义务，单人项目收益有限。
- C：不加（保留所有权利）。代价：公开仓库但不可复用，与“公开分发规则”的目标相悖。
注意：代码 LICENSE 不改变上游数据各自的许可证与署名义务。

### 3.4 Source 存储策略
现状：约 300,617 个跟踪文件、sources 工作区约 1.3GB、.git（depth 50）约 146MB，
每次全量快照都会继续膨胀。
- A（推荐）：冻结“全量文件进 Git”模式，新快照只存 manifest+hash，
  数据本体转 CI artifact / Release asset / 对象存储，Git 保留可验证索引。
  代价：一次迁移工程 + 消费端（Database sparse checkout）适配。
- B：Git LFS。代价：配额/带宽成本，29 万小文件对 LFS 并不友好。
- C：维持现状。代价：克隆与 CI 持续变慢，仓库体积不可逆增长。
建议阶段 4 执行 A，阶段 2 只定方向、停止新增全量快照进 Git。

### 3.5 公开导出时机与范围
- A（推荐）：阶段 3 客户端适配（Mihomo/sing-box/Egern）+ 真机抽查通过后，
  先公开 MIT/CC0 范围（v2fly + ipverse），sing 与 DB-IP 等继续隔离。
  代价：公开时间最晚，但门禁与署名一次做对。
- B：现在就公开阶段 1 Egern 内部产物。代价：未真机验证、attribution 呈现未定、
  label 含 `!` 的 Raw URL 编码未决，返工与口碑风险高。
- C：长期不公开。代价：项目目标（Raw 分发）落空。
无论何时公开，须用户单独批准，且 review/restricted 永不进入公开集。

### 3.6 GEBSITE 改名方案
现状：`docs/V2FLY_GEBSITE_PARSER.md`、`docs/SING_GEBSITE_SRS_PARSER.md`、
`reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md` 拼写错误；
push_files 不支持删除，强行改名留双份。
- A（推荐）：等删除手段可用（用户本地 git 或 App 权限补齐后用 delete_file 工具）
  一次完成：新文件 + 删旧文件 + 同步 README/workflow 引用，同一 PR。
- B：现在先加正确命名副本 + 旧文件加“已迁移”指针。代价：双份并存易漂移。
- C：不改。代价：拼写错误长期留在公开仓库。
注：连接器工具清单含 delete_file，阶段 2 可实测其可用性（一次批准卡），
若可用则 A 立即可执行。

### 3.7 workflow Source pin 统一与 workflows 写权限
实测现状（Database 15 个 workflow）：Source pin 多版本并存——
`ca35792a`×3、`a2296df6`（含 input 默认）、`be28524`（新 snapshot workflow，本地备好）、
`3c1ebca4`、`6ce13cc0`×2、另有 `main` 浮动引用 1 处；
Actions 全部浮动大版本（checkout@v4 等），未 pin SHA。
阻塞：阶段 1 写 `.github/workflows/build-internal-snapshot.yml` 被 403 拒绝
（GitHub App 缺 workflows 权限）；这是 GitHub 平台规则——App 无 workflows
权限时任何 `.github/workflows/` 路径写入都会被拒，与具体文件无关。
- A（推荐）：用户在 GitHub App 安装设置中补 workflows 权限（或重新授权），
  之后一次 PR 完成：统一 Source pin 到当前 main、浮动 ref 改固定 commit、
  落地 build-internal-snapshot workflow 并验证 artifact。
- B：用户本地手动提交 workflow 变更（妙思备好 patch）。代价：打断自动化链路。
- C：维持多 pin 现状。代价：跨仓输入不一致，旧 pin 可能重现已修复的
  sing approved 误标问题（阶段 1 已记录此类风险）。不推荐。

## 4. 阶段 2 实施计划（Database 补齐，估计 1–2 周）

前提：§1 策略与 §3 关键项经用户批准后启动；未批准项不阻塞无依赖 PR。

| 顺序 | PR | 内容 | 验收标准 |
|---|---|---|---|
| 1 | Database | as.json/as.csv parity 门禁进导入流水线 | 全量 parity 通过；XX↔null 映射有测试；故意篡改 fixture 被拒绝 |
| 2 | Database | mapping 批准记录 schema + 批次留痕工具（只建机制，不执行批准） | schema 校验负例齐全；三字段解耦有测试；approved 仍为 0 |
| 3 | Database | exact-set 证据清单生成 + 5% 抽样审计包（待用户批准策略后） | 证据 hash 可复算；抽样清单分层随机可复现 |
| 4 | Database | 执行首批 exact-set 批准（用户批准后）+ 内部合并 snapshot 重建 | 合并计数对账；public_export 仍 false；回滚演练一次 |
| 5 | Database | partial 子集子类分析与 disjoint 24 项逐项报告 | 每项有结论或明确 pending 理由 |
| 6 | 三仓库 | 根 LICENSE（按 §3.3 决策）+ GEBSITE 改名（删除手段确认后） | 引用无断链；旧文件删除经回读确认 |
| 7 | Database | workflow pin 统一（workflows 权限解决后） | 全部 Source pin = 当前 main；无浮动 main；CI 全绿 |
| 8 | Database/Rules | snapshot 保留策略落地（本地 3 版轮转 + artifact） | 轮转不删 current；失败保留上一版复验 |

工期：PR 1–2 约 2–3 天；PR 3–5 约 3–5 天（抽样人工复核节奏取决于用户/ChatGPT 复核速度）；
PR 6–8 约 2–3 天。合计约 1–2 周，与计划书一致。
每 PR 沿用规范：独立分支、中文 DEVELOPMENT_LOG 记录、测试+CI 证据、失败留痕。
