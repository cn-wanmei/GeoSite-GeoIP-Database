# DB-IP Country Lite 解析（geoip-country，CC BY 4.0）

## 类别与语义

- 类别：`geoip-country/<CC>`（Rules 命名空间 `geoip-country/CC`），semantics=`ip-geolocation-country`，dataset_kind=`ip-prefix`。
- 与 `rir-country`（ipverse country-ip-blocks，RIR 注册国家）命名、目录、catalog 严格分开：注册国家不是地理位置，地理位置也不冒充注册信息；两者不得合并。
- ZZ = 未知/保留，原样保留为 `geoip-country/zz`（18 区间/18 CIDR），不静默删除。

## 解析口径（逐条对账）

- 输入：Source 归档 `sources/geoip/dbip/country-lite/2027-01/dbip-country-lite-2027-01.csv.gz`（pin 见 Source docs/DBIP_COUNTRY_LITE.md）。
- 工具：`tools/parse_dbip_country_lite.py`。每条上游区间（start,end,CC）分解为最小 CIDR 集，每 CIDR 一条 canonical 记录；区间无重叠、国家代码 ISO alpha-2、(CC,CIDR) 无重复，任一异常 fail-closed。
- 计数：区间 664,531（IPv4 373,805 / IPv6 290,726）→ canonical CIDR 1,318,583（IPv4 612,591 / IPv6 705,992），251 个国家/地区代码；CN 9,970 区间 → 15,353 CIDR。钉版计数在 `build_internal_snapshot.PINNED_COUNTS["dbip_country_lite"]`，`--assert-pinned-counts` 漂移即失败。
- 产物：snapshot `geoip/dbip-country-lite.records.jsonl` + `.source-files.jsonl`（1 文件，含官方 MD5/SHA1、署名）+ `dbip-country-lite-summary.json`；schema 见 `schemas/geoip-source-record.schema.json`（semantics 新增）与 `schemas/geoip-dbip-source-file.schema.json`。

## Snapshot 与署名门禁

- snapshot schema 1.2.0、七来源 allowlist；CC-BY-4.0 仅 DB-IP 来源，`upstream_release=2027-01`（非 git commit，不伪造）。
- manifest sources 条目强制 `attribution_text="IP Geolocation by DB-IP — https://db-ip.com"` + `attribution_url`；`licenses/dbip-CC-BY-4.0-LICENSE` 随 snapshot 分发；校验器逐条复核 semantics/CIDR/国家/重复与计数勾稽，署名缺失即拒绝。
- public_export=false 不变；公开分发在 Rules dist 边界按许可断言，sing review 不进入。
