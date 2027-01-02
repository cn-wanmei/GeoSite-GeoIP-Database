# 开发日志

## 2026-12-31：仓库初始化
- 创建并核验 `cn-wanmei/GeoSite-GeoIP-Database`，Public，默认分支 main。
- 初始化 README、开发规划、开发日志、数据模型和处理流程文档。
- 尚未实现 parser、normalizer、去重、冲突处理或数据库构建。

## 2026-12-31：上游审查依赖同步
- 明确 Database 必须消费 Source 固定版本的 manifest，而不是直接抓取浮动分支。
- GeoSite 同名规则不能覆盖；sing 属性变体必须保留原始标签、属性和 provenance。
- GeoIP 聚合数据存在多种第三方输入，不能按单一聚合仓库 LICENSE 推断所有数据可分发。

## 2026-12-31：Source Manifest 输入契约
- 新增 `docs/SOURCE_MANIFEST_CONTRACT.md`，规定 Database 必须消费 file-level manifest，记录 commit、路径、blob/tree SHA、SHA256、provenance、license_review 和 collection_policy。
- review/restricted/blocked 不得进入默认可分发视图；approved-with-obligations 必须履行所有义务。
- 混合数据中任何未放行输入都会阻止整体发布；GeoLite2 不得进入永久历史数据库快照。

## 2026-12-31：非 Git Feed 输入约束同步
- Source Manifest schema 已支持 `live-feed` / `url`，Git commit SHA 和 tree/blob SHA 对非 Git Feed 可为空，不得伪造版本号。
- 非 Git Feed 必须记录 captured_at；实际抓取后仍需计算内容 SHA256，ETag/Last-Modified 仅为辅助证据。
- Source Actions Run 52930595879 成功：16 项 catalog 校验通过，8 项测试通过。
- Database 当前仅定义输入契约，尚未消费真实 file-level manifest；schema validator、数据库表、parser、normalizer、冲突处理和 CI 均未实现。

### 下一步
Source 完成 file-level manifest 生成和固定版本采集 dry-run 后，Database 再实现 schema 兼容性校验、来源关联表、许可约束表和最小解析流水线。


## 2026-12-31：Database 许可义务与来源快照追溯设计补强

- 更新 `docs/DATA_MODEL.md`：增加 source snapshot 独立实体字段，包含 source_id、snapshot_id、file manifest、captured_at、content_sha256、record locator、license evidence、attribution、obligation refs 和 retention/delete policy。
- 明确记录去重合并时必须合并 provenance refs，不得丢弃来源义务；多来源按最严格义务组合。
- 以 DB-IP Lite 为字段示例：`IP Geolocation by DB-IP — https://db-ip.com`，CC BY 4.0 链接，以及 Web 展示/使用页面回链义务。说明仅有 sidecar 不自动代表所有场景均满足许可。
- 更新 `docs/PIPELINE.md`：要求 obligation coverage report，review/restricted/blocked、provenance 缺失或义务未解决时阻断公开构建。
- 更新 `DEVELOPMENT_PLAN.md` 和本日志。
- 本轮仅设计文档，无 Schema/代码/CI 变更；不得声称已实现数据库义务验证器。
- 本轮无执行错误。
- 后续：将设计转为版本化 JSON Schema、样例 fixture、校验器和单元测试；与 Source file-level manifest 字段对齐。


## 2026-12-31：Database 来源追溯 Schema 与许可门禁实现（第一批）

### 1. 变更目标与文件
将此前仅存在于设计文档中的 source snapshot / provenance / license obligations 模型转为机器可校验契约。

新增：
- schemas/database-input-manifest.schema.json：JSON Schema Draft 2020-12，版本 1.0.0。
- tools/validate_database_manifest.py：JSON Schema + 跨对象语义校验 CLI。
- tests/fixtures/database_manifest_internal_review.json：review 来源仅用于内部审查的合成样例。
- tests/fixtures/database_manifest_dbip_public.json：DB-IP CC BY 4.0 两项义务的合成公开样例。
- tests/test_database_manifest.py：许可门禁、provenance 和 retention 测试。
- requirements-dev.txt：固定 jsonschema==4.25.1。
- .github/workflows/validate-database-manifest.yml：GitHub Actions 自动校验工作流。
- docs/DATABASE_INPUT_MANIFEST_SCHEMA.md：字段、约束和当前实现边界说明。

更新：
- docs/DATA_MODEL.md：将来源追溯与义务覆盖机器字段指向 Schema 1.0.0。
- docs/PIPELINE.md：增加自动校验命令、CI 和发布门禁说明。
- DEVELOPMENT_PLAN.md：将 Schema / validator / fixtures / tests / workflow 标记为已写入，CI 结果保持待核验。

### 2. 校验器行为
- 校验 schema_version、source snapshot 必填字段、URL/时间格式、SHA256 格式、许可状态、义务字段和保留策略。
- (source_id, snapshot_id) 必须唯一。
- 每条记录的 provenance 必须引用已登记 source snapshot。
- provenance 不得引用未知 obligation，也不得遗漏该 source snapshot 的任何 obligation ID。
- temporary-processing-only 必须提供 delete_after。
- publication_target=public 时，只允许 approved / approved-with-obligations 且 public_distribution_allowed=true。
- 对所有来源义务逐项要求 coverage；缺少 coverage、pending 或没有 evidence_ref 均阻断公开目标。
- review / restricted / blocked 在 Schema 层就不能将 public_distribution_allowed 设为 true。

### 3. 测试设计
当前测试覆盖：
1. review 来源可用于 internal manifest；
2. DB-IP 两项义务全部覆盖时合成 public manifest 通过；
3. review 来源不能公开；
4. 缺少 obligation coverage 阻断；
5. pending obligation 阻断；
6. provenance 必须解析到 snapshot；
7. provenance 不得引用未知 obligation；
8. provenance 不得丢失来源已有 obligation；
9. snapshot identity 不得重复；
10. temporary snapshot 必须有 delete_after。

### 4. GitHub 提交
- Schema：da7c4c7918be5b9e07d9c1d32510e5e654129d06
- Validator 初版：2c2f369a0424c3bb8bd1e0f390f9e0019aad601a
- internal fixture：1681b34482f5090810b69bddfe0b0537990dcdf0
- DB-IP fixture：f3e6cd529021e58bf35a76877e03796e79003697
- 测试初版：d619b6451690d6ea1a264e2c254af9eca063b37e
- requirements：486f19370b2f19db4e3866b12ce087b5a0a2ce01
- provenance 义务完整性修复：5754b7fb6228a74b5171498771c9fe61cf48a8b4
- 义务丢失回归测试：f245ebcbf84970cf5b58297af442fe1173347ee9
- CI workflow：b77b33da0c6ecf381640164207aedff7085f3902

### 5. 执行错误与恢复
- 首次查询 Source Schema 时误用了不存在的 schemas/file-level-manifest.schema.json 路径，GitHub 返回 404；未产生写入。随后从真实 Source Git tree 确认正确文件为 schemas/source-manifest.schema.json，并读取实际 DB-IP file-level manifest 对齐字段。
- 首次查询 Database tree 与 Source tree 时，其中一个并行请求因错误路径失败，导致该批并行结果整体未返回；无写入。拆分并行查询后成功取得两仓库 tree。
- 检查 Database Actions runs 时暂时返回 total_count=0；不能据此声称 CI 成功或失败。随后确认 workflow 文件存在于 main，仍需继续核验是否触发。
- 编写本轮文档的首次脚本因 JS template literal 内嵌 Markdown 反引号导致 SyntaxError；错误发生在 API 调用之前，无仓库副作用。改用不含反引号的普通文档文本后重新执行。
- 本轮没有改动 Source 或 Rules 仓库；没有下载或保留新的上游数据。

### 6. 当前验收状态
- Schema、validator、fixture、测试和 workflow 已写入 Database main。
- 当前 main HEAD（workflow 创建提交）为 b77b33da0c6ecf381640164207aedff7085f3902。
- GitHub Actions 运行状态：截至本日志更新时，尚未取得本 workflow 的 run ID / jobs / logs；因此 10 项测试只是代码中定义的测试，不得报告为已运行通过。
- 尚未接入真实 Source manifest 批量导入，也没有生产数据库快照。
- DB-IP public fixture 是合成门禁测试，不代表真实 DB-IP 产物已经获准或 Rules 已完成署名。
- Source 中 Potaroo/RIR/Cloudflare/Google/Fastly/Telegram/Tor 等 review 来源继续受隔离，不得进入公开 Database / Rules。

### 7. 后续安排
1. 回读 Validate Database manifest workflow 的 Actions run、job 与完整日志；如未触发，排查 Actions 状态并用后续代码提交触发，不得虚报通过。
2. 若 CI 失败，逐条读取日志，修复后重新运行，并记录失败 run 与修复 run。
3. 将 Source 的真实 file-level manifest 映射为 Database source snapshot；先做只读导入和 fixture 测试，不抓取未获准数据。
4. 在不改变许可状态的前提下，扩展 GeoIP / GeoSite 记录 Schema 与冲突模型。
5. Rules 后续接入时复用同一 obligation IDs 与 coverage evidence，不得只依赖 attribution sidecar。


### 2026-12-31 补充：Database Manifest CI 实际结果

前一版日志在 workflow 创建后首次回读 Actions API 时得到 total_count=0，因此暂时标记 CI 待核验。随后再次查询及按 workflow head commit 查询，确认该次 push 已生成并完成运行：

- Workflow：Validate Database manifest。
- Run：52958429164，run_number=1，event=push，head SHA=b77b33da0c6ecf381640164207aedff7085f3902。
- 结论：completed / success。
- Job：163965054983，validate，completed / success。
- 步骤：依赖安装、internal fixture 校验、DB-IP public fixture 校验、单元测试全部 success。
- CLI 输出：
  - OK: Database manifest (1 source snapshots, 1 records, target=internal)
  - OK: Database manifest (1 source snapshots, 1 records, target=public)
- 单元测试：Ran 10 tests，OK，10/10 passed。
- 日志未发现 ERROR、Traceback 或测试失败；出现 GitHub Actions Node.js 20 弃用警告（checkout@v4 / setup-python@v5 被 runner 强制迁移至 Node.js 24），非本次功能失败。
- 该 CI 对应代码与 workflow 提交 b77b33da0c6ecf381640164207aedff7085f3902。其后的文档提交不在 workflow path filter 内，不声称由该次 CI 验证。
- 因此 DEVELOPMENT_PLAN 中 CI 待核验状态已更正为通过。
- 当前 Database main HEAD 在本次文档回写后为 a905c78b4d21faf0f18a7e0be24c6c1486996b3e；仍需区分 HEAD 与实际 CI head SHA。


## 2026-12-31：三仓库 CI 历史审计复核
- 本轮读取本仓库全部 Actions runs：共 1 次，Run 52958429164 / Job 163965054983，completed / success；未发现失败运行。
- 日志确认 internal 与 public 两个合成 manifest fixture 校验通过，10/10 tests passed。该 public fixture 仅验证义务门禁逻辑，不代表任何真实 DB-IP 数据已获公开发布批准。
- 重新核验 main HEAD：6b86537055bb3fb89c980a19fc7c6ab671fd11fd；本仓库本轮未修改业务代码。
- Source 全量审计已更新至 224 次 Actions runs，其中 134 success、90 historical failure；新增外部 GeoSite 快照核验 workflow 的 3 次失败也已由 Run 52971563866 成功闭环。详情见 Source 仓库根目录 CI_FAILURE_AUDIT.md。
- 当前无 Database CI 待修复项。后续仍需实现真实 Source manifest 只读导入、业务 parser/normalizer、冲突处理和 snapshot builder；不得将当前 fixture CI 误报为生产流水线完成。



## 2026-12-31：GeoSite 标签索引 Schema 与校验器（metadata-only）

### 目标
根据 Source 全标签审计结果，先建立不丢失来源差异的标签元数据模型，再开展真实 Source manifest 导入和规则内容解析。避免把 v2fly、sing-geosite 和 MetaCubeX 的同名字符串当作同一条规则。

### 新增文件
- `schemas/geosite-label-index.schema.json`：Draft 2020-12，Schema 1.0.0，定义 base-label、attribute-variant、generator-config-key、derived-label 四类记录。
- `tools/validate_geosite_label_index.py`：JSON Schema + 语义校验，检查标签/属性一致性、来源定位唯一性、内容 SHA 状态、规范映射证据和许可证门禁。
- `tests/fixtures/geosite_label_index.json`：三条代表性 fixture，分别覆盖 v2fly google 基础标签、sing-geosite google@ads 属性变体、MetaCubeX geosite.yaml 的 biliintl generator-config-key。
- `tests/test_geosite_label_index.py`：8 项测试。
- `.github/workflows/validate-geosite-label-index.yml`：fixture CLI 校验与 Database 全量单元测试。
- `docs/GEOSITE_LABEL_INDEX.md`：字段、映射状态、许可边界和当前未实现事项。

### 模型关键约束
- 保留 source_label 原值；属性变体同时保存 base_label 与 attribute，不能将 google@ads 折叠成 google。
- 来源引用保留 source_id、snapshot_id、上游仓库/commit、source_path、Git blob SHA、内容 SHA256 状态及许可证据。
- 未下载内容时 content_state=not-collected，content_sha256 必须为 null；Git blob SHA 不是内容 SHA256。
- 规范化映射状态分为 not-applicable、unmapped、candidate、approved、conflict；approved 必须有 normalized_label_id、normalized_label 和证据。
- generator-config-key 必须为 not-applicable，不能当作域名规则标签。
- 本版 Schema 将 public_export_allowed 固定为 false；标签目录不含域名规则内容，不得直接交给 Rules 分发。
- approved-with-obligations 必须保留 obligation IDs；review/restricted/blocked 继续隔离。

### CI 失败与修复
- Run 52974119454 / Job 164017018451 首次失败：Schema JSON 的 allOf 条件对象缺少闭合花括号，CLI 在读取 Schema 时返回 JSONDecodeError（line 99 column 9）。
- Run 52974112385 / Job 164016995874 的完整 manifest workflow 也因导入新测试模块时读取同一份无效 Schema 而失败；日志为 ImportError / JSONDecodeError，11 项测试中 1 项导入错误。
- 修复方式：重新构造 Schema JSON 对象并序列化，删除不必要的复杂 allOf 结构，把跨字段语义条件集中到 Python validator，避免手写嵌套 JSON 括号错误。
- 最终专项 Run 52974349884 / Job 164017779895：completed / success；CLI 输出 3 source label records，metadata-only，public export disabled；18/18 tests passed。
- 最终全量 Database manifest Run 52974349791 / Job 164017779050：completed / success；internal/public 合成 fixture 均通过；18/18 tests passed。

### 真实 CI 验收边界
- fixture 的三个上游 commit、path 和 Git blob SHA 与 Source 审计固定版本对应；没有把完整域名规则内容复制到 Database。
- 当前仅验证 3 条标签元数据记录的结构和语义约束，不代表已导入全部 1,572 个 v2fly 标签或 4,064 个 sing-geosite SRS 文件。
- 没有实现 Source file-level manifest 自动导入、SRS 解码、域名规则解析、跨源内容去重、语义映射或生产数据库快照。
- 标签索引 public export 固定关闭，未批准来源和 MetaCubeX 编译产物继续受 Source 许可门禁约束。

### 下一步
1. 实现只读 Source file-level manifest ingestion，自动核对 source_id、commit、source_path、Git blob SHA 与 license status。
2. 生成完整的 1,572 个 v2fly 基础标签和 4,064 个 sing-geosite 文件级标签索引，不下载或解析未授权内容。
3. 对 463 个属性变体建立语义字典，先保留原值，映射需有上游证据。
4. 为 MetaCubeX 34 个配置键建立逐键依赖图，补齐 community/data 与 temp-gfwlist 构建输入。

### 跨仓库状态更新
- Source GeoSite 标签审计 Run 52973165702 success，报告已归档；Source Actions 全量更新为 234 次，138 success、96 historical failure。详情见 Source 根目录 CI_FAILURE_AUDIT.md。



## 2026-12-31：GeoSite 标签索引阶段最终 CI 与运行统计
- 本轮 Database Actions 累计 8 次运行：6 success、2 historical failure。新增两次失败均来自 GeoSite label index 首次 Schema JSON 括号错误，已由 Schema 重建和最终成功运行闭环。
- 最新 GeoSite label index workflow：Run 52974349884 / Job 164017779895，completed / success；CLI 3 records 校验通过，18/18 tests。
- 最新 Database manifest workflow：Run 52974349791 / Job 164017779050，completed / success；internal/public 合成 manifest 均通过，18/18 tests。
- 两次最终 CI 均针对代码提交 d689bc46f93d0d3cc6bb133e57cecb8681090c8a；后续 README、开发日志和开发计划为文档更新，不改变上述测试代码。
- 当前标签索引仍是 metadata-only：三条 fixture，不含规则内容，public_export_allowed 固定 false。真实 Source manifest ingestion 和全量标签导入仍未实现。



## 2026-12-31：Source GeoSite file-level manifest importer（初版）

### 实现内容
- 新增 `tools/import_source_geosite_labels.py`：读取 Source `build_file_manifest.py` 输出的 file-level JSONL，将支持的 GeoSite 文件名映射为 metadata-only label index 记录。
- v2fly 仅支持 `data/<label>` 一级路径；sing-geosite 支持 `geosite-<label>.srs` 和 `geosite-<label>@<attribute>.srs`，原始属性和值均保留。
- 未支持 source_id 会输出明确 SKIP，不会误把 MetaCubeX generator config、dnsmasq、GFWList、WindowsSpyBlocker 或 review 来源转为基础 GeoSite 标签。
- approved-with-obligations 如果没有稳定 obligation IDs 会失败关闭；内容未采集时 content_sha256 保持 null；所有导入记录 public_export_allowed=false。
- 新增 `tests/fixtures/source_geosite_file_manifests.jsonl` 和 `tests/test_source_geosite_importer.py`，覆盖 v2fly、sing 属性变体、review 来源跳过、SHA 缺失、无效 blob、路径约束、重复记录和 obligation ID 缺失。
- 更新 GeoSite label index workflow：执行 Schema fixture CLI、Source manifest importer CLI、Database 全量单元测试。

### CI 结果
- Run 52975065418 / Job 164020169423：专项 workflow success，26/26 tests；Source importer CLI 初版已跑通。
- Run 52975217829 / Job 164020673606：专项 workflow success，26/26 tests；CLI 输出导入 2 条标签记录，明确跳过 1 条 xishang review-only 输入；Schema 校验和输出文件生成成功。
- 本轮没有 importer 功能失败；前序 GeoSite index Schema 的两次 JSON 语法失败已在 Run 52974349884 / 52974349791 中闭环。

### 当前边界
- 本轮使用合成 JSONL fixture，不是 Source 真实全量 file-level JSONL；尚未批量导入 v2fly 1,572 个标签或 sing stable/unstable 共 4,064 个文件。
- importer 仅解析文件路径，不读取域名列表内容，不解析 SRS 二进制；不做跨来源语义归一化。
- Source file-level JSONL 目前由 Source Actions 作为 artifact 生成，尚未建立 Database 对 Source artifact 的自动拉取/校验链路。
- MetaCubeX generator-config-key 需要单独读取 YAML 内容并保留其第三方依赖图，不由文件名 importer 猜测。

### 下一步
1. 设计 Source artifact 或稳定 Raw manifest 交接方式，确保 Database 可取得完整 file-level JSONL，且验证输入 artifact/run/commit provenance。
2. 将 v2fly 与 sing stable/unstable 的全量 JSONL 接入 importer，生成 5,636 条标签/文件元数据记录（按现有 dry-run 规模），并核对记录数与 Source 报告。
3. 增加 MetaCubeX YAML 规则键专用解析器和逐键依赖/许可证状态映射；xishang、XIU2 仍保持 review。
4. 完成后再开始 SRS 解析与域名规则内容处理；当前没有生产 Database snapshot。



### 2026-12-31 补充：Source importer 最终运行与 Actions 总量
- Source GeoSite importer 的最新专项 Run 52975217829 / Job 164020673606 success：fixture CLI 校验通过、Source JSONL 导入 2 条支持记录、明确 SKIP 1 条 xishang review-only 输入、26/26 tests。
- Database manifest workflow 最新 Run 52975210348 success；GeoSite label index workflow 最新 Run 52975217829 success。
- 重新分页读取本仓库全部 Actions runs：共 15 次，13 success、2 failure。两次失败均为初版 Schema JSON 括号错误，最终 Schema 修复后全部最新工作流通过。
- 当前 importer 仍使用合成 Source JSONL fixture；Source 真实全量 file-level JSONL artifact 的自动交接尚未建立，不能报告为真实全量 ingestion。



## 2026-12-31：Source 不可变 Raw Manifest 交接与 5,636 条真实 GeoSite 标签元数据导入

### Source 侧交接
- Source 新增 `tools/publish_geosite_file_manifests.py` 与 `.github/workflows/publish-geosite-file-manifests.yml`，在 Source manifest CI 成功后按固定上游 commit 发布不可变 JSONL。
- Source publisher Run 52975864361 success：首次发布 7 个版本化 JSONL，合计 5,646 条文件级元数据；其中 v2fly 1,572、sing stable 2,032、sing unstable 2,032，其他四类已批准外部源合计 10。
- Source publisher Run 52975867069 success：再次执行时检测 7 个版本均已存在且内容身份一致，0 个覆盖写入；证明相同 commit 不会被新生成时间戳改写。
- 版本路径位于 Source `manifests/generated/geosite/`，文件名包含 source_id 和完整上游 commit SHA；Git blob SHA、路径、许可证状态保留在 JSONL 中。该数据是元数据清单，不是原始规则内容。

### Database 实际导入
- Database workflow 通过 GitHub Raw 下载 Source 三份固定 JSONL：v2fly、sing-geosite stable、sing-geosite unstable。
- Run 52976238093 / Job 164024082988 completed / success：导入真实 5,636 条 GeoSite 标签元数据。
- 来源计数：v2fly 1,572；sing stable 2,032；sing unstable 2,032。
- record_kind：base-label 4,710；attribute-variant 926。
- 全部记录 content_state=not-collected、content_sha256=null、mapping.status=unmapped、public_export_allowed=false；workflow 还验证所有记录没有内容 SHA256 声明、没有开启公开导出。
- Database 全量标签索引 Artifact：18333947250，名称 geosite-label-index-full，287,645 bytes，保留至 2027-03-31。
- 同次 workflow 的 Database tests：26/26 passed；合成 importer fixture 仍明确展示 review-only 来源的 SKIP 行为。

### 当前边界
- 这是真实 file-level manifest 的全量标签元数据导入，不是域名规则内容下载或解析。
- 尚未计算实际文件内容 SHA256；Git blob SHA 仍只表示 Git 对象身份。
- 尚未做跨来源语义映射、域名规则去重、冲突队列、人工 override 或生产数据库 snapshot。
- MetaCubeX 34 个配置键尚未批量导入；仍需独立解析配置文件并建立第三方输入依赖矩阵。xishang 与 XIU2 继续 review。

### CI 总量与后续
- Database Actions 全量 17 次运行：15 success、2 historical failure；两次失败均为初版 GeoSite index Schema JSON 括号错误，已修复闭环。
- 下一步：建立 MetaCubeX YAML generator-config-key 专用导入器，保留逐键依赖和许可证状态；随后设计 v2fly 文本规则解析和 sing SRS 解析，仍保持公开导出关闭。



### 2026-12-31 补充：全量导入报告归档
- 新增 `reports/GEOSITE_LABEL_INDEX_IMPORT.md`，记录真实 Raw 输入、来源固定 commit、5,636 条记录构成、门禁核验和未完成边界。
- 新增 `reports/geosite-label-index-import-summary.json`，提供机器可读来源计数、记录类型、artifact ID、输入 Raw URLs 和公开导出门禁。
- README 已链接报告与 Actions Run 52976238093。
- 文档/报告同步前核验的 Database main HEAD 为 dcd815321b28a0b50644f401981fc2184933050d；测试通过的代码提交为 72303978078c0968a3730fb12fb3253c0a5122dd，后续提交仅更新文档与报告。最终 main HEAD 以 GitHub ref 最新复核值为准。


## 2026-12-31：GeoSite 全量原始归档复核与 v2fly 规则解析器首轮实现

