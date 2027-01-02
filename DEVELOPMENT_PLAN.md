# 开发规划

最后更新：2026-12-31

## 阶段路线

### P0：输入契约确认
- 对齐 Source 的 source manifest 与 snapshot manifest。
- 明确许可证状态和数据可用性门禁。
- 固定输入版本，避免构建过程中上游漂移。

### P1：统一数据模型
- 定义 GeoSite 标签、域名规则、属性、分类、服务实体和来源引用模型。
- 定义 GeoIP 网络段、国家/地区、ASN、组织与类型模型。
- 使用 schema 版本管理字段变更。

### P2：处理流水线
- 解析不同来源格式。
- 规范化域名、CIDR、标签标识和元数据。
- 精确去重并保留多来源 provenance。
- 建立合并策略、冲突队列和人工 override。
- 分类和补充信息必须有来源或规则依据。

### P3：质量审计
- 检查格式、重复、空记录、异常增长和来源缺失。
- 生成差异报告、冲突报告和覆盖率报告。
- 只有全部强制校验通过才产出有效数据库快照。

### P4：Rules 交接
- 输出版本化、可复现的 GeoSite / GeoIP 数据集。
- 提供 manifest、schema 版本和校验和。
- 保留构建输入与处理配置，支持回溯。

## 设计约束

不允许“最后写入者获胜”的隐式冲突策略。任何人工修正都必须记录理由、适用范围和依据。

## 来源许可义务传递模型
- [x] 在数据模型草案中明确 source snapshot 独立实体、记录级多来源 provenance、许可证据和 attribution/retention obligations。
- [x] 在处理流水线中规定去重/合并不得丢失来源许可义务，未解析义务必须阻断公开构建。
- [x] 建立 schemas/database-input-manifest.schema.json（1.0.0），定义 source snapshot、record provenance、obligation coverage 与公开发布字段。
- [x] 建立 tools/validate_database_manifest.py，实现 JSON Schema + 语义校验：snapshot 唯一性、provenance 引用完整性、义务不得丢失、公开目标许可状态及逐项义务证据门禁。
- [x] 增加 internal-review 与 DB-IP attribution 两份合成 fixture、10 项单元测试、requirements-dev.txt 和 .github/workflows/validate-database-manifest.yml。
- [x] GitHub Actions Run 52958429164 / Job 163965054983 success；两个 fixture CLI 校验通过，10/10 tests passed。
- [ ] 尚未实现数据库迁移、真实 Source manifest 导入、parser、normalizer、去重或生产 snapshot builder。

## 下一阶段
1. 建立 Source file-level manifest 到 Database source snapshot 的只读映射器。
2. 扩展 GeoSite / GeoIP 业务记录 Schema，并保留多来源 provenance。
3. 设计并实现冲突记录、人工 override 和质量报告。
4. 在真实来源数据导入前继续执行来源许可状态门禁；review/restricted/blocked 仍不得公开。


## CI 审计与真实数据接入边界（2026-12-31）
- [x] 复核本仓库全部 1 次 Actions run：1 success / 0 failure，10/10 tests。
- [x] 确认关联 Source 及 Rules 的历史失败已分别记录在各自根目录 DEVELOPMENT_LOG.md 与 Source CI_FAILURE_AUDIT.md。
- [ ] 实现 Source file-level manifest 到 Database source snapshot 的只读映射器。
- [ ] 扩展 GeoSite / GeoIP 业务记录 schema，保留多来源 provenance 和许可证义务。
- [ ] 实现 parser、normalizer、去重、冲突队列、人工 override 和质量审计。
- [ ] 在真实输入导入前继续执行 license_status 与 public_distribution_allowed 门禁。

本仓库当前 CI 仅证明合成 fixture 的 manifest 许可门禁逻辑通过，不代表已导入真实 Source 文件或构建生产数据库。



## GeoSite 标签索引 Schema 与校验器（2026-12-31）
- [x] 新增 geosite-label-index.schema.json 1.0.0，区分 base-label、attribute-variant、generator-config-key、derived-label。
- [x] 新增 Python validator，校验原始标签/属性关系、source identity、内容 SHA 状态、规范映射证据及许可状态。
- [x] 新增 v2fly 基础标签、sing 属性变体、MetaCubeX 配置键三类 fixture。
- [x] 新增 8 项标签索引测试和独立 GitHub Actions workflow。
- [x] Run 52974349884 success；3 条 fixture CLI 校验通过；18/18 Database tests。
- [x] Run 52974349791 success；原有 internal/public manifest fixture 均通过；18/18 Database tests。
- [x] 增加 docs/GEOSITE_LABEL_INDEX.md，并更新 DATA_MODEL / PIPELINE。
- [ ] 实现 Source file-level manifest 只读导入与 source snapshot 对齐校验。
- [ ] 批量生成 v2fly 1,572 标签、sing-geosite 4,064 文件的 metadata-only 索引。
- [ ] 解析域名规则内容、属性语义、跨源去重和冲突队列；当前未实现。
- [ ] 生产 Database snapshot 和 Rules handoff；当前未实现。

当前标签索引 Schema 将 public_export_allowed 固定为 false。该阶段只建立来源可追溯的标签目录，不代表规则内容已经解析、归一化或获准公开。



## Source GeoSite file-level manifest importer（2026-12-31）
- [x] 新增 Source file-level JSONL importer，支持 v2fly 一级 data 标签和 sing-geosite SRS 基础/属性变体。
- [x] 未支持 source_id 显式 SKIP；review 来源不自动导入；approved-with-obligations 缺少稳定 obligation IDs 时失败关闭。
- [x] 内容 SHA256 未取得时保持 null，所有索引记录 public_export_allowed=false。
- [x] 新增 importer fixtures 和测试；Run 52975217829 success，26/26 tests；CLI 导入 2 条记录并明确跳过 xishang review-only 输入。
- [ ] 接入 Source Actions 真实 file-level JSONL artifact 或建立稳定 Raw manifest 交接，校验 run_id / head commit / artifact provenance。
- [ ] 批量导入 v2fly 与 sing stable/unstable 全量元数据，核对 1,572 + 2,032 + 2,032 条规模。
- [ ] 单独解析 MetaCubeX YAML generator config keys 和依赖许可矩阵。
- [ ] 之后再做 SRS 二进制解析、域名规则标准化、内容去重和冲突审查。

本阶段 importer 已通过合成 fixture 端到端 CI，但尚未消费 Source 真实全量 artifact；不标记真实数据 ingestion 完成。



## Source Raw Manifest 全量 GeoSite 标签导入（2026-12-31）
- [x] Source 按 source_id + commit SHA 发布 7 个不可变 file-level JSONL，合计 5,646 行；重复发布只校验不覆盖。
- [x] Database 从 Raw 下载 v2fly、sing stable、sing unstable 三份固定 JSONL，导入 5,636 条实际标签元数据。
- [x] 记录构成：base-label 4,710；attribute-variant 926；content_sha256 全部 null；mapping 全部 unmapped；public_export_allowed 全部 false。
- [x] Run 52976238093 success，26/26 tests；Artifact 18333947250（287,645 bytes，90 天保留）。
- [ ] MetaCubeX YAML 34 个 generator-config-key 专用导入和依赖许可映射。
- [ ] v2fly 域名规则文本解析、sing SRS 二进制解析、规则级 provenance、语义去重与冲突审查。
- [ ] 生产 Database snapshot 与 Rules handoff；当前仍未实现。

