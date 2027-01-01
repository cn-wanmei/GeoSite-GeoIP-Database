# GeoSite matcher 与属性语义保真规范

版本：1.0.0
状态：实施中的强制规范；跨来源映射批准仍关闭。

## 1. 目的

不同上游使用相似字段名表达不同匹配语义。规范化必须按来源解析器区分，禁止仅按字段名称做跨来源同名映射。规则匹配语义、标签属性、规则属性、逻辑上下文、include 来源链均属于规范化规则身份的一部分。

## 2. Matcher 映射表

### 2.1 v2fly/domain-list-community

| 上游语法 | canonical matcher_type | 语义 |
|---|---|---|
| `full:<domain>` | `domain` | 完整域名匹配 |
| `domain:<domain>` | `domain_suffix` | 域名后缀匹配 |
| `keyword:<text>` | `domain_keyword` | 域名关键字匹配 |
| `regexp:<pattern>` | `domain_regex` | 域名正则匹配 |

### 2.2 sing-box / sing-geosite SRS

| SRS 解码字段 | canonical matcher_type | 语义 |
|---|---|---|
| `domain` | `domain` | 完整域名匹配 |
| `domain_suffix` | `domain_suffix` | 域名后缀匹配 |
| `domain_keyword` | `domain_keyword` | 域名关键字匹配 |
| `domain_regex` | `domain_regex` | 域名正则匹配 |

**禁止规则：** 不得将 sing-box 的 `domain` 转换为 `domain_suffix`。两个 matcher 是不同的匹配集合；相同 matcher_value 也不构成等价。

官方 sing-box 规则文档明确将 `domain` 定义为完整域名匹配，将 `domain_suffix` 定义为域名后缀匹配：
- https://sing-box.sagernet.org/en/docs/configuration/rule-set/headless-rule/
- https://sing-box.sagernet.org/en/docs/configuration/route/rule/

## 3. 规范化与比较规则

1. 先根据来源类型选择独立 matcher map；禁止使用一个不区分来源的全局映射表。
2. `domain` 与 `domain_suffix` 必须始终保持不同类型。
3. `domain_suffix` 的前导点、IDNA 转换和大小写规范化必须保留并经过独立测试；不得在规范化中丢失前导点。
4. `domain_keyword` 与 `domain_regex` 不得与域名 matcher 混比。
5. matcher 比较至少比较 `(matcher_type, matcher_value)`；完整规则比较还必须比较 `logical_context` 与 `invert`。
6. 不得把“相同字符串”当成“相同匹配行为”；不得自动把精确域名扩展为后缀匹配。

## 4. 属性语义分层

以下字段分别表达不同层次，不得静默折叠：

- `source_label` / `base_label`：来源标签及其基础标签。
- `label_attribute`：sing-geosite 来源标签的属性变体，例如 `service@ads` 中的 `ads`。
- `rule_attributes`：v2fly 规则行上的属性集合。
- `include_chain[].attributes`：v2fly include 指令上的筛选属性及其传递上下文。

规范化记录必须保留原始字段、来源记录 ID、原始行/路径和完整 include 链。未来若建立派生的统一属性视图，必须同时保存来源字段、转换规则版本、转换证据和可逆映射；不能用派生字段覆盖来源字段。

## 5. 跨来源合并门禁

跨来源候选只有在以下条件全部通过后才可进入人工批准：

- matcher 类型与值语义相同，或存在经过测试的显式可逆转换；
- rule_attributes、label_attribute 与 include 属性上下文均已解释并保留；
- logical_context、invert 和规则组合逻辑一致；
- 来源快照、文件 hash、行定位、include provenance 完整；
- 许可证证据及其适用范围明确；
- 生成客户端输出的测试证明没有扩大或缩小匹配集合。

否则保留来源隔离的独立规则。当前跨来源 auto-merge、mapping approval、override 和 public export 均保持关闭。

## 6. 本轮发现与修复

此前 canonicalizer 使用单一 TYPE_MAP，将 v2fly 的 `domain` 和 sing-box 的 `domain` 都转换为 `domain_suffix`。这违反来源语义。现已改为：
- V2FLY_TYPE_MAP：`domain -> domain_suffix`、`full -> domain`。
- SING_TYPE_MAP：`domain -> domain`、`domain_suffix -> domain_suffix`。

新增回归测试覆盖 sing exact-domain、sing suffix、v2fly domain 与 sing exact-domain 不构成 typed overlap。完整重建和新 review queue 验收以 GitHub Actions 结果为准；旧 canonical artifact 与基于旧 matcher map 生成的候选证据不得继续用于批准决策。
