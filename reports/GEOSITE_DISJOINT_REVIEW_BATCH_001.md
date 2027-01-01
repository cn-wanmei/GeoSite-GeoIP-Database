# GeoSite disjoint 高优先级映射审查批次 001

> 状态：自动化技术预审（technical-triage-only），不是最终人工批准。110 项仍全部 pending；approved=0；public_export_allowed=false。

## 1. 固定构建证据

- Database Actions Run：`53088664433`，completed/success，99/99 tests。
- Artifact：`18380389283`，SHA256：`e56de6e26540abff2ea341cc3e73c84e0d89744d28e49760f4d650eb6b029aa5`。
- canonical input SHA256：`bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`。
- mapping registry SHA256：`e21248bb62529ce388b8e469fff3d963d11ff9362f69fc7288c25fdec02ef714`。
- 固定 Source snapshots：v2fly `a54b319844636541ebe75d7b0d35cf390cd631a6`；sing stable `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`；sing unstable `8faf00604aab4e74f42767c5d8a221d75e1c47c6`。

## 2. 本批次实际复核结果

- 110 项 disjoint：77 项属性变体映射、33 项同名基础标签映射。
- 全量 canonical records 已从 Artifact 中提取核对：v2fly 2,145 条、sing 2,143 条，精确签名交集 0；每项实际记录数均与 review queue 计数一致，共核验 4,288 条。
- 77 项属性变体中，77/77 项在仅忽略 matcher_type 的诊断比较下出现相同 matcher/value/context/invert 签名，共 324 条。
- 33 项同名基础标签中，9 项在该诊断比较下出现相同签名，共 268 条；另有 24 项仍无匹配签名。
- 上述 592 条仅是“忽略 matcher_type 后的诊断匹配”，不是 exact overlap，更不是语义等价或批准依据。

## 3. 关键语义风险

### 3.1 domain 与 domain_suffix 不可直接互换

v2fly 的 `full:` 在 canonical model 中为 `domain`；sing 的 SRS domain matcher 在 canonical model 中为 `domain_suffix`。前者精确匹配域名，后者匹配域名及其子域后缀。相同字符串不代表相同匹配范围。

77 项属性变体均出现 v2fly `domain` 对 sing `domain_suffix`。不得因域名文本相同而批准合并。

### 3.2 属性过滤必须保留完整属性集合

属性变体比较按 v2fly 基础标签中是否包含目标 rule attribute 进行筛选。原始 `rule_attributes` 必须保留；同一规则可以同时含 `ads` 与 `telemetry`，不能将属性切片误写成原始规则只含单一属性。

### 3.3 同名标签也可能完全不同

- `tld-!cn`：双方各 817 条，精确重叠 0。
- `category-cn-expat`：v2fly 394 条、sing 392 条，精确重叠 0。
- 另有 24 个同名基础标签即使忽略 matcher_type，仍无相同签名。

这些候选必须审查规则内容、属性、逻辑上下文及标签定义，不能以名称相同推定等价。

## 4. 110 项清单

### 属性变体映射（77）

`acfun@ads`、`acfun@telemetry`、`alibaba@cn`、`alibabacloud@cn`、`alphabet@!cn`、`alphabet@telemetry`、`amd@cn`、`amp@cn`、`anthropic@telemetry`、`apple-music@cn`、`apple-pki@cn`、`apple-podcasts@cn`、`avito@ads`、`avito@telemetry`、`bilibili-cdn@!cn`、`carrotquest@ads`、`category-ai-!cn@ads`、`category-ai-!cn@telemetry`、`category-ai-chat-!cn@ads`、`category-ai-chat-!cn@telemetry`、`category-ecommerce-ru@ads`、`category-ecommerce-ru@telemetry`、`category-ecommerce@telemetry`、`category-game-platforms-download@cn`、`category-netdisk-!cn@ads`、`category-netdisk-!cn@telemetry`、`category-orgs@telemetry`、`category-retail-ru@ads`、`category-retail-ru@telemetry`、`category-social-media-!cn@telemetry`、`category-speedtest@!cn`、`disney@ads`、`disney@telemetry`、`entrust@cn`、`firebase@cn`、`firebase@telemetry`、`fqnovel@ads`、`fqnovel@telemetry`、`github-copilot@telemetry`、`gog@cn`、`google-trust-services@cn`、`google@!cn`、`google@telemetry`、`googlefcm@!cn`、`hetzner@ads`、`hetzner@telemetry`、`kontur@ads`、`kontur@telemetry`、`kuaishou@telemetry`、`microsoft-dev@telemetry`、`mindbox@telemetry`、`mozilla@ads`、`mozilla@telemetry`、`oneplus@!cn`、`openai@ads`、`openai@telemetry`、`openjsfoundation@cn`、`oppo@!cn`、`osu@telemetry`、`ozon@ads`、`ozon@telemetry`、`peppy@telemetry`、`picacg@ads`、`pikpak@ads`、`pikpak@telemetry`、`rostelecom@ads`、`rostelecom@telemetry`、`spotify@ads`、`thelinuxfoundation@cn`、`twitter@telemetry`、`vk@telemetry`、`wildberries@ads`、`wildberries@telemetry`、`wordpress@telemetry`、`x5@ads`、`x5@telemetry`、`x@telemetry`。