注意：本阶段完成的是全量标签文件级元数据导入，不包含域名规则内容，也不代表可公开分发。


## 2026-12-31：GeoSite 原始采集验收与 v2fly 规则内容解析
- [x] 核验 Source：v2fly 1,572 个文本文件、sing stable 2,032 个 SRS、sing unstable 2,032 个 SRS、其他已批准来源 10 个原始文件；共 5,646 个文件，7,243,170 bytes。
- [x] 核验 v2fly 采集 Run 52964302868、sing-geosite 采集 Run 52965091138、不可变 manifest 二次发布 Run 52975867069 均成功。
- [x] 明确 Database 5,636 条记录只是标签/文件元数据，不等于规则内容已经解析。
- [x] 新增 v2fly 文本规则解析器、规则记录 Schema、JSONL validator 和 11 项单元测试。
- [x] 解析器校验文件集合、文件大小、SHA256、Git blob SHA；保留 include 引用、规则类型、属性、原始行和来源定位。
- [x] 所有解析记录继续固定 public_export_allowed=false。
- [ ] GitHub Actions 首次真实 1,572 文件全量解析与完整性验证待运行；Run 52982234252 的 fixture 文件数问题已修复，Run 52982379992 暴露 include 属性语法边界；Run 52982495066 因新增测试文件换行转义错误失败，现已修复测试源码并等待复验。
- [ ] 后续实现 1,836 条 include 引用依赖图/展开策略、sing SRS 解码、MetaCubeX 配置依赖审计、跨源语义映射和冲突队列。
- [ ] 生产 Database snapshot、Rules Egern 等客户端分发仍未完成。


## sing-geosite SRS 解码阶段（首版待验收）
- [x] 确认 sing-box 官方 CLI 提供 rule-set decompile，采用固定源码 commit，不自行实现未验证的二进制解析。
- [x] 新增 stable/unstable SRS 解码器、规则 Schema、validator 和 10 项测试。
- [x] 保留 stable/unstable 两套 commit、文件 SHA、Git blob SHA、属性变体和 logical context。
- [ ] 真实 CI 解码 4,064 个 SRS 文件并验收记录数、解码版本、失败文件和 artifact。
- [ ] 完成 include 图、stable/unstable 差异分析、MetaCubeX 配置依赖审计和跨源冲突处理。


## sing-geosite 全量 SRS 解码与 MetaCubeX 配置依赖审计（2026-12-31）
- [x] stable 2,032 + unstable 2,032 个 SRS 文件完整性核验并解码。
- [x] 固定 sing-box decompiler commit，保留 rule-set version、属性变体和 logical context。
- [x] Run 52983369772 success：4,064 文件、258,044 条规则、47/47 tests、artifact 18337343648。
- [x] 审计 MetaCubeX commit 的真实 tree、构建 workflow、README 和 34 个 generator config keys。
- [x] 识别 21 个名称与 v2fly base label 相同、13 个不同；记录第三方依赖与许可状态。
- [ ] 建立 MetaCubeX generator-config-key schema/importer 和 34 键依赖图。
- [ ] include 依赖图、stable/unstable 内容差异报告、跨源语义去重与冲突审查。
- [ ] 生产 Database snapshot、质量门禁与 Rules handoff；公开导出仍关闭。


## include 依赖与 sing-geosite 版本差异审计（2026-12-31）
- [x] 新增 v2fly include 依赖图工具：manifest 全标签节点、引用边、缺失目标、循环/自环和孤立节点检测。
- [x] include attributes、来源行号和 record_id 保留；不对属性继承/展开语义作未经证实的假设。
- [x] 新增 stable/unstable 语义多重集比较器，签名包含标签、属性、rule-set version、规则类型和值、logical context、invert。
- [x] 新增 include graph 与 stable/unstable diff 单元测试，并接入各自全量解析 workflow。
- [ ] 等待新 CI 完成；取得真实 include 缺失/循环数量、stable/unstable 新增/删除记录和 artifact 后，补写审计报告。
- [ ] 依据上游规范研究 include 属性继承语义，决定是否能安全展开。
- [ ] 再进入跨源规范化、去重、冲突队列和生产 Database snapshot；公开导出保持关闭。


## MetaCubeX generator config 依赖自动审计
- [x] 固定 MetaCubeX commit 和 Source manifest，核验 YAML 文件大小、SHA256、Git blob SHA。
- [x] YAML 解析 2 个配置文件，保留 36 个配置定义、34 个唯一键、依赖边与 add/exclude/min_entries 变换。
- [x] 按真实上游 URL 和来源审查状态区分 approved / review，不继承 MetaCubeX GPL-3.0 为第三方数据许可。
- [x] 新增独立测试和 GitHub Actions 工作流。
- [ ] 等待真实 CI 验证 36 个配置定义、34 个唯一键和依赖图。
- [ ] 将 config-key records 纳入 Database label index，增加配置键与 source snapshot / dependency provenance 关联。


## v2fly include 选择性展开
- [x] 从固定上游 README 核实 include 属性语义：正属性必须存在，@-属性必须不存在；这是筛选而非属性追加。
- [x] 依赖图 1,572 节点 / 1,836 边 / 0 missing / 0 cycles。
- [x] 新增递归展开器，保留原始属性和完整 include lineage；仅在依赖图无缺失/循环时执行。
- [x] 重复贡献不静默去重，作为后续 canonicalization 的审计输入。
- [x] 新增 6 项单元测试并接入 v2fly 全量 CI。
- [ ] 等待真实 1,572 标签全量展开 CI，记录 expanded contributions、每标签数量和 artifact。
- [ ] 后续独立实现语义去重、source provenance 合并与冲突审计。


## MetaCubeX generator-config-key 入库
- [x] 依赖审计 Run 52985162899 首轮发现 license status 传递问题，已修复 effective license closure。
- [x] Run 52986175805 success：2 配置文件、36 个定义、34 唯一键、4 include edges、0 unresolved；有效状态 approved 29 / review 7。
- [x] 将 36 个配置定义生成 generator-config-key label-index records，重名键按不同配置路径保留独立 provenance。
- [x] 使用现有 geosite-label-index Schema / validator 验证；公开导出固定 false。
- [ ] 等待本轮完整 CI 验收和 artifact。


