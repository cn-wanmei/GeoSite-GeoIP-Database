#!/usr/bin/env python3
"""Expand v2fly includes using upstream selective-inclusion semantics, retaining lineage."""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import defaultdict
from pathlib import Path
from analyze_v2fly_includes import analyze
def matches(rule_attrs,filters):
 positives={x for x in filters if not x.startswith("-")}
 negatives={x[1:] for x in filters if x.startswith("-")}
 return positives.issubset(set(rule_attrs)) and not (negatives & set(rule_attrs))
def expand(jsonl:Path,manifest:Path):
 graph=analyze(jsonl,manifest);s=graph["summary"]
 if s["missing_target_edge_count"] or s["cycle_component_count"]:raise ValueError("cannot expand includes with missing targets or cycles")
 labels={x["path"].split("/",1)[1] for x in json.loads(manifest.read_text(encoding="utf-8"))["files"]}
 local=defaultdict(list);includes=defaultdict(list)
 for no,line in enumerate(jsonl.read_text(encoding="utf-8").splitlines(),1):
  if not line.strip():continue
  r=json.loads(line);label=r["source_label"]
  if r["rule_type"]=="include":includes[label].append(r)
  else:local[label].append(r)
 import sys as _sys
 _sys.setrecursionlimit(max(10000,len(labels)*3))
 cache={};active=set()
 def resolve(label):
  if label in cache:return cache[label]
  if label in active:raise ValueError(f"include cycle detected while expanding {label}")
  active.add(label);items=[]
  for r in local.get(label,[]):
   items.append({"target_label":label,"rule_type":r["rule_type"],"rule_value":r["rule_value"],"attributes":r.get("attributes",[]),
    "origin":{"source_label":r["source_label"],"record_id":r["record_id"],"source_snapshot":r["source_snapshot"],"raw_line":r.get("raw_line")},
    "include_chain":[]})
  for edge in includes.get(label,[]):
   target=edge["rule_value"];filters=edge.get("attributes",[])
   for child in resolve(target):
    if not matches(child["attributes"],filters):continue
    chain=[{"from_label":label,"to_label":target,"attributes":filters,"include_record_id":edge["record_id"],
      "include_line":edge.get("source_snapshot",{}).get("line_number")}]+child["include_chain"]
    items.append({"target_label":label,"rule_type":child["rule_type"],"rule_value":child["rule_value"],
      "attributes":child["attributes"],"origin":child["origin"],"include_chain":chain})
  active.remove(label);cache[label]=items;return items
 output=[];per_label={};unique_total=0
 for label in sorted(labels):
  items=resolve(label);seen=set()
  for item in items:
   sig=json.dumps([item["rule_type"],item["rule_value"],item["attributes"]],ensure_ascii=False,separators=(",",":"))
   seen.add(sig)
   rid_material=json.dumps([label,item["origin"]["record_id"],item["include_chain"]],ensure_ascii=False,sort_keys=True,separators=(",",":"))
   output.append({"schema_version":"1.0.0","record_id":"v2fly-expanded:"+hashlib.sha256(rid_material.encode()).hexdigest(),
    "dataset_kind":"geosite","record_kind":"expanded-domain-rule","target_label":label,"rule_type":item["rule_type"],
    "rule_value":item["rule_value"],"attributes":item["attributes"],"origin":item["origin"],
    "include_chain":item["include_chain"],"public_export_allowed":False})
  per_label[label]={"expanded_contribution_count":len(items),"unique_rule_count":len(seen),"duplicate_contribution_count":len(items)-len(seen)}
  unique_total+=len(seen)
 summary={"schema_version":"1.0.0","source_id":graph["summary"]["source_id"],"upstream_commit":graph["summary"]["upstream_commit"],
  "source_label_count":len(labels),"source_rule_record_count":sum(len(x) for x in local.values()),
  "include_reference_count":sum(len(x) for x in includes.values()),"expanded_contribution_count":len(output),
  "unique_target_rule_count":unique_total,"duplicate_contribution_count":len(output)-unique_total,
  "missing_target_edge_count":0,"cycle_component_count":0,"selective_include_semantics":"all positive attributes required; all @-negative attributes excluded",
  "include_attributes_are_filters_not_rule_flags":True,"public_export_allowed":False,
  "scope_note":"Expanded contributions retain original rule attributes and complete include lineage. No deduplication, normalization, classification or publication approval is performed."}
 return output,{"summary":summary,"per_label":per_label}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--jsonl",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--summary",type=Path,required=True);a=p.parse_args()
 try:records,report=expand(a.jsonl,a.manifest)
 except (OSError,json.JSONDecodeError,KeyError,ValueError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in records),encoding="utf-8")
 a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 s=report["summary"];print(f"OK: expanded {s['include_reference_count']} include refs into {s['expanded_contribution_count']} contributions across {s['source_label_count']} labels; dedup disabled; export disabled");return 0
if __name__=="__main__":raise SystemExit(main())
