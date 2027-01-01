#!/usr/bin/env python3
"""物化 exact-set 可逆映射提案与 partial-overlap common/residual；不执行合并。"""
import argparse,gzip,hashlib,json
from collections import Counter
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(path):
 h=hashlib.sha256()
 with path.open("rb") as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()
def semantic(r,with_attributes):
 d={"matcher_type":r.get("matcher_type"),"matcher_value":r.get("matcher_value"),
    "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False)}
 if with_attributes:d["rule_attributes"]=sorted(r.get("rule_attributes") or [])
 return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def compact(r):
 return {"canonical_id":r["canonical_id"],"matcher_type":r["matcher_type"],"matcher_value":r["matcher_value"],
  "label_attribute":r.get("label_attribute"),"rule_attributes":r.get("rule_attributes",[]),
  "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False),
  "source_snapshots":r.get("source_snapshots",[]),"provenance":r.get("provenance",[])}
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--artifact-dir",type=Path,required=True)
 p.add_argument("--audit-dir",type=Path,required=True)
 p.add_argument("--output-dir",type=Path,required=True)
 p.add_argument("--artifact-id",type=int,required=True)
 p.add_argument("--workflow-run-id",type=int,required=True)
 a=p.parse_args()
 qf=list(a.artifact_dir.rglob("geosite-mapping-review-queue.json"))
 jf=list(a.artifact_dir.rglob("geosite-canonical-candidates.jsonl"))
 sf=list(a.artifact_dir.rglob("geosite-mapping-review-queue-summary.json"))
 if len(qf)!=1 or len(jf)!=1 or len(sf)!=1:raise SystemExit("canonical artifact incomplete")
 q=json.loads(qf[0].read_text(encoding="utf-8"));qs=json.loads(sf[0].read_text(encoding="utf-8"))
 raw=jf[0].read_bytes();canonical_sha=sha(raw)
 if canonical_sha!=qs["canonical_input_sha256"]:raise SystemExit("canonical JSONL SHA mismatch")
 canonical_count=sum(1 for x in raw.splitlines() if x.strip())
 if canonical_count!=qs["canonical_record_count"]:raise SystemExit("canonical record count mismatch")
 exact_audit=json.loads((a.audit_dir/"exact-set.json").read_text(encoding="utf-8"))
 partial_audit=json.loads((a.audit_dir/"partial-overlap.json").read_text(encoding="utf-8"))
 if exact_audit["source_file_integrity"]!="verified" or partial_audit["source_file_integrity"]!="verified":raise SystemExit("source audit prerequisite missing")
 expected={"exact-set":1654,"partial-overlap":354}
 for cls,n in expected.items():
  if qs["review_class_counts"].get(cls)!=n:raise SystemExit("queue class count mismatch "+cls)
 items=[x for x in q["items"] if x.get("review_class") in expected]
 labels={x["sing_source_label"] for x in items}|{x["v2fly_base_label"] for x in items}
 by_label={}
 with jf[0].open(encoding="utf-8") as stream:
  for line in stream:
   if not line.strip():continue
   r=json.loads(line)
   if r.get("target_label") in labels:by_label.setdefault(r["target_label"],[]).append(r)
 a.output_dir.mkdir(parents=True,exist_ok=True)
 files={name:gzip.open(a.output_dir/name,"wt",encoding="utf-8",newline="\n",compresslevel=6) for name in (
  "exact-set-proposals.jsonl.gz","partial-common-pairs.jsonl.gz","partial-v2fly-residuals.jsonl.gz","partial-sing-residuals.jsonl.gz")}
 totals=Counter();candidate_totals=Counter()
 try:
  for item in items:
   cls=item["review_class"];label=item["sing_source_label"];base=item["v2fly_base_label"];attr=item.get("attribute")
   variant=item.get("mapping_type")=="attribute-variant-to-base-label"
   v2=[r for r in by_label.get(base,[]) if r.get("source_family")=="v2fly/domain-list-community" and (attr is None or attr in (r.get("rule_attributes") or []))]
   sg=[r for r in by_label.get(label,[]) if r.get("source_family")=="SagerNet/sing-geosite"]
   if len(v2)!=item["rule_counts"]["v2fly"] or len(sg)!=item["rule_counts"]["sing"]:raise SystemExit(label+": candidate counts mismatch")
   vm={semantic(r,not variant):r for r in v2};sm={semantic(r,not variant):r for r in sg}
   common=set(vm)&set(sm);vo=set(vm)-common;so=set(sm)-common
   if cls=="exact-set" and (vo or so):raise SystemExit(label+": exact-set residual unexpectedly exists")
   if cls=="partial-overlap" and not common:raise SystemExit(label+": partial-overlap has no common set")
   if cls=="exact-set":
    for sig in sorted(common):
     x={"schema_version":"1.0.0","proposal_kind":"source-preserving-exact-pair","mapping_id":item["mapping_id"],
      "sing_source_label":label,"v2fly_base_label":base,"attribute":attr,"semantic_sha256":sha(sig.encode()),
      "v2fly":compact(vm[sig]),"sing":compact(sm[sig]),"status":"pending","approved":False,"public_export_allowed":False}
     files["exact-set-proposals.jsonl.gz"].write(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n")
    totals["exact_pairs"]+=len(common);candidate_totals["exact_candidates"]+=1
   else:
    for sig in sorted(common):
     x={"schema_version":"1.0.0","record_kind":"partial-common-pair","mapping_id":item["mapping_id"],
      "sing_source_label":label,"v2fly_base_label":base,"attribute":attr,"semantic_sha256":sha(sig.encode()),
      "v2fly":compact(vm[sig]),"sing":compact(sm[sig]),"status":"pending","approved":False,"public_export_allowed":False}
     files["partial-common-pairs.jsonl.gz"].write(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n")
    for sig in sorted(vo):
     x={"schema_version":"1.0.0","record_kind":"v2fly-residual","mapping_id":item["mapping_id"],
      "sing_source_label":label,"v2fly_base_label":base,"attribute":attr,"semantic_sha256":sha(sig.encode()),
      "record":compact(vm[sig]),"status":"pending","approved":False,"public_export_allowed":False}
     files["partial-v2fly-residuals.jsonl.gz"].write(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n")
    for sig in sorted(so):
     x={"schema_version":"1.0.0","record_kind":"sing-residual","mapping_id":item["mapping_id"],
      "sing_source_label":label,"v2fly_base_label":base,"attribute":attr,"semantic_sha256":sha(sig.encode()),
      "record":compact(sm[sig]),"status":"pending","approved":False,"public_export_allowed":False}
     files["partial-sing-residuals.jsonl.gz"].write(json.dumps(x,ensure_ascii=False,separators=(",",":"))+"\n")
    totals["partial_common_pairs"]+=len(common);totals["partial_v2fly_residuals"]+=len(vo);totals["partial_sing_residuals"]+=len(so);candidate_totals["partial_candidates"]+=1
 finally:
  for f in files.values():f.close()
 expected_totals={"exact_pairs":22725,"partial_common_pairs":92766,"partial_v2fly_residuals":15247,"partial_sing_residuals":11988}
 if dict(totals)!=expected_totals:raise SystemExit(f"materialized totals mismatch: {dict(totals)}")
 file_manifests={name:{"compressed_bytes":(a.output_dir/name).stat().st_size,"compressed_sha256":file_sha(a.output_dir/name)} for name in ("exact-set-proposals.jsonl.gz","partial-common-pairs.jsonl.gz","partial-v2fly-residuals.jsonl.gz","partial-sing-residuals.jsonl.gz")}
 summary={"schema_version":"1.0.0","artifact_id":a.artifact_id,"workflow_run_id":a.workflow_run_id,
  "canonical_jsonl_sha256":canonical_sha,"canonical_record_count":canonical_count,
  "candidate_counts":expected,"materialized_record_counts":dict(totals),"materialized_files":file_manifests,
  "status":"pending-review-only","approved_mapping_count":0,"auto_merge_performed":False,"public_export_allowed":False,
  "notes":["exact-set proposals are source-paired but not merged","partial common and both residual sides remain separate","source snapshots and provenance are retained in each record","no production canonical records are changed"]}
 (a.output_dir/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# GeoSite exact/partial 映射候选保真物化结果","",
  f"- canonical Artifact：{a.artifact_id} / Run {a.workflow_run_id}",
  f"- canonical JSONL SHA256：{canonical_sha}；records：{canonical_count}",
  "- exact-set proposals：1,654 candidates -> 22,725 source-paired proposal records。",
  "- partial-overlap：354 candidates -> 92,766 common pairs + 15,247 v2fly residuals + 11,988 sing residuals。",
  "- 每条物化记录保留 canonical_id、matcher、属性、logical context、invert、source snapshots 与 provenance。",
  "- 所有输出仅为 review proposal；不合并、不覆盖 canonical database、不批准 alias、不开放 public export。","",
  "## 输出文件","",
  "- exact-set-proposals.jsonl.gz",
  "- partial-common-pairs.jsonl.gz",
  "- partial-v2fly-residuals.jsonl.gz",
  "- partial-sing-residuals.jsonl.gz",
  "- summary.json","",
  "## 后续门禁","","必须完成属性语义、include provenance、许可证适用范围和维护责任审查后，才能提出正式批准。"]
 (a.output_dir/"README.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 print(json.dumps({"totals":dict(totals),"candidate_counts":expected,"canonical_sha256":canonical_sha},ensure_ascii=False))
if __name__=="__main__":main()
