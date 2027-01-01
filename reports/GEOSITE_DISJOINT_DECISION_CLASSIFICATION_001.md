# GeoSite disjoint 110 项 matcher/attribute 自动分组报告

- 范围：全部 110 份已持久化 disjoint 证据；只做自动分组，不修改任何候选状态。
- 证据文件数：110；唯一 mapping_id：110。
- 完全相同的 (matcher_type, matcher_value) 重叠总数：570；同 matcher_value 重叠总数：1190。
- rule_attributes 与 label_attribute 严格集合一致候选：0。
- matcher/value 集合一致但属性集合不一致：13。
- 部分 typed matcher 重叠：4。
- 同值但无 typed matcher 重叠：78。
- 无 matcher_value 重叠：15。
- evidence 中可读取到的 license 声明计数：{'MIT': 100, 'GPL-3.0-or-later': 200}。

## 决策边界

1. 这是机器分组，不是语义或法律批准；rule_attributes 与 label_attribute 的严格集合比较只是风险筛查，不代表二者本来处于同一语义层。
2. domain、domain_suffix、domain_regex、ip_cidr 等 matcher 必须保持类型差异；值相同不能推出匹配行为相同。
3. include provenance、label scope 和 GPL-3.0-or-later 许可证适用范围仍需核验。
4. 全部候选必须保持 pending；approved 0；override 0；public export false。

## 分组明细

### A. matcher/value 与属性集合均一致（0 项）

无。

### B. matcher/value 一致但属性集合不一致（13 项）

| 候选 | v2fly | sing | typed overlap | value overlap | v2fly matcher | sing matcher | v2fly attrs | sing attrs | include |
|---|---:|---:|---:|---:|---|---|---|---|---:|
| adjust | 4 | 4 | 4 | 4 | domain_suffix | domain_suffix | ads |  | 0 |
| aws-cn | 28 | 28 | 28 | 28 | domain_regex, domain_suffix | domain_regex, domain_suffix | cn |  | 0 |
| bytedance-ai-!cn | 7 | 7 | 7 | 7 | domain_suffix | domain_suffix | !cn |  | 4 |
| category-httpdns-cn | 49 | 49 | 49 | 49 | domain_suffix | domain_suffix | ads |  | 0 |
| clearbit | 3 | 3 | 3 | 3 | domain_suffix | domain_suffix | ads |  | 0 |
| cloudflare-cn | 19 | 19 | 19 | 19 | domain_suffix | domain_suffix | cn, telemetry |  | 0 |
| ctexcel | 5 | 5 | 5 | 5 | domain_suffix | domain_suffix | !cn |  | 0 |
| dola | 4 | 4 | 4 | 4 | domain_suffix | domain_suffix | !cn |  | 0 |
| ogury | 3 | 3 | 3 | 3 | domain_suffix | domain_suffix | ads |  | 0 |
| openx | 5 | 5 | 5 | 5 | domain_suffix | domain_suffix | ads |  | 0 |
| segment | 4 | 4 | 4 | 4 | domain_suffix | domain_suffix | ads |  | 0 |
| supersonic | 4 | 4 | 4 | 4 | domain_suffix | domain_suffix | ads |  | 0 |
| webnovel | 1 | 1 | 1 | 1 | domain_suffix | domain_suffix | !cn |  | 0 |

### C. 部分 typed matcher 重叠（4 项）

| 候选 | v2fly | sing | typed overlap | value overlap | v2fly matcher | sing matcher | v2fly attrs | sing attrs | include |
|---|---:|---:|---:|---:|---|---|---|---|---:|
| alibabacloud | 13 | 13 | 9 | 13 | domain, domain_suffix | domain_suffix | !cn, cn |  | 0 |
| category-cn-expat | 394 | 392 | 383 | 392 | domain, domain_suffix | domain_suffix | !cn, ads, telemetry |  | 394 |
| category-ntp-cn | 23 | 23 | 4 | 23 | domain, domain_suffix | domain_suffix | cn |  | 0 |
| tiktok | 44 | 44 | 38 | 44 | domain, domain_suffix | domain_suffix | !cn, ads, telemetry |  | 0 |

### D. 有同值但 matcher 类型不一致（78 项）

