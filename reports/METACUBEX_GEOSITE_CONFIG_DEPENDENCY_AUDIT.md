# MetaCubeX GeoSite generator config 依赖审计结果

- 固定 commit：1c2632157e3aa3e80c66d0ac74a9bc620a61e18d
- CI：Run 52986406816，success；74/74 tests。

| 指标 | 数值 |
|---|---:|
| YAML 配置文件 | 2 |
| 配置键定义 | 36 |
| 唯一配置键 | 34 |
| 两文件重名键 | 2（cn、biliintl） |
| generator config include edges | 4 |
| unresolved includes | 0 |
| 有效许可证状态 approved | 29 |
| 有效许可证状态 review | 7 |

36 个 generator-config-key 元数据记录已通过 GeoSite label index Schema/validator。配置自身 GPL-3.0 不会覆盖第三方输入许可证；review 状态沿 include 依赖传递。所有配置键 public_export_allowed=false。

Artifact：18338861971，5,386 bytes，expires 2027-03-31。