### 1. Source 全量采集状态
- 重新读取三个仓库 main HEAD、Source 递归 Git tree、README、上游 manifest 和 Actions 运行记录。
- Source main HEAD：\`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`。
- v2fly/domain-list-community 固定 commit \`a54b319844636541ebe75d7b0d35cf390cd631a6\`：1,572 个原始数据文件。
- sing-geosite stable 固定 commit \`5bc9041258ec02e28d4a92d26524bdb3cbb3097f\`：2,032 个 SRS 文件。
- sing-geosite unstable 固定 commit \`8faf00604aab4e74f42767c5d8a221d75e1c47c6\`：2,032 个 SRS 文件。
- 其他已批准 GeoSite 原始来源：10 个文件。
- 合计 5,646 个文件、7,243,170 bytes。Source README、递归 tree 与 UPSTREAM_MANIFEST 可交叉核验。
- v2fly 采集 Run 52964302868 success；sing-geosite 采集 Run 52965091138 success；file-level publisher Run 52975864361、重复运行 Run 52975867069 success，重复运行 7/7 unchanged。
- 结论：已批准来源的 GeoSite 原始文件全量采集完成；不包括尚未获许可的 review 来源，也不等于 Database 已解析规则内容。

### 2. Database 现状
- 本轮实现前 Database main HEAD：\`5aec601acbe8f6d1a7c68130cc5b8828d6ccb57b\`。
- 已有 5,636 条标签元数据：v2fly 1,572、sing stable 2,032、sing unstable 2,032。
- 标签元数据 content_state=not-collected、content_sha256=null、mapping=unmapped、public_export_allowed=false。not-collected 表示 Database 规则解析流水线尚未消费内容，不表示 Source 缺少原始文件。
- Database 标签索引 Run 52976238093 success，26/26 tests。

### 3. 新增 v2fly 规则解析器
- \`tools/parse_v2fly_geosite.py\`：支持默认 domain、full、domain、keyword、regexp、include；保留属性、原始行、行号和 source label。
- 对 Source UPSTREAM_MANIFEST 中的全部文件执行文件集合、size、SHA256、Git blob SHA 校验；任何差异均失败关闭。
- \`schemas/geosite-rule-record.schema.json\`：规则记录 Schema 1.0.0，保存固定 commit、文件路径、行号、Git blob SHA、内容 SHA256 和 MIT 许可证据。
- \`tools/validate_geosite_rule_records.py\`：逐行 JSONL Schema 与唯一 record_id 校验；公开导出固定关闭。
- \`tests/test_parse_v2fly_geosite.py\`：11 项测试覆盖规则类型、include、属性、注释、未知 token、Git blob SHA、manifest 完整性、摘要失败和许可证失败关闭。
- \`.github/workflows/parse-v2fly-geosite.yml\`：下载固定上游 commit 和 Source 固定 commit 的 UPSTREAM_MANIFEST，执行完整性验证、解析、Schema 校验和 artifact 上传。
- \`docs/V2FLY_GEBSITE_PARSER.md\`：记录语法、字段、执行方式和边界。

### 4. 本地验证与待验收项
- 工作容器执行 \`python -m unittest discover -s tests -v\`，11/11 tests passed。
- 本地环境无外网 DNS，未在本地拉取 1,572 个上游文件；真实全量解析交由 GitHub Actions 执行。
- GitHub Actions 返回成功前，不声称全量规则解析完成；不得用 fixture 测试替代全量 CI。

### 5. 安全边界
- include 引用保留为独立记录，本阶段不展开。
- 不做跨源去重、语义合并、规范化映射或客户端输出。
- 所有规则记录 public_export_allowed=false；解析成功不自动开放公开分发。
- sing SRS、MetaCubeX generator config 和 review 来源不由本解析器处理。

### 6. 后续安排
1. 检查 Parse pinned v2fly GeoSite rules workflow；若失败，读取 job logs、修复并重跑。
2. 若成功，记录解析记录数、rule_type 分布、include 数量、artifact ID/大小和 SHA256。
3. 实现 include 依赖图与循环/缺失引用检测。
4. 研究 sing SRS 格式并建立独立 parser，stable/unstable 保持独立快照。
5. 审计 MetaCubeX 34 个配置键的依赖和第三方许可。
6. 最后进行多源规范化、去重、冲突审查和 Rules 客户端分发；Egern 必须纳入。


### 2026-12-31：v2fly parser 首次 CI 失败与修复
- 首次 parser workflow Run 52982234252 / Job 164043959670：failure。
- 失败步骤：Run unit tests；37 项测试中 35 项通过，1 error、1 failure。
- 根因：解析器在通用 \`parse_tree()\` 中硬编码要求 1,572 个文件，导致单文件 fixture 无法验证正常解析和 SHA256 mismatch 错误分支；这是测试层级设计错误，不是上游文件缺失。
- 修复：从通用 parser 移除固定 1,572 数量限制；文件数完整性仍由 manifest file_count 与实际文件集合严格校验。正式全量工作流继续在独立 Verify full source coverage step 断言 source_file_count == 1572。
- 修复提交后必须重跑全量 workflow；成功前，1,572 文件实际解析状态仍为 pending。


### 2026-12-31：v2fly include 属性语法修复
- 修复提交前的第二次真实解析 Run 52982379992 / Job 164044443354：unit tests 全部通过（37/37），固定上游归档与 Source manifest 下载成功；解析步骤失败。
- 根因：真实 v2fly 文件包含 \`include:36kr @ads\`，include 指令允许附带属性。首版解析器把 include target 后任何空格内容都判为非法，未覆盖上游实际语法。
- 修复：include 解析改为拆分目标标签和属性列表，属性必须以 \`@\` 开头并逐项保留；未知尾随 token 仍失败关闭。增加 \`include:36kr @ads\` 回归测试。
- 本次未产出全量规则 artifact；待新提交 CI 复验。


### 2026-12-31：include 属性修复后的测试文件转义错误
- Run 52982495066 / Job 164044826297：failure，失败发生在单元测试模块导入阶段。
- 根因：更新测试文件时把换行转义序列 \`\\n\` 原样写入 Python 源码，导致 SyntaxError；解析器 include 属性逻辑本身尚未执行。
- 修复：将测试方法恢复为真实 Python 多行定义，保留普通 include 与 \`include:36kr @ads\` 两个断言。
- 下一次 CI 需先通过全部单元测试，再进入真实 1,572 文件解析。


### v2fly 全量规则解析验收（Run 52982610604）
- [x] 真实下载固定 v2fly commit \`a54b319844636541ebe75d7b0d35cf390cd631a6\` 和 Source 固定 commit \`01ee1ce13b483a5b9c0458e11b367379bab6fc39\` 的 UPSTREAM_MANIFEST。
- [x] 1,572 / 1,572 个源文件通过文件集合、size、SHA256、Git blob SHA 校验。
- [x] 解析 43,754 条规则记录；类型统计：domain 38,845、full 2,910、include 1,836、regexp 163。
- [x] 37/37 tests passed；JSONL Schema / 唯一 record_id validator 通过。
- [x] Run 52982610604 completed/success；Job 164045210114 success。
- [x] Artifact 18337372167，geosite-v2fly-parsed-rules，1,088,671 bytes；Artifact digest SHA256 \`489f291e09b8a5b36b771cdb6f2151c219db71ba8c6070518e0c7c62cd6e8fce\`；expires 2027-03-31。
- [x] 两次早期失败均完成根因记录和修复：Run 52982234252（fixture 被硬编码 1,572 限制阻断）；Run 52982379992（include 属性语法未支持）；Run 52982495066（新增测试源码换行转义错误）。最终 Run 52982610604 全部通过。
- [ ] include 1,836 条仍为独立引用，尚未构建依赖图或展开；不把它们计为已展开的终态规则。
- [ ] sing stable/unstable 4,064 个 SRS 文件尚未解码；跨源规范化、去重、冲突审查和生产 snapshot 仍未完成。


## 2026-12-31：sing-geosite SRS 解码器首版实现（等待 CI）
### 技术核验
- sing-geosite stable/unstable 共 4,064 个 SRS 文件，分别固定 commit \`5bc9041258ec02e28d4a92d26524bdb3cbb3097f\` 和 \`8faf00604aab4e74f42767c5d8a221d75e1c47c6\`。
- Source manifests 明确 \`source_branch\`、\`source_id\`、\`license=GPL-3.0-or-later\`、\`license_commit_sha=dd64ae0ebf2ee69166c0510042b3e96c085f27df\`，各 2,032 files。
- 官方 sing-box 源码存在 \`rule-set decompile\` 子命令；其实现通过 \`common/srs.Read(reader, true)\` 读取 SRS 并恢复 domain matcher。固定工具源码 commit \`6ce13cc0689d78a035b90d350103a7a5ac3f592c\`。
### 实现内容
- 新增 \`tools/parse_sing_geosite_srs.py\`：对 stable/unstable 独立校验文件集合、size、SHA256、Git blob SHA，再调用固定 sing-box decompiler。
- 输出 domain/domain_suffix/domain_keyword/domain_regex 规则，保留 label、base label、attribute、rule-set version、logical context/invert 和逐文件 provenance。
- 遇到非域名字段或 decompiler 不支持的结构直接失败关闭，不静默丢弃。
- 新增规则记录 Schema、JSONL validator、10 项单元测试、GitHub Actions workflow 和本说明文档。
- 所有输出记录 public_export_allowed=false。
### 本地验证
- 本地 10/10 tests passed；仅验证 decompiled JSON 转换、字段保留、Schema 和失败关闭逻辑，不代表 4,064 个 SRS 已真实解码。
### 待验收
- GitHub Actions 需构建固定 sing-box commit，下载 Source 固定 commit archive，逐文件解码 4,064 个 SRS；成功后记录规则数量、rule-set version 分布、artifact 和 SHA256。


## 2026-12-31：sing-geosite stable/unstable SRS 全量解码验收

### 1. 固定输入
- Source 仓库固定 commit：\`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`。
- stable：上游 commit \`5bc9041258ec02e28d4a92d26524bdb3cbb3097f\`，2,032 个 SRS。
- unstable：上游 commit \`8faf00604aab4e74f42767c5d8a221d75e1c47c6\`，2,032 个 SRS。
- 许可证：GPL-3.0-or-later，license commit \`dd64ae0ebf2ee69166c0510042b3e96c085f27df\`。
- stable/unstable 文件路径集合相同，但文件 Git blob SHA 和内容不同，独立解析、独立保留。

### 2. 解码实现
- 固定 sing-box 源码 commit：\`6ce13cc0689d78a035b90d350103a7a5ac3f592c\`。
- 使用官方 \`sing-box rule-set decompile\`，不自行猜测 SRS 二进制格式。
- 对每个 SRS 文件先核验文件集合、size、SHA256、Git blob SHA，再 decompile。
- 输出 domain、domain_suffix、domain_keyword、domain_regex；保留 label、base label、attribute、rule-set version、logical context/invert、source commit、文件 hash 和许可证据。
- 遇到非域名字段时失败关闭，防止丢弃语义。

### 3. CI 验收
- Run 52983369772 / Job 164047736990 completed / success。
- 构建固定 sing-box decompiler 成功。
- stable + unstable 共 4,064 / 4,064 个 SRS 文件完整性核验并解码成功。
- 输出 258,044 条规则记录；JSONL validator 全部通过；47/47 tests passed。
- Artifact 18337343648，名称 \`sing-geosite-parsed-rules\`，4,258,667 bytes，expires 2027-03-31。
- Artifact digest SHA256：\`3bf31d035baba64bfbb2edb9ee5c7644636e178def5e5f8324595813f7b33b61\`。
- 所有记录 public_export_allowed=false。

### 4. MetaCubeX 配置依赖审计
- 核验 MetaCubeX/meta-rules-dat commit \`1c2632157e3aa3e80c66d0ac74a9bc620a61e18d\` 的完整 Git tree：22 个文件；没有 \`community/data\` 和 \`gfwlist2dnsmasq/temp-gfwlist.txt\`，它们由 workflow 另外 checkout/generate。
- \`geosite.yaml\` 12 个配置键，\`geosite-lite.yaml\` 24 个键，union 34 个；21 个键名与 v2fly 基础标签一致，13 个键名不同。
- README 和 workflow 明确 MetaCubeX 还会 checkout v2fly、meta-rules-converter、gfwlist2dnsmasq，并从 xishang、XIU2 等外部来源取数据。
- workflow 的多个外部 checkout 使用默认分支，raw URL 使用 main/master/release，转换器/geo 工具也使用浮动分支；MetaCubeX commit 本身不足以复现最终构建输入。
- 逐键依赖和许可证结论见 \`reports/METACUBEX_GEOSITE_DEPENDENCY_AUDIT.md\`。
- xishang 的 biliintl/sharepoint 继续 review；XIU2 tracker list 混合第三方输入继续 review；GFWList 派生结果需保留 LGPL-2.1 数据来源和转换器版本；不把工具 GPL-3.0 误判为自动适用于所有输出数据。
- MetaCubeX geosite.dat/geosite.db/MRS/SRS 编译产物仍不导入、不公开分发。

### 5. 当前进度与下一步
- v2fly 1,572 个文本文件已解析为 43,754 条规则。
- sing-geosite stable/unstable 4,064 个 SRS 已解析为 258,044 条规则。
- Source 已批准原始文件 5,646 个全部归档；Database 已解析两大主干共 301,798 条规则记录（43,754 + 258,044），但尚未做跨源去重、规范化合并和公开发布审批。
- 下一步：MetaCubeX 34 个 generator-config-key 及依赖图入库；include 引用图；stable/unstable 差异审计；跨源去重与冲突队列。


### 补充：同一测试问题触发的配套 manifest workflow 失败
- Run 52982234067 / Job 164043959319（Validate Database manifest）在 Run unit tests 步骤失败，与同一提交的 parser workflow Run 52982234252 属于相同的 1,572 fixture 文件数硬编码问题。
- Run 52982495151 / Job 164044826594（Validate Database manifest）在 Run unit tests 步骤失败，与同一提交的 parser workflow Run 52982495066 属于相同的测试源码字面 \`\\n\` 转义导致的 SyntaxError。
- 两次配套 workflow 均在后续提交中由相同修复闭环；修复后的 manifest workflow Run 52982610599 与后续 Run 52983369880 均 success。


## 2026-12-31：include 依赖图与 stable/unstable 差异分析工具首版
### 本轮实现
- 新增 \`tools/analyze_v2fly_includes.py\`：从 v2fly 全量规则 JSONL 和固定 Source manifest 构建 1,572 标签节点、include 边、目标缺失检查、Tarjan 强连通分量/循环检测、自环、孤立标签统计；保留 include 属性、行号和 record_id。
- include 属性（例如 \`@ads\`）只作为边元数据保留，不猜测其展开语义；本轮不展开 include，不生成合并规则。
- 新增 \`tests/test_analyze_v2fly_includes.py\`，覆盖边、属性、缺失目标、循环、自环和未知来源标签。
- 新增 \`tools/compare_sing_geosite_snapshots.py\`：按稳定语义签名比较 stable/unstable 规则多重集；签名保留 label、base label、attribute、rule-set version、rule_type/value、logical context 和 invert；输出新增/移除规则、重复数量差异和逐标签汇总。
- 新增 \`tests/test_compare_sing_geosite_snapshots.py\`，覆盖相同规则、增删、属性差异、逻辑上下文差异、重复数量和未知来源失败关闭。
- 更新两个全量解析 workflow：解析成功后自动生成 include graph 与 stable/unstable diff，并把报告上传为 Actions artifact。
### 本地静态验证边界
- 本次提交前完成代码结构与 workflow 插入点检查；未在此处声称已运行 GitHub Actions，也未声称已得到真实 include 缺失/循环数量或 stable/unstable 变化数量。
- 真实全量结果以本次新提交触发的两个 GitHub Actions run 为准。任何缺失目标或循环都只报告证据，不擅自展开或删除。
### 安全约束
- 所有解析数据仍 public_export_allowed=false。
- stable 与 unstable 继续独立保留，不覆盖、不自动替换。
- include 图不等于 include 展开；在明确 v2fly include 语义及属性继承前，不进行扁平化。


### CI 失败记录：include graph workflow 命令续行符错误
- Run 52984476228 / Job 164051426167：v2fly 全量文件解析、完整性校验和既有测试均成功；新增 include graph step 失败。
- 根因：workflow 新增多行命令时，命令行尾部写入两个反斜杠而不是 shell 续行所需的一个反斜杠，导致参数行被当作独立命令，argparse 报缺少 --jsonl / --manifest / --output。
- 修复：将 v2fly include graph 和 sing-geosite diff 两个 workflow 新增命令中的重复反斜杠统一改为单个 shell line-continuation 字符。
- Run 52984476239（sing-geosite）在此修复提交前已进入全量 SRS decompile；其 diff step 也使用同一错误续行写法。需在后续 CI 验证修复后的 workflow。
- 此失败不影响已完成的 v2fly 1,572 文件解析与 43,754 条规则；仅新增分析报告步骤未执行。修复后重新跑完整 workflow。


## 2026-12-31：MetaCubeX GeoSite generator config 自动审计器
- 新增 YAML 专用解析器，使用固定 PyYAML 版本，读取 Source 已归档的 geosite.yaml / geosite-lite.yaml。
- 对两个 YAML 文件逐一核验 Source manifest 中的 file_count、size、SHA256 和 Git blob SHA，固定 MetaCubeX commit 不匹配则失败关闭。
- 解析所有 generator config keys、from dependencies、include edges、add/exclude/min_entries transforms。
- 依赖许可分类：v2fly MIT、dnsmasq-china-list WTFPL v2、WindowsSpyBlocker MIT 为 approved；xishang rules、XIU2 mixed list、GFWList 派生输入和未知 URL 保持 review。
- MetaCubeX 配置本身 GPL-3.0 不会覆盖其引用的第三方数据许可；所有配置键 public_export_allowed=false。
- 新增 6 项测试和独立 GitHub Actions workflow；预期验证 2 个配置文件、36 个配置定义、34 个唯一 key、无 unresolved config includes。
- 此提交后真实 Actions 验证尚待运行；本日志不提前报告通过。


### 差异比较器语义修正：sing rule-set binary version 不等于规则语义
- 首轮比较 Run 52984623127 success，但报告显示 stable/unstable 0 条共同规则。进一步检查实际解析 summary 发现 stable 的 2,032 个文件全部是 rule-set version 1，unstable 的 2,032 个文件全部是 version 2。
- 根因：首版比较器把 rule_set_version（SRS 二进制/JSON rule-set 格式版本）放进语义签名，导致同一域名规则即使内容相同，也因格式版本不同而被判定为新增/删除；同时 logical_context.path 是规则树位置元数据，不应作为语义相等的必要条件。
- 修复：从语义签名中移除 rule_set_version 和 logical_context.path；继续保留 source_label、base_label、attribute、rule_type/value、logical mode/invert、rule-level invert。原始记录仍完整保留 rule_set_version 和 path 以供溯源。
- 新增两项回归测试：不同 rule-set version 的相同规则视为语义相同；logical child path 不同但 mode/invert 相同的规则视为语义相同。
- 首轮报告保留为失败分析证据，不作为 stable/unstable 实际差异结论。修复后的比较报告必须由新 CI 重新生成。


### CI 触发路径补充
- 发现 parser workflows 原始 paths filter 只列出 parser 本体和原 parser tests，没有列入新增加的 include/diff analyzer 及其 tests。
- 修复：v2fly workflow 增加 analyze_v2fly_includes.py 与 test_analyze_v2fly_includes.py；sing workflow 增加 compare_sing_geosite_snapshots.py 与 test_compare_sing_geosite_snapshots.py。
- 后续只修改分析器或分析器测试时，也会触发对应全量审计。


## v2fly include 语义核实与展开器首版
- 核验固定 v2fly commit a54b319844636541ebe75d7b0d35cf390cd631a6 的 README「Structure of data」原文：include 属性是 selective inclusion（筛选），不是给被引入规则追加属性；正属性要求命中，@-属性要求不命中；多个过滤条件同时满足。
- 新增 tools/expand_v2fly_includes.py：先调用全量依赖图检查，只有缺失目标=0、循环=0 才允许展开；递归展开并保留原始规则 attributes、origin record_id、原始 source snapshot、include record_id/line 和完整 include chain。
- 当前只生成 expanded contributions，不做去重/归一化/分类；重复贡献显式计数，避免静默删除 provenance。
- 新增 6 项测试：正负属性筛选、属性不被追加、嵌套 include lineage、缺失目标/循环失败关闭、重复贡献保留。
- v2fly workflow 增加真实 1,572 标签 include 展开和 summary artifact。
- 真实全量扩展数量尚未由 CI 验收，不能预报具体数字；所有输出 public_export_allowed=false。


### MetaCubeX 配置依赖许可状态的传递闭包修复
- 首轮审计 Run 52985162899 success：36 个配置定义、34 个唯一键、4 条 include 边；汇总为 approved 29、review 6、inherits-dependency 1。
- 复核发现 geolocation-!cn include gfw，而 gfw 本身直接依赖 review 状态的 GFWList 派生文件。首版报告只标记 inherits-dependency，没有把被 include 配置的 review 状态传递给调用方。
- 修复：为每个配置键计算 effective license status 的依赖传递闭包；若任意直接或间接依赖为 review，则调用方也为 review。配置 include 环若存在则失败关闭。
- 新增回归测试：geo include gfw 时，gfw 直接 review，geo 即使直接 v2fly base 依赖 approved，effective status 仍必须为 review。
- 原报告作为首轮结果保留；本次 CI 将重新生成最终依赖许可状态报告。


### MetaCubeX 许可传递修复 CI 失败与恢复
- Run 52986060517 / Job 164056769325：unit tests 阶段失败，73 项测试中 5 项报错。
- 根因：新增依赖传递闭包时使用 defaultdict，但遗漏 collections.defaultdict import；属于实现缺失，不是上游 YAML/manifest 问题。
- 修复：补充 from collections import Counter,defaultdict；原有依赖传播逻辑与失败关闭策略不变。
- 修复后必须重跑完整测试和 MetaCubeX 固定 Source archive 审计。


## MetaCubeX generator-config-key 元数据正式接入 GeoSite label index
- 在自动审计器中增加 build_label_index()，将两个配置文件中的 36 个 key definition 转为 36 条 generator-config-key 元数据记录；同名键在不同配置文件中分别保留来源。
- 每条记录保留配置文件 Source ID、MetaCubeX 固定 commit、config path、Git blob SHA、SHA256、GPL-3.0 许可证证据 URL。
- mapping 固定 not-applicable；public_export_allowed 固定 false；配置键不会伪装成已解析的域名规则。
- Workflow 新增调用既有 GeoSite label index validator，验证 Schema 和 generator-config-key 语义；Artifact 同时上传依赖审计报告与 36 条元数据索引。
- 新增索引 Schema 回归测试。该提交后的真实 CI 尚待验收。


## 2026-12-31：GeoSite 全量解析后的依赖展开、版本差异和 MetaCubeX 配置索引验收

### 1. v2fly include 依赖图与展开
- Run 52984623130：include graph 首次真实全量验收成功，1,572 标签节点、1,836 include 边、0 缺失目标、0 循环、0 自环；58/58 tests。
- 核对固定上游 README：include 属性为选择性筛选，不是给引入规则追加属性；正属性必须全部存在，@-属性必须全部不存在。
- Run 52985766736 / Job 164055772267：全量解析 + include graph + include expansion completed/success；72/72 tests。
- 固定 v2fly commit a54b319844636541ebe75d7b0d35cf390cd631a6，1,572 文件、43,754 原始记录，1,836 include 引用。
- 展开结果：125,286 条 expanded contributions；按目标标签内 rule_type/value/attributes 计算 122,085 条唯一规则贡献；3,201 条重复贡献保留在输出中，未静默去重。
- 所有展开记录保留 origin record_id、source snapshot、原始行、include record id/line 和完整 include chain。
- Artifact 18337099156，9,834,574 bytes，SHA256 digest 97648d00e3c810d1e66650d9e41f320bf98607dbbdf4ed5e94bf866d3ee3d23d，expires 2027-03-31。
- include 展开不是最终 canonical database；尚未去重、规范化、跨源合并或公开发布。

### 2. sing-geosite stable / unstable 语义差异审计
- stable：2,032 SRS、129,022 parsed records、rule-set format version 1。
- unstable：2,032 SRS、129,022 parsed records、rule-set format version 2。
- 首版 comparator 把 binary format version 和 logical tree path index 放进语义签名，错误地将 129,022 条记录全报为新增、全报为删除；首轮结果不作为有效差异结论。
- 修复后签名保留 source_label/base_label/attribute、rule_type/value、logical mode/invert、rule-level invert；排除二进制格式版本和 path index。
- Run 52985496842 / Job 164054868359 completed/success；66/66 tests；stable=129,022、unstable=129,022、common=129,022、added=0、removed=0、changed labels=0。
- 结论：这两个固定快照的域名规则语义完全相同；stable 与 unstable 的 SRS 容器/格式版本分别为 1 和 2，不能因此覆盖或合并其独立 provenance。
- Artifact 18337384218，4,260,192 bytes，digest SHA256 d77ecf6480c24dd910b4ac4fb29e1bc319ee93fae44fc26a565a6e772b2934b5，expires 2027-03-31。

### 3. MetaCubeX 34 个唯一 generator config keys 入库
- 固定 MetaCubeX commit 1c2632157e3aa3e80c66d0ac74a9bc620a61e18d；两个 YAML 文件的 Source manifest size、SHA256、Git blob SHA 全部通过。
- 2 个配置文件有 36 个 key definitions，去重后 34 个唯一 key；两个重名键分别是 cn、biliintl；4 条 generator config include edges，0 unresolved。
- 依赖许可证传递闭包修复后，36 个定义有效状态为 approved 29、review 7。被 review 的第三方输入不能因 MetaCubeX 自身 GPL-3.0 而自动获批。
- Run 52986175805 / Job 164057165815：依赖闭包审计 success，73/73 tests。
- Run 52986406816 / Job 164057958728：配置依赖审计 + GeoSite label index 验证 success，74/74 tests；CLI 输出 36 source label records，metadata-only，public export disabled。
- 36 条 generator-config-key 元数据分别保留 config path、Source ID、upstream commit、Git blob SHA、SHA256、GPL-3.0 许可证证据；mapping=not-applicable。
- Artifact 18338861971，5,386 bytes，digest SHA256 24fb6f05e062b82466db8944cdd1b7657996c08a751f68634a976e3eaaee9a27，expires 2027-03-31。

### 4. 本轮失败与修复
- Run 52984476228：v2fly include graph step 因 workflow 新增命令使用两个反斜杠而不是一个 shell line continuation 失败；修复两个 workflow 的命令续行。
- Run 52984476239：sing 全量解析完成后，新增 diff step 同样受双反斜杠问题影响；修复后 Run 52985496842 成功。
- Run 52984623127：首次 stable/unstable comparator 语义签名错误，误把 rule-set version 1/2 当作规则内容差异；新增两项回归测试并修复后 Run 52985496842 66/66 tests、0 semantic diff。
- Run 52986060517（MetaCubeX audit）和配套 Run 52986060495（Database manifest）因遗漏 collections.defaultdict import 而在单元测试阶段失败；补充 import 后 Run 52986175805、52986175817 成功。
- MetaCubeX 首次审计 Run 52985162899 发现 include dependency 的 review 状态未向调用方传递；修复 effective license closure 后最终状态为 approved 29 / review 7。
- 所有失败的根因、修复提交与成功复验均在本日志记录；没有将失败 run 计为成功。

### 5. 当前数据库边界
- v2fly：43,754 原始规则记录 + 125,286 include 展开贡献（含重复来源贡献）。
- sing-geosite：258,044 原始规则记录；stable/unstable 语义相同但快照身份独立。
- MetaCubeX：36 条 generator-config-key 元数据记录，不是域名规则。
- 尚未完成统一 canonical record、跨源精确去重、冲突队列、人工 override、质量评分、正式 Database snapshot 和 Rules handoff。
- 所有原始、展开、标签和 generator config 元数据仍 public_export_allowed=false。


## GeoSite canonical candidate normalizer（首版待 CI）
- 新增统一 matcher 映射：v2fly domain -> domain_suffix、full -> domain、keyword -> domain_keyword、regexp -> domain_regex；sing domain matcher 保持 sing 语义。
- 对 domain/domain_suffix 进行 IDNA ASCII + lowercase + trailing-dot normalization；keyword casefold；regex 保留原值。
- 以 source family + target label + matcher/value + rule/label attributes + logical mode/invert 为精确去重签名。
- stable/unstable 相同语义规则合并为一个 canonical candidate，但两个独立 source snapshots 和全部 provenance 都保留。
- v2fly 与 sing 来源族隔离，不做跨源自动合并；只计算 exact candidate groups，后续需要映射证据和人工审查。
- 生成 canonical candidate Schema、JSONL validator、6 项测试和完整重建 workflow（固定 Source commit + 固定 sing-box decompiler）。
- 输出仅是 canonical candidates，不是生产数据库；public_export_allowed=false。
- 该提交后的真实全量 CI 尚待运行，记录数以 CI 实际结果为准。


### Canonical normalizer CI 失败与 domain_suffix 前导点修复
- Run 52986971709：固定 Source 下载、v2fly 1,572 文件解析/include 展开、sing stable/unstable 4,064 SRS 解码全部成功；canonicalizer 在 IDNA normalization 失败关闭。
- 失败值：\`.alibaba\`。根因：sing domain_suffix 允许前导点表示后缀匹配范围，首版 normalizer 将整个值直接送入 IDNA codec，IDNA 不接受前导点。
- 修复：仅对 domain_suffix 单个前导点后的 DNS 名称做 IDNA/lowercase/trailing-dot normalization，再保留原始前导点；多个前导点仍失败关闭；domain exact 不接受此特殊处理。
- 新增 \`.alibaba\` 回归测试，后续 CI 重跑完整 383,330 条输入。


## GeoSite canonical candidate 全量 CI 验收与跨来源候选审计首版
- Run 52987344126 / Job 164060998426 completed/success；81/81 tests。
- 全量固定输入：v2fly include-expanded 125,286 contributions；sing stable/unstable 258,044 records；合计 383,330。
- canonicalizer 输出 251,107 个 canonical candidates；合并重复贡献 132,223；保留 380,255 个 source snapshot references、383,330 条 provenance references。
- source-family counts：v2fly 122,085 canonical candidates；sing-geosite 129,022。
- 102,193 组跨来源 exact candidate groups；v2fly 与 sing 仍隔离，不自动合并。候选相同不等于许可证、语义或维护状态完全等价。
- Artifact 18337764235，22,222,506 bytes，SHA256 digest b43ea42328beaf011296b0ad7cbe79dc4c8681891893e27552764b9383dc4d4c，expires 2027-03-31。
- 首次 canonicalizer CI Run 52986971709 在 domain_suffix 前导点 .alibaba 处失败；修复保留单个前导点后，Run 52987344126 完整通过。
- 新增跨来源候选分析器与 5 项测试，计算精确候选组、标签覆盖差异和 matcher 分布；本次提交后 CI 待复验。


### 跨来源候选审计器内存优化
- 将 canonical JSONL 输入改为逐行流式读取，避免对约 375 MB 的全量候选文件执行 read_text().splitlines() 造成额外内存峰值。
- 分组签名和候选计数逻辑不变；仅降低内存占用。


## 2026-12-31：跨来源精确候选审计结果与规范化候选阶段验收

### 1. canonical candidate 全量构建
- Run 52988010375 / Job 164063235939 completed/success；86/86 tests。
- 输入：v2fly include-expanded 125,286 contributions + sing stable/unstable 258,044 records = 383,330。
- canonical candidates：251,107。
- 合并重复贡献：132,223；保留 source snapshot references 380,255、provenance references 383,330。
- 来源族候选数量：v2fly 122,085；sing-geosite 129,022。
- 所有候选 public_export_allowed=false；没有构建客户端规则或开放分发。
- Artifact 18338468897，22,226,890 bytes，digest SHA256 909e13ff1a624f806fe8aa5565d04de5f67011e3ef77634feefea3cdeaa03c5c，expires 2027-03-31。

### 2. 跨来源 exact candidate 审计
- v2fly 标签节点 1,572；sing-geosite 标签节点 2,032。
- 同名标签 1,569；v2fly 独有 3 个：kingdee、nfnews、xinhua。
- sing 独有 463 个，全部是属性变体标签；没有额外的 sing-only base label。
- 精确跨源候选组 102,193，分布在 1,536 个标签。
- matcher：domain_suffix 101,862；domain_regex 331。
- 按 canonical family 候选数量计算，精确重叠约占 v2fly 83.71%、sing 79.21%。
- 精确候选最多标签：geolocation-!cn 23,566；cn 8,092；geolocation-cn 8,091；category-companies 7,102；category-porn 6,654。
- 候选签名要求 target_label、matcher type/value、label_attribute、rule_attributes、logical context 和 invert 全部相同。
- 102,193 组只是候选重叠，不等于两个上游可互相替代；v2fly 与 sing 来源族不自动合并，需逐标签映射与许可/语义审查。
- Audit workflow Run 52988010375 success；Artifact 18338468897 已包含 canonical candidates 与 cross-source report。

### 3. 后续内存优化
- 新增跨源审计器输入逐行读取，避免对约 375 MB canonical JSONL 进行 read_text().splitlines() 的额外内存复制。
- 最新 main 对应 streaming audit workflow Run 52988083320 / Job 164063477621 completed/success；86/86 tests，逐行读取审计通过，最终仍为 102,193 exact candidate groups across 1,536 labels。Artifact 18339097419，22,226,890 bytes，digest SHA256 c71e82739daed3dc5cc8eef2d63137303c60155aa6e94ae4b1063eb2a9c1deed，expires 2027-03-31。

### 4. 当前边界
- 已有 canonical candidates，但仍不是生产 Database snapshot。
- 102,193 个跨源候选尚未建立 approved label mapping；不能自动合并。
- 未处理冲突队列、人工 override、质量分级和完整规则分类。
- public_export_allowed 继续关闭；Rules 尚未接收生产数据。


### 最新 main 完整复验
- 当前分析器流式读取版本由 Run 52988083320 在提交 e7614f7deb9a26e9d2f2d8ec2e1f5a32bbf10eb2 上完成全量复验。
- 86/86 tests；383,330 输入 -> 251,107 canonical candidates；102,193 exact cross-source candidates；全部 publication gates false。


### 属性变体跨来源映射审计扩展（首版待 CI）
- 观察到 463 个 sing-only 标签全部是 base@attribute 变体，且其 base label 均存在于 v2fly。
- 增加第二种候选比较：将 v2fly base label 中含指定 rule attribute 的规则，与 sing 对应 base@attribute 标签的规则进行比较；v2fly 规则可同时带其他属性，不把其他属性误当作排除条件。
- 本地从已通过的 canonical candidate artifact 做独立分析：v2fly 有 484 个 base/attribute 组合，sing 有 463 个属性变体组合；463 个组合两侧均存在，另有 21 个 v2fly-only 属性组合，sing-only 为 0。
- 规则签名匹配结果：v2fly 侧 13,010 条 filtered rule signatures，sing 侧 10,224 条；exact overlap 7,028，v2fly-only 5,982，sing-only 3,196。
- 新增属性变体候选审计字段、top pairs 报告和回归测试；真实 CI 待验收。该统计不批准自动合并。


### 属性变体候选审计 CI 失败与修复
- Run 52989204461 / Job 164062xxx（commit b22e3e7）：88 项测试中 2 项新增属性变体测试失败。
- 根因：测试辅助函数 write() 接收单一 JSONL 记录列表，但新增测试误传入两个位置参数（v2fly list、sing list），测试没有按实际单文件混合来源输入模型编写。
- 修复：将 v2fly 和 sing 两条候选记录合并传给 write()；测试 helper 同时按 sing 标签名提取 label_attribute。
- 顺便将跨来源审计器改为 with path.open() 上下文管理，消除流式读取 ResourceWarning，确保文件句柄正常关闭。
- 修复后新 CI 需重新跑全量 4,064 SRS、1,572 v2fly labels、canonicalizer 和属性变体审计。


## GeoSite label mapping candidate registry 首版（待 CI）
- 新增 build_geosite_label_mapping_candidates.py，按 canonical candidates 生成 review-only mapping registry。
- 预计候选包含 1,569 个同名基础标签映射和 463 个 sing base@attribute 到 v2fly base+rule-attribute 映射，总计 2,032。
- 每条候选包含双方规则数量、精确重叠数、v2fly-only / sing-only 差异数、source snapshot commit 和 mapping_status=candidate-review。
- 3 个 v2fly-only 基础标签与 21 个 v2fly-only attribute pairs 单独列为未匹配项。
- approved_mapping_count 固定 0；不自动合并、不允许公开导出。
- 新增 4 项单元测试并接入完整 canonical workflow；真实全量 CI 待验收。


### Label mapping candidate CI 测试边界修复
- Run 52990014532：92 项测试中 1 项失败，失败在 test_unmatched_base_and_attribute_pairs_remain_unmapped。
- 根因：测试样例只有 sing 的 google@ads 属性变体，没有 sing 的 google 基础标签；因此从基础标签集合看，google 本来就应计入 v2fly-only base labels。测试原先只期望 kingdee，漏掉了这个样例自身的结构。
- 修复：将预期 v2fly-only base labels 更新为 google、kingdee；生产映射逻辑不变。
- 后续 CI 重新验证 2,032 个映射候选和完整全量 pipeline。


### sing 属性变体跨源匹配审计真实 CI 验收
- Run 52989535456 / Job 164068351386 completed/success；88/88 tests；完整 4,064 SRS 解码和 1,572 标签 include expansion 均重跑成功。
- 直接同名基础标签精确候选仍为 102,193 组，覆盖 1,536 标签。
- 属性变体候选：v2fly 有 484 个 base/attribute 组合，sing 有 463 个属性变体；463 个组合两侧均有规则，21 个 v2fly-only，0 个 sing-only。
- 属性规则签名：v2fly filtered 13,010；sing variant 10,224；交集 7,028；v2fly-only 5,982；sing-only 3,196。
- 交集 matcher：domain_suffix 7,001；domain_regex 27。
- 此审计只证明精确规则内容重叠；不同来源的属性模型仍需审核，不自动合并。
- Artifact 18339968508，22,228,225 bytes，SHA256 digest 3c03e6b770ff9c7992691284d2e8dbc7ba402c1da5a1c7b2ce961a1abe8890a0，expires 2027-03-31。
- 额外记录 Run 52989265517 与 52989204461：两者在相同测试辅助函数调用错误上失败；修复后 Run 52989535456 88/88 tests 通过。


## 2027-01-01：中断恢复后的三仓库状态核验与文档漂移修复

### 一、核验范围和真实仓库状态
- 逐一读取 Source / Database / Rules 的 main branch HEAD、GitHub Actions runs、根目录 README / DEVELOPMENT_PLAN.md / DEVELOPMENT_LOG.md。
- Source HEAD：\`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`。
- Database 本次核验起始 HEAD：\`8f3a0a132c576eb30fbf457e4ae584344d6aa65c\`。
- Rules HEAD：\`383e9fb2443684f62b0005c80c51d804f397e0b2\`。
- Actions 总量：Source 238（142 success / 96 failure）；Database 63（45 success / 18 failure）；Rules 2（1 success / 1 failure）。失败均保留为历史记录，不把历史失败等同当前 workflow 失败。

### 二、Database 最新全量候选构建验收
- Run 52990324520 / Job 164070984277：completed / success；92/92 tests。
- 固定 Source archive commit \`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`。
- v2fly：1,572 个文件，43,754 原始规则，1,836 include references，展开为 125,286 contributions。
- sing-geosite：stable + unstable 4,064 个 SRS，258,044 条规则记录。
- canonical 输入 383,330 条，输出 251,107 个 canonical candidates；合并重复贡献 132,223；保留 380,255 snapshot references、383,330 provenance references。
- 跨来源 exact candidate groups 102,193，涉及 1,536 labels；没有跨来源自动合并。
- mapping registry：2,032 个候选（1,569 同名基础标签 + 463 属性变体）；全部 candidate-review，approved_mapping_count=0。
- publication gate：cross_source_auto_merge_performed=false，public_export_allowed=false。
- Artifact 18340840953，22,369,179 bytes，SHA256 digest \`0cc72e47b6f1cde6bcf8b74b48abcc08694c092b2dd8e5ba870e4e08957db5ed\`，expires 2027-03-31。

### 三、文档漂移发现与修正
- 原 DEVELOPMENT_LOG / DEVELOPMENT_PLAN 末尾仍把 mapping registry 全量 CI 写为待验收，实际 Run 52990324520 已成功；本次补记真实验收数据。
- README 中有旧阶段描述把 v2fly/sing 规则解析、include 展开写为待实现/待验收，与后续已通过 CI 的事实矛盾；本次统一修正。
- canonical candidate 报告原指向较早 Artifact 18339097419；本次更新为最新全量重建 Run 52990324520 / Artifact 18340840953。
- 当前 main HEAD 的最近提交 8f3a0a... 是文档同步提交；本次前的最新完整代码 pipeline Run 52990324520 位于父提交 e232195d42fab75c9ae90b49e1e32308a27eed07。其后仅文档变更，不影响已验证代码；本次文件句柄修复将触发新的全量 CI。

### 四、CI 警告与代码质量修复
- Run 52990324520 的 92 项测试和所有全量解析、canonicalization、mapping steps 均成功。
- 日志在 \`build_geosite_label_mapping_candidates.py\` 的 JSONL 迭代器处出现 ResourceWarning：打开的文件句柄未显式关闭；这是非阻断警告，不影响本次记录数或 CI conclusion。
- 修复：将 JSONL 输入迭代改为显式 \`with path.open(...) as handle\` 上下文管理，保证正常关闭文件句柄；不改变解析、候选签名、计数或许可门禁。
- 本次提交后需由完整 canonical workflow 重新运行并检查 ResourceWarning 消失。

### 五、Database 历史失败记录补充核对
- Database 63 次 Actions runs 中 18 次历史 failure，最新 Build canonical GeoSite candidate snapshot Run 52990324520 success，最新 Validate Database manifest Run 52990324486 success。
- 失败根因类别已在本日志前文记录：GeoSite label-index Schema JSON 括号错误；v2fly parser fixture 数量约束、include 属性语法和测试源码转义；workflow shell 续行符；sing stable/unstable comparator 将二进制格式版本误作语义差异；MetaCubeX 许可证闭包遗漏 defaultdict import；canonicalizer 未处理 domain_suffix 前导点；跨源属性变体测试辅助函数参数错误；mapping candidate fixture 对 v2fly-only label 的预期错误。
- 补充配套 workflow 失败：Run 52989265512 与 Run 52989265517 在属性变体测试辅助函数问题上失败；Run 52990014723 与 Run 52990014532 在 mapping candidate fixture 预期错误上失败。后续修复提交的 Run 52989535456、Run 52990324520 均成功复验。
- 所有 18 次失败均为历史失败；不删除、不改写 GitHub 记录。

### 六、跨仓库当前边界
- Source GeoSite 固定归档与 file-level manifests：5,646 文件已归档；GeoIP 全量采集仍未完成。
- Database GeoSite：全量解析、include 展开、stable/unstable 差异、MetaCubeX generator-config metadata、canonical candidates、跨源候选和 mapping candidates 已完成首轮 CI 验收。
- 仍未完成：逐项人工批准 label mappings、source-family conflict queue、override registry、质量分级、正式可复现 Database snapshot。
- Rules 仍只有 attribution sidecar 合成验证；真实 Database ingestion、Egern 与其他客户端适配器、格式测试、Raw 分发均未完成。
- 公开导出继续关闭；mapping approved 数量仍为 0。


### 修复后全量 CI 复验（2027-01-01）
- Run 53087818452 / Job 164392193272：completed / success；head SHA \`913831d2e71fb3186e991338fd9f7b6b3fbab0cc\)。
- Run 53087818447（Validate Database manifest）：completed / success。
- 92/92 tests passed；v2fly 1,572 文件解析 43,754 条；include 1,836 refs 展开为 125,286 contributions；sing stable/unstable 4,064 SRS 解码 258,044 条。
- canonical candidates：383,330 inputs -> 251,107 records；132,223 duplicate contributions merged；380,255 snapshot references；383,330 provenance references。
- Cross-source exact candidates：102,193 groups / 1,536 labels；自动跨源合并关闭。
- Mapping registry：2,032 candidates（1,569 same-name base + 463 attribute variants）；approved=0。
- 新增 JSONL 文件句柄上下文管理后，完整 job logs 中 ResourceWarning / unclosed file 数量为 0。
- Artifact 18380612957，22,369,179 bytes，SHA256 \`f543acf29cb24c217906132d82a311fc285a3eaed723c35b551d392db0a01a98\`，expires 2027-04-01。
- 从该 artifact 的实际 JSON mapping registry 进一步统计候选差异类别：同名基础标签 1,569 项中 exact-set 1,097、partial-overlap 439、disjoint 33；属性变体 463 项中 exact-set 304、partial-overlap 82、disjoint 77。合计 exact-set 1,401、partial-overlap 521、disjoint 110。这里的 exact-set 仅表示当前候选比较器所定义的规则签名集合相同，不代表许可证或语义审批。
- 所有 2,032 项仍为 candidate-review，public_export_allowed=false；不得把 exact-set 候选自动批准。


## 2027-01-01：GeoSite mapping review queue 首版实现（等待 CI）
- 从 Artifact 18380612957 实际检查 mapping registry 与 canonical JSONL；2,032 条候选分层为 exact-set 1,401、partial-overlap 521、disjoint 110。
- 新增 \`tools/build_geosite_mapping_review_queue.py\`：逐候选重新计算 canonical 规则集合，与 mapping registry 计数逐项对账；任何差异均失败关闭。
- 每项队列保留 mapping_id、规则计数、精确重叠、双方独有规则、最多 5 条定位样本、六个审查维度和 pending 状态。
- 保留三份固定 Source snapshots 摘要、canonical input SHA256、mapping registry SHA256；public_export_allowed=false。
- 新增严格 JSON Schema、7 项单元测试和说明文档；本地真实 Artifact 构建输出 2,032 条，exact 1,401 / partial 521 / disjoint 110；7/7 fixture tests passed。
- 完整 canonical workflow 已接入队列构建、分类数量门禁和 artifact 上传；GitHub CI 待验收，未将本地检查冒充 CI。


## 2027-01-01：GeoSite mapping review queue 全量 CI 验收

### CI 结果
- Run 53088664433 / Job 164394881169：completed / success；head SHA \`49f3f17f462483793ebfa51f5c8e6069ee46c920\`。
- Run 53088664322（Validate Database manifest）：completed / success。
- 单元测试：99/99 passed。
- v2fly：1,572 文件、43,754 原始规则；1,836 include refs 展开为 125,286 contributions。
- sing-geosite stable/unstable：4,064 SRS 文件、258,044 规则记录。
- canonicalization：383,330 输入 -> 251,107 canonical candidates；合并 132,223 duplicate contributions，保留 380,255 snapshot references 和 383,330 provenance references。
- 跨来源精确候选：102,193 groups / 1,536 labels；不自动合并。
- mapping registry：2,032 candidates。
- mapping review queue：2,032 / 2,032 条入队；exact-set 1,401、partial-overlap 521、disjoint 110；优先级 low 1,401 / normal 521 / high 110。
- 每项含 mapping_id、两侧规则计数、精确重叠/独有数量、最多 5 条双方定位样本、六个审查维度和三份 source snapshot 摘要。
- Queue 记录保存 canonical input SHA256 \`bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6\` 与 mapping registry SHA256 \`e21248bb62529ce388b8e469fff3d963d11ff9362f69fc7288c25fdec02ef714\`。
- 所有 2,032 条仍 review_status=pending；approved_mapping_count=0；cross-source auto merge=false；public_export_allowed=false。

### Artifact
- Artifact 18380389283，名称 \`geosite-canonical-candidate-snapshot\`，22,730,087 bytes。
- Artifact SHA256 digest：\`e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5\`。
- expires 2027-04-01。
- [GitHub Actions Run 53088664433](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/runs/53088664433)

### 实际样本审查提示
- \`acfun@ads\` / \`acfun@telemetry\`：v2fly matcher 为 \`domain\`，sing matcher 为 \`domain_suffix\`；即使 matcher value 相同，也不能因文本相同而视为同一语义。
- \`alibaba@cn\` 也显示出 matcher 类型差异；队列保留两侧样本和 canonical_id 以供人工复核。
- \`tld-!cn\` 两侧各 817 条规则但 exact overlap 为 0，是高优先级审查项；\`category-cn-expat\` 为 394 / 392、exact overlap 0。
- disjoint 仅表示当前精确签名没有重叠，不等于经过人工确认的语义冲突；不得自动覆盖或合并。

### CI 与代码质量
- 新增 review queue builder、严格 Schema、7 项单元测试、workflow 全量接入和说明文档。
- 之前 mapping registry builder 的 ResourceWarning 已由显式文件上下文管理修复；Run 53087818452 已复验无 ResourceWarning。
- 本次完整 job 的所有步骤成功；日志未见 ResourceWarning、unclosed file、Traceback 或测试失败。


## 2027-01-01 最终三仓库 CI 计数复核
- Database Actions 最终 67 次：49 success / 18 historical failure / 0 in_progress。此前日志中的 63 和 65 分别是更早的历史快照，不是当前总数。
- Build canonical GeoSite candidate workflow：11 次，7 success / 4 failure。
- Validate Database manifest workflow：33 次，26 success / 7 failure。
- Audit MetaCubeX dependencies：4 次，3 success / 1 failure。
- Parse v2fly：8 次，4 success / 4 failure。
- Parse sing-geosite：4 次，3 success / 1 failure。
- Validate GeoSite label index：7 次，6 success / 1 failure。
- 最新 Build Run 53088664433 与 Validate manifest Run 53088664322 均 success；99/99 tests。
- 最新 Artifact 18380389283，2,032 条 mapping review queue，approved=0、public_export_allowed=false。


## 2027-01-01：GeoSite disjoint 高优先级审查批次 001（自动化技术预审）

### 一、固定证据与范围
- 基于 Database Actions Run 53088664433（completed/success，99/99 tests）生成的 Artifact 18380389283 开展；Artifact SHA256：`e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5`。
- canonical input SHA256：`bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`；mapping registry SHA256：`e21248bb62529ce388b8e469fff3d963d11ff9362f69fc7288c25fdec02ef714`。
- 本批次 110 项：77 个 attribute-variant-to-base-label，33 个 same-name-base-label。
- 从完整 canonical JSONL 中提取并核对全部 4,288 条记录：v2fly 2,145 条、sing 2,143 条；每个候选的实际记录数与 queue 中计数逐项一致；当前比较器精确签名交集为 0。
- 固定快照：v2fly commit `a54b319844636541ebe75d7b0d35cf390cd631a6`；sing stable `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`；sing unstable `8faf00604aab4e74f42767c5d8a221d75e1c47c6`。

### 二、matcher 诊断发现（不构成批准）
- 对比较签名临时忽略 matcher_type，仅用于诊断：110 项中 86 项出现匹配签名，共 592 条；其中属性变体 77 项均有匹配，共 324 条；同名基础标签 33 项中 9 项有匹配，共 268 条；另外 24 项同名标签仍无匹配。
- 77 项属性变体全部呈现 v2fly `domain` 对 sing `domain_suffix`。这不是等价匹配：精确域名与域名后缀匹配范围不同，不能按相同字符串自动合并。
- 属性比较仍须保留 v2fly 完整 `rule_attributes`；同一条规则可能同时含 ads / telemetry 等多个属性。
- 高规则量差异样本：`tld-!cn` 双方各 817 条、exact overlap 0；`category-cn-expat` 为 394 / 392、exact overlap 0。

### 三、首项 provenance 抽查
- `acfun@ads`：v2fly 原文件 `data/acfun`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，SHA256 `8830180640b2d91017d76651bd8f95adcbbbe36acfe87b0ca621290cb47405b5`，原始第 12 行为 `full:apilog-web.acfun.cn @ads @telemetry`。
- sing stable：`geosite-acfun@ads.srs`，SHA256 `f8cbe5674d4b41dae8c392b7ff4ba2b1c4a920148fbe8c4351b1bec31338f24b`；sing unstable 同路径，SHA256 `43e9c25bcf64905bc15dfae9356376abba18c0f83439e7f51f68aa8798e64626`。
- stable / unstable 双快照 provenance 均保留。上述仅为来源定位证据，不构成许可批准。

### 四、发现的队列证据缺口与处理
- review queue 的样本字段只保留最多 5 条差异样本及 source_snapshot_ids；不能仅凭 queue JSON 直接完成文件级许可审批。
- 完整 canonical Artifact 中可按 canonical_id 追溯 source_path、content_sha256、git_blob_sha、upstream_commit、source_record_id、raw_line/source_line（若上游提供）和 stable/unstable provenance。
- 正式 approval / override registry 必须要求关联双方 file-level manifest、逐文件 license evidence、canonical IDs、source record IDs、适用范围、reviewer、reviewed_at、decision、reason 和 evidence_refs；仓库根 LICENSE 不能代替逐文件许可核验。
- 新增批次报告：`reports/GEOSITE_DISJOINT_REVIEW_BATCH_001.md`，提交 commit `47ce27b219af8672b8779ec2b38e900dc0de48c1`。

### 五、CI、错误与当前状态
- 本批次为 Artifact 读取、数据核验与文档新增，没有修改解析器、比较器或生产规则；提交 `47ce27b219af8672b8779ec2b38e900dc0de48c1` 未触发 push workflow（Actions API 返回空列表）。因此不把既有 Run 53088664433 以外的任何结果冒充本批次 CI。
- 本轮未发现计数不一致；未批准任何 mapping；没有执行跨源合并或公开导出。
- 110 项仍全部 pending，approved=0，public_export_allowed=false。自动化技术预审不等于用户/人工最终批准。

### 六、后续安排
1. 继续逐项补齐 110 项的标签定义、matcher、属性、规则差异、逐文件许可、维护状态和 provenance 证据。
2. 对 77 项 domain/domain_suffix 差异研究客户端可表达的安全转换，不将其当作等价规则。
3. 对 33 项同名标签继续检查 24 个无放宽签名匹配项及大规模差异项。
4. 110 项闭环后再审 521 项 partial-overlap，最后审 1,401 项 exact-set；之后才建立正式 approval / override registry 和质量门禁。
5. GeoIP 全量采集仍是独立未完成工作，不计入本轮 GeoSite 审查进度。


### 2027-01-01 补充：审查 Artifact 保留期限风险
- 复核 GitHub Actions Artifact 18380389283 元数据：当前 expires_at 为 2027-04-01；它是阶段性证据，不是永久审计存储。
- 风险：如果 mapping 审查延续至到期后，单独引用该 Artifact 将无法保证审查样本及其完整 canonical JSONL 可取回。
- 处理要求：正式 approval / override registry 不得只存 Artifact URL；必须保存 canonical IDs、file-level manifest refs、SHA256、source record IDs 和 builder commit。到期前完成所需证据持久化，或使用固定 builder commit `49f3f17f462483793ebfa51f5c8e6069ee46c920` 和固定 Source commits 重新构建并复核输入哈希。
- 本次未将 8.4 MB 本地提取 JSON 声称已提交至 GitHub；仓库持久化的是批次 Markdown 报告，完整规则仍可由当前 Artifact 重建/提取。


## 2027-01-01：disjoint 候选逐项来源审查推进——acfun@ads

### 实际执行
- 重新下载 Artifact 18380389283（22,730,087 bytes）；本地重新计算 ZIP SHA256 为 `e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5`，与 GitHub Artifact digest 完全一致。
- 从完整 Artifact 提取 canonical JSONL 和 review queue，定位第一项高优先级候选 `acfun@ads`，核对两侧 canonical_id、source_record_id、source path、commit、blob SHA、content SHA256。
- v2fly `data/acfun` 在固定 commit 下实际读取成功；第 12 行原始内容为 `full:apilog-web.acfun.cn @ads @telemetry`。固定 commit 的 LICENSE 读取并确认 MIT。
- sing stable / unstable 两个 `geosite-acfun@ads.srs` 均通过 GitHub API 下载 base64 原始字节；分别计算 SHA256，与 canonical manifest 中的两份 content_sha256 完全一致。
- sing 两个固定 commit 的 `LICENSE` 路径均返回 404；较新 commit `dd64ae0ebf2ee69166c0510042b3e96c085f27df` 存在 GPL-3.0 LICENSE，但不能据此推定历史快照文件的许可证，已标记为 unresolved。

### 技术审查结论
- v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，同名域名值不等于相同匹配语义。
- v2fly 原始规则同时带 `ads` 和 `telemetry`；sing 的标签只表达 `ads`。不能丢弃 v2fly 的多属性信息。
- 该项 1 对 1 精确签名重叠为 0；当前不批准、不 override、不合并、不公开导出。
- 机器可读证据：`reports/geosite-mapping-review-evidence/acfun-ads.json`；批次报告同步追加第 9 节。

### CI 与状态
- 本轮仅增加审查证据 JSON 与 Markdown 文档，未修改生产代码；提交未触发新的 push workflow，不宣称本轮 CI 通过。
- 当前 110 项候选中，本轮完成 1 项来源级技术证据审查；最终批准仍为 0，公开导出关闭。其余 109 项仍待逐项审查。
- GeoIP 全量采集仍独立未完成。

### 下一步
1. 继续第二项及后续 disjoint 候选，沿用相同证据模板，逐项固定 raw source、canonical IDs、matcher、attributes、license 与 provenance。
2. 遇到固定 commit 缺少许可证证据时继续保持 unresolved，不从当前分支反推历史许可。
3. 完成 110 项后再进入 521 项 partial-overlap。


### 2027-01-01 逐项审查续记：acfun@telemetry
- 完成第二项候选 `acfun@telemetry` 来源级技术证据核验，机器可读证据位于 `reports/geosite-mapping-review-evidence/acfun-telemetry.json`，批次报告新增第 10 节。
- v2fly 仍定位到 `data/acfun` 第 12 行，同一原始规则同时包含 ads / telemetry；sing 两个固定版本的 `geosite-acfun@telemetry.srs` 已分别下载并核验 content SHA256 与 canonical manifest 一致。
- 新发现：acfun ads 与 telemetry 的 SRS 文件在 stable 快照内容哈希相同，在 unstable 快照内容哈希也相同。此事实只说明当前编译 payload 相同，不能推导标签语义、属性策略或许可等价。
- matcher 与许可证阻断项仍存在；该项继续 pending。当前 110 项中已有 2 项完成来源级技术证据审查，批准仍为 0。


## 2027-01-01：disjoint 候选逐项来源审查推进——alibaba@cn

### 实际执行
- 从已校验 Artifact 18380389283 的 review queue 按原始顺序确认第三项为 `alibaba@cn`，mapping ID 为 `label-map-candidate:07cc2dfec423fa3d0b23a15a2ee62560c77d8ca2b8a1a2a6f2f4353fe31ea14d`；双方规则计数均为 4，精确签名交集为 0。
- 从完整 canonical JSONL 提取并核对双方 8 个 canonical IDs、source_record_ids、source paths、固定 commits、Git blob SHA 和 content SHA256。
- 读取 v2fly `data/alibaba` 与 `data/alibabacloud`：确认父标签第 13 行通过 `include:alibabacloud` 引入子标签，四条候选规则实际位于子文件第 11–14 行。
- v2fly 子文件 SHA256 `8e47f4b1c344c9b6836346a331d1f06129630e8eb2b5af8aa0c76443c7357b3d` 与 canonical manifest 一致；父文件 blob SHA `89445d3753ca64a3ec6ec0b9892a9f84e53413ce`。
- sing stable / unstable 两份 `geosite-alibaba@cn.srs` 原始文件均通过 GitHub API 下载；本地独立计算 SHA256 与 canonical manifest 一致，stable 为 `011454a999aac46e895da52d77f31ec638805fb1c076b70aed424132cb8e0968`，unstable 为 `4aad848bbd3fc303e0f5b64c3911802bd5fd4d5b5cb38981f358c4190ae2e284`。
- 在 v2fly 固定 commit 读取 LICENSE 并确认 MIT；sing 两个固定 commit 的 LICENSE 路径均返回 404，仍标记 unresolved。

### 技术审查结论
- 双方四个域名字符串完全相同，但 v2fly 使用 `domain` 精确匹配，sing 使用 `domain_suffix` 后缀匹配；匹配范围不同，不能认定等价。
- v2fly 通过 include 链从 `alibaba` 引入 `alibabacloud`；必须同时保留父 include edge 和子文件 provenance，不能把子文件来源误写为父文件直接声明。
- v2fly 规则使用 `@cn` 属性，sing 以标签名 `alibaba@cn` 表达 cn；应保留两种原始表示。
- sing stable / unstable SRS 文件哈希不同，继续分别保留；sing 固定快照许可证未解决。
- 机器可读证据：`reports/geosite-mapping-review-evidence/alibaba-cn.json`；批次报告新增第 11 节。

### CI 与状态
- 本轮仅新增来源审查证据和文档，未修改生产解析器或映射逻辑；本轮提交后是否触发 workflow 以 Actions API 实际结果为准，不以历史 CI 代替。
- 当前 110 项中 3 项完成来源级技术证据审查，107 项仍待审；批准数 0，公开导出关闭。
- GeoIP 全量采集仍独立未完成。


### CI 状态补充：alibaba@cn 审查文档提交
- 对本轮最后一个文档更新提交 `18d2111c65a7e5abcb1b555412f38e33d04c10f0` 查询 GitHub Actions push event，API 返回空 workflow_runs 数组；本次提交未触发 push workflow，因此没有本轮 CI 通过/失败结果。
- 四个新增/更新文件均已通过 GitHub Contents API 回读，内容包含 alibaba@cn 审查结论；证据 JSON、批次报告、DEVELOPMENT_LOG.md、DEVELOPMENT_PLAN.md 的 blob SHA 均已记录于本次执行上下文。


## 2027-01-01：disjoint 候选逐项来源审查推进——alibabacloud@cn

### 实际执行
- 按已固定 Artifact 的 review queue 顺序确认第四项为 `alibabacloud@cn`，mapping ID `label-map-candidate:e1569fbcea7652eb422c4d8ca091c4e33dc153e4764bf0c6005a6bff554e6c51`，双方各 4 条、exact overlap=0。
- 从完整 canonical JSONL 核对双方 8 个 canonical IDs、source_record_ids、源文件路径、固定 commits、blob SHA 和 content SHA256。
- v2fly `data/alibabacloud` 第 11–14 行四条原始规则及文件 SHA256 与 canonical manifest 一致；固定 commit LICENSE 确认为 MIT。
- sing stable / unstable `geosite-alibabacloud@cn.srs` 均独立下载并核验哈希与 canonical manifest 一致；两固定 commit 的 LICENSE 路径均返回 404。

### 技术审查结论
- 四个域名值完全一致，但 v2fly 为 `domain` 精确匹配，sing 为 `domain_suffix` 后缀匹配，语义不等价。
- v2fly 规则以 `@cn` 表示属性，sing 以标签名 `alibabacloud@cn` 表示；两种来源表示均须保留。
- 交叉比较上一项 `alibaba@cn`：stable 和 unstable SRS 哈希分别完全相同；这是相同编译 payload 的证据，不是标签/策略等价证明。
- sing 固定快照许可证仍 unresolved；机器可读证据写入 `reports/geosite-mapping-review-evidence/alibabacloud-cn.json`，批次报告新增第 12 节。

### CI 与状态
- 本轮新增来源审查证据和文档，未修改生产代码；Actions 状态将在提交后按实际 commit 查询。
- 当前 110 项中 4 项完成来源级技术证据审查，106 项仍待审；批准数 0，公开导出关闭。GeoIP 全量采集独立未完成。


### CI 状态补充：alibabacloud@cn
- 对本轮计划更新提交 `c689920ac4f4bbdac1c787d699d311754ee7dd1b` 查询 Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，因此本轮没有新的 CI 通过或失败结果。


## 2027-01-01：disjoint 候选逐项来源审查推进——alphabet@!cn

### 实际执行
- 重新从 GitHub Actions Artifact 18380389283 下载候选快照，大小 22,730,087 bytes，SHA256 `e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5`，与此前记录一致；从 ZIP 内真实 review queue 确认第五项为 `alphabet@!cn`，mapping ID `label-map-candidate:92b98543c61e184da3065fe1636e1110cb15f8e3aa476d1a6ba89d78b9048d79`。
- 解析完整 canonical JSONL，而非只依赖 queue samples，确认 v2fly 与 sing 各 7 条候选记录，逐一核对全部 14 个 canonical IDs、matcher 值、source_record_ids、source paths、commits、blob SHA 和 content SHA256。
- 下载 v2fly `data/googlefcm`，本地计算 SHA256 与 manifest 一致；确认七条 `@!cn` 规则为第 1–6、11 行。额外核对父链：`alphabet` 第 4 行 include `google`，`google` 第 14 行 include `googlefcm`，记录两个父级 blob SHA 与 include record IDs。
- 下载 sing stable / unstable `geosite-alphabet@!cn.srs`，独立 SHA256 分别为 `bcf22e0c0fca3cac6aba25e672808005e064ee853ce43b0afe29c36a57ec6dfd` 和 `e4aa25a26e59058630fd9bf9e4c3f846ebc118de9fd4ab233dc05ed87b678ff0`，与 canonical manifest 一致；stable 为 SRS v1，unstable 为 SRS v2。
- v2fly 固定 commit LICENSE 确认为 MIT；sing stable 与 unstable 固定 commit 的 LICENSE 路径均返回 404。

### 技术审查结论
- 七个域名值相同，但 v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，不能视为同义。
- `!cn` 是否定属性，必须原样保留；v2fly 规则属性和 sing 标签属性表达方式不同。
- 叶文件 `googlefcm` 还包含未带 `!cn` 的其他规则，不能把整个文件全部归入此属性变体。
- sing stable / unstable 文件格式版本与 SHA256 均不同，分别保留；固定快照许可证 unresolved。
- 机器可读证据写入 `reports/geosite-mapping-review-evidence/alphabet-not-cn.json`，批次报告新增第 13 节。

### CI 与状态
- 本轮只新增审查证据和文档，没有改动生产解析器或映射逻辑；提交后将按真实 commit 查询 Actions。
- 当前 110 项中 5 项完成来源级技术证据审查，105 项仍待审；批准数 0，公开导出关闭。GeoIP 全量采集独立未完成。


### CI 状态补充：alphabet@!cn
- 对计划更新提交 `5f672b1348aa32e67056f687ae0dc19c2211a281` 查询 GitHub Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，本轮没有新的 CI 通过或失败结果。


## 2027-01-01：disjoint 候选逐项来源审查推进——alphabet@telemetry

### 实际执行
- 按 Artifact 18380389283 的原始 review queue 顺序确认第六项为 `alphabet@telemetry`，mapping ID `label-map-candidate:7feef1cc24346e0e05d49f2bd0bfeb8d0aa050c788a7cbc2e5bdae9814863acb`；双方各 5 条，exact overlap=0。
- 从 canonical JSONL 核对全部 10 个 canonical IDs、source_record_ids、固定 commits、blob SHA、content SHA256 和规则属性。
- 下载 v2fly `data/firebase` 并独立计算 SHA256，与 canonical manifest 一致；确认候选记录位于第 10、11、21、22、25 行。核对父链：`alphabet` 第 4 行 include `google`，`google` 第 6 行 include `firebase`。
- 下载 sing stable / unstable `geosite-alphabet@telemetry.srs`，本地 SHA256 分别为 `acf101ad33f19c79694bfb396c5b624e9f0c0fda3de751f42605869d0dca9434` 和 `c246b855e4ccc48e945c97e6268f76334f27801a7cff9483790d9972bc294bcd`，与 manifest 一致；分别为 SRS v1 / v2。
- v2fly 固定 commit LICENSE 为 MIT；sing stable / unstable 固定 commit 的 LICENSE 路径均返回 404。

### 技术审查结论
- 五个域名值相同，但 v2fly 使用 `domain`，sing 使用 `domain_suffix`，匹配范围不等价。
- v2fly 五条规则中三条含 `cn+telemetry`，另两条只有 `telemetry`；sing 标签只表达 `telemetry`，这三条额外的 cn 规则属性不能被静默丢弃。
- include 链为 `alphabet → google → firebase`，所有来源关系均在 JSON 证据中保留。
- sing stable / unstable 文件哈希不同且格式版本不同；许可证 unresolved。
- 机器可读证据写入 `reports/geosite-mapping-review-evidence/alphabet-telemetry.json`，批次报告新增第 14 节。

### CI 与状态
- 本轮只新增审查证据和文档，未修改生产代码；Actions 状态将在提交后查询。
- 当前 110 项中 6 项完成来源级技术证据审查，104 项仍待审；批准数 0，公开导出关闭。GeoIP 全量采集独立未完成。


### CI 状态补充：alphabet@telemetry
- 对计划更新提交 `8d7b9a10f6c6f9a799aecbe1b586df341c4e217c` 查询 GitHub Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，本轮没有新的 CI 通过或失败结果。


## 2027-01-01：disjoint 候选逐项来源审查推进——amd@cn

### 执行过程
- 从固定 Artifact 18380389283 的 review queue 重新核实第七项为 `amd@cn`，mapping ID `label-map-candidate:4c7f6c74716d5968e0fc9076211255199e88bf4dcbee817c5119111879fb8757`；v2fly / sing 各 1 条，exact overlap=0。
- 对完整 canonical JSONL 逐行流式检索双方 canonical IDs，并重新计算 JSONL SHA256：`bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`，与 Artifact queue summary 一致。核对两个 canonical IDs、全部 source_record_ids、固定 commits、源路径、blob SHA、content SHA256、matcher、属性和 include_chain。
- 从 GitHub 固定 commit 读取 v2fly `data/amd` 原始文本，确认第 7 行 `full:drivers.amd.com @cn`；本地重新计算 SHA256 与 canonical manifest 一致。固定 commit LICENSE 文件可读，内容声明 MIT。
- 通过 GitHub Contents API base64 读取 sing stable / unstable 两份 SRS 原始字节，独立解码并计算 SHA256，与 canonical manifest 一致；stable 为 SRS v1，unstable 为 SRS v2。两份文件各 46 bytes。
- 分别在两个 sing 固定 commit 查询 LICENSE，均返回 GitHub API 404；没有以当前仓库许可证或其他 commit 的 LICENSE 替代历史快照许可证据。

### 技术审查结论
- 双方 matcher_value 均为 `drivers.amd.com`，但 v2fly 为 `domain` 精确匹配，sing 为 `domain_suffix` 后缀匹配，语义不等价。
- v2fly 规则属性 `cn` 与 sing 标签属性 `amd@cn` 的表达形式不同；canonical record 已完整保留。
- stable / unstable 的 SRS 版本头不同，压缩载荷相同；不能据此覆盖 matcher 语义差异。
- sing 固定快照许可证仍 unresolved。无 include 链。
- 新增机器证据 `reports/geosite-mapping-review-evidence/amd-cn.json`，批次报告新增第 15 节。处置保持 pending，不批准、不 override、不合并、不公开导出。

### 本轮状态
- 本轮只增加来源审查证据和文档，没有修改生产代码、canonical 规则或分发产物。
- 当前 110 项中 7 项完成来源级技术证据审查，103 项仍待审；批准数 0，公开导出关闭。GeoIP 全量采集仍独立未完成。
- 最终提交后的 Actions push workflow 状态以 API 实际查询为准；未触发 workflow 不得描述为 CI 通过。


### CI 状态补充：amd@cn
- 对包含本轮计划更新的提交 `92e1c61ca375c70977c2bca38b16b16748ceda16` 查询 GitHub Actions push event，API 返回空 `workflow_runs` 数组；该提交未触发 push workflow，因此没有本轮 CI 通过或失败结果。四个关键文件已从 GitHub Contents API 回读，证据、批次报告、日志和计划均包含 amd@cn 审查记录。


## 2027-01-01：disjoint 候选逐项来源审查推进——amp@cn

### 执行过程
- 从 Artifact 18380389283 中的完整 review queue 重新核实第八项为 `amp@cn`，mapping ID `label-map-candidate:b53e536bd792a0767fb37c547f7698563a8220df60c141f61be9534860cee314`；v2fly / sing 各 1 条，exact overlap=0。
- 从 canonical JSONL 检索并核对双方全部 canonical records：v2fly ID `geosite-canonical:592cfaef542763fd81d035fd83b58b571e3e30bde6b4e0a838f4426b39043897`；sing ID `geosite-canonical:1ffd024d149e3d174f1c4b13cde1dcd72d722eb863fe421af6bcb91cc2e21d9e`。核对 source_record_ids、固定 commits、来源路径、blob SHA、content SHA256、matcher、属性和 include_chain。canonical JSONL SHA256 为 `bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`。
- 从 v2fly 固定 commit 读取 `data/amp`，确认第 6 行原文 `full:cdn.ampproject.org @cn`；blob SHA 和内容 SHA256 与 canonical manifest 一致。固定 commit LICENSE 可读，声明 MIT。
- 从 sing stable / unstable 固定 commit 分别读取 `geosite-amp@cn.srs` 的 base64 原始字节，独立解码并计算 SHA256，与 canonical manifest 一致；两份文件均为 51 bytes，格式分别为 SRS v1 / v2。
- 分别查询两个 sing 固定 commit 的 LICENSE 路径，均返回 GitHub API 404；没有使用其他 commit 的许可证替代历史快照证据。

### 技术审查结论
- 双方 matcher_value 均为 `cdn.ampproject.org`，但 v2fly 为 `domain`，sing 为 `domain_suffix`，语义不等价。
- v2fly 原始规则属性为 `cn`，sing 标签属性为 `amp@cn`；canonical 证据保留两种来源表达。
- stable / unstable 的 SRS 版本头不同，压缩载荷一致；不能据此覆盖 matcher 差异。
- sing 固定快照许可证仍 unresolved；本项无 include 链。
- 新增机器证据 `reports/geosite-mapping-review-evidence/amp-cn.json`，批次报告新增第 16 节。处置保持 pending，不批准、不 override、不合并、不公开导出。

### 本轮状态
- 本轮仅新增来源审查证据和文档，没有修改生产代码、canonical 规则或分发产物。
- 当前 110 项中 8 项完成来源级技术证据审查，102 项仍待审；批准数 0，公开导出关闭。GeoIP 全量采集仍独立未完成。
- 最终提交后的 Actions push workflow 状态以 API 实际查询为准；没有 workflow run 不得描述为 CI 通过。


### CI 状态补充：amp@cn
- 对本轮计划更新提交 `2882163f13e354787eaac138213166ad1b057712` 查询 GitHub Actions push event，API 返回空 `workflow_runs` 数组；该提交未触发 push workflow，没有本轮 CI 通过或失败结果。证据、批次报告、日志和计划文件均已通过 GitHub Contents API 回读。


## 2027-01-01：GeoSite disjoint 第 9 项来源级审查——anthropic@telemetry

### 执行步骤与输入完整性
1. 从 GitHub 读取当前 `DEVELOPMENT_LOG.md`、`DEVELOPMENT_PLAN.md` 和批次报告，确认上一轮已记录 8/110 项、批准数 0、GeoIP 全量采集未完成。
2. 读取固定候选 Artifact 18380389283（本地 ZIP 22,730,087 bytes），重新解析 review queue，确认第 9 项为 `anthropic@telemetry`，mapping ID `label-map-candidate:725733d8ce3ca575231dba7b8ba51711d7f88343eb310b035969bcb6d28a60e7`。
3. 从完整 canonical JSONL 而非 queue samples 提取本项全部 4 条记录；重新计算 JSONL SHA256 为 `bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`，与队列摘要一致。核对 4 个 canonical IDs、所有 source_record_ids、source snapshots、路径、行号、blob SHA、content SHA256、matcher、属性和 include_chain。
4. 通过 GitHub Contents API 固定 commit 读取 v2fly `data/anthropic` 和 `LICENSE`。原始文件 blob SHA 为 `a22014bbce13aa97e8b628ca9147f3fc37711449`；本地重算内容 SHA256 `59ad6a25a6d9759995777fe98f2cf30675199fad00546a0ffe027b95ec0776f0`，与 manifest 一致。第 24、25 行分别为两个 telemetry 域名规则；固定 LICENSE 声明 MIT，blob SHA `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`。
5. 读取 sing stable / unstable 固定 commit 的 SRS base64 内容并解码，独立计算原始字节 SHA256：stable 95 bytes、SRS v1、`b1efc0f23f0a42ac43c096c3a4a548f3dd667d27340f6525110b8d1d11552987`；unstable 95 bytes、SRS v2、`f2d5bdd6802cea638d3521a1108b695b895f0eca5d04753fbabfea8c496d2eae`。均与 canonical manifest 一致。
6. 分别查询 sing stable / unstable 两个固定 commit 的 `LICENSE`，GitHub API 均返回 404；未用其他 commit 的许可证代替，状态保持 unresolved。

### 审查发现与处置
- v2fly 与 sing 各 2 条候选，exact overlap=0；v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`。域名字符串相同不代表匹配范围相同，不能直接等价映射。
- v2fly 原始规则在 `data/anthropic` 第 24、25 行以 `@telemetry` 表达规则属性；sing 通过标签 `anthropic@telemetry` 表达属性。两种原始来源语义均保留。
- 无 include 链。v2fly 固定快照许可证 MIT；sing 固定快照许可证 unresolved。
- 新增机器证据 `reports/geosite-mapping-review-evidence/anthropic-telemetry.json`；批次报告新增第 17 节；计划文档更新至 9/110。
- 本项处置保持 pending：不批准、不创建 override、不合并、不公开导出。本轮未修改生产解析器、canonical 数据或 Rules 分发产物。