## 2026-12-31：GeoSite 全量解析后处理阶段验收
- [x] v2fly include graph：1,572 labels / 1,836 edges / 0 missing / 0 cycles。
- [x] 按上游 selective inclusion 语义展开 v2fly include；125,286 contributions、122,085 target-label unique contributions、3,201 duplicate contributions，保留 lineage，不静默去重。
- [x] sing stable/unstable 比较器修正：忽略 SRS binary version/path index 的非语义差异；两快照各 129,022 条，语义共同 129,022，新增/删除/变更标签均为 0。
- [x] MetaCubeX 两份配置：36 definitions / 34 unique keys / 4 includes / 0 unresolved。
- [x] MetaCubeX effective license closure：approved 29 / review 7；review 第三方依赖不进入公开规则。
- [x] 36 个 MetaCubeX generator-config-key records 已由现有 GeoSite label index Schema/validator 验证。
- [ ] 统一 canonical GeoSite rule schema，定义 domain/full/keyword/regexp/sing domain matchers 之间可比语义。
- [ ] 按 target label 做精确去重并合并 provenance，生成 duplicate/collision audit。
- [ ] 建立跨源候选映射、冲突队列和人工 override。
- [ ] 质量门禁、可复现 Database snapshot、Rules handoff；public export 保持关闭。


## GeoSite canonical normalization 与 provenance-preserving dedup
- [x] 定义 v2fly / sing matcher 类型映射，不混淆 exact domain 与 suffix semantics。
- [x] 定义 IDNA/lowercase/trailing-dot normalization；keyword casefold；regex 保留原值。
- [x] stable/unstable 完全相同规则合并候选记录时保留两个 snapshot provenance。
- [x] v2fly 与 sing source families 暂不自动合并，防止未经标签映射证据的跨源污染。
- [x] 新增 canonical candidate Schema、validator、测试和完整重建 workflow。
- [ ] 等待全量 383,330 输入规则的 canonical candidate CI 验收。
- [ ] 评估跨源 exact candidate groups，建立 label mapping 和冲突队列。
- [ ] 质量门禁、生产 Database snapshot、Rules handoff。


## Canonical candidate 全量验收与跨来源重叠
- [x] Run 52987344126 success：383,330 输入记录 -> 251,107 canonical candidates；81/81 tests。
- [x] 精确去重合并 132,223 个重复贡献，保留 380,255 snapshot references 和 383,330 provenance references。
- [x] stable/unstable 合并语义相同记录时保留双快照 provenance；v2fly 与 sing 来源族隔离。
- [x] 首轮发现 102,193 组跨来源 exact candidates；没有自动合并。
- [x] 新增跨来源候选分析器和回归测试。
- [x] Run 52988083320 success：流式读取版本通过 86/86 tests；1,569 shared labels、3 v2fly-only labels、463 sing-only attribute variants、102,193 exact candidate groups。
- [ ] 建立 label mapping 审核和 source-family conflict queue。


## 跨来源候选审计与规范化候选（2026-12-31）
- [x] 383,330 输入记录规范化为 251,107 canonical candidates。
- [x] 合并 132,223 重复贡献，保留 380,255 snapshot references 和 383,330 provenance references。
- [x] v2fly family 122,085 candidates；sing family 129,022 candidates。
- [x] 精确跨来源候选 102,193 组，涉及 1,536 标签；matcher 为 domain_suffix 101,862、domain_regex 331。
- [x] 1,569 同名标签；v2fly-only 3 个（kingdee/nfnews/xinhua）；sing-only 463 个，全部为属性变体。
- [x] 不自动合并跨源候选；全部记录 public_export_allowed=false。
- [ ] 建立 1,569 标签映射候选审查表，逐项核对标签定义、规则内容差异和来源许可。
- [ ] 对 102,193 exact candidates 建立 source provenance 合并策略与冲突队列。
- [ ] 质量门禁、正式 Database snapshot 和 Rules handoff。


## GeoSite label mapping 候选注册表
- [x] 生成 1,569 个同名基础标签映射候选。
- [x] 生成 463 个 sing attribute-variant -> v2fly base-label + rule attribute 映射候选。
- [x] 每条候选保留双方规则数量、精确重叠、各自独有规则和来源快照。
- [x] 所有候选 mapping_status=candidate-review，approved_mapping_count=0。
- [ ] 等待完整 CI 验证 2,032 个候选映射、未匹配标签和属性组合。
- [ ] 对候选映射逐批审核，形成 approved mapping registry 与冲突队列。


## sing 属性变体到 v2fly attribute 规则对照
- [x] v2fly 484 个 base/attribute 组合；sing 463 个 attribute variants；463 个两侧均有规则，21 个 v2fly-only，0 个 sing-only。
- [x] 对照规则签名：13,010 v2fly filtered / 10,224 sing variant / 7,028 exact overlap / 5,982 v2fly-only / 3,196 sing-only。
- [x] Run 52989535456 success，88/88 tests；不自动合并。
- [ ] 完成 2,032 条 mapping candidate registry 全量生成与验收。


## 2027-01-01：当前权威状态（用于覆盖早期阶段待验收清单）

### 已通过真实 CI
- [x] v2fly 1,572 个源文件完整性核验与规则解析：43,754 条原始记录。
- [x] v2fly include graph：1,572 nodes / 1,836 edges / 0 missing / 0 cycles；选择性展开 125,286 contributions。
- [x] sing stable/unstable：4,064 个 SRS 完整性核验与解码，258,044 条规则。
- [x] stable/unstable 语义差异：两侧各 129,022 条，语义共同 129,022，新增/删除/变化均为 0。
- [x] MetaCubeX：2 YAML / 36 definitions / 34 unique keys / 4 includes / 0 unresolved；effective license approved 29 / review 7；36 metadata records 已通过验证。
- [x] Canonical candidates：383,330 inputs -> 251,107 candidates；132,223 duplicate contributions 合并，全部 provenance 保留。
- [x] Cross-source audit：102,193 exact candidate groups / 1,536 labels；source families 不自动合并。
- [x] Label mapping registry：2,032 candidates（1,569 same-name base + 463 attribute variants），Run 52990324520 success，92/92 tests；approved mappings=0。
- [x] 最新 candidate artifact：18340840953，22,369,179 bytes，expires 2027-03-31。
- [ ] 逐标签 mapping 人工审查与 approved evidence registry。
- [ ] source-family conflict queue、人工 override、质量分级与规则分类。
- [ ] 生产 Database snapshot、完整 input manifest、Rules handoff。
- [ ] GeoIP 真实来源接入仍单独排期，不与 GeoSite 完成度混算。

### 安全门禁
所有候选与解析记录仍 public_export_allowed=false；跨源自动合并关闭；没有任何 mapping 被自动批准。早期阶段中的“待 CI”项目如与本节冲突，以本节的最新真实 Actions 证据为准；历史日志只追加，不删除原始失败和当时状态。


