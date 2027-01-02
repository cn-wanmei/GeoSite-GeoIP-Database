# 开发日志

> 本文件保留索引与当前日志。2026-12-31 至 2027-01-02 的 101 条历史条目已于 2027-01-02 清理归档至 `docs/archive/development-log/`（正文逐字保留）；归档总索引见 [docs/archive/README.md](docs/archive/README.md)。新条目继续追加在本文件末尾；跨月或文件过大时按标题日期拆分归档并更新下表。

## 历史归档索引

| 日期 | 归档文件 | 条目数 |
|---|---|---:|
| 2026-12-31 | [`docs/archive/development-log/DEVELOPMENT_LOG-2026-12-31.md`](docs/archive/development-log/DEVELOPMENT_LOG-2026-12-31.md) | 23 |
| 2027-01-01 | [`docs/archive/development-log/DEVELOPMENT_LOG-2027-01-01.md`](docs/archive/development-log/DEVELOPMENT_LOG-2027-01-01.md) | 67 |
| 2027-01-02 | [`docs/archive/development-log/DEVELOPMENT_LOG-2027-01-02.md`](docs/archive/development-log/DEVELOPMENT_LOG-2027-01-02.md) | 11 |

## 2027-01-02：仓库清理（Database：分支清理清单、日志归档、README 现代化、GEBSITE 旧报告删除）

### 推进详情
- **已合并 `muse/*` 分支清理**：清理前逐一核对 28 个 `muse/*` 分支相对 `main`（`af69f263b11a…`）的 ahead/behind 与关联 PR 合并状态，清单先存档于 `docs/archive/branch-cleanup-2027-01-02.md`（含 tip SHA 与找回方式）：删除 27 个（PR 已合并，或无 PR 且 ahead=0）；保留 1 个（`muse/docs-governance-20270102`，PR 关闭未合并、已被后续分支取代，是否删除待单独决策）。分支实际删除在本清理 PR 合并后执行，执行结果回填本节与清单。
- **DEVELOPMENT_LOG 归档**：原日志 101 条历史条目按标题日期拆分至 `docs/archive/development-log/DEVELOPMENT_LOG-<日期>.md`，正文逐字保留并经条目集合校验无丢失（个别补记条目按其标题日期归档）；根目录 `DEVELOPMENT_LOG.md` 改为索引 + 当前日志，workflow 追加日志的路径不变。归档索引：`docs/archive/README.md`。
- **README 现代化**：保留「当前状态（2027-01-02，单一事实源）」段（仅更新其中旧拼写报告遗留一句为已清理）与核心原则，新增 CI 徽章、三仓分工、守卫（底线）段、文档/报告入口与开发命令；历史里程碑、GeoIP 输入状态、标签导入报告段与阶段 1 收口状态逐字迁入 `docs/archive/README-history-2027-01-02.md` 并标注不得作为当前真值。`tests/test_docs_governance.py` 守卫同步扩展（归档索引存在、旧拼写文件与 workflow 引用不存在）。
- **GEBSITE 旧报告处理**：正确拼写报告 `reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md` 已存在且内容为旧文件的超集；本轮把 `.github/workflows/parse-sing-geosite-srs.yml` 生成输出路径同步为正确拼写，删除旧拼写文件 `reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md`，并更新正确拼写报告的文档治理注记与 `DEVELOPMENT_PLAN.md` 对应行。历史日志中的旧路径为当时记录，保留不改。

### 当前进度 / 是否成功
- 清理变更已备齐待 PR 合并与 CI 验证；不改解析/mapping/snapshot 代码与批准状态，`public_export=false` 与 sing review 隔离不变，公开树只摘要口径不变。

### 失败与修复
- 无（PR 号、CI 结果、合并 SHA 与分支删除结果于回填节记录，不预先宣称）。

### 后续安排
1. 清理 PR 合并后按清单删除分支并回读核对，更新清单执行状态。
2. 保留分支（PR 未合并）是否删除待单独决策。

