# 数据处理流水线

```text
Source manifest
    ↓ 固定输入版本与授权门禁
Ingestion
    ↓ 原始格式解析
Parsing
    ↓ 规范化与结构校验
Normalization
    ↓ 精确去重并保留来源
Deduplication
    ↓ 合并、补充、分类
Enrichment / Classification
    ↓ 冲突识别与人工修正
Conflict Review / Overrides
    ↓ 质量审计
Validation & Reports
    ↓
Versioned Database Snapshot + Manifest
    ↓
Rules
```

## 失败保护

所有阶段输出到临时构建目录。阶段失败、强制校验失败或授权门禁失败时，构建标记为失败，不替换最后有效数据库版本。

## 可复现性

每次构建记录 Source manifest、schema 版本、处理配置版本、工具版本和构建时间。相同固定输入与配置应产生可解释且可比较的结果。


## 许可义务传递

Ingestion 阶段必须同时读取 Source Catalog 与 file-level manifest；Parsing / Normalization / Deduplication 不得丢弃 source snapshot、content hash、record locator 或 obligation references。Database snapshot manifest 应列出全部输入来源和许可义务，并生成机器可检查的 obligation coverage report。任何未解析的义务、来源状态 review/restricted/blocked、或 provenance 缺失，都必须阻断默认公开构建，而不是只产生 warning。


## 自动化 Manifest / 许可门禁（Schema 1.0.0）

- Schema：schemas/database-input-manifest.schema.json。
- 校验器：tools/validate_database_manifest.py，先执行 JSON Schema Draft 2020-12 校验，再执行跨对象语义校验。
- 单元测试：python -m unittest discover -s tests -v。
- 本地校验示例：python tools/validate_database_manifest.py tests/fixtures/database_manifest_internal_review.json。
- CI：.github/workflows/validate-database-manifest.yml，在 schema、工具、测试或依赖变更时执行。
- 公开构建不仅检查 snapshot 许可状态和公开分发开关，还要求每个 obligation coverage 存在、状态非 pending 且具有 evidence_ref。
- 每条记录必须携带其来源快照的全部 obligation IDs，防止去重或合并时静默丢弃许可义务。

当前仅有合成 fixture；CI 结果以 GitHub Actions 实际运行记录为准。DB-IP fixture 的履约证据路径是测试数据，不可作为真实客户端或网页已完成履约的证明。

## GeoSite 标签元数据索引阶段（新增）

在规则内容 Parsing 前新增 Label Index Ingestion：从 Source file-level manifests 读取固定版本文件路径、Git blob SHA、许可状态和 provenance，建立 metadata-only 标签索引。此阶段只登记标签名称、属性变体和 generator-config-key，不声称已下载或解析规则内容。

- Schema：`schemas/geosite-label-index.schema.json`。
- Validator：`tools/validate_geosite_label_index.py`。
- CLI：`python tools/validate_geosite_label_index.py tests/fixtures/geosite_label_index.json`。
- 所有记录 `public_export_allowed=false`；标签目录不能直接作为 Rules 分发输入。
- 下一阶段再实现 Source manifest ingestion，验证索引记录中的 source_id、commit、path、blob SHA 和 license status 与 Source 实际清单一致。



## Source GeoSite file-level manifest ingestion（初版）

- 工具：`tools/import_source_geosite_labels.py`。
- 输入为 Source `build_file_manifest.py` 生成的 JSONL；输出通过 `geosite-label-index.schema.json` 与语义 validator。
- 目前只解析文件路径命名：v2fly `data/<label>` 与 sing-geosite `geosite-<label>[@attribute].srs`。不解析 SRS 二进制内容。
- 未支持的 GeoSite source_id 会明确输出 SKIP；不将 review 来源或 generator-config 自动转成基础标签。
- approved-with-obligations 缺少稳定 obligation IDs 时失败关闭；内容未采集时不填充内容 SHA256。
- CI 已运行 CLI，导入 2 条支持记录并跳过 1 条 xishang review fixture；Source 已发布不可变 commit-scoped Raw JSONL；Database Run 52976238093 已实际导入 5,636 条标签元数据（v2fly 1,572、sing stable 2,032、sing unstable 2,032），并生成 artifact 18333947250。仍未解析域名规则内容，所有内容 SHA256 为空，公开导出关闭。
