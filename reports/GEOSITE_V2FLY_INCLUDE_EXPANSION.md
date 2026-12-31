# v2fly GeoSite include 依赖与展开验收报告

- 上游仓库：v2fly/domain-list-community
- 固定 commit：a54b319844636541ebe75d7b0d35cf390cd631a6
- Source 固定 commit：01ee1ce13b483a5b9c0458e11b367379bab6fc39
- CI：Run 52985766736，success；72/72 tests。

## 依赖图
| 指标 | 数值 |
|---|---:|
| 标签节点 | 1,572 |
| include 边 | 1,836 |
| 缺失目标 | 0 |
| 循环分量 | 0 |
| 自环 | 0 |

## 选择性展开
上游 README 明确 include 属性用于筛选：所有正属性必须存在，所有 @-负属性必须不存在；这些属性不会追加到被引入规则。

| 指标 | 数值 |
|---|---:|
| 原始规则记录（不含 include） | 41,918 |
| include 引用 | 1,836 |
| 展开贡献 | 125,286 |
| 按目标标签去重后的语义贡献数 | 122,085 |
| 重复贡献 | 3,201 |

每条展开贡献保留原始 record_id、source snapshot、原始行和 include chain。重复贡献仍保留，不做静默去重。所有记录 public_export_allowed=false。

Artifact：18337099156，9,834,574 bytes，expires 2027-03-31。
