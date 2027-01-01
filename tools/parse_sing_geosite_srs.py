#!/usr/bin/env python3
"""Decompile pinned sing-geosite SRS snapshots with sing-box and verify provenance."""
from __future__ import annotations
import argparse,hashlib,json,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path,PurePosixPath
SOURCE_IDS={"rule-set":"geosite.sagernet.sing-geosite-stable","rule-set-unstable":"geosite.sagernet.sing-geosite-unstable"}
REPOSITORY="SagerNet/sing-geosite"
DOMAIN_FIELDS=("domain","domain_suffix","domain_keyword","domain_regex")
ALLOWED_DEFAULT_KEYS=set(DOMAIN_FIELDS)|{"invert"}
def git_blob_sha(data:bytes)->str:
 return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()
def safe_srs_name(value:str)->str:
 p=PurePosixPath(value)
 if p.is_absolute() or ".." in p.parts or len(p.parts)!=1 or not p.name.startswith("geosite-") or not p.name.endswith(".srs"): raise ValueError(f"unsafe or unsupported sing-geosite SRS path: {value}")
 return p.name
def as_values(value,where):
 if isinstance(value,str): return [value]
 if isinstance(value,list) and all(isinstance(x,str) for x in value): return value
 raise ValueError(f"{where}: expected string or string array")
def extract_domain_records(document:dict,source_id:str,commit:str,label:str,blob:str,sha:str,license_commit:str,license_status:str="review",license_review_reason:str="test fixture: license applicability is under review"):
 if not isinstance(document,dict) or not isinstance(document.get("version"),int) or not 1<=document["version"]<=5: raise ValueError(f"{label}: invalid decompiled rule-set version")
 rules=document.get("rules")
 if not isinstance(rules,list): raise ValueError(f"{label}: missing rules array")
 base,sep,attr=label.partition("@");records=[];version=document["version"]
 def walk(rule,path=(),contexts=()):
  if not isinstance(rule,dict): raise ValueError(f"{label}: rule at {path} is not an object")
  kind=rule.get("type","default")
  if kind=="logical":
   if set(rule)-{"type","mode","rules","invert"}: raise ValueError(f"{label}: unknown logical rule fields at {path}")
   mode=rule.get("mode");children=rule.get("rules")
   if mode not in {"and","or"} or not isinstance(children,list) or not children: raise ValueError(f"{label}: malformed logical rule at {path}")
   ctx=contexts+({"mode":mode,"invert":bool(rule.get("invert",False)),"path":list(path)},)
   for i,child in enumerate(children): walk(child,path+(i,),ctx)
   return
  if kind not in {"default",None}: raise ValueError(f"{label}: unknown rule kind {kind!r}")
  unsupported={k:v for k,v in rule.items() if k not in ALLOWED_DEFAULT_KEYS|{"type"} and v not in (None,False,[],"")}
  if unsupported: raise ValueError(f"{label}: non-domain fields cannot be silently discarded: {sorted(unsupported)}")
  found=0
  for field in DOMAIN_FIELDS:
   if field not in rule: continue
   for index,value in enumerate(as_values(rule[field],f"{label}:{path}:{field}")):
    if not value: raise ValueError(f"{label}: empty {field} value")
    found+=1;locator="/".join(map(str,path)) or "root"
    rid=f"sing-geosite-rule:{source_id}:{commit}:{label}:{locator}:{field}:{index}"
    records.append({
     "schema_version":"1.0.0","record_id":rid,"dataset_kind":"geosite","record_kind":"domain-rule",
     "source_label":label,"base_label":base,"attribute":attr if sep else None,"rule_set_version":version,
     "rule_type":field,"rule_value":value,"logical_context":list(contexts),"invert":bool(rule.get("invert",False)),
     "source_snapshot":{"source_id":source_id,"upstream_repository":REPOSITORY,"upstream_commit":commit,
      "source_path":"geosite-"+label+".srs","git_blob_sha":blob,"content_sha256":sha,
      "license":"GPL-3.0-or-later","license_scope":"repository","license_status":license_status,
      "license_review_reason":license_review_reason,"license_commit":license_commit,"license_evidence_url":f"https://github.com/SagerNet/sing-geosite/blob/{license_commit}/LICENSE"},
     "public_export_allowed":False})
  if not found: raise ValueError(f"{label}: rule at {path} contains no domain fields")
 for i,rule in enumerate(rules): walk(rule,(i,),())
 return records,version