### 同名基础标签映射（33）

`adjust`、`adobe-activation`、`alibabacloud`、`apple-intelligence`、`apple-pki`、`aws-cn`、`bytedance-ai-!cn`、`category-cn-expat`、`category-httpdns-cn`、`category-ntp-cn`、`chinapower`、`clearbit`、`cloudflare-cn`、`ctexcel`、`dola`、`google-registry-tld`、`google-scholar`、`googlefcm`、`hamivideo`、`ogury`、`openx`、`osu`、`rsshub-3rd`、`segment`、`supersonic`、`test`、`tiktok`、`tld-!cn`、`tld-cn`、`tld-opennic`、`tld-ru`、`tor`、`webnovel`。

## 5. 首项 acfun@ads 的来源级证据

- v2fly：`data/acfun`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，文件 SHA256 `8830180640b2d91017d76651bd8f95adcbbbe36acfe87b0ca621290cb47405b5`，原始第 12 行：`full:apilog-web.acfun.cn @ads @telemetry`。
- sing stable：`geosite-acfun@ads.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，文件 SHA256 `f8cbe5674d4b41dae8c392b7ff4ba2b1c4a920148fbe8c4351b1bec31338f24b`。
- sing unstable：`geosite-acfun@ads.srs`，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，文件 SHA256 `43e9c25bcf64905bc15dfae9356376abba18c0f83439e7f51f68aa8798e64626`。
- canonical records 同时保留 stable/unstable 两份 provenance；不将其折叠成单一来源。

## 6. 许可证及正式审批边界

- 本批次是规则内容与来源定位的技术预审，不等于许可证审核完成。
- v2fly 仓库级许可证元数据为 MIT，sing-geosite 仓库级许可证元数据为 GPL-3.0；仓库级 LICENSE 不能代替逐文件来源与派生义务审查。
- 每项正式批准必须关联双方实际 file-level manifest、许可证证据、source path、commit、内容 SHA256、canonical ID、source record ID、适用范围和理由。
- 正式决定还必须记录 reviewer、reviewed_at、decision、reason、evidence_refs，并保留被覆盖的历史决定。
- 当前 110 项全部 pending；本批次没有写入批准或 override，也没有开放任何公开导出。

## 7. 后续安排

1. 逐项完成 110 项的标签定义、属性语义、规则差异、许可证、上游维护和 provenance 审查。
2. 先审查 77 项属性变体的 exact-domain / suffix 差异，明确是否存在安全的格式转换表达；不将两者当作等价。
3. 对 33 项同名基础标签重点检查 `tld-!cn`、`category-cn-expat` 和其余 24 项无放宽签名匹配的候选。
4. 110 项审查证据闭环后，再进入 521 项 partial-overlap；之后才审核 1,401 项 exact-set。
5. mapping approval / override registry、质量门禁、正式 Database snapshot 和 Rules handoff 均保持未完成状态。


## 8. Artifact 保留期限与证据持久性

- Artifact 18380389283 当前 expires：2027-04-01（GitHub Actions artifact 默认保留期，不是永久证据仓库）。
- 在到期前，必须完成需要引用的批次证据持久化，或基于固定 Database builder commit `49f3f17f462483793ebfa51f5c8e6069ee46c920` 与上述 Source commits 重新构建并校验输入 SHA256。
- 不得将临时 Artifact 链接作为永久 approval evidence。正式 registry 应保存必要的 canonical IDs、file-level manifest refs、SHA256、source record IDs 和构建版本；Artifact 仅作为阶段性构建证据。


## 9. 单项来源级审查：acfun@ads（2027-01-01）

- Mapping ID：`label-map-candidate:6ec2a8567a34ab16f18367a0b50b0a96a6d07ced78d91d20622bdda7ff0def6e`。
- v2fly 固定来源：`data/acfun`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，Git blob `e1425a1ab5906c43c8c197e95c4b0aa3d3225311`，SHA256 `8830180640b2d91017d76651bd8f95adcbbbe36acfe87b0ca621290cb47405b5`，第 12 行 `full:apilog-web.acfun.cn @ads @telemetry`。该固定 commit 的 LICENSE 已核验为 MIT。
- sing stable：`geosite-acfun@ads.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，Git blob `c14afa57c77f4a86280bae18fbde8c4894ed4721`，SHA256 `f8cbe5674d4b41dae8c392b7ff4ba2b1c4a920148fbe8c4351b1bec31338f24b`。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，Git blob `ef491bf2c3433536b306d5788ea68140ed5b43d3`，SHA256 `43e9c25bcf64905bc15dfae9356376abba18c0f83439e7f51f68aa8798e64626`。两份 SRS 文件均独立下载并核验 SHA256 与 canonical manifest 一致。
- matcher：v2fly `domain`，sing `domain_suffix`，同一域名值不构成相同匹配范围；必须阻止自动等价合并。
- 属性：v2fly 原始规则同时标记 `ads` 和 `telemetry`；sing 标签仅为 `ads`。必须保留原始多属性语义。
- 许可证：sing 两个固定快照的 `LICENSE` 路径均返回 404；在较新的仓库 commit `dd64ae0ebf2ee69166c0510042b3e96c085f27df` 找到 GPL-3.0 LICENSE（blob `3e3e29e359d205307555aa41f19fb2a8415de885`），但这不能单独证明历史固定快照文件的适用许可证。该项许可证证据仍 unresolved。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/acfun-ads.json`。
- 处置：保持 pending；没有批准、override、合并或公开导出。此为自动化来源级技术审查，不代表人工批准。


## 10. 单项来源级审查：acfun@telemetry（2027-01-01）

- Mapping ID：`label-map-candidate:28d26bea7c6e3f06f17f9242355a64cfb3d2b128e0099dcaece66896a1d8eee6`。
- v2fly 侧与 `acfun@ads` 共用同一原始记录：`data/acfun` 第 12 行 `full:apilog-web.acfun.cn @ads @telemetry`；commit、Git blob、SHA256、canonical ID 与 MIT LICENSE 证据见上一节。
- sing stable：`geosite-acfun@telemetry.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，Git blob `c14afa57c77f4a86280bae18fbde8c4894ed4721`，SHA256 `f8cbe5674d4b41dae8c392b7ff4ba2b1c4a920148fbe8c4351b1bec31338f24b`。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，Git blob `ef491bf2c3433536b306d5788ea68140ed5b43d3`，SHA256 `43e9c25bcf64905bc15dfae9356376abba18c0f83439e7f51f68aa8798e64626`。两份文件均独立读取，哈希与 canonical manifest 一致。
- matcher 仍为 v2fly `domain` 对 sing `domain_suffix`；v2fly 原始记录同时带 ads 和 telemetry。不能因为当前候选是 telemetry 就丢弃 ads 属性。
- 额外发现：在 stable 快照中，`acfun@ads` 与 `acfun@telemetry` 的 SRS 文件字节哈希相同；unstable 快照亦相同。这只能证明二者当前编译 payload 相同，不证明标签策略、属性语义或许可等价。
- sing 固定快照许可证仍 unresolved，原因与上一节相同。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/acfun-telemetry.json`。
- 处置：pending；不批准、不 override、不合并、不公开导出。


## 11. 单项来源级审查：alibaba@cn（2027-01-01）

- Mapping ID：`label-map-candidate:07cc2dfec423fa3d0b23a15a2ee62560c77d8ca2b8a1a2a6f2f4353fe31ea14d`。
- v2fly 固定来源：基础标签 `alibaba` 在 `data/alibaba` 第 13 行通过 `include:alibabacloud` 引入子标签；四条候选记录实际来自 `data/alibabacloud` 第 11–14 行，文件 Git blob `e58462595980c15d4d5b23b35877701914a6bec1`，SHA256 `8e47f4b1c344c9b6836346a331d1f06129630e8eb2b5af8aa0c76443c7357b3d`。父文件 blob 为 `89445d3753ca64a3ec6ec0b9892a9f84e53413ce`。
- 四条 v2fly 原始规则：`full:account-cn.alibabacloud.com @cn`、`full:api.alibabacloud.com @cn`、`full:cn.alibabacloud.com @cn`、`full:status.alibabacloud.com @cn`。其 canonical IDs 分别为 `d023c2af...`、`d492c61a...`、`34b0ad92...`、`a5ea5206...`（完整值见单项 JSON）。固定 commit 的 LICENSE 已核验为 MIT，blob `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`。
- sing stable：`geosite-alibaba@cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，Git blob `a195c77648653e6239d5039216b75124504babe9`，SHA256 `011454a999aac46e895da52d77f31ec638805fb1c076b70aed424132cb8e0968`。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，Git blob `f22232779e86b4691c2ef821f5d2f8f6af01ee17`，SHA256 `4aad848bbd3fc303e0f5b64c3911802bd5fd4d5b5cb38981f358c4190ae2e284`。两份 SRS 原始字节均独立下载，长度各 79 bytes，SHA256 与 canonical manifest 一致。
- 四个域名值在双方完全相同，但 v2fly matcher 为 `domain`（精确域名），sing matcher 为 `domain_suffix`（域名及子域后缀）；因此比较器报告 exact overlap=0 有明确语义原因，不能自动映射或合并。
- 属性表示：v2fly 每条记录使用 `@cn` 规则属性；sing 使用 `alibaba@cn` 标签属性。规范化时必须保留属性来源及表示方式。
- 许可证：v2fly 固定 commit 的 LICENSE 为 MIT；sing stable / unstable 固定 commit 的 LICENSE 路径均返回 404。sing 文件级许可证证据 unresolved，不能以较新版本 LICENSE 反推历史快照。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/alibaba-cn.json`。
- 处置：保持 pending；不批准、不 override、不合并、不公开导出。


### CI 补充说明（alibaba@cn）
- 文档更新提交 `18d2111c65a7e5abcb1b555412f38e33d04c10f0` 的 Actions push event 查询返回空数组；本次提交没有触发 workflow，不存在可宣称通过的本轮 CI 结果。


## 12. 单项来源级审查：alibabacloud@cn（2027-01-01）

- Mapping ID：`label-map-candidate:e1569fbcea7652eb422c4d8ca091c4e33dc153e4764bf0c6005a6bff554e6c51`；双方各 4 条，exact overlap=0。
- v2fly 固定来源：`data/alibabacloud`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `e58462595980c15d4d5b23b35877701914a6bec1`，SHA256 `8e47f4b1c344c9b6836346a331d1f06129630e8eb2b5af8aa0c76443c7357b3d`。第 11–14 行分别为四条 `full:... @cn` 规则，完整 canonical IDs 和 source_record_ids 见机器可读证据 JSON。固定 commit 的 LICENSE 为 MIT，blob `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`。
- sing stable：`geosite-alibabacloud@cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `a195c77648653e6239d5039216b75124504babe9`，SHA256 `011454a999aac46e895da52d77f31ec638805fb1c076b70aed424132cb8e0968`。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `f22232779e86b4691c2ef821f5d2f8f6af01ee17`，SHA256 `4aad848bbd3fc303e0f5b64c3911802bd5fd4d5b5cb38981f358c4190ae2e284`。两份 SRS 各 79 bytes，哈希与 canonical manifest 一致。
- 双方四个域名值一致，但 v2fly matcher 为 `domain`，sing 为 `domain_suffix`，匹配范围不同，不得自动等价映射。
- v2fly 以规则属性 `@cn` 表示 cn，sing 以标签 `alibabacloud@cn` 表示；必须保留原始属性表达。
- 额外交叉检查：该标签的 stable / unstable SRS 哈希分别与上一项 `alibaba@cn` 的对应 SRS 完全相同。这只能证明两标签当前编译字节相同，不能推导标签语义或策略等价。
- sing 两个固定 commit 的 LICENSE 路径均返回 404，文件级许可证仍 unresolved。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/alibabacloud-cn.json`。处置：pending，不批准、不 override、不合并、不公开导出。


### CI 状态补充：alibabacloud@cn
- 对本轮计划更新提交 `c689920ac4f4bbdac1c787d699d311754ee7dd1b` 查询 Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，因此本轮没有新的 CI 通过或失败结果。


## 13. 单项来源级审查：alphabet@!cn（2027-01-01）

- Mapping ID：`label-map-candidate:92b98543c61e184da3065fe1636e1110cb15f8e3aa476d1a6ba89d78b9048d79`；队列第 5 项，双方各 7 条，exact overlap=0。
- v2fly 固定来源：`data/googlefcm`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `85b35de8a7f1a490cc8ecd9cf77832718683a93c`，SHA256 `6611d2b58eda9737b00e14cebdebb52918709df1fc8b39b95a2966b55a1cfc7b`。七条带 `@!cn` 的原始规则位于第 1–6、11 行，域名为 `alt1` 至 `alt6-mtalk.google.com` 和 `mtalk.google.com`。
- include provenance：`data/alphabet` 第 4 行 include `google`（blob `e05894e78543a8c5c481d73786fe216934582fbc`）；`data/google` 第 14 行 include `googlefcm`（blob `414ceafe639961932fe4d4024c83bc6b37c9a7ba`）。七条候选实际源于叶子文件 `data/googlefcm`，完整 include edge 与 canonical IDs 见 JSON。
- sing stable：`geosite-alphabet@!cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `8192e8272db8d515b1df7e989e449671939ac12d`，SHA256 `bcf22e0c0fca3cac6aba25e672808005e064ee853ce43b0afe29c36a57ec6dfd`，72 bytes，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `607b85d648e067bb7426f45e5ea62c7ca9f900a3`，SHA256 `e4aa25a26e59058630fd9bf9e4c3f846ebc118de9fd4ab233dc05ed87b678ff0`，72 bytes，SRS v2。两份文件已独立下载并按 canonical manifest SHA256 核验。
- 七个域名字符串完全一致，但 v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，匹配范围不同，不能等价映射。
- 属性必须保留为字面值 `!cn`：v2fly 将其存于每条规则属性，sing 将其写入标签名 `alphabet@!cn`。不能丢失感叹号，也不能当成正向 `cn`。
- v2fly 固定 commit LICENSE 为 MIT；sing 两个固定 commit 的 LICENSE 路径均返回 404，许可证 unresolved。
- `data/googlefcm` 还含有不带 `!cn` 的其他记录；本候选只包含上述七条，不得把叶文件全部记录误纳入此属性变体。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/alphabet-not-cn.json`。处置：pending，不批准、不 override、不合并、不公开导出。


### CI 状态补充：alphabet@!cn
- 对计划更新提交 `5f672b1348aa32e67056f687ae0dc19c2211a281` 查询 GitHub Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，本轮没有新的 CI 通过或失败结果。


## 14. 单项来源级审查：alphabet@telemetry（2027-01-01）

- Mapping ID：`label-map-candidate:7feef1cc24346e0e05d49f2bd0bfeb8d0aa050c788a7cbc2e5bdae9814863acb`；队列第 6 项，双方各 5 条，exact overlap=0。
- v2fly 固定来源：`data/firebase`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `2f5fabdcb9a80298a606ef92f00480b5ed00d0d5`，SHA256 `816b85c8cf0e9f686ab3ba332029b3f3ab8f602b01b930a42e4c4bdfee4b07fa`。候选五条规则位于第 10、11、21、22、25 行。
- include provenance：`data/alphabet` 第 4 行 include `google`（blob `e05894e78543a8c5c481d73786fe216934582fbc`）；`data/google` 第 6 行 include `firebase`（blob `414ceafe639961932fe4d4024c83bc6b37c9a7ba`）。候选规则均实际来源于叶文件 `data/firebase`。
- 属性差异：五条 v2fly 规则中，3 条同时携带 `@cn @telemetry`，2 条仅携带 `@telemetry`；sing 标签名为 `alphabet@telemetry`，未体现那三条规则额外的 `cn` 属性。不能在标准化时静默丢弃这一差异。
- sing stable：`geosite-alphabet@telemetry.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `1970ef60f37521e2ff1481f2c8513a50ce880e94`，SHA256 `acf101ad33f19c79694bfb396c5b624e9f0c0fda3de751f42605869d0dca9434`，139 bytes，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `4a35afa129427d98c63921f0f044dd8591842238`，SHA256 `c246b855e4ccc48e945c97e6268f76334f27801a7cff9483790d9972bc294bcd`，139 bytes，SRS v2。两份文件独立下载并与 canonical manifest 哈希一致。
- 五个域名值完全相同，但 v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，不能视为等价。
- v2fly 固定 commit LICENSE 为 MIT；sing 两个固定 commit 的 LICENSE 路径均返回 404，许可证 unresolved。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/alphabet-telemetry.json`。处置：pending，不批准、不 override、不合并、不公开导出。


### CI 状态补充：alphabet@telemetry
- 对计划更新提交 `8d7b9a10f6c6f9a799aecbe1b586df341c4e217c` 查询 GitHub Actions push event，API 返回空 workflow_runs 数组；该提交未触发 push workflow，本轮没有新的 CI 通过或失败结果。


## 15. 单项来源级审查：amd@cn（2027-01-01）

- Mapping ID：`label-map-candidate:4c7f6c74716d5968e0fc9076211255199e88bf4dcbee817c5119111879fb8757`；队列第 7 项，双方各 1 条，exact overlap=0。
- v2fly 固定来源：`data/amd`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `efe4bc6e45045834c1b64576783a2aa42bf88288`，SHA256 `f37c7f9895a7b88c07e80b6e5821e1c81700bbcd42f56d051ca33b0475c0a731`。候选位于第 7 行，原始规则为 `full:drivers.amd.com @cn`；canonical ID 为 `geosite-canonical:7cc2c0088080a1fe8be509e5c3b6b7c5fafd611d44aad66c17e0e73b2402c5d9`，source_record_id 为 `geosite-rule:geosite.v2fly.domain-list-community:a54b319844636541ebe75d7b0d35cf390cd631a6:amd:7`。
- sing stable：`geosite-amd@cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `0813ddf216143288468175ee641e17e15fad8c2b`，SHA256 `49c9c182c0a2cb839c00961b310e9686bbd440d0046582e6c1ab449d9ec75828`，46 bytes，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `3c33f5184da1737508aadba8f361a361e1421291`，SHA256 `75ef90dcd3748d15c5d70694a67577e2433445eba772735dee34c392fcb9b914`，46 bytes，SRS v2。两份 SRS 均独立读取 base64 原始字节并计算 SHA256，与 canonical manifest 一致；其 canonical ID 为 `geosite-canonical:063408e84588e23f465f2b0a8ff8f24195c30e448db254d7faf3412aa08a0646`。
- 双方 matcher_value 均为 `drivers.amd.com`，但 v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，匹配范围不同，不能等价映射。
- 属性表示不同：v2fly 规则携带 `@cn`（canonical rule_attributes=`["cn"]`），sing 标签名为 `amd@cn`（label_attribute=`cn`）。必须保留原始属性语义。
- stable / unstable SRS 均为 46 bytes；解码后分别为 SRS v1 / SRS v2，压缩载荷相同。这不消除 matcher 差异。
- v2fly 固定 commit LICENSE 为 MIT，blob `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`；sing 两个固定 commit 的 LICENSE 路径均返回 404，许可证 unresolved。
- 本项无 include 链。完整机器可读证据：`reports/geosite-mapping-review-evidence/amd-cn.json`。处置：pending，不批准、不 override、不合并、不公开导出。

