#!/usr/bin/env python3
"""Audit exact cross-source GeoSite candidate overlaps without merging source families."""
from __future__ import annotations
import argparse,json,sys
from collections import Counter
from pathlib import Path
FAMILIES={"v2fly/domain-list-community","SagerNet/sing-geosite"}
def audit(path:Path):
 families_by_signature={};labels_by_family={x:set() for x in FAMILIES}
 for no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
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
 matched=Counter();types=Counter()
 for sig,families in families_by_signature.items():
  if len(families)>1:
   item=json.loads(sig);matched[item["target_label"]]+=1;types[item["matcher_type"]]+=1
 v=labels_by_family["v2fly/domain-list-community"];s=labels_by_family["SagerNet/sing-geosite"]
 v_only=sorted(v-s);s_only=sorted(s-v);shared=sorted(v&s)
 summary={"schema_version":"1.0.0","v2fly_label_count":len(v),"sing_geosite_label_count":len(s),
  "shared_label_count":len(shared),"v2fly_only_label_count":len(v_only),"sing_only_label_count":len(s_only),
  "sing_only_attribute_variant_count":sum("@" in x for x in s_only),
  "cross_source_exact_candidate_group_count":sum(1 for x in families_by_signature.values() if len(x)>1),
  "labels_with_exact_candidates":len(matched),"candidate_matcher_type_counts":dict(sorted(types.items())),
  "top_candidate_labels":[{"label":k,"exact_candidate_count":n} for k,n in matched.most_common(30)],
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
 lines+=["","## 处理边界","","- 候选重叠仅用于人工/规则审查，不代表许可证相同或来源可以互相替代。",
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