| 候选 | v2fly | sing | typed overlap | value overlap | v2fly matcher | sing matcher | v2fly attrs | sing attrs | include |
|---|---:|---:|---:|---:|---|---|---|---|---:|
| apple-music@cn | 8 | 8 | 0 | 8 | domain | domain_suffix | cn | cn | 0 |
| apple-pki@cn | 8 | 8 | 0 | 8 | domain | domain_suffix | cn | cn | 0 |
| apple-podcasts@cn | 2 | 2 | 0 | 2 | domain | domain_suffix | cn | cn | 0 |
| avito@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 0 |
| avito@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| bilibili-cdn@!cn | 1 | 1 | 0 | 1 | domain | domain_suffix | !cn | !cn | 0 |
| carrotquest@ads | 11 | 11 | 0 | 11 | domain | domain_suffix | ads | ads | 0 |
| category-ai-!cn@ads | 6 | 6 | 0 | 6 | domain | domain_suffix | ads, telemetry | ads | 6 |
| category-ai-!cn@telemetry | 9 | 9 | 0 | 9 | domain | domain_suffix | ads, telemetry | telemetry | 9 |
| category-ai-chat-!cn@ads | 6 | 6 | 0 | 6 | domain | domain_suffix | ads, telemetry | ads | 6 |
| category-ai-chat-!cn@telemetry | 9 | 9 | 0 | 9 | domain | domain_suffix | ads, telemetry | telemetry | 9 |
| category-ecommerce-ru@ads | 34 | 34 | 0 | 34 | domain | domain_suffix | ads, telemetry | ads | 34 |
| category-ecommerce-ru@telemetry | 7 | 7 | 0 | 7 | domain | domain_suffix | ads, telemetry | telemetry | 7 |
| category-ecommerce@telemetry | 7 | 7 | 0 | 7 | domain | domain_suffix | ads, telemetry | telemetry | 7 |
| category-game-platforms-download@cn | 24 | 24 | 0 | 24 | domain | domain_suffix | cn | cn | 0 |
| category-netdisk-!cn@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 1 |
| category-netdisk-!cn@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 1 |
| category-orgs@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | telemetry | telemetry | 1 |
| category-retail-ru@ads | 3 | 3 | 0 | 3 | domain | domain_suffix | ads, telemetry | ads | 3 |
| category-retail-ru@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 1 |
| category-social-media-!cn@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | ads, telemetry | telemetry | 2 |
| category-speedtest@!cn | 1 | 1 | 0 | 1 | domain | domain_suffix | !cn | !cn | 0 |
| disney@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 0 |
| disney@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| entrust@cn | 1 | 1 | 0 | 1 | domain | domain_suffix | cn | cn | 0 |
| firebase@cn | 3 | 3 | 0 | 3 | domain | domain_suffix | cn, telemetry | cn | 0 |
| firebase@telemetry | 5 | 5 | 0 | 5 | domain | domain_suffix | cn, telemetry | telemetry | 0 |
| fqnovel@ads | 15 | 15 | 0 | 15 | domain | domain_suffix | ads, telemetry | ads | 0 |
| fqnovel@telemetry | 8 | 8 | 0 | 8 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| github-copilot@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | telemetry | telemetry | 0 |
| gog@cn | 1 | 1 | 0 | 1 | domain | domain_suffix | cn | cn | 0 |
| google-trust-services@cn | 7 | 7 | 0 | 7 | domain | domain_suffix | cn | cn | 0 |
| google@!cn | 7 | 7 | 0 | 7 | domain | domain_suffix | !cn | !cn | 7 |
| google@telemetry | 5 | 5 | 0 | 5 | domain | domain_suffix | cn, telemetry | telemetry | 5 |
| googlefcm@!cn | 7 | 7 | 0 | 7 | domain | domain_suffix | !cn | !cn | 0 |
| hetzner@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 0 |
| hetzner@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| kontur@ads | 2 | 2 | 0 | 2 | domain | domain_suffix | ads, telemetry | ads | 0 |
| kontur@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| kuaishou@telemetry | 3 | 3 | 0 | 3 | domain | domain_suffix | ads, telemetry | telemetry | 1 |
| microsoft-dev@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | telemetry | telemetry | 0 |
| mindbox@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| mozilla@ads | 2 | 2 | 0 | 2 | domain | domain_suffix | ads | ads | 0 |
| mozilla@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | telemetry | telemetry | 0 |
| oneplus@!cn | 1 | 1 | 0 | 1 | domain | domain_suffix | !cn | !cn | 0 |
| openai@ads | 6 | 6 | 0 | 6 | domain | domain_suffix | ads, telemetry | ads | 0 |
| openai@telemetry | 5 | 5 | 0 | 5 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| openjsfoundation@cn | 1 | 1 | 0 | 1 | domain | domain_suffix | cn | cn | 1 |
| oppo@!cn | 1 | 1 | 0 | 1 | domain | domain_suffix | !cn | !cn | 1 |
| osu@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | telemetry | telemetry | 0 |
| ozon@ads | 18 | 18 | 0 | 18 | domain | domain_suffix | ads, telemetry | ads | 0 |
| ozon@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| peppy@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | telemetry | telemetry | 1 |
| picacg@ads | 2 | 2 | 0 | 2 | domain | domain_suffix | ads | ads | 0 |
| pikpak@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 0 |
| pikpak@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| rostelecom@ads | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | ads | 0 |
| rostelecom@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| spotify@ads | 3 | 3 | 0 | 3 | domain | domain_suffix | ads | ads | 0 |
| thelinuxfoundation@cn | 1 | 1 | 0 | 1 | domain | domain_suffix | cn | cn | 1 |
| twitter@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| vk@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| wildberries@ads | 15 | 15 | 0 | 15 | domain | domain_suffix | ads, telemetry | ads | 0 |
| wildberries@telemetry | 5 | 5 | 0 | 5 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| wordpress@telemetry | 2 | 2 | 0 | 2 | domain | domain_suffix | telemetry | telemetry | 0 |
| x5@ads | 3 | 3 | 0 | 3 | domain | domain_suffix | ads, telemetry | ads | 0 |
| x5@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 0 |
| x@telemetry | 1 | 1 | 0 | 1 | domain | domain_suffix | ads, telemetry | telemetry | 1 |
| adobe-activation | 134 | 134 | 0 | 134 | domain | domain_suffix |  |  | 0 |
| apple-intelligence | 5 | 5 | 0 | 5 | domain | domain_suffix |  |  | 0 |
| apple-pki | 8 | 8 | 0 | 8 | domain | domain_suffix | cn |  | 0 |
| chinapower | 1 | 1 | 0 | 1 | domain | domain_suffix |  |  | 0 |
| google-scholar | 76 | 76 | 0 | 76 | domain | domain_suffix |  |  | 0 |
| googlefcm | 12 | 12 | 0 | 12 | domain | domain_suffix | !cn |  | 0 |
| hamivideo | 19 | 19 | 0 | 19 | domain | domain_suffix |  |  | 0 |
| osu | 9 | 9 | 0 | 9 | domain | domain_suffix | telemetry |  | 0 |
| rsshub-3rd | 19 | 19 | 0 | 19 | domain | domain_suffix |  |  | 0 |
| test | 1 | 1 | 0 | 1 | domain | domain_suffix |  |  | 0 |

