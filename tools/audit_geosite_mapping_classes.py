#!/usr/bin/env python3
"""并行审计 exact-set / partial-overlap 候选，核验全量 canonical 语义与 Source 文件哈希。"""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path

SOURCE_MAP={
 "geosite.v2fly.domain-list-community":("v2fly/domain-list-community","sources/geosite/v2fly/domain-list-community"),
 "geosite.sagernet.sing-geosite-stable":("SagerNet/sing-geosite","sources/geosite/sagernet/sing-geosite/rule-set"),
 "geosite.sagernet.sing-geosite-unstable":("SagerNet/sing-geosite","sources/geosite/sagernet/sing-geosite/rule-set-unstable"),
}
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def semantic(r,with_attributes):
 d={"matcher_type":r.get("matcher_type"),"matcher_value":r.get("matcher_value"),
    "logical_context":r.get("logical_context",[]),"invert":r.get("invert",False)}
 if with_attributes:d["rule_attributes"]=sorted(r.get("rule_attributes") or [])
 return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def digest_set(values):
 raw="\n".join(sorted(values)).encode("utf-8")
 return hashlib.sha256(raw).hexdigest()
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--artifact-dir",type=Path,required=True)
 p.add_argument("--source-root",type=Path,required=True)
 p.add_argument("--review-class",choices=["exact-set","partial-overlap"],required=True)
 p.add_argument("--artifact-id",type=int,required=True)
 p.add_argument("--workflow-run-id",type=int,required=True)
 p.add_argument("--output-dir",type=Path,required=True)
 a=p.parse_args()
 qfiles=list(a.artifact_dir.rglob("geosite-mapping-review-queue.json"))
 jfiles=list(a.artifact_dir.rglob("geosite-canonical-candidates.jsonl"))
 sfiles=list(a.artifact_dir.rglob("geosite-mapping-review-queue-summary.json"))
 if len(qfiles)!=1 or len(jfiles)!=1 or len(sfiles)!=1:raise SystemExit("canonical artifact incomplete")
 q=json.loads(qfiles[0].read_text(encoding="utf-8")); qs=json.loads(sfiles[0].read_text(encoding="utf-8"))
 raw=jfiles[0].read_bytes(); canonical_sha=sha(raw)
 if canonical_sha!=qs["canonical_input_sha256"]:raise SystemExit("canonical JSONL SHA mismatch")
 canonical_count=sum(1 for x in raw.splitlines() if x.strip())
 if canonical_count!=qs["canonical_record_count"]:raise SystemExit("canonical record count mismatch")
 items=[x for x in q["items"] if x.get("review_class")==a.review_class]
 expected=qs["review_class_counts"].get(a.review_class)
 if len(items)!=expected:raise SystemExit(f"{a.review_class} count mismatch: {len(items)} != {expected}")
 manifests={}
 for sid,(family,rootrel) in SOURCE_MAP.items():
  m=json.loads((a.source_root/rootrel/"UPSTREAM_MANIFEST.json").read_text(encoding="utf-8"))
  if m.get("source_id")!=sid:raise SystemExit("Source manifest identity mismatch "+sid)
  manifests[sid]={"family":family,"root":rootrel,"m":m,"files":{x["path"]:x for x in m["files"]}}
 labels={x["sing_source_label"] for x in items}|{x["v2fly_base_label"] for x in items}
 by_label={}
 with jfiles[0].open(encoding="utf-8") as stream:
  for line in stream:
   if not line.strip():continue
   r=json.loads(line)
   if r.get("target_label") in labels:by_label.setdefault(r["target_label"],[]).append(r)
 checked={}; rows=[]; total=Counter(); matcher=Counter()
 for item in items:
  label=item["sing_source_label"];base=item["v2fly_base_label"];attr=item.get("attribute")
  is_variant=item.get("mapping_type")=="attribute-variant-to-base-label"
  v2=[r for r in by_label.get(base,[]) if r.get("source_family")=="v2fly/domain-list-community" and (attr is None or attr in (r.get("rule_attributes") or []))]
  sg=[r for r in by_label.get(label,[]) if r.get("source_family")=="SagerNet/sing-geosite"]
  counts=item["rule_counts"]
  if len(v2)!=counts["v2fly"] or len(sg)!=counts["sing"]:raise SystemExit(f"{label}: canonical counts mismatch")
  vk={semantic(r,not is_variant) for r in v2}; sk={semantic(r,not is_variant) for r in sg}
  overlap=vk&sk; vo=vk-sk; so=sk-vk
  if a.review_class=="exact-set" and not (vk==sk):raise SystemExit(f"{label}: exact-set semantic assertion failed")
  if a.review_class=="partial-overlap" and (not overlap or vk==sk):raise SystemExit(f"{label}: partial-overlap semantic assertion failed")
  refs=set(); include_count=0; vtypes=Counter(); stypes=Counter()
  for side,records,types in (("v2fly",v2,vtypes),("sing",sg,stypes)):
   for r in records:
    types[r.get("matcher_type")]+=1
    for pr in r.get("provenance",[]):
     if pr.get("include_chain"):include_count+=1
    for snap in r.get("source_snapshots",[]):
     sid=snap["source_id"]; key=(sid,snap["source_path"]); refs.add(key)
     if key in checked:continue
     meta=manifests.get(sid)
     if not meta:raise SystemExit("unknown source id "+sid)
     m=meta["m"];entry=meta["files"].get(snap["source_path"])
     if not entry:raise SystemExit("missing Source manifest file "+str(key))
     if snap.get("upstream_repository")!=meta["family"] or snap.get("upstream_commit")!=m.get("commit_sha"):raise SystemExit("Source snapshot commit mismatch "+str(key))
     data=(a.source_root/meta["root"]/snap["source_path"]).read_bytes()
     sh=sha(data);bh=blob(data)
     if len(data)!=entry["size_bytes"] or sh!=entry["sha256"] or sh!=snap["content_sha256"] or bh!=entry["git_blob_sha"] or bh!=snap["git_blob_sha"]:
      raise SystemExit("Source file hash/size mismatch "+str(key))
     checked[key]={"source_id":sid,"source_path":snap["source_path"],"commit":m["commit_sha"],"size_bytes":len(data),"sha256":sh,"git_blob_sha":bh}
  vattrs=sorted({x for r in v2 for x in (r.get("rule_attributes") or [])})
  lattrs=sorted({r["label_attribute"] for r in sg if r.get("label_attribute")})
  v_ids=sorted(r["canonical_id"] for r in v2);s_ids=sorted(r["canonical_id"] for r in sg)
  rows.append({
   "mapping_id":item["mapping_id"],"queue_position":item.get("queue_position"),
   "sing_source_label":label,"v2fly_base_label":base,"attribute":attr,
   "mapping_type":item.get("mapping_type"),"review_class":a.review_class,
   "v2fly_rule_count":len(v2),"sing_rule_count":len(sg),
   "semantic_signature_overlap":len(overlap),"v2fly_residual":len(vo),"sing_residual":len(so),
   "v2fly_semantic_sha256":digest_set(vk),"sing_semantic_sha256":digest_set(sk),
   "overlap_semantic_sha256":digest_set(overlap),
   "v2fly_canonical_ids_sha256":digest_set(v_ids),"sing_canonical_ids_sha256":digest_set(s_ids),
   "v2fly_canonical_id_sample":v_ids[:5],"sing_canonical_id_sample":s_ids[:5],
   "v2fly_matcher_counts":dict(vtypes),"sing_matcher_counts":dict(stypes),
   "v2fly_rule_attributes":vattrs,"sing_label_attributes":lattrs,
   "include_chain_count":include_count,"unique_source_file_count":len(refs),
   "source_file_refs":[{"source_id":x,"source_path":y} for x,y in sorted(refs)],
   "source_integrity":"verified_against_pinned_Source_manifests",
   "approval_status":"pending","public_export_allowed":False
  })
  total.update({"v2fly_rules":len(v2),"sing_rules":len(sg),"overlap":len(overlap),"v2fly_residual":len(vo),"sing_residual":len(so),"include_chains":include_count})
  matcher.update(vtypes)
  for k,v in stypes.items():matcher["sing:"+str(k)]+=v
 license_evidence={}
 for sid,meta in manifests.items():
  m=meta["m"]; lp=a.source_root/meta["root"]/m.get("license_file","LICENSE")
  license_evidence[sid]={"declared_license":m.get("license"),"license_commit_sha":m.get("license_commit_sha",m.get("commit_sha")),"license_file_present":lp.is_file(),"license_file_sha256":sha(lp.read_bytes()) if lp.is_file() else None,"license_scope":m.get("license_scope"),"license_status":m.get("license_status","review"),"license_review_reason":m.get("license_review_reason",m.get("reason",""))}
 out={"schema_version":"1.0.0","review_date":"2027-01-01","review_class":a.review_class,
  "artifact_id":a.artifact_id,"workflow_run_id":a.workflow_run_id,
  "canonical_jsonl_sha256":canonical_sha,"canonical_record_count":canonical_count,
  "candidate_count":len(rows),"candidate_rule_totals":dict(total),
  "unique_source_files_verified":len(checked),"source_file_integrity":"verified",
  "matcher_counts":dict(matcher),"license_evidence":license_evidence,"approved_count":0,"pending_count":len(rows),
  "override_count":0,"public_export_allowed":False,"candidates":rows}
 a.output_dir.mkdir(parents=True,exist_ok=True)
 jp=a.output_dir/(a.review_class+".json");mp=a.output_dir/(a.review_class+".md")
 jp.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=[f"# GeoSite {a.review_class} 候选批量语义审查","",
  f"- canonical Artifact：{a.artifact_id}；Workflow Run：{a.workflow_run_id}",
  f"- canonical JSONL SHA256：{canonical_sha}；canonical records：{canonical_count}",
  f"- 候选数：{len(rows)}；全量 canonical 规则：v2fly {total['v2fly_rules']}、sing {total['sing_rules']}",
  f"- semantic signature overlap：{total['overlap']}；v2fly residual：{total['v2fly_residual']}；sing residual：{total['sing_residual']}",
  f"- unique Source files independently verified：{len(checked)}；include provenance：{total['include_chains']}",
  "- 许可证证据同时记录数据快照 commit 与 LICENSE commit；GPL-3.0-or-later 适用范围仍需单独确认。","- 所有候选 pending；批准 0；override 0；public export false。","",
  "| 标签 | v2fly | sing | overlap | v2fly residual | sing residual | include |","|---|---:|---:|---:|---:|---:|---:|"]
 for x in rows:lines.append(f"| {x['sing_source_label']} | {x['v2fly_rule_count']} | {x['sing_rule_count']} | {x['semantic_signature_overlap']} | {x['v2fly_residual']} | {x['sing_residual']} | {x['include_chain_count']} |")
 lines += ["","## 审查结论","","- exact-set：完整 semantic signature 集合一致，但不自动批准跨来源 alias；仍需许可证、来源属性、provenance 和维护责任审查。",
  "- partial-overlap：共同子集与两侧残差均单独计数，禁止将整个标签视为等价。",
  "- canonical IDs 与 semantic signatures 的 SHA256、抽样 ID、来源文件引用保存在 JSON 明细中；完整 canonical 记录仍由不可变 Artifact 提供。",
  "- Source 文件完整性按固定 commit manifest 逐文件重算 SHA256、Git blob SHA 和大小。",""]
 mp.write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps({"class":a.review_class,"candidates":len(rows),"totals":dict(total),"unique_source_files_verified":len(checked),"approved":0},ensure_ascii=False))
if __name__=="__main__":main()
