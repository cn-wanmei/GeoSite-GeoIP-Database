#!/usr/bin/env python3
"""并行审查剩余 GeoSite disjoint 候选；只生成证据，不批准映射。"""
import argparse, hashlib, json, re, zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ARTIFACT_ID="18380389283"
RUN_ID="53088664433"
CANONICAL_SHA256="bc69a4af5e9a90df31862107fb1a2e7fbe58a450e3b34424b0ed2c5add9b3de6"
SOURCE_MAP={
 "geosite.v2fly.domain-list-community":("v2fly/domain-list-community","sources/geosite/v2fly/domain-list-community"),
 "geosite.sagernet.sing-geosite-stable":("SagerNet/sing-geosite","sources/geosite/sagernet/sing-geosite/rule-set"),
 "geosite.sagernet.sing-geosite-unstable":("SagerNet/sing-geosite","sources/geosite/sagernet/sing-geosite/rule-set-unstable"),
}
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def slug(s):
 s=s.replace("@","-").replace("!","not-")
 return re.sub(r"[^a-zA-Z0-9._-]+","-",s).strip("-").lower()
def inputs(root):
 # actions/download-artifact 已将 artifact 外层 ZIP 解压；优先直接读取其目录结构。
 qfiles=list(root.rglob("geosite-mapping-review-queue.json"))
 jfiles=list(root.rglob("geosite-canonical-candidates.jsonl"))
 if len(qfiles)==1 and len(jfiles)==1:
  q=json.loads(qfiles[0].read_text(encoding="utf-8")); raw=jfiles[0].read_bytes(); actual=sha(raw)
  if actual!=CANONICAL_SHA256: raise RuntimeError("canonical JSONL SHA256 mismatch "+actual)
  return q,jfiles[0],actual
 # 兼容将原始 snapshot ZIP 直接放入目录的本地执行方式。
 for zp in root.rglob("*.zip"):
  with zipfile.ZipFile(zp) as z:
   ns=z.namelist()
   qn=next((n for n in ns if n.endswith("geosite-mapping-review-queue.json")),None)
   jn=next((n for n in ns if n.endswith("geosite-canonical-candidates.jsonl")),None)
   if qn and jn:
    q=json.loads(z.read(qn)); raw=z.read(jn); actual=sha(raw)
    if actual!=CANONICAL_SHA256: raise RuntimeError("canonical JSONL SHA256 mismatch "+actual)
    p=root/"canonical-candidates.jsonl"; p.write_bytes(raw); return q,p,actual
 raise RuntimeError("complete candidate artifact not found; extracted queue/jsonl or snapshot ZIP missing")
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--artifact-dir",type=Path,required=True); p.add_argument("--source-root",type=Path,required=True)
 p.add_argument("--evidence-dir",type=Path,default=Path("reports/geosite-mapping-review-evidence"))
 p.add_argument("--report",type=Path,default=Path("reports/GEOSITE_DISJOINT_REVIEW_BATCH_002.md"))
 a=p.parse_args()
 q,j,canonical_sha=inputs(a.artifact_dir)
 items=[x for x in q["items"] if x.get("review_class")=="disjoint"]
 if len(items)!=110: raise RuntimeError("disjoint queue count mismatch")
 a.evidence_dir.mkdir(parents=True,exist_ok=True)
 existing={}
 for f in a.evidence_dir.glob("*.json"):
  try: existing[json.loads(f.read_text(encoding="utf-8")).get("mapping_id")]=f.name
  except Exception: pass
 ids={x["mapping_id"] for x in items}; completed=ids.intersection(existing)
 if len(completed)!=10: raise RuntimeError("previous evidence count is not 10")
 todo=[x for x in items if x["mapping_id"] not in completed]
 if len(todo)!=100: raise RuntimeError("remaining disjoint count is not 100")
 manifests={}
 for sid,(family,rootrel) in SOURCE_MAP.items():
  m=json.loads((a.source_root/rootrel/"UPSTREAM_MANIFEST.json").read_text(encoding="utf-8"))
  if m.get("source_id")!=sid: raise RuntimeError("manifest source id mismatch "+sid)
  manifests[sid]={"family":family,"root":rootrel,"m":m,"files":{x["path"]:x for x in m["files"]}}
 labels={x["sing_source_label"] for x in todo}|{x["v2fly_base_label"] for x in todo}
 by_label={}
 with j.open(encoding="utf-8") as stream:
  for line in stream:
   if not line.strip(): continue
   r=json.loads(line)
   if r.get("target_label") in labels: by_label.setdefault(r["target_label"],[]).append(r)
 checked={}; summaries=[]; totals=Counter()
 for item in todo:
  attr=item.get("attribute"); base=item["v2fly_base_label"]; label=item["sing_source_label"]
  v2=[r for r in by_label.get(base,[]) if r.get("source_family")=="v2fly/domain-list-community" and (attr is None or attr in (r.get("rule_attributes") or []))]
  sg=[r for r in by_label.get(label,[]) if r.get("source_family")=="SagerNet/sing-geosite"]
  counts=item["rule_counts"]
  if len(v2)!=counts["v2fly"] or len(sg)!=counts["sing"]: raise RuntimeError(f"{label}: canonical counts mismatch")
  for r in v2+sg:
   if r.get("public_export_allowed") is not False: raise RuntimeError("public export gate unexpectedly open")
   for s in r.get("source_snapshots",[]):
    sid=s["source_id"]; key=(sid,s["source_path"])
    if key in checked: continue
    meta=manifests.get(sid)
    if not meta: raise RuntimeError("unknown source id "+sid)
    m=meta["m"]
    if s.get("upstream_repository")!=meta["family"] or s.get("upstream_commit")!=m.get("commit_sha"): raise RuntimeError("source commit mismatch "+str(key))
    ent=meta["files"].get(s["source_path"])
    if not ent: raise RuntimeError("source manifest missing "+str(key))
    raw=(a.source_root/meta["root"]/s["source_path"]).read_bytes()
    sh=sha(raw); bh=blob(raw)
    if not (len(raw)==ent["size_bytes"] and sh==ent["sha256"]==s["content_sha256"] and bh==ent["git_blob_sha"]==s["git_blob_sha"]): raise RuntimeError("source hash mismatch "+str(key))
    checked[key]={"source_id":sid,"source_path":s["source_path"],"upstream_repository":meta["family"],"upstream_commit":m["commit_sha"],"size_bytes":len(raw),"sha256":sh,"git_blob_sha":bh}
  vp={(r.get("matcher_type"),r.get("matcher_value")) for r in v2}; sp={(r.get("matcher_type"),r.get("matcher_value")) for r in sg}
  vv={r.get("matcher_value") for r in v2}; sv={r.get("matcher_value") for r in sg}
  chains=[{"canonical_id":r.get("canonical_id"),"source_record_id":pr.get("source_record_id"),"include_chain":pr["include_chain"]} for r in v2+sg for pr in r.get("provenance",[]) if pr.get("include_chain")]
  licenses={}
  for sid,meta in manifests.items():
   m=meta["m"]; lp=a.source_root/meta["root"]/m.get("license_file","LICENSE")
   licenses[sid]={"declared_license":m.get("license"),"license_commit_sha":m.get("license_commit_sha",m.get("commit_sha")),"license_file_present":lp.is_file(),"license_file_sha256":sha(lp.read_bytes()) if lp.is_file() else None,"license_scope":m.get("license_scope")}
  def compact(r):
   return {k:r.get(k) for k in ("canonical_id","target_label","matcher_type","matcher_value","label_attribute","rule_attributes","logical_context","invert","provenance","source_snapshots")}
  refs=sorted({(s["source_id"],s["source_path"]) for r in v2+sg for s in r.get("source_snapshots",[])})
  evidence={
   "schema_version":"1.0.0","review_type":"geosite-disjoint-parallel-source-review","review_date":datetime.now(timezone.utc).date().isoformat(),
   "artifact":{"artifact_id":ARTIFACT_ID,"workflow_run_id":RUN_ID},"canonical_jsonl":{"sha256":canonical_sha,"record_count":251107},
   "mapping_id":item["mapping_id"],"queue_position":items.index(item)+1,
   "candidate":{"sing_source_label":label,"v2fly_base_label":base,"attribute":attr,"mapping_type":item.get("mapping_type"),"review_class":item.get("review_class"),"priority":item.get("priority")},
   "candidate_counts":{"v2fly":len(v2),"sing":len(sg),"exact_overlap":counts.get("exact_overlap",0),"v2fly_only":counts.get("v2fly_only"),"sing_only":counts.get("sing_only")},
   "matcher_comparison":{"v2fly_matcher_counts":dict(Counter(r.get("matcher_type") for r in v2)),"sing_matcher_counts":dict(Counter(r.get("matcher_type") for r in sg)),"typed_matcher_overlap":len(vp&sp),"same_value_overlap_ignoring_matcher_type":len(vv&sv),"v2fly_rule_attributes":sorted({x for r in v2 for x in (r.get("rule_attributes") or [])}),"sing_label_attributes":sorted({r.get("label_attribute") for r in sg if r.get("label_attribute")})},
   "provenance":{"include_chain_count":len(chains),"include_chains":chains,"unique_source_file_count":len(refs)},
   "source_license_evidence":licenses,"source_file_integrity":"verified_against_pinned_Source_manifests","source_file_refs":[{"source_id":x,"source_path":y} for x,y in refs],
   "rules":{"v2fly":[compact(r) for r in v2],"sing":[compact(r) for r in sg]},
   "review_status":"pending","approved":False,"review_decision":None,"public_export_allowed":False,
   "decision_note":"已完成 canonical 记录及 Source 固定归档原始文件的哈希、大小、属性、matcher 和 include provenance 批量技术核验；技术核验不等于跨源语义等价或许可证法律批准。"}
  out=a.evidence_dir/(slug(label)+".json")
  if out.exists(): raise RuntimeError("refuse overwrite "+str(out))
  out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
  summaries.append((items.index(item)+1,label,len(v2),len(sg),len(vv&sv),len(vp&sp),len(chains),str(out)))
  totals.update({"v2fly":len(v2),"sing":len(sg),"value_overlap":len(vv&sv),"typed_overlap":len(vp&sp),"include_chains":len(chains)})
 report=["# GeoSite disjoint 映射候选并行来源审查批次 002","",f"- 审查日期：{datetime.now(timezone.utc).date().isoformat()}",f"- 输入 Artifact：{ARTIFACT_ID}（Workflow Run {RUN_ID}）",f"- canonical JSONL SHA256：{canonical_sha}","- 固定 disjoint 队列：110 项；已有单项证据：10 项；本批并行核验：100 项。",f"- canonical 规则记录：v2fly {totals['v2fly']} 条 + sing {totals['sing']} 条 = {totals['v2fly']+totals['sing']} 条。",f"- 去重 Source 原始文件快照：{len(checked)} 个；全部重新计算文件大小、SHA256、Git blob SHA，并与 Source manifest 和 canonical snapshot 三方比对。",f"- include provenance 链引用：{totals['include_chains']} 条；同值重叠累计 {totals['value_overlap']} 项；matcher 类型和值完全相同的重叠累计 {totals['typed_overlap']} 项。","- sing 数据 commit 与独立 GPL-3.0-or-later LICENSE commit 分开记录；许可证文件证据已核对，但不自动推定历史快照的法律适用范围。","- 本批全部候选保持 pending；批准 0；override 0；公开导出关闭。技术核验完成不代表规则语义等价或许可审批通过。","","## 候选核验清单","","| 队列位置 | 候选标签 | v2fly | sing | 同值重叠 | 完全 matcher 重叠 | include 链 | 证据 |","|---:|---|---:|---:|---:|---:|---:|---|"]
 for x in summaries: report.append(f"| {x[0]} | {x[1]} | {x[2]} | {x[3]} | {x[4]} | {x[5]} | {x[6]} | {x[7]} |")
 report += ["","## 审查边界与后续","","1. 使用完整 canonical JSONL，不使用 queue samples 代替完整规则。","2. 对每个唯一来源文件重新计算 SHA256、Git blob SHA 和大小，与 Source 固定 commit manifest 及 canonical snapshot 三方校验；任何不一致会令工作流失败。","3. matcher 类型和值分别比较；保留属性、logical context、全部 canonical IDs 和 include provenance。","4. sing 数据 commit 与许可证 commit 分开记录；正式批准仍需人工语义审查和许可证适用范围确认。","5. 不修改生产 canonical database，不生成 Rules 分发文件，不开放 public export。","","## CI","","本报告由 GitHub Actions 并行审查工作流生成；最终 run 状态与提交 SHA 记录在根目录 DEVELOPMENT_LOG.md。",""]
 a.report.parent.mkdir(parents=True,exist_ok=True); a.report.write_text("\n".join(report),encoding="utf-8")
 print(json.dumps({"queue_total":110,"previously_reviewed":10,"batch_reviewed":len(todo),"v2fly_rules":totals["v2fly"],"sing_rules":totals["sing"],"verified_unique_source_files":len(checked),"include_chain_refs":totals["include_chains"],"evidence_files":len(summaries)},ensure_ascii=False))
if __name__=="__main__": main()
