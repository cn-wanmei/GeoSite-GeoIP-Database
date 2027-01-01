#!/usr/bin/env python3
"""Build a provenance-aware, review-only GeoSite mapping queue."""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
V2="v2fly/domain-list-community";SING="SagerNet/sing-geosite"
DIMENSIONS=["label-definition","attribute-semantics","rule-content-differences","source-license","upstream-maintenance","provenance-completeness"]
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def full_sig(r): return canon({k:r.get(k) for k in ("matcher_type","matcher_value","label_attribute","rule_attributes","logical_context","invert")})
def attr_sig(r): return canon({k:r.get(k) for k in ("matcher_type","matcher_value","logical_context","invert")})
def sample(r):
 return {"canonical_id":r["canonical_id"],"target_label":r["target_label"],"matcher_type":r["matcher_type"],"matcher_value":r["matcher_value"],"label_attribute":r.get("label_attribute"),"rule_attributes":r.get("rule_attributes",[]),"logical_context":r.get("logical_context",[]),"invert":r.get("invert",False),"source_snapshot_ids":sorted({x["source_id"] for x in r.get("source_snapshots",[])})}
def build(mapping_path,canonical_path,limit=5):
 if limit<0: raise ValueError("sample limit must be non-negative")
 raw=mapping_path.read_bytes();doc=json.loads(raw);summary=doc.get("summary",{});candidates=doc.get("candidates")
 if not isinstance(candidates,list) or not candidates or summary.get("mapping_candidate_count")!=len(candidates): raise ValueError("mapping candidate count mismatch")
 if summary.get("approved_mapping_count")!=0 or summary.get("public_export_allowed") is not False: raise ValueError("mapping registry must remain review-only")
 seen=set();sv=defaultdict(list);ss=defaultdict(list);av=defaultdict(list);ass=defaultdict(list)
 for i,c in enumerate(candidates):
  mid=c.get("mapping_id")
  if not isinstance(mid,str) or mid in seen: raise ValueError(f"missing/duplicate mapping_id at {i}")
  seen.add(mid)
  if c.get("mapping_status")!="candidate-review" or c.get("public_export_allowed") is not False: raise ValueError(f"candidate not review-only: {mid}")
  if c["mapping_type"]=="same-name-base-label": sv[c["v2fly_base_label"]].append(i);ss[c["sing_source_label"]].append(i)
  elif c["mapping_type"]=="attribute-variant-to-base-label": av[(c["v2fly_base_label"],c["attribute"])].append(i);ass[c["sing_source_label"]].append(i)
  else: raise ValueError(f"unknown mapping type: {c['mapping_type']}")
 vd=[{} for _ in candidates];sd=[{} for _ in candidates];digest=hashlib.sha256();n=0
 with canonical_path.open("rb") as f:
  for line_no,line in enumerate(f,1):
   digest.update(line)
   if not line.strip(): continue
   try:r=json.loads(line)
   except json.JSONDecodeError as e: raise ValueError(f"invalid canonical JSONL line {line_no}: {e}") from e
   n+=1;fam=r.get("source_family");label=r.get("target_label")
   if fam==V2:
    key=full_sig(r);ev=sample(r)
    for i in sv.get(label,[]): vd[i].setdefault(key,ev)
    for a in set(r.get("rule_attributes",[])):
     key=attr_sig(r)
     for i in av.get((label,a),[]): vd[i].setdefault(key,ev)
   elif fam==SING:
    if r.get("label_attribute") is None:
     key=full_sig(r);ev=sample(r)
     for i in ss.get(label,[]): sd[i].setdefault(key,ev)
    else:
     key=attr_sig(r);ev=sample(r)
     for i in ass.get(label,[]): sd[i].setdefault(key,ev)
   else: raise ValueError(f"unexpected source family at line {line_no}: {fam}")
 items=[];classes=Counter();typed=Counter()
 for i,c in enumerate(candidates):
  v=vd[i];s=sd[i];vk=set(v);sk=set(s);over=vk&sk;vo=vk-sk;so=sk-vk
  actual=(len(vk),len(sk),len(over),len(vo),len(so))
  expected=(c["v2fly_rule_count"],c["sing_rule_count"],c["exact_overlap_count"],c["v2fly_only_count"],c["sing_only_count"])
  if actual!=expected: raise ValueError(f"candidate count mismatch {c['mapping_id']}: {actual} != {expected}")
  if len(over)==len(vk)==len(sk): cls,priority="exact-set","low"
  elif over: cls,priority="partial-overlap","normal"
  else: cls,priority="disjoint","high"
  classes[cls]+=1;typed[(c["mapping_type"],cls)]+=1
  def picks(keys,data): return [data[k] for k in sorted(keys)[:limit]]
  items.append({"mapping_id":c["mapping_id"],"mapping_type":c["mapping_type"],"sing_source_label":c["sing_source_label"],"v2fly_base_label":c["v2fly_base_label"],"attribute":c.get("attribute"),"review_class":cls,"priority":priority,
   "rule_counts":{"v2fly":len(vk),"sing":len(sk),"exact_overlap":len(over),"v2fly_only":len(vo),"sing_only":len(so)},
   "v2fly_only_samples":picks(vo,v),"sing_only_samples":picks(so,s),"review_dimensions":DIMENSIONS,"review_status":"pending","review_decision":None,"decision_evidence":[],"public_export_allowed":False})
 order={"high":0,"normal":1,"low":2};items.sort(key=lambda x:(order[x["priority"]],x["mapping_type"],x["sing_source_label"]))
 snaps=summary.get("source_snapshots",[])
 if not snaps: raise ValueError("source snapshots missing")
 out_summary={"schema_version":"1.0.0","mapping_candidate_count":len(items),"review_class_counts":dict(sorted(classes.items())),
  "mapping_type_class_counts":{f"{k}:{v}":n for (k,v),n in sorted(typed.items())},"pending_review_count":len(items),"approved_mapping_count":0,"sample_limit_per_side":limit,
  "canonical_record_count":n,"canonical_input_sha256":digest.hexdigest(),"mapping_registry_sha256":hashlib.sha256(raw).hexdigest(),"source_snapshots":snaps,"public_export_allowed":False}
 return {"schema_version":"1.0.0","summary":out_summary,"items":items}