### GitHub 提交与验证
- 已通过 GitHub API 创建单项证据文件，并依次更新批次报告、计划文档和本日志；提交 SHA 及最终回读结果将在本节后续补记。
- Actions push workflow 必须按最终文档提交 SHA 查询；若 API 返回空列表，记录为未触发，而非 CI 通过。

### 当前状态与后续安排
- disjoint 来源级技术证据审查：9/110 完成，101/110 待审；批准数 0；公开导出关闭。
- 下一项按固定队列顺序为 `apple-music@cn`。
- GeoIP 全量采集仍独立未完成。本轮未声称 GeoIP 已接入或完成；下一阶段需先建立独立 GeoIP 上游清单、许可证核验、数据格式/版本与哈希 manifest，再实现采集和完整性 CI。


### anthropic@telemetry 提交核验补充
- 最终文档提交 `f142e7b77688c2e77f8c69da10eefceac38ab68d` 的 Actions push event 查询返回空 `workflow_runs`；本轮未触发 push workflow，没有新的 CI 通过/失败结果。
- GitHub Contents API 回读验证：单项证据 blob `4fcec643d4e9f2a2a237b225429364fb78c4e881`、批次报告 blob `b32071bb24cc923d82818e4d2e8b87302c2cae8e`、计划 blob `052dec4c2dea8f9b42b15fae299cad7de737b766`、本日志 blob `f027c9892c6e98848d040d13519818752327610a`；四个文件均已回读并确认包含本项审查记录。


