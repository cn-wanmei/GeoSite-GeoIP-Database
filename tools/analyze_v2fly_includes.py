#!/usr/bin/env python3
"""Build a provenance-preserving include dependency graph for v2fly GeoSite."""
from __future__ import annotations
import argparse,json,sys
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
def safe_label(path:str)->str:
 p=PurePosixPath(path)
 if p.is_absolute() or ".." in p.parts or len(p.parts)!=2 or p.parts[0]!="data": raise ValueError(f"unsafe v2fly manifest path: {path}")
 return p.parts[1]
def analyze(jsonl:Path,manifest:Path):
 m=json.loads(manifest.read_text(encoding="utf-8"));entries=m.get("files")
 if not isinstance(entries,list) or m.get("file_count")!=len(entries): raise ValueError("invalid v2fly manifest file_count")
 labels={safe_label(x.get("path","")) for x in entries}
 if len(labels)!=len(entries): raise ValueError("duplicate v2fly labels in manifest")
 edges=[];rule_counts=Counter()
 for no,line in enumerate(jsonl.read_text(encoding="utf-8").splitlines(),1):
  if not line.strip():continue
  try:r=json.loads(line)
  except json.JSONDecodeError as exc:raise ValueError(f"invalid JSONL line {no}: {exc}") from exc
  source=r.get("source_label");kind=r.get("rule_type")
  if source not in labels:raise ValueError(f"record line {no} has unknown source label {source!r}")
  if kind=="include":
   target=r.get("rule_value")
   if not isinstance(target,str) or not target:raise ValueError(f"empty include target at line {no}")
   attrs=r.get("attributes",[])
   if not isinstance(attrs,list) or any(not isinstance(x,str) for x in attrs):raise ValueError(f"invalid include attributes at line {no}")
   edges.append({"source":source,"target":target,"attributes":attrs,"line":r.get("source_snapshot",{}).get("line_number"),"record_id":r.get("record_id")})
  else:rule_counts[source]+=1
 adjacency=defaultdict(list)
 for e in edges:
  if e["target"] in labels:adjacency[e["source"]].append(e["target"])
 missing=[e for e in edges if e["target"] not in labels]
 # Tarjan SCC: report cycles, but do not expand or rewrite include directives.
 import sys as _sys
 _sys.setrecursionlimit(max(10000,len(labels)*3))
 index=0;stack=[];on_stack=set();indices={};low={};components=[]
 def visit(v):
  nonlocal index
  indices[v]=low[v]=index;index+=1;stack.append(v);on_stack.add(v)
  for w in adjacency.get(v,[]):
   if w not in indices:visit(w);low[v]=min(low[v],low[w])
   elif w in on_stack:low[v]=min(low[v],indices[w])
  if low[v]==indices[v]:
   comp=[]
   while True:
    w=stack.pop();on_stack.remove(w);comp.append(w)
    if w==v:break
   if len(comp)>1 or any(x==v for x in adjacency.get(v,[])):components.append(sorted(comp))
 for v in sorted(labels):
  if v not in indices:visit(v)
 indegree=Counter()
 for e in edges:
  if e["target"] in labels:indegree[e["target"]]+=1
 summary={
  "schema_version":"1.0.0","source_id":m.get("source_id"),"upstream_commit":m.get("commit_sha"),
  "node_count":len(labels),"parsed_label_count":len(rule_counts),"include_edge_count":len(edges),
  "unique_include_pair_count":len({(e["source"],e["target"],tuple(e["attributes"])) for e in edges}),
  "missing_target_edge_count":len(missing),"cycle_component_count":len(components),
  "self_loop_count":sum(1 for e in edges if e["source"]==e["target"]),
  "isolated_label_count":sum(1 for x in labels if not adjacency.get(x) and indegree[x]==0),
  "public_export_allowed":False,
  "expansion_performed":False,
  "scope_note":"Graph-only analysis. Include attributes are preserved as edge metadata; no expansion or semantic reinterpretation is performed."
 }
 return {"summary":summary,"missing_targets":missing,"cycle_components":components,
  "edges":edges,"label_rule_counts":dict(sorted(rule_counts.items()))}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--jsonl",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 try:result=analyze(a.jsonl,a.manifest)
 except (OSError,json.JSONDecodeError,ValueError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 s=result["summary"];print(f"OK: {s['node_count']} labels, {s['include_edge_count']} include edges, {s['missing_target_edge_count']} missing targets, {s['cycle_component_count']} cycles; expansion disabled");return 0
if __name__=="__main__":raise SystemExit(main())
