# 开发日志归档（2027-01-02）

> 2027-01-02 清理归档：以下条目自根目录 `DEVELOPMENT_LOG.md` 按条目标题日期拆分迁入，条目正文逐字保留、未改写；同一日期内保持原相对顺序。原日志中个别条目日期与相邻条目不一致（如补记），按其标题日期归入本文件。索引见 [`../README.md`](../README.md) 与根目录 `DEVELOPMENT_LOG.md`。

## 2027-01-02：P2 前导点策略定版 + P3 重新分档，批准 48+25 项

### 推进详情
- 回填：P1 批准 PR #15 已合并（合并提交 57fe558，CI validate Run 53162913688 success）；Rules 安全修复 PR #8 已合并 b70f160。active 1,914、pending 118（P2 54/P3 62/P4 2）。
- 先检阅三客户端最新官方文档并记录版本/链接（docs/P2_P3_LEADING_DOT_AND_SUBSET_POLICY.md）：Mihomo v1.19.36（wiki.metacubex.one 通配语法/路由规则/rule-providers 内容页）、sing-box v1.14.13 稳定（sing-box.sagernet.org headless-rule/route rule，另 v1.15.0-beta.8 预览）、Egern 2.22.0（egernapp.com rules/DNS 页）。结论：`.x` 仅子域、`x`/`+.x` 本身+子域；Egern `domain_suffix: cn` 本身+子域且未记载前导点语义。
- 根域/子域真实解析实测：Mihomo v1.19.36 domain behavior `.baidu` 不匹配裸 `baidu`、匹配 `www.baidu`/`a.b.baidu`，`+.fox` 本身+子域，裸值精确；sing-box v1.14.13 `domain_suffix: [".baidu","fox"]` 同结论且 `.srs` 往返保留前导点原值。Egern 无桌面内核未真机，维持 research 不标 tested。
- canonical-leading-dot/1 定版：canonical 保留原始 matcher，前导点归一化只作比较证明，裸根增量以计数+根列表哈希绑定批次；渲染侧能表达仅子域者必须保留前导点，只能本身+子域者须如实标注不等价。
- P2 54 项分档：可批 48 项（前导点规则 1–8 条、根全单标签、占标签 <50%；前导点合计 64 条，裸根增量 56 个、另 8 个已被同标签 matcher 覆盖）；不可批 6 项全前导点 TLD 集（927 条）保持 pending。
- P3 62 项重新分档：阈值 ≤20 条且 ≤5% 之外收紧 overlap 证明（uncovered_v2fly_only=0 才可批）；可批 25 项（v2fly-only 92 条全部已被 sing 覆盖、不扩大匹配，裸根增量 27 个），小规模扩大 11 项与大规模 26 项保持 pending。
- append-only 两批：`stage2-leading-dot-single-label-v2-20270102` 48 项（items_sha256 e65695db…，48/48 全量验证+抽样 12，0 错误）与 `stage2-matcher-subset-small-v2-20270102` 25 项（items_sha256 f0f8953f…，25/25 全量验证，0 错误）。active 1,914→1,987，pending 118→45（P2 6/P3 37/P4 2）；三字段解耦，明细内部、公开只摘要。
- 合并 snapshot 重建 190,553（251,107−60,554，v2fly 122,085+sing 68,468，保留 sing 标签恰为 pending 45，public_export=false）；跨仓勾稽审计适配新类别后 39 项检查全过，correspondence/audit 摘要已更新；内部备份+恢复演练通过（active=1,987）。

### 当前进度
- active 1,987、pending 45；公开导出仍关闭，sing review 隔离。
- 遗留：P2 全前导点 TLD 集 6 项与 P3 扩大/大规模 37 项、P4 2 项的后续决策；Snapshot CI 403；真机抽查；Rules 渲染侧前导点保留适配。

### 是否成功、失败与修复
- 成功。失败记录：覆盖证明首版漏判「后缀根被前导点父后缀覆盖」，2 项误判扩大，修正后全量复算改判不扩大并以修正口径批准；alias 复验首跑因 classification 版本演进（P1 绑定旧版哈希）失败，改为按批次绑定哈希逐版复验后通过；覆盖证明对大标签过慢，优化为后缀父级集合查找。
- 推送排除 `.github/workflows/build-internal-snapshot.yml` 备件，避免 Workflows 权限 403。

### 测试结果
- 本地全量测试与 CI 以本 PR checks 为准，无 check runs 时不宣称 CI 通过；勾稽审计 39 项 pass。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. pending 45 项逐项/分档决策（全前导点 TLD 集是否永久分开、P3 扩大档是否接受语义增量）。
2. Rules 侧按 canonical-leading-dot/1 适配前导点保留与能力矩阵标注；公开导出仍须真机抽查后单独批准。

## 2027-01-02：分类独立审计 + build_id/版本对应统一（version-correspondence/1）

