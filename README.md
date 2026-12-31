# GeoSite-GeoIP-Database

> 多源 GeoSite / GeoIP 规则解析、标准化、合并、分类与质量审计项目。

## 项目职责

Database 接收 Source 提供的固定版本输入，完成解析、规范化、去重、合并、补充、分类、冲突检测、人工修正和质量审计，为 Rules 输出统一、可追溯的数据模型。

## 核心原则

- 每条标准化记录必须保留来源追溯信息。
- 相同内容可以去重，但不得删除来源证据或来源许可义务。
- 不同来源发生冲突时进入冲突审查，不静默覆盖。
- GeoSite 与 GeoIP 分开处理。
- 未通过授权门禁的数据不得进入公开分发构建。

## 当前进度（2026-12-31）

- [x] 来源快照 / provenance / obligation coverage Schema 1.0.0。
- [x] Python manifest validator 与公开发布许可门禁。
- [x] internal review、DB-IP attribution 合成 fixture。
- [x] GeoSite label index Schema 1.0.0、validator、三类合成 fixture。
- [x] Source GeoSite file-level JSONL importer（v2fly / sing 标签名路径解析，metadata-only）。
- [x] GitHub Actions Run 52975217829：26/26 tests passed，CLI 导入 2 条合成标签记录并跳过 review-only 来源。
- [ ] Source file-level manifest 真实全量导入与映射（当前仅合成 JSONL fixture）。
- [ ] GeoSite / GeoIP parser、normalizer、去重与冲突处理。
- [ ] 生产级数据库快照、质量报告和 Rules 下游接口。

## 文档入口

- 开发规划：DEVELOPMENT_PLAN.md
- 开发日志：DEVELOPMENT_LOG.md
- 输入 Manifest Schema：docs/DATABASE_INPUT_MANIFEST_SCHEMA.md
- 统一数据模型：docs/DATA_MODEL.md
- GeoSite 标签索引：docs/GEOSITE_LABEL_INDEX.md
- 数据处理流水线：docs/PIPELINE.md

当前尚无正式数据库产物。测试中的 DB-IP 公开样例是合成数据，不代表真实数据分发已经获准；所有来源仍受 Source 许可状态约束。
