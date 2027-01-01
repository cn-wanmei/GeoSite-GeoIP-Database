# sing-geosite SRS 解码与规则导入

## 固定输入
- Source 仓库固定 commit：\`01ee1ce13b483a5b9c0458e11b367379bab6fc39\`
- stable 上游 commit：\`5bc9041258ec02e28d4a92d26524bdb3cbb3097f\`，2,032 个 SRS。
- unstable 上游 commit：\`8faf00604aab4e74f42767c5d8a221d75e1c47c6\`，2,032 个 SRS。
- 两个分支文件路径集合相同但内容 blob SHA 不同，必须作为独立快照保留。
- 许可证：GPL-3.0-or-later 文本已保全，但对两个无父提交数据快照的适用范围未获单独确认，Source 当前 `license_status=review`，保持隔离、不得进入公开分发（旧「已批准」表述已作废）。

## 解码方法
不自行猜测 SRS 二进制布局。使用固定 sing-box 源码 commit \`6ce13cc0689d78a035b90d350103a7a5ac3f592c\` 构建官方 CLI，通过 \`sing-box rule-set decompile\` 解码。官方实现调用 \`common/srs.Read(reader, true)\`，恢复 domain matcher 的 domain/domain_suffix 内容。参考：
- \`cmd/sing-box/cmd_rule_set_decompile.go\`
- \`common/srs/binary.go\`
- [sing-box rule-set source format](https://sing-box.sagernet.org/en/docs/configuration/rule-set/source-format/)

## 数据完整性与语义保留
每个 SRS 文件先与 Source manifest 对照文件集合、size、SHA256 和 Git blob SHA。解码后支持 domain、domain_suffix、domain_keyword、domain_regex；保留基础标签、属性变体、rule-set version、logical mode/path/invert、default invert 和 provenance。发现 IP/进程等非域名字段时失败关闭，不静默丢弃。

## 公开发布门禁
所有记录固定 \`public_export_allowed=false\`。该阶段只解码和结构化，不做 stable/unstable 语义合并，不做跨源去重，也不生成客户端订阅。若官方 decompiler 遇到不支持的 AdGuardDomain 结构，整个快照任务失败并保留错误证据，不跳过文件。

> 文档治理（2027-01-02）：本文件由 `docs/SING_GEBSITE_SRS_PARSER.md` 更名而来（修正 GEBSITE 拼写），并更正上文许可证状态表述；历史日志中的旧路径为当时记录。