### 回填（2027-01-02，清理 PR 合并与分支删除）
- Database PR #31（分支 `muse/cleanup-database-20270102`，head `b7627aa20828ab1d30ac1cb4e90aed63b83a389d`）已合并，合并提交 `2b21db7c21a7b34f0a7c5e02eae36d811354ec1b`。
- PR CI 2/2 success：Validate Database manifest Run 53220875728、Parse pinned sing-geosite SRS snapshots Run 53220875759（workflow 生成路径已同步为正确拼写，旧拼写文件删除后全量解析仍通过）；本地文档治理守卫测试 3/3 OK、归档相对链接校验无断链。
- 分支删除：按清单删除 27 个已合并/已进入 main 的 `muse/*` 分支（删除前逐一复核 tip SHA 与清单一致），清理 PR 自身分支一并删除；回读剩余分支为 `main`、保留的 `muse/docs-governance-20270102`（PR #18 关闭未合并，待单独决策）与并发新建的在途分支（不在本轮范围）。清单执行状态已同步更新。
- `public_export=false`、sing review 隔离不变。
### 回填（2027-01-02，任务 6 合并）
- Database PR #29（分支 `muse/issue-templates-20270102`，head `d95637abc7a1141b32ed20492ae3fc65ddef4024`）已合并，合并提交 `f0971b3bc743f0fcf442e655a031f7097c5a77ac`；无 CI check runs（文档/模板路径未触发 workflow），不宣称 CI 通过。
- Rules PR #29 合并 `3eff168176d09334751e1c5a09638aacfcfae23f`（PR CI Run 53220162370、main Run 53220287113 均 success）、Source PR #22 合并 `c6a95724ab27994e8bff6c38c5bbaff282459a35`；三仓模板已在 main 核对存在。

## 2027-01-02：DB-IP Country Lite 解析（Database 阶段，geoip-country / CC BY 4.0）

> 注：本节最初随 PR #32 提交（基于 `af69f263`，PR CI Validate Run 53220979559 + Build internal snapshot Run 53220979586 均 success）；并行仓库清理推进 main 至 `260482a` 后 PR 出现冲突，已重基到新 main（README 现代化版补入 geoip-country 当前状态行，日志归档结构保留），重新推送后以新 CI 为准。

### 推进详情
- 任务4 全链第二阶段：消费 Source pin（main `4fb47f3f393bc2fccea5e230401e6191475eb4a8`，PR #24，CI Run 53220702747 success）归档的 DB-IP Country Lite 2027-01 CSV。
- 新增 `tools/parse_dbip_country_lite.py`：区间 → 最小 CIDR 分解，semantics=`ip-geolocation-country`，类别 `geoip-country`，与 `rir-country`（RIR 注册国家）命名/目录严格分开；ZZ 未知保留。fail-closed：manifest pin/许可证/署名漂移、归档哈希、官方 MD5/SHA1、区间重叠/倒置、国家代码非法、(CC,CIDR) 重复均拒绝。
- 计数：区间 664,531（IPv4 373,805 / IPv6 290,726）→ canonical 1,318,583 CIDR（IPv4 612,591 / IPv6 705,992），251 个国家/地区代码，CN 9,970→15,353，ZZ 18→18；钉版计数入 PINNED_COUNTS，`--assert-pinned-counts` 守卫。
- snapshot schema 1.1.0 → 1.2.0：七来源 allowlist（CC-BY-4.0 仅 DB-IP）、counts.dbip_country_lite、data_files 新增 records/source-files/summary、license_files 7 份；DB-IP 来源以 `upstream_release=2027-01` 钉版（不伪造 git commit），manifest 强制署名文本 `IP Geolocation by DB-IP — https://db-ip.com` + attribution_url，CC BY 4.0 legalcode 随 snapshot（licenses/dbip-CC-BY-4.0-LICENSE）；校验器逐条复核 semantics/CIDR/国家/重复/计数勾稽。
- build-internal-snapshot workflow：SOURCE_COMMIT 升级至 `4fb47f3f…`，sparse checkout 增加 DB-IP 树，paths 增加新工具/schema/测试，summary 增加 geoip-country 行。
- 文档：docs/DBIP_COUNTRY_LITE.md 新增，README 语义隔离段更新。

