# P2 前导点策略与 P3 小规模重新分档（2027-01-02）

底线不变：公开导出关闭（`public_export=false`）、sing
`license_status=review` 隔离、逐项明细只存内部存储、append-only、
三字段解耦（`mapping_decision=approved` / `license_status=review` /
`public_export_allowed=false`）。本文只记计数、策略与公开文档链接。

## canonical-leading-dot/1 策略（定版）

1. canonical 记录永远保留原始 `matcher_value`：sing 的 `.tld`
   不在 canonical 层改写为 `tld`，v2fly 的 `tld` 也不改写为 `.tld`。
   前导点归一化只用于 mapping 比较证明，证明字段
   （`leading_dot_count`、根列表 SHA256、裸根增量/已覆盖计数）随
   批准批次绑定，原始值可由 canonical + 证明完整复原。
2. 语义：`domain_suffix: .x` 仅匹配子域（`a.x`、`a.b.x`），不匹配
   裸根 `x`；`domain_suffix: x` 匹配本身 + 子域。两者形式不等价，
   差异恰为裸根主机集合。
3. 渲染要求（Rules 侧后续适配时执行）：能表达仅子域的客户端必须
   保留前导点（Mihomo domain behavior `.x`、sing-box
   `domain_suffix: [".x"]`）；只能表达本身+子域的格式
   （Mihomo classical `DOMAIN-SUFFIX,x` / `+.x`、Egern
   `domain_suffix: x`）会多匹配裸根，须在能力矩阵中如实标注，
   不得宣称等价。Egern 官方文档未记载前导点 `domain_suffix`
   语义，不得凭经验假设；`domain_wildcard: *.x` 只匹配一级子域，
   与 `.x`（任意层级）不等价。

## 最新官方文档检阅（2027-01-02）

| 客户端 | 最新版本 | 官方文档 | 结论 |
|---|---|---|---|
| Mihomo | v1.19.36（2026-12-24） | https://wiki.metacubex.one/en/handbook/syntax/ 、https://wiki.metacubex.one/en/config/rules/ 、https://wiki.metacubex.one/en/config/rule-providers/content/ | domain 通配 `.baidu.com` 仅子域不含本身，`+.baidu.com` 本身+子域，`DOMAIN-SUFFIX,google.com` 本身+子域；domain behavior 内容遵循通配语法（示例含 `.blogger.com`） |
| sing-box | v1.14.13 稳定（2026-12-31；另有 v1.15.0-beta.8 预览） | https://sing-box.sagernet.org/configuration/rule-set/headless-rule/ 、https://sing-box.sagernet.org/configuration/route/rule/ | `domain_suffix` 示例为 `.cn`；官方页只写 "Match domain suffix"，前导点仅子域语义以真实解析实测为准（见下） |
| Egern | 2.22.0（2026-12-11，App Store） | https://www.egernapp.com/docs/configuration/rules/ 、https://www.egernapp.com/docs/configuration/dns/ | DNS Forward 明确 `domain_suffix: cn` 匹配 `cn` 与 `example.cn`（本身+子域、点边界对齐）；rules 页未记载前导点语义，`domain_wildcard` 为 glob |

## 根域/子域行为测试（真实解析，2027-01-02）

Mihomo v1.19.36 本地实测（domain behavior payload
`.baidu` / `+.fox` / `cern`，classical `DOMAIN-SUFFIX,baidu`，
`-t` 解析通过后以 SOCKS 实测日志判定命中规则集）：

- `baidu` 未命中 domain 集的 `.baidu`（落到 classical
  `DOMAIN-SUFFIX,baidu`），`www.baidu`、`a.b.baidu` 命中 `.baidu`；
- `fox`、`www.fox`、`a.b.fox` 均命中 `+.fox`；
- `cern` 命中裸值精确匹配，`www.cern` 未命中。

sing-box v1.14.13 本地实测（rule-set `domain_suffix: [".baidu","fox"]`，
`check` 通过、`.srs` compile/decompile 往返保留 `.baidu` 原值，
SOCKS 实测日志判定 outbound）：

- `baidu` 走 direct（未命中 `.baidu`），`www.baidu`、`a.b.baidu`
  命中 block；
- `fox`、`www.fox`、`a.b.fox` 均命中 block（无点本身+子域）。

Egern 无桌面内核，未真机测试，维持 research 口径：仅以官方文档
为准（本身+子域），前导点行为未证实，不标 tested。

## P2 54 项分档

全量复算：54 项归一化后 matcher 集相等，前导点规则合计 991 条，
全部为单标签根（`.tld` 形），无多标签根；残差属性方向仅
equal / v2fly 超集。

| 档 | 项数 | 条件 | 结论 |
|---|---:|---|---|
| 可批 `leading-dot-single-label` | 48 | 前导点规则 1–8 条、根全单标签、前导点规则占标签 <50%、残差方向合格 | 批准；唯一主机增量为裸单标签根 56 个（另 8 个根已被同标签其他 matcher 覆盖，增量为零），逐项以计数+根列表哈希绑定 |
| 不可批（全前导点 TLD 集） | 6 | 前导点规则 == 标签全部规则（927 条） | 保持 pending；标签语义即 TLD 集，批准将整集改本身+子域，须单独决策或永久分开 |

## P3 62 项重新分档（小规模阈值 + overlap 证明）

阈值沿用已实现机制：归一化 v2fly-only matcher 1–20 条且
≤ v2fly 规则数 5%。2027-01-02 收紧：还须 overlap 证明
`uncovered_v2fly_only_count == 0`，即每条 v2fly-only matcher 的
主机集已被 sing 集覆盖（父后缀/前导点父后缀/精确/keyword 包含
等保守证明，未能证明即计 uncovered，fail-closed）。批准后不新增
任何主机，唯一可能增量仍是前导点规则的裸单标签根。

| 档 | 项数 | 说明 | 结论 |
|---|---:|---|---|
| 小规模且不扩大 | 25 | ≤20 条且 ≤5%，v2fly-only 合计 92 条全部已被 sing 覆盖，裸根增量 27 个 | 批准（100% 审计） |
| 小规模但扩大 | 11 | 满足规模阈值但存在 uncovered v2fly-only matcher | 保持 pending |
| 大规模 | 26 | 超阈值（条数或占比） | 保持 pending |

注：覆盖证明修正后（后缀根被前导点父后缀覆盖）有 2 项由
「小规模扩大」改判「不扩大」，已按修正后口径全量复算。

## 批准与勾稽结果

- P2 批次 `stage2-leading-dot-single-label-v2-20270102`：48 项，
  48/48 全量机器验证 + 分层抽样 12 项（small-diff 全查），0 错误。
- P3 批次 `stage2-matcher-subset-small-v2-20270102`：25 项，
  25/25 全量机器验证（100% 审计），0 错误。
- active 1,914 → 1,987；pending 118 → 45
  （P2 全前导点 6 + P3 小规模扩大 11 + P3 大规模 26 + P4 2）。
- 合并 snapshot 重建：251,107 − 60,554 = 190,553
  （v2fly 122,085 + sing 68,468，保留 sing 标签恰为 pending 45），
  `public_export=false`、`license_status=review`。
- 跨仓勾稽审计 39 项检查全过；内部备份 + 恢复演练通过
  （active=1,987）。明细（逐项名单、根列表、抽样清单）只存内部。