def markdown(q):
 s=q["summary"];lines=["# GeoSite 跨来源映射人工审查队列","",f"- 候选映射：{s['mapping_candidate_count']}",f"- exact-set：{s['review_class_counts'].get('exact-set',0)}",f"- partial-overlap：{s['review_class_counts'].get('partial-overlap',0)}",f"- disjoint：{s['review_class_counts'].get('disjoint',0)}","- 已批准：0","- 自动合并：关闭","- 公开导出：关闭","","## 优先级","- high：disjoint，双方没有精确重叠，优先审查标签语义和来源范围。","- normal：partial-overlap，双方仍有独有规则，需要审查差异。","- low：exact-set，规则签名集合相同，但仍须审核许可证、标签定义和维护状态。","","## 完整候选清单","","| 优先级 | 类别 | sing 标签 | v2fly 标签 | 属性 | v2fly | sing | 重叠 | v2fly 独有 | sing 独有 | 状态 |","|---|---|---|---|---|---:|---:|---:|---:|---:|---|"]
 for x in q["items"]:
  c=x["rule_counts"];lines.append(f"| {x['priority']} | {x['review_class']} | {x['sing_source_label']} | {x['v2fly_base_label']} | {x['attribute'] or '-'} | {c['v2fly']} | {c['sing']} | {c['exact_overlap']} | {c['v2fly_only']} | {c['sing_only']} | pending |")
 lines+=["","## 边界","- 每项包含 mapping_id、差异计数、最多 5 条双方定位样本、审查维度。","- 样本用于定位，完整规则以 canonical candidate artifact 为准。","- exact-set 不代表许可证或维护责任等价。所有映射保持 candidate-review；approved=0、public_export_allowed=false。"]
 return "\n".join(lines)+"\n"
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mapping-json",type=Path,required=True);p.add_argument("--canonical-jsonl",type=Path,required=True);p.add_argument("--schema",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--summary",type=Path,required=True);p.add_argument("--markdown",type=Path,required=True);p.add_argument("--sample-limit",type=int,default=5);a=p.parse_args()
 try:
  q=build(a.mapping_json,a.canonical_jsonl,a.sample_limit);schema=json.loads(a.schema.read_text(encoding="utf-8"));v=Draft202012Validator(schema,format_checker=FormatChecker());errs=list(v.iter_errors(q))
  if errs: raise ValueError("schema validation: "+"; ".join(x.message for x in errs[:8]))
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(q,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(q["summary"],ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text(markdown(q),encoding="utf-8")
 except (OSError,json.JSONDecodeError,ValueError,KeyError,ImportError) as e: print(f"ERROR: {e}",file=sys.stderr);return 2
 c=q["summary"]["review_class_counts"];print(f"OK: queued {q['summary']['mapping_candidate_count']} mappings; exact={c.get('exact-set',0)} partial={c.get('partial-overlap',0)} disjoint={c.get('disjoint',0)}; approved=0; export disabled");return 0
if __name__=="__main__":raise SystemExit(main())
