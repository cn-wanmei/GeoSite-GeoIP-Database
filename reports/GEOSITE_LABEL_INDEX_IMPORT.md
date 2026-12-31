# GeoSite 全量标签元数据导入报告

日期：2026-12-31  
执行工作流：[Run 52976238093](https://github.com/cn-wanmei/GeoSite-GeoIP-Database/actions/runs/52976238093)  
结果：success，26/26 tests。  
Artifact：`geosite-label-index-full`，ID `18333947250`，287,645 bytes，保留至 2027-03-31。

## 导入范围

| 来源 | Source 固定 commit | 导入记录 |
|---|---|---:|
| v2fly/domain-list-community | `a54b319844636541ebe75d7b0d35cf390cd631a6` | 1,572 |
| sing-geosite stable | `5bc9041258ec02e28d4a92d26524bdb3cbb3097f` | 2,032 |
| sing-geosite unstable | `8faf00604aab4e74f42767c5d8a221d75e1c47c6` | 2,032 |
| **合计** | | **5,636** |

Source 不可变清单目录：[manifests/generated/geosite](https://github.com/cn-wanmei/GeoSite-GeoIP-Source/tree/main/manifests/generated/geosite)。

## 记录构成

| 类型 | 数量 |
|---|---:|
| base-label | 4,710 |
| attribute-variant | 926 |
| **合计** | **5,636** |

所有记录均保留 source_id、snapshot_id、upstream commit、source path、Git blob SHA、许可证状态与许可证据。

## 门禁核验

- content_state 全部为 `not-collected`。
- content_sha256 全部为 `null`；没有把 Git blob SHA 伪装成内容 SHA256。
- mapping.status 全部为 `unmapped`；未根据同名字符串擅自建立语义等价关系。
- public_export_allowed 全部为 `false`。
- 仅导入 v2fly、sing stable、sing unstable 三类支持来源；其他数据类型不转成 GeoSite 标签。
- SRS 二进制内容未解析，v2fly 域名规则内容未解析。

## 当前结论

本报告证明 Source file-level manifest 已被 Database 实际读取并生成完整的 5,636 条 metadata-only 标签索引。它不是生产域名规则数据库，不代表规则内容已导入、去重、分类或获准公开分发。

后续顺序：MetaCubeX generator-config-key 依赖审查 → v2fly/SRS 内容解析 → 规则语义映射和冲突审查 → 许可义务验证 → Rules handoff。