def parse_snapshot(directory:Path,manifest_path:Path,sing_box:Path):
 m=json.loads(manifest_path.read_text(encoding="utf-8"))
 branch=m.get("source_branch");source_id=SOURCE_IDS.get(branch)
 if source_id is None or m.get("source_id")!=source_id or m.get("upstream_repository")!=REPOSITORY: raise ValueError(f"unsupported sing-geosite manifest identity: {branch}/{m.get('source_id')}")
 commit=m.get("commit_sha");license_commit=m.get("license_commit_sha");license_status=m.get("license_status","review");license_review_reason=m.get("license_review_reason",m.get("reason",""))
 if not isinstance(commit,str) or not re.fullmatch(r"[0-9a-f]{40}",commit): raise ValueError("invalid sing-geosite commit SHA")
 if not isinstance(license_commit,str) or not re.fullmatch(r"[0-9a-f]{40}",license_commit): raise ValueError("invalid sing-geosite license commit SHA")
 if m.get("license")!="GPL-3.0-or-later" or m.get("license_scope")!="repository": raise ValueError("sing-geosite import requires declared repository-scoped GPL-3.0-or-later metadata")
 if license_status not in {"approved","review","restricted"}: raise ValueError("invalid sing-geosite license_status")
 if not isinstance(license_review_reason,str) or not license_review_reason.strip(): raise ValueError("sing-geosite license review reason is required")
 entries=m.get("files")
 if not isinstance(entries,list) or m.get("file_count")!=len(entries) or len(entries)!=2032: raise ValueError("sing-geosite manifest must contain exactly 2,032 SRS files")
 expected={}
 for item in entries:
  name=safe_srs_name(item.get("path",""))
  if name in expected: raise ValueError(f"duplicate SRS manifest path: {name}")
  expected[name]=item
 if not directory.is_dir(): raise ValueError(f"SRS directory missing: {directory}")
 actual={p.name for p in directory.iterdir() if p.is_file() and p.suffix==".srs"}
 if actual!=set(expected): raise ValueError(f"SRS file set mismatch for {branch}; missing={sorted(set(expected)-actual)[:5]}; extra={sorted(actual-set(expected))[:5]}")
 records=[];versions=Counter();total_bytes=0
 with tempfile.TemporaryDirectory(prefix="sing-geosite-") as tmp:
  for name in sorted(expected):
   meta=expected[name];path=directory/name;payload=path.read_bytes();sha=hashlib.sha256(payload).hexdigest();blob=git_blob_sha(payload)
   if len(payload)!=meta.get("size_bytes"): raise ValueError(f"size mismatch: {branch}/{name}")
   if sha!=meta.get("sha256"): raise ValueError(f"SHA256 mismatch: {branch}/{name}")
   if blob!=meta.get("git_blob_sha"): raise ValueError(f"Git blob SHA mismatch: {branch}/{name}")
   output=Path(tmp)/(name[:-4]+".json")
   proc=subprocess.run([str(sing_box),"rule-set","decompile","-o",str(output),str(path)],capture_output=True,text=True)
   if proc.returncode!=0: raise ValueError(f"sing-box decompile failed for {branch}/{name}: {(proc.stderr or proc.stdout)[-1200:]}")
   try: document=json.loads(output.read_text(encoding="utf-8"))
   except (OSError,json.JSONDecodeError) as exc: raise ValueError(f"invalid decompiled JSON for {branch}/{name}: {exc}") from exc
   label=name[len("geosite-"):-len(".srs")]
   parsed,version=extract_domain_records(document,source_id,commit,label,blob,sha,license_commit,license_status,license_review_reason)
   records.extend(parsed);versions[str(version)]+=1;total_bytes+=len(payload)
 summary={"schema_version":"1.0.0","source_id":source_id,"upstream_repository":REPOSITORY,"source_branch":branch,
  "upstream_commit":commit,"license_commit":license_commit,"license_status":license_status,"license_review_reason":license_review_reason,"source_file_count":len(expected),"source_bytes":total_bytes,
  "parsed_record_count":len(records),"rule_set_version_file_counts":dict(sorted(versions.items())),
  "content_sha256_verified":True,"git_blob_sha_verified":True,"public_export_allowed":False}
 return records,summary
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source-root",type=Path,required=True);p.add_argument("--stable-manifest",type=Path,required=True);p.add_argument("--unstable-manifest",type=Path,required=True);p.add_argument("--sing-box",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--summary",type=Path,required=True);a=p.parse_args()
 try:
  all_records=[];summaries=[]
  for branch,manifest in (("rule-set",a.stable_manifest),("rule-set-unstable",a.unstable_manifest)):
   records,summary=parse_snapshot(a.source_root/branch,manifest,a.sing_box);all_records.extend(records);summaries.append(summary)
  ids=[x["record_id"] for x in all_records]
  if len(ids)!=len(set(ids)): raise ValueError("duplicate sing-geosite rule record IDs across snapshots")
  summary={"schema_version":"1.0.0","source_repository":REPOSITORY,"sing_box_tool":"SagerNet/sing-box",
   "source_file_count":sum(x["source_file_count"] for x in summaries),"source_bytes":sum(x["source_bytes"] for x in summaries),
   "parsed_record_count":len(all_records),"snapshots":summaries,"public_export_allowed":False}
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in all_records),encoding="utf-8")
  a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 except (OSError,json.JSONDecodeError,ValueError) as exc: print(f"ERROR: {exc}",file=sys.stderr);return 2
 print(f"OK: decompiled {summary['parsed_record_count']} rules from {summary['source_file_count']} verified SRS files; export disabled");return 0
if __name__=="__main__": raise SystemExit(main())
