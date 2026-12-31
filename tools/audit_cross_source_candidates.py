#!/usr/bin/env python3
"""Audit exact cross-source GeoSite candidate overlaps without merging source families."""
from __future__ import annotations
import argparse,json,sys
from collections import Counter
from pathlib import Path
FAMILIES={"v2fly/domain-list-community","SagerNet/sing-geosite"}
def audit(path:Path):
 families_by_signature={};labels_by_family={x:set() for x in FAMILIES};v2fly_attr_rules={};sing_variant_rules={}
 for no,line in enumerate(path.open(encoding="utf-8"),1):
  if not line.strip():continue
  try:r=json.loads(line)
  except json.JSONDecodeError as exc:raise ValueError(f"invalid canonical JSONL line {no}: {exc}") from exc
  family=r.get("source_family")
  if family not in FAMILIES:raise ValueError(f"line {no}: unexpected source family {family}")
  label=r["target_label"];labels_by_family[family].add(label)
  sig=json.dumps({"target_label":label,"matcher_type":r["matcher_type"],"matcher_value":r["matcher_value"],
   "label_attribute":r.get("label_attribute"),"rule_attributes":r.get("rule_attributes",[]),
   "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False)},
   ensure_ascii=False,sort_keys=True,separators=(",",":"))
  families_by_signature.setdefault(sig,set()).add(family)
  rule_sig=json.dumps({"matcher_type":r["matcher_type"],"matcher_value":r["matcher_value"],
   "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False)},
   ensure_ascii=False,sort_keys=True,separators=(",",":"))
  if family=="v2fly/domain-list-community":
   for attr in r.get("rule_attributes",[]):
    v2fly_attr_rules.setdefault((label,attr),set()).add(rule_sig)
  elif r.get("label_attribute"):
   base=label.split("@",1)[0];sing_variant_rules.setdefault((base,r["label_attribute"]),set()).add(rule_sig)
 matched=Counter();types=Counter()
 for sig,families in families_by_signature.items():
  if len(families)>1:
   item=json.loads(sig);matched[item["target_label"]]+=1;types[item["matcher_type"]]+=1
 v=labels_by_family["v2fly/domain-list-community"];s=labels_by_family["SagerNet/sing-geosite"]
 v_only=sorted(v-s);s_only=sorted(s-v);shared=sorted(v&s)
 attr_keys=set(v2fly_attr_rules)|set(sing_variant_rules);attr_pairs=[]
 attr_overlap=attr_v_only=attr_s_only=0;attr_matcher_counts=Counter()
 for key in sorted(attr_keys):
  va=v2fly_attr_rules.get(key,set());sb=sing_variant_rules.get(key,set())
  overlap=va&sb;vonly=va-sb;sonly=sb-va
  attr_overlap+=len(overlap);attr_v_only+=len(vonly);attr_s_only+=len(sonly)
  for sig in overlap:attr_matcher_counts[json.loads(sig)["matcher_type"]]+=1
  attr_pairs.append({"base_label":key[0],"attribute":key[1],"v2fly_filtered_rule_count":len(va),
   "sing_attribute_variant_rule_count":len(sb),"exact_overlap_count":len(overlap),
   "v2fly_only_count":len(vonly),"sing_only_count":len(sonly)})
 attr_pairs.sort(key=lambda x:(x["exact_overlap_count"],x["base_label"],x["attribute"]),reverse=True)
 summary={"schema_version":"1.0.0","v2fly_label_count":len(v),"sing_geosite_label_count":len(s),
  "shared_label_count":len(shared),"v2fly_only_label_count":len(v_only),"sing_only_label_count":len(s_only),
  "sing_only_attribute_variant_count":sum("@" in x for x in s_only),
  "cross_source_exact_candidate_group_count":sum(1 for x in families_by_signature.values() if len(x)>1),
  "labels_with_exact_candidates":len(matched),"candidate_matcher_type_counts":dict(sorted(types.items())),
  "top_candidate_labels":[{"label":k,"exact_candidate_count":n} for k,n in matched.most_common(30)],
  "v2fly_attribute_pair_count":len(v2fly_attr_rules),"sing_attribute_variant_pair_count":len(sing_variant_rules),
  "attribute_variant_pair_union_count":len(attr_keys),"attribute_variant_pairs_with_both_sides":sum(1 for x in attr_pairs if x["v2fly_filtered_rule_count"] and x["sing_attribute_variant_rule_count"]),
  "v2fly_only_attribute_pair_count":sum(1 for x in attr_pairs if x["v2fly_filtered_rule_count"] and not x["sing_attribute_variant_rule_count"]),
  "sing_only_attribute_pair_count":sum(1 for x in attr_pairs if x["sing_attribute_variant_rule_count"] and not x["v2fly_filtered_rule_count"]),
  "attribute_variant_v2fly_filtered_rule_count":sum(len(x) for x in v2fly_attr_rules.values()),
  "attribute_variant_sing_rule_count":sum(len(x) for x in sing_variant_rules.values()),
  "attribute_variant_exact_overlap_rule_count":attr_overlap,"attribute_variant_v2fly_only_rule_count":attr_v_only,
  "attribute_variant_sing_only_rule_count":attr_s_only,"attribute_variant_overlap_matcher_counts":dict(sorted(attr_matcher_counts.items())),
  "top_attribute_variant_pairs":attr_pairs[:30],
  "v2fly_only_labels":v_only,"sing_only_labels":s_only,
  "cross_source_auto_merge_performed":False,"public_export_allowed":False,
  "scope_note":"Exact candidate identity requires same target label, matcher type/value, label/rule attributes, logical mode/invert and rule invert. Candidate overlap is evidence for review, not proof of equivalent license or automatic permission to merge."}
 if any("@" not in x for x in s_only):summary["sing_only_attribute_variant_count_verified"]=False
 else:summary["sing_only_attribute_variant_count_verified"]=True
 return summary
def markdown(s):
 lines=["# GeoSite 跨来源精确候选重叠审计","","## 来源标签覆盖",
 f"- v2fly labels：{s['v2fly_label_count']}",f"- sing-geosite labels：{s['sing_geosite_label_count']}",
 f"- 同名标签：{s['shared_label_count']}",f"- v2fly 独有标签：{s['v2fly_only_label_count']}（{', '.join(s['v2fly_only_labels'])}）",
 f"- sing 独有标签：{s['sing_only_label_count']}，其中属性变体：{s['sing_only_attribute_variant_count']}",
 "","## 精确候选重叠",
 f"- 跨来源 exact candidate groups：{s['cross_source_exact_candidate_group_count']}",
 f"- 存在精确候选的标签数：{s['labels_with_exact_candidates']}",
 "- matcher 分布："+json.dumps(s["candidate_matcher_type_counts"],ensure_ascii=False,sort_keys=True),
 "","## 精确候选最多的标签","","| 标签 | 候选规则数 |","|---|---:|"]
 for x in s["top_candidate_labels"]:lines.append(f"| {x['label']} | {x['exact_candidate_count']} |")
 lines+=["","## 属性变体候选（sing label@attribute 对应 v2fly base label 规则属性筛选）",
 f"- v2fly base-label/attribute pairs：{s['v2fly_attribute_pair_count']}",
 f"- sing attribute variants：{s['sing_attribute_variant_pair_count']}",
 f"- 两侧均有规则的属性对：{s['attribute_variant_pairs_with_both_sides']}",
 f"- v2fly 侧独有属性对：{s['v2fly_only_attribute_pair_count']}",
 f"- sing 侧独有属性对：{s['sing_only_attribute_pair_count']}",
 f"- v2fly filtered rule signatures：{s['attribute_variant_v2fly_filtered_rule_count']}",
 f"- sing attribute-variant rule signatures：{s['attribute_variant_sing_rule_count']}",
 f"- exact overlap：{s['attribute_variant_exact_overlap_rule_count']}",
 f"- v2fly-only：{s['attribute_variant_v2fly_only_rule_count']}",
 f"- sing-only：{s['attribute_variant_sing_only_rule_count']}",
 "","## 属性对重叠最多的项目","","| base label | attribute | v2fly filtered | sing variant | overlap | v2fly only | sing only |","|---|---|---:|---:|---:|---:|---:|"]
 for x in s["top_attribute_variant_pairs"][:20]:lines.append(f"| {x['base_label']} | {x['attribute']} | {x['v2fly_filtered_rule_count']} | {x['sing_attribute_variant_rule_count']} | {x['exact_overlap_count']} | {x['v2fly_only_count']} | {x['sing_only_count']} |")
 lines+=["","## 处理边界","","- 属性对比较将 v2fly base-label 中包含该 attribute 的规则，与 sing-geosite 对应 label@attribute 规则进行匹配；v2fly 规则可同时带其他属性。",
 "- 候选重叠仅用于人工/规则审查，不代表许可证相同或来源可以互相替代。",
 "- v2fly 与 sing 来源族仍隔离，不自动合并；所有记录 public_export_allowed=false。"]
 return "\n".join(lines)+"\n"
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--jsonl",type=Path,required=True);p.add_argument("--json",type=Path,required=True);p.add_argument("--markdown",type=Path,required=True);a=p.parse_args()
 try:s=audit(a.jsonl)
 except (OSError,ValueError,KeyError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.json.parent.mkdir(parents=True,exist_ok=True);a.json.write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text(markdown(s),encoding="utf-8")
 print(f"OK: {s['cross_source_exact_candidate_group_count']} exact cross-source candidates across {s['labels_with_exact_candidates']} labels; auto-merge disabled");return 0
if __name__=="__main__":raise SystemExit(main())