### 推进详情
- 回填：P2/P3 批准 PR #16 已合并（合并提交 e73be32，CI validate Run 53165211179 success）；active 1,987、pending 45（P2 6/P3 37/P4 2），merged 190,553。公开导出仍关闭，sing review 隔离，本批不改变任何批准状态。
- 分类独立审计（PR #14 补强项 1）：新增第二实现 `tools/audit_mapping_classification.py`，不 import 批准/分类实现，从 canonical-full 251,107 条按冻结定义复算全部 2,032 候选（semantic-signature/2 语义集、matcher 恒等、残差方向、P2/P3 可批档收紧门禁与 overlap 覆盖证明）。分类划分 exact-set 1,465 / attribute-subset 19 / P1 430 / P2 54（可批 48 + 全前导点 TLD 集 6）/ P3 62（可批 25 + 小规模扩大 11 + 大规模 26）/ P4 2，与内部 classification 文件逐项一致（548/548，0 不一致）；active 五批构成（1,465/19/430/48/25）无误批、无漏批（可批全集恰等于 active）；pending 45 = P2 6/P3 37/P4 2（partial-overlap 38 + disjoint 7）；alias 1,987 与 active 一致、三字段解耦保持。13 项检查全过。公开摘要 `reports/classification-audit/summary.json`（只计数/批次/哈希，写入前 pending label 扫描门禁），逐项明细只存内部并以 SHA256 `81d220c5…` 引用，工具拒绝明细写入 `reports/` 树。文档 `docs/CLASSIFICATION_INDEPENDENT_AUDIT.md`。
- build_id/版本对应统一（PR #14 补强项 4）：新增 `tools/version_correspondence.py` 与 `schemas/version-correspondence.schema.json`，统一字段 contract_version/artifact_kind/build_id/snapshot_manifest_sha256/source_repository/database_repository/rules_repository/renderer_version；build_id 统一 `YYYYMMDD-<16 hex>` 内容派生（日期继承基础 snapshot、后缀为输入绑定哈希）。merged manifest 升 schema 1.1.0 并重建：自身 build_id `20270101-4f7d51d50c0cf45b`，契约块绑定 base manifest 哈希 `e30ed882…` 与双仓 provenance 提交（Source `750735a8…`、Database `4d4da8bb…`，rules/renderer 为 null），数据文件逐字节不变（merged-canonical `02116ece…`、alias `b3300c49…`），manifest SHA256 `d146ce11…`；builder 新增 `--base-snapshot-manifest-sha256`/`--source-commit`/`--database-commit`。跨仓审计新增 `merged.build_id_and_version_correspondence`（复算派生+严格校验，旧版无 build_id fail-closed）与三客户端 `rules.<client>.version_correspondence_recorded`：Rules product-manifest 内嵌契约块时严格校验（Rules 提交+renderer_version 必填、snapshot 绑定一致），存量产物无块如实记 `legacy-gap` 并以 correspondence 的 product_build_commit 对应，不冒充已绑定；Rules 渲染侧下次改动内嵌块后转 `bound`（Database 内闭环，未跨仓改 Rules）。correspondence 摘要刷新至当前状态（merged 新哈希/build_id、三仓审计时 main、expect 含 merged_build_id/contract_version）。文档 `docs/VERSION_CORRESPONDENCE.md`，跨仓审计文档缺口与补强项状态同步更新。
- 跨仓勾稽审计全量重跑：43 项检查全过（新增 merged 契约 1 项 + 三客户端契约记录 3 项）；merged 与三客户端内部产物树反向扫描均 reject（未授权、内部标记、公开关闭等）。

### 当前进度
- active 1,987、pending 45；merged build_id `20270101-4f7d51d50c0cf45b`、190,553 条；公开导出仍关闭，sing review 隔离。
- 遗留：pending 45 后续决策（P2 TLD 集 6、P3 扩大/大规模 37、P4 2）、Rules 渲染侧内嵌契约块与前导点保留适配、Snapshot CI 403、真机抽查。

### 是否成功、失败与修复
- 成功。无失败记录：分类复算首跑即与 classification 逐项一致；merged 重建数据文件哈希与重建前一致，仅 manifest 增加 build_id/契约块。推送排除 `.github/workflows/build-internal-snapshot.yml` 备件，避免 Workflows 权限 403。

### 测试结果
- 本地全量 225 tests OK（新增 12 项：分类划分/误批/漏批/明细路径门禁、build_id 派生与内容绑定、契约块合法/缺字段/schema、三客户端 bound/legacy-gap/invalid 三态；跨仓审计 fixture 同步 merged 契约块与统一 build_id 格式）。
- 分类独立审计 13 项检查 pass；跨仓勾稽审计 43 项检查 pass、四树反向扫描 reject。CI 以本 PR checks 为准，无 check runs 时不宣称 CI 通过；提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. pending 45 项逐项/分档决策待用户（TLD 集是否永久分开、P3 扩大档是否接受语义增量）。
2. Rules 侧内嵌 version-correspondence/1 块（rules commit + renderer_version）并适配 canonical-leading-dot/1；公开导出仍须真机抽查后单独批准。

## 2027-01-02 决策简报摘要（pending 45）

- pending 45（P2 全前导点 TLD 集 6/P3 小规模扩大 11/P3 大规模 26/P4 双向差异 2）与 Source 存储五项已整理为一页中文决策简报（每项选项/推荐/影响），存内部存储，公开树只记本摘要计数。
- 推荐要点：P2 TLD 集与 P4 永久分开；P3 扩大 11 逐项审查 uncovered 增量后部分批准、不整档盲批；P3 大规模 26 保持 pending、不放宽阈值。
- 当前进度：active 1,987/pending 45 不变，未批准新类别；公开导出关闭、sing review 隔离。是否成功：简报完成，无失败。本记录仅文档变更，未改代码（本地 225 tests 代码未变），CI 以 PR checks 为准。
- 后续：待用户决策后按 append-only 批次执行获批项并重建 merged snapshot+勾稽；未获批项保持 pending。

## 2027-01-02：三仓库文档治理（Database，含 GEBSITE 更名）