### 当前进度
- 本地测试：parse/validate/build fixture 子集 21 tests OK（含新增 test_parse_dbip_country_lite 3 项）；全量 snapshot 由 PR CI build-internal-snapshot 以钉版计数断言验证，结果回填。
- public_export=false 不变，sing review 隔离不变。

### 是否成功、失败与修复
- 本地 /tmp tmpfs 放不下全量 records.jsonl（约 567 MB），本地只做 fixture 与流式计数复算，全量以 CI 为准，不宣称本地全量通过。

### 后续安排
1. Rules 各客户端渲染 geoip-country（能力矩阵/unsupported 登记）+ 署名全链（文件头/catalog/README/manifest/ATTRIBUTION）。
2. 重新分发 dist 新 tag，逐条对账 rendered+unsupported=canonical，Raw 回验。

## 2027-01-02：google-cn / apple-cn 全链补齐（Database 阶段，full/精确语义）

### 推进详情
- 背景：用户现用上游 MetaCubeX/meta-rules-dat，其 google-cn/apple-cn 来自 felixonmars dnsmasq-china-list 的 google.china.conf（117 行）/apple.china.conf（165 行），Meta 按 `full:` 精确匹配编译。此前 docs/CHINA_LIST.md 将两厂商表列为范围外、另设类别；本次用户要求补齐即批准另设。Source 已归档两文件+manifest（WTFPL，用户已放行该来源，pin `1353593d…`）。
- 语义决策：google-cn/apple-cn matcher 全部为 `domain`（full/精确），与 Meta 等量；刻意窄于 dnsmasq `server=/domain/` 的后缀原义（改 domain_suffix 会扩大到未列出子域、与 Meta 集不等量），差异已在 docs/CHINA_LIST.md 与解析器 docstring 明示。china-list 保持 domain_suffix 不变。三类别互不合并，也不并入 cn/geolocation-cn、google/apple。
- `tools/parse_china_list.py` 新增 `--category china-list|google-cn|apple-cn`（默认 china-list 向后兼容）；schema `china-list-rule-record` 以 allOf 钉死 label↔rule_type↔source_path 配对；canonicalize 增加 label↔matcher 门禁（google/apple-cn 出现 domain_suffix 即拒绝）。
- snapshot schema 1.2.0 → 1.3.0（七来源不变，含并行合入的 DB-IP geoip-country，不回退）：counts 新增 google_cn/apple_cn，data_files 新增两类别 canonical+summary（canonical 三文件独立），felixonmars source file_count=3、total_bytes 为三文件之和；validator 逐条复核三类别标签/matcher/WTFPL 与计数勾稽。
- 逐条对账（pin 1353593d 实测 + grep/sed/sort 第二实现复算）：google 117 行 = 3 空 + 2 注释 + 112 条，唯一 112、重复 0、canonical 112；apple 165 行 = 165 条，唯一 165、重复 0、canonical 165；resolver 全为 114.114.114.114。钉版计数入 PINNED_COUNTS，`--assert-pinned-counts` 守卫。注意 117 是 google 文件行数、条目 112。
- 文档：docs/CHINA_LIST.md、README 当前状态、build-internal-snapshot workflow summary 同步。

### 当前进度 / 是否成功
- 本地：全量 248 tests OK（parse/build/validate/canonicalize 子集 43 tests）（新增 google/apple 精确语义、schema allOf 反例、validator 扩大拒绝等）；真实 Source 文件三类别 parse+schema+canonical 实测计数如上。全量 snapshot 以 PR CI build-internal-snapshot 钉版计数断言为准，结果回填。
- `public_export=false` 不变，sing review 隔离不变，DB-IP geoip-country 不回退。

### 失败与修复
- 并行 DB-IP 已推进 Database main 至 `5bb0e06`（schema 1.2.0/七来源），与任务描述的六来源基线不同；本批以最新 main 为基、schema 顺延 1.3.0，未回退 DB-IP。

### 后续安排
1. Rules 渲染全客户端（mihomo/sing-box/egern/surge/loon/quantumult-x/v2ray/xray geosite.dat；Shadowrocket 维持现状不分发）+ 逐条对账门禁，pin 升级至本批 Database 合并提交。
2. dispatch publish-dist 新 tag（rN 递增），Raw 回验 google-cn 112 / apple-cn 165 各客户端条数；失败保留上一版 dist。

