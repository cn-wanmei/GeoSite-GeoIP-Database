# china-list 类别（felixonmars/dnsmasq-china-list）

2027-01-02 用户批准：新增 `china-list` 类别，WTFPL 对该来源放行。
本文是 Database 侧的接口约定；Source 侧采集与 Rules 侧渲染按此对接。

## 语义（不冒充、不合并）

- 来源：`felixonmars/dnsmasq-china-list` 的
  `accelerated-domains.china.conf`（上游「在中国大陆加速解析」的域名表，
  入选标准为 NS 位于大陆或经大陆 DNS 解析到大陆 IP 等）。
- 类别名：**`china-list`**，matcher 全部为 **`domain_suffix`**。
  dnsmasq `server=/<domain>/<resolver>` 表示该域名及其子域使用指定
  解析器，与 domain_suffix 的「本身+子域」匹配一致；解析器地址
  （上游固定 `114.114.114.114`）只保留在 provenance，不带路由语义。
- **`china-list` 不是 `cn`、不是 `geolocation-cn`**：后两者是 v2fly
  策展的 include 树（`cn` 8,887 条、`geolocation-cn` 8,856 条量级），
  china-list 是 107,645 条的解析加速表。两者重叠但互不包含、口径不同；
  本项目永不把 china-list 合并、改名或冒充为 cn/geolocation-cn，
  也不反向把 cn 条目并入 china-list。需要「大 cn」口径的客户端应
  显式组合两个类别并自行承担语义。
- 单标签条目（`cn`、`top`、`wang`、`xn--55qx5d`、`xn--fiqs8s`、
  `xn--io0a7i`，共 6 条）是上游原样条目，作为 domain_suffix 保留，
  表示整个 TLD 后缀；不删除、不改写。
- 范围外：`apple.china.conf` / `google.china.conf`（可选厂商表）、
  `bogus-nxdomain.china.conf`（NXDOMAIN 劫持地址，非域名）不进入
  china-list；如需接入须另行决策、另设类别。

## 接口约定

| 项 | 值 |
|---|---|
| source_id | `geosite.felixonmars.dnsmasq-china-list`（含 `china-list`） |
| upstream_repository | `felixonmars/dnsmasq-china-list` |
| 类别名（target_label） | `china-list` |
| matcher_type | `domain_suffix`（无属性、无 invert、无逻辑上下文） |
| source_family | `felixonmars/dnsmasq-china-list` |
| license / scope / status | `WTFPL` / `repository` / `approved`（仅此来源，2027-01-02 用户批准） |
| Source 路径 | `sources/geosite/felixonmars/dnsmasq-china-list/`（`UPSTREAM_MANIFEST.json` + 数据文件 + `LICENSE`） |
| snapshot 数据文件 | `geosite/china-list-canonical.jsonl` + `geosite/china-list-summary.json` |
| snapshot counts | `counts.china_list`（见下） |
| manifest schema | `internal-snapshot-manifest` **1.1.0**（六来源；旧 1.0.0 snapshot 不再被新 validator 接受，历史 artifact 以其自身 manifest 为准） |

Source manifest 若带 `license_status` 字段必须为 `approved`，否则
fail-closed；当前 Source manifest 未带该字段，批准状态由 Database
构建器 pin（source_id + commit + WTFPL 三者绑定）承载，任一漂移即拒绝。
WTFPL 出现在任何其他来源（包括 v2fly）一律拒绝：validator 的
allowlist 是 source_id → (repository, license, scope) 精确映射。

## 管线

```text
Source UPSTREAM_MANIFEST.json + accelerated-domains.china.conf
  → tools/parse_china_list.py
      （manifest 身份/许可证/commit 门禁；文件 size/SHA256/Git blob 校验；
        逐行 server=/domain/resolver，非法行 fail-closed；
        输出 rule records + 对账 summary）
  → validate_geosite_rule_records.py --schema schemas/china-list-rule-record.schema.json
  → canonicalize_geosite_candidates.py --china-list
      （独立 source family 去重，provenance 合并；不与 v2fly/sing 合并）
  → validate_geosite_canonical_candidates.py
  → build_internal_snapshot.py 并入内部 snapshot（六来源）
      （counts.china_list、licenses/china-list-LICENSE、manifest sources）
  → validate_internal_snapshot.py
      （allowlist、china-list 标签/matcher/WTFPL 逐条门禁、计数勾稽）
```

canonical-full（v2fly+sing，mapping evidence 用）**不**包含 china-list，
避免污染既有 mapping 证据与批准批次；china-list canonical 独立成文件。

## 逐条对账（pin 1353593d，2027-01-02 实测）

上游 pin：`1353593db277f38fc4fad54ead95b9671183c342`（Source 并行阶段
2027-01-02 更新归档，Source main `80d1014789dec0d153d2e1f03ef8fba788f72dd1`；
snapshot workflow 的 Source pin 已同步至该 commit，v2fly/ipverse pin
不变。Source 若再更新 pin，须以独立 PR 同步本仓 `CHINA_PIN` 与
`PINNED_COUNTS`，构建器对漂移 fail-closed）。

| 口径 | 条数 |
|---|---|
| 文件总行数 | 107,651 |
| 注释行 | 6 |
| 空行 | 0 |
| `server=/domain/resolver` 解析条数 | 107,645 |
| 唯一域名 | 107,645 |
| 重复条数 | 0 |
| canonical 去重后 | 107,645 |
| 单标签（TLD）条目 | 6 |
| resolver | 全部 `114.114.114.114`（107,645） |

恒等式：107,651 = 6 + 0 + 107,645；107,645 − 107,645 = 0（重复）。
文件 SHA256 `9b6fd0a0…`、Git blob `18662c48…`、3,940,289 bytes，
与 Source manifest 一致（其 entry_count/unique 亦为 107,645/107,645）。
独立复算（grep/sed/sort 第二实现）：`server=/` 行 107,645、唯一域名
107,645、重复域名 0，与解析器/canonical 逐条一致。
`--assert-pinned-counts` 对以上真值 fail-closed。

## 底线

- `public_export=false` 不变：china-list 进入内部 snapshot 不等于
  公开导出批准；公开分发仍须单独决策（WTFPL 放行解决的是许可证
  门禁，不是发布门禁）。
- review/restricted 数据不因此获得任何权利；sing 隔离不变。
- 升级 pin 时必须重跑逐条对账并更新 `PINNED_COUNTS`，不得静默改数。