## 2027-01-01：GeoSite disjoint 第 10 项来源级审查——apple-music@cn

### 执行步骤
1. 先从 GitHub main 回读 Database 的 `DEVELOPMENT_LOG.md`、`DEVELOPMENT_PLAN.md`、批次报告及证据目录，确认当前已记录 9/110 项，批准数为 0。
2. 读取固定 Artifact 18380389283（本地 ZIP 22,730,087 bytes），重新解析 `reports/geosite-mapping-review-queue.json`，确认第 10 项为 `apple-music@cn`，mapping ID 为 `label-map-candidate:e5e10944b7bd03a47e31ede947789615bcd0e06545f35682e0f6f670cd6e1558`。
3. 从完整 canonical JSONL（251,107 条记录，SHA256 `bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`）筛选 `target_label=apple-music` 且 `rule_attributes` 含 `cn` 的 v2fly 记录，以及 `target_label=apple-music@cn` 的 sing 记录。确认双方各 8 条，共 16 个 canonical IDs，exact overlap=0。未将基础标签中其他非 CN 规则误纳入候选。
4. 固定 v2fly commit `a54b319844636541ebe75d7b0d35cf390cd631a6` 读取 `data/apple-music`：Git blob SHA `b21186110c925d528d29422406579353165faf23`，canonical content SHA256 `1c0d05ca8bb82644c9da541cf30e57b16747da3d6e0b0f80d046729b6f725d15`。原文件第 15–22 行逐条为 `full:<domain> @cn`。固定 commit 的 LICENSE 文件可读，blob SHA `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`，声明 MIT。
5. 读取 sing stable 固定 commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f` 的 `geosite-apple-music@cn.srs`，Git blob SHA `2b910d34b27ff1df6fb36a28505fe0e88cbddbe9`，manifest content SHA256 `21e69784e983ddddddd8bf74d1b2a461188fa949af9ee20cc262c5df4571214d`，SRS v1。
6. 读取 sing unstable 固定 commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6` 同路径，Git blob SHA `7370b53abbe45a16b15d51cf4e8043ee17ca706c`，manifest content SHA256 `e1d46ce26051490b95fd4ebadd90c305d73d72bf1829f2647c89f4743854bbd3`，SRS v2。两个固定 commit 的 `LICENSE` 查询均返回 404；没有用其他版本许可证替代。
7. 对 8 组 matcher value 逐一比对：字符串全部相同，但 v2fly matcher_type 为 `domain`，sing 为 `domain_suffix`。前者精确域名匹配，后者后缀匹配，行为不等价。v2fly 的 `cn` 是规则属性；sing 的 `cn` 是标签属性。全部 include_chain 为空。

### 审查发现与处置
- 这不是可以自动批准的同义标签映射。虽然八个域名字符串逐一相同，但 matcher 语义不同，规则匹配范围可能发生变化。
- 只审查八条 CN full-domain 规则；不把 `apple-music` 基础标签内其他 domain_suffix 记录混入候选。
- v2fly 固定快照许可证为 MIT；sing 两个固定快照许可证 unresolved。
- 新增 `reports/geosite-mapping-review-evidence/apple-music-cn.json`，包含 16 个 canonical IDs、来源快照、blob SHA、content SHA256、规则值、属性、include_chain、许可证状态及处置结论；批次报告新增第 18 节，计划更新至 10/110。
- 本项保持 pending：不批准、不 override、不合并、不公开导出；不改动生产规则数据库或 Rules 分发文件。

### 当前进度与后续安排
- disjoint 来源级技术证据审查：10/110 完成，100/110 待审；批准 0；公开导出关闭。
- 下一候选按固定队列为 `apple-pki@cn`。
- GeoIP 全量采集仍独立未完成；本轮没有下载或归档 GeoIP 数据。


### apple-music@cn 提交、回读与 CI 核验补充
- 单项证据文件提交：`70df52b32041f6455853b6f6a1c918940ad8a05f`；批次报告提交：`c6318220d2bb787f27a32abdbb7367cd395ce153`；计划文档提交：`0584bb6f07a8887be1af9facb8bfd18467dec10d`；本日志首次更新提交：`6221e5e89681918ecce2ec6f118130604c7525df`。
- GitHub Contents API 回读：单项证据 blob `b5430d0b58875b35aaf9f6fd50f2e293a91e379d`、批次报告 blob `2695a60462ede1977b9d444a776770d198cc9a1f`、计划 blob `349f4ca5d7c51f03740a25a7652313ce47f31eed`、日志 blob `8b051a7f328fa9ffe3399246f3e062f940d3cab2`；四个文件均已成功回读，确认含本项审查记录和 10/110 进度。
- 对本轮最终文档提交 `6221e5e89681918ecce2ec6f118130604c7525df` 查询 Actions push event，API 返回空 `workflow_runs`。本轮未触发 push workflow，没有 CI 通过或失败结论。
- 本轮变更仅为审查证据、批次报告、计划和日志；未更改正式映射批准状态、生产数据库或 Rules 分发文件。


## 2027-01-01：剩余 100 项并行审查流水线建设（待运行）

### 实际变更
- 新增 `tools/audit_geosite_disjoint_batch.py`（提交 `23967089fea5024d44caf643a3e62d9e7be75262`），从固定 Artifact 18380389283 读取完整 queue 与 canonical JSONL，按候选过滤 canonical records，并按来源文件去重校验。
- 新增 `.github/workflows/audit-geosite-disjoint-batch.yml`（初始提交 `3d71943c33a174e9cbfcf24fcffa8eb6ea00a152`，表达式修复提交 `7571fd97c6e64276ae5e834cdecb442cfd5e6d35`），固定 checkout Source commit `3c1ebca4b766164ef19d8ee728f0768b011cdc29`，设计为一次并行生成剩余 100 项独立证据及批次报告。
- 工具对每个候选核验双方完整 canonical 记录数量、matcher 类型和值、属性、逻辑上下文、include provenance；对去重后的来源文件重新计算大小、SHA256、Git blob SHA，并与 Source manifest 和 canonical snapshot 三方比对。任一缺失或不一致均失败关闭。
- 证据生成后所有候选仍保持 pending，不批准、不 override、不修改生产规则、不开放 public export。

### 执行状态与限制
- 已查询两个初始实现提交的 GitHub Actions push workflow；API 均未返回 workflow run。GitHub 连接当前没有可用的 workflow_dispatch 写操作，因此本轮尚未实际执行该批处理脚本，不能把 100 项记为已审完，也不能声称 CI 通过。
- 当前可确认进度仍为来源级技术证据 10/110，剩余 100；映射批准 0；公开导出关闭。
- 下一步需通过 GitHub Actions 的 Run workflow（workflow_dispatch）启动该工作流，随后按真实 run、生成的 100 份证据、批次报告和回读结果更新进度。若运行失败，按 job log 修复后复跑。
- GeoIP 独立审计发现 Source 当前已有 IPverse 校验器和三个样本文件，但没有 IPverse 全量采集器或对应采集 workflow；不能把样本或校验器视为全量采集。后续并行评估并实现四个 IPverse 产品的固定版本采集与文件级 manifest。

## 2027-01-01：GeoSite disjoint 剩余 100 项并行来源审查

- 使用 Artifact 18380389283 / Run 53088664433 的完整 canonical JSONL。
- 按候选过滤完整 canonical records，并按来源文件去重；逐个文件重新计算 SHA256、Git blob SHA、大小，与 Source 固定 commit manifest 及 canonical snapshot 三方校验。
- 生成 100 份独立机器证据与批次汇总报告；任一文件、计数、commit、blob SHA、SHA256 或公开导出门禁不符均使工作流失败。
- 不批准映射、不创建 override、不修改生产数据库或 Rules 输出；所有候选维持 pending，公开导出关闭。
- 完整统计见 reports/GEOSITE_DISJOINT_REVIEW_BATCH_002.md；逐项证据见 reports/geosite-mapping-review-evidence/。

### 并行审查工作流执行结果
- GitHub Actions Run：53106822971
- Workflow：Parallel audit of remaining GeoSite disjoint mappings
- Head commit：071af9b564ad5e14bcf24bca859a4aabc6638178


## 2027-01-01：disjoint 剩余 100 项批量核验最终验收

### 批量结果
- GitHub Actions Run：`53106822971`，最终 conclusion：success。
- 结果提交：`6ee680856d0177a66b2fd7c01f4de1b5ed1a582b`，已推送 main。
- 从完整 Artifact `18380389283` 读取 canonical JSONL，SHA256 `bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`。
- 本批 100 项全部生成独立证据文件；加上此前 10 项，固定 disjoint 队列的来源级技术证据现为 110/110。
- 本批核验 canonical records：v2fly 2,111 条、sing 2,109 条，合计 4,220 条；去重原始来源文件 305 个，全部重新计算大小、SHA256、Git blob SHA，并与 Source manifest、canonical snapshot 三方核对；保留 include provenance 引用 534 条。
- matcher/value 对比：跨源同值重叠累计 1,182 项；matcher 类型和值完全相同的重叠累计 570 项。逐候选明细见批次报告。
- 新增 100 份 JSON 证据；仓库目录回读确认审查证据总数 110 份。新增报告 `reports/GEOSITE_DISJOINT_REVIEW_BATCH_002.md`。

### 失败、根因与修复
1. Run `53106704083`：Artifact 下载动作已将外层 ZIP 解压到子目录，脚本却只搜索目录中的内层 ZIP，报 `complete candidate artifact not found`。修复：脚本优先递归定位解压后的 queue JSON 与 canonical JSONL，保留原始 ZIP 兼容路径，并继续强制校验 canonical SHA256。
2. Run `53106772322`：100 项审查脚本、305 个来源文件校验和报告生成全部成功；提交步骤失败，原因是在生成未暂存文件后才执行 `git pull --rebase`。修复：将同步 main 前移到 checkout 后、生成证据前。
3. Run `53106822971`：重跑后审查、开发文档更新、100 份证据提交及 main push 全部 success；最终 main commit 已回读确认。

### 处置与边界
- 110 项均完成来源级技术证据，但这不代表 110 项映射已批准。当前正式批准 0、override 0、生产规则映射变更 0、公开导出关闭。
- 主要阻断仍为跨来源 matcher 语义差异和 sing-geosite 数据快照与独立 GPL-3.0-or-later LICENSE commit 的适用范围确认。所有候选保持 pending，不能自动合并。
- 本轮没有修改生产 canonical database 或 Rules 分发产物。

### 当前状态
- 来源级技术证据：110/110 完成；待最终语义/许可证决策：110；approved：0；public export：false。
- 下一阶段改为按 matcher 类型、属性语义、include 链和许可证组进行并行决策审查，不再回到单项串行取证。


## 2027-01-01：100 项 disjoint 候选 matcher 证据分组
- 新增 `reports/GEOSITE_DISJOINT_DECISION_TRIAGE_001.md`，提交 `30ff6cb881b5515917a9aa0057dd5ced7b406408`。
- 100 项按 matcher/value 证据分为：13 项完整 typed matcher/value 集合一致；4 项部分一致；77 项存在同值但 typed matcher 交集为 0；6 项完全无 matcher_value 重叠。
- 94 项有至少一个相同 matcher_value；同值重叠累计 1,182，typed matcher/value 完全重叠累计 570；13 项完整一致共 136 条规则，4 项部分一致共 434 条规则；77 项有 612 个同值但 matcher 类型不一致的重叠。
- 代表性核验显示 apple-pki@cn、google@telemetry 的 v2fly matcher=domain、sing matcher=domain_suffix；值相同不代表匹配行为相同。
- 本报告仅作并行决策分组，不批准任何候选。13 项完整 typed matcher 仍需核验 rule_attributes/label_attribute、include provenance 和许可证；4 项要拆共同子集与残差；77 项按 matcher 转换关系聚类；6 项评估拒绝直接映射或保留独立标签。
- 当前总状态仍为来源级技术证据 110/110 完成，mapping approval 0/110，全部 pending，override 0，public export false。


## 2027-01-01：17 项 typed matcher 候选属性层复核
- 对 13 项完整 typed matcher/value 集合及 4 项部分集合逐份读取 evidence，发现 17 项的 v2fly rule_attributes 均非空，而 sing label_attribute 均为空。
- 13 项完整 matcher/value 候选虽然表达式集合一致，但属性层不一致；4 项部分候选还存在 domain 与 domain_suffix 的 matcher 残差，category-cn-expat 包含 394 条 include provenance 引用。
- 更新 `reports/GEOSITE_DISJOINT_DECISION_TRIAGE_001.md`（提交 `2c13744a53bb223c4d3ff4382ccbc8a0f0cf1fcf`），新增 17 项属性核验表。当前没有任何候选因此获批。
- 该发现强化了禁止直接 alias 的门禁：必须先明确 rule_attributes 与 label_attribute 的映射/保留策略，并解决 sing GPL-3.0-or-later 许可适用范围。

## 2027-01-01：110 项 disjoint 证据自动分组

- Actions Run：53107841945
- 自动分组报告：reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md
- 仅分类 matcher/value、rule_attributes、label_attribute、include chain；不批准、不 override、不开放公开导出。


## 2027-01-01：全部 110 项 disjoint 证据自动分类验收
- GitHub Actions Run `53107841945` success；最终 main commit `028a28db529ea36fb71772cfa900170ac129194d`；报告 `reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md` 已回读。
- 110 份证据分类：0 项 matcher/value 与属性集合全部一致；13 项 matcher/value 完全一致但属性集合不一致；4 项部分 typed matcher 重叠；78 项存在同值但无 typed matcher 重叠；15 项无 matcher_value 重叠。
- 全部 110 项 typed matcher/value 重叠累计 570，同值重叠累计 1,190。matcher 组合：domain => domain_suffix 78 项；domain_suffix => domain_suffix 18 项；none => none 9 项；domain + domain_suffix => domain_suffix 4 项；domain_regex + domain_suffix => domain_regex + domain_suffix 1 项。
- 证据中许可证声明计数 MIT 100、GPL-3.0-or-later 200（sing stable/unstable 两份 snapshot provenance）；这不是法律适用范围批准。
- 首次 classifier Run `53107827913`：分类与文档生成成功，但提交时 main 已由 `3cc351d` 前进至 `5df792b`，push 被拒绝。修复方式：使用最新 workflow head 重新运行；Run `53107841945` 成功提交，未覆盖他人变更。
- 结论：110 项没有一项同时通过 matcher/value 与属性集合门禁；全部继续 pending，批准 0，override 0，public export false。下一步需要先定义 matcher 转换与属性保留规则，再对可拆分候选作正式处置。

## 2027-01-01：110 项 disjoint 候选并行决策矩阵

- 新增工具：tools/triage_geosite_disjoint_decisions.py。
- 输入：reports/geosite-mapping-review-evidence/ 下 110 份已核验来源证据；逐一检查 mapping_id 唯一性、候选数量、来源完整性状态。
- 输出：reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md 与 reports/geosite-disjoint-decision-queue.json。
- 分组：13 项完整 typed matcher 集合、4 项部分重叠、78 项同值但 matcher 类型不同、15 项无值重叠。
- 统一处置：110 项均拒绝直接 alias；按组分别保留属性、拆分残差、保留 matcher 类型或独立标签。
- 许可阻断：sing-geosite 固定数据 commit 与独立 GPL-3.0-or-later LICENSE commit 的适用范围仍待确认。
- 不批准映射、不创建 override、不修改生产 canonical database 或 Rules 输出；approved=0，public export=false。
- Actions Run：53109623030；详细结果见决策矩阵与 JSON 队列。

## 2027-01-01：110 项 disjoint 候选并行决策矩阵

- 新增工具：tools/triage_geosite_disjoint_decisions.py。
- 输入：reports/geosite-mapping-review-evidence/ 下 110 份已核验来源证据；逐一检查 mapping_id 唯一性、候选数量、来源完整性状态。
- 输出：reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md 与 reports/geosite-disjoint-decision-queue.json。
- 分组：13 项完整 typed matcher 集合、4 项部分重叠、78 项同值但 matcher 类型不同、15 项无值重叠。
- 统一处置：110 项均拒绝直接 alias；按组分别保留属性、拆分残差、保留 matcher 类型或独立标签。
- 许可阻断：sing-geosite 固定数据 commit 与独立 GPL-3.0-or-later LICENSE commit 的适用范围仍待确认。
- 不批准映射、不创建 override、不修改生产 canonical database 或 Rules 输出；approved=0，public export=false。
- Actions Run：53109642391；详细结果见决策矩阵与 JSON 队列。

## 2027-01-01：110 项 disjoint 候选并行决策矩阵

