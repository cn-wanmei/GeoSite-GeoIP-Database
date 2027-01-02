# 属性变体派生（sing A+C，2027-01-02）

> 用户决策 **A+C**：sing-geosite 数据**不放行**（`license_status=review`、
> `public_export_allowed=false` 不变，继续隔离）；属性变体类别改由
> v2fly（MIT）canonical 的 `rule_attributes` 自行派生补齐。全程不读取
> sing 明细，派生结果不冒充 sing 数据。

## 1. 核实：所谓「sing 独有约 463 个变体」到底缺什么

pin 2027-01-02（v2fly `6b562c47`、sing stable `7eae2783`）全量复算：

- sing 2,035 标签 = 1,572 基础标签（与 v2fly 一一对应，无 sing 独有
  基础类别）+ **463 个单属性变体**（@cn 157、@ads 135、@telemetry
  109、@!cn 62）。
- 本项目此前按**属性精确集合**命名变体：`label@ads+telemetry` 是
  属性集恰为 {ads, telemetry} 的规则，`label@ads` 只含属性集恰为
  {ads} 的规则。由此产生两个缺口：
  - **100 个单属性变体名不存在**（734 条规则）：这些标签的 @ads /
    @telemetry 等规则全部同时带第二个属性，精确集合命名下只有
    `label@ads+telemetry`，没有 `label@ads`。这 100 个正是决策包中
    「sing-only 属性变体名」。
  - **101 个已有单属性变体内容不全**（少 2,444 个值）：多属性规则
    未进入其任一单属性变体，与 geosite.dat 的属性过滤语义
    （`GEOSITE,label@ads` 命中所有带 ads 属性的规则）不一致。

## 2. 派生规则（可证明）

对 v2fly canonical 中标签 `label` 的每条规则（属性集 `A`）：

- `label@a` = { label 中属性含 `a` 的全部规则 }（单属性派生变体）；
- `label@a+b` = { label 中属性集恰为 {a, b} 的规则 }（既有精确集合
  变体，保留兼容，不删除任何已分发文件）；
- 基础标签 `label` 不变，含全部规则。

证明义务（工具与门禁逐项断言，任一失败即 fail-closed）：

1. 每个单属性变体 ⊆ 基础标签；
2. 精确集合变体并集 = 单属性变体并集（按标签标注）——派生不增删
   任何规则的变体成员资格，只按属性重新划分；
3. 每个精确集合变体 ⊆ 其命名的每个单属性变体；
4. Rules dist canonical 门禁从 canonical entries 独立重算全部变体
   命名空间并与渲染结果逐值相等（rendered+unsupported=canonical
   逐类别、catalog 类别集合相等、geosite.dat 全解码比对不变）。

## 3. pin 2027-01-02 量化结果

`tools/attribute_variant_derivation.py` 只读 v2fly canonical
（122,094 条，SHA256 见摘要）生成
`reports/attribute-variants/summary.json`（只计数/哈希）：

| 项 | 数值 |
|---|---:|
| 基础标签 | 1,572 |
| 精确集合变体（派生前） | 502（11,418 值） |
| 单属性派生变体 | 484（13,010 值；@cn 171/@ads 136/@telemetry 111/@!cn 66） |
| 新增单属性变体 | **100（734 条）**：@telemetry 68、@ads 25、@!cn 4、@cn 3 |
| 内容扩充的已有单属性变体 | 101（+2,444 值） |
| 变体类别总数 | 502 → **602** |
| geosite 类别总数（基础+变体，不含 felixonmars 三类） | 2,074 → **2,174** |

派生单属性集覆盖全部 463 个 sing 变体名，另有 21 个 v2fly 独有
单属性变体（sing 未生成）；覆盖关系只用标签名计数核对，未把 sing
规则明细写入公开树。sing-only 规则本体（版本差/展开差）不因此
进入分发——那仍是 GPL 数据，维持不放行。

## 4. 落点与分发

- Database：本工具 + 摘要 + 本文档（跨仓计数/哈希锚点）。
- Rules：IR 层派生放置（`internal_snapshot.collect_ir`，Egern 独立
  生成器与内部对账工具同步），全客户端渲染（mihomo classical/domain
  + .mrs、sing-box JSON + .srs、egern *_set、surge/loon/quantumult-x
  .list；v2ray/xray 经 geosite.dat 属性过滤，dat 类别数不变），
  canonical 门禁新增派生证明断言，变异回归覆盖派生类别丢规则/
  外来规则/整类缺失。
- 本次**不发布 dist**：等统一分发时随新 tag 生效（新增 100 类别文件
  ×各客户端、101 类别内容扩充；上一版比较为纯新增+扩充，无路径
  删除）。