## 2027-01-02：Claude 审查修复 A 线（Database：reports/ sing 明细摘要化与门禁扩围）

### 核实结论（先独立核实，不照单全收）
- Claude 指控**属实**：以远端 main `686be673e11269c39a18840f36fda5664deb2436` 为准经 GitHub API 逐文件核对，`reports/geosite-mapping-review-evidence{,-v2,-v3}/` 共 158 个 JSON，其中 **149 个含 sing 规则明细、合计 5,203 条 sing 规则**（含 matcher 值与 canonical_id），与 Claude 所述 149/5,203 精确一致；示例 `reports/geosite-mapping-review-evidence-v3/tiktok.json` 含 sing 44 条。
- 另查出同类存量：其余 9 个 evidence JSON（标签级明细）、`reports/geosite-mapping-review-batch-004/{exact-set,partial-overlap}.{json,md}`（1,654+354 逐项候选）、`reports/geosite-disjoint-decision-queue.json`（110 项）与 8 份 disjoint 分类/分诊/审查 MD（逐项标签/分组）。原 R4 门禁 `check_public_summaries` 只扫 `reports/mapping-approvals/`，上述明细全部在门禁之外公开可读。

### 推进详情
- 上述 171 个文件全部改为**摘要版**（计数/matcher 类型计数/原文件 SHA256/字节数/license_status=review/public_export_allowed=false），不含 matcher 值、canonical_id 与逐项标签对；原明细全文（reports/ 195 文件）移入内部存储 `hidden_files/internal-mapping-details/public-reports-sing-detail-20270102/`，MANIFEST 已更新（aggregate SHA256 `9166223745b2…`）并独立备份至 `hidden_files/backups/internal-mapping-details-claude-fix-a-20270102/`。
- **门禁扩围**：`tools/mapping_approval.py` 的 `check_public_summaries` 改为扫描整个 `reports/`（JSON/JSONL/MD/TXT），新增 sing 明细结构检测（rules.sing/v2fly 规则列表、matcher_value、canonical_id、mapping_id、candidates/entries 逐项列表、序列化明细文本标记）；计数/哈希与 Rules 产品摘要块不误杀。CLI 明细输出拒绝路径由 `reports/mapping-approvals/` 扩至整个 `reports/**`。
- **CI 接入**：`validate-database-manifest.yml` push/PR 路径新增 `reports/**`，新增步骤 `check-public-summaries --dir reports`。
- **回归测试**：`tests/test_public_mapping_summaries.py` 新增 5 项（全 reports 树过门禁、植入 sing 明细 JSON/MD/JSONL 样本应被拒、计数哈希放行、CLI 拒绝 reports/**）。
- **Actions 产物清理**：核实 Database 未过期产物 112 个，确含 sing 明细的 39 个删除（sing-geosite-parsed-rules 8、geosite-canonical-candidate-snapshot 17、geosite-mapping-materialization-005 4、mapping-review-exact-set 5、mapping-review-partial-overlap 5；内容性质经抽样下载核对文件名/大小确认）；摘要类、v2fly（MIT）、internal-snapshot（无 sing）、ipverse、label-index（仅标签元数据）保留。删除清单与结果见回填节。
- 历史说明：明细已存在于 Git 历史/forks/clones，摘要化当前树不能抹除；不改写 Git 历史（底线）。public_export_allowed=false 是数据字段、非访问控制。

### 当前进度 / 是否成功
- 变更已备齐待 PR/CI；本地未运行仓库测试（执行环境限制，见回填），以 PR CI 全量 unittest + reports 门禁为准，不预先宣称通过。批准状态、snapshot 与分发范围未改动，sing review 隔离与公开导出范围不变。

### 失败与修复
- 无（PR 号、CI、合并 SHA、产物删除结果于回填节记录）。

### 后续安排
1. PR 合并后回读 main 确认 reports/ 摘要化与门禁生效，删除已合并分支。
2. 后续任何 workflow 回推 reports/ 明细将被 validate 门禁在 push 后检出（fail-closed 告警）；新明细只进内部存储。

### 回填（2027-01-02，PR/CI/产物删除结果）
- Database PR #35（分支 `muse/claude-fix-a-reports-gate-20270102`，提交 `46fe1c379743cbeeb9fa01188502fe88de2a325f`，175 文件）；PR CI Validate Database manifest Run 53230411396 success（含全量 unittest 与新增 reports 门禁步骤）。本地未运行仓库测试：本地克隆内容触发执行风险检查，按限制改走 GitHub API 核实 + CI 全量验证，如实记录、不宣称本地通过。
- Actions 产物删除完成：39/39 删除成功（HTTP 204），Database 未过期产物 112 → 73。清单（名称×数量）：geosite-canonical-candidate-snapshot×17、sing-geosite-parsed-rules×8、mapping-review-exact-set×5、mapping-review-partial-overlap×5、geosite-mapping-materialization-005×4；逐个 ID/大小/过期时间清单存内部存储（public-reports-sing-detail-20270102/_deleted-artifacts.json）。保留：摘要类、geosite-v2fly-parsed-rules（MIT）、internal-snapshot（无 sing）、ipverse、geosite-label-index-full（仅标签元数据）、metacubex 审计摘要。注意：已归档 workflow 中引用被删 artifact-id（如 materialize 的 18390642608）的手动重跑将 fail-closed 失败，属预期；如需重跑须重新生成并只进内部存储。
- Source 侧存量登记见 Source PR（docs/PUBLIC_REVIEW_STOCK_REGISTER.md）；sing SRS 4,064 不删除、不改写历史。

## 2027-01-02：GEOIP 服务集全链纳入（Database：geoip-service 标准化，schema 1.4.0 八来源）

### 推进详情
- 用户批准 GEOIP 按上游许可纳入后，Loyalsoldier/geoip Release `202612310016`（release 分支提交 `5f9d62ce7792bc54d7ce7597baed6194d9519b3a`）四服务集 google 6,733 / netflix 122 / telegram 12 / twitter 20（合计 6,887，v4 3,097 / v6 3,790）标准化为独立命名空间 `geoip-service/{google,netflix,telegram,twitter}`，semantics `service-prefix`，记录新增 `category` 字段、`country_code` 恒 null；与 `geoip-country`（DB-IP 地理位置）、`rir-country`（RIR 注册）严格区分，不冒充、不合并，不生成 geoip.dat。
- 新增 `tools/parse_loyalsoldier_geoip_service.py`：Source 归档 manifest 的 pin/双许可证/MaxMind 署名/每文件哈希/字节/条数/家族计数逐项 fail-closed，非规范 CIDR、重复、类别外文件拒绝；产物 `geoip/loyalsoldier-geoip-service.{records,source-files}.jsonl` + summary。
- `build_internal_snapshot.py`：snapshot schema 1.3.0 → 1.4.0、七来源 → 八来源，新增 `counts.loyalsoldier_geoip_service` 与 pin 计数断言（4 文件 / 6,887 / 四类别条数），双许可证文件（`licenses/loyalsoldier-CC-BY-SA-4.0-LICENSE` + `loyalsoldier-GPL-3.0-LICENSE`）随 snapshot 携带，sources 条目登记 release/commit/署名/MaxMind URL。
- `validate_internal_snapshot.py` + schema：allowlist 新增 `geoip.loyalsoldier.geoip`（`CC-BY-SA-4.0 AND GPL-3.0-only`），新增 `schemas/geoip-loyalsoldier-source-file.schema.json`，逐条校验 source_file_id/category/semantics/country_code=null/规范 CIDR/重复/计数家族对账，双许可证路径集与哈希校验；`geoip-source-record.schema.json` semantics 新增 `service-prefix` 与 `category` 枚举。
- 许可证/保留口径：上游双许可文本未划分代码/数据范围，两份全带；署名逐字含 MaxMind GeoLite2 句；仅最新版分发、旧版 30 天内销毁（Source 只归档最新版、dist 旧 tag 30 天内删，Git 历史/fork 无法抹除如实记录）；放行仅限四类别固定发行，`geoip.maxmind.geolite2` 镜像源仍 restricted，`public_export=false` 不变。
- 测试 fixture 同步：build/validate snapshot 测试新增 loyalsoldier 四类别 5 条 fixture 与双许可证断言，新增 parser 单元测试（类别/semantics/署名、许可证漂移拒绝、哈希漂移拒绝）；`build-internal-snapshot.yml` sparse checkout 新增 Loyalsoldier 归档路径、触发路径与 summary 行，Source pin 更新至 GEOIP 合并后 main。
- 文档：新增 docs/GEOIP_SERVICE.md，README 当前状态新增 geoip-service 条目并同步 schema 1.4.0/八来源表述。

### 当前进度 / 是否成功
- 变更经独立分支/PR 推进，以 PR CI（validate + build-internal-snapshot 全量构建与逐条校验）为准；本地未运行克隆仓库代码（执行风险检查限制，与此前 A/B 线口径一致），自己新写的 parser/采集逻辑以 CI 与 fixture 验证，不预先宣称通过。PR 号、CI run、合并 SHA 于回填节记录。

### 失败与修复
- 无（CI 若失败，原因与修复于回填节记录；失败保留上一版 snapshot/dist，不覆盖）。

### 后续安排
1. PR 合并后 Rules 更新 Source/Database pin 并 dispatch publish-dist 新 tag，走新门禁全量验证（逐条对账/类别集合/dat 解码/上一版比较），Raw 回验 GEOIP 四类别条数；失败保留 r6。
2. 上游新版发布时按 30 天口径升级 pin 并移除旧归档/旧 dist tag。

### 回填（2027-01-02，GEOIP 全链收口）
- Database PR #36 已合并 `fc09f6a1405b58b720d38de17da6ac917dcc11dc`（CI Validate Run 53233383194 + Build internal snapshot Run 53233383192 success，schema 1.4.0 八来源全量构建与逐条校验）。CI 修复记录：schema sources/license_files 计数与 upstream_release 模式、fixture IPv6 家族计数、幂等 pins_match release_commit。
- Source PR #29 合并 `5d3643bc`、Rules PR #42 合并 `3814beca`，dist 新 tag `rules-20270102-r7` 发布成功（dist `6db49450`，24,548 文件，build_id `20270102-654598712ac16bcc`），GEOIP 四类别八客户端条数 Raw 回验一致。Database description/topics 已设置（此前为空）。
- 遗留：上游新版时全链升级 pin；旧 dist tag 按 30 天口径 2027-02-01 前删除；真机抽查未做。

## 2027-01-02：sing A+C 派生补齐 + pending 30 收尾（Database）

### 推进详情
- 用户决策 **A+C**：sing-geosite 数据不放行（`license_status=review`、`public_export_allowed=false` 不变，继续隔离）；属性变体类别由 v2fly（MIT）canonical `rule_attributes` 派生补齐。先核实真实数量：sing 463 个单属性变体中 363 个与既有分发变体同名，**100 个不存在**（734 条规则）——根因是此前变体按属性精确集合命名（`label@ads+telemetry`），这些标签的单属性规则全部带第二属性，无 `label@ads` 文件；另有 101 个已有单属性变体少收多属性规则（2,444 个值），与 geosite.dat 属性过滤语义不一致。
- 派生规则（可证明）：`label@a` = label 中属性含 `a` 的全部规则；`label@a+b` = 属性集恰为 {a,b} 的既有精确集合变体（保留，无文件删除）；基础标签不变。新增 `tools/attribute_variant_derivation.py`（只读 v2fly canonical、绝不读 sing 数据）+ `reports/attribute-variants/summary.json`（只计数/哈希）+ `docs/ATTRIBUTE_VARIANT_DERIVATION.md`。工具内证明断言：单属性变体 ⊆ 基础标签、精确集合并集 = 单属性并集（按标签标注）、精确集合变体 ⊆ 其命名的每个单属性变体，任一失败 fail-closed。
- pin 2027-01-02 量化（v2fly `6b562c47`，canonical 122,094 条）：基础标签 1,572；精确集合变体 502（11,418 值）；单属性派生变体 484（13,010 值，@cn 171/@ads 136/@telemetry 111/@!cn 66，覆盖全部 463 个 sing 变体名 + 21 个 v2fly 独有）；新增 100 类别（@telemetry 68/@ads 25/@!cn 4/@cn 3，734 条）；扩充已有 101 类别（+2,444 值）；变体类别总数 502 → **602**。覆盖关系只用标签名计数核对，未把 sing 明细写入公开树。
- **pending 30 逐项收尾**（任务 6）：active 2,005 / pending 30 / 候选 2,035，逐项结论归档内部存储（明细只存内部，公开 `reports/mapping-approvals/pending30-closure-summary.json` 只计数/哈希，内部明细以 SHA256 `8cef1203…` 标识，MANIFEST 已更新并备份）：P2 全前导点 TLD 集 6 + P4 双向真实差异 2 = **永久分开 8**；P3 large 21 + P3 small-expanding 1 = **保持 pending 22**；本次新批准 **0**。理由与重开条件见 `docs/PENDING30_CLOSURE.md`：结论绑定 pin 2027-01-02 与 semantic-signature/2 + canonical-leading-dot/1，pin 升级须重新取证复算，永久分开默认不重开，保持 pending 项落入可批分档仍须走既有批量批准策略、不得自动批准。A+C 后 pending 结论只影响内部合并 snapshot 去重口径，不影响公开分发。
- 测试：新增 `tests/test_attribute_variant_derivation.py` 4 项（派生计数/证明、pin 摘要真值、pending30 摘要分布、reports 全树 R4 门禁）；本地全量 **260 tests OK**。

### 当前进度 / 是否成功
- Database 侧完成；Rules 侧 IR 派生 + 全客户端渲染 + canonical 门禁派生证明同步推进（见 Rules DEVELOPMENT_LOG 同日条目）。**不发布 dist**（仍为 tag `rules-20270102-r7`），等统一分发时生效：新增 100 类别 ×各客户端、101 类别内容扩充、无路径删除。PR 号/CI/合并 SHA 于回填节记录。

### 失败与修复
- 无。本地克隆为 fresh clone（旧 `~/workspace/github-review` 未运行）；推送走 PAT helper 通道。

### 后续安排
1. 统一分发时验证新增/扩充类别逐条对账与上一版比较（纯新增+扩充）。
2. 上游 pin 升级时重跑派生摘要与 pending 复算；sing 放行仍须用户单独决策。

### 回填（2027-01-02，PR/CI/合并）
- Database PR #38（分支 `muse/sing-ac-pending30-20270102`，提交 `bf0f7e88e1a04a5e5fcf61f289f426d1ccb708a6`，7 文件）；PR CI Validate Database manifest Run 53244923750 **success**；已合并 `4becd2c7f0b9216b9009526914beab284be6946d`。
- Rules PR #45 同步合并（见 Rules 日志）；dist 未发布，仍 tag `rules-20270102-r7`，派生类别等统一分发生效。pending 30 结论分布：永久分开 8（P2 TLD 6 + P4 2）、保持 pending 22（P3 large 21 + expanding 1）、新批准 0；active 2,005 不变。

## 2027-01-02：geoip-service 补齐上游全部服务类（4→10 类，Database 阶段）

### 推进详情
- 用户批准补齐：同一固定发行 202612310016 新增 cloudflare 917、cloudfront 249、facebook 124、fastly 95、tor 739、private 28，合计 9,039 CIDR（v4 5,010/v6 4,029）。
- parse CATEGORIES、validate LOYAL_CATEGORIES、PINNED_COUNTS、两 schema category 枚举与 counts 字段、workflow 摘要、README/docs 同步十类；snapshot schema 保持 1.4.0（counts 字段增补）、八来源不变。
- 许可证/署名/保留口径不变：CC-BY-SA-4.0 AND GPL-3.0-only + MaxMind 署名，仅最新版、旧版 30 天销毁。

### 当前进度 / 后续
- PR/CI/合并 SHA 于回填节核对；Rules 全客户端渲染、逐条对账后重新分发，失败保留上一版。