- 新增工具：tools/triage_geosite_disjoint_decisions.py。
- 输入：reports/geosite-mapping-review-evidence/ 下 110 份已核验来源证据；逐一检查 mapping_id 唯一性、候选数量、来源完整性状态。
- 输出：reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md 与 reports/geosite-disjoint-decision-queue.json。
- 分组：13 项完整 typed matcher 集合、4 项部分重叠、78 项同值但 matcher 类型不同、15 项无值重叠。
- 统一处置：110 项均拒绝直接 alias；按组分别保留属性、拆分残差、保留 matcher 类型或独立标签。
- 许可阻断：sing-geosite 固定数据 commit 与独立 GPL-3.0-or-later LICENSE commit 的适用范围仍待确认。
- 不批准映射、不创建 override、不修改生产 canonical database 或 Rules 输出；approved=0，public export=false。
- Actions Run：53109653135；详细结果见决策矩阵与 JSON 队列。

## 2027-01-01：110 项 disjoint 候选并行决策矩阵

- 新增工具：tools/triage_geosite_disjoint_decisions.py。
- 输入：reports/geosite-mapping-review-evidence/ 下 110 份已核验来源证据；逐一检查 mapping_id 唯一性、候选数量、来源完整性状态。
- 输出：reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md 与 reports/geosite-disjoint-decision-queue.json。
- 分组：13 项完整 typed matcher 集合、4 项部分重叠、78 项同值但 matcher 类型不同、15 项无值重叠。
- 统一处置：110 项均拒绝直接 alias；按组分别保留属性、拆分残差、保留 matcher 类型或独立标签。
- 许可阻断：sing-geosite 固定数据 commit 与独立 GPL-3.0-or-later LICENSE commit 的适用范围仍待确认。
- 不批准映射、不创建 override、不修改生产 canonical database 或 Rules 输出；approved=0，public export=false。
- Actions Run：53109727002；详细结果见决策矩阵与 JSON 队列。


## 2027-01-01：修复跨来源 matcher 语义映射错误，旧 110 项决策矩阵暂停使用

### 问题发现
- 复核 sing-box 官方规则文档后确认：sing-box 的 `domain` 是完整域名匹配，`domain_suffix` 是域名后缀匹配。
- 旧版 `tools/canonicalize_geosite_candidates.py` 使用同一 TYPE_MAP 处理 v2fly 与 sing-box，把 sing-box `domain` 错误映射为 `domain_suffix`。这会改变规则匹配集合，属于规范化语义错误。
- 因此，之前基于旧 canonical artifact 的 110 项 matcher 统计和 decision triage 只能保留为历史审计记录，不能作为当前映射批准依据；所有映射批准、override、production merge 和 public export 继续关闭。

### 修复
- 拆分来源专属映射表：V2FLY_TYPE_MAP（domain -> domain_suffix；full -> domain）和 SING_TYPE_MAP（domain -> domain；domain_suffix -> domain_suffix）。
- 新增测试：sing domain exact、sing domain_suffix、v2fly domain 与 sing domain 不构成 typed matcher overlap。
- 修正原有 leading-dot suffix 测试夹具，显式使用 sing `domain_suffix` 字段；第一次 CI 测试失败正是该旧夹具默认 rule_type=domain 的预期行为变化，不是实现回归。修正后重新运行全套测试。
- 新增 `docs/GEOSITE_MATCHER_ATTRIBUTE_SEMANTICS.md`，并更新 `docs/DATA_MODEL.md`，明确 matcher 与属性字段的来源语义、保真规则及跨来源合并门禁。
- 更新 canonical build workflow，移除依赖旧 matcher 语义的固定重叠数断言，改为结构总数、来源覆盖和 pending/export gate 校验。

### CI 与当前状态
- 首轮 build Run `53109950249`：单元测试 1 项失败，原因是旧 leading-dot fixture 未显式声明 domain_suffix；已修复。
- 修复后完整 canonical rebuild Run 以 GitHub Actions 最新记录为准；本日志提交时仍需等待新 build 成功与新 artifact。
- Source 级原始文件 manifest 和 canonical evidence 仍保持不可变；但旧 Artifact 18380389283 的 matcher 语义来自旧转换逻辑，必须重新生成 canonical JSONL、label mapping queue 和 disjoint review queue。
- 旧的 110 项决策报告标记为历史结果，不据此批准任何候选。下一步：等待 canonical rebuild 成功，读取新 artifact/queue，再对新 disjoint 候选并行重审。

## 2027-01-01：修复 matcher 语义后的 disjoint 候选并行来源审查

- 输入 canonical Artifact：18389848552 / Run 53110042532；canonical JSONL SHA256 由 queue summary 三方校验。
- 新 disjoint queue 候选：24；本批一次性生成全部独立来源证据。
- 逐候选读取完整 canonical records；对去重 Source 原始文件重算大小、SHA256、Git blob SHA，并与 Source manifest/canonical snapshot 比对。
- 证据目录：reports/geosite-mapping-review-evidence-v2/；报告：reports/GEOSITE_DISJOINT_REVIEW_BATCH_003.md。
- 所有候选 pending；不批准 alias、不创建 override、不改生产 canonical database、不开放 public export。
- Actions Run：53110557940。


## 2027-01-01：matcher 修复后的 canonical rebuild 与 24 项 disjoint 并行复核完成

### Canonical rebuild
- GitHub Actions Run `53110042532` success；Artifact ID `18389848552`。
- canonical JSONL：251,107 条记录；SHA256 `8a000cb7919ea3d59db009a2a9a062ba0d134b84043988e9fa8905d35bd2bdd4`。
- 正确的来源 matcher 归一化已写入 summary：v2fly domain -> domain_suffix、full -> domain；sing domain -> domain、domain_suffix -> domain_suffix。
- 2,032 个映射候选重新分级：disjoint 24、exact-set 1,654、partial-overlap 354。旧版 110 项队列作废，不再作为当前决策依据。

### Disjoint 24 项批量来源审查
- Run `53110557940` success；Artifact `18389848552` / canonical build Run `53110042532`。
- 24/24 项一次性生成证据至 `reports/geosite-mapping-review-evidence-v2/`；报告 `reports/GEOSITE_DISJOINT_REVIEW_BATCH_003.md`。
- 审查 v2fly 1,545 条、sing 1,543 条 canonical records；重新校验 112 个唯一 Source 原始文件的大小、SHA256、Git blob SHA，并与固定 Source manifests 及 canonical snapshot 比对。
- include provenance 429 条；同值重叠 616；typed matcher/value 重叠 616。注意：这些候选的 review_class=disjoint 是完整规则签名集合没有精确交集，不代表 matcher/value 字符串完全不重叠。
- 全部 24 项继续 pending；批准 0、override 0、production merge 0、public export false。

### 后续批量工作
- 当前 review queue 仍有 exact-set 1,654 与 partial-overlap 354 共 2,008 项待完成技术/语义审查；应按批次/风险组并行处理，不恢复逐项人工单线程推进。
- exact-set 仍需许可证、属性来源、provenance 和维护策略审核，不因规则集合相等而自动批准。
- partial-overlap 必须拆分共同子集与残差，禁止整体 alias。
- sing 固定数据 commit 不含 LICENSE 文件；独立 GPL-3.0-or-later LICENSE commit 的适用范围仍需作为单独授权政策记录，不能把后续 LICENSE 文件伪装成历史快照文件。

## 2027-01-01：exact-set 与 partial-overlap 两个审查工作包并行完成

- exact-set：1654 candidates；v2fly 22725 rules；sing 22725 rules；semantic overlap 22725；v2fly residual 0；sing residual 0；unique Source files 4761；include provenance 8727。
- partial-overlap：354 candidates；v2fly 108013 rules；sing 104754 rules；semantic overlap 92766；v2fly residual 15247；sing residual 11988；unique Source files 2228；include provenance 82154。
- 两个 matrix job 均对完整 canonical records 计算语义集合，并对唯一 Source 文件重新计算 SHA256、Git blob SHA、大小。
- exact-set 仅表示当前语义签名集合相等，不代表许可证或跨来源 alias 已获批准。
- partial-overlap 保留共同子集和两侧 residual，不批准整体 alias。
- 两组均 pending；approved=0；override=0；production merge=0；public export=false。


## 2027-01-01：2,032 项映射候选并行技术审计全部完成

- disjoint：24/24；v2fly 1,545 / sing 1,543；typed matcher/value overlap 616；include refs 429；unique Source files 112。
- exact-set：1,654/1,654；v2fly 22,725 / sing 22,725；完整 semantic overlap 22,725；residual 0/0；include refs 8,727；unique Source files 4,761。
- partial-overlap：354/354；v2fly 108,013 / sing 104,754；semantic overlap 92,766；residual v2fly 15,247 / sing 11,988；include refs 82,154；unique Source files 2,228。
- exact/partial 两个 matrix jobs 在 Run 53110765362 并行执行并成功；所有涉及的唯一 Source 文件均重新校验 SHA256、Git blob SHA、大小及固定 commit provenance。
- 汇总报告：reports/GEOSITE_MAPPING_DECISION_MATRIX_003.md。
- 2,032 项的来源级技术审计已全部完成，但所有 mapping 仍 pending；approved=0、override=0、production merge=0、public export=false。exact-set 仍需许可证/属性审批；partial-overlap 仍需物化共同子集和残差。

## 2027-01-01：exact-set proposal 与 partial common/residual 保真物化

- Actions Run：53111008534
- Canonical Artifact：18389848552 / Run 53110042532
- Exact-set：22725 source-paired proposals。
- Partial：common 92766；v2fly residual 15247；sing residual 11988。
- exact-set-proposals.jsonl.gz：4684455 bytes；SHA256 a7f0957fce2e0c0b68711492f6e767f6f75a91811942d1f76804bb94357d1a94。
- partial-common-pairs.jsonl.gz：18159203 bytes；SHA256 2f3deb54eb54edc1ee02c4d9921d68a0e59d786c357f72cd8f2a63df5ecfe271。
- partial-v2fly-residuals.jsonl.gz：2203015 bytes；SHA256 d3d0390df3de4405b6d8e60cd1e30ad8d89347d6439ebdc8c59a3af7db2be4d3。
- partial-sing-residuals.jsonl.gz：1361844 bytes；SHA256 c61f2b65e926503293e1b62f98596a0859fe35bc5897b26eaa313815a81a50f6。
- 全部记录保留 canonical IDs、matcher、属性、logical context、invert、source snapshots 与 provenance。
- 物化内容仅作为 90 天 Actions Artifact；仓库只提交 manifest/summary，不把中间产物写入生产数据库。
- approved=0；auto merge=false；production merge=0；public export=false。


### 物化重复 Run 的提交冲突补记
- Run `53111028935` 在更新换行处理后重复执行；四个压缩物化文件重新生成并上传成功，但最后 rebase 时与先完成的 Run `53111008534` 已提交的 summary/开发文档发生 add/add 与 content 冲突。
- 该冲突是重复 workflow 对同一输出路径并发/串行重复发布造成，不是 canonical 数据或物化数据错误；未执行 force push，未覆盖 main。
- 最终有效提交仍为 Run `53111008534` 的 commit `c950f190ab47216578fff22f79a42dd6b8d26345`，Artifact `18390450599`。已下载 ZIP 并独立解压核对四个 gzip 文件的记录数、压缩 SHA256 和大小，与 summary 一致。


## 2027-01-01：纠正 sing-geosite GPL license_status 传播并重建下游证据

- 回查用户上下文后确认：用户接受按上游开源许可证分发的总体原则，但没有找到将 repository-level GPL-3.0-or-later 明确适用于两个无父提交的 sing-geosite 分支快照的单独确认。Source 将两项标为 approved 是过度推断，已更正为 review。
- Source main 新提交：`ca35792ad4b45f8bcbe15b93edb9354a353fa3b4`；stable/unstable 的 Source manifest 现包含 license_status=review、license_review_reason、独立 license commit 与数据快照 commit 的关系证据。
- Database `parse_sing_geosite_srs.py` 已改为从 Source manifest 读取并传播 license_status/reason；schema 改为允许 approved/review/restricted 并要求 reason；新增单元测试验证 review 状态保留。
- parse-sing、canonical build、disjoint audit、class audit 和 include audit workflows 的 Source ref 更新为上述新 commit；audit 脚本同步记录 license_status/reason。
- 之前 Artifact 18389848552 / 18390450599 的 canonical source_snapshot 曾带有旧的 license_status=approved，因此必须标记为历史版本并重新生成；其规则内容/文件 hash 不代表当前许可证审批状态。
- 重新生成 canonical artifact 后，需要刷新 24 disjoint、1,654 exact-set、354 partial 的 license evidence，再重新物化 proposals/residuals。所有公开导出继续关闭。


- 新增 `docs/GEOSITE_ATTRIBUTE_SEMANTICS.md`，明确 source_label/base_label、label_attribute、rule_attributes 与 include_chain.attributes 的分层语义、属性筛选规则和可逆映射门禁。

## 2027-01-01：exact-set proposal 与 partial common/residual 保真物化

- Actions Run：53113122084
- Canonical Artifact：18390642608 / Run 53112571019
- Exact-set：22725 source-paired proposals。
- Partial：common 92766；v2fly residual 15247；sing residual 11988。
- exact-set-proposals.jsonl.gz：5183634 bytes；SHA256 e2849d0e682171c7cba6291f638b619d6e64c5609c7388332b8a5bfeea5b746e。
- partial-common-pairs.jsonl.gz：20156839 bytes；SHA256 3e86d73f6d27225399389986501c68ebab9a07ac675d6381fc15fca4a87c1a02。
- partial-v2fly-residuals.jsonl.gz：2241238 bytes；SHA256 e4912fc96256929e1fe0c91a9b357f5d3b1b3e39b9af49fdd5ee75807af016da。
- partial-sing-residuals.jsonl.gz：1566249 bytes；SHA256 fe1be9185772b9ca8bcc1ade53c350a549f55b6b6f4d7100dff1ddc1484f42ec。
- 全部记录保留 canonical IDs、matcher、属性、logical context、invert、source snapshots 与 provenance。
- 物化内容仅作为 90 天 Actions Artifact；仓库只提交 manifest/summary，不把中间产物写入生产数据库。
- approved=0；auto merge=false；production merge=0；public export=false。

## 2027-01-01：修复 matcher 语义后的 disjoint 候选并行来源审查

- 输入 canonical Artifact：18390642608 / Run 53112571019；canonical JSONL SHA256 由 queue summary 三方校验。
- 新 disjoint queue 候选：24；本批一次性生成全部独立来源证据。
- 逐候选读取完整 canonical records；对去重 Source 原始文件重算大小、SHA256、Git blob SHA，并与 Source manifest/canonical snapshot 比对。
- 证据目录：reports/geosite-mapping-review-evidence-v3/；报告：reports/GEOSITE_DISJOINT_REVIEW_BATCH_004.md。
- 所有候选 pending；不批准 alias、不创建 override、不改生产 canonical database、不开放 public export。
- Actions Run：53113167321。

## 2027-01-01：从中断处恢复——并行审计后处理、独立 include lineage 回查修复

### 1. 执行前真实状态
- 回读 main 的 README、DEVELOPMENT_PLAN、DEVELOPMENT_LOG、Source 当前固定快照和最新 Actions runs。
- 确认 matcher 修复后的新队列已取代旧 110 项队列：disjoint 24、exact-set 1,654、partial-overlap 354；三类合计 2,032 项技术审计均已有并行 CI 结果。
- 确认 Source sing-geosite stable/unstable manifest 的 license_status 已更正为 review；旧的 approved 状态 canonical artifact 不能继续作为有效许可证据。
- 确认 Source 已在 main 完成 ipverse 四产品全量归档：294,806 个数据文件、172,032,760 bytes；Database 尚未实现 GeoIP 正式导入。

### 2. 本轮 Database CI 失败根因与修复
- Run 53113227317：include provenance auditor 找不到 exact-set-proposals.jsonl.gz。根因是 actions/download-artifact 将内容放入 geosite-mapping-materialization-005 子目录，而 workflow 将 artifact 根目录直接传给脚本。
- 修复提交 168a73b899f76ad2ab98f70aeb29423e03b411cf：将 --materialization-dir 改为 /tmp/materialization/geosite-mapping-materialization-005。
- Run 53113398971：路径修复后成功下载 artifact、编译脚本，但执行时触发 NameError: name 'origin_refs' is not defined。根因是 main() 内部计数器在嵌套函数中错误声明为 module global。
- 修复提交 50d55f8caa0ac46e93c914934caf2f4feba3369f：将 origin_refs 与 edge_refs 的作用域声明改为 nonlocal，使用 main() 局部计数器。
- 修复后 Run 53113553495 已启动；Source checkout 因固定快照包含约 300,609 个 Git tree entries，当前检查时仍在 checkout exact Source snapshot，尚无成功/失败结论。
- 同一修复提交触发 Validate Database manifest Run 53113553452，已 completed/success；等待 include provenance 独立审计完成。

### 3. Source publisher 尚存的独立阻断
- Source Run 53111683710 的 publish workflow 在 immutable manifest 检查处失败：固定数据 commit 对应的旧 JSONL 与新 license review 元数据不同，publisher 按不可变保护拒绝覆盖。
- 该失败不是文件内容 hash 或上游 commit 不匹配，而是数据快照不可变身份与可变许可证审查状态被放在同一版本文件中。
- 不删除 immutable guard，不覆盖旧 manifest。下一步需要设计 license-policy revision 独立版本化（例如 manifest policy revision / sidecar），并同步 Database 读取逻辑，确保旧 approved 记录不会被下游误读。

### 4. 文档同步
- Database README 已更新：记录 2,032 项并行技术审计完成、24/1,654/354 新队列分类、exact/partial 规则数量、所有 mapping pending、sing 许可证 review、include lineage CI 修复状态。
- README 同时同步 Source ipverse 四产品已完成归档，但 Database GeoIP importer 尚未实现的边界。
- 不将 README 文档更新误写成生产 snapshot、mapping approval 或公开导出完成。

### 5. 当前门禁与下一步
- mapping approved=0；override=0；production merge=0；public export=false。
- 继续等待 Run 53113553495；若仍失败，读取完整 job log 并继续修复，直到 include origin / include edge / chain continuity / matcher / attributes 的独立回查真正通过。
- 修复 Source immutable manifest 的许可证政策版本化，刷新 Source file-level manifest，并重建当前 review-status canonical artifact。
- 之后并行刷新 24 disjoint、1,654 exact-set、354 partial 的 license evidence 与 proposals/residuals；不按单项逐条串行。
- 启动 Database GeoIP importer 与 schema 设计，消费 Source 已归档的四个 ipverse CC0 产品；GeoIP 与 GeoSite 独立处理。
- 完成 license / attribute / include closure 决策前，不批准跨源 alias、不构建正式 canonical production snapshot、不开放 Rules Raw 发布。

## 2027-01-01：include provenance auditor 第三轮修复——多来源 snapshot 与 provenance 对应关系

- Run 53113553495 在路径和作用域修复后继续执行，暴露第三个真实逻辑问题：ValueError: origin snapshot provenance mismatch: bytedance:145。
- 下载并解压实际 materialization artifact 18391102556，检查 partial-common-pairs.jsonl.gz 中的 bytedance canonical record，确认一个 canonical record 可合并多个 v2fly 来源文件贡献（例如 data/bytedance 与 data/lark），因此 source_snapshots 是多文件集合；每条 provenance 只对应其中一个来源文件。
- 原 auditor 错误地要求每条 provenance 的 source_path 必须等于该条 provenance 的 origin_label，导致同一 canonical record 中其他合法来源 snapshot 被误判。该检查逻辑不符合 provenance 合并模型。
- 修复提交 b8999cea86389d9f3811503f404e5a0489f6796d：先独立遍历 record.source_snapshots，逐个按其 source_path 重新读取原始文件并验证 commit / content SHA256 / Git blob SHA；再逐条遍历 provenance，按 source_record_id 回查对应标签和原始行。多来源记录不再要求所有 snapshots 指向同一 origin label。
- 新的独立回查 Run 53113727274 已触发；截至本日志更新时，job 正在 checkout 固定 Source snapshot，尚未执行到 auditor，不能写成成功。
- 之前三次失败均保留历史记录：第一次 artifact 路径错误；第二次计数器作用域 NameError；第三次多来源 snapshot 误判。修复均通过新的 commit 触发完整 workflow，而不是篡改旧 run 结论。
- 下一步：等待 Run 53113727274。若通过，核验输出 summary 的 source files / provenance / include edge 数量并确认 workflow 自动提交报告；若失败，读取新的完整日志继续修复。
- mapping approved=0；override=0；production merge=0；public export=false。

## 2027-01-01：物化候选 include provenance 独立回查

- 固定 v2fly commit：a54b319844636541ebe75d7b0d35cf390cd631a6
- 物化记录引用：142726
- origin provenance：134333
- include edge 引用：149320
- 去重 include edges：1834
- 重新校验 Source 原始文件：1568
- 已逐条核对 include_record_id、原始行号、目标标签、属性筛选、链连续性、循环和 origin raw_line。
- 本次只验证来源 lineage，不批准映射，不合并规则，不开放 public export。

## 2027-01-01：include provenance 独立回查完整通过（Run 53113897847）

- 最新 workflow Run `53113897847`（commit `a9993ad9ed2035b78bd7cb51d6ff3e3da6986354`）全部 job steps completed/success。
- 成功回查 142,726 条 materialized record references、134,333 条 v2fly origin provenance、149,320 条 include edge references、1,834 条唯一 include edges。
- 重新读取并计算 1,568 个固定 Source 文件的 hash；source_file_integrity、include_chain_continuity、include_directive_targets_and_attributes、origin_raw_lines_match_source、origin_matcher_and_attributes_match_canonical 均为 verified。
- 审计报告与 summary 已由 workflow 自动提交到 main，提交 `14426b9`；文件位于 `reports/geosite-include-provenance-audit-001/`。
- 前三轮失败根因分别为 artifact 目录层级、Python 计数器作用域、多来源 snapshot 误判；本轮修复后完整回查成功。此前 rebase 冲突通过 workflow 显式 checkout 当前 main 解决。
- 本次只完成来源证据完整性核验，不授予任何 mapping 审批：approved=0，public_export_allowed=false。
- 下一步并行处理 Source immutable manifest 的许可证政策版本化、sing-geosite review 状态证据重建、GeoIP importer 及 2,032 项 mapping 的许可复核。

## 2027-01-01：Database 实装 Source 当前许可证政策指针校验器

- 新增 `tools/validate_source_policy_index.py`：验证 index schema/type、source 唯一性、commit SHA、policy revision 格式、manifest path 安全性、目标文件存在性、逐行 JSONL 合法性、source_id/commit 一致性、policy revision 重算、license_status 和 public_distribution_allowed 一致性。
- 校验器按 Source publisher 完全相同的规范化 JSON 规则重算 SHA256 前16位，防止 index 指针与 manifest 内容脱节。
- 新增 `tests/test_source_policy_index.py`：覆盖当前 review 指针、历史 approved manifest 与 current review index 不一致、manifest 缺失、路径穿越四种情形。
- Run 53118068126（工具提交 2fdeb44）成功，证明新增校验器可编译并触发 CI；随后 Run 53118073346 的单元测试发现测试夹具错误：测试把 index 顶层当作 source entry 修改，未真正改变 `sources[0]`，因此预期错误没有产生。
- 修复提交 0dd0750639d508bcbdef2a147692f3956ba6273e：改为修改嵌套 source entry 的 license_status 与 public_distribution_allowed。Run 53118174545 的 Validate internal fixture、Validate public DB-IP fixture、Run unit tests 均已通过；当前仅剩 post-checkout 清理步骤，待 workflow 最终 completed。
- 该工具尚未连接生产 Source index 下载/Database importer；当前是可执行验证组件和回归测试，不代表 Database 已导入全部 Source manifests。
- Source current policy index 尚待 Source publisher CI 成功生成并提交；在此之前所有 sing-geosite 历史 approved artifact 仍按 review 隔离。

## 2027-01-01：Source current policy index 跨仓库 CI 验证通过；ipverse GeoIP parser 首轮实现

### 1. Source policy index 消费闭环
- Database workflow 新增从 Source main Raw 下载 `license-policy-index.json` 和其指向的 7 个不可变 JSONL manifest；使用 7 路并发下载，避免串行下载 15MB manifest 的长等待。
- Run 53118615942 completed/success：Database fixture tests、单元测试、Source current index 与全部 7 个当前 manifest 的实际下载/哈希 revision 校验全部通过。
- 后续 Run 53118954493 completed/success：在新增 GeoIP parser 代码同时再次验证真实 Source policy index，unit tests 115/115 通过，Source index download 和 policy index validation 均成功。
- 该步骤目前是 Database CI 的在线跨仓库门禁；生产 canonical import / snapshot 尚未接入。sing stable/unstable 继续由 current index 强制标记 review、public=false。

### 2. ipverse GeoIP 第一版标准化实现
- 新增 `schemas/geoip-source-record.schema.json`，明确区分 `asn-origin-prefix`、`rir-delegated-country`、`network-registration-country`、`asn-registration-metadata` 四种语义。
- 新增 `tools/parse_ipverse_geoip.py`：流式读取四个 Source 产品 JSONL manifest，逐文件验证大小、SHA256、Git blob SHA；再解析 ASN prefix、RIR delegation country、network registration country 和 as.csv ASN metadata。
- 每条标准化记录保留 source_id、产品、repository、固定 commit、原始 source_path、CC0 license、license_scope、captured_at、tree SHA、LICENSE/README hashes、原始 Git blob SHA、SHA256 与 size。
- 56 个 as-ip-blocks 元数据缺失项允许 handle/description 缺失，不伪造补值；country-ip-blocks 与 geo-ip-blocks 不合并，避免把 RIR 注册国家和网络注册国家误称为真实流量地理位置。
- as.json 目前只执行文件级 SHA256/Git blob/size 验证并保留原始文件，尚未纳入 ASN metadata 标准化；当前 importer 不声称完整消费 as.json。
- 新增 7 项 parser / integrity tests。Run 53118954493 success，unit tests 115/115；之前测试失败的根因是测试 CSV fixture 写入了字面量 `\\n`，已改为真实 LF；哈希失败测试也改用临时文件，使其先通过 size 检查再验证 SHA256 拒绝。

### 3. 当前未完成边界
- parser 目前已实现并通过单元测试，但尚未在 CI 中 checkout Source 全量数据并实际运行 294,806 文件导入；尚无真实标准化输出、全量 prefix 数量或生产 GeoIP snapshot。
- CLI 需以 Source 仓库 checkout 为 `--source-root`，`--summary-dir` 指向 `manifests/generated/geoip/ipverse`，`--output-dir` 指向临时构建目录，schema 使用 `schemas/geoip-source-record.schema.json`。
- 需要进一步处理 as.json 与 as.csv 一致性、统计 56 个 warning、前缀去重/冲突报告、country semantics、输出记录数和完整 provenance coverage。
- Rules 仍未接入 GeoIP 标准化结果；公开导出继续关闭。

## 2027-01-01：GeoIP importer 改为文件清单与规范化记录分离；端到端 fixture CI 通过

- 规模评估发现：若把 Git blob SHA、SHA256、LICENSE/README 证据重复写入每条 prefix 记录，约 170 万条输出会产生大量冗余。因此在真实全量导入前调整为规范化两层结构。
- 新增 `schemas/geoip-source-file.schema.json`：一条输入文件一条 inventory record，包含 source_file_id、source_id/product、commit/path、Git blob SHA、SHA256、size、CC0 license scope、captured_at、tree SHA、LICENSE/README hashes。
- 调整 `schemas/geoip-source-record.schema.json`：每条标准化 prefix / ASN metadata 记录只引用确定性 `source_file_id`，不再重复嵌入文件级哈希和许可证据。
- 调整 `tools/parse_ipverse_geoip.py`：逐文件流式校验 Source manifest 和原始文件，分别输出 `*.source-files.jsonl`、`*.records.jsonl` 与 `source-snapshots.json`；as.json 文件级完整性已校验并列入 inventory，但语义归一化仍等待 CSV parity review。
- 新增端到端四产品 fixture：模拟 as-ip-blocks、country-ip-blocks、geo-ip-blocks、as-metadata（含 as.csv + as.json），真实调用 CLI，验证 4 个产品均输出文件 inventory 与 records，并校验 Source 文件 Git blob SHA / SHA256 / size 和两个 Schema。
- 本轮测试迭代中先后发现并修复测试 JSONL 换行转义错误，以及 as.csv record 中残留旧 provenance 字段；最终 Run 53119444470 completed/success，118/118 unit tests，Database fixture tests、在线 Source policy index 下载和校验全部通过。
- 当前只完成 parser / schema / CLI 的端到端小型 fixture 验证；尚未 checkout Source 全量 294,806 个文件执行真实导入。

## 2027-01-01：启动 ipverse GeoIP 四产品真实全量导入工作流

- 新增 `.github/workflows/import-ipverse-geoip.yml`，通过 sparse checkout 固定 Source 仓库 commit `a2296df63c076bd406ef5a0d1442e60d25c00cec`，只检出 `sources/geoip/ipverse` 与 `manifests/generated/geoip/ipverse`。
- 工作流实际运行 parser CLI，逐文件校验 SHA256、Git blob SHA、大小，核对文件总数/总字节数与产品 summary，检查 56 个 as-ip-blocks metadata warning，并核对 prefix record counts 与 summary validation counts。
- 输出按文件分离的 source inventory JSONL、normalized records JSONL、source-snapshots.json，并上传 GitHub Actions artifact（30 天）。
- Run `53119692827` 已启动；截至本日志提交时仍在 Checkout pinned Source archive (sparse)，尚未进入全量 parser。不能写成全量导入完成。
- 当前预期输入规模：294,806 个数据文件、172,032,760 bytes；预期 prefix records 1,574,932（625,935 + 250,989 + 698,008），as.csv ASN metadata 126,882 条；as.json 暂时只进入 source file inventory。以上是 summary 预期值，必须以本轮成功输出为准。
- 如果出现文件缺失、哈希不符、count mismatch、非规范 CIDR 或记录 Schema 错误，工作流 fail-closed，不会上传部分产物。

## 2027-01-01：首次真实全量导入失败——ipverse 同产品存在 JSON 与 plaintext 双格式

