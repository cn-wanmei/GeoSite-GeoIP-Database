# v2fly GeoSite 规则内容解析器 1.0.0

## 范围
针对 Source 已归档的 v2fly/domain-list-community MIT 固定快照：
- 上游 commit：\`a54b319844636541ebe75d7b0d35cf390cd631a6\`
- 文件数：1,572
- Source manifest：\`sources/geosite/v2fly/domain-list-community/UPSTREAM_MANIFEST.json\`

## 解析规则
- 默认无前缀行按 \`domain\` 保存。
- 显式支持 \`full:\`、\`domain:\`、\`keyword:\`、\`regexp:\`。
- \`include:\` 保留为独立 include-reference，本阶段不展开。
- \`@cn\`、\`@ads\` 等属性原样保留。
- 空行和注释不生成记录；无法识别的尾随 token 失败关闭。

## 完整性与 provenance
每个文件必须匹配 Source manifest 的文件集合、size、SHA256 和 Git blob SHA。每条规则保留源标签、文件路径、原始行号、原始行、上游 commit、Git blob SHA、内容 SHA256 和 MIT 许可证据 URL。

## 安全边界
所有输出固定 \`public_export_allowed=false\`。本阶段不展开 include、不做跨源去重/语义映射、不生成客户端规则。解析成功不等于生产 Database snapshot 或 Rules 发布批准。

## 执行
GitHub Actions：\`.github/workflows/parse-v2fly-geosite.yml\`。工作流下载固定上游 commit，并读取 Source 固定 commit 的 UPSTREAM_MANIFEST，执行 1,572 文件完整性核验、解析、Schema 校验和 artifact 上传。


## 全量验收结果
- Run 52982610604：success。
- 1,572 个文件完整性校验通过；43,754 条规则记录通过 Schema 校验。
- 规则类型：domain 38,845、full 2,910、include 1,836、regexp 163。
- Artifact 18337372167（1,088,671 bytes），SHA256：\`489f291e09b8a5b36b771cdb6f2151c219db71ba8c6070518e0c7c62cd6e8fce\`。
- include 尚未展开；所有记录公开导出关闭。

> 文档治理（2027-01-02）：本文件由 `docs/V2FLY_GEBSITE_PARSER.md` 更名而来（修正 GEBSITE 拼写），内容除本注记外不变；历史日志中的旧路径为当时记录。
