# GeoSite disjoint 110 项并行决策矩阵 002

> **历史结果 / 已暂停用于决策：** 后续发现 canonicalizer 曾将 sing-box `domain` 错误转换为 `domain_suffix`。本报告基于旧 matcher 语义，必须等待修复后的 canonical rebuild 与新 review queue；不得据此批准或拒绝任何新映射。


- 输入：证据目录中的 110 份记录，覆盖早期单项证据 10 份及并行批次证据 100 份。
- 自动校验 mapping_id 唯一性、approved=false、public_export_allowed=false，并统一新旧证据格式的 matcher/value 字段。
- 候选总数：110；include provenance 引用：538。

## 并行决策分组

| 组 | 数量 | 统一处置建议 |
|---|---:|---|
| A 完整 typed matcher/value 集合一致 | 13 | 拒绝直接 alias，先制定属性显式映射/保留策略 |
| B 部分 typed matcher 重叠 | 4 | 拆共同子集与残差；保留 matcher、属性和 include provenance |
| C 同值但 matcher 类型不同 | 86 | 保留原 matcher 类型；拒绝按值直接 alias |
| D 无 matcher_value 重叠 | 7 | 拒绝直接 alias，保留独立标签/规则集合 |

## 统计口径纠错

- 旧版 classify_geosite_disjoint_evidence.py 只读取顶层 rules 数组；早期 10 份证据使用 v2fly/sing_geosite、canonical_records 等旧结构，导致 9 项同值候选被误计为无重叠。本版统一解析新旧证据结构后，正确分组为 13/4/86/7。

## 统一门禁结果

- 属性集合比较：44 项相等，66 项不相等（该比较是保守筛查，不把两种属性字段预设为同一语义层）。
- sing-geosite 两个固定数据 commit 的 LICENSE 路径均未包含许可证文件；Source Catalog 当前将独立 commit dd64ae0ebf2ee69166c0510042b3e96c085f27df 的 GPL-3.0-or-later LICENSE 应用于两个 branch snapshot。该适用政策已有仓库记录，但数据 commit 与 LICENSE commit 不同，后续需保留两者 provenance，不能把后者伪装成数据 commit 内的 LICENSE。
- 所有候选维持 pending；approved=0；override=0；production merge=0；public_export_allowed=false。

## A 组：完整 typed matcher/value 集合一致（13）

adjust, aws-cn, bytedance-ai-!cn, category-httpdns-cn, clearbit, cloudflare-cn, ctexcel, dola, ogury, openx, segment, supersonic, webnovel

即使表达式集合一致，仍须保留 v2fly rule_attributes 与 sing label_attribute 的原始字段及标签作用域。

## B 组：部分 typed matcher 重叠（4）

alibabacloud, category-cn-expat, category-ntp-cn, tiktok

共同子集与残差必须分别保存，不得以整体重叠率批准整个标签。

## C 组：同值但 matcher 类型不同（86）

acfun@ads, acfun@telemetry, adobe-activation, alibaba@cn, alibabacloud@cn, alphabet@!cn, alphabet@telemetry, amp@cn, anthropic@telemetry, apple-intelligence, apple-music@cn, apple-pki@cn, apple-pki, apple-podcasts@cn, avito@ads, avito@telemetry, bilibili-cdn@!cn, carrotquest@ads, category-ai-chat-!cn@ads, category-ai-chat-!cn@telemetry, category-ai-!cn@ads, category-ai-!cn@telemetry, category-ecommerce-ru@ads, category-ecommerce-ru@telemetry, category-ecommerce@telemetry, category-game-platforms-download@cn, category-netdisk-!cn@ads, category-netdisk-!cn@telemetry, category-orgs@telemetry, category-retail-ru@ads, category-retail-ru@telemetry, category-social-media-!cn@telemetry, category-speedtest@!cn, chinapower, disney@ads, disney@telemetry, entrust@cn, firebase@cn, firebase@telemetry, fqnovel@ads, fqnovel@telemetry, github-copilot@telemetry, gog@cn, google@!cn, google-scholar, google@telemetry, google-trust-services@cn, googlefcm@!cn, googlefcm, hamivideo, hetzner@ads, hetzner@telemetry, kontur@ads, kontur@telemetry, kuaishou@telemetry, microsoft-dev@telemetry, mindbox@telemetry, mozilla@ads, mozilla@telemetry, oneplus@!cn, openai@ads, openai@telemetry, openjsfoundation@cn, oppo@!cn, osu@telemetry, osu, ozon@ads, ozon@telemetry, peppy@telemetry, picacg@ads, pikpak@ads, pikpak@telemetry, rostelecom@ads, rostelecom@telemetry, rsshub-3rd, spotify@ads, test, thelinuxfoundation@cn, twitter@telemetry, vk@telemetry, wildberries@ads, wildberries@telemetry, wordpress@telemetry, x@telemetry, x5@ads, x5@telemetry

domain 精确匹配与 domain_suffix 后缀匹配不得合并成同一 matcher；相同字符串不构成匹配语义等价。

## D 组：无 matcher_value 重叠（7）

amd@cn, google-registry-tld, tld-cn, tld-!cn, tld-opennic, tld-ru, tor

当前没有直接 alias 的值证据；保留独立标签。

## 下一阶段并行工作包

1. 属性模型：为 rule_attributes、label_attribute、标签属性建立独立字段和可逆转换，不丢失来源语义。
2. Matcher 语义：定义 domain、domain_suffix、domain_keyword、domain_regex、ip_cidr 的匹配集合及安全转换测试。
3. Include provenance：并行检查非空 include 链的传递闭包、属性传播和循环；保留原始行号/记录 ID。
4. 许可证据：保留固定数据 commit、独立 LICENSE commit、许可证文本 SHA256 和明确适用政策；不混淆快照内许可证与仓库级许可证。
5. Source-preserving canonical：先保留双来源原始规则和完整 provenance，不做 label alias，不改生产规则数据库。

## 决策结论

**110 项全部不批准直接 alias。** 这是保守技术处置建议，不删除任何来源规则；所有候选继续 pending，直到属性模型、matcher 语义与许可门禁均通过。

机器明细：reports/geosite-disjoint-decision-queue.json。