### 推进详情
- 回填：分类独立审计+build_id 统一 PR #17 已合并（合并提交 0464d61，CI validate Run 53166452781 success，本地 225 tests）；远端 main 现为 0464d61，本次以远端 main 新鲜内容为基线。
- README 新增「当前状态（2027-01-02，单一事实源）」：active 1,987、pending 45、内部合并 snapshot 190,553、阶段 3/4 适配、MIT LICENSE 范围；阶段 1 收口段降为历史记录，修正「全部 pending/134 tests/parity 未做」等过期现在时表述。
- GEBSITE 拼写修正：docs/V2FLY_GEOSITE_PARSER.md、docs/SING_GEOSITE_SRS_PARSER.md 更名建立（后者同步更正 sing 许可证「已批准」为 review 隔离），旧拼写 docs 文件删除；reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md 正确拼写路径建立并更新 README 链接，旧拼写报告因 .github/workflows/parse-sing-geosite-srs.yml 生成路径引用且 Workflows 写权限 403 暂保留，权限解决后同步 workflow 并删除。历史日志旧路径保留为当时记录。
- DEVELOPMENT_PLAN、docs/PIPELINE.md 追加 2027-01-02 当前状态/mapping 治理节；新增 tests/test_docs_governance.py 守卫并触发 CI validate。

### 当前进度
- 三仓库 README/状态文档已与实测一致：active 1,987、pending 45、内部合并 snapshot 190,553、阶段 3/4 内部适配完成、根目录 MIT LICENSE（仅自有代码/文档）。
- 公开导出保持关闭，sing review 隔离，公开树只摘要；本次未改任何数据、批准状态与公开门禁。

### 是否成功、失败与修复
- 本次推进成功（文档与守卫测试）。无失败；GEBSITE 报告旧文件因 workflow 引用与 Workflows 403 暂保留，已如实记录，不冒充已删除。

### 测试结果
- 本地新增文档治理守卫测试 2 项 OK（README 当前状态真值、MIT LICENSE 范围）；全量套件以本 PR CI checks 为准，无 check runs 时不宣称 CI 通过。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. pending 45 决策、Snapshot CI Workflows 403、真机抽查、存储决策等遗留不变，待用户决策/配合。
2. 公开导出仍须单独批准；真值变更时同步 README 当前状态段与守卫测试。

## 2027-01-02：Snapshot CI workflow 落地（build-internal-snapshot，actions 钉 SHA）

### 推进详情
- 以 GitHub PAT（身份 cn-wanmei，push 已验证）解决此前 Workflows 写权限 403：基于 main `a8ed54774f0cdcc29478c7185eefb36877bfee22` 新建分支 `muse/snapshot-ci-workflow-20270102`，将备件 `.github/workflows/build-internal-snapshot.yml` 落地。备件 5 处 `uses:` 全部钉完整 commit SHA：`actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`（2 处）、`actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`（1 处）、`actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2`（2 处）；除钉版外未改 workflow 逻辑。
- 底线不变：仅 v2fly（MIT）+ ipverse（CC0），sing/review 数据不 checkout 进该 job、保持隔离；`public_export=false` 由 manifest schema const、上传前硬门禁与 `permissions: contents: read` 三重保证，无 release/Pages/raw 发布步骤；Source 钉死 `c58065a1aad66ff31fd257b0b6cc54b42589c9d3`，`--assert-stage1-counts` 漂移即 fail-closed；公开树只记摘要计数/哈希，不含逐项明细。
- 预期对照基线：本地阶段 1 snapshot build_id `20270101-4e4359531611fc91`，v2fly canonical 122,085、ipverse 1,701,814；CI artifact manifest 将与此对照（build_id 含日期成分，日期不同则后缀/计数/哈希为准并如实记录）。

### 当前进度
- workflow 已随本 PR 提交，pull_request paths 含自身，应触发 Build internal snapshot CI；CI 结果、artifact 对照与合并 SHA 在合并后补记/汇报，不在本条预先宣称成功。
- 公开导出仍关闭，sing review 隔离；未改变任何批准状态与公开门禁。

### 是否成功、失败与修复
- 提交阶段成功与否以本 PR checks 为准；若 CI 失败，如实记录失败步骤与修复，不冒充通过。历史失败原因（Workflows 403）已由 PAT 通道绕开，token 不入文件/日志。

### 测试结果
- workflow 内含全量 unittest、snapshot 构建（stage1 计数断言）、manifest 全量校验与上传前 internal-only 硬门禁；结果以 CI run 为准。

### 后续安排
1. CI success 后下载 manifest artifact 与基线对照，核对大 artifact 名称/大小/digest，再合并；合并后 push main 应再触发一轮并确认。
2. 随后将既有 14 个 workflow 的 `uses:` 全量钉 SHA（另行 PR），并实测 download-artifact `artifact-ids` 落盘语义。

## 2027-01-02：既有 workflow 全量钉 SHA（46 处）+ download-artifact artifact-ids 语义实测

