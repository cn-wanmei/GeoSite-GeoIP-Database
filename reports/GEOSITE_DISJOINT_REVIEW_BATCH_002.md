# GeoSite disjoint 映射候选并行来源审查批次 002

- 审查日期：2027-01-01
- 输入 Artifact：18380389283（Workflow Run 53088664433）
- canonical JSONL SHA256：bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6
- 固定 disjoint 队列：110 项；已有单项证据：10 项；本批并行核验：100 项。
- canonical 规则记录：v2fly 2111 条 + sing 2109 条 = 4220 条。
- 去重 Source 原始文件快照：305 个；全部重新计算文件大小、SHA256、Git blob SHA，并与 Source manifest 和 canonical snapshot 三方比对。
- include provenance 链引用：534 条；同值重叠累计 1182 项；matcher 类型和值完全相同的重叠累计 570 项。
- sing 数据 commit 与独立 GPL-3.0-or-later LICENSE commit 分开记录；许可证文件证据已核对，但不自动推定历史快照的法律适用范围。
- 本批全部候选保持 pending；批准 0；override 0；公开导出关闭。技术核验完成不代表规则语义等价或许可审批通过。

## 候选核验清单

| 队列位置 | 候选标签 | v2fly | sing | 同值重叠 | 完全 matcher 重叠 | include 链 | 证据 |
|---:|---|---:|---:|---:|---:|---:|---|
| 11 | apple-pki@cn | 8 | 8 | 8 | 0 | 0 | reports/geosite-mapping-review-evidence/apple-pki-cn.json |
| 12 | apple-podcasts@cn | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/apple-podcasts-cn.json |
| 13 | avito@ads | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/avito-ads.json |
| 14 | avito@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/avito-telemetry.json |
| 15 | bilibili-cdn@!cn | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/bilibili-cdn-not-cn.json |
| 16 | carrotquest@ads | 11 | 11 | 11 | 0 | 0 | reports/geosite-mapping-review-evidence/carrotquest-ads.json |
| 17 | category-ai-!cn@ads | 6 | 6 | 6 | 0 | 6 | reports/geosite-mapping-review-evidence/category-ai-not-cn-ads.json |
| 18 | category-ai-!cn@telemetry | 9 | 9 | 9 | 0 | 9 | reports/geosite-mapping-review-evidence/category-ai-not-cn-telemetry.json |
| 19 | category-ai-chat-!cn@ads | 6 | 6 | 6 | 0 | 6 | reports/geosite-mapping-review-evidence/category-ai-chat-not-cn-ads.json |
| 20 | category-ai-chat-!cn@telemetry | 9 | 9 | 9 | 0 | 9 | reports/geosite-mapping-review-evidence/category-ai-chat-not-cn-telemetry.json |
| 21 | category-ecommerce-ru@ads | 34 | 34 | 34 | 0 | 34 | reports/geosite-mapping-review-evidence/category-ecommerce-ru-ads.json |
| 22 | category-ecommerce-ru@telemetry | 7 | 7 | 7 | 0 | 7 | reports/geosite-mapping-review-evidence/category-ecommerce-ru-telemetry.json |
| 23 | category-ecommerce@telemetry | 7 | 7 | 7 | 0 | 7 | reports/geosite-mapping-review-evidence/category-ecommerce-telemetry.json |
| 24 | category-game-platforms-download@cn | 24 | 24 | 24 | 0 | 0 | reports/geosite-mapping-review-evidence/category-game-platforms-download-cn.json |
| 25 | category-netdisk-!cn@ads | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/category-netdisk-not-cn-ads.json |
| 26 | category-netdisk-!cn@telemetry | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/category-netdisk-not-cn-telemetry.json |
| 27 | category-orgs@telemetry | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/category-orgs-telemetry.json |
| 28 | category-retail-ru@ads | 3 | 3 | 3 | 0 | 3 | reports/geosite-mapping-review-evidence/category-retail-ru-ads.json |
| 29 | category-retail-ru@telemetry | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/category-retail-ru-telemetry.json |
| 30 | category-social-media-!cn@telemetry | 2 | 2 | 2 | 0 | 2 | reports/geosite-mapping-review-evidence/category-social-media-not-cn-telemetry.json |
| 31 | category-speedtest@!cn | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/category-speedtest-not-cn.json |
| 32 | disney@ads | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/disney-ads.json |
| 33 | disney@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/disney-telemetry.json |
| 34 | entrust@cn | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/entrust-cn.json |
| 35 | firebase@cn | 3 | 3 | 3 | 0 | 0 | reports/geosite-mapping-review-evidence/firebase-cn.json |
| 36 | firebase@telemetry | 5 | 5 | 5 | 0 | 0 | reports/geosite-mapping-review-evidence/firebase-telemetry.json |
| 37 | fqnovel@ads | 15 | 15 | 15 | 0 | 0 | reports/geosite-mapping-review-evidence/fqnovel-ads.json |
| 38 | fqnovel@telemetry | 8 | 8 | 8 | 0 | 0 | reports/geosite-mapping-review-evidence/fqnovel-telemetry.json |
| 39 | github-copilot@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/github-copilot-telemetry.json |
| 40 | gog@cn | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/gog-cn.json |
| 41 | google-trust-services@cn | 7 | 7 | 7 | 0 | 0 | reports/geosite-mapping-review-evidence/google-trust-services-cn.json |
| 42 | google@!cn | 7 | 7 | 7 | 0 | 7 | reports/geosite-mapping-review-evidence/google-not-cn.json |
| 43 | google@telemetry | 5 | 5 | 5 | 0 | 5 | reports/geosite-mapping-review-evidence/google-telemetry.json |
| 44 | googlefcm@!cn | 7 | 7 | 7 | 0 | 0 | reports/geosite-mapping-review-evidence/googlefcm-not-cn.json |
| 45 | hetzner@ads | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/hetzner-ads.json |
| 46 | hetzner@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/hetzner-telemetry.json |
| 47 | kontur@ads | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/kontur-ads.json |
| 48 | kontur@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/kontur-telemetry.json |
| 49 | kuaishou@telemetry | 3 | 3 | 3 | 0 | 1 | reports/geosite-mapping-review-evidence/kuaishou-telemetry.json |
| 50 | microsoft-dev@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/microsoft-dev-telemetry.json |
| 51 | mindbox@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/mindbox-telemetry.json |
| 52 | mozilla@ads | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/mozilla-ads.json |
| 53 | mozilla@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/mozilla-telemetry.json |
| 54 | oneplus@!cn | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/oneplus-not-cn.json |
| 55 | openai@ads | 6 | 6 | 6 | 0 | 0 | reports/geosite-mapping-review-evidence/openai-ads.json |
| 56 | openai@telemetry | 5 | 5 | 5 | 0 | 0 | reports/geosite-mapping-review-evidence/openai-telemetry.json |
| 57 | openjsfoundation@cn | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/openjsfoundation-cn.json |
| 58 | oppo@!cn | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/oppo-not-cn.json |
| 59 | osu@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/osu-telemetry.json |
| 60 | ozon@ads | 18 | 18 | 18 | 0 | 0 | reports/geosite-mapping-review-evidence/ozon-ads.json |
| 61 | ozon@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/ozon-telemetry.json |
| 62 | peppy@telemetry | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/peppy-telemetry.json |
| 63 | picacg@ads | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/picacg-ads.json |
| 64 | pikpak@ads | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/pikpak-ads.json |
| 65 | pikpak@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/pikpak-telemetry.json |
| 66 | rostelecom@ads | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/rostelecom-ads.json |
| 67 | rostelecom@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/rostelecom-telemetry.json |
| 68 | spotify@ads | 3 | 3 | 3 | 0 | 0 | reports/geosite-mapping-review-evidence/spotify-ads.json |
| 69 | thelinuxfoundation@cn | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/thelinuxfoundation-cn.json |
| 70 | twitter@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/twitter-telemetry.json |
| 71 | vk@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/vk-telemetry.json |
| 72 | wildberries@ads | 15 | 15 | 15 | 0 | 0 | reports/geosite-mapping-review-evidence/wildberries-ads.json |
| 73 | wildberries@telemetry | 5 | 5 | 5 | 0 | 0 | reports/geosite-mapping-review-evidence/wildberries-telemetry.json |
| 74 | wordpress@telemetry | 2 | 2 | 2 | 0 | 0 | reports/geosite-mapping-review-evidence/wordpress-telemetry.json |
| 75 | x5@ads | 3 | 3 | 3 | 0 | 0 | reports/geosite-mapping-review-evidence/x5-ads.json |
| 76 | x5@telemetry | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/x5-telemetry.json |
| 77 | x@telemetry | 1 | 1 | 1 | 0 | 1 | reports/geosite-mapping-review-evidence/x-telemetry.json |
| 78 | adjust | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence/adjust.json |
| 79 | adobe-activation | 134 | 134 | 134 | 0 | 0 | reports/geosite-mapping-review-evidence/adobe-activation.json |
| 80 | alibabacloud | 13 | 13 | 13 | 9 | 0 | reports/geosite-mapping-review-evidence/alibabacloud.json |
| 81 | apple-intelligence | 5 | 5 | 5 | 0 | 0 | reports/geosite-mapping-review-evidence/apple-intelligence.json |
| 82 | apple-pki | 8 | 8 | 8 | 0 | 0 | reports/geosite-mapping-review-evidence/apple-pki.json |
| 83 | aws-cn | 28 | 28 | 28 | 28 | 0 | reports/geosite-mapping-review-evidence/aws-cn.json |
| 84 | bytedance-ai-!cn | 7 | 7 | 7 | 7 | 4 | reports/geosite-mapping-review-evidence/bytedance-ai-not-cn.json |
| 85 | category-cn-expat | 394 | 392 | 392 | 383 | 394 | reports/geosite-mapping-review-evidence/category-cn-expat.json |
| 86 | category-httpdns-cn | 49 | 49 | 49 | 49 | 0 | reports/geosite-mapping-review-evidence/category-httpdns-cn.json |
| 87 | category-ntp-cn | 23 | 23 | 23 | 4 | 0 | reports/geosite-mapping-review-evidence/category-ntp-cn.json |
| 88 | chinapower | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/chinapower.json |
| 89 | clearbit | 3 | 3 | 3 | 3 | 0 | reports/geosite-mapping-review-evidence/clearbit.json |
| 90 | cloudflare-cn | 19 | 19 | 19 | 19 | 0 | reports/geosite-mapping-review-evidence/cloudflare-cn.json |
| 91 | ctexcel | 5 | 5 | 5 | 5 | 0 | reports/geosite-mapping-review-evidence/ctexcel.json |
| 92 | dola | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence/dola.json |
| 93 | google-registry-tld | 20 | 20 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence/google-registry-tld.json |
| 94 | google-scholar | 76 | 76 | 76 | 0 | 0 | reports/geosite-mapping-review-evidence/google-scholar.json |
| 95 | googlefcm | 12 | 12 | 12 | 0 | 0 | reports/geosite-mapping-review-evidence/googlefcm.json |
| 96 | hamivideo | 19 | 19 | 19 | 0 | 0 | reports/geosite-mapping-review-evidence/hamivideo.json |
| 97 | ogury | 3 | 3 | 3 | 3 | 0 | reports/geosite-mapping-review-evidence/ogury.json |
| 98 | openx | 5 | 5 | 5 | 5 | 0 | reports/geosite-mapping-review-evidence/openx.json |
| 99 | osu | 9 | 9 | 9 | 0 | 0 | reports/geosite-mapping-review-evidence/osu.json |
| 100 | rsshub-3rd | 19 | 19 | 19 | 0 | 0 | reports/geosite-mapping-review-evidence/rsshub-3rd.json |
| 101 | segment | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence/segment.json |
| 102 | supersonic | 4 | 4 | 4 | 4 | 0 | reports/geosite-mapping-review-evidence/supersonic.json |
| 103 | test | 1 | 1 | 1 | 0 | 0 | reports/geosite-mapping-review-evidence/test.json |
| 104 | tiktok | 44 | 44 | 44 | 38 | 0 | reports/geosite-mapping-review-evidence/tiktok.json |
| 105 | tld-!cn | 817 | 817 | 0 | 0 | 31 | reports/geosite-mapping-review-evidence/tld-not-cn.json |
| 106 | tld-cn | 48 | 48 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence/tld-cn.json |
| 107 | tld-opennic | 28 | 28 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence/tld-opennic.json |
| 108 | tld-ru | 11 | 11 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence/tld-ru.json |
| 109 | tor | 3 | 3 | 0 | 0 | 0 | reports/geosite-mapping-review-evidence/tor.json |
| 110 | webnovel | 1 | 1 | 1 | 1 | 0 | reports/geosite-mapping-review-evidence/webnovel.json |

## 审查边界与后续

1. 使用完整 canonical JSONL，不使用 queue samples 代替完整规则。
2. 对每个唯一来源文件重新计算 SHA256、Git blob SHA 和大小，与 Source 固定 commit manifest 及 canonical snapshot 三方校验；任何不一致会令工作流失败。
3. matcher 类型和值分别比较；保留属性、logical context、全部 canonical IDs 和 include provenance。
4. sing 数据 commit 与许可证 commit 分开记录；正式批准仍需人工语义审查和许可证适用范围确认。
5. 不修改生产 canonical database，不生成 Rules 分发文件，不开放 public export。

## CI

本报告由 GitHub Actions 并行审查工作流生成；最终 run 状态与提交 SHA 记录在根目录 DEVELOPMENT_LOG.md。
