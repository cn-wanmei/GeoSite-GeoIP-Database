#!/usr/bin/env python3
"""独立验证物化候选中的 v2fly include lineage 与原始 Source 行、属性筛选和文件哈希。"""
import argparse,gzip,hashlib,json
from pathlib import Path
from parse_v2fly_geosite import parse_rule_line,git_blob_sha
from expand_v2fly_includes import matches
from canonicalize_geosite_candidates import V2FLY_TYPE_MAP,norm_value

SOURCE_ID="geosite.v2fly.domain-list-community"
REPOSITORY="v2fly/domain-list-community"
def sha(data):return hashlib.sha256(data).hexdigest()
def parse_record_id(value):
 p=value.split(":")
 if len(p)!=5 or p[0]!="geosite-rule" or p[1]!=SOURCE_ID:
  raise ValueError("invalid v2fly source record ID: "+value)
 return p[2],p[3],int(p[4])
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument("--materialization-dir",type=Path,required=True)
 ap.add_argument("--source-root",type=Path,required=True)
 ap.add_argument("--output-dir",type=Path,required=True)
 a=ap.parse_args()
 source_root=a.source_root/"sources/geosite/v2fly/domain-list-community"
 manifest=json.loads((source_root/"UPSTREAM_MANIFEST.json").read_text(encoding="utf-8"))
 if manifest.get("source_id")!=SOURCE_ID or manifest.get("upstream_repository")!=REPOSITORY:
  raise SystemExit("v2fly Source manifest identity mismatch")
 commit=manifest["commit_sha"];entries={x["path"]:x for x in manifest["files"]}
 cache={};edge_seen=set();record_refs=0;origin_refs=0;edge_refs=0;files_checked=set()
 def load_file(label):
  rel="data/"+label
  if rel in cache:return cache[rel]
  meta=entries.get(rel)
  if not meta:raise ValueError("manifest missing "+rel)
  data=(source_root/rel).read_bytes()
  sh=sha(data);bh=git_blob_sha(data)
  if len(data)!=meta["size_bytes"] or sh!=meta["sha256"] or bh!=meta["git_blob_sha"]:
   raise ValueError("source file integrity mismatch "+rel)
  lines=data.decode("utf-8").splitlines()
  cache[rel]=(lines,sh,bh);files_checked.add(rel)
  return cache[rel]
 def line_at(label,no):
  lines,sh,bh=load_file(label)
  if no<1 or no>len(lines):raise ValueError(f"line number out of range: {label}:{no}")
  return lines[no-1],sh,bh
 def check_origin(record,prov):
  nonlocal origin_refs
  commit_id,label,no=parse_record_id(prov["source_record_id"])
  if commit_id!=commit or label!=prov["origin_label"] or no!=prov["source_line"]:
   raise ValueError("origin record ID/label/line mismatch")
  raw,sh,bh=line_at(label,no)
  if raw!=prov.get("raw_line"):raise ValueError(f"origin raw_line mismatch: {label}:{no}")
  parsed=parse_rule_line(raw)
  if not parsed or parsed[0]=="include":raise ValueError(f"origin line is not a domain rule: {label}:{no}")
  typ,value,attrs=parsed
  if V2FLY_TYPE_MAP.get(typ)!=record.get("matcher_type"):raise ValueError(f"origin matcher type mismatch: {label}:{no}")
  if norm_value(record["matcher_type"],value)!=record.get("matcher_value"):raise ValueError(f"origin matcher value mismatch: {label}:{no}")
  if sorted(set(attrs))!=sorted(record.get("rule_attributes") or []):raise ValueError(f"origin rule attributes mismatch: {label}:{no}")
  origin_refs+=1
 def check_chain(record,prov):
  nonlocal edge_refs
  chain=prov.get("include_chain") or []
  if not chain:return
  labels=[]
  for i,edge in enumerate(chain):
   frm=edge["from_label"];to=edge["to_label"];line=edge["include_line"];attrs=edge.get("attributes",[])
   if i==0:labels.append(frm)
   if labels[-1]!=frm:raise ValueError("include chain discontinuity")
   if to in labels:raise ValueError("include chain cycle")
   labels.append(to)
   cid,clabel,cno=parse_record_id(edge["include_record_id"])
   if cid!=commit or clabel!=frm or cno!=line:raise ValueError("include record ID does not match edge")
   raw,_,_=line_at(frm,line)
   parsed=parse_rule_line(raw)
   if not parsed or parsed[0]!="include":raise ValueError(f"include edge points to non-include line: {frm}:{line}")
   _,target,filters=parsed
   if target!=to or sorted(filters)!=sorted(attrs):raise ValueError(f"include directive target/attributes mismatch: {frm}:{line}")
   if not matches(record.get("rule_attributes") or [],filters):
    raise ValueError(f"include attribute filter does not admit origin rule: {frm}:{line}")
   edge_refs+=1;edge_seen.add((frm,line,to,tuple(filters)))
  if labels[-1]!=prov["origin_label"]:raise ValueError("include chain terminal label differs from origin")
 def walk_record(record):
  for snap in record.get("source_snapshots",[]):
   if snap.get("source_id")!=SOURCE_ID:continue
   source_path=snap.get("source_path","")
   if not source_path.startswith("data/"):raise ValueError("invalid v2fly source snapshot path: "+source_path)
   label=source_path[5:]
   _,file_sha,file_blob=load_file(label)
   if snap.get("upstream_commit")!=commit or snap.get("content_sha256")!=file_sha or snap.get("git_blob_sha")!=file_blob:
    raise ValueError("source snapshot provenance mismatch: "+source_path)
  for prov in record.get("provenance",[]):
   if not prov.get("source_record_id","").startswith("geosite-rule:"+SOURCE_ID+":"):continue
   check_origin(record,prov);check_chain(record,prov)
 def walk_side(obj):
  if isinstance(obj,dict) and "canonical_id" in obj:walk_record(obj)
  elif isinstance(obj,dict) and "v2fly" in obj:walk_side(obj["v2fly"])
  elif isinstance(obj,dict) and "record" in obj:walk_side(obj["record"])
 for name in ("exact-set-proposals.jsonl.gz","partial-common-pairs.jsonl.gz","partial-v2fly-residuals.jsonl.gz","partial-sing-residuals.jsonl.gz"):
  path=a.materialization_dir/name
  if not path.is_file():raise SystemExit("missing materialization file "+name)
  with gzip.open(path,"rt",encoding="utf-8") as stream:
   for line in stream:
    if not line.strip():continue
    obj=json.loads(line)
    if "v2fly" in obj:walk_side(obj["v2fly"])
    elif obj.get("record_kind")=="v2fly-residual":walk_side(obj["record"])
    record_refs+=1
 summary={"schema_version":"1.0.0","source_id":SOURCE_ID,"upstream_commit":commit,
  "materialized_record_references_scanned":record_refs,"v2fly_origin_provenance_references_verified":origin_refs,
  "include_edge_references_verified":edge_refs,"unique_include_edges":len(edge_seen),
  "unique_source_files_rehashed":len(files_checked),"source_file_integrity":"verified",
  "include_chain_continuity":"verified","include_directive_targets_and_attributes":"verified",
  "origin_raw_lines_match_source":"verified","origin_matcher_and_attributes_match_canonical":"verified",
  "approved_mapping_count":0,"public_export_allowed":False}
 a.output_dir.mkdir(parents=True,exist_ok=True)
 (a.output_dir/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# GeoSite v2fly include provenance 独立复核","","- 固定来源 commit："+commit,
  f"- 扫描物化记录引用：{record_refs}",f"- origin provenance 校验：{origin_refs}",
  f"- include edge 引用校验：{edge_refs}",f"- 去重 include edges：{len(edge_seen)}",
  f"- 重新计算来源文件 hash：{len(files_checked)}",
  "- 每条 include_record_id 均回查原始文件/行号，确认 include target 和 attributes。",
  "- 每条 origin source_record_id 均回查 raw_line、matcher type/value 和 rule_attributes。",
  "- 每条 include 链均验证连续性、无循环、终点标签与 origin_label 一致，并重新应用 include attribute filter。",
  "- 仅验证来源 lineage；不批准映射、不执行规则合并、不开放 public export。",""]
 (a.output_dir/"GEOSITE_INCLUDE_PROVENANCE_AUDIT_001.md").write_text("\n".join(lines),encoding="utf-8")
 print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":main()