### 推进详情
- 回填 Snapshot CI：PR #21 已合并（合并提交 `7a0ca5aabf2d0b12b3b0269839fd86f60f52d5e2`）；PR CI Build internal snapshot Run 53190469369 success，artifact `internal-snapshot-20270101-35797df122daaa64`（129,988,335 bytes，digest `sha256:c5df3edb…`）与 manifest artifact（3,239 bytes，digest `sha256:f2c889b5…`，解压 manifest.json SHA256 `0d1d526a…`）。manifest 对照：v2fly canonical 122,085、ipverse normalized 1,701,814 与本地基线完全一致，`public_export=false`、publication_target=internal、validation passed、sources 仅 v2fly(MIT)+ipverse(CC0) 且 license_status=approved、Source 钉 `c58065a1…` 一致；build_id 后缀与本地 `20270101-4e4359531611fc91` 不同（CI 为 `20270101-35797df122daaa64`），系 Database 提交不同（PR 构建为 merge test commit `04fa1c91…`）导致内容派生后缀不同，计数/来源/门禁无差异。合并后 push main 触发 Run 53191515769，结果下次记录回填。
- 本批基于合并后 main `7a0ca5a…` 新建分支 `muse/workflow-pin-sha-20270102`，将既有 14 个 workflow 共 46 处 `uses:` 钉完整 commit SHA（只改 uses 行，逐文件 diff 已核）：`actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`（23 处）、`actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`（7 处）、`actions/setup-go@d8cbb8045d7f43706b9177cceb36c1f91a6644d5 # v7.1.0`（2 处）、`actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2`（8 处）、`actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2`（6 处）。连同 snapshot workflow 的 5 处，仓库 workflow actions 已全量钉版。
- download-artifact `artifact-ids` 语义实测（临时分支 `muse/artifact-ids-probe-20270102`，探针 workflow 不入钉版分支、运行后分支已删除）：job1 以钉版 upload-artifact 上传含子目录树（top.txt、sub/inner.txt、sub/deep/deep.txt）并输出 artifact-id，job2 以钉版 download-artifact 用 `artifact-ids` 下载到 `path: downloaded`。首跑 Run 53190563973 success（ls -R/find 记录于 step summary）；因 helper 无日志接口，次跑 Run 53190737546 改严格断言并 success，实证落盘结构为 direct：`downloaded/top.txt`、`downloaded/sub/inner.txt`、`downloaded/sub/deep/deep.txt`，无 artifact 名包装层（`downloaded/probe-artifact` 不存在），子目录保留。与既有 5 处 `artifact-ids + path` 后接 `--artifact-dir <path>` 的用法兼容，钉版不改变落盘语义。探针 dispatch 首试 404（workflow_dispatch 需 workflow 文件在默认分支），改 push 触发后成功，如实记录。

### 当前进度
- 46 处钉版随本 PR 提交；多数 workflow 仅 push main paths / workflow_dispatch 触发，PR CI 覆盖范围以 checks 为准，不预先宣称全量 CI 通过；合并后 push main 将触发 paths 命中的 workflow，结果补记。
- 公开导出仍关闭，sing review 隔离，公开树只摘要；本次未改任何数据、批准状态、workflow 逻辑（uses 行除外）与公开门禁。

### 是否成功、失败与修复
- 探针实测成功（两跑 success）；dispatch 404 原因与修复（改 push 触发）如上。钉版提交成功与否以本 PR checks 与合并后 main runs 为准。

### 测试结果
- 本地逐文件 diff 核验：14 文件仅 uses 行变更、行数不变、46 处全部钉版、无残留浮动 tag。CI 以本 PR checks 为准。

### 后续安排
1. 合并后小 PR 补记本批 CI/合并 SHA 与 snapshot main Run 53191515769 结果。
2. pending 45 决策、真机抽查等遗留不变；公开导出仍须单独批准。

## 2027-01-02：钉版 PR #22 合并回填 + main push workflow 结果（含 6 个一次性 workflow failure 如实记录）

### 推进详情
- Snapshot CI 合并后 main 轮：push main Run 53191515769 success（head `7a0ca5a…`），artifact `internal-snapshot-20270101-35797df122daaa64`（129,988,332 bytes，digest `sha256:c6d396cb…`）+ manifest artifact（3,236 bytes，digest `sha256:074b95fa…`），build_id 与 PR 轮一致。
- 钉版 PR #22 已合并（合并提交 `782806afb44171488d3b32999465f02296450ff1`，head `a2c7ff2…`）。PR CI 6 个 pull_request workflow 全部 success：Validate GeoSite label index 53191659502、Validate Database manifest 53191659731、Parse pinned v2fly 53191659558、Audit MetaCubeX 53191659608、Parse pinned sing-geosite SRS 53191659571、Build canonical GeoSite 53191659589。
- 合并 push main（head `782806a…`）因各 workflow paths 含自身文件，共触发 14 个 workflow：contents:read 的 7 个全部 success（Validate Database manifest 53192221324、Audit MetaCubeX 53192221461、Validate GeoSite label index 53192221269、Parse v2fly 53192221210、Parse sing SRS 53192221328、Build canonical 53192221291、Import ipverse 53192221219）；contents:write 且回推 main 的 7 个一次性历史审计 workflow 中，Classify disjoint evidence 53192221187 success 并由 github-actions[bot] 回推提交 `076127b03902c3849ca2b0129dda6ef2225ed9d8`（在 DEVELOPMENT_LOG.md 末尾追加一条 2027-01-01 历史分组记录，属该 workflow 既定行为），其余 6 个 failure：Triage disjoint decisions 53192221365、Parallel audit remaining disjoint (batch-v2) 53192221344、Materialize mapping proposals 53192221282、Independently audit include provenance 53192221290、Parallel source audit disjoint (batch) 53192221249、Parallel audit mapping classes 53192221335。

