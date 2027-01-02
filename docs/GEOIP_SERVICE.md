# GEOIP 服务集（geoip-service，Loyalsoldier/geoip）

2027-01-02 用户批准按上游许可全链纳入。共同事实源（采集/许可证/
保留口径）见 Source 仓 `docs/GEOIP_SERVICE.md`；本文件记录
Database 标准化口径。

## 命名空间与语义

- 类别 `geoip-service/{cloudflare,cloudfront,facebook,fastly,google,netflix,private,telegram,tor,twitter}`，记录
  `semantics=service-prefix`，新增字段 `category`（十类别枚举），
  `country_code` 恒为 null。
- 与 `geoip-country`（DB-IP IP 地理位置国家，semantics
  `ip-geolocation-country`）、`rir-country`（RIR 注册国家）严格
  分开：服务前缀集不是国家数据，不得冒充地理位置或注册国家，
  永不合并。
- 不生成 `geoip.dat`；V2Ray/Xray 由 Rules 以显式 ip 路由片段
  `geoip-service/<svc>.json` 分发。

## 输入与 pin

- Source 归档 `sources/geoip/loyalsoldier/service/202612310016/`
  （Loyalsoldier/geoip Release `202612310016`，release 分支提交
  `5f9d62ce7792bc54d7ce7597baed6194d9519b3a`）：`text/` 十类别
  纯 CIDR 文件 + 双许可证文本 + `UPSTREAM_MANIFEST.json` /
  `UPSTREAM_NOTICE.md`。
- 条数：cloudflare 917（837/80）、cloudfront 249（184/65）、
  facebook 124（80/44）、fastly 95（57/38）、google 6,733
  （3,036/3,697）、netflix 122（36/86）、private 28（16/12）、
  telegram 12（8/4）、tor 739（739/0）、twitter 20（17/3），
  合计 9,039（v4 5,010 / v6 4,029），全部唯一规范 CIDR。
  2027-01-02 补齐上游全部服务类（原四类 + cloudflare/
  cloudfront/facebook/fastly/tor/private），同一固定发行。

## 解析与产物

- `tools/parse_loyalsoldier_geoip_service.py`：manifest pin /
  许可证 / 署名 / 每文件哈希 / 字节数 / 条数 / 家族计数逐项
  fail-closed；非规范 CIDR、重复、类别外文件一律拒绝。
- snapshot 产物：`geoip/loyalsoldier-geoip-service.records.jsonl`
  + `.source-files.jsonl`（10 文件，含双许可证文件哈希）+
  `loyalsoldier-geoip-service-summary.json`；schema 见
  `schemas/geoip-source-record.schema.json`（semantics 新增
  `service-prefix`、新增 `category`）与
  `schemas/geoip-loyalsoldier-source-file.schema.json`。
- 内部 snapshot schema 升至 1.4.0、八来源；`counts.
  loyalsoldier_geoip_service` 记录十类别条数；
  `validate_internal_snapshot.py` 逐条校验 source_file_id /
  category / semantics / country_code=null / 规范 CIDR / 重复 /
  计数与家族对账，双许可证文件路径集与哈希一并校验。

## 许可证与署名

- 许可证字符串全链逐字：`CC-BY-SA-4.0 AND GPL-3.0-only`
  （上游仓库根目录并列 CC-BY-SA-4.0 与 GPL-3.0 两份文本且未
  划分代码/数据范围，两份文本随 snapshot `licenses/
  loyalsoldier-CC-BY-SA-4.0-LICENSE` +
  `loyalsoldier-GPL-3.0-LICENSE` 一并携带）。
- 署名文本全链逐字：`GeoIP service prefix sets by
  Loyalsoldier/geoip (CC-BY-SA-4.0 / GPL-3.0); This product
  includes GeoLite2 data created by MaxMind, available from
  https://www.maxmind.com.`
- 来源构成（上游 README/config 核实）：google = 官方 feed
  （goog.json/cloud.json）∪ MaxMind GeoLite2 ASN 筛选（45 ASN）；
  telegram = 官方 cidr.txt ∪ ASN（5）；netflix/twitter 纯
  MaxMind ASN（各 4），无官方 feed；逐条 provenance 上游未标注、
  不可切分，故整集按双许可 + MaxMind 义务处理。
- 保留口径：仅最新版分发；旧版停止分发并在 30 天内销毁
  （MaxMind GeoLite EULA）；Source 只归档最新版目录，pin 升级
  同提交移除旧目录；dist 旧 tag 在新版发布后 30 天内删除。
  Git 历史/fork 无法抹除，如实记录。
- `public_export=false` 不变：snapshot 仍为内部产物，分发由
  Rules 按署名/share-alike/30 天义务执行；放行范围仅限该四
  类别固定发行，`geoip.maxmind.geolite2` 镜像源仍 restricted。
