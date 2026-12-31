# GeoSite 跨来源精确候选审计报告

CI：Run 52988083320，success；86/86 tests。

## 标签覆盖

| 指标 | 数量 |
|---|---:|
| v2fly 标签节点 | 1,572 |
| sing-geosite 标签节点 | 2,032 |
| 同名标签 | 1,569 |
| v2fly 独有 | 3 |
| sing 独有属性变体 | 463 |

v2fly 独有标签：kingdee、nfnews、xinhua。sing-geosite 的 463 个独有标签全部是属性变体，没有额外的 sing-only base label。

## 精确规则候选重叠

| 指标 | 数量 |
|---|---:|
| exact candidate groups | 102,193 |
| 涉及标签 | 1,536 |
| domain_suffix | 101,862 |
| domain_regex | 331 |

候选重叠约占 v2fly canonical family 的 83.71%，约占 sing canonical family 的 79.21%。

候选最多的标签：
| 标签 | 精确候选数 |
|---|---:|
| geolocation-!cn | 23,566 |
| cn | 8,092 |
| geolocation-cn | 8,091 |
| category-companies | 7,102 |
| category-porn | 6,654 |
| category-entertainment | 1,836 |
| category-media | 1,564 |
| category-ip-geo-detect | 1,538 |
| apple | 1,367 |
| category-finance | 1,240 |

候选签名要求目标标签、matcher 类型和值、label attribute、rule attributes、logical context 和 invert 全部相同。精确匹配只说明规则内容候选相同，不证明两个来源许可证相同，也不意味着来源可互相替代。

**处理结论：**102,193 组候选不自动合并；保留 v2fly/sing 两个来源族与 provenance，等待逐标签映射、许可证和语义审查。所有记录 public_export_allowed=false。


## 属性变体候选对照

sing-geosite 的 463 个 base@attribute 标签均能找到 v2fly 对应基础标签。将 v2fly 基础标签中包含指定属性的规则，与 sing 对应属性变体规则比较：

| 指标 | 数量 |
|---|---:|
| v2fly base/attribute 组合 | 484 |
| sing attribute variants | 463 |
| 两侧都有规则的组合 | 463 |
| v2fly-only 组合 | 21 |
| sing-only 组合 | 0 |
| v2fly filtered rule signatures | 13,010 |
| sing attribute-variant rule signatures | 10,224 |
| 精确重叠 | 7,028 |
| v2fly-only rules | 5,982 |
| sing-only rules | 3,196 |

精确重叠 matcher：domain_suffix 7,001，domain_regex 27。

这些差异说明属性变体不能仅凭名称映射就直接覆盖：必须保留两侧独有规则，并进入差异审查。