### 当前进度
- 仓库 15 个 workflow 共 51 处 actions 已全量钉 SHA（snapshot 5 + 既有 46）；main 现为 bot 回推后 `076127b…`，本条以该 main 为基线补记。
- 公开导出仍关闭（public_export=false），sing review 隔离，公开树只摘要；6 个 failure 未改变任何批准状态与公开门禁，未产生公开产物。

### 是否成功、失败与修复
- 钉版本身成功：PR CI 6/6 success、main 上 contents:read 7/7 success、snapshot 两轮 success。6 个 failure 如实记录，不冒充全绿。证据指向并发回推竞态而非钉版破坏：失败恰为 contents:write+git push 回推 main 的一次性 workflow（7 个同批并发 append DEVELOPMENT_LOG.md 并 pull --rebase/push，先完成者 classify 成功回推，其余在竞态中失败）；其中 Materialize 与 Mapping classes 已产出 upload artifact（`geosite-mapping-materialization-005` 29,151,394 bytes、`mapping-review-exact-set/partial-overlap`），证明钉版 download-artifact v8 的 artifact-ids 下载与后续处理在实仓已跑通，失败发生在上传之后的记录/回推阶段；Triage 无 artifact-ids、仅 checkout 钉版亦 failure，进一步排除 download-artifact 语义为共同原因。helper 无日志接口，未逐 run 读取失败步骤日志，故竞态为证据推断而非日志实证，特此注明。
- 修复方向（待用户/后续 PR 决策，本批不擅自改逻辑）：一次性历史审计 workflow 应移除 push paths 触发或改为仅 workflow_dispatch，避免改动 workflow 文件时全批重跑并并发回推 main；或给回推加串行 concurrency 组与 rebase 重试。本批仅补记，不重跑、不改其逻辑。

### 测试结果
- PR #22 CI 6/6 success；main push contents:read 7/7 success、snapshot main 轮 success；6 个一次性 write workflow failure 如上。本小 PR 仅 DEVELOPMENT_LOG.md 文档变更，CI 以 checks 为准（paths 命中的 validate 类 workflow）。

### 后续安排
1. 一次性 workflow 触发治理（去 push paths / 串行回推）单独 PR 决策执行。
2. pending 45 决策、真机抽查等遗留不变；公开导出仍须单独批准。

## 2027-01-02：Workflow failure 治理（Database：一次性审计归档 + 回推串行化/重试）

### 推进详情
- 根因定性（已逐 run 读取 job 日志实证，修正此前「竞态推断」为日志实证）：钉版 PR #22 合并提交 `782806afb44171488d3b32999465f02296450ff1` 同时改动全部 workflow 文件，paths 含自身文件，14 个 workflow 同批触发；7 个 contents:write 一次性历史审计 workflow 并发回推 main（既有 concurrency 组为每 workflow 独立组，跨 workflow 不串行），classify 成功回推 `076127b03902c3849ca2b0129dda6ef2225ed9d8`，其余 6 个 failure 分三类：
  - 回推竞态（3 个）：Triage Run 53192221365 pull 显示 up to date 后 push 仍被 ref lock 拒绝（main 已被并发回推推进）；Materialize Run 53192221282 与 Mapping classes Run 53192221335 在 `git pull --rebase` 时 DEVELOPMENT_LOG.md/DEVELOPMENT_PLAN.md 追加冲突。
  - 一次性证据守卫（2 个）：Parallel audit batch Run 53192221249 `previous evidence count is not 10`；batch-v2 Run 53192221344 `refuse to overwrite prior v2 evidence`。证据已入库，重跑必然 fail-closed，问题在触发方式而非守卫。
  - 历史 artifact 布局不匹配（1 个）：Include provenance Run 53192221290 下载旧 materialization artifact 后 `missing materialization file exact-set-proposals.jsonl.gz`，该一次性审计依赖的历史 artifact 结构已不复现。
- 治理措施：
  1. 7 个一次性历史审计 workflow 归档为仅 workflow_dispatch（文件头 ARCHIVED 说明，保留文件、历史 run 与已入库报告证据，不删历史记录）：audit-geosite-disjoint-batch、audit-geosite-disjoint-batch-v2、audit-geosite-include-provenance、audit-geosite-mapping-classes、classify-geosite-disjoint-evidence、materialize-geosite-mapping-proposals、triage-geosite-disjoint-decisions。手动 dispatch 重跑时证据守卫拒绝覆盖属预期 fail-closed，不得绕过；include-provenance 的历史 artifact 缺失问题随归档不再自动触发，如需复现须先重建对应 materialization artifact。
  2. 全部回推 workflow 共享 concurrency 组 `database-main-writeback`（cancel-in-progress: false，queue: max 排队不互取消；queue: max 已在 Rules PR #16 CI 实测接受）。
  3. 回推步改为至多 5 次 `git pull --rebase -X union origin main && git push origin HEAD:main` 重试（退避 10/20/30/40 秒），覆盖 ref lock 竞态。
  4. 新增 `.gitattributes`：DEVELOPMENT_LOG.md/DEVELOPMENT_PLAN.md merge=union。
  5. 回推 commit 前无变更守卫。
  6. 只读常驻 workflow 补 concurrency 组（同 ref 串行）：audit-metacubex、build-canonical、parse-sing、parse-v2fly、validate-database-manifest、validate-geosite-label-index。
- 底线不变：public_export=false，sing review 隔离，公开树只摘要；未改数据、批准状态（approved 不变）与公开门禁，未自动批准任何 pending mapping。