### E. 无 matcher_value 重叠（15 项）

| 候选 | v2fly | sing | typed overlap | value overlap | v2fly matcher | sing matcher | v2fly attrs | sing attrs | include |
|---|---:|---:|---:|---:|---|---|---|---|---:|
| acfun@ads | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| acfun@telemetry | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| alibaba@cn | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| alibabacloud@cn | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| alphabet@!cn | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| alphabet@telemetry | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| label-map-candidate:4c7f6c74716d5968e0fc9076211255199e88bf4dcbee817c5119111879fb8757 | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| label-map-candidate:b53e536bd792a0767fb37c547f7698563a8220df60c141f61be9534860cee314 | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| label-map-candidate:725733d8ce3ca575231dba7b8ba51711d7f88343eb310b035969bcb6d28a60e7 | 0 | 0 | 0 | 0 |  |  |  |  | 0 |
| google-registry-tld | 20 | 20 | 0 | 0 | domain_suffix | domain_suffix |  |  | 0 |
| tld-!cn | 817 | 817 | 0 | 0 | domain_suffix | domain_suffix |  |  | 31 |
| tld-cn | 48 | 48 | 0 | 0 | domain_suffix | domain_suffix |  |  | 0 |
| tld-opennic | 28 | 28 | 0 | 0 | domain_suffix | domain_suffix |  |  | 0 |
| tld-ru | 11 | 11 | 0 | 0 | domain_suffix | domain_suffix |  |  | 0 |
| tor | 3 | 3 | 0 | 0 | domain_suffix | domain_suffix |  |  | 0 |

## 下一步

- 先处理 A 组：核验 include provenance、许可证和 source label 语义；即使集合相同也不得跳过法律审查。
- B 组建立显式 attribute translation/retention 规则；不能静默丢弃 v2fly 属性。
- C 组拆分共同规则和残差。
- D 组按 matcher 类型转换关系分组，评估直接 alias 不成立的候选。
- E 组评估拒绝直接 alias 或作为独立标签保留。
- 不自动批准任何项目。