### CI 状态补充：amd@cn
- 本轮证据文件和文档提交完成后，按最终 commit SHA 查询 Actions push event；若 API 未返回 workflow run，则记录为未触发，不将其描述为 CI 通过。


### CI 状态补充：amd@cn（最终核验）
- 对本轮最终文档提交 `92e1c61ca375c70977c2bca38b16b16748ceda16` 查询 Actions push event，API 返回空 `workflow_runs` 数组；未触发 push workflow，没有本轮 CI 通过或失败结果。审查证据与相关文档已通过 GitHub Contents API 回读验证。


## 16. 单项来源级审查：amp@cn（2027-01-01）

- Mapping ID：`label-map-candidate:b53e536bd792a0767fb37c547f7698563a8220df60c141f61be9534860cee314`；队列第 8 项，双方各 1 条，exact overlap=0。
- v2fly 固定来源：`data/amp`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `060156fd2c4e824f2b139ce963ae72db60d33f16`，SHA256 `a586cbb380b62a4c7f21c4c8c78bd5e5ca895a2f13c5e14266f2ec75be473ea6`。候选位于第 6 行，原始规则为 `full:cdn.ampproject.org @cn`；canonical ID：`geosite-canonical:592cfaef542763fd81d035fd83b58b571e3e30bde6b4e0a838f4426b39043897`。
- sing stable：`geosite-amp@cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `b1f50679c45f511059102c54c5fa3cf87a47e960`，SHA256 `1eb2f340cd88873b6788ad1d1ef05bf537c083bb51ee1003fb07597e0be37f39`，51 bytes，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `38642a28a0d6d803ef078f5a480cf147fb662176`，SHA256 `eda67f0c81afc5ddebd10830e257bd8cb6822567db2cefb2c1a951d154b2cba3`，51 bytes，SRS v2。两份 SRS 独立读取原始 base64 字节并重新计算 SHA256，与 canonical manifest 一致；对应 canonical ID：`geosite-canonical:1ffd024d149e3d174f1c4b13cde1dcd72d722eb863fe421af6bcb91cc2e21d9e`。
- 双方 matcher_value 均为 `cdn.ampproject.org`，但 v2fly matcher 为 `domain`，sing matcher 为 `domain_suffix`，匹配语义不同，不得直接等价映射。
- 属性表示不同：v2fly 原始规则携带 `@cn`，canonical `rule_attributes=["cn"]`；sing 以标签 `amp@cn` 的 `label_attribute="cn"` 表达，必须保留。
- stable / unstable SRS 均为 51 bytes，格式版本分别为 v1 / v2，压缩载荷一致；该事实不消除 matcher 语义差异。
- v2fly 固定 commit LICENSE 为 MIT，blob `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`；sing 两个固定 commit 的 LICENSE 路径均返回 404，许可证 unresolved。
- 本项无 include 链。完整机器可读证据：`reports/geosite-mapping-review-evidence/amp-cn.json`。处置：pending，不批准、不 override、不合并、不公开导出。


### CI 状态补充：amp@cn（最终核验）
- 对本轮计划更新提交 `2882163f13e354787eaac138213166ad1b057712` 查询 Actions push event，API 返回空 `workflow_runs` 数组；未触发 push workflow，没有本轮 CI 通过或失败结果。相关文件已从 GitHub Contents API 回读。


## 17. 单项来源级审查：anthropic@telemetry（2027-01-01）

- Mapping ID：`label-map-candidate:725733d8ce3ca575231dba7b8ba51711d7f88343eb310b035969bcb6d28a60e7`；队列第 9 项，双方各 2 条，exact overlap=0。
- 从固定 Artifact 18380389283 的完整 review queue 与 canonical JSONL 重新定位本项；JSONL SHA256 为 `bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`。核对全部 4 个 canonical IDs、source_record_ids、固定 commits、源路径、blob SHA、content SHA256、matcher、属性和 include_chain。
- v2fly 固定来源 `data/anthropic`，commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，blob `a22014bbce13aa97e8b628ca9147f3fc37711449`，SHA256 `59ad6a25a6d9759995777fe98f2cf30675199fad00546a0ffe027b95ec0776f0`；第 24、25 行分别为 `full:http-intake.logs.us5.datadoghq.com @telemetry` 和 `full:o1158394.ingest.us.sentry.io @telemetry`。固定 commit LICENSE 可读，声明 MIT。
- sing stable：`geosite-anthropic@telemetry.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `c52fa3dd870d673a2981b80ce11264c30d5dc3f0`，SHA256 `b1efc0f23f0a42ac43c096c3a4a548f3dd667d27340f6525110b8d1d11552987`，95 bytes，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `b08a694f0a62523f65ede30baca482a82cc1b420`，SHA256 `f2d5bdd6802cea638d3521a1108b695b895f0eca5d04753fbabfea8c496d2eae`，95 bytes，SRS v2。两份 SRS 均读取 GitHub base64 原始字节、独立解码并计算 SHA256，与 canonical manifest 一致。
- 两个 matcher value 虽相同，但 v2fly 为 `domain` 精确匹配，sing 为 `domain_suffix` 后缀匹配，语义不等价。v2fly 以规则属性 `@telemetry` 表达，sing 以标签 `anthropic@telemetry` 表达，需保留来源属性表示。
- v2fly 固定 commit LICENSE 为 MIT；sing stable / unstable 两个固定 commit 的 LICENSE 路径均返回 404，许可证 unresolved。无 include 链。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/anthropic-telemetry.json`。处置：pending，不批准、不 override、不合并、不公开导出。

### CI 状态补充：anthropic@telemetry
- 本轮证据与文档提交后按最终 commit 查询 Actions push event；是否触发以 API 返回为准。未触发 workflow 不得描述为 CI 通过。


## 18. 单项来源级审查：apple-music@cn（2027-01-01）

- Mapping ID：`label-map-candidate:e5e10944b7bd03a47e31ede947789615bcd0e06545f35682e0f6f670cd6e1558`；固定队列第 10 项，属性变体到基础标签候选；v2fly 8 条、sing 8 条、exact overlap=0。
- 从 Artifact 18380389283 的完整 review queue 定位候选，并从 251,107 条 canonical JSONL 中按目标标签及 `cn` 属性筛选完整记录；JSONL SHA256：`bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6`。核对 16 个 canonical IDs、source_record_ids、固定快照、文件路径、blob SHA、content SHA256、matcher、属性及 include_chain。
- v2fly：`v2fly/domain-list-community` commit `a54b319844636541ebe75d7b0d35cf390cd631a6`，文件 `data/apple-music`，blob `b21186110c925d528d29422406579353165faf23`，SHA256 `1c0d05ca8bb82644c9da541cf30e57b16747da3d6e0b0f80d046729b6f725d15`。第 15–22 行是八条 `full:<domain> @cn` 规则，matcher_type 均为 `domain`，rule_attributes 为 `["cn"]`。固定 commit 的 LICENSE 可读，blob `1f086538ba3a1d26f46ec44cfda12c2a0c4753a6`，声明 MIT。
- sing stable：`geosite-apple-music@cn.srs`，commit `5bc9041258ec02e28d4a92d26524bdb3cbb3097f`，blob `2b910d34b27ff1df6fb36a28505fe0e88cbddbe9`，SHA256 `21e69784e983ddddddd8bf74d1b2a461188fa949af9ee20cc262c5df4571214d`，SRS v1。
- sing unstable：同路径，commit `8faf00604aab4e74f42767c5d8a221d75e1c47c6`，blob `7370b53abbe45a16b15d51cf4e8043ee17ca706c`，SHA256 `e1d46ce26051490b95fd4ebadd90c305d73d72bf1829f2647c89f4743854bbd3`，SRS v2。两份 SRS 均通过 GitHub Contents API base64 读取；manifest 中分别保留格式版本及内容 SHA256。
- 八个 matcher value 在两侧逐一相同，但 v2fly 为 `domain` 精确域名匹配，sing 为 `domain_suffix` 后缀匹配，不能视为语义等价。v2fly 将 `cn` 记为逐条规则属性；sing 将其记为标签属性 `apple-music@cn`。候选仅覆盖八条 CN full-domain 记录，不涵盖 `apple-music` 基础标签的其他 domain_suffix 规则。
- v2fly 固定 commit LICENSE 为 MIT；sing stable 与 unstable 两个固定 commit 的 LICENSE 均返回 404，许可证 unresolved。全部 include_chain 为空。
- 单项机器可读证据：`reports/geosite-mapping-review-evidence/apple-music-cn.json`。处置：pending，不批准、不 override、不合并、不公开导出。
