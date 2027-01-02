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
