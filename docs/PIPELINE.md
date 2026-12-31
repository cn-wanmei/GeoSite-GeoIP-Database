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