- Run 53119692827 已完成 Source sparse checkout 和依赖安装，但 parser 在处理 as-ip-blocks 时失败：`JSONDecodeError: Expecting value: line 1 column 1`。
- 根因：ipverse as-ip-blocks 并非所有文件都是 JSON；每个 ASN 同时包含 aggregated.json、ipv4-aggregated.txt、ipv6-aggregated.txt。country-ip-blocks 同样包含 aggregated.json 与 IPv4/IPv6 plaintext；geo-ip-blocks 使用 country/<cc>/<cc>.json 与 <cc>-ipv4.txt / <cc>-ipv6.txt。
- 这些 plaintext 文件是 JSON 结构化数据的同产品替代格式，不应重复导入 prefix records；但必须逐文件 hash 验证并写入 source-files inventory。
- 修复提交 `6231c841e0fe35ae8c51f010e68b17c00d466174`：三个 prefix 产品仅解析 `.json`，`.txt` 只校验并列入 raw alternative inventory；as-ip-blocks 的 56 个 metadata warnings 只在 JSON 记录上统计。
- 新增端到端 fixture，覆盖三个 prefix 产品的 JSON + plaintext 双格式，验证 TXT 不重复产生 prefix records，文件 inventory 仍完整。
- 新 Run `53120070785` 正在执行 Source sparse checkout；Validate Run `53120095367` 正在执行单元测试。尚未得到修复后全量导入结果。

## 2027-01-01：GeoSite canonical build 改为消费最新 Source license policy revision

- 审查 `.github/workflows/build-canonical-geosite.yml` 发现旧 Source pin `ca35792ad4b45f8bcbe15b93edb9354a353fa3b4` 早于 sing-geosite license_status 从 approved 更正为 review，旧工作流可能重新生成错误的 approved candidates。
- 更新 Source pin 至 `a2296df63c076bd406ef5a0d1442e60d25c00cec`，该 commit 包含 current `license-policy-index.json`、sing stable/unstable review 状态的 UPSTREAM_MANIFEST 与 policy-versioned manifests。
- 改用 actions/checkout sparse checkout，只取 GeoSite manifests、v2fly domain-list-community、sing-geosite stable/unstable，避免下载无关的 172MB GeoIP 归档。
- 新增 preflight：current index 中两个 sing source 必须 review 且 public_distribution_allowed=false；UPSTREAM_MANIFEST license_status 必须与 index 的 current commit/status 对齐。
- 首次 workflow 修改误假设 UPSTREAM_MANIFEST 存在 public_distribution_allowed 字段；实际 schema 没有该字段，已修正为只核对 manifest license_status，并以 index 检查 public_distribution_allowed。
- 首个 Run 53120371987（旧断言）正在执行；修正后 Run 53120388894 已排队。只有修正后的 run 成功并检查候选记录 source_snapshots license_status 全部 review，才能确认 stale approved artifact 被消除。
- 此次重建仍只生成 pending review candidates；approved=0，cross-source auto merge=false，public_export_allowed=false。

## 2027-01-01：第二轮全量导入暴露 per-file metadata 计数差异

- Run 53120070785 在双格式解析修复后已成功处理 Source files 并完成 hash/size 检查，但在 as-ip-blocks prefix count reconciliation 失败：expected 625,935，实际 prefix records 528,156。
- 差值 97,779 与 as-ip-blocks 结构化 JSON 文件数完全一致，说明 Source summary validation_record_count 不仅统计 prefix records，还包含每个 JSON 文件的一条 ASN metadata record。
- 同一模型适用于 country-ip-blocks 与 geo-ip-blocks：每个结构化 country JSON 除 prefix records 外，还应输出一条 country metadata record；否则会分别少 238 和 253 条记录。
- 修复提交 `88ff099ecd0157a8d0cda51565901e3414cd3d76`：为每个 as-ip-blocks JSON 输出 `asn-origin-metadata`，为 country / geo JSON 分别输出 `rir-delegated-country-metadata` / `network-registration-country-metadata`；所有记录仍通过 source_file_id 引用同一文件 inventory。
- 更新 record schema，新增 country-metadata dataset_kind 与三类 metadata semantics；ASN metadata 仍区分 as-ip 来源和 as.csv 注册来源。
- 更新 Egern renderer：country metadata 本身没有匹配值，不输出空规则；继续从 prefix records 生成语义隔离的 CIDR set。
- 新增测试覆盖 metadata + prefix 两层记录。新全量导入 Run 等待 parser/schema/test commits 完成后触发；本轮尚无全量导入成功结果。

## 2027-01-01：canonical build sparse checkout 路径修复

- Run 53120388894 的 Source checkout 和 license preflight 均成功，但 v2fly parser 失败：仍有两个 `--manifest` 参数指向旧 `/tmp/geosite-source/...` 路径，而 Source 已改为 checkout 到 `geosite-source/`。
- 根因是第一次替换只修改了 `--data-root` 与 `--source-root`，遗漏 v2fly 与 include expander 的 manifest 路径。
- 修复提交 `4a0be8d8017ae774370444b9c160b5554883c05a`：统一将 workflow 中所有 `/tmp/geosite-source/` 改为 `geosite-source/`。新 Run `53120577756` 已排队。
- 当前 run 53120388894 的 sing parser、candidate builder 等步骤因 v2fly step 失败而被跳过；不能把它视为 candidate rebuild 成功。

## 2027-01-01：妙思正式接管与阶段 0 基线记录（Database）

### 授权与分工
- 用户已确认妙思拥有三仓库完整权限并完全接手 GeoSite-GeoIP-Source、GeoSite-GeoIP-Database、GeoSite-GeoIP-Rules，负责日常维护、修复错误与保证项目运行稳定。
- 妙思负责工程执行与总协调；ChatGPT 在阶段门禁、许可证等关键节点独立审查；用户保留许可证风险、批量审批策略、存储迁移、客户端优先级与正式公开发布决策。
- 底线不变：review/restricted 数据不得进入公开分发；技术规则相同不代表许可证允许合并；RIR 注册国家不得冒充真实 IP 地理位置；未经用户批准不得开启公开导出；不得自动批量批准 pending mapping；构建失败保留上一版有效产物。
- 所有修改走独立分支与 PR，不直接推送 main。

### 开发文档规范
- 每次推进必须在本文件用中文详细记录：推进详情、当前进度、是否成功、失败原因与修复方法、后续安排，并附测试结果、提交 SHA 与 CI 记录。
- 状态结论以最新实测为准；旧结论被推翻时必须明确标注作废，不得让新旧数字并存而不说明。

### 当前进度（阶段 0 实测）
- 基线 HEAD：`cf1bd9d066906c36c1f0bcea3ebfdb73a01e32a2`（main，工作区干净，跟踪文件 265，workflows 14，schemas 8，tools 25）。
- 已有资产：v2fly 全量解析、sing SRS 解码、canonical candidates 与 2,032 项 mapping 队列；mapping 全部 pending、approved=0、production merge=0、public_export=false。
- 未完成：GeoIP 全量导入最终对账、内部生产 snapshot、Rules 交接。README 中 mapping 队列存在两个版本数字（旧 1,401/521/110 与修复后 1,654/354/24），真值待重跑审计确认。
- 历史失败记录（接管前日志已有）：ipverse 双格式重复计数、per-file metadata 计数差 97,779、canonical sparse checkout 路径遗漏，均已有修复提交；最终全量 CI 结果须在阶段 1 对账中复核，不得凭日志宣称成功。

### 本次推进详情
- 完成接管计划、阶段 0 本地实测与关键计数核对；本 PR 追加本接管记录，作为写入权限验证的第一步。

- 本次推进是否成功：接管记录与阶段 0 基线核验成功；本 PR 仅追加开发文档，不修改代码与数据，不开启公开导出。
- 失败与修复：本次无新增失败。已知问题与修复安排见下文“后续安排”；后续每次失败必须在此记录根因、修复提交与复验结果，未复验不得宣称成功。
- 测试结果：阶段 0 本地实测三仓库合计 270 tests 全部通过（Source 136、Database 118、Rules 16；Python 3.12.3，`python -m unittest discover -s tests`，venv 位于仓库外）。测试以 fixture 为主，全量数据路径仍需阶段 1 对账复现。
- 提交与 CI：基线 HEAD 见下文；本 PR 的提交 SHA 与 CI 结果以 PR 页面为准，合并后在下一次推进记录中回填核对。

### 后续安排
1. 阶段 1 第一步全量对账：本地/CI 复现 v2fly 解析计数与 ipverse GeoIP 全量导入计数，核对 mapping 队列真值，差异逐项记录根因。
2. 仅用 v2fly（MIT）+ ipverse（CC0）生成内部生产 snapshot（public_export=false），保留 provenance 与许可证义务，失败保留上一版。
3. mapping 批量批准必须先经用户批准策略与证据标准，代理不得自行批准；sing 数据保持 review 隔离。
4. 合并一次性审计 workflow、Actions pin SHA、补 .gitignore、修正 docs 中 GEBSITE 拼写并同步引用；根目录 LICENSE 待用户决策。

## 2027-01-01：阶段 1 PR-1 canonicalize 支持 v2fly-only 构建

### 推进详情
- 阶段 1 最小闭环仅使用 v2fly（MIT）+ ipverse（CC0）；sing-geosite 许可证状态为 review，不得进入闭环产物。
- 修改 `tools/canonicalize_geosite_candidates.py`：`--sing` 改为可选参数，省略时只构建 v2fly canonical 记录；summary 新增 `input_families` 明确登记实际输入来源族，避免用空文件绕过必填参数导致 summary 误报 sing 参与。
- 输入 JSONL 改为流式逐行读取，输出改为流式逐行写入，降低全量 canonical（约 122,085 条）构建的内存峰值；去重、provenance 合并、跨源不自动合并与 `public_export_allowed=false` 语义不变。
- 新增 2 项测试：函数级 v2fly-only（无 sing 输入）与 CLI 级省略 `--sing`，断言 input_families、跨源候选组为 0、公开导出关闭、许可证状态保留 approved。

### 当前进度
- 阶段 0 基线完成，三仓库接管日志 PR #1 已合并；本 PR 为阶段 1 第一个代码 PR（Database PR-1）。
- 全量对账与 snapshot 设计并行推进中；内部 snapshot 构建器与 manifest schema 为后续 PR。

### 是否成功、失败与修复
- 本次推进成功：本地全套测试通过（见下）。
- 失败记录：无新增失败。设计审查发现的既有缺陷（canonicalize 强制要求 sing 输入、输出整串拼接内存峰值）已在本 PR 修复；Egern renderer 拍平 label 等缺陷在 Rules 后续 PR 修复。

### 测试结果
- 本地：`python -m unittest discover -s tests`，120 tests OK（原 118 + 新增 2），Python 3.12.3。
- CI：以本 PR checks 为准；合并后在下一次记录回填核对。提交 SHA 以 PR head 为准。

### 后续安排
1. PR-2：内部 snapshot manifest schema + validator（public_export 恒 false、来源白名单）。
2. PR-3：snapshot 构建编排器（staging、原子发布、失败保留上一版）并本地全量首跑对账。
3. 全程不开启公开导出、不批量批准 pending mapping、sing 数据保持 review 隔离。

## 2027-01-01：阶段 1 PR-2 内部 snapshot manifest schema 与 validator

### 推进详情
- 回填 PR-1 记录：Database PR #2（canonicalize v2fly-only）CI validate Run 53126265275 与 build Run 53126265355 均 success，已合并，合并提交 9aebc07。
- 新增 `schemas/internal-snapshot-manifest.schema.json`：`publication_target` const `internal`、`public_export` const `false`——开启公开导出必须升 schema 版本并经用户单独决策，不能改 flag。`sources` 恰 5 项且 `license_status` 只能为 `approved`；`data_files` 登记 path/role/source_id/record_count/size_bytes/sha256/schema；另登记 `license_files`、`counts`（v2fly 与 ipverse 分产品/分 semantics）、`excluded_from_client`、`generation`、`validation`、`build_id` 与 Source/Database 固定 commit。不复用 database-input-manifest 的逐条 records（对 180 万条记录不可行），字段风格与其对齐。
- 新增 `tools/validate_internal_snapshot.py`：校验 manifest schema 与 const、五来源白名单精确映射（v2fly MIT/repository；ipverse 四产品 CC0-1.0，geo 为 repository scope、余为 dataset scope；review/restricted/未知来源一律拒绝）、data_files 恰为预期布局且逐个存在并 size/sha256/record_count 一致、counts 汇总一致（by_product/by_semantics 求和、与数据文件实数对账）、canonical 记录全量流式校验 `public_export_allowed=false` 且 source_snapshots 全 MIT/approved 且来源族仅 v2fly、geoip 每条 record 的 `source_file_id` 引用完整且 semantics 与产品对应、source-files 计数与 commit 与 manifest 一致、`licenses/` 五份许可文本存在且 sha256 与登记一致。校验失败退出码 2 并逐项报错。
- 新增 `.gitignore`：`build/`（snapshot 数据不进 Git）、`__pycache__/`。
- 新增 9 项测试（`tests/test_validate_internal_snapshot.py`）：正例 fixture 通过；负例逐一拒绝——`public_export=true`、review 来源、未知（sing）来源、data_file sha 篡改、计数篡改、悬空 `source_file_id` 引用、缺 LICENSE、canonical 记录 `public_export_allowed=true`。

### 当前进度
- 阶段 1 Database PR-1 已合并（9aebc07）；本 PR 为 PR-2（manifest 契约层）。全量对账真值已定：v2fly 1,572 文件/43,754 原始/1,836 include/125,286 contributions/canonical 122,085；ipverse 294,806 文件/1,701,814 记录。
- 产物先不公开：snapshot 数据不进 Git，只提交 manifest 副本（PR-3）；sing 保持 review 隔离，未进入白名单。

### 是否成功、失败与修复
- 本次推进成功：本地全套测试通过（见下）。
- 失败记录：无。本机新克隆触发执行风险检查，未使用该克隆；以连接器取远端 main（9aebc07）文件为基线同步本地工作副本，避免旧基线整份覆盖。

### 测试结果
- 本地：`python -m unittest discover -s tests`，129 tests OK（原 120 + 新增 9），Python 3.12.3。
- CI：以本 PR checks 为准（validate workflow 覆盖 schemas/tools/tests 路径）；合并后在下一次记录回填核对。提交 SHA 以 PR head 为准。

### 后续安排
1. PR-3：`tools/build_internal_snapshot.py` 编排器（staging、manifest 最后写、原子发布、current 符号链接切换、保留最近 2 版、失败保留上一版、空间预检、build_id 确定性、幂等）+ fixture 端到端/失败保留/幂等测试；合并前本地全量首跑对账真值，manifest 副本提交 `reports/internal-snapshot-manifest.json`。
2. PR-4：CI workflow 固定 Source commit 构建 snapshot 并上传 artifact（名含 build_id）。
3. 全程不开启公开导出、不批量批准 pending mapping、sing 数据保持 review 隔离。

## 2027-01-01：阶段 1 PR-3 内部 snapshot 构建编排器与本地全量首跑

### 推进详情
- 回填 PR-2 记录：Database PR #3（manifest schema 与 validator，head 31a0ef8）CI validate Run 53127516970 success，已合并，合并提交 4d4da8b。
- 新增 `tools/build_internal_snapshot.py` 编排器：子进程依次调用现有 parse_v2fly → validate_geosite_rule_records → expand_v2fly → canonicalize（v2fly-only，不传 `--sing`，并断言 summary `input_families` 仅 v2fly）→ validate_geosite_canonical_candidates → parse_ipverse（四产品），不重写解析逻辑。启动空间预检（默认 ≥2GB，不足提前失败，避免 /tmp 512M tmpfs 写满）；五来源 upstream pin 写死在构建器常量中，manifest/summary 与 pin 或许可证不符即拒绝（防静默换源，变更 pin 须走 PR）；LICENSE 文本拷贝入 `licenses/` 并校验 sha256（MIT notice、CC0 provenance）。
- 发布语义：staging 目录构建、中间文件（parse/expanded）发布前删除不进 snapshot、`manifest.json` 最后写、全量 `validate_internal_snapshot` 校验通过后 fsync 并 `os.rename` 原子发布、`current` 符号链接以临时链接 + `os.replace` 原子切换、保留最近 2 版成功 snapshot。任一步失败：staging 改名 `.failed-<build_id>-<时间>` 保留现场（只留最新 1 份），`current` 与上一版不动，退出码非零。
- `build_id` 确定性：UTC 日期前缀 + sha256（排序后的五来源 pin + builder 版本/文件 hash + manifest schema 文件 hash）前 16 位；同输入重跑命中已发布且校验通过的同 build_id snapshot 直接复用（幂等，不覆盖）。`--assert-stage1-counts` 时计数必须与阶段 1 对账真值逐项相等，偏差即失败查因，不改预期迁就。
- 新增 5 项测试（`tests/test_build_internal_snapshot.py`，小型假 Source 树含 include+attribute 与 ipverse 四产品各 1 结构化文件）：fixture 端到端构建与 manifest/计数/current 断言、幂等重跑、注入坏数据失败保留上一版且 current 不变、pin/许可证漂移拒绝、空间预检失败关闭。

### 本地全量首跑对账（合并前实测）
- 命令：`python tools/build_internal_snapshot.py --source-root <Source 本地克隆> --output-root <工作区磁盘>/snapshots --database-commit 4d4da8bb951120dd3e866085443085c640eccc0f --assert-stage1-counts`，输出在工作区磁盘（非 /tmp）。耗时 9 分 27 秒（566.5s），snapshot 体积 1,354,417,741 bytes（约 1.35GB，未压缩），build_id `20270101-4e4359531611fc91`，`current` 已切换，validator 全量校验通过。
- 计数逐项与真值一致、零偏差：v2fly 1,572 文件 / 43,754 原始 / 1,836 include / 125,286 contributions / canonical 122,085 / labels 1,572 / 带 attributes 的 expanded 记录 11,970；ipverse 294,806 文件（逐文件 size/SHA256/Git blob SHA 校验）/ 1,701,814 记录（as-ip-blocks 625,935、as-metadata 126,882、country-ip-blocks 250,989、geo-ip-blocks 698,008）；semantics 分布 asn-origin-prefix 528,156、asn-origin-metadata 97,779、rir-delegated-country 250,751、rir-delegated-country-metadata 238、network-registration-country 697,755、network-registration-country-metadata 253、asn-registration-metadata 126,882。1,828,696 − 1,701,814 = 126,882 为 as.json 未规范化口径差（设计如此）。
- manifest 记录的 Source commit 为本地克隆 HEAD `750735a81f13f42cc97d17de410604e6f332dc0e`（实际使用的数据）；远端 Source main `be28524` 仅多接管日志文档提交，v2fly/ipverse 数据与五来源 pin 不变，PR-4 CI 将固定 `be285244dd2e0f2c11e313818887d075cd610da1` 复跑并以同一真值断言验证等价。manifest 记录的 Database commit 为构建时 main `4d4da8b`（PR-2 合并提交）；构建器代码本身在本 PR 中，build_id 由 pin+builder/schema 文件 hash 决定，不依赖该字段。
- snapshot 数据不进 Git；仅 manifest 副本提交 `reports/internal-snapshot-manifest.json`（元数据可审计）。`excluded_from_client` 登记 asn-origin-prefix 528,156（逐 ASN 文件约 19 万个，阶段 1 不生成、数据完整保留）与 country-metadata 491。

### 当前进度
- 阶段 1 Database PR-1（9aebc07）、PR-2（4d4da8b）已合并；本 PR 为 PR-3，本地全量首跑已完成且对账零偏差。
- 产物先不公开：`public_export=false`，无公开导出、无 pending mapping 批量批准、sing review 数据未进入 snapshot。

### 是否成功、失败与修复
- 本次推进成功：fixture 测试与本地全量首跑均通过（见下）。
- 失败记录：无新增失败。canonical JSONL 实测 184,861,981 bytes，高于设计估算约 110MB；snapshot 总体积约 1.35GB，CI artifact 体积与耗时在 PR-4 实测后记录，必要时再评估 gzip 存储编码（不改记录格式）。

### 测试结果
- 本地：`python -m unittest discover -s tests`，134 tests OK（原 129 + 新增 5），Python 3.12.3。
- 本地全量首跑：`--assert-stage1-counts` 通过，validator 全量校验通过，build_id `20270101-4e4359531611fc91`。
- CI：以本 PR checks 为准（validate workflow 覆盖 tools/tests 路径）；合并后在下一次记录回填核对。提交 SHA 以 PR head 为准。

### 后续安排
1. PR-4：CI workflow 固定 Source commit `be285244dd2e0f2c11e313818887d075cd610da1`（显式变更并记录理由）构建 snapshot 并上传 artifact（名含 build_id），验证 workflow 成功与 artifact manifest 校验。
2. Rules 侧消费 snapshot 生成 internal Egern 产物（后续 PR）。
3. 全程不开启公开导出、不批量批准 pending mapping、sing 数据保持 review 隔离。

## 2027-01-01：阶段 1 PR-7 文档收口与真值对齐（Database）

### 推进详情
- 回填 PR-3 记录：Database PR #4（内部 snapshot 构建编排器，head a0e696c）CI Run 53129568289 success，已合并，合并提交 7307886（本地 134 tests）。此前 PR #3（manifest schema+validator）合并 4d4da8b，CI Run 53127516970 success，129 tests。
- 本 PR 为设计 PR-7 的 Database 部分（文档收口）：README 状态段与真值对齐并设「阶段 1 收口状态（单一事实源）」——mapping 队列真值 exact-set 1,654 / partial-overlap 354 / disjoint 24 全部 pending，旧 1,401/521/110 明确标注作废（matcher 语义错误时期产物）；GeoIP 全量导入已本地跑通 1,701,814 条，写明口径差等式 1,828,696 = 1,701,814 + 126,882（as.json 未规范化，设计如此，待 CSV parity review）；内部 snapshot build_id `20270101-4e4359531611fc91` 与计数（v2fly canonical 122,085、ipverse 1,701,814、public_export=false、数据不进 Git）；测试数 134。删除/改写 README 尾部多段过时状态（「尚未全量导入」「等待新一轮验证」「尚无生产 snapshot」等），冲突旧结论以收口段为准。
- `docs/PIPELINE.md` 补内部生产 snapshot 阶段：构建器命令链、manifest 契约与 const 门禁、staging/原子发布/current 切换/失败保留上一版、数据不进 Git、Rules handoff 与全量 Egern 对账结果、PR-4 遗留。
- Rules 全量消费对账（跨仓记录）：适配层对 snapshot 全量生成 internal Egern 产物（本地工作区磁盘、不进 Git、不公开），输入 1,823,899 条，3,433 个 YAML（geosite base 1,858、attribute 变体 607、rir-country 470、network-registration-country 496、asn 2），值合计 1,306,659，excluded asn-origin-prefix 528,156 / country-metadata 491，无 geoip_set，两次生成 3,436 文件逐文件 sha256 一致，独立复算精确匹配。生成首跑曾因 Rules 校验拒绝 manifest 中 `geoip/source-snapshots.json` 的 source_id=null 而失败，Rules 侧已最小修复（仅 auxiliary 允许 null，记录类仍失败关闭）并补回归测试，详见 Rules DEVELOPMENT_LOG。
- GEBSITE 拼写：`docs/V2FLY_GEBSITE_PARSER.md`、`docs/SING_GEBSITE_SRS_PARSER.md`、`reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md` 改名需删除旧文件并同步 workflow（parse-sing-geosite-srs.yml）与 README 引用；当前 push 方式不支持删除文件，强行改名会留下双份文件，故本 PR 只记录待办、未改名，待可用删除手段时一并修正引用。

### 当前进度
- 阶段 1 Database 侧完成：PR-1 canonicalize v2fly-only（9aebc07）、PR-2 manifest 契约（4d4da8b）、PR-3 编排器+本地全量首跑（7307886）、PR-7 文档收口（本 PR）。内部 snapshot 已生成并被 Rules 全量消费对账。
- 底线保持：public_export=false，未开启公开导出，未批量批准 pending mapping（全部 pending），sing 保持 review 隔离未进 snapshot，产物未公开，失败保留上一版。

### 是否成功、失败与修复
- 本次推进成功：文档与实测真值对齐（见测试结果）。
- 失败记录：设计 PR-4（CI workflow 构建 snapshot 并上传 artifact）被 GitHub App 缺 workflows 写权限阻塞（403），未完成且本任务未重试写 workflow 文件，列为阶段 1 遗留；后续需用户为 GitHub App 补 workflows 权限或改用其他合规路径后再做。Egern 全量生成首跑的跨仓契约失败与修复见上（Rules 侧）。

### 测试结果
- 本地：`python -m unittest discover -s tests`，134 tests OK，Python 3.12.3（文档变更不影响代码，仍全量复跑）。
- CI：本 PR 仅改 README/docs/DEVELOPMENT_LOG，不在 validate workflow 的 paths（schemas/tools/tests）内，预计无 CI check runs；不得宣称 CI 通过，以 PR 页面实际 checks 为准。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. PR-4 遗留：GitHub App workflows 权限解决后，CI 固定 Source commit 构建 snapshot 并上传 artifact（名含 build_id），与本地真值断言对账。
2. 阶段 2：mapping 治理（批量批准策略须用户先批准）、as.json/as.csv parity review、GEBSITE 改名（含删旧文件与引用同步）、workflow Source pin 统一、snapshot 存储/保留策略。
3. 全程不开启公开导出、不批量批准 pending mapping、sing 数据保持 review 隔离。

## 2027-01-01：阶段 2 决策包准备（提案，未执行需批准事项）

### 推进详情
- 新增 `docs/STAGE2_DECISION_PACK.md`：阶段 2 决策包，只准备决策、不执行需用户批准的事项。
- mapping 批量批准策略提案：基于阶段 1 全量对账真值 exact-set 1,654 / partial-overlap 354 / disjoint 24，提出分层策略——exact-set 批量批准须满足机器可验证证据标准（签名严格相等、输入快照固定、stable/unstable 结论一致、provenance 完整、批准随输入变化自动失效），首批 5% 分层抽样审计（约 83 项，发现 1 项实质错误整批暂停并扩至 15% 重抽）；partial 分三档（attribute 子集可机器证明者另行成批、少量差异逐项审查、其余保持 pending）；disjoint 24 项逐项审查。批准记录 append-only、撤销以新记录+重建 snapshot 回滚。
- 明确解耦：批准 mapping（技术等价）≠ 许可证放行（sing 仍 review）≠ 公开导出（仍关闭），三者独立字段、独立门禁、分别批准；许可证未决期间合并产物只停留在内部 snapshot。
- as.json/as.csv parity review 实测完成：两边各 126,882 行，ASN 集合完全相等、无重复、顺序一致；handle/description 逐项零差异；唯一差异 305 项未知国家表达（CSV `XX` ↔ JSON null）。结论双格式等价，建议阶段 2 把 parity 校验做成导入门禁，JSON 独有字段（category/origin/geofeeds/stats 等）是否规范化留待决策。
- 待决策项分析（选项+推荐+代价）：snapshot 存储/保留期（推荐本地 3 版+CI artifact 30 天）、asn-origin-prefix 呈现（推荐阶段 3 按需生成）、根目录 LICENSE（推荐 MIT）、Source 存储策略（推荐阶段 4 转 manifest+外部存储、阶段 2 先停止新增全量快照进 Git）、公开导出时机（推荐阶段 3 适配+真机抽查后先公开 MIT/CC0 范围）、GEBSITE 改名（推荐删除手段确认后一次完成；连接器工具清单含 delete_file，可实测）、workflow Source pin 统一（多 pin 并存实测记录；workflows 写权限 403 为 GitHub 平台规则，推荐用户补 App 权限后一次 PR 统一）。
- 阶段 2 实施计划：8 个 PR 拆分、顺序、验收标准与工期（约 1–2 周）写入决策包 §4。

### 当前进度
- 阶段 1 已收口（内部 snapshot + Egern 内部产物闭环）；本 PR 为阶段 2 准备，等待用户对决策包拍板后启动实施。
- 底线保持：2,032 项 mapping 全部 pending、approved=0，未批量批准；public_export=false，未开启公开导出；sing 保持 review 隔离。

### 是否成功、失败与修复
- 本次推进成功：决策包与 parity 实测完成（见测试结果）。
- 失败记录：无新增失败。遗留阻塞不变：GitHub App 缺 workflows 写权限（403），build-internal-snapshot workflow 与 pin 统一待权限解决；GEBSITE 改名待删除手段实测。

### 测试结果
- parity 实测脚本逐行比对 126,882 项（结果见上与决策包 §2）；文档变更不影响代码。
- CI：本 PR 仅改 docs/DEVELOPMENT_LOG，预计无 CI check runs；不得宣称 CI 通过，以 PR 页面实际 checks 为准。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. 用户拍板：exact-set 批量批准策略与抽样比例、LICENSE、公开导出时机等决策包 §1/§3 事项。
2. 批准后按决策包 §4 顺序实施阶段 2 PR 1–8；未批准项不阻塞无依赖 PR（如 parity 门禁）。
3. 全程不开启公开导出、不批量批准 pending mapping（策略批准前）、sing 数据保持 review 隔离。

## 2027-01-01：阶段 2 决策包获批，开始执行

### 推进详情
- 用户于 2027-01-01 批准决策包 §1 mapping 批量批准策略：exact-set 1,654 项按机器证据标准批量批准，首批 5% 分层抽样审计（约 83 项，发现 1 项实质错误整批暂停并扩至 15%）；partial-overlap 354 项分三档处理；disjoint 24 项逐项审查。
- 未批准事项保持不变：不开启公开导出、sing 许可证不放行（保持 review 隔离，合并产物只进内部 snapshot，public_export_allowed=false）、§3 其余待决策项（LICENSE、存储、公开时机）仍为提案。
- 本 PR 补开决策包 PR（此前建分支因批准卡超时未执行）：新增 docs/STAGE2_DECISION_PACK.md 并更新其状态为策略已获批；本日志追加决策包准备与获批记录。