## 2027-01-01：mapping candidate 全量构建复验
- [x] 修复 mapping candidate JSONL 输入文件句柄未显式关闭的 ResourceWarning。
- [x] Run 53087818452 success；92/92 tests；完整 383,330 输入 pipeline 重建通过。
- [x] 复验无 ResourceWarning / unclosed file。
- [x] 产出 Artifact 18380612957（22,369,179 bytes，SHA256 \`f543acf29cb24c217906132d82a311fc285a3eaed723c35b551d392db0a01a98\`）。
- [x] 从真实 artifact 统计 2,032 候选：1,401 exact-set、521 partial-overlap、110 disjoint；所有 mapping 仍未批准。
- [ ] 下一步建立可追溯的 mapping review queue / conflict queue，并按差异级别分层，不自动批准。
- [ ] 之后才进入人工 mapping approval、冲突 override、质量门禁和生产 snapshot。


## GeoSite mapping review queue
- [x] 构建来源可追溯的人工审查队列。
- [x] 按 exact-set / partial-overlap / disjoint 分层，优先级 high / normal / low。
- [x] 每项保留 mapping_id、规则计数、双方差异样本、源快照摘要、输入 SHA256 和审查维度。
- [x] 新增 Schema、7 项测试和说明文档；本地真实 Artifact 检查 2,032 候选与 1,401 / 521 / 110 分类吻合。
- [ ] GitHub Actions 完整重建与队列生成待验收。
- [ ] 人工审核映射、冲突决策和证据登记；当前批准数保持 0。


## 2027-01-01：GeoSite mapping review queue 验收完成
- [x] Run 53088664433 success；99/99 tests。
- [x] 从 383,330 输入重建 251,107 canonical candidates，保留 383,330 provenance references。
- [x] 生成 2,032 条 mapping review queue：exact-set 1,401、partial-overlap 521、disjoint 110。
- [x] 高优先级 disjoint 110 项、normal partial 521 项、low exact-set 1,401 项；每项包含最多 5 条双方差异样本。
- [x] 所有 queue items 保持 pending，approved=0，public export=false。
- [x] Artifact 18380389283 上传成功；digest SHA256 \`e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5\`。
- [ ] 逐项人工审查映射语义、属性、规则差异和许可证；不自动批准 exact-set。
- [ ] 建立带审查人、时间、证据引用和理由的 mapping approval / override registry。
- [ ] 基于已审核的映射和来源许可状态构建正式 Database snapshot；Rules handoff 继续关闭。


## 2027-01-01 最终 CI 计数复核
- [x] Database Actions 全部 67 次：49 success / 18 historical failure / 0 in_progress。
- [x] 六个 workflow 的分项计数已与 Actions API 对账，总数 67。
- [x] 最新 Build Run 53088664433 和 manifest Run 53088664322 均 success；99/99 tests。
- [x] mapping review queue 2,032 条，exact-set 1,401 / partial 521 / disjoint 110；全部待审，批准数 0。


## 2027-01-01：GeoSite mapping 人工审查阶段（当前执行基线）

- [x] 核验 2,032 条 mapping review queue：1,401 exact-set / 521 partial-overlap / 110 disjoint；approved=0、public export=false。
- [x] 完成 disjoint 批次 001 的自动化技术预审：110 项、4,288 条 canonical records 逐项计数对账；77 项属性变体、33 项同名基础标签。
- [x] 建立批次报告 `reports/GEOSITE_DISJOINT_REVIEW_BATCH_001.md`，固定 Artifact、输入 SHA256、Source commits 和逐项标签清单。
- [x] 识别 77 项属性变体中的 domain / domain_suffix matcher 语义差异；识别 33 项同名标签中 24 项即使忽略 matcher_type 仍无匹配签名。
- [ ] 继续完成 110 项逐项人工证据审核；自动化预审不得替代人工批准。
- [ ] 审核 521 项 partial-overlap，保留双方独有规则。
- [ ] 审核 1,401 项 exact-set，仍需逐项检查来源许可证、维护责任和 provenance。
- [ ] 在候选审查完成后建立 append-only mapping approval / override registry，记录 reviewer、reviewed_at、decision、reason、evidence_refs、source file manifests、canonical IDs、适用范围和历史 supersedes 关系。
- [ ] 质量门禁通过后再构建正式可复现 Database snapshot；Rules handoff、Egern 与其他客户端适配器、GitHub Raw 分发继续关闭。

### 当前安全状态
所有 2,032 项仍 pending，批准数 0，公开导出关闭。GeoIP 全量采集单独跟踪，不得计入 GeoSite 完成度。


### 审查证据持久化要求（2027-01-01）
- [x] 确认当前审查 Artifact 18380389283 的到期日为 2027-04-01。
- [ ] 在到期前持久化正式审批所需 canonical IDs、逐文件 manifest refs、SHA256、source record IDs 和 builder commit；不得只保存临时 Artifact URL。
- [ ] 如 Artifact 到期前未完成持久化，必须用固定 builder commit 和固定 Source commits 重建，并重新校验 canonical input SHA256 与 mapping registry SHA256。


### 2027-01-01 逐项审查进度更新
- [x] 从 Artifact 18380389283 重新提取并校验完整 canonical JSONL / review queue，ZIP SHA256 与 GitHub digest 一致。
- [x] 完成 disjoint 第一项 `acfun@ads` 来源级技术证据核验，写入 `reports/geosite-mapping-review-evidence/acfun-ads.json`。
- [x] 确认 v2fly 精确域名 matcher 与 sing 后缀 matcher 不等价；确认 v2fly ads+telemetry 多属性必须保留。
- [x] 确认 sing 固定快照许可证仍缺证据，未以较新 commit 的 GPL-3.0 LICENSE 代替历史快照证据。
- [ ] 继续完成剩余 109 项 disjoint 候选来源级审查。
- [ ] 110 项全部完成后，才进入 521 项 partial-overlap 审查。

当前进度：110 项中 1 项已完成来源级技术证据审查；最终批准 0；公开导出关闭。

- [x] 完成第二项 disjoint 候选 `acfun@telemetry` 来源级证据核验；发现 ads / telemetry 两标签 SRS 编译文件内容哈希相同，但不据此推定语义等价。
- [ ] 继续完成剩余 108 项 disjoint 候选来源级审查。

当前进度：110 项中 2 项完成来源级技术证据审查；最终批准 0；公开导出关闭。


### 2027-01-01：逐项审查进度更新（alibaba@cn）
- [x] 完成第三项 disjoint 候选 `alibaba@cn` 来源级技术证据审查；核验 v2fly include 链、四条原始规则、sing stable/unstable 两份 SRS 的 SHA256、matcher 和许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/alibaba-cn.json`，并将详细结论追加至 disjoint 批次报告第 11 节。
- [ ] 继续完成剩余 107 项 disjoint 候选来源级审查。

当前进度：110 项中 3 项完成来源级技术证据审查；最终批准 0；公开导出关闭。


