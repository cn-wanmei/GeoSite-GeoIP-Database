# GeoSite disjoint 映射候选并行决策分组报告 001

- 日期：2027-01-01
- 输入：批次 002 的 100 份来源级技术证据
- 基础报告：reports/GEOSITE_DISJOINT_REVIEW_BATCH_002.md
- 范围：只做结构/语义风险分组，不批准 mapping，不创建 override，不开放公开导出。

## 分组结论

| 分组 | 候选数 | 定义 | 下一步 |
|---|---:|---|---|
| 完整 matcher/value 集合一致 | 13 | 两侧规则数量相同，(matcher_type, matcher_value) 集合完全一致 | 优先并行核验属性、label 语义、include chain 与许可证 |
| 部分 matcher/value 一致 | 4 | 有一部分完全一致，但存在 matcher 或规则集合差异 | 逐类拆分共同部分与残差，不允许整组直接映射 |
| 有同值但无 typed matcher 重叠 | 77 | matcher_value 有交集，但 (matcher_type, matcher_value) 交集为 0 | 不得按值相同直接映射；需要按 matcher 语义差异分组 |
| 无 matcher_value 重叠 | 6 | 两侧规则值没有交集 | 暂无直接映射证据；评估拒绝候选或作为独立标签保留 |

统计核对：
- 100 项中 94 项存在至少一个相同 matcher_value；6 项无值重叠。
- 跨源同值重叠累计 1,182 项；其中 matcher 类型和值完全相同的重叠累计 570 项。
- 13 项完整一致共 136 条完全匹配规则；4 项部分一致共 434 条完全匹配规则。
- 77 项存在同值但 matcher 类型不一致，累计 612 个值重叠未形成 typed matcher 重叠。
- 所有统计均来自 100 份逐项证据，不是抽样推断。

## 第一组：完整 matcher/value 集合一致（13 项）

- adjust（4/4）
- aws-cn（28/28）
- bytedance-ai-!cn（7/7）
- category-httpdns-cn（49/49）
- clearbit（3/3）
- cloudflare-cn（19/19）
- ctexcel（5/5）
- dola（4/4）
- ogury（3/3）
- openx（5/5）
- segment（4/4）
- supersonic（4/4）
- webnovel（1/1）

注意：完整 matcher/value 一致仅代表规则表达式集合一致，不代表规则属性、标签含义、include provenance 或许可证义务一致。例如 adjust、aws-cn、bytedance-ai-!cn 等证据仍需核验 v2fly rule_attributes 与 sing label_attribute 的差异；不能直接批准。

## 第二组：部分 matcher/value 一致（4 项）

- alibabacloud：13 条同值，9 条 typed matcher 完全一致。
- category-cn-expat：v2fly 394 条、sing 392 条；392 条同值，383 条 typed matcher 完全一致；include provenance 引用 394 条。
- category-ntp-cn：23 条同值，仅 4 条 typed matcher 完全一致。
- tiktok：44 条同值，38 条 typed matcher 完全一致。

这些候选必须拆出完全一致子集和不一致残差，不能以总体重叠率替代逐条处置。

## 第三组：有同值但无 typed matcher 重叠（77 项）

apple-pki@cn、apple-podcasts@cn、avito@ads、avito@telemetry、bilibili-cdn@!cn、carrotquest@ads、category-ai-!cn@ads、category-ai-!cn@telemetry、category-ai-chat-!cn@ads、category-ai-chat-!cn@telemetry、category-ecommerce-ru@ads、category-ecommerce-ru@telemetry、category-ecommerce@telemetry、category-game-platforms-download@cn、category-netdisk-!cn@ads、category-netdisk-!cn@telemetry、category-orgs@telemetry、category-retail-ru@ads、category-retail-ru@telemetry、category-social-media-!cn@telemetry、category-speedtest@!cn、disney@ads、disney@telemetry、entrust@cn、firebase@cn、firebase@telemetry、fqnovel@ads、fqnovel@telemetry、github-copilot@telemetry、gog@cn、google-trust-services@cn、google@!cn、google@telemetry、googlefcm@!cn、hetzner@ads、hetzner@telemetry、kontur@ads、kontur@telemetry、kuaishou@telemetry、microsoft-dev@telemetry、mindbox@telemetry、mozilla@ads、mozilla@telemetry、oneplus@!cn、openai@ads、openai@telemetry、openjsfoundation@cn、oppo@!cn、osu@telemetry、ozon@ads、ozon@telemetry、peppy@telemetry、picacg@ads、pikpak@ads、pikpak@telemetry、rostelecom@ads、rostelecom@telemetry、spotify@ads、thelinuxfoundation@cn、twitter@telemetry、vk@telemetry、wildberries@ads、wildberries@telemetry、wordpress@telemetry、x5@ads、x5@telemetry、x@telemetry、adobe-activation、apple-intelligence、apple-pki、chinapower、google-scholar、googlefcm、hamivideo、osu、rsshub-3rd、test。

