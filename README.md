# GeoSite-GeoIP-Database

> 多源 GeoSite / GeoIP 规则解析、标准化、合并、分类与质量审计项目。

[![Validate Database manifest](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/validate-database-manifest.yml/badge.svg)](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/validate-database-manifest.yml)
[![Build internal snapshot](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/build-internal-snapshot.yml/badge.svg)](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/build-internal-snapshot.yml)
[![Build canonical GeoSite](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/build-canonical-geosite.yml/badge.svg)](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/workflows/build-canonical-geosite.yml)

## 项目职责

Database 接收 [GeoSite-GeoIP-Source](https://github.com/cn-wanmei/GeoSite-GeoIP-Source) 提供的固定版本输入，完成解析、规范化、去重、合并、补充、分类、冲突检测、人工修正和质量审计，为 [GeoSite-GeoIP-Rules](https://github.com/cn-wanmei/GeoSite-GeoIP-Rules) 输出统一、可追溯的数据模型。三仓分工：Source 采集与归档上游、Database 解析标准化与审计、Rules 多客户端规则适配与分发。

## 核心原则

- 每条标准化记录必须保留来源追溯信息。
- 相同内容可以去重，但不得删除来源证据或来源许可义务。
- 不同来源发生冲突时进入冲突审查，不静默覆盖。
- GeoSite 与 GeoIP 分开处理。
- 未通过授权门禁的数据不得进入公开分发构建。

## 守卫（底线）

- **公开导出门禁关闭**：`public_export=false`；开启公开导出须用户单独批准，mapping 批准与许可证放行、公开导出三者解耦。
- **review / restricted 数据不得进入公开分发**；sing-geosite 当前 `license_status=review`，保持隔离，公开树只留计数 / 哈希 / 摘要。
- **技术规则相同不代表许可证允许合并**；相同内容去重不得删除来源证据或来源许可义务。
- **RIR / 网络注册国家不冒充真实 IP 地理位置**；country-ip-blocks、geo-ip-blocks、as-ip-blocks 语义隔离（详见归档的 GeoIP 输入状态段）；真实 IP 地理位置国家只有 DB-IP `geoip-country` 类别（CC BY 4.0 署名义务全链）。
- 当前尚无公开正式数据库产物；内部 snapshot 仅供内部验证、不公开分发。测试中的公开样例为合成数据，不代表真实数据分发已获准。

## 当前状态（2027-01-02，单一事实源）

以下为当前真值，取代上方阶段 1 收口段及此前各段中与此冲突的旧结论（旧段保留为历史记录）：

- **上游 pin（2027-01-02 同批次升级）**：v2fly `6b562c47662274fd1c274e0ff6add469d31e3d14`、sing stable `7eae2783c9cbb5e1e8fbf69e65f13f8935583ec9` / unstable `2d2ed8f6def9c5f8b125098806f66ead18343435`（各 2,035 个 SRS）、ipverse 四产品新 pin（数据在 Source 不可变 Release 资产 r2，Git 只留 summary）。三上游许可证文本无变化；sing 仍 `license_status=review` 隔离，公开树只留计数/哈希/摘要，逐项明细内部存储。
- **mapping 批准状态**：active **2,005**、pending **30**（P2 全前导点 TLD 集 6 永久分开、P3 小规模扩大 1 逐项审查后保持 pending、P3 大规模 21 保持 pending、P4 永久分开 2），合计候选 2,035。换 pin 使旧五批形式失效，已 append-only revoke 并按新 evidence（`6a8054de…`）整批重跑证据、重新 5% 抽样审计后重批：exact-set 1,475（含新 sing 标签 kingdee/nfnews/xinhua，均 same-name exact）、attribute-subset 12、P1 matcher-equal-residual 435、P2 leading-dot 53、P3 matcher-subset-small-covered 30；分类经第二实现独立审计 13 项全过（reports/classification-audit/summary.json）。三字段解耦：`mapping_decision=approved` 不等于许可证放行，sing 侧 `license_status=review`、`public_export_allowed=false` 不变。
- **内部生产 snapshot**：v2fly canonical 122,094 + ipverse normalized 1,698,102（as-ip-blocks 625,709、as-metadata 126,896、country-ip-blocks 250,989、geo-ip-blocks 694,508），`public_export=false`，只存内部、不进 Git、不公开分发。
- **china-list / google-cn / apple-cn 类别（2027-01-02 用户批准）**：felixonmars/dnsmasq-china-list（pin `1353593d…`，WTFPL 仅此来源 approved）三表解析为独立类别：`china-list`（accelerated-domains，domain_suffix，107,645 条）、`google-cn`（google.china.conf 117 行/112 条）、`apple-cn`（apple.china.conf 165 条），后两者 matcher 为 `domain`（full/精确，与 MetaCubeX meta-rules-dat 等量，刻意窄于 dnsmasq 后缀原义）；与 cn/geolocation-cn、google/apple 明确区分、永不合并；并入内部 snapshot（manifest schema 1.3.0 引入，当前 1.4.0、八来源），`public_export=false` 不变。接口与对账见 docs/CHINA_LIST.md。
- **geoip-country 类别（2027-01-02 用户批准，任务 4）**：DB-IP Country Lite 2027-01（CC BY 4.0）664,531 区间解析为独立类别 `geoip-country`（semantics `ip-geolocation-country`，最小 CIDR 1,318,583、251 个国家/地区、CN 15,353、ZZ 未知保留），与 `rir-country` 注册国家命名/目录严格分开、永不合并冒充；并入内部 snapshot（schema 1.2.0 引入，当前 1.4.0、八来源），署名 `IP Geolocation by DB-IP — https://db-ip.com` 与 CC BY 4.0 legalcode 全链登记、缺失即构建失败，`public_export=false` 不变（分发由 Rules 按署名义务执行）。见 docs/DBIP_COUNTRY_LITE.md。
- **geoip-service 类别（2027-01-02 用户批准，GEOIP 全链纳入）**：Loyalsoldier/geoip Release `202612310016` 服务集 cloudflare 917 / cloudfront 249 / facebook 124 / fastly 95 / google 6,733 / netflix 122 / private 28 / telegram 12 / tor 739 / twitter 20（合计 9,039 CIDR）解析为独立类别 `geoip-service/{cloudflare,cloudfront,facebook,fastly,google,netflix,private,telegram,tor,twitter}`（semantics `service-prefix`，`category` 字段，`country_code=null`），与 `geoip-country` 地理位置、`rir-country` 注册国家严格分开、永不合并冒充；并入内部 snapshot（schema 1.4.0、八来源），许可证 `CC-BY-SA-4.0 AND GPL-3.0-only` 双文本与 MaxMind GeoLite2 署名全链登记、缺失即构建失败，仅最新版分发、旧版 30 天内销毁，`public_export=false` 不变（分发由 Rules 按义务执行）。见 docs/GEOIP_SERVICE.md。
- **内部合并 snapshot**：**185,655** 条（canonical 251,556 − 去重 65,901），build_id `20270101-ad617660e628d81f`（version-correspondence/1，见 docs/VERSION_CORRESPONDENCE.md），`public_export=false`，只存内部、不进 Git、不公开分发；公开树只保留计数/哈希/摘要，逐项明细内部存储。
- **sing 隔离**：sing-geosite license_status=review。已批准 mapping 的合并结果仅进入内部 snapshot；未批准 30 项与 sing 原始数据不进入任何公开产物，公开导出门禁保持关闭，开启须用户单独批准。
- **下游适配**：Rules 九客户端内部适配按新 snapshot 重生成并全量对账，产物不公开、无订阅地址；真机抽查未做，iOS 客户端保持 research。
- **许可证**：根目录 `LICENSE` 为 MIT（Copyright cn-wanmei），仅覆盖本仓库自有代码与文档，不重新许可任何上游数据，review/restricted 数据不因该文件获得额外权利。
- **测试**：本地 242 tests OK（2027-01-02 china-list 批次，含新增 13 项）；跨仓勾稽 43/43 全过（china-list 并入后的勾稽待下轮 snapshot 重建时刷新）。
- **遗留**：pending 30（TLD 6 + P4 2 永久分开、P3 22 保持 pending 待后续决策）、真机抽查（旧拼写报告文件已于 2027-01-02 清理中同步 workflow 并删除，见 docs/archive/）。

## 文档入口

- 开发规划：[DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md)
- 开发日志：[DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)（历史条目归档于 [docs/archive/](docs/archive/README.md)）
- 输入契约：[docs/SOURCE_MANIFEST_CONTRACT.md](docs/SOURCE_MANIFEST_CONTRACT.md)、[docs/DATABASE_INPUT_MANIFEST_SCHEMA.md](docs/DATABASE_INPUT_MANIFEST_SCHEMA.md)
- 统一数据模型：[docs/DATA_MODEL.md](docs/DATA_MODEL.md)
- 数据处理流水线：[docs/PIPELINE.md](docs/PIPELINE.md)
- GeoSite 标签索引：[docs/GEOSITE_LABEL_INDEX.md](docs/GEOSITE_LABEL_INDEX.md)
- china-list 类别：[docs/CHINA_LIST.md](docs/CHINA_LIST.md)
- 版本对应：[docs/VERSION_CORRESPONDENCE.md](docs/VERSION_CORRESPONDENCE.md)
- 历史归档索引：[docs/archive/README.md](docs/archive/README.md)（开发日志归档、README 历史段落、分支清理清单）

## GeoSite 处理报告

- [Canonical candidate snapshot](reports/GEOSITE_CANONICAL_CANDIDATE_SNAPSHOT.md)
- [Cross-source candidate audit](reports/GEOSITE_CROSS_SOURCE_CANDIDATE_AUDIT.md)
- [v2fly include expansion](reports/GEOSITE_V2FLY_INCLUDE_EXPANSION.md)
- [sing stable/unstable diff](reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md)
- [GeoSite 标签索引导入报告](reports/GEOSITE_LABEL_INDEX_IMPORT.md)

## 开发

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

每 PR 沿用规范：独立分支、中文 `DEVELOPMENT_LOG.md` 记录、测试 + CI 证据、失败留痕。历史日志与历史 README 段落见 [docs/archive/](docs/archive/README.md)，不得作为当前真值引用。

## 许可证

根目录 `LICENSE` 为 MIT（Copyright cn-wanmei），仅覆盖本仓库自有代码与文档，不重新许可任何上游数据；review/restricted 数据不因该文件获得额外权利。
