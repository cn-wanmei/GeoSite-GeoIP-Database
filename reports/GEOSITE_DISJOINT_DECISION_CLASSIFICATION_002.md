# GeoSite disjoint 110 项 matcher 证据分类纠正版 002

> **历史结果 / 已暂停用于决策：** 后续发现 canonicalizer 曾将 sing-box `domain` 错误转换为 `domain_suffix`。本报告基于旧 matcher 语义，必须等待修复后的 canonical rebuild 与新 review queue；不得据此批准或拒绝任何新映射。


- 证据总数：110；新旧结构均已归一化提取 matcher_type 与 matcher_value。
- 分组：A=13；B=4；C=86；D=7。
- 更正：旧版分类脚本未读取早期 10 份证据的旧 schema，误将其中 9 项同值候选计为无值重叠；本次完成兼容解析。
- 所有候选仍 pending；approved=0；override=0；public export=false。

## A 完整 typed matcher（13）

adjust, aws-cn, bytedance-ai-!cn, category-httpdns-cn, clearbit, cloudflare-cn, ctexcel, dola, ogury, openx, segment, supersonic, webnovel

## B 部分 typed 重叠（4）

alibabacloud, category-cn-expat, category-ntp-cn, tiktok

## C 同值但 matcher 不同（86）

acfun@ads, acfun@telemetry, adobe-activation, alibaba@cn, alibabacloud@cn, alphabet@!cn, alphabet@telemetry, amp@cn, anthropic@telemetry, apple-intelligence, apple-music@cn, apple-pki@cn, apple-pki, apple-podcasts@cn, avito@ads, avito@telemetry, bilibili-cdn@!cn, carrotquest@ads, category-ai-chat-!cn@ads, category-ai-chat-!cn@telemetry, category-ai-!cn@ads, category-ai-!cn@telemetry, category-ecommerce-ru@ads, category-ecommerce-ru@telemetry, category-ecommerce@telemetry, category-game-platforms-download@cn, category-netdisk-!cn@ads, category-netdisk-!cn@telemetry, category-orgs@telemetry, category-retail-ru@ads, category-retail-ru@telemetry, category-social-media-!cn@telemetry, category-speedtest@!cn, chinapower, disney@ads, disney@telemetry, entrust@cn, firebase@cn, firebase@telemetry, fqnovel@ads, fqnovel@telemetry, github-copilot@telemetry, gog@cn, google@!cn, google-scholar, google@telemetry, google-trust-services@cn, googlefcm@!cn, googlefcm, hamivideo, hetzner@ads, hetzner@telemetry, kontur@ads, kontur@telemetry, kuaishou@telemetry, microsoft-dev@telemetry, mindbox@telemetry, mozilla@ads, mozilla@telemetry, oneplus@!cn, openai@ads, openai@telemetry, openjsfoundation@cn, oppo@!cn, osu@telemetry, osu, ozon@ads, ozon@telemetry, peppy@telemetry, picacg@ads, pikpak@ads, pikpak@telemetry, rostelecom@ads, rostelecom@telemetry, rsshub-3rd, spotify@ads, test, thelinuxfoundation@cn, twitter@telemetry, vk@telemetry, wildberries@ads, wildberries@telemetry, wordpress@telemetry, x@telemetry, x5@ads, x5@telemetry

## D 无值重叠（7）

amd@cn, google-registry-tld, tld-cn, tld-!cn, tld-opennic, tld-ru, tor
