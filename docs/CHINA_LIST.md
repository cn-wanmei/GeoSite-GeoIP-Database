# china-list / google-cn / apple-cn 类别（felixonmars/dnsmasq-china-list）

2027-01-02 用户批准：新增 `china-list` 类别，WTFPL 对该来源放行；
同日用户要求补齐 `google-cn` / `apple-cn`（此前范围外、另设类别，
本次批准另设），与用户现用 MetaCubeX/meta-rules-dat 配置等量。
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
- **`google-cn` / `apple-cn`（2027-01-02 补齐）**：来源分别为
  `google.china.conf` / `apple.china.conf`（可选厂商表），另设独立
  类别，**不并入 china-list，也不并入 v2fly `google`/`apple`**。
  matcher 全部为 **`domain`（full/精确）**，与 MetaCubeX
  meta-rules-dat 把两表按 `full:` 编译一致：只匹配列出的主机名本身，
  不匹配其子域。**语义差异决策**：dnsmasq `server=/domain/` 原义是
  后缀（本身+子域），china-list 按原义取 domain_suffix；但
  google-cn/apple-cn 的等量目标是用户现用 Meta 配置，改成
  domain_suffix 会扩大到未列出子域、与 Meta 集不等量，故此处
  刻意取更窄的精确语义并在此明示，不冒充 dnsmasq 原义。
- 范围外：`bogus-nxdomain.china.conf`（NXDOMAIN 劫持地址，非域名）
  不进入任何类别。

## 接口约定

| 项 | 值 |
|---|---|
| source_id | `geosite.felixonmars.dnsmasq-china-list`（含三类别） |
| upstream_repository | `felixonmars/dnsmasq-china-list` |
| 类别名（target_label） | `china-list` / `google-cn` / `apple-cn` |
| matcher_type | china-list=`domain_suffix`；google-cn/apple-cn=`domain`（full/精确）（均无属性、无 invert、无逻辑上下文） |
| source_family | `felixonmars/dnsmasq-china-list` |
| license / scope / status | `WTFPL` / `repository` / `approved`（仅此来源，2027-01-02 用户批准） |
| Source 路径 | `sources/geosite/felixonmars/dnsmasq-china-list/`（`UPSTREAM_MANIFEST.json` + 数据文件 + `LICENSE`） |
| snapshot 数据文件 | `geosite/{china-list,google-cn,apple-cn}-canonical.jsonl` + 各自 `-summary.json`（canonical 三文件独立） |
| snapshot counts | `counts.china_list` / `counts.google_cn` / `counts.apple_cn`（见下） |
| manifest schema | `internal-snapshot-manifest` **1.3.0**（七来源，含 DB-IP；1.2.0 为 DB-IP 批次，1.1.0 为 china-list 批次，旧 snapshot 不再被新 validator 接受，历史 artifact 以其自身 manifest 为准） |

Source manifest 若带 `license_status` 字段必须为 `approved`，否则
fail-closed；当前 Source manifest 未带该字段，批准状态由 Database
构建器 pin（source_id + commit + WTFPL 三者绑定）承载，任一漂移即拒绝。
WTFPL 出现在任何其他来源（包括 v2fly）一律拒绝：validator 的
allowlist 是 source_id → (repository, license, scope) 精确映射。

## 管线

```text
Source UPSTREAM_MANIFEST.json + accelerated/google/apple .china.conf
  → tools/parse_china_list.py [--category china-list|google-cn|apple-cn]
      （manifest 身份/许可证/commit 门禁；文件 size/SHA256/Git blob 校验；
        逐行 server=/domain/resolver，非法行 fail-closed；
        输出 rule records + 对账 summary）
  → validate_geosite_rule_records.py --schema schemas/china-list-rule-record.schema.json
  → canonicalize_geosite_candidates.py --china-list（每类别单独调用）
      （独立 source family 去重，provenance 合并；不与 v2fly/sing 合并；
        label↔matcher 配对门禁：china-list=suffix、google/apple-cn=domain）
  → validate_geosite_canonical_candidates.py
  → build_internal_snapshot.py 并入内部 snapshot（七来源，schema 1.3.0）
      （counts.china_list/google_cn/apple_cn、licenses/china-list-LICENSE、
        manifest sources 中 felixonmars file_count=3）
  → validate_internal_snapshot.py
      （allowlist、三类别标签/matcher/WTFPL 逐条门禁、计数勾稽）
```

canonical-full（v2fly+sing，mapping evidence 用）**不**包含
china-list/google-cn/apple-cn，避免污染既有 mapping 证据与批准批次；
三类别 canonical 各自独立成文件。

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

### google-cn / apple-cn 逐条对账（同 pin 1353593d，2027-01-02 实测）

| 口径 | google-cn | apple-cn |
|---|---:|---:|
| 文件 | `google.china.conf` | `apple.china.conf` |
| 文件总行数 | 117 | 165 |
| 空行 / 注释行 | 3 / 2 | 0 / 0 |
| `server=/domain/resolver` 解析条数 | 112 | 165 |
| 唯一域名 / 重复 | 112 / 0 | 165 / 0 |
| canonical 去重后（domain/full） | 112 | 165 |
| 单标签条目 | 0 | 0 |
| resolver | 全部 `114.114.114.114` | 全部 `114.114.114.114` |

恒等式：117 = 3 + 2 + 112；165 = 0 + 0 + 165。google 文件 SHA256
`ac6d5a7f…`、Git blob `7d0ccfef…`、5,219 bytes；apple SHA256
`5b85e3fe…`、Git blob `21c50b97…`、8,055 bytes，均与 Source
manifest 一致（其 entry_count/unique 亦为 112/112、165/165）。
独立复算（grep/sed/sort 第二实现）与解析器/canonical 逐条一致；
`--assert-pinned-counts` 对以上真值 fail-closed。注意：117 是
google 文件总行数，条目数是 112，不要把行数当条数对外宣称。

## 底线

- `public_export=false` 不变：三类别进入内部 snapshot 不等于
  公开导出批准；公开分发仍须单独决策（WTFPL 放行解决的是许可证
  门禁，不是发布门禁）。
- review/restricted 数据不因此获得任何权利；sing 隔离不变。
- 升级 pin 时必须重跑逐条对账并更新 `PINNED_COUNTS`，不得静默改数。