### 2027-01-01：逐项审查进度更新（alibabacloud@cn）
- [x] 完成第四项 disjoint 候选 `alibabacloud@cn` 来源级技术证据审查；核验 v2fly 文件、四条原始规则、sing stable/unstable SRS 哈希、matcher、属性表示和许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/alibabacloud-cn.json`，批次报告新增第 12 节。
- [ ] 继续完成剩余 106 项 disjoint 候选来源级审查。

当前进度：110 项中 4 项完成来源级技术证据审查；最终批准 0；公开导出关闭。


### 2027-01-01：逐项审查进度更新（alphabet@!cn）
- [x] 完成第五项 disjoint 候选 `alphabet@!cn` 来源级技术证据审查；核验完整 7+7 canonical records、两级 include 链、否定属性 `!cn`、stable/unstable SRS 哈希及许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/alphabet-not-cn.json`，批次报告新增第 13 节。
- [ ] 继续完成剩余 105 项 disjoint 候选来源级审查。

当前进度：110 项中 5 项完成来源级技术证据审查；最终批准 0；公开导出关闭。


### 2027-01-01：逐项审查进度更新（alphabet@telemetry）
- [x] 完成第六项 disjoint 候选 `alphabet@telemetry` 来源级技术证据审查；核验全部 5+5 canonical records、include 链、每条规则属性、stable/unstable SRS 哈希及许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/alphabet-telemetry.json`，批次报告新增第 14 节。
- [ ] 继续完成剩余 104 项 disjoint 候选来源级审查。

当前进度：110 项中 6 项完成来源级技术证据审查；最终批准 0；公开导出关闭。


### 2027-01-01：逐项审查进度更新（amd@cn）
- [x] 完成第七项 disjoint 候选 `amd@cn` 来源级技术证据审查；核对双方完整 canonical records、固定来源文件、blob SHA、SHA256、matcher、属性及许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/amd-cn.json`，批次报告新增第 15 节，根目录开发日志已记录执行、阻断项和验证细节。
- [ ] 继续完成剩余 103 项 disjoint 候选来源级审查；不得自动批准。
- [ ] 许可证未解决及 matcher 语义差异消除前，mapping approval、override、正式 Database snapshot 与 Rules handoff 均保持关闭。

当前进度：110 项中 7 项完成来源级技术证据审查，103 项待审；最终批准 0；公开导出关闭。GeoIP 全量采集独立未完成。


### 2027-01-01：逐项审查进度更新（amp@cn）
- [x] 完成第八项 disjoint 候选 `amp@cn` 来源级技术证据审查；核对双方完整 canonical records、固定来源文件、blob SHA、SHA256、matcher、属性及许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/amp-cn.json`，批次报告新增第 16 节，根目录开发日志已记录执行步骤、技术阻断和验证结果。
- [ ] 继续完成剩余 102 项 disjoint 候选来源级审查；不得自动批准。
- [ ] 许可证未解决及 matcher 语义差异消除前，mapping approval、override、正式 Database snapshot 与 Rules handoff 均保持关闭。

当前进度：110 项中 8 项完成来源级技术证据审查，102 项待审；最终批准 0；公开导出关闭。GeoIP 全量采集独立未完成。


### 2027-01-01：disjoint 第 9 项审查进度（anthropic@telemetry）
- [x] 完成 `anthropic@telemetry` 来源级技术证据核验：双方各 2 条，完整核对 4 个 canonical IDs、固定快照、原始文件哈希、SRS v1/v2、matcher、属性和许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/anthropic-telemetry.json`，批次报告新增第 17 节。
- [ ] 继续审查剩余 101 项 disjoint 候选；不得自动批准。
- [ ] sing 固定快照许可证仍 unresolved，且双方 matcher 为 domain 与 domain_suffix 的语义差异尚未获得经授权的映射决策；approval、override、正式 Database snapshot 与 Rules handoff 保持关闭。

当前进度：110 项中 9 项完成来源级技术证据审查，101 项待审；最终批准 0；公开导出关闭。GeoIP 全量采集独立未完成。


### 2027-01-01：disjoint 第 10 项审查进度（apple-music@cn）
- [x] 完成固定队列第 10 项 `apple-music@cn` 来源级技术审查，核对双方各 8 条完整 canonical records、16 个 canonical IDs、固定来源快照、blob SHA、SHA256、SRS v1/v2、matcher、属性和许可证状态。
- [x] 新增 `reports/geosite-mapping-review-evidence/apple-music-cn.json`，批次报告新增第 18 节。
- [ ] 继续审查剩余 100 项 disjoint 候选；不得自动批准。
- [ ] matcher `domain` 与 `domain_suffix` 的语义差异及 sing 固定快照许可证 unresolved 尚未解决；approval、override、正式 Database snapshot 与 Rules handoff 保持关闭。

当前进度：110 项中 10 项完成来源级技术证据审查，100 项待审；最终批准 0；公开导出关闭。GeoIP 全量采集独立未完成。


## 2027-01-01：GeoSite disjoint 并行审查流水线（待运行）
- [x] 新增批量审查脚本与 workflow；固定 Artifact 18380389283、canonical JSONL SHA256、Source commit。
- [x] 设计一次处理剩余 100 项，按来源文件去重并校验文件大小、SHA256、Git blob SHA、matcher、属性和 include provenance。
- [ ] 尚未触发实际 Actions run；初始 push commit 查询未返回 workflow run，需通过 workflow_dispatch 启动并以真实日志、证据文件和回读验收。
- [ ] 批量执行成功前，进度仍为来源级技术证据 10/110，剩余 100；批准 0；公开导出关闭。
- [ ] 完成 100 项来源证据后，再分组处理 matcher 语义、许可证适用范围和正式 mapping decision；不得自动批准。

## GeoSite disjoint 候选并行来源审查（2027-01-01）
- [x] 建立批量审查工具，读取固定 artifact 的完整 queue 与 canonical JSONL。
- [x] 对剩余 100 项并行生成独立证据，不再按候选逐个串行等待。
- [x] 对候选涉及的唯一 Source 原始文件重新校验大小、SHA256、Git blob SHA 和固定 commit manifest。
- [x] 保留 matcher 类型差异、规则属性、逻辑上下文和 include provenance。
- [ ] 映射批准与公开导出仍需独立语义/许可证审查；本批不自动批准。
- 本轮 Actions Run：53106822971；结果见 reports/GEOSITE_DISJOINT_REVIEW_BATCH_002.md。


## 最终状态校准（2027-01-01，批次 002 已验收）
- [x] disjoint 来源级技术证据 110/110 完成：此前 10 项 + 本批并行完成 100 项。
- [x] 本批 100 份独立证据、批次报告和中文开发记录已提交并回读；Actions Run 53106822971 success；最终 commit 6ee680856d0177a66b2fd7c01f4de1b5ed1a582b。
- [x] 本批 4,220 条 canonical records、305 个去重来源文件、534 条 include provenance 已完成技术核验。
- [ ] 正式 mapping approval 仍为 0/110；110 项全部 pending，需继续并行完成 matcher 语义与许可证适用范围决策。
- [ ] override、生产 canonical database 合并、Rules handoff 与 public export 继续关闭。
- 下一阶段按 matcher 类型、属性语义、include 链和许可证组并行审查，不再按单候选串行推进。