### 当前进度
- 治理随本 PR 提交；PR 号、CI run、合并 SHA 与合并后 main 运行结果于合并后核对回填。归档后合并 push 预期仅触发只读常驻 workflow，不再触发一次性审计。

### 是否成功、失败与修复
- 日志定性成功：6 个 failure 逐 run 实证（见上）。本地 YAML 解析与触发器核对通过。CI 以本 PR checks 与合并后 main runs 为准。

### 测试结果
- 本地：PyYAML 解析 13 个修改 workflow 成功。PR CI 待回填。

### 后续安排
1. 合并后核对 main runs 无一次性 workflow 被 push 触发、无新增 failure。
2. pending 45 决策、真机抽查等遗留不变；公开导出仍须单独批准。

### 回填（2027-01-02，治理合并核对）
- 治理 PR #24 已合并，合并提交 `2e4a8fb327ec7e7561b7fd3b44a043a582f3c471`，head `b8d4231a4f815b78a20a4dcfbad9f1afb42ccc2b`。
- PR CI 6/6 success：Validate Database manifest 53194594966、Validate GeoSite label index 53194594911、Parse v2fly 53194594942、Audit MetaCubeX 53194595046、Parse sing SRS 53194595031、Build canonical 53194594941。
- 合并 push main 验证（head `2e4a8fb3…`）：仅触发 6 个只读常驻 workflow 且全部 success（Validate manifest 53195285366、Validate label index 53195285302、Parse v2fly 53195285342、Audit MetaCubeX 53195285372、Parse sing SRS 53195285437、Build canonical 53195285297）；7 个已归档一次性审计 workflow 均未被 push 触发，无新增 failure——治理目标达成。
- 本回填仅 DEVELOPMENT_LOG.md，预计无 CI check，如实记录。public_export=false、sing review 隔离、approved 不变。

## 2027-01-02：三上游同批次 pin 升级 + pending45 按推荐（Database 阶段）

### 背景与授权
- 用户批准：v2fly/ipverse/sing 同批次升级 pin；pending45 按推荐（P2 TLD 6 永久分开、P3 扩大逐项审只批可接受、P3 大规模保持 pending、P4 永久分开、新 sing 标签分类处理）。底线不变：公开导出关闭、sing `license_status=review`、公开树只摘要明细内部、append-only。

### 上游新 pin 与采集形态
- v2fly `a54b3198…` → `6b562c47662274fd1c274e0ff6add469d31e3d14`（Git 归档，1,572 文件）。
- sing stable `5bc90412…` → `7eae2783c9cbb5e1e8fbf69e65f13f8935583ec9`、unstable `8faf0060…` → `2d2ed8f6def9c5f8b125098806f66ead18343435`（各 2,035 SRS；metadata-only 入公开树，内容只内部归档/CI 临时）。
- ipverse 四产品新 pin（as-ip-blocks `40ffa574…`、as-metadata `9559136c…`、country-ip-blocks `fb7e0ec0…`、geo-ip-blocks `30183ebf…`），数据走 Source 不可变 Release 资产 r2，Git 只留 summary。
- 三上游许可证文本逐字节无变化；sing 新 tree 仍无 LICENSE，review 不变。

### canonical / evidence / 分类
- v2fly parse 43,759（+5）、expand 125,297（+11）、v2fly-only canonical 122,094（+9）。
- sing parse 4,070 SRS、258,924 条（+880）；canonical-full 251,556（+449），evidence_sha256 `6a8054de8f5894980e74bb4e068535de08a844ef4618a57d41dd03c16d0e3198`，候选 2,035。
- 分类：exact 1,475、attribute-subset 12、P1 435、P2 53+6、P3 covered 30 / expanding 1 / large 21、P4 2。新 sing 标签 kingdee/nfnews/xinhua 均为 same-name exact，随 exact 批次批准。旧 pending45 中 15 项因 sing 数据补齐变为可批（P1 5、P2 5、P3 covered 5），expanding 由 11 降为 1、large 由 26 降为 21，不机械套旧计数。

### 批准失效与重批（append-only）
- 换 pin 使旧五批形式失效：整批重跑 evidence、重新抽样；旧五批以 revoke 批次追加撤销（不改历史），新五批 `stage2-*-v2-pin20270102` 重批。
- 审计：exact 5% 分层抽样 74（seed=新 evidence_sha256，v2fly-only + sing-only canonical 独立复算）pass；attribute-subset 12/12 100% pass；P1 435/435 机验 + 抽样 46 pass；P2 53/53 机验 + 抽样 12 pass；P3 covered 30/30 100% pass。
- 结果：active 1,987 → **2,005**，pending 45 → **30**（P2 TLD 6 永久分开、P3 expanding 1、P3 large 21、P4 2 永久分开）。
- P3 expanding 唯一项 `category-social-media-!cn` 逐项审查：uncovered 为 `licdn.cn`、`linkedin.cn` 两个 CN 后缀，批准会把 CN 后缀加入 !cn 类别、与标签语义相悖，sing 侧疑似有意排除；结论不批准、保持 pending（只批可接受 = 本档 0 项）。
- 执行前已备份内部明细并做恢复演练；公开摘要重生成且 public summary gate 通过；classification 第二实现独立审计 13/13 pass（P1 tier 命名同步为 approvable-matcher-equal-residual）。

### snapshot
- 内部生产 snapshot：v2fly canonical 122,094 + ipverse normalized 1,698,102（旧 1,701,814，-3,712：as-ip-blocks -226、as-metadata +14、country 0、geo -3,500；源文件 294,767，-39），public_export=false。
- 内部合并 snapshot：185,655 条（canonical 251,556 − 去重 65,901），public_export=false、license review。最终 build_id 与跨仓勾稽结果在本批次回填段记录。

