# GeoSite v2fly include provenance 独立复核

- 固定来源 commit：a54b319844636541ebe75d7b0d35cf390cd631a6
- 扫描物化记录引用：142726
- origin provenance 校验：134333
- include edge 引用校验：149320
- 去重 include edges：1834
- 重新计算来源文件 hash：1568
- 每条 include_record_id 均回查原始文件/行号，确认 include target 和 attributes。
- 每条 origin source_record_id 均回查 raw_line、matcher type/value 和 rule_attributes。
- 每条 include 链均验证连续性、无循环、终点标签与 origin_label 一致，并重新应用 include attribute filter。
- 仅验证来源 lineage；不批准映射、不执行规则合并、不开放 public export。
