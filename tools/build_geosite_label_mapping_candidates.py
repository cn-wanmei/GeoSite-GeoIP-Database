#!/usr/bin/env python3
"""Create review-only label mapping candidates between v2fly and sing-geosite."""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import defaultdict
from pathlib import Path
V2="v2fly/domain-list-community";SING="SagerNet/sing-geosite"
def audit(path:Path):
 base_rules={V2:defaultdict(set),SING:defaultdict(set)}
 attr_rules=defaultdict(set);variant_rules=defaultdict(set);snapshots={}
 with path.open(encoding="utf-8") as handle:
  for no,line in enumerate(handle,1):
   if not line.strip():continue
   try:r=json.loads(line)
   except json.JSONDecodeError as exc:raise ValueError(f"invalid JSONL line {no}: {exc}") from exc
   family=r["source_family"];label=r["target_label"]
   if family not in {V2,SING}:raise ValueError(f"unexpected source family: {family}")
   for snap in r.get("source_snapshots",[]):
    snapshots[(snap["source_id"],snap["upstream_commit"],snap["upstream_repository"])]={
     "source_id":snap["source_id"],"upstream_commit":snap["upstream_commit"],"upstream_repository":snap["upstream_repository"]}
   semantic={"matcher_type":r["matcher_type"],"matcher_value":r["matcher_value"],
    "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False)}
   sem=json.dumps(semantic,ensure_ascii=False,sort_keys=True,separators=(",",":"))
   if family==V2:
    base_rules[V2][label].add(json.dumps({**semantic,"rule_attributes":r.get("rule_attributes",[])},ensure_ascii=False,sort_keys=True,separators=(",",":")))
    for attr in r.get("rule_attributes",[]):attr_rules[(label,attr)].add(sem)
   elif r.get("label_attribute"):
    base,attr=label.split("@",1);variant_rules[(base,attr)].add(sem)
   else:
    base_rules[SING][label].add(json.dumps({**semantic,"rule_attributes":r.get("rule_attributes",[])},ensure_ascii=False,sort_keys=True,separators=(",",":")))
 vlabels=set(base_rules[V2]);slabels=set(base_rules[SING]);shared=sorted(vlabels&slabels)
 candidates=[]
 for label in shared:
  a=base_rules[V2][label];b=base_rules[SING][label];overlap=a&b
  obj={"mapping_type":"same-name-base-label","sing_source_label":label,"v2fly_base_label":label,"attribute":None,
   "v2fly_rule_count":len(a),"sing_rule_count":len(b),"exact_overlap_count":len(overlap),
   "v2fly_only_count":len(a-b),"sing_only_count":len(b-a),"mapping_status":"candidate-review","public_export_allowed":False}
  obj["mapping_id"]="label-map-candidate:"+hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
  candidates.append(obj)
 attr_pairs=sorted(set(attr_rules)|set(variant_rules))
 for base,attr in attr_pairs:
  a=attr_rules.get((base,attr),set());b=variant_rules.get((base,attr),set())
  if not b:continue
  overlap=a&b
  obj={"mapping_type":"attribute-variant-to-base-label","sing_source_label":f"{base}@{attr}","v2fly_base_label":base,"attribute":attr,
   "v2fly_rule_count":len(a),"sing_rule_count":len(b),"exact_overlap_count":len(overlap),
   "v2fly_only_count":len(a-b),"sing_only_count":len(b-a),"mapping_status":"candidate-review","public_export_allowed":False}
  obj["mapping_id"]="label-map-candidate:"+hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
  candidates.append(obj)
 unmatched_attr=[{"v2fly_base_label":base,"attribute":attr,"v2fly_rule_count":len(attr_rules[(base,attr)])}
  for base,attr in attr_pairs if attr_rules.get((base,attr)) and not variant_rules.get((base,attr))]
 summary={"schema_version":"1.0.0","mapping_candidate_count":len(candidates),
  "same_name_base_label_candidate_count":len(shared),"attribute_variant_candidate_count":sum(1 for x in candidates if x["mapping_type"]=="attribute-variant-to-base-label"),
  "v2fly_only_base_label_count":len(vlabels-slabels),"v2fly_only_base_labels":sorted(vlabels-slabels),
  "sing_only_base_label_count":len(slabels-vlabels),"sing_only_base_labels":sorted(slabels-vlabels),
  "v2fly_only_attribute_pair_count":len(unmatched_attr),"v2fly_only_attribute_pairs":unmatched_attr,
  "same_name_base_exact_overlap_count":sum(x["exact_overlap_count"] for x in candidates if x["mapping_type"]=="same-name-base-label"),
  "attribute_variant_exact_overlap_count":sum(x["exact_overlap_count"] for x in candidates if x["mapping_type"]=="attribute-variant-to-base-label"),
  "candidate_status_counts":{"candidate-review":len(candidates)},"source_snapshots":[snapshots[k] for k in sorted(snapshots)],
  "approved_mapping_count":0,"auto_merge_performed":False,"public_export_allowed":False}
 return {"summary":summary,"candidates":candidates}
def markdown(report):
 s=report["summary"];lines=["# GeoSite 标签映射候选审查表","","## 汇总",
 f"- 候选映射：{s['mapping_candidate_count']}",f"- 同名基础标签：{s['same_name_base_label_candidate_count']}",
 f"- 属性变体到基础标签：{s['attribute_variant_candidate_count']}",
 f"- v2fly 独有基础标签：{', '.join(s['v2fly_only_base_labels'])}",
 f"- v2fly 独有属性组合：{s['v2fly_only_attribute_pair_count']}",
 f"- 同名标签精确重叠规则：{s['same_name_base_exact_overlap_count']}",
 f"- 属性变体精确重叠规则：{s['attribute_variant_exact_overlap_count']}",
 "- 已批准映射：0","- 所有候选状态：candidate-review",
 "","## 候选清单","","| sing 标签 | v2fly 基础标签 | 属性 | 类型 | v2fly 规则 | sing 规则 | 精确重叠 | v2fly 独有 | sing 独有 | 状态 |",
 "|---|---|---|---|---:|---:|---:|---:|---:|---|"]
 for x in report["candidates"]:
  lines.append(f"| {x['sing_source_label']} | {x['v2fly_base_label']} | {x['attribute'] or '-'} | {x['mapping_type']} | {x['v2fly_rule_count']} | {x['sing_rule_count']} | {x['exact_overlap_count']} | {x['v2fly_only_count']} | {x['sing_only_count']} | {x['mapping_status']} |")
 lines+=["","## 审核边界","","- 同名标签仅生成候选映射，不代表规则内容一致。",
 "- 属性变体比较将 v2fly 基础标签中带对应 attribute 的规则，与 sing 的 base@attribute 标签比较。",
 "- 所有映射仍需审核来源许可证、属性语义、规则差异和维护状态；不自动合并、不开放导出。"]
 return "\n".join(lines)+"\n"
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--jsonl",type=Path,required=True);p.add_argument("--json",type=Path,required=True);p.add_argument("--markdown",type=Path,required=True);a=p.parse_args()
 try:r=audit(a.jsonl)
 except (OSError,ValueError,KeyError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.json.parent.mkdir(parents=True,exist_ok=True);a.json.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text(markdown(r),encoding="utf-8")
 print(f"OK: {r['summary']['mapping_candidate_count']} label mapping candidates; approved=0; auto-merge disabled");return 0
if __name__=="__main__":raise SystemExit(main())
