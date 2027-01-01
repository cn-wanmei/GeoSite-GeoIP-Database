# GeoSite 语义签名冻结定义（semantic-signature/1 与 /2）

> 2027-01-01 ChatGPT 独立审查 R1 整改：决策包（`docs/STAGE2_DECISION_PACK.md` §1）
> 要求签名纳入 matcher type/value、label attribute、rule attributes、logical
> context、invert 全部字段，但实现 `semantic-signature/1` 实际排除了
> `label_attribute`（variant 比较时连 rule attributes 一并排除），与决策包不一致。
> 本文档冻结 `/2` 定义；`/1` 仅保留兼容读取已批准批次。

## semantic-signature/2（当前，新证据一律使用）

签名对象字段（全部纳入，canonical JSON 序列化后参与集合哈希）：

| 字段 | 来源 |
|---|---|
| `matcher_type` / `matcher_value` | canonical record 原值 |
| `label_attribute` | 归一化后（见下） |
| `rule_attributes` | 归一化残差（见下），排序去重 |
| `logical_context` / `invert` | canonical record 原值 |

### 属性层归一化规则

两源把同一属性作用域存在不同层：sing variant 记录
`label_attribute=ads, rule_attributes=[]`；v2fly 记录
`label_attribute=None, rule_attributes` 含 `ads`。直接逐字段比较会使等价集合
永远不等，因此 `/2` 只折叠「映射属性所在的那一层」：

```
effective = set(rule_attributes) ∪ ({label_attribute} if label_attribute else ∅)
variant 比较（映射属性 = A）:
  若 A ∈ effective：label_attribute := A，rule_attributes := sorted(effective − {A})
  若 A ∉ effective：保留记录自身 label_attribute 与 rule_attributes
same-name 比较（无映射属性）：label_attribute、rule_attributes 原样纳入
```

效果与边界：

- 等价集合仍相等：v2fly `[ads]`（label=None）与 sing `@ads`（label=ads）
  归一化后均为 `label_attribute=ads, rule_attributes=[]`。
- `label_attribute` 真正不一致 → 签名不同：sing `@cn` 记录在 `@ads` 映射下
  保留 `label_attribute=cn`；v2fly 缺 `ads` 的记录保留 `label_attribute=None`；
  same-name 比较中 variant 记录（label 非空）永不等于 base 记录。
- 残差属性仍纳入：v2fly `[ads, cn]` 与 sing `@ads` 归一化残差 `[cn]` vs `[]`
  不同——比 `/1` 更严格，`/2` 重新验证时个别 exact-set 可能降级为
  partial-overlap，属预期行为，须如实报告、不得调定义迁就旧计数。
- 有意等同的只有映射属性的存放层；canonical 记录始终分层保留原始
  `label_attribute` / `rule_attributes`，签名折叠不回写数据。

## semantic-signature/1（遗留，只读兼容）

字段：matcher_type/value、logical_context、invert；same-name 比较另含
rule_attributes；variant 比较排除全部属性，`label_attribute` 一律排除。
该定义已冻结不再修改，仅用于复现/核对已按 `/1` 批准批次所绑定的证据
（`build_evidence(..., signature_version="semantic-signature/1")` 或 CLI
`evidence --signature-version semantic-signature/1`）。

兼容与失效规则（R1+R3）：

- registry 批次以 `signature_version` 字段区分；新批次只能由 `/2` 证据
  生成（`build_batch` / `build_attribute_subset_batch` 拒绝 `/1` 证据）。
- 旧 `/1` 批次仅当当前证据仍是其绑定的那份 `/1` 证据（evidence /
  canonical hash、source_snapshots、签名版本全等）时可生成 alias；
  `/2` 证据下旧批准自动失效、回 pending 重审，禁止静默沿用。
- 1,654 项已按 `/2` 重新验证并完成额外 10% 多维分层抽样；选项 A 已撤销
  `/1` 批次并按 `/2` 重批 exact-set 1,465 项，第 1 步再批准 attribute
  子集 19 项（`/1` 子集 2 项失效保持 pending），active 合计 1,484 项。