代表性证据已确认：apple-pki@cn 与 google@telemetry 的 v2fly matcher 为 domain，sing matcher 为 domain_suffix；两侧值相同，但 matcher 行为不等价。该例不能替代其余 75 项逐项 matcher 检查。

## 第四组：无 matcher_value 重叠（6 项）

- google-registry-tld（20/20）
- tld-!cn（817/817，include provenance 引用 31 条）
- tld-cn（48/48）
- tld-opennic（28/28）
- tld-ru（11/11）
- tor（3/3）

这些候选没有直接值映射依据；应评估为拒绝直接 alias、独立保留，或检查是否需要更高层的派生/分类关系。

## 统一阻断项

1. sing-geosite 数据快照与独立 GPL-3.0-or-later LICENSE commit 的许可适用范围仍需确认。
2. rule_attributes 与 label_attribute 不一致时，不允许把标签属性隐式折叠。
3. domain、domain_suffix、domain_regex 等 matcher 不可因 matcher_value 相同而视为同义。
4. include chain 必须保留；category-cn-expat 的 include 引用尤其需要核查。
5. 所有 110 项仍为 pending；approved 0；override 0；生产 canonical merge 0；public export false。

## 下一阶段并行执行顺序

- 批次 A：13 项完整 typed matcher 集合，逐项并行检查 attributes、label scope、include chain、许可证。
- 批次 B：4 项部分重叠，按规则集合拆分共同子集与残差。
- 批次 C：77 项 matcher 类型不一致，按 matcher 转换关系聚类，不再按服务名串行。
- 批次 D：6 项无值重叠，集中作出拒绝直接映射/保留独立标签的判断。
- 任何一组只有在语义与许可证证据完整后，才可进入批准；否则维持 pending。


## 第二道门禁：17 项存在 typed matcher 重叠候选的属性核验

对 13 项完整 matcher/value 集合和 4 项部分集合进一步读取逐条证据后，发现 **17 项的 v2fly rule_attributes 均非空，而 sing label_attribute 均为空**。因此即使 matcher/value 集合完全一致，也不能据此认定属性语义一致或批准直接映射。

| 候选 | v2fly matcher 分布 | sing matcher 分布 | v2fly rule_attributes | sing label_attribute | include 链 |
|---|---|---|---|---|---:|
| adjust | domain_suffix 4 | domain_suffix 4 | ads | 空 | 0 |
| aws-cn | domain_regex 2 + domain_suffix 26 | 相同 | cn | 空 | 0 |
| bytedance-ai-!cn | domain_suffix 7 | domain_suffix 7 | !cn | 空 | 4 |
| category-httpdns-cn | domain_suffix 49 | domain_suffix 49 | ads | 空 | 0 |
| clearbit | domain_suffix 3 | domain_suffix 3 | ads | 空 | 0 |
| cloudflare-cn | domain_suffix 19 | domain_suffix 19 | cn, telemetry | 空 | 0 |
| ctexcel | domain_suffix 5 | domain_suffix 5 | !cn | 空 | 0 |
| dola | domain_suffix 4 | domain_suffix 4 | !cn | 空 | 0 |
| ogury | domain_suffix 3 | domain_suffix 3 | ads | 空 | 0 |
| openx | domain_suffix 5 | domain_suffix 5 | ads | 空 | 0 |
| segment | domain_suffix 4 | domain_suffix 4 | ads | 空 | 0 |
| supersonic | domain_suffix 4 | domain_suffix 4 | ads | 空 | 0 |
| webnovel | domain_suffix 1 | domain_suffix 1 | !cn | 空 | 0 |
| alibabacloud | domain 4 + domain_suffix 9 | domain_suffix 13 | !cn, cn | 空 | 0 |
| category-cn-expat | domain 10 + domain_suffix 384 | domain_suffix 392 | !cn, ads, telemetry | 空 | 394 |
| category-ntp-cn | domain 19 + domain_suffix 4 | domain_suffix 23 | cn | 空 | 0 |
| tiktok | domain 6 + domain_suffix 38 | domain_suffix 44 | !cn, ads, telemetry | 空 | 0 |

### 当前决策
- 13 项完整 typed matcher/value 集合：仅通过 matcher/value 层，未通过 attribute 层；不批准直接映射。
- 4 项部分集合：matcher 残差和 attribute 差异并存；需要拆分共同规则与残差。
- 其余 77 项仍按 matcher 类型差异分组；6 项无值重叠不具备直接映射基础。
- sing-geosite GPL-3.0-or-later 许可证仍需确认对固定数据快照的适用范围。故本轮 100 项均不批准，全部保留 pending。
