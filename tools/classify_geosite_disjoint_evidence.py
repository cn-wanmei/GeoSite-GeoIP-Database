#!/usr/bin/env python3
"""Classify all persisted disjoint mapping evidence by matcher and attribute parity."""
import json
from collections import Counter, defaultdict
from pathlib import Path

EVIDENCE_DIR=Path("reports/geosite-mapping-review-evidence")
OUT=Path("reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_001.md")

def main():
 files=sorted(EVIDENCE_DIR.glob("*.json"))
 docs=[json.loads(p.read_text(encoding="utf-8")) for p in files]
 ids=[x.get("mapping_id") for x in docs]
 if len(docs)!=110 or len(set(ids))!=110:
  raise SystemExit(f"expected 110 unique evidence records, got {len(docs)}")
 rows=[]; groups=defaultdict(list); matcher_groups=Counter(); licenses=Counter()
 for e in docs:
  v=e.get("rules",{}).get("v2fly",[]); s=e.get("rules",{}).get("sing",[])
  vp={(r.get("matcher_type"),r.get("matcher_value")) for r in v}
  sp={(r.get("matcher_type"),r.get("matcher_value")) for r in s}
  vv={r.get("matcher_value") for r in v}; sv={r.get("matcher_value") for r in s}
  va={a for r in v for a in (r.get("rule_attributes") or [])}
  sa={r.get("label_attribute") for r in s if r.get("label_attribute")}
  typed=len(vp&sp); value=len(vv&sv)
  vtypes=sorted({r.get("matcher_type") for r in v if r.get("matcher_type")})
  stypes=sorted({r.get("matcher_type") for r in s if r.get("matcher_type")})
  if not value: group="no_value_overlap"
  elif vp==sp and va==sa: group="exact_matcher_and_attribute_set"
  elif vp==sp: group="exact_matcher_attribute_mismatch"
  elif typed: group="partial_typed_matcher"
  else: group="same_value_matcher_mismatch"
  label=e.get("candidate",{}).get("sing_source_label",e.get("mapping_id","unknown"))
  include=e.get("provenance",{}).get("include_chain_count")
  if include is None:
   include=sum(1 for r in v+s for p in r.get("provenance",[]) if p.get("include_chain"))
  row={"label":label,"queue_position":e.get("queue_position",0),"v2":len(v),"sing":len(s),"typed":typed,"value":value,"vtypes":vtypes,"stypes":stypes,"vattrs":sorted(va),"sattrs":sorted(sa),"include":include,"group":group}
  rows.append(row); groups[group].append(row)
  matcher_groups[(" + ".join(vtypes) or "none")+" => "+(" + ".join(stypes) or "none")]+=1
  for x in e.get("source_license_evidence",{}).values():
   if x.get("declared_license"): licenses[x["declared_license"]]+=1
  if e.get("approved") is True or e.get("public_export_allowed") is not False:
   raise SystemExit("an evidence record unexpectedly approved/open; stop for manual reconciliation")
 total_typed=sum(x["typed"] for x in rows); total_value=sum(x["value"] for x in rows)
 lines=[
  "# GeoSite disjoint 110 项 matcher/attribute 自动分组报告",
  "",
  "- 范围：全部 110 份已持久化 disjoint 证据；只做自动分组，不修改任何候选状态。",
  f"- 证据文件数：{len(docs)}；唯一 mapping_id：{len(set(ids))}。",
  f"- 完全相同的 (matcher_type, matcher_value) 重叠总数：{total_typed}；同 matcher_value 重叠总数：{total_value}。",
  f"- rule_attributes 与 label_attribute 严格集合一致候选：{len(groups['exact_matcher_and_attribute_set'])}。",
  f"- matcher/value 集合一致但属性集合不一致：{len(groups['exact_matcher_attribute_mismatch'])}。",
  f"- 部分 typed matcher 重叠：{len(groups['partial_typed_matcher'])}。",
  f"- 同值但无 typed matcher 重叠：{len(groups['same_value_matcher_mismatch'])}。",
  f"- 无 matcher_value 重叠：{len(groups['no_value_overlap'])}。",
  f"- evidence 中可读取到的 license 声明计数：{dict(licenses)}。",
  "",
  "## 决策边界",
  "",
  "1. 这是机器分组，不是语义或法律批准；rule_attributes 与 label_attribute 的严格集合比较只是风险筛查，不代表二者本来处于同一语义层。",
  "2. domain、domain_suffix、domain_regex、ip_cidr 等 matcher 必须保持类型差异；值相同不能推出匹配行为相同。",
  "3. include provenance、label scope 和 GPL-3.0-or-later 许可证适用范围仍需核验。",
  "4. 全部候选必须保持 pending；approved 0；override 0；public export false。",
  "",
  "## 分组明细",
  "",
 ]
 titles=[
  ("exact_matcher_and_attribute_set","A. matcher/value 与属性集合均一致"),
  ("exact_matcher_attribute_mismatch","B. matcher/value 一致但属性集合不一致"),
  ("partial_typed_matcher","C. 部分 typed matcher 重叠"),
  ("same_value_matcher_mismatch","D. 有同值但 matcher 类型不一致"),
  ("no_value_overlap","E. 无 matcher_value 重叠"),
 ]
 for key,title in titles:
  arr=groups[key]
  lines += [f"### {title}（{len(arr)} 项）",""]
  if not arr: lines += ["无。",""]; continue
  lines += ["| 候选 | v2fly | sing | typed overlap | value overlap | v2fly matcher | sing matcher | v2fly attrs | sing attrs | include |","|---|---:|---:|---:|---:|---|---|---|---|---:|"]
  for r in sorted(arr,key=lambda x:(x["queue_position"],x["label"])):
   lines.append(f"| {r['label']} | {r['v2']} | {r['sing']} | {r['typed']} | {r['value']} | {', '.join(r['vtypes'])} | {', '.join(r['stypes'])} | {', '.join(r['vattrs'])} | {', '.join(r['sattrs'])} | {r['include']} |")
  lines.append("")
 lines += ["## 下一步","",
  "- 先处理 A 组：核验 include provenance、许可证和 source label 语义；即使集合相同也不得跳过法律审查。",
  "- B 组建立显式 attribute translation/retention 规则；不能静默丢弃 v2fly 属性。",
  "- C 组拆分共同规则和残差。",
  "- D 组按 matcher 类型转换关系分组，评估直接 alias 不成立的候选。",
  "- E 组评估拒绝直接 alias 或作为独立标签保留。",
  "- 不自动批准任何项目。",""]
 OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps({"evidence":len(docs),"groups":{k:len(v) for k,v in groups.items()},"typed_overlap":total_typed,"value_overlap":total_value,"matcher_groups":matcher_groups.most_common()},ensure_ascii=False))
if __name__=="__main__": main()
