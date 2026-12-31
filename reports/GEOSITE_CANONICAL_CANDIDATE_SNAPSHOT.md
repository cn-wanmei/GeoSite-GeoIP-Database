# GeoSite canonical candidate snapshot 报告

- CI：Run 52988083320，success；86/86 tests。
- 固定输入：v2fly commit a54b319844636541ebe75d7b0d35cf390cd631a6；sing stable 5bc9041258ec02e28d4a92d26524bdb3cbb3097f；sing unstable 8faf00604aab4e74f42767c5d8a221d75e1c47c6。

| 指标 | 数值 |
|---|---:|
| v2fly include-expanded contributions | 125,286 |
| sing stable + unstable parsed records | 258,044 |
| 输入记录合计 | 383,330 |
| canonical candidates | 251,107 |
| 合并重复贡献 | 132,223 |
| snapshot references | 380,255 |
| provenance references | 383,330 |
| v2fly canonical family | 122,085 |
| sing canonical family | 129,022 |

v2fly 和 sing 保持来源族隔离。stable/unstable 相同语义规则合并时，保留两套独立 snapshot references。所有候选 public_export_allowed=false。

Artifact：18339097419，22,226,890 bytes，SHA256 digest c71e82739daed3dc5cc8eef2d63137303c60155aa6e94ae4b1063eb2a9c1deed，expires 2027-03-31。
