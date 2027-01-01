# sing-geosite stable / unstable 语义差异报告

固定 stable commit：5bc9041258ec02e28d4a92d26524bdb3cbb3097f  
固定 unstable commit：8faf00604aab4e74f42767c5d8a221d75e1c47c6  
CI：Run 52985496842，success；66/66 tests。

| 指标 | stable | unstable |
|---|---:|---:|
| SRS 文件 | 2,032 | 2,032 |
| 规则记录 | 129,022 | 129,022 |
| SRS rule-set format version | 1 | 2 |

## 语义比较结果
- 共同唯一语义规则：129,022
- unstable 新增：0
- stable 移除：0
- 变化标签：0
- 结论：两个快照在域名规则语义上完全相同；但上游 commit、文件 SHA、Git blob SHA 和二进制格式版本不同，仍作为两个独立不可变快照保留。

比较签名保留标签、属性、规则类型和值、logical mode/invert 和规则级 invert；不把 SRS 格式版本和规则树位置索引当作语义差异。所有记录 public_export_allowed=false。

Artifact：18337384218，4,260,192 bytes，expires 2027-03-31。

> 文档治理（2027-01-02）：本报告的正确拼写路径为 `reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md`。旧拼写文件 `reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md` 仍被 `.github/workflows/parse-sing-geosite-srs.yml` 作为生成输出路径引用；在 Workflows 写权限（403）解决并同步 workflow 前保留旧文件，避免 CI 生成路径断裂，届时删除旧文件并只保留本路径。