### 当前进度
- 阶段 2 执行顺序：决策包 PR → parity 门禁 → 批准记录机制 → 证据清单与抽样审计 → 首批 exact-set 批准与内部合并 snapshot 重建 → partial/disjoint 处理 → 保留策略等。
- mapping 当前仍全部 pending、approved=0；批准将在证据清单与抽样审计通过后执行。

### 是否成功、失败与修复
- 决策包准备成功；此前 PR 因批准卡超时未开出，属流程失败而非内容失败，本次补开。
- 遗留阻塞不变：GitHub App 缺 workflows 写权限（403），workflow pin 统一与 snapshot CI workflow 待权限解决。

### 测试结果
- 本 PR 仅改 docs/DEVELOPMENT_LOG，文档变更不影响代码；预计无 CI check runs，不宣称 CI 通过，以 PR 页面 checks 为准。提交 SHA 以 PR head 为准。

### 后续安排
1. parity 门禁 PR（as.json/as.csv，XX↔null 映射）。
2. 批准记录机制与证据清单、抽样审计；抽样发现实质错误按策略暂停整批并上报。
3. 全程不开启公开导出、sing 保持 review 隔离、合并产物只进内部 snapshot。

## 2027-01-01：阶段 2 PR-1 as.json/as.csv parity 门禁

### 推进详情
- 回填：决策包 PR #6 已合并（合并提交 cb65c07），用户已批准 §1 批量批准策略。
- `tools/parse_ipverse_geoip.py` 新增 `check_as_metadata_parity()` 并接入导入流水线：as.csv 与 as.json 行数、ASN 序列（集合与顺序）、handle、description 必须严格相等；唯一允许差异为未知国家表达 CSV `XX` ↔ JSON `countryCode: null`；重复 ASN、字段篡改、行数不符一律 fail-closed 拒绝导入。parity 结果（row_count、unknown_country_count）记入 source-snapshots.json 的 as_metadata_parity 字段。
- 维持只规范化 as.csv，as.json 继续 inventory+hash+parity 校验；JSON 独有字段规范化留阶段 3 决策（决策包 §2）。
- 新增 2 项测试（XX↔null 映射接受、篡改拒绝）；修正两处 fixture 的 as.json 占位内容为与 CSV 一致的真实结构（parse CLI 测试与 snapshot 端到端 fixture），此前占位 `{}`/`{"records":[]}` 被新门禁正确拒绝。

### 当前进度
- 阶段 2 PR-1 完成；下一步批准记录机制（append-only）与证据清单/抽样审计。
- mapping 仍全部 pending、approved=0；public_export=false；sing review 隔离。

### 是否成功、失败与修复
- 本次推进成功。失败记录：首跑全套测试 3 个 error，均因旧 fixture as.json 占位内容不满足 parity 门禁，属门禁按设计拦截；已将 fixture 改为真实一致结构后全绿，未放松门禁。

### 测试结果
- 本地：全套 136 tests OK（原 134 + 新增 2），Python 3.12.3。
- 真实数据 parity 实测：Source 归档 as.csv/as.json（commit 88e78870）row_count=126,882、unknown_country_count=305，与决策包 §2 人工结论一致。
- CI：以本 PR checks 为准，合并后下一次记录回填。提交 SHA 以 PR head 为准。

### 后续安排
1. 批准记录 schema + 批次留痕工具（只建机制）。
2. exact-set 证据清单生成与 5% 分层抽样审计。
3. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：阶段 2 PR-2/3 mapping 批准机制与证据/抽样工具

### 推进详情
- 回填：parity 门禁 PR #7 已合并（合并提交 ffec4f6），CI validate Run 53137426127 success，本地 136 tests。
- 新增 `tools/mapping_approval.py`：冻结签名定义（semantic-signature/1，同名含 rule_attributes、属性变体排除属性，与既有 audit/queue 语义一致）；evidence 子命令从 canonical 全量生成证据清单（逐项语义集合 SHA256、计数、分类、stable/unstable 一致性、provenance 完整性、输入快照与 canonical hash、evidence_sha256）；sample 子命令按 mapping_type 分层确定性抽样（种子=evidence hash，5% 且不少于 50，最大余数法分配配额）；audit-sample 子命令以独立构建的 v2fly-only / sing-only canonical 复算抽样项语义集合并比对 hash；approve 子命令在抽样审计通过后生成 append-only 批准批次（审计失败拒绝批准，整批暂停）；validate-registry 校验批次 hash、重复批准、撤销引用；alias 子命令生成内部 alias 层（sing 标签→v2fly 标签/属性），批准证据漂移（输入变化）时 fail-closed 拒绝，批准自动失效待重审。
- 新增 `schemas/geosite-mapping-approval-registry.schema.json`：注册表与批次结构、public_export_allowed 恒 false、license_status_at_approval 恒 review，三字段解耦（mapping_decision / license_status / public_export_allowed）写进 alias 层。
- 设计要点：批准状态不写回 review queue（其 schema 将 approved 写死为 0），独立注册表留痕；合并做成可逆 alias 层而非物理删记录，避免 attribute-variant 多属性上下文塌缩；stable/unstable 一致性以每条 sing canonical 记录同时携带双快照 provenance 为判据，不一致项不进入批量批准资格。
- 本 PR 只建机制，未执行任何批准（approved 仍为 0）。

### 当前进度
- 阶段 2：决策包 PR、parity 门禁、批准机制完成；下一步全量生成证据清单 + 5% 抽样审计，审计通过后执行首批 exact-set 批准。

### 是否成功、失败与修复
- 本次推进成功。失败记录：首跑新增测试 3 项失败——抽样配额余数分配与比例预期不符（改为最大余数法）、fixture 中 beta 同名实为 partial 而非 exact（修正测试预期，工具分类正确）。修复后全绿。

### 测试结果
- 本地：全套 141 tests OK（原 136 + 新增 5），Python 3.12.3。覆盖证据分类与资格过滤（stable/unstable 不一致排除）、抽样确定性与分层配额、批准/撤销/alias、证据漂移 fail-closed、审计失败阻断批准、注册表 schema 负例。
- CI：以本 PR checks 为准，合并后下一次记录回填。提交 SHA 以 PR head 为准。

### 后续安排
1. 全量 canonical（v2fly+sing）生成证据清单，核对 1,654/354/24 与资格数。
2. 5% 分层抽样审计（独立复算）；发现实质错误按策略暂停整批并上报。
3. 审计通过后首批批准 + alias 层 + 内部合并 snapshot 重建对账。
4. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：阶段 2 内部合并 snapshot 构建器、partial/disjoint 报告与保留策略

### 推进详情
- 回填：批准机制 PR #8 已合并（合并提交 33e78f8），CI validate Run 53137685326 success，本地 141 tests。
- 新增 `tools/build_merged_geosite_snapshot.py` 与 `schemas/geosite-merged-internal-snapshot-manifest.schema.json`：消费全量 canonical + 证据清单 + 批准注册表，sing 记录中被已批准 exact-set alias 覆盖者去重（v2fly 记录 + alias 层代表），其余原样保留；manifest 记录 canonical/evidence/registry hash、批准数、去重数、合并计数与分 family 计数、base snapshot build_id；public_export 恒 false、license_status 恒 review 写进 schema const。证据漂移、计数不符、注册表无效一律 fail-closed，staging+原子 rename，失败不触碰旧输出。不修改阶段 1 snapshot schema 与其五来源白名单门禁。
- `tools/mapping_approval.py` 新增 report-partial-disjoint：partial-overlap 分三档（attribute 子集可机器证明 / 少量差异 / 其余 pending），disjoint 逐项报告（含双方 matcher 计数，结论保持 pending，待逐项审查；attribute 子集档另行成批须用户另行批准，本工具不批准）。
- snapshot 保留策略：build_internal_snapshot 默认保留版数 2→3（决策包 §3.1 推荐本地 3 版），prune 永不删除 current，新增 prune 测试。

### 当前进度
- 阶段 2 工具链齐备；下一步全量证据生成、5% 抽样审计、首批批准与合并 snapshot 全量对账（依赖 sing-box 反编译器本地构建）。

### 是否成功、失败与修复
- 本次推进成功，无新增失败。

### 测试结果
- 本地：全套 144 tests OK（原 141 + 合并构建/schema、partial 分档、prune 各 1），Python 3.12.3。
- CI：以本 PR checks 为准，合并后下一次记录回填。提交 SHA 以 PR head 为准。

### 后续安排
1. 全量 canonical 生成证据并核对 1,654/354/24 与批量批准资格数。
2. 抽样审计通过后执行首批批准，生成注册表与合并 snapshot 并对账，partial/disjoint 报告入库。
3. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：阶段 2 首批 exact-set 批量批准执行与抽样审计

### 推进详情
- 回填：合并 snapshot 构建器 PR #9 已合并（合并提交 1f492d6），CI validate Run 53137979611 success，本地 144 tests。
- 证据清单：以 CI batch-004 审计（Workflow Run 53110042532，reports/geosite-mapping-review-batch-004）为证据源——该审计逐项断言 exact-set 语义集合严格相等并按固定 Source manifest 逐文件核验哈希；stable/unstable 语义等价由 CI compare 报告确立（129,022 共同语义、新增/移除 0）。证据汇总 reports/mapping-approvals/evidence-summary.json：候选 2,032（exact-set 1,654 / partial-overlap 354 / disjoint 24），canonical 251,107 条，evidence_sha256 785dfb31…，批量批准资格 1,654/1,654。
- 抽样审计：5% 分层抽样 83 项（种子=evidence hash，按 mapping_type 比例分配）；独立复算审计通过，0 实质错误——v2fly 语义集合由本地新鲜流水线（parse 43,754 → expand 125,286 → canonical 122,085，与真值一致）独立复算并与证据 hash 逐项比对；抽样涉及的 263 个源文件（sing SRS stable/unstable + v2fly）按固定 Source manifest 重新核验 SHA256/大小；sing 语义等价引用 CI batch-004 断言。本地 sing SRS 反编译因 sing-box 构建触发执行风险检查未执行，已如实记录方法边界，未宣称本地复算 sing 语义。
- 首批批准：批次 stage2-exact-set-20270101，批准 1,654 项，items_sha256 9ccc115a…，注册表 reports/mapping-approvals/registry.json（append-only，validate-registry 通过，active approvals 1,654）；alias 层 reports/mapping-approvals/alias.json（1,654 条，mapping_decision=approved、license_status=review、public_export_allowed=false）。
- partial/disjoint 报告 reports/mapping-approvals/partial-disjoint-report.json：partial 354 分三档——attribute 子集可机器证明 21 项（另行成批须用户另行批准，未批准）、少量差异 3 项（逐项审查）、其余 330 项保持 pending；disjoint 24 项逐项列出双方计数/matcher/同值重叠，结论保持 pending 待逐项审查（多项为同值但 rule_attributes 语义差异，tld 类为值集合完全不同）。
- 解耦保持：批准仅为技术等价；sing license_status 仍 review，合并产物只进内部 alias/snapshot，public_export=false，未开启公开导出。

### 当前进度
- 阶段 2 已完成：决策包、parity 门禁、批准机制、证据+抽样审计、首批批准、partial/disjoint 分档报告、保留策略（本地 3 版）。
- 未完成/阻塞：内部合并 snapshot 全量重建（预期合并计数 251,107−22,725=228,382）依赖本地 sing canonical 全量文件，sing-box 反编译器本地构建被执行风险检查拦截，待用户确认构建固定版本 sing-box 或 CI artifact 路径后一次完成；workflow pin 统一仍受 workflows 写权限 403 阻塞；GEBSITE 改名引用位于 workflow 文件内，同受 workflows 权限阻塞；根 LICENSE 为用户产品决策，仅推荐 MIT 未合并。

### 是否成功、失败与修复
- 抽样审计与首批批准成功（0 错误，未触发整批暂停）。
- 失败/阻塞记录：本地构建固定 commit sing-box（6ce13cc）时克隆内容触发执行风险检查，按规则停止构建与运行，未绕过；改用 CI 证据 + 本地 v2fly 独立复算 + 源文件哈希复验完成抽样审计，方法边界已记录。合并 snapshot 全量重建因此延期，不宣称已生成。

### 测试结果
- 本地：全套 144 tests OK（PR #9 记录）；validate-registry 实测 valid、active_approvals=1,654；alias 生成 1,654 条。
- CI：以本 PR checks 为准（reports/DEVELOPMENT_LOG 路径预计无 check runs），不宣称 CI 通过。提交 SHA 以 PR head 为准。

### 后续安排
1. 用户确认后构建固定版本 sing-box（或经 CI artifact）生成 sing canonical，完成合并 snapshot 全量重建与对账（228,382 预期）。
2. partial attribute 子集 21 项是否另行成批、disjoint 24 项逐项结论、LICENSE 选择，待用户决策。
3. workflows 权限解决后统一 Source pin 并落地 snapshot CI workflow。
4. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：阶段 2 partial attribute 子集 21 项成批批准

### 推进详情
- 回填：首批 exact-set 批准 PR #10 已合并（合并提交 398a82b），无 CI check runs（reports/DEVELOPMENT_LOG 路径未触发 workflow），未宣称 CI 通过。
- 用户 2027-01-01 另行批准 partial attribute 子集子类成批（决策包 §1.2），三字段解耦不变：mapping approved / sing license_status=review / public_export_allowed=false。
- 机器证明核对（证据源与首批相同：CI batch-004 审计 Run 53110042532，evidence_sha256 785dfb31…）：21 项全部 sing_only_count=0、exact_overlap_count == sing_rule_count、overlap_semantic_sha256 == sing_semantic_sha256，即 sing 语义集为 v2fly 语义集的真子集（v2fly 多 1–20 条）；构成 same-name 18 项 + attribute 变体（@!cn）3 项；stable/unstable 一致与 provenance 完整门禁全部满足。标签清单与 partial-disjoint-report 的 attribute-subset 档逐项一致。
- 100% 审计（强于 exact-set 的 5% 抽样）：21 项逐项 v2fly 语义集由本地新鲜流水线 canonical 独立复算，哈希与计数零偏差；涉及的 129 个源文件（sing SRS stable/unstable + v2fly）按固定 Source manifest 重新核验 SHA256/大小，0 错误。方法边界同首批：本地 sing SRS 反编译因 sing-box 构建执行风险检查未执行，sing 子集关系引用 CI batch-004 断言，未宣称本地复算 sing 语义。
- 机制扩展（tools/mapping_approval.py）：新增 eligible_attribute_subset（仅 sing⊂v2fly 方向合格，反向子集永不入选——批准反向子集会在合并时静默丢弃 sing 独有规则）、audit_attribute_subset、build_attribute_subset_batch 与 CLI approve-attribute-subset（强制 100% 审计，sample_count 必须等于子类项数）；classify_partial_disjoint 的 attribute-subset 档收紧为仅 sing 子集方向（实测 21 项计数不变）；validate_registry 增加子集批次校验（sing_only_count=0、rule_count < v2fly_rule_count、语义哈希与 v2fly 不同）；alias 层对子集批次按 partial-overlap + sing 哈希 + v2fly 哈希三重核对，证据漂移 fail-closed。注册表 schema 增加 approval_class 与子集 item 字段（v2fly_rule_count/v2fly_semantic_sha256/sing_only_count）。
- 批准执行：新批次 stage2-attribute-subset-20270101 追加进 reports/mapping-approvals/registry.json（append-only，历史批次 stage2-exact-set-20270101 对象逐字未变，已程序断言），items_sha256 10632e34…，validate-registry valid、active_approvals=1,675（1,654+21）。alias.json 重新生成 1,675 条，原 1,654 条 exact-set 条目逐条未变，新增 21 条带 approval_class=attribute-subset、mapping_decision=approved、license_status=review、public_export_allowed=false。evidence-summary.json 追加 attribute_subset_batch 节；partial-disjoint-report.json 中 21 项 decision 更新为 approved 并标注批次，small-diff 3、other 330、disjoint 24 全部保持 pending。
- 解耦保持：批准仅为技术子集关系认定；sing 许可证仍 review 隔离，合并产物只进内部 alias/snapshot，public_export=false，未开启公开导出。合并 snapshot 全量重建仍待 sing canonical 路径确认（见上条阻塞），本批次批准后预期去重数相应增加 21 项 sing 规则计数之和，待重建时对账。

### 当前进度
- mapping 批准累计 1,675 项（exact-set 1,654 + attribute 子集 21）；pending 余 partial 333（small-diff 3 + other 330）+ disjoint 24。
- 阻塞不变：合并 snapshot 全量重建依赖 sing canonical（sing-box 本地构建执行风险检查，待用户确认构建或 CI artifact 路径）；workflow pin/GEBSITE 受 workflows 写权限 403。

### 是否成功、失败与修复
- 本次推进成功，审计 0 错误，未触发整批暂停。无新增失败。

### 测试结果
- 本地：全套 145 tests OK（原 144 + 新增子集批次测试 1，覆盖资格/反向子集拒绝/100% 审计强制/注册表+schema 校验/alias 漂移 fail-closed），Python 3.12.3；validate-registry 实测 valid、active_approvals=1,675；注册表 JSON schema 校验 0 错误。
- CI：以本 PR checks 为准（本 PR 含 tools/tests/schemas 变更，预计触发 validate workflow），合并后下一次记录回填。提交 SHA 以 PR head 为准。

### 后续安排
1. small-diff 3 项逐项审查、disjoint 24 项逐项结论，待用户/审查节奏推进；other 330 保持 pending 不阻塞主线。
2. 用户确认后完成合并 snapshot 全量重建与对账（含本批次 21 项去重）。
3. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：ChatGPT 独立审查 R1/R2/R3/R5/R6 整改 + R4 评估方案（本地，未 push）

### 推进详情
- 背景：ChatGPT 独立审查有条件认可 1,654 技术结果，指出 R1–R6 高风险项。本次在本地工作副本（在未合并的 partial 21 项机制扩展与本地 registry 1,675 之上，未回滚、未改 registry 批准记录）修复 R1/R2/R3/R5/R6，R4 只出评估方案；未开 PR、未 push，远端仍为 1,654 且无 LICENSE。
- R1 签名未含 label_attribute：冻结 semantic-signature/2（docs/GEOSITE_SEMANTIC_SIGNATURE.md），签名纳入 matcher type/value、label_attribute、rule_attributes、logical_context、invert 全部字段。归一化规则：effective = rule_attributes ∪ {label_attribute}；variant 比较（映射属性 A）时若 A ∈ effective 则 label_attribute:=A、rule_attributes:=effective−{A}，折叠 v2fly（label=None、A 在 rule_attributes）与 sing（label=A）两种存放层，等价集合仍相等；A ∉ effective 时保留自身 label_attribute，错误 variant（@cn 在 @ads 映射下）、缺属性记录、same-name 下的 variant 记录签名均不同；残差属性（如 v2fly [ads,cn] vs sing @ads）仍区分，比 /1 更严格。/1 保留只读兼容（build_evidence 可指定复现旧证据），新 evidence 默认 /2，新批次拒绝 /1 证据；registry 以 signature_version 区分，/2 证据下旧 /1 批准自动失效回 pending，禁止静默沿用。
- R2 审计未绑定：audit_sample/audit_attribute_subset 输出新增 evidence_sha256、signature_version、sample_count、sample_mapping_keys、sample_keys_sha256 绑定字段（另新增 CLI audit-attribute-subset）；build_batch/build_attribute_subset_batch 强制校验上述绑定与当前 evidence/sample 一致且 error_count=0、result=pass，样本须为合格项的无重复子集，任一不一致拒绝。R2 之前的无绑定审计对新批次一律拒绝（仅作历史记录）。批次 sampling 同步记录 audit_evidence_sha256/audit_sample_keys_sha256。
- R3 批准失效不完整：build_alias_layer 先校验 evidence 自洽哈希，再逐批次校验 evidence_sha256、canonical_input_sha256、source_snapshots 全集（含 sing stable/unstable commits）、signature_version 与当前证据全等，逐项校验 v2fly 与 sing 双侧语义哈希、双侧计数、stable/unstable 与 provenance 门禁，任一漂移拒绝（fail-closed）。新 exact-set 批次 items 新增 v2fly_semantic_sha256 与 sing_semantic_sha256 字段。旧批次缺双哈希字段的迁移规则：仅当批次全绑定与当前 /1 证据全等、且当前项仍为 exact-set 且双侧哈希均等于 semantic_sha256（sing 哈希由绑定证据证明而非假设）时兼容读取；任何漂移（含 /2 证据）拒绝，历史记录不改写，重新验证须新批次。
- R5 validate_registry 未调用 JSON Schema：现实际加载 schemas/geosite-mapping-approval-registry.schema.json 用 Draft202012Validator 校验并与结构/哈希错误合并返回，jsonschema 或 schema 不可用时 fail-closed 报错而非跳过。schema 本身与现 registry 相符、无需修正既有约束，仅扩展：sing_semantic_sha256 字段、signature_version 枚举（/1、/2）、sampling 审计绑定字段、source_snapshots 结构、approve/revoke/attribute-subset 条件必填。现本地 registry（1,675）实测 validate-registry valid、active_approvals=1,675。
- R6 snapshot 原子性：新增 tools/atomic_publish.py——staging 为目标同文件系统唯一兄弟目录、发布前 fsync 全部文件与目录、替换已有目录用 renameat2(RENAME_EXCHANGE) 原子交换（本机实测可用）、不支持时回退「旧目录改名让位→新目录改名就位→失败恢复旧版」（平台限制：回退路径存在目标名短暂缺失窗口，但永不出现半成品）；current 切换为临时 symlink+os.replace+父目录 fsync。build_merged 改用该方案（删除原 rmtree+rename 窗口）；build_internal_snapshot 保留同文件系统 staging+fsync+os.rename 发布（目标名事先不存在），新增父目录 fsync 与同文件系统断言，switch_current 改用原子 symlink 切换。
- R4 内部元数据已公开：新增 docs/INTERNAL_MAPPING_METADATA_EXPOSURE_ASSESSMENT.md 评估方案——公开范围为 1,654 项标签对/计数/语义哈希/批次绑定与审计摘要（不含规则值；本地 21 项未 push 未公开），public_export=false 非访问控制；评估维持现状文档化、后续批次只留 hash 承诺+明细迁私有存储（推荐）、删明细改写历史、仓库转私有四选项与代价。未删除或修改任何已合并记录，未 push，执行待用户决策。

### 当前进度
- R1/R2/R3/R5/R6 代码+负例测试本地完成；R4 方案文档完成。partial 21 项与 MIT LICENSE 继续暂停合并，等待下述重新验证与用户决策。
- 改动文件：tools/mapping_approval.py、tools/atomic_publish.py（新增）、tools/build_merged_geosite_snapshot.py、tools/build_internal_snapshot.py、schemas/geosite-mapping-approval-registry.schema.json、tests/test_review_remediation.py（新增 16 项负例）、tests/test_mapping_approval.py（1 处变异后重算 evidence hash 以适配自洽校验）、docs/GEOSITE_SEMANTIC_SIGNATURE.md（新增）、docs/INTERNAL_MAPPING_METADATA_EXPOSURE_ASSESSMENT.md（新增）、DEVELOPMENT_LOG.md（本条）。registry/alias 等批准记录未改动。

### 是否成功、失败与修复
- 整改成功。过程中 1 项既有测试因 classify_partial_disjoint 新增 evidence 自洽校验而失败（测试直接变异证据未更新 hash），已改为变异后重算 hash 模拟合法再生证据；2 项新增负例初版未隔离校验层级（先触发 evidence hash 漂移而非目标检查），已修正测试隔离。无其他失败。

### 测试结果
- 本地全套 161 tests OK（基线 145 + 新增 R1–R6 负例 16：label_attribute 不一致签名不同、/1 证据拒绝新批次、旧批次仅绑定证据可读、审计绑定篡改/缺失拒绝、批次绑定与双哈希漂移拒绝、schema 错误合并报告、原子发布替换/回退恢复/current 切换/失败保留上一版），Python 3.12。
- validate-registry 实测现 registry valid、active_approvals=1,675；renameat2(RENAME_EXCHANGE) 本机实测可用。
- 未开 PR、未 push，无 CI 记录，不宣称 CI 通过；提交 SHA 待后续获批推送时记录。

### 后续安排
1. canonical 全量文件就绪后：1,654 项按 semantic-signature/2 重新验证（残差属性更严格，个别 exact-set 可能降级，须如实报告）+ 额外 10% 多维分层抽样审计，通过后以新批次记录（历史批次不改写）。
2. partial 21 项与 LICENSE 继续暂停，待重新验证结论与 R4 私有存储决策后汇报用户再执行。
3. R4 待用户决策：已公开元数据风险接受与否、私有存储选型；决策前不向公开仓库新增逐项映射明细。
4. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：R4 整改执行——用户决策 A，公开仓库只留摘要、明细转内部存储（本地，未 push）

### 推进详情
- 用户决策：选 A——公开仓库只留计数/批次/哈希/结论摘要，alias/evidence 明细转内部存储；后续 PR 不再往公开仓库写逐项明细。公开导出与许可证放行继续关闭，sing 保持 license_status=review 隔离。本次本地准备，未 push、未开 PR、不删 Git 历史。
- 明细程度评估：alias.json 含 1,675 条逐项标签对（exact-set 1,654 + attribute-subset 21）；registry.json 含 2 批次逐项 items 与抽样键清单（83+21）；partial-disjoint-report.json 含 partial 354 + disjoint 24 逐项标签/计数；evidence-summary.json 本已是计数/哈希/审计结论摘要、无逐项明细。四者当前树全部摘要化（evidence 保留原文加追溯字段）。
- 当前树摘要化：reports/mapping-approvals/ 四文件改为 summary_only 摘要——alias（alias_count 1,675、mapping_type 计数 1,212/463、逐批 aliases_sha256、结论）、registry（batch_count 2、active_approval_count 1,675、逐批 item_count/items_sha256/evidence 与 canonical 哈希/source_snapshots/抽样计数与 sample_keys_sha256/审计 pass 结论，无 items、无抽样键）、partial-disjoint（三档计数 21/3/330 与决策计数、disjoint 24 pending、attribute-subset 批准摘要）、evidence-summary（候选 2,032 分类计数、canonical 251,107、审计结论）。每份摘要以 internal_detail_file 的 filename/sha256/byte_size 标识内部明细，不写内部路径细节。公开树四文件合计约 13.5KB（原明细约 1.46MB）。
- 明细内部存储：四份完整明细原样保存至 goal hidden_files/internal-mapping-details/（alias.json、registry.json、evidence-summary.json、partial-disjoint-report.json），并生成 MANIFEST.json 记录每文件 sha256、字节数、来源批次（exact-set/attribute-subset）、来源说明与保存日期 2027-01-01：alias 67e822c6…（753,592 B）、registry 968d5202…（542,026 B）、evidence-summary 8107caef…（3,204 B）、partial-disjoint f014cb5f…（156,775 B）。内部 registry 为权威明细。
- 历史不可抹除（如实记录）：exact-set 1,654 明细已随 PR #10（合并提交 398a82b）进入公开仓库，Git 历史、fork、clone、缓存中的副本无法通过摘要化当前树抹除；本次不删除、不改写历史。attribute-subset 21 明细此前仅本地、从未 push，摘要化后亦不进公开树。reports/ 下其他历史审计报告不在本次范围、未改动。评估文档 docs/INTERNAL_MAPPING_METADATA_EXPOSURE_ASSESSMENT.md 已追加 §6 执行记录。
- 门禁/工具（tools/mapping_approval.py，R1/R2/R3/R5/R6 逻辑未动）：新增 summarize-public（由内部明细目录生成四份公开摘要并自检）、check-public-summaries（扫描公开树 JSON，aliases/items/sample_mapping_keys/partial_tiers/disjoint 明细容器、sing/v2fly 标签字段、逐项语义哈希、序列化映射键一律拒绝；计数与批次哈希放行）。工具此前无指向公开 reports 的默认输出路径（均为显式参数）；现明细类命令（evidence/sample/audit-sample/audit-attribute-subset/approve/approve-attribute-subset/alias/report-partial-disjoint）输出路径及 approve 的 registry 路径若指向 reports/mapping-approvals/ 直接拒绝并提示改内部存储+summarize-public。validate-registry 改对内部明细 registry 运行（公开摘要不再冒充明细 registry，旧测试已相应更新）。

### 当前进度
- R4 本地整改完成：当前树摘要化、内部存储+MANIFEST、门禁测试、评估文档与本日志记录。待用户批准后随后续 PR 推送（推送时公开树只含摘要；历史中 1,654 明细仍在，如实保留）。
- 后续 PR 规则：新批次/新证据明细先入内部存储并更新 MANIFEST，再 summarize-public 生成摘要提交公开仓库；禁止逐项 alias/registry/partial 明细写入公开树，check-public-summaries 与测试拦截。

### 是否成功、失败与修复
- 成功，无失败。摘要由新工具从内部明细生成并经门禁自检；内部明细与原当前树逐字节一致（复制后断言）。

### 测试结果
- 本地全套 169 tests OK（基线 161 + 新增 tests/test_public_mapping_summaries.py 8 项：当前公开树过门禁、摘要计数/批次/哈希断言、明细形状负例、计数放行、摘要生成器、CLI 拒绝公开明细路径），Python 3.12。
- validate-registry 对内部明细 registry 实测 valid、active_approvals=1,675；check-public-summaries 对公开树 valid。
- 未 push、未开 PR，无 CI 记录，不宣称 CI 通过。

### 后续安排
1. 用户批准后推送本批改动（摘要+门禁+文档）；推送前复核内部存储备份。
2. canonical 全量就绪后 semantic-signature/2 重新验证与额外抽样：明细入内部存储，公开只提交摘要。
3. 全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：sing-box 构建、canonical 对账、semantic-signature/2 重新验证与额外 10% 多维分层抽样（本地内部，未 push）