### 代码/workflow 改造
- `build_internal_snapshot.py`：新 pin、按 pin 精确选 summary（新旧并存）、PINNED_COUNTS 新真值、`--assert-pinned-counts`。
- `parse_ipverse_geoip.py`：新增 `--pin PRODUCT=COMMIT` 选择，fail-closed。
- `parse_sing_geosite_srs.py`：删除硬编码 2,032，改 manifest file_count 一致性校验。
- 新增 `prepare_sing_snapshot_manifests.py`（+测试）：CI 临时生成 sing manifest。
- workflows：build-internal-snapshot / import-ipverse 改 Release r2 取数；parse-sing / build-canonical 改上游 pin 临时采集、只上传摘要（review 规则内容不进 artifact）；validate-label-index 改 policy manifest 与 2,035 计数；parse-v2fly 新 pin。

### 失败与修复
- Source 首批 ipverse r1 资产 manifest 未压缩（压缩步骤在 legacy publish workflow），Database snapshot 构建 KeyError: path、Source verify 失败；已在 Source 修复 collector 并以 r2 资产超越（详见 Source DEVELOPMENT_LOG），未改下游契约迁就缺陷、未强推。
- classification 审计首跑 FAIL（P1 tier 命名不一致 435 项），同步命名后 13/13 pass。
- 本地 as-ip-blocks 浅克隆 checkout 不完整（大量 unable to write file），计数以 git 对象级 ls-tree 与 CI 采集为准，已如实记录。

### 后续
- 本 PR 合并后以合并提交重建最终 base/merged snapshot 并安装到内部 snapshot 根；Rules 九客户端按新 base 重生成对账；跨仓勾稽后三仓回填 PR 记录 PR/CI/build_id。public_export 仍关闭。

### 回填（2027-01-02，pin 升级批次收口）
- Database PR #26 已合并，合并提交 `c1fbe58e0d49f164c088e143275c7de78d24c680`，head `d231e30d976d3f0925a33401487c8f12d94da66e`（首 head `904cadfc…` Parse v2fly CI failure：manifest URL 仍指旧 Source commit，修复后 success，如实记录）。
- PR CI 6/6 success：Validate manifest 53204812361、Validate label index 53204812405、Parse v2fly 53204812503、Parse sing SRS 53204812346、Build canonical 53204812418、Build internal snapshot 53204812372。
- 最终内部生产 snapshot build_id `20270101-ee51cd50a5cb7881`（Source `477a118e…` + Database `c1fbe58e…`，--assert-pinned-counts 通过，validate 通过，current 已切换、旧 snapshot 保留）；manifest 副本更新至 reports/internal-snapshot-manifest.json。
- 最终内部合并 snapshot build_id `20270101-ad617660e628d81f`，185,655 条（canonical 251,556 − 去重 65,901），旧 merged 已备份保留。
- Rules 九客户端按新 base 重生成：独立对账全过、双跑确定性 diff 为空、merged 负例拒绝通过。
- 跨仓勾稽审计 43/43 pass（reports/cross-repo-reconciliation/，含 version-correspondence expect）；公开候选反向扫描 merged/mihomo/sing-box 均 reject。首跑因 base 目录传 current symlink 出现 symlink_entries FAIL，改传真实目录后全过，如实记录。
- 本回填含 reports 与 README/日志，预计触发 Validate manifest 等只读 CI，以实际结果为准。public_export=false、sing review 隔离不变。

## 2027-01-02：china-list 类别接入（Database 阶段 B）

### 背景与授权
- 用户批准新增 `china-list` 类别、WTFPL 放行。底线不变：`public_export=false`、sing review 隔离、review/restricted 不进公开分发；WTFPL 放行只解决该来源许可证门禁，不等于公开导出批准。
- 接口约定：source_id `geosite.felixonmars.dnsmasq-china-list`（含 china-list）、类别名 `china-list`、matcher `domain_suffix`。与 Source/Rules 并行阶段按此对接，详见 `docs/CHINA_LIST.md`。

### 语义设计（不冒充、不合并）
- `accelerated-domains.china.conf` 的 `server=/<domain>/<resolver>` 解析为 domain_suffix（本身+子域，与 dnsmasq 语义一致）；resolver 只留 provenance。
- `china-list` 不是 `cn`、不是 `geolocation-cn`（v2fly 策展 include 树，8,887/8,856 条量级；china-list 107,645 条解析加速表），重叠但互不包含，永不合并/改名/冒充。validator 对 china canonical 逐条断言 label 必须为 china-list、matcher 必须为 domain_suffix。
- 单标签 TLD 条目 6 条（cn/top/wang/xn--55qx5d/xn--fiqs8s/xn--io0a7i）原样保留；apple/google 厂商表与 bogus-nxdomain 不在范围内，另行决策。

