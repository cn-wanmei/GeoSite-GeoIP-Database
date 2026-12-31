# MetaCubeX GeoSite 34 个配置键依赖与许可证审计

审计日期：2026-12-31  
固定仓库：\`MetaCubeX/meta-rules-dat\`  
固定 commit：\`1c2632157e3aa3e80c66d0ac74a9bc620a61e18\`

## 1. 结论摘要

- \`configs/geosite.yaml\`：12 个 generator config keys。
- \`configs/geosite-lite.yaml\`：24 个 generator config keys。
- union：34 个唯一键。
- 其中 21 个键名与 v2fly 基础 GeoSite 标签相同；13 个键名不同。
- 这 34 个键是构建配置键，不是 34 条独立域名规则；必须保留其依赖关系和生成逻辑。
- 固定 MetaCubeX commit 的 Git tree 共 22 个文件，没有 \`community/data\` 目录，也没有 \`gfwlist2dnsmasq/temp-gfwlist.txt\`。MetaCubeX workflow 在构建时另外 checkout v2fly、meta-rules-converter、gfwlist2dnsmasq，并运行生成脚本。
- workflow 中多个输入使用浮动默认分支、main/master/release 或 @master，不能仅凭 MetaCubeX commit 复现完整构建输入。
- 本审计不批准 MetaCubeX 编译产物 geosite.dat/geosite.db/MRS/SRS 的归档或公开分发。

## 2. 21 个与 v2fly 基础标签同名的键

| 配置键 | 基础依赖 | 备注 |
|---|---|---|
| abema | v2fly:abema | 直接基础标签 |
| apple | v2fly:apple | 直接基础标签 |
| bahamut | v2fly:bahamut | 直接基础标签 |
| bilibili | v2fly:bilibili | 直接基础标签 |
| cloudflare | v2fly:cloudflare | 直接基础标签 |
| cn | v2fly:cn | 另合并 dnsmasq-china-list accelerated-domains.china.conf，并应用 cn-remove.txt |
| ehentai | v2fly:ehentai | 直接基础标签 |
| github | v2fly:github | 直接基础标签 |
| google | v2fly:google | 直接基础标签 |
| geolocation-!cn | v2fly:geolocation-!cn | 另 include gfw、增加域名并排除 @cn / .cn |
| microsoft | v2fly:microsoft | 直接基础标签 |
| netflix | v2fly:netflix | 直接基础标签 |
| onedrive | v2fly:onedrive | 直接基础标签 |
| openai | v2fly:openai | 直接基础标签 |
| pixiv | v2fly:pixiv | 直接基础标签 |
| private | v2fly:private | 直接基础标签 |
| spotify | v2fly:spotify | 直接基础标签 |
| telegram | v2fly:telegram | 直接基础标签 |
| tiktok | v2fly:tiktok | 直接基础标签 |
| twitter | v2fly:twitter | 直接基础标签 |
| youtube | v2fly:youtube | 直接基础标签 |

“同名”仅表示配置键名称和基础标签相同。cn 与 geolocation-!cn 是组合生成结果，不得误标成 v2fly 原始内容的逐字镜像。

## 3. 13 个不同名配置键与依赖

| 配置键 | 实际依赖 | 许可证/处理状态 |
|---|---|---|
| apple-cn | felixonmars/dnsmasq-china-list: apple.china.conf，as_full=true | WTFPL v2；Source 已归档，approved |
| applemusic | v2fly:apple-music | MIT；approved，需保留名称映射证据 |
| biliintl | xishang0128/rules:biliintl.list | 未发现明确 LICENSE；review，禁止导入公开规则 |
| gfw | gfwlist2dnsmasq/temp-gfwlist.txt | 由 GFWList 数据生成；GFWList LGPL-2.1，转换器代码 GPL-3.0；输出数据义务仍需单独审查 |
| google-cn | felixonmars/dnsmasq-china-list: google.china.conf，as_full=true | WTFPL v2；Source 已归档，approved |
| httpdns | v2fly:category-httpdns-cn | MIT；approved，需保留 derived-label 映射 |
| proxy | temp-gfwlist + include google/github/netflix + 自定义 additions/exclusions | 继承 GFWList 派生数据审查；不得仅因其他 include 来源已批准而整体批准 |
| proxymedia | v2fly:category-entertainment | MIT；approved，需保留名称映射证据 |
| sharepoint | xishang0128/rules:sharepoint.list | 未发现明确 LICENSE；review，禁止导入公开规则 |
| tracker | v2fly:category-pt + XIU2/TrackersListCollection:all.txt | XIU2 项目 GPL-3.0，但列表混合第三方来源；review，逐源许可未确认 |
| win-extra | crazy-max/WindowsSpyBlocker:data/hosts/extra.txt | MIT；Source 已归档，approved |
| win-spy | crazy-max/WindowsSpyBlocker:data/hosts/spy.txt | MIT；Source 已归档，approved |
| win-update | crazy-max/WindowsSpyBlocker:data/hosts/update.txt | MIT；Source 已归档，approved |

## 4. 关键组合规则

### cn
输入：v2fly \`cn\` + dnsmasq-china-list \`accelerated-domains.china.conf\`。排除 \`patches/cn-remove.txt\`。MetaCubeX 仓库整体 GPL-3.0；该 patch 文件仅代表配置补丁，不改变两份上游数据的许可证。

### geolocation-!cn
输入：v2fly \`geolocation-!cn\` + include \`gfw\`；增加 \`ipleak.net\`、\`browserleaks.org\`；排除属性 \`cn\` 和 \`.cn\` 后缀。因为依赖 gfw 派生数据，整体规则不能自动视为仅 MIT。

### proxy
输入：\`temp-gfwlist.txt\` + include \`google\`、\`github\`、\`netflix\`；增加 \`ipleak.net\`、\`browserleaks.org\`；排除属性 \`cn\` 和 \`.cn\`。必须继承 GFWList 派生数据的来源和许可义务。

### tracker
输入：v2fly \`category-pt\` + XIU2 TrackersListCollection \`all.txt\`。XIU2 仓库的 GPL-3.0 不能自动证明其中每个第三方 tracker 来源均可再分发；保持 review。

## 5. 许可证与可复现性边界

1. v2fly Domain List Community：MIT，Source 已固定 commit 和逐文件 SHA256/Git blob SHA。
2. dnsmasq-china-list：WTFPL v2，Source 已归档三份相关文件。
3. WindowsSpyBlocker：MIT，Source 已归档三份相关文件。
4. GFWList：LGPL-2.1，Source 已归档原始 gfwlist.txt 与 COPYING；转换输出尚未作为独立快照入库。
5. gfwlist2dnsmasq：转换工具许可证 GPL-3.0；工具许可证不应被误认为自动取代输入数据许可证，也不能据此忽略 GFWList 数据义务。
6. xishang0128/rules：未发现明确 LICENSE；biliintl/sharepoint 维持 review。
7. XIU2/TrackersListCollection：项目 GPL-3.0，但包含多来源列表；底层逐源授权未证实，维持 review。
8. MetaCubeX build workflow 对多个外部输入使用未固定的默认分支/浮动引用。构建产物不能仅凭 MetaCubeX commit 建立完整 provenance。

## 6. Database 导入建议

- 34 个键以 \`generator-config-key\` 元数据记录保存，逐键保留配置文件、配置 commit、依赖边、变换规则、许可证状态。
- 21 个同名基础标签可建立 candidate mapping；cn/geolocation-!cn 仍需保留组合依赖。
- applemusic、proxymedia、httpdns、tracker 等建立 derived-label 映射，必须附证据。
- biliintl/sharepoint 与 tracker 的第三方输入不得进入公开构建。
- gfw/proxy/geolocation-!cn 作为含 GFWList 派生输入的组合规则，先隔离审查。
- 当前不导入 MetaCubeX 编译产物，不开启 public_export_allowed。