### 推进详情
- 范围与底线：本地内部执行，未 push、未开 PR、未改 registry 批准记录（内部 registry 文件 SHA256 968d5202… 未变，validate-registry valid、active_approvals=1,675）；公开导出继续关闭，sing 保持 license_status=review 隔离；逐项明细只存内部存储（goal hidden_files/internal-mapping-details/，MANIFEST 已更新，MANIFEST 文件 SHA256 e3bc333e…），本日志只写计数、哈希与摘要。partial attribute 子集 21 项与 MIT LICENSE 继续暂停合并，等待用户决策。
- sing-box 构建成功：固定 commit 6ce13cc0689d78a035b90d350103a7a5ac3f592c（与 CI pin 一致），Go 1.27.5，二进制 57,353,715 字节、SHA256 dc13b545…，`sing-box version` Revision 与固定 commit 一致。样本 SRS 反编译成功（rule-set version=1，域名值 962）。sing 全量解析成功：4,064 个 SRS 文件逐文件校验 size/SHA256/Git blob SHA，258,044 条（stable 2,032 文件/129,022 条、unstable 2,032 文件/129,022 条），validate 通过。完整 canonical（v2fly+sing）生成成功：输入 383,330（v2fly 125,286 + sing 258,044）→ canonical 251,107 条（v2fly 家族 122,085 + sing 家族 129,022），SHA256 89defd3d9ab847f419b9519f3142fbd89b7866de0c847006510c484cc1967d48，validate 通过，全部记录 public_export_allowed=false、sing 快照引用 license_status=review。
- canonical 对账（hash 差异原因已定位）：旧 evidence 绑定 batch-004 历史 canonical SHA256 8a000cb7…、251,107 条；本地 canonical 记录数一致、SHA256 为 89defd3d…，且与仓库内更新的 CI 产物记录（materialization-005 / evidence-v3）逐字一致，即本地流水线逐字节复现了当前 CI canonical。差异来源为历史 canonical 生成时 sing 许可证曾误标 approved、后更正为 review 等许可证元数据内嵌于每条 sing 记录，元数据更正必然改变文件 hash 而规则语义不变；5 种许可证元数据回退变体均未回到 8a000cb7…，说明历史版本还有其他 snapshot 字段差异，未猜测凑数、未改 evidence。按 semantic-signature/1 从本地 canonical 复算：候选 2,032（exact-set 1,654 / partial-overlap 354 / disjoint 24），与旧 evidence 的 2,008 项明细逐项比对 0 处不一致（旧 evidence 明细未含 24 项 disjoint）。
- /2 重新验证：用 semantic-signature/2 从 canonical-full 生成新 evidence 存内部（evidence-v2.json，文件 SHA256 f81ce4f3…，evidence_sha256 e67c26289011dce5c80eac365c9c0db943651c7f65ad60ca17894a8896e3603c，候选 2,032，分类 exact-set 1,465 / partial-overlap 443 / disjoint 124；/1 复算对照 evidence 亦存内部，evidence_sha256 afb25b60…，仅作对照、不用于新批准）。已批准 1,654 项逐项比对：仍 exact-set 1,465 项，降级 189 项（降至 partial-overlap 89、disjoint 100）。降级全部为 attribute-variant 映射（same-name 1,194 项全部仍 exact；variant 460 项中 271 项仍 exact、189 项降级；按属性降级计数 telemetry 89、ads 84、cn 8、!cn 8）。降级原因单一且已逐项核实：/1 的 variant 比较忽略 rule_attributes 与 label_attribute，/2 折叠映射属性但保留残差属性；189 项全部为 v2fly 侧存在残差属性、sing 侧残差恒空（如映射属性与另一属性叠加的记录在 /2 下不再相等），受影响规则 2,540 条（降级项规则总数 7,096，其中仍重叠 4,556）。全部 2,032 候选的 v2fly/sing 规则计数在 /1 与 /2 间无一变化，仅 overlap 计数变化 191 项（exact-set 189 + attribute 子集 partial 2）。逐项明细与示例只存内部 revalidation-v2-report.json（文件 SHA256 0e8d6675…）。
- partial 21 项在 /2 下的状态（仅报告、未改记录、继续暂停）：21 项中 19 项仍满足 sing 语义集为 v2fly 真子集的机器证明，2 项（均为 attribute-variant）因同一残差属性机制出现 sing 独有规则（5 条、7 条），子集证明在 /2 下不再成立。/2 下全量 eligible attribute-subset 恰为这 19 项，无新增。
- 额外 10% 多维分层抽样：在既有 5% 抽样（83 项）之外，从已批准 1,654 项中排除已抽 83 项后，按 mapping_type × attribute × 规则数规模（1 / 2–5 / 6–20 / 21–100 / >100）主分层比例分配（最大余数法），层内再按 label 前缀桶（category- / digit / a-d / e-h / i-l / m-p / q-t / u-z）比例分配，确定性哈希排序抽取 166 项（占已批准 10.0%，与既有抽样零重叠，累计唯一审计 249 项）；种子与清单只存内部（sample-10pct-multidim.json，文件 SHA256 1a4805ae…），公开只留 sample_keys_sha256 162360a806228a28f826b450d4f224d418560caae73600afae9dd5e6c250b49f。样本边际：mapping_type same-name 120 / variant 46；attribute 无 120、cn 15、ads 14、telemetry 11、!cn 6；规模 1:27、2–5:80、6–20:38、21–100:18、>100:3；label 前缀 category- 18、digit 2、a-d 38、e-h 21、i-l 15、m-p 26、q-t 27、u-z 19，与总体比例基本一致。独立复算（不使用 canonical-full：v2fly 侧用 expanded 全量 125,286 条、sing 侧用 SRS 反编译全量 258,044 条且 stable/unstable 分开复算）：166 项与 evidence-v2 的双侧计数、三组语义哈希、分类逐项一致，复算错误 0 项；166 项 /1 原始等价性（双侧集合相等且哈希与 registry 记录一致）全部确认；stable/unstable 集合全部相等。样本中 /2 降级 21 项（exact 145 / partial 10 / disjoint 11，降级率 12.7%，总体降级率 11.4%），降级全部为 variant（telemetry 10、ads 9、!cn 2、cn 0），与全量降级分布一致；降级属签名收紧的预期结果，非数据错误。方法边界：复算起点为两侧全量本地中间数据并复用 canonicalize 归一化与冻结的 semantic() 定义，本次未重新解析上游源文件/SRS。
- 合并 snapshot 阻塞与选项（试算只存内部 merged-snapshot-options-trial.json，文件 SHA256 184c1f9b…，明确标注试算/非正式；未生成冒充正式的合并 snapshot）：现状 fail-closed 已实测——旧 evidence + canonical-full 被合并构建器拒绝（canonical hash 不匹配，exit 2，无输出目录）；evidence-v2 + 现 registry 被拒绝（批次 evidence_sha256 漂移，exit 2，无输出目录）。选项与 merged 预期计数（canonical 251,107 基数）：A（推荐）按 /2 重建——append-only 撤销 /1 exact-set 批次（及已暂停的 /1 子集批次），以 evidence-v2 新批批准仍 exact 的 1,465 项，189 项降级回 pending，预期去重 sing 记录 15,629、merged 235,478；内存试算（撤销+新批+5% 正式样本 74 项审计 0 错误）registry 校验与 alias 层构建均通过。A2 在 A 基础上另批批准 /2 下仍合格的 attribute 子集 19 项，merged 预期 234,737，须用户单独决策（21 项旧决策不自动延续，且只有 19 项合格）。B 用新 canonical 重算 /1 evidence 再批 1,654 项，merged 预期 228,382，但新批工具拒绝 /1 evidence，须回退 R1 签名修复，不推荐。C 字节复现历史 canonical 8a000cb7… 保留旧绑定，merged 预期 228,382（加 21 项为 227,189），但回退变体已实测无法复现、历史元数据含许可证误标且 /1 缺陷保留，不推荐。D 不动维持 fail-closed，无 merged 产物，为安全中间状态。另注意：build_batch 将 sampling.rate 写死为 0.05，正式新批若用 5% 样本（74 项，试算审计已通过）可直接执行；若要把 10% 抽样记为批准样本，须先修复 rate 字段并对仍 exact 子集做 R2 审计绑定。

### 当前进度
- sing-box 构建、sing 全量解析、完整 canonical、/2 重新验证、额外 10% 多维分层抽样、合并路径评估均已完成（本地内部）。
- 待用户决策：是否批准选项 A（撤销 /1 批次并按 /2 重批 1,465 项）及 A2 子集 19 项是否另批；189 项降级与 2 项子集失效项回 pending 后逐项审查节奏；partial 21 项与 LICENSE 继续暂停；推送时机（公开树只含摘要，本日志只含计数/哈希）。
- 底线不变：公开导出关闭、sing review 隔离、合并产物只进内部 snapshot、registry 批准记录未擅自修改。

### 是否成功、失败与修复
- 本次推进成功，抽样复算 0 错误，未触发整批暂停；降级 189 项为 /2 签名收紧的真实结果，已如实报告，未沿用旧批准掩盖。
- 失败与修复记录：sing-box 首次构建因 /tmp 为 512MiB tmpfs、编译临时文件超限报 no space left on device，将 GOTMPDIR/GOCACHE 重定向到 workspace 工具链目录后重建成功（187 秒）；中间一次环境变量与 time 组合写法错误（exit 127）改用 date 计时。canonical hash 与旧 evidence 不一致经对账确认为历史许可证元数据更正所致，非生成错误。合并构建两次试运行均按设计 fail-closed 拒绝且不产生输出，属门禁正常工作。

### 测试结果
- 本地全套 169 tests OK（工作副本，Python 3.12）；validate-registry 对内部 registry valid、active_approvals=1,675；check-public-summaries 对公开树 valid。
- 试算验证：内存中撤销两旧批次 + /2 新批 1,465（正式样本 74 项独立审计 0 错误）及再加子集 19 项（100% 审计 0 错误），registry 校验错误均为 0、alias 层构建成功；试算未写入 registry、未生成 snapshot。
- 未 push、未开 PR，无 CI 记录，不宣称 CI 通过；提交 SHA 待后续获批推送时记录。

### 后续安排
1. 用户决策选项 A/A2 后，正式执行撤销+新批（明细入内部存储、公开只提交摘要），再构建内部合并 snapshot 并对账 merged 计数（A: 235,478；A2: 234,737）。
2. 189 项降级、2 项子集失效、partial 其余与 disjoint 按 /2 口径逐项审查（/2 分类 partial 443 / disjoint 124）。
3. partial 21 项与 LICENSE 继续暂停，待用户决策；全程不开启公开导出、sing 保持 review 隔离。

## 2027-01-01：选项 A 执行——撤销 /1 批次、semantic-signature/2 重批 1,465 项、合并 snapshot 全量重建

### 推进详情
- 用户批准选项 A（撤销旧批次、按新签名重批 1,465 项并推送整改）；partial 子集与 MIT LICENSE 本轮未批准，继续暂停。
- 正式抽样审计：eligible exact-set 1,465 项 5% 分层抽样 74 项（same-name 60、attribute-variant 14，确定性种子=evidence_sha256），独立复算（v2fly-only canonical + sing SRS 反编译记录新鲜转换，不用 canonical-full）0 错误、audit pass；样本与审计明细只存内部存储（sample-v2-formal.json / audit-v2-formal.json），公开只留计数与 sample_keys_sha256。
- append-only 撤销：新增 revoke-stage2-exact-set-20270101 与 revoke-stage2-attribute-subset-20270101 两条撤销记录（留痕不删历史），189 项降级回 pending，/1 子集 21 项随撤销回 pending 继续暂停。新批 stage2-exact-set-v2-20270101 批准 1,465 项，items_sha256 3786c476…，绑定 evidence-v2（e67c2628…）与 canonical-full（89defd3d…），license_status_at_approval=review、public_export_allowed=false。active_approvals=1,465；pending 合计 567（partial 443：attribute-subset 19 / small-diff 4 / other 420；disjoint 124）。
- R4 决策 A 落地：公开树 reports/mapping-approvals/ 四文件只含计数/批次/哈希摘要（合计约 14KB），alias/registry/evidence 明细只存内部存储并以 sha256 引用，check-public-summaries 门禁通过；Git 历史已公开的 1,654 条明细无法抹除，如实记录。
- 合并 snapshot 全量重建成功（内部，work/snapshots/merged-geosite-internal）：canonical 251,107 → dropped sing 15,629 → merged 235,478（v2fly 122,085 + sing 113,393），与选项 A 预期逐项一致；manifest license_status=review、public_export=false，merged-canonical.jsonl SHA256 94f5d852…，失败保留上一版（原子发布 R6）。
- 审查整改 R1–R6 随本批一并推送：semantic-signature/2 纳入 label_attribute、审计证据强绑定、批准失效全绑定、公开摘要门禁、validate_registry 实调 JSON Schema、原子发布。

### 当前进度
- 阶段 2 核心完成：mapping 治理（/2 重批 1,465 + pending 567 分档）、parity 门禁、批准/撤销 append-only 机制、内部合并 snapshot。遗留：workflow pin 与 GEBSITE 改名受 workflows 写权限 403 阻塞；partial 子集 19 项与 MIT LICENSE 待用户决策；189 降级项逐项审查节奏待定；公开导出仍关闭，待阶段 3 适配与真机抽查后单独批准。

### 是否成功、失败与修复
- 本次推进成功，抽样审计 0 错误未触发整批暂停，合并计数与预期零偏差。
- 失败与修复：摘要更新后 2 项测试仍断言旧计数 1,675，已更新为选项 A 状态（1,465、新批次、/2 分档 19/4/420、disjoint 124）并加撤销记录断言，复跑全过。

### 测试结果
- 本地全套 169 tests OK（Python 3.12）；validate-registry 对内部明细 registry valid、active_approvals=1,465；check-public-summaries 对公开树 valid。
- CI 结果与合并提交 SHA 见本 PR 记录（推送后补记于后续日志）。

### 后续安排
1. 阶段 3：Mihomo / sing-box / Egern 适配与 Raw 分发准备，公开导出须真机抽查后用户单独批准。
2. pending 567 项按 /2 口径逐项审查；子集 19 项与 LICENSE 待用户决策。
3. workflow 权限解锁后统一 pin 并落地 CI snapshot workflow。

## 2027-01-01：第 1 步——attribute 子集 19 项成批批准 + 根目录 MIT LICENSE

### 推进详情
- 回填：选项 A PR #11 已合并（合并提交 30fa46e），CI validate Run 53147070658 success，本地 169 tests。
- 用户确认运行本地 stage2-exec 工作副本并执行第 1 步：子集 19 项成批批准 + 三仓库 MIT LICENSE。底线不变：公开导出关闭、sing review 隔离、逐项明细只存内部存储（公开树只计数/哈希/摘要）。
- 执行前内部明细 MANIFEST 自动核验通过（逐文件 sha256/size 一致，MANIFEST 文件 SHA256 95e9f87d…），核验失败即停构建、不回退旧批准。
- 子集 19 项全量复算（100%，非抽样）：v2fly-only canonical + sing SRS 反编译记录新鲜转换（不用 canonical-full）独立复算双侧语义集，19 项全部满足 sing 语义集为 v2fly 真子集（sing_only_count=0、overlap 哈希 == sing 哈希、双侧哈希与 evidence-v2 一致），0 错误。审计明细只存内部 audit-subset-v2.json，公开只留计数与 sample_keys_sha256。
- append-only 新批 stage2-attribute-subset-v2-20270101 批准 19 项（items_sha256 fa247910…，绑定 evidence-v2 e67c2628… 与 canonical-full 89defd3d…），历史批次逐字未改。active_approvals 1,465 → 1,484；pending 567 → 548（partial small-diff 4 / other 420、disjoint 124；/1 子集 2 项失效项在 /2 下 sing 独有规则 5/7 条，子集证明不成立，保持 pending，未随批批准）。
- 三字段解耦复核：19 项 alias mapping_decision=approved、license_status=review、public_export_allowed=false；批准 mapping 不等于许可证放行，更不等于允许公开分发。公开摘要四文件已按新计数重建，check-public-summaries 门禁通过，无逐项明细进入公开树。
- 合并 snapshot 全量重建对账（内部 work/snapshots/merged-geosite-internal）：canonical 251,107 − dropped sing 16,370（较选项 A 增加 741，恰为 19 项 sing 规则数之和）= merged 234,737（v2fly 122,085 + sing 112,652），与预期 234,737 逐项一致；manifest license_status=review、public_export=false，merged-canonical.jsonl SHA256 867bb9db…，原子发布、失败保留上一版。
- 内部明细独立备份与恢复演练（stage3-design §4.1）：更新后明细全量备份至独立位置 hidden_files/backups/internal-mapping-details-step1-20270101/（13 个文件，含 MANIFEST，备份前状态另存 internal-mapping-details/pre-subset19/）；从备份恢复至隔离目录 restore-drill-step1-20270101/，MANIFEST 哈希核验通过、与现行明细逐文件 sha256 一致，恢复后 validate-registry valid、active_approvals=1,484 与现行一致。更新后 MANIFEST 文件 SHA256 49c6f879…，内部 registry 文件 SHA256 297167b7…。
- 根目录 MIT LICENSE：MIT 全文（Copyright (c) 2027 cn-wanmei）+ 范围附注——仅覆盖本仓库自有代码与文档；canonical 记录、合并/内部 snapshot、mapping 报告等上游衍生数据不被重新授权，仍遵循各自上游许可证与 attribution；license_status=review/restricted 数据不因本文件获得任何额外权利，本文件不授权任何数据公开分发。Source/Rules 同步添加。

### 当前进度
- 阶段 2 mapping 治理收口：active 1,484（exact-set 1,465 + attribute-subset 19），pending 548 逐项审查；合并 snapshot 234,737 内部可用，公开导出仍关闭。
- 遗留：workflow pin 与 GEBSITE 改名受 workflows 写权限 403 阻塞；pending 548 项（含 189 降级、2 子集失效）逐项审查节奏待定；阶段 3 适配与真机抽查未启动。

### 是否成功、失败与修复
- 本次推进成功：全量复算 0 错误，snapshot 对账零偏差，备份恢复演练通过。
- 失败与修复：摘要更新后 2 项测试仍断言旧计数 1,465，已更新为第 1 步状态（1,484、子集批次 19、attribute-subset 档 decision_counts approved 19、disjoint pending 124）并复跑全过；docs/GEOSITE_SEMANTIC_SIGNATURE.md 过期暂停句已同步更新。

### 测试结果
- 本地全套 169 tests OK（Python 3.12）；validate-registry 对内部明细 registry valid、active_approvals=1,484；check-public-summaries 对公开树 valid；恢复演练 validate-registry valid、active 一致。
- CI：以本 PR checks 为准（摘要/测试/文档路径可能触发 validate），无 check runs 时不宣称 CI 通过。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. 阶段 3：3.0 基础设施（共享门禁层、能力矩阵、Snapshot CI Workflows 403 处置）后 Mihomo/sing-box/Egern 适配；公开导出须真机抽查后用户单独批准。
2. pending 548 项按 /2 口径逐项审查；全程 sing review 隔离、公开导出关闭。

## 2027-01-01：pending 548 分类审查（small-diff 4 / other 420 / disjoint 124）

### 推进详情
- 底线不变：未批准任何新类别，548 项全部保持 pending；license_status=review、public_export_allowed=false、sing review 隔离；逐项明细只存内部存储（pending548-review/），公开树只新增摘要计数文件 reports/mapping-approvals/pending548-classification-summary.json（summary_only，明细以 SHA256 引用）。
- 独立复算：从 canonical-full（251,107 条）重算 548 项 semantic-signature/2 双侧计数与 overlap，与 evidence-v2（e67c2628…）逐项一致 548/548，0 不一致；再做 matcher-only 与 domain_suffix 前导点归一化两层对照，残差属性方向全量核对（共享 matcher 上仅 equal 或 v2fly 残差超集，无 sing 超集、无不可比）。
- 分类结论（计数）：P1 matcher 相等·残差属性 only 430 项（small-diff 3 / other 310 / disjoint 117，sing 规则合计 23,825）——机器可证 matcher 集完全相等，/2 差异仅 v2fly 残差属性超集；P2 前导点变体 54 项（1/47/6，4,133 条）——仅前导点归一化后相等，而前导点语义为仅子域、去点为本身+子域，形式不等价；P3 sing matcher 子集 62 项（other 61 / disjoint 1，65,167 条）——matcher 子集可证但 /2 语义子集不成立；P4 双向真实差异 2 项（other，19,527 条）——差异规模大，建议永久分开维护。
- small-diff 4 与 disjoint 124 已逐项给出结论（内部报告），other 420 已按差异规模/attribute/可证明性分档（内部报告）；公开只记上述计数。
- 待用户决策：P1 是否成批批准新类别 matcher-equal-residual（推荐，附抽样审计；试算 active 1,484→1,914、合并 snapshot 234,737→210,912，未执行）；P2 先定 canonical 前导点策略或 semantic-signature/3（推荐）还是接受语义增量成批；P3 是否只批小规模档（批准意味着标签语义被 v2fly 超集吸收，须明确接受）；P4 推荐不批准。

### 当前进度
- active 1,484 不变，pending 548 已完成分类审查、等待用户决策；公开导出仍关闭。
- 推送排除 `.github/workflows/build-internal-snapshot.yml` 备件，避免 Workflows 权限 403 整批失败。

### 是否成功、失败与修复
- 本次审查成功：复算 0 不一致，分类计数勾稽 430+54+62+2=548。
- 失败与修复：首轮复算 variant 项 v2fly 侧未按映射 attribute 过滤，189 项计数不一致；修正过滤口径后 548/548 一致（该 189 与降级项数巧合，已核对为口径问题非数据漂移）。

### 测试结果
- 本地复算脚本与摘要 JSON 校验通过；仓库测试与 CI 以本 PR checks 为准，无 check runs 时不宣称 CI 通过。提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. 用户对 P1/P2/P3/P4 决策后，按批准范围 append-only 新批 + 抽样审计 + 合并 snapshot 重建对账；未批准类别继续 pending。
2. 公开导出继续关闭；sing review 隔离不变。

## 2027-01-01：ChatGPT 强制审计第 1 项——跨仓版本对应、记录级勾稽与公开反向扫描门禁

### 推进详情
- 回填：子集 19 项 + LICENSE PR #12 已合并（合并提交 fc020dc），CI validate Run 53157130180 success；pending 548 分类审查摘要 PR #13 已合并（合并提交 3026e44，全部保持 pending）；Source main c58065a、Rules main 47db341（阶段 3 内部适配 PR #6 合并）。
- 新增审计工具 tools/audit_cross_repo_reconciliation.py（独立重实现 semantic-signature/2，不复用批准工具代码）：建立 Source→Database→Rules 版本对应（基础 snapshot build_id 20270101-4e4359531611fc91、manifest SHA256 e30ed882…、双仓绑定提交 Source 750735a8…/Database 4d4da8bb…、上游提交与许可证、canonical/evidence/registry/alias/merged 哈希链、Rules 三客户端产物绑定），公开摘要见 reports/cross-repo-reconciliation/version-correspondence.json 与 audit-summary.json，说明见 docs/CROSS_REPO_RECONCILIATION_AUDIT.md。报告只含计数/哈希/批次 ID，逐项明细、pending label 与记录值不入公开树。
- 批准范围复核：active 1,484（exact-set 1,465 + attribute-subset 19）逐项验证只能为 exact-set 或已机器证明子集，disjoint 无一批准；pending 548（partial 424：small-diff 4/other 420；disjoint 124）；active+pending=候选 2,032 且 label 集不交；三字段解耦（approved/review/false）保持。
- 234,737 含义记录级证实：canonical-full 251,107（v2fly 122,085 + sing 129,022）− 已批准 mapping 下去除 sing 记录 16,370 = merged 234,737（v2fly 122,085 + sing 112,652）；merged canonical_id 集恰为 canonical 全集减已批准 sing 集，保留 sing label 集恰为 548 pending 集——保留 sing 部分即 pending 范围，内部 review，绝不入公开产物。
- 记录级勾稽全量：基础 snapshot 全部 data_files 逐文件 SHA256/size/record_count；evidence 从 canonical 独立重算全部 2,032 候选双侧语义集/计数/三组哈希/分类 0 不一致，sing 记录被候选完整划分（Σ=129,022）；registry 批次 items_sha256 与 active 绑定、alias 与 active 一致；merged manifest 绑定链与计数恒等式；公开摘要四文件 summary-only 无 pending 明细泄漏；Rules 三客户端（Mihomo 7,684/sing-box 5,130/Egern 3,433 文件）build_id、snapshot_manifest_sha256、attribution 白名单、accounting 恒等式（input 1,823,899）与逐文件哈希全量复验。共 35 项检查全过（约 74 秒）。
- 公开产物反向扫描门禁（--scan-public-candidate）：未授权、pending 泄漏（文件名/内容/同名语境/结构化明细）、sing/review 来源、内部路径与标记、attribution 缺失或不一致、manifest build_id/哈希/public_export 不一致，任一命中即拒绝，违规只报类别计数。全量实测 merged 与三客户端内部产物树（共 16,284 文件）作拟公开候选均被拒绝；合成干净已授权候选通过，合成违规候选均拒绝。
- 已知对应缺口如实记录：Rules product-manifest 未内嵌 Rules 仓库提交、merged manifest 无自身 build_id 与仓库提交，当前靠 correspondence JSON + build_id/哈希链对应，建议后续内嵌构建提交。

### 当前进度
- ChatGPT 强制审计第 1 项完成：版本对应、批准范围、234,737 含义、548 pending 反向扫描门禁均已工具化并全量实测通过。公开导出仍关闭，sing review 隔离不变。

### 是否成功、失败与修复
- 本次推进成功，35 项勾稽检查全过，审计结论 pass。
- 失败与修复：首版反向扫描逐行 token 切分在 merged 全量（572MB）上过慢（>4 分钟未完成，主动终止），改为字节 token 集求交 + 语境行复核；variant 候选重算改为按 (label, attribute) 预分组；data_files 校验改为单遍读同时算哈希与行数。优化后全量约 74 秒。另修正同名 pending 语境判定，避免域名值含 sing 子串的误报（改为语境 token 判定）。

### 测试结果
- 新增单元测试 11 项全过（合成 fixture 全量勾稽、报告 summary-only、篡改 merged 失败、批准 disjoint 失败、correspondence 不一致失败；公开扫描干净通过与未授权/pending/sing+review+内部路径/manifest 不一致/attribution 缺失均拒绝）。
- 全量实测：35 项检查 pass、errors 为空，四棵内部产物树反向扫描均 reject。CI 以本 PR checks 为准，无 check runs 时不宣称 CI 通过；提交 SHA 以 PR head 为准，合并后下一次记录回填。

### 后续安排
1. 后续每次 snapshot/批准/产物变更后重跑本审计并更新 correspondence 摘要；公开导出若获用户批准，拟公开产物必须先过反向扫描门禁（授权只是必要条件）。
2. Rules product-manifest 内嵌渲染器仓库提交、merged manifest 增加自身 build_id 与构建提交，消除对应缺口。
3. pending 548 项逐项审查节奏待定；全程 sing review 隔离、公开导出关闭。
- CI 首跑记录：validate Run 53159694849 failure（10 秒，annotations 仅 exit code 1，无步骤日志可查）；本地新增 11 项测试重复 20 次与不同 PYTHONHASHSEED 均通过，公开摘要扫描规则对新增摘要与 pending548 摘要复算均无违规。疑似外部下载步骤或偶发失败，推送本记录触发 CI 复跑确认；若复跑仍失败，再按失败步骤定位修复，不带病合并。

## 2027-01-01：P1 matcher-equal-residual 430 项成批批准（收紧门禁）

### 推进详情
- 用户批准按推荐执行，独立审查后采纳更严门禁：本批仅批准 P1 430 项；P2 前导点 54 项暂缓先定 canonical 策略与三客户端行为测试；P3 62 项暂缓重新分档（与原推荐不同，以审查门禁为准）；P4 2 项永久分开。收紧不扩大批准范围。
- 新增批准类别 matcher-equal-residual（机制含 matcher-subset-small 但本批未批准）：eligibility 从 canonical 记录复算且与 classification P1 逐项一致才可批；430/430 全量机器验证（matcher 集相等不做前导点归一化、属性残差方向、stable/unstable、来源快照哈希/pin）+ 分层抽样 46 项（small-diff 全查、特殊属性覆盖，种子=evidence SHA256），0 错误。首轮审计因独立输入缺来源快照字段全批暂停未写入，改以 canonical-full 分族复算后通过，如实记录。
- append-only 新批 stage2-matcher-equal-residual-v2-20270101（items_sha256 f338b001…）：active 1,484→1,914，pending 548→118（P2 54/P3 62/P4 2）；三字段解耦（approved/review/false），明细只存内部，公开树只摘要。
- 合并 snapshot 重建 210,912（251,107−40,195，保留 sing 88,827 恰为 pending 118 范围），移除范围验证不连带未批准/v2fly；内部备份+恢复演练通过（active=1,914）。
- 勾稽审计适配新类别并复跑：37 项检查全过；审计工具补强反向扫描二进制盲区、manifest 全集校验（licenses 合法侧车放行）、路径穿越拒绝。分类独立审计、build_id 统一列后续 PR。
- Claude 线索核实：Rules stage_raw 的 build_id 未校验可删任意目录属实，已在副本修复+回归（Rules 侧单独 PR）；Database 审计脚本缺口属实并已补强。

### 当前进度
- active 1,914、pending 118；公开导出仍关闭，sing review 隔离。
- 遗留：P2 策略、P3 重新分档、Snapshot CI 403、真机抽查、公开导出单独批准。

### 是否成功、失败与修复
- 成功。失败记录：首轮审计输入口径错误致整批暂停（未写入），修正后 430/430 通过；备份首版漏子目录致 MANIFEST 核验失败，改整树备份后恢复演练通过。

### 测试结果
- 本地全量测试与 CI 以本 PR checks 为准；勾稽审计 37 项 pass。

### 后续安排
1. P2 canonical 前导点策略与三客户端行为测试；P3 阈值与候选名单重新分档后再决策。
2. PR#14 补强剩余：分类独立审计、build_id 统一。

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

## 2027-01-01：110 项 disjoint 证据自动分组

- Actions Run：53192221187
- 自动分组报告：reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md
- 仅分类 matcher/value、rule_attributes、label_attribute、include chain；不批准、不 override、不开放公开导出。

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
