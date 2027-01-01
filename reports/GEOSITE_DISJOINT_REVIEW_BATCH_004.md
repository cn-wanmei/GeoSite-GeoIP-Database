# GeoSite disjoint 映射候选并行来源审查批次 003

- 审查日期：2027-01-01
- 输入 Artifact：18390642608（Workflow Run 53112571019）
- canonical JSONL SHA256：89defd3d9ab847f419b9519f3142fbd89b7866de0c847006510c484cc1967d48
- 修复 matcher 语义后的 disjoint 候选：24 项；本批全部并行核验：24 项。
- canonical 规则记录：v2fly 1545 条 + sing 1543 条 = 3088 条。
- 去重 Source 原始文件快照：112 个；全部重新计算文件大小、SHA256、Git blob SHA，并与 Source manifest 和 canonical snapshot 三方比对。
- include provenance 链引用：429 条；同值重叠累计 616 项；matcher 类型和值完全相同的重叠累计 616 项。
- sing 数据 commit 与独立 GPL-3.0-or-later LICENSE commit 分开记录；许可证文件证据已核对，但不自动推定历史快照的法律适用范围。
- 本批全部候选保持 pending；批准 0；override 0；公开导出关闭。技术核验完成不代表规则语义等价或许可审批通过。

## 候选核验清单

| 队列位置 | 候选标签 | v2fly | sing | 同值重叠 | 完全 matcher 重叠 | include 链 | 证据 |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | adjust | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence-v3/adjust.json |
| 2 | alibabacloud | 13 | 13 | 13 | 13 | 0 | reports/geosite-mapping-review-evidence-v3/alibabacloud.json |
| 3 | apple-pki | 8 | 8 | 8 | 8 | 0 | reports/geosite-mapping-review-evidence-v3/apple-pki.json |
| 4 | aws-cn | 28 | 28 | 28 | 28 | 0 | reports/geosite-mapping-review-evidence-v3/aws-cn.json |
| 5 | bytedance-ai-!cn | 7 | 7 | 7 | 7 | 4 | reports/geosite-mapping-review-evidence-v3/bytedance-ai-not-cn.json |
| 6 | category-cn-expat | 394 | 392 | 392 | 392 | 394 | reports/geosite-mapping-review-evidence-v3/category-cn-expat.json |
| 7 | category-httpdns-cn | 49 | 49 | 49 | 49 | 0 | reports/geosite-mapping-review-evidence-v3/category-httpdns-cn.json |
| 8 | category-ntp-cn | 23 | 23 | 23 | 23 | 0 | reports/geosite-mapping-review-evidence-v3/category-ntp-cn.json |
| 9 | clearbit | 3 | 3 | 3 | 3 | 0 | reports/geosite-mapping-review-evidence-v3/clearbit.json |
| 10 | cloudflare-cn | 19 | 19 | 19 | 19 | 0 | reports/geosite-mapping-review-evidence-v3/cloudflare-cn.json |
| 11 | ctexcel | 5 | 5 | 5 | 5 | 0 | reports/geosite-mapping-review-evidence-v3/ctexcel.json |
| 12 | dola | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence-v3/dola.json |
| 13 | google-registry-tld | 20 | 20 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence-v3/google-registry-tld.json |
| 14 | ogury | 3 | 3 | 3 | 3 | 0 | reports/geosite-mapping-review-evidence-v3/ogury.json |
| 15 | openx | 5 | 5 | 5 | 5 | 0 | reports/geosite-mapping-review-evidence-v3/openx.json |
| 16 | segment | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence-v3/segment.json |
| 17 | supersonic | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence-v3/supersonic.json |
| 18 | tiktok | 44 | 44 | 44 | 44 | 0 | reports/geosite-mapping-review-evidence-v3/tiktok.json |
| 19 | tld-!cn | 817 | 817 | 0 | 0 | 31 | reports/geosite-mapping-review-evidence-v3/tld-not-cn.json |
| 20 | tld-cn | 48 | 48 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence-v3/tld-cn.json |
| 21 | tld-opennic | 28 | 28 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence-v3/tld-opennic.json |
| 22 | tld-ru | 11 | 11 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence-v3/tld-ru.json |
| 23 | tor | 3 | 3 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence-v3/tor.json |
| 24 | webnovel | 1 | 1 | 1 | 1 | 0 | reports/geosite-mapping-review-evidence-v3/webnovel.json |

## 审查边界与后续

1. 使用完整 canonical JSONL，不使用 queue samples 代替完整规则。
2. 对每个唯一来源文件重新计算 SHA256、Git blob SHA 和大小，与 Source 固定 commit manifest 及 canonical snapshot 三方校验；任何不一致会令工作流失败。
3. matcher 类型和值分别比较；保留属性、logical context、全部 canonical IDs 和 include provenance。
4. sing 数据 commit 与许可证 commit 分开记录；正式批准仍需人工语义审查和许可证适用范围确认。
5. 不修改生产 canonical database，不生成 Rules 分发文件，不开放 public export。

## CI

本报告由 GitHub Actions 并行审查工作流生成；最终 run 状态与提交 SHA 记录在根目录 DEVELOPMENT_LOG.md。