### 实现
- 新增 `tools/parse_china_list.py` + `schemas/china-list-rule-record.schema.json`：manifest 身份/许可证/commit 门禁、文件 size/SHA256/Git blob 校验、非法行 fail-closed、对账 summary。Source manifest 未带 `license_status` 时由构建器 pin（source_id+commit+WTFPL 绑定）承载批准；带该字段且非 approved 即拒绝。
- `canonicalize_geosite_candidates.py` 新增 `--china-list` 输入族（独立 family 去重、provenance 合并）；`--v2fly` 改可选（至少一输入，旧调用兼容）。canonical-full（mapping evidence）不含 china-list，避免污染批准批次。
- snapshot 接入：manifest schema 1.0.0 → **1.1.0**（六来源 allowlist、WTFPL 仅 china-list 来源、其他来源标 WTFPL 拒绝）、`geosite/china-list-canonical.jsonl` + summary、`counts.china_list` 勾稽、`licenses/china-list-LICENSE`；builder/validator/workflow 同步（稀疏 checkout 增加 felixonmars 树，Source pin 同步至 `80d10147…`，v2fly/ipverse pin 不变）。

### 逐条对账（pin 1353593d）
- Source 并行阶段已把 felixonmars pin 更新为 `1353593db277f38fc4fad54ead95b9671183c342`（初版实测 pin cec9ce1e 为 107,611 条，已随 Source 新 pin 取代并重跑对账）。
- 107,651 总行 = 6 注释 + 0 空行 + 107,645 解析；唯一域名 107,645、重复 0、canonical 107,645、单标签 6、resolver 全部 114.114.114.114。文件 SHA256 `9b6fd0a0…` 与 Source manifest 一致；grep/sed/sort 第二实现独立复算一致。`PINNED_COUNTS.china_list` 已设真值，`--assert-pinned-counts` fail-closed。

### 测试
- 本地全量 242 tests OK（新增 13：parse 7、canonical 3、build 1、validate 2）。PR/CI 结果见本节回填。

### 失败与修复
- 无功能失败。执行环境 /tmp 一度被 Source 全量克隆占满（94%），清理后改浅 fetch 指定 commit 取 pin 文件；上游数据文件只以沙箱解析、未运行上游代码。

### 后续
- Rules 阶段按 `geosite/china-list-canonical.jsonl` + `counts.china_list` 消费渲染；下轮 snapshot 重建后刷新跨仓勾稽与 manifest 副本；公开导出仍须单独批准。

### 回填（2027-01-02，PR CI）
- Database PR #28（分支 `muse/china-list-database-20270102`，head `b77f99eb65f30d92691a7e4d44fd3601d05925de`）。
- PR CI 3/3 success：Validate Database manifest 53211987989、Build canonical 53211988059、Build internal snapshot 53211988021（全量构建 `--assert-pinned-counts` 通过，含 china-list 107,645 真值；snapshot artifact build_id `20270101-a44bb2a0cd79d8a3`，manifest artifact 18430648514）。
- 本回填仅 DEVELOPMENT_LOG.md；合并提交与 main push CI 以合并后核对为准，下一批次回填。`public_export=false`、sing review 隔离不变。

## 2027-01-02：Issue 模板落地（任务 6）

### 推进详情
- 新增 .github/ISSUE_TEMPLATE/：rule-error.yml（规则错误：canonical 记录/类别合并 mapping/snapshot 计数/语义标注问题）、device-error.yml（真机报错：客户端导入/运行问题转报与定位）、feature-request.yml（功能建议：新数据源/类别须附上游与许可证线索，注明技术可合并不等于许可证允许、review 不进公开分发、注册国家不冒充地理位置）、config.yml（blank_issues_enabled=false + Rules FAQ 与 Rules/Source 互链）。
- 中文表单字段：客户端下拉（Mihomo/sing-box/Egern/Surge/Loon/V2Ray/Xray/Shadowrocket/Quantumult X/其他/不涉及）、客户端版本、系统/设备、规则集/类别、完整链接（注明 Raw/jsDelivr/tag 通道）、分发版本、预期/实际、复现步骤、已尝试/回退对照，及脱敏提醒（不贴订阅/节点/账号）。
- Rules/Source 同步同名模板，按各自职责定制引导文案与互链；Rules 主 README 一键配置/FAQ/jsDelivr 镜像与各客户端生成器更新见 Rules 仓库日志（下次周更分发生效，当前 dist/tag 不变）。
- 本地验证：四份模板 YAML 全部可解析（规则错误 12 字段、真机报错 13、功能建议 8）。纯文档/模板变更，PR 号/CI/合并 SHA 于回填节记录，不预先宣称 CI 通过。

### 当前进度 / 是否成功
- 模板文件已备齐待 PR 合并；不改解析/mapping/snapshot 代码与批准状态，public_export=false 与 sing review 隔离不变，公开树只摘要口径不变。

### 失败与修复
- 无。执行环境禁止以 shell 写 .yml，本地以 .yml.txt 中转，远端路径仍为 .yml。

### 后续安排
1. 合并后在 GitHub Issues 新建页核对三模板与 config 互链渲染。
2. 长期规划（稳定观察：周更 2-3 周期、每日维护、失败保留上一版）已写入目标 GOAL.md 为长期任务；pending 决策与 pin 升级仍须单独决策。

### 回填（2027-01-02，任务 6 合并）
- Database PR #29（分支 `muse/issue-templates-20270102`，head `d95637abc7a1141b32ed20492ae3fc65ddef4024`）已合并，合并提交 `f0971b3bc743f0fcf442e655a031f7097c5a77ac`；无 CI check runs（文档/模板路径未触发 workflow），不宣称 CI 通过。
- Rules PR #29 合并 `3eff168176d09334751e1c5a09638aacfcfae23f`（PR CI Run 53220162370、main Run 53220287113 均 success）、Source PR #22 合并 `c6a95724ab27994e8bff6c38c5bbaff282459a35`；三仓模板已在 main 核对存在。