## 下一阶段：disjoint matcher 决策分组（2027-01-01）
- [x] 100 项证据完成后，批量统计 matcher/value 重叠，不再按候选逐个取证。
- [x] 建立 4 组决策队列：13 项完整 typed 集合、4 项部分集合、77 项同值但 matcher 不同、6 项无值重叠。
- [ ] 批次 A：并行核验 13 项 rule_attributes、label_attribute、include chain 和许可证；不得因 matcher/value 完全一致而自动批准。
- [ ] 批次 B：拆解 4 项部分重叠的共同子集与残差。
- [ ] 批次 C：将 77 项按 domain/domain_suffix/domain_regex 等 matcher 转换关系聚类并统一评估。
- [ ] 批次 D：对 6 项无值重叠候选集中评估拒绝直接映射或独立保留。
- 所有决策必须保留来源证据和许可证门禁；正式批准仍为 0，公开导出保持关闭。


## 属性层复核补充（2027-01-01）
- [x] 已对 17 项存在 typed matcher 重叠的候选核验属性字段。
- [x] 确认 17 项 v2fly rule_attributes 均非空、sing label_attribute 均为空；13 项完整 matcher/value 一致仍未通过属性语义门禁。
- [ ] 定义并验证 rule_attributes 与 sing label_attribute 的标准化映射；不得静默丢弃属性。
- [ ] 完成 sing GPL-3.0-or-later 固定快照许可适用范围审查。
- [ ] 全部 100 项仍 pending；approved 0；public export false。

## 2027-01-01：110 项 disjoint 证据自动分组

- Actions Run：53107841945
- 自动分组报告：reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md
- 仅分类 matcher/value、rule_attributes、label_attribute、include chain；不批准、不 override、不开放公开导出。


## 全部 110 项自动分组后的当前状态（2027-01-01）
- [x] 110/110 来源级技术证据完成并持久化。
- [x] 110 项自动分组：13 项 matcher/value 一致但属性不一致；4 项部分 typed 重叠；78 项同值但 matcher 不同；15 项无值重叠；0 项 matcher/value 与属性集合均一致。
- [x] 完全 typed matcher/value 重叠 570；同值重叠 1,190；matcher 组合统计见 reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md。
- [ ] 先建立 domain 与 domain_suffix 的安全转换策略；不得将 exact-domain 自动扩展为 suffix。
- [ ] 建立 rule_attributes 与 label_attribute 的显式映射/保留策略；不得静默丢弃属性。
- [ ] 确认 sing GPL-3.0-or-later 许可对固定数据快照及下游衍生数据库的适用范围。
- 正式批准仍为 0/110；110 项均 pending；override 0；公开导出关闭。

## 110 项 disjoint 决策矩阵（2027-01-01）
- [x] 110 项来源级证据并行归集并校验唯一 mapping_id。
- [x] 13/4/78/15 四组决策风险分类及统一建议生成。
- [x] 为每项保留 matcher 类型、属性、include provenance、license evidence 与 source integrity 引用。
- [ ] 属性标准化模型与可逆转换规则。
- [ ] matcher 形式语义与安全转换测试。
- [ ] include provenance 传递闭包/属性传播验证。
- [ ] sing GPL-3.0-or-later 对固定历史快照的许可适用范围审查。
- 所有候选 pending；approved=0；override=0；public export=false。Actions Run：53109623030。

## 110 项 disjoint 决策矩阵（2027-01-01）
- [x] 110 项来源级证据并行归集并校验唯一 mapping_id。
- [x] 13/4/78/15 四组决策风险分类及统一建议生成。
- [x] 为每项保留 matcher 类型、属性、include provenance、license evidence 与 source integrity 引用。
- [ ] 属性标准化模型与可逆转换规则。
- [ ] matcher 形式语义与安全转换测试。
- [ ] include provenance 传递闭包/属性传播验证。
- [ ] sing GPL-3.0-or-later 对固定历史快照的许可适用范围审查。
- 所有候选 pending；approved=0；override=0；public export=false。Actions Run：53109642391。

## 110 项 disjoint 决策矩阵（2027-01-01）
- [x] 110 项来源级证据并行归集并校验唯一 mapping_id。
- [x] 13/4/78/15 四组决策风险分类及统一建议生成。
- [x] 为每项保留 matcher 类型、属性、include provenance、license evidence 与 source integrity 引用。
- [ ] 属性标准化模型与可逆转换规则。
- [ ] matcher 形式语义与安全转换测试。
- [ ] include provenance 传递闭包/属性传播验证。
- [ ] sing GPL-3.0-or-later 对固定历史快照的许可适用范围审查。
- 所有候选 pending；approved=0；override=0；public export=false。Actions Run：53109653135。

## 110 项 disjoint 决策矩阵（2027-01-01）
- [x] 110 项来源级证据并行归集并校验唯一 mapping_id。
- [x] 13/4/86/7 四组决策风险分类及统一建议生成。
- [x] 为每项保留 matcher 类型、属性、include provenance、license evidence 与 source integrity 引用。
- [ ] 属性标准化模型与可逆转换规则。
- [ ] matcher 形式语义与安全转换测试。
- [ ] include provenance 传递闭包/属性传播验证。
- [ ] sing GPL-3.0-or-later 对固定历史快照的许可适用范围审查。
- 纠错：旧分类器漏读早期 10 份旧 schema，曾将 9 项同值候选误计为无重叠；兼容解析后正确分组 13/4/86/7。
- 所有候选 pending；approved=0；override=0；public export=false。Actions Run：53109727002。


## Matcher 来源语义修复与重新建队列（2027-01-01）

- [x] 依据 sing-box 官方规则文档确认 domain 与 domain_suffix 为不同匹配语义。
- [x] 拆分 v2fly / sing-box matcher map；sing domain 保留为 canonical domain。
- [x] 新增 exact-domain、suffix-domain 与跨来源不等价回归测试。
- [x] 新增 matcher/attribute 语义规范并链接到 DATA_MODEL。
- [ ] 等待 canonical rebuild workflow 全部通过。
- [ ] 重新生成 immutable canonical artifact、mapping candidates 与 review queue。
- [ ] 用新 artifact 重新并行生成 disjoint source evidence；旧 110 项 triage 仅保留历史记录，不再作为批准依据。
- 映射批准 0；override 0；production merge 0；public export false。

## 修复 matcher 语义后的 disjoint 并行审查（2027-01-01）
- [x] 基于正确的 v2fly/sing-box matcher map 重新生成 canonical snapshot 和 review queue。
- [x] 对新 queue 的全部 disjoint 候选一次性批量核验，不再沿用旧 110 项队列。
- [x] 对候选涉及的唯一原始文件重新验证 SHA256、Git blob SHA、大小和固定 commit provenance。
- [ ] matcher / attribute / include / license 的正式决策仍需独立门禁；不自动批准。
- 本次审查 Run：53110557940；报告见 GEOSITE_DISJOINT_REVIEW_BATCH_003.md。


## Matcher 修复后的真实队列与批量进度（2027-01-01）

