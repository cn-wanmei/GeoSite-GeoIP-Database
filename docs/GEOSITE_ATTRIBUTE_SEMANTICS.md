# GeoSite 属性语义与来源保真规范

版本：1.0.0
状态：强制数据模型规范；跨来源映射批准仍关闭。

## 1. 属性层次必须分离

| 字段 | 来源 | 含义 | 是否可直接等同 |
|---|---|---|---|
| `source_label` | 上游标签 | 来源中的原始标签名 | 否 |
| `base_label` / `target_label` | 规范化索引 | 标签基础名，不代表来源授权 alias | 否 |
| `label_attribute` | sing-geosite 标签名 | 标签级属性变体，如 `service@ads` | 不等同于规则行属性 |
| `rule_attributes` | v2fly 规则行 | 该条规则的属性集合 | 不等同于标签级属性 |
| `include_chain[].attributes` | v2fly include 指令 | include 边的属性筛选条件 | 不等同于被包含规则自身属性 |

所有字段必须保留原始值、来源记录 ID、来源文件、行号和转换版本。不得把一个层次的属性复制到另一个层次后丢弃原始字段。

## 2. sing-geosite 标签属性变体

例如 `service@ads`：
- `source_label` 保留完整标签 `service@ads`。
- `base_label` 为 `service`。
- `label_attribute` 为 `ads`。
- 不允许把它静默改名为基础标签 `service`，也不允许把属性从标签名中删除。

## 3. v2fly 规则行属性

例如 `full:example.com @ads`：
- `target_label` 为规则所属标签。
- `rule_attributes` 为该规则行属性集合。
- 同一标签中不同属性的规则必须保持可区分；不得因 matcher/value 相同而丢失属性差异。

## 4. Include 属性过滤

include directive 的属性是边上的筛选条件。扩展时，目标规则必须满足该边过滤器：
- 正向属性必须全部存在于目标规则属性集合。
- 以 `-` 开头的负向属性不得出现在目标规则属性集合中。
- 多级 include 必须保留每一条边的 `include_record_id`、from/to label、行号和属性过滤器。
- include 属性过滤器不能被当作目标规则的 rule_attributes；它只决定哪些规则沿该 include 边进入父标签。

## 5. 跨来源属性映射门禁

对于 `attribute-variant-to-base-label` 候选：
1. 仅选择 v2fly `rule_attributes` 中包含候选属性的规则。
2. 对照 sing 的 `label_attribute` 是否与候选属性相同。
3. 在该筛选范围内比较 matcher、value、logical_context、invert。
4. 输出必须同时保留 v2fly 原始 rule_attributes、sing 原始 label_attribute 和两侧 provenance。
5. 只生成可逆 proposal，不直接 alias、不覆盖基础标签、不合并生产数据。

对于 base-label 候选，规则行属性本身属于语义签名；属性不同即不能视为 exact-set。

## 6. 发布门禁

任何属性映射均需：
- 原始来源字段完整保留；
- include 过滤语义已复核；
- matcher 语义一致；
- 许可证状态允许；
- 客户端转换可逆且测试通过。

当前所有 mapping proposal 继续 pending，approved=0，override=0，public export=false。