- [x] Canonical rebuild Run 53110042532 success，Artifact 18389848552，251,107 条 canonical records。
- [x] 修正 sing-box domain exact / domain_suffix 语义，canonical JSONL SHA256 为 8a000cb7919ea3d59db009a2a9a062ba0d134b84043988e9fa8905d35bd2bdd4。
- [x] 重新生成 2,032 项 review queue：disjoint 24、exact-set 1,654、partial-overlap 354。
- [x] disjoint 24/24 批量来源审查完成（Run 53110557940），112 个唯一 Source 文件哈希复核通过，include provenance 429 条。
- [x] partial-overlap 354 项完整规则语义/来源哈希批量审计（Run 53110765362）；[x] 共同子集与两侧 residual 已物化（Artifact 18390450599）。
- [x] exact-set 1,654 项完整规则语义/来源哈希批量审计（Run 53110765362）；[ ] 许可证、属性、provenance 与维护策略审批。
- [x] matcher 来源语义规范已建立；[ ] 属性标准化、include 传递闭包和跨来源可逆映射规范。
- [ ] sing GPL-3.0-or-later 对固定历史快照的适用范围最终确认。
- **统一门禁：** 2,032 项均未批准；override 0；production merge 0；public export false。旧 110 项队列已被 matcher 修复后的新队列取代。

## 2027-01-01：exact-set 与 partial-overlap 两个审查工作包并行完成

- exact-set：1654 candidates；v2fly 22725 rules；sing 22725 rules；semantic overlap 22725；v2fly residual 0；sing residual 0；unique Source files 4761；include provenance 8727。
- partial-overlap：354 candidates；v2fly 108013 rules；sing 104754 rules；semantic overlap 92766；v2fly residual 15247；sing residual 11988；unique Source files 2228；include provenance 82154。
- 两个 matrix job 均对完整 canonical records 计算语义集合，并对唯一 Source 文件重新计算 SHA256、Git blob SHA、大小。
- exact-set 仅表示当前语义签名集合相等，不代表许可证或跨来源 alias 已获批准。
- partial-overlap 保留共同子集和两侧 residual，不批准整体 alias。
- 两组均 pending；approved=0；override=0；production merge=0；public export=false。


## 2,032 项映射候选统一审计矩阵（2027-01-01）

- [x] disjoint 24/24 来源级完整审计，112 个唯一来源文件复核。
- [x] exact-set 1,654/1,654 全量 canonical 语义集合审计，4,761 个唯一来源文件复核。
- [x] partial-overlap 354/354 全量 canonical 语义集合审计，2,228 个唯一来源文件复核。
- [x] 三类合计 2,032/2,032 技术审计完成；汇总报告 reports/GEOSITE_MAPPING_DECISION_MATRIX_003.md。
- [x] partial-overlap 共同子集与两侧 residual 已生成可审查物化方案（Artifact 18390450599）；[ ] 后续审批/发布。
- [x] exact-set 22,725 组可逆 source-paired mapping proposal 已生成（Artifact 18390450599）；[ ] 仍需独立属性与许可证批准。
- [ ] include provenance 传递闭包、属性传播及循环检测。
- [ ] sing GPL-3.0-or-later 对固定历史数据快照的法律适用范围确认。
- **发布门禁保持关闭：** approved=0；override=0；production merge=0；public export=false。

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


## 物化产物验收与重复 Run 冲突（2027-01-01）

- [x] Run 53111008534 成功物化并提交 summary/README；Artifact 18390450599（90 天保留）。
- [x] 下载 Artifact 独立核验 gzip 文件：
  - exact-set proposals 22,725 条，4,684,455 bytes；
  - partial common 92,766 条，18,159,203 bytes；
  - v2fly residual 15,247 条，2,203,015 bytes；
  - sing residual 11,988 条，1,361,844 bytes。
- [x] 所有压缩 SHA256 与仓库 summary.json 一致；canonical IDs、matcher、属性、logical context、invert、source snapshots 和 provenance 保留。
- [x] 重复 Run 53111028935 因同一路径 add/add 冲突未推送；无 force push，最终 main 以 Run 53111008534 为准。
- [ ] 将可复现的 proposal/residual artifact 纳入长期版本化存储策略；当前 Actions Artifact 保留 90 天。
- [ ] 许可证/属性/维护责任审批完成前，不得将 proposals 变为 approved mapping。


## sing-geosite license_status 修正与下游重建（2027-01-01）

- [x] Source catalog 与 stable/unstable UPSTREAM_MANIFEST 的 GPL 状态改为 review。
- [x] Database parser/schema/tests 支持并传播 license_status=review 和原因。
- [x] 相关 workflow 的 Source ref 更新到 ca35792ad4b45f8bcbe15b93edb9354a353fa3b4。
- [ ] parse-sing 独立 CI 验证 review 状态传播。
- [ ] canonical rebuild 生成新的 review-status artifact。
- [ ] 用新 artifact 刷新 2,032 项的 license evidence，并重新物化 exact/partial 输出。
- [ ] sing GPL-3.0-or-later 的 branch snapshot 适用范围完成独立审查。
- 所有旧 artifact 只作为历史记录；mapping approval=0，public export=false。


- [x] 新增 `docs/GEOSITE_ATTRIBUTE_SEMANTICS.md`，固化标签属性、规则属性和 include 属性的分层规则。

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

## 修复 matcher 语义后的 disjoint 并行审查（2027-01-01）
- [x] 基于正确的 v2fly/sing-box matcher map 重新生成 canonical snapshot 和 review queue。
- [x] 对新 queue 的全部 disjoint 候选一次性批量核验，不再沿用旧 110 项队列。
- [x] 对候选涉及的唯一原始文件重新验证 SHA256、Git blob SHA、大小和固定 commit provenance。
- [ ] matcher / attribute / include / license 的正式决策仍需独立门禁；不自动批准。
- 本次审查 Run：53113167321；报告见 GEOSITE_DISJOINT_REVIEW_BATCH_004.md。

## 2027-01-01：物化候选 include provenance 独立回查

- 固定 v2fly commit：a54b319844636541ebe75d7b0d35cf390cd631a6
- 物化记录引用：142726
- origin provenance：134333
- include edge 引用：149320
- 去重 include edges：1834
- 重新校验 Source 原始文件：1568
- 已逐条核对 include_record_id、原始行号、目标标签、属性筛选、链连续性、循环和 origin raw_line。
- 本次只验证来源 lineage，不批准映射，不合并规则，不开放 public export。

## 2027-01-01：include provenance 独立审计验收

- [x] Run 53113897847 全部步骤成功，审计报告由 Actions 自动提交（commit 14426b9）。
- [x] 142,726 materialized references、134,333 v2fly origin provenance、149,320 include edge references、1,834 unique edges 全量核验。
- [x] 1,568 个 Source 文件重新计算哈希；原始行、include 链、matcher、attributes 与 Source 文件完整性均 verified。
- [ ] Source immutable GeoSite manifest 的数据版本与 license-policy revision 拆分仍未完成。
- [ ] sing-geosite 固定快照 license_status=review 的证据链重建仍未完成；旧 approved 物化结果继续作废。
- [ ] GeoIP importer、标准化模型、质量报告、生产 snapshot 和 Rules 客户端分发尚未完成。
- **门禁：** approved=0；override=0；production merge=0；public_export_allowed=false。

## 2027-01-01：Source license-policy index 消费端

- [x] 新增 Database 校验工具 `tools/validate_source_policy_index.py`，逐条校验当前 index 指针、manifest 路径、policy revision hash、许可证状态和公开分发开关。
- [x] 新增 4 项回归测试：current review、stale approved mismatch、missing manifest、path traversal。
- [x] Run 53118174545 的两个 manifest fixture 与 108 项单元测试已通过；等待 workflow 结束态确认。
- [ ] 将 Source `license-policy-index.json` 下载/固定到 Database 构建输入，并在 importer 前强制运行校验器；尚未接入生产流水线。
- [ ] Source publisher 生成的 current index 及新的 sing review manifest 尚待 CI 成功并回读。

## 2027-01-01：ipverse GeoIP Database importer 第一版

- [x] 新增 GeoIP source record schema 1.0.0，区分 ASN origin prefix、RIR delegated country、network registration country、ASN registration metadata。
- [x] 新增流式 parser CLI，逐文件验证 size / SHA256 / Git blob SHA，并保留完整 source/license provenance。
- [x] 新增 7 项 parser 测试；Run 53118954493 success，115/115 tests；同一 Run 的 Source current license-policy index 在线校验通过。
- [ ] 在 CI 中 checkout Source 固定快照并对四个 ipverse 产品执行真实全量导入，生成 JSONL 记录及质量摘要。
- [ ] 解析 as.json 并与 as.csv 做 ASN 一致性对账；当前 as.json 仅完成文件完整性验证，未纳入标准化记录。
- [ ] 生成 prefix duplicates / overlap / invalid / empty files / metadata warning 报告；不跨产品语义合并。
- [ ] 完成 GeoIP canonical model 与 Rules 客户端输出适配。

## 2027-01-01：GeoIP 文件级 provenance 与规范化记录分层

- [x] 新增 `geoip-source-file.schema.json`，一文件一条 source inventory，保留文件 hash、commit、license、README/LICENSE 证据。
- [x] 调整 `geoip-source-record.schema.json`，记录通过 source_file_id 引用文件级 provenance，避免重复存储。
- [x] CLI 分别生成每个产品的 source-files JSONL、records JSONL 和 source-snapshots JSON。
- [x] 四产品端到端小型 fixture 通过；Run 53119444470 success，118/118 tests；同一 CI 在线校验 Source current policy index 成功。
- [ ] 尚未运行真实全量导入；需要在 CI checkout Source 固定版本目录并对 294,806 个文件执行完整 hash verification / parse。
- [ ] as.json 仍只做原始文件 inventory，不进入规范化 ASN metadata；需与 as.csv 做一致性校验后再决定导入。

## 2027-01-01：启动真实 ipverse GeoIP 全量导入

- [x] 新增固定 Source commit 的 sparse checkout 全量导入 workflow；执行 file-level hash verification、count/bytes reconciliation、metadata warning 和 prefix record count 检查。
- [ ] Run 53119692827 正在 checkout Source 归档；等待全量 parser、summary、artifact upload 结果。
- [ ] 只有完整 Source files、record counts、byte totals 和 warnings 全部核对通过，才可将四产品全量导入标记完成。
- [ ] as.json 仍为 hash-verified inventory only，待与 as.csv parity review 后再决定标准化。

## 2027-01-01：ipverse JSON / plaintext 双格式修复

- [x] 发现并记录 Run 53119692827 失败根因：将 TXT 替代格式误按 JSON 解析。
- [x] parser 改为只从三个 prefix 产品的结构化 JSON 生成记录，TXT 全部逐文件校验并保留 inventory，不重复计数。
- [x] 新增双格式端到端 fixture；Run 53120095367 正在运行。
- [ ] Run 53120070785 正在重跑四产品真实全量导入；等待全量 count/bytes/hash reconciliation。

## 2027-01-01：canonical candidate 重建绑定 current license policy

- [x] 发现旧 build workflow 使用早于 sing license review 更新的 Source commit，可能复活 stale approved snapshot。
- [x] 更新 Source pin 到 a2296df63c076bd406ef5a0d1442e60d25c00cec，并改用 GeoSite sparse checkout。
- [x] 增加 current policy index 与 stable/unstable UPSTREAM_MANIFEST 的 review / commit 对齐检查。
- [ ] Run 53120388894 queued；等待成功后重新审查候选 source snapshots 和 queue summary。
- [ ] 不得将新的技术审计结果自动升级为 approved mapping；公开导出继续关闭。

## 2027-01-01：补齐 GeoIP JSON 文件级 metadata records

- [x] 分析 Run 53120070785 count mismatch：每个结构化 JSON 还有一条 per-file ASN/country metadata 记录。
- [x] 为 as-ip-blocks、country-ip-blocks、geo-ip-blocks 各 JSON 新增一条 metadata record；TXT 仍仅 inventory。
- [x] Schema 新增 country-metadata 与三类 metadata semantics；Egern renderer 忽略 metadata-only country records。
- [ ] 重新运行真实全量导入，核验 625,935 / 250,989 / 698,008 的产品 validation_record_count，并完成 294,806 文件 hash/size reconciliation。

## 2027-01-02：文档治理与当前状态（取代上方过期「当前」表述）

上方各节为按日期追加的历史计划与当时状态，其中「approved=0、全部 pending、尚未全量导入/适配、LICENSE 待决策」等表述已被后续推进取代，不再代表现状；当前真值以 README「当前状态（2027-01-02，单一事实源）」为准，要点：

- mapping active 1,987、pending 45（P2 TLD 集 6、P3 扩大/大规模 37、P4 永久分开 2），分类独立审计逐项一致。
- 内部合并 snapshot 190,553 条，build_id `20270101-4f7d51d50c0cf45b`，public_export=false，只存内部；公开树只摘要。
- Rules 阶段 3/4 九客户端内部适配已完成；公开导出关闭、sing review 隔离、真机抽查未做。
- 根目录 MIT LICENSE 已落地（仅自有代码/文档，数据遵循上游）。
- GEBSITE 拼写：`docs/V2FLY_GEOSITE_PARSER.md`、`docs/SING_GEOSITE_SRS_PARSER.md` 已更名；报告正确拼写路径 `reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md` 已建立，旧拼写文件已于 2027-01-02 清理中在同步 workflow 生成路径后删除（见 docs/archive/branch-cleanup-2027-01-02.md 与 DEVELOPMENT_LOG 2027-01-02 清理条目）。
- 遗留：pending 45 决策、Snapshot CI 403、真机抽查、公开导出单独批准。

## 2027-01-01：110 项 disjoint 证据自动分组

- Actions Run：53192221187
- 自动分组报告：reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md
- 仅分类 matcher/value、rule_attributes、label_attribute、include chain；不批准、不 override、不开放公开导出。
