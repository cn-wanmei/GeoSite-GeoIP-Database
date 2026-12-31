#!/usr/bin/env python3
"""Parse pinned v2fly/domain-list-community data with file and line provenance."""
from __future__ import annotations
import argparse,hashlib,json,re,sys
from collections import Counter
from pathlib import Path,PurePosixPath
SOURCE_ID="geosite.v2fly.domain-list-community"
REPOSITORY="v2fly/domain-list-community"
LICENSE_URL="https://github.com/v2fly/domain-list-community/blob/{commit}/LICENSE"
PREFIXES=("full","domain","keyword","regexp")
COMMENT_RE=re.compile(r"\s+#.*$")
def git_blob_sha(data:bytes)->str:
 return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()
def parse_rule_line(line:str):
 raw=COMMENT_RE.sub("",line).strip()
 if not raw or raw.startswith("#"): return None
 if raw.startswith("include:"):
  parts=raw[len("include:"):].split()
  if not parts: raise ValueError(f"invalid include directive: {line.rstrip()}")
  value=parts[0];attrs=[]
  for token in parts[1:]:
   if not token.startswith("@") or len(token)==1: raise ValueError(f"unsupported include attribute {token!r}: {line.rstrip()}")
   if token[1:] not in attrs: attrs.append(token[1:])
  return "include",value,attrs
 kind="domain";body=raw
 for prefix in PREFIXES:
  marker=prefix+":"
  if raw.startswith(marker): kind=prefix;body=raw[len(marker):].strip();break
 parts=body.split()
 if not parts: raise ValueError(f"empty rule value: {line.rstrip()}")
 attrs=[]
 for token in parts[1:]:
  if not token.startswith("@") or len(token)==1: raise ValueError(f"unsupported trailing token {token!r}: {line.rstrip()}")
  if token[1:] not in attrs: attrs.append(token[1:])
 return kind,parts[0],attrs
def safe_path(value:str)->str:
 p=PurePosixPath(value)
 if p.is_absolute() or ".." in p.parts or len(p.parts)!=2 or p.parts[0]!="data": raise ValueError(f"unsafe or unsupported v2fly path: {value}")
 return p.parts[1]
def parse_tree(data_root:Path,manifest_path:Path):
 m=json.loads(manifest_path.read_text(encoding="utf-8"))
 if m.get("source_id")!=SOURCE_ID or m.get("upstream_repository")!=REPOSITORY: raise ValueError("manifest source identity mismatch")
 commit=m.get("commit_sha")
 if not isinstance(commit,str) or not re.fullmatch(r"[0-9a-f]{40}",commit): raise ValueError("invalid full commit SHA")
 if m.get("license")!="MIT" or m.get("license_scope")!="repository": raise ValueError("v2fly import requires reviewed repository-scoped MIT license")
 entries=m.get("files")
 if not isinstance(entries,list) or m.get("file_count")!=len(entries): raise ValueError("manifest file_count mismatch")
 expected={}
 for item in entries:
  name=safe_path(item.get("path",""))
  if name in expected: raise ValueError(f"duplicate manifest path: {name}")
  expected[name]=item
 if not data_root.is_dir(): raise ValueError(f"data root missing: {data_root}")
 actual={p.name for p in data_root.iterdir() if p.is_file()}
 if actual!=set(expected): raise ValueError(f"data file set mismatch; missing={sorted(set(expected)-actual)[:10]}; extra={sorted(actual-set(expected))[:10]}")
 records=[];counts=Counter();includes=0
 for label in sorted(expected):
  meta=expected[label];payload=(data_root/label).read_bytes()
  sha=hashlib.sha256(payload).hexdigest();blob=git_blob_sha(payload)
  if len(payload)!=meta.get("size_bytes"): raise ValueError(f"size mismatch: data/{label}")
  if sha!=meta.get("sha256"): raise ValueError(f"SHA256 mismatch: data/{label}")
  if blob!=meta.get("git_blob_sha"): raise ValueError(f"Git blob SHA mismatch: data/{label}")
  try: content=payload.decode("utf-8")
  except UnicodeDecodeError as exc: raise ValueError(f"non-UTF-8 file: data/{label}") from exc
  for line_no,line in enumerate(content.splitlines(),1):
   parsed=parse_rule_line(line)
   if parsed is None: continue
   kind,value,attrs=parsed;counts[kind]+=1
   if kind=="include": includes+=1
   records.append({
    "schema_version":"1.0.0","record_id":f"geosite-rule:{SOURCE_ID}:{commit}:{label}:{line_no}",
    "dataset_kind":"geosite","record_kind":"include-reference" if kind=="include" else "domain-rule",
    "source_label":label,"rule_type":kind,"rule_value":value,"attributes":attrs,
    "source_snapshot":{"source_id":SOURCE_ID,"upstream_repository":REPOSITORY,"upstream_commit":commit,
     "source_path":f"data/{label}","line_number":line_no,"git_blob_sha":blob,"content_sha256":sha,
     "license":"MIT","license_scope":"repository","license_status":"approved",
     "license_evidence_url":LICENSE_URL.format(commit=commit)},
    "raw_line":line,"public_export_allowed":False})
 summary={"schema_version":"1.0.0","source_id":SOURCE_ID,"upstream_repository":REPOSITORY,
  "upstream_commit":commit,"source_file_count":len(expected),
  "source_bytes":sum(x["size_bytes"] for x in expected.values()),
  "parsed_record_count":len(records),"include_reference_count":includes,
  "rule_type_counts":dict(sorted(counts.items())),
  "unique_source_labels":len({x["source_label"] for x in records}),
  "content_sha256_verified":True,"git_blob_sha_verified":True,"public_export_allowed":False,
  "scope_note":"Include references are preserved but not expanded. No semantic mapping, cross-source deduplication, or publication approval is performed."}
 return records,summary
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--data-root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--summary",type=Path,required=True);a=p.parse_args()
 try:
  records,summary=parse_tree(a.data_root,a.manifest)
  a.output.parent.mkdir(parents=True,exist_ok=True)
  a.output.write_text("".join(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n" for x in records),encoding="utf-8")
  a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 except (OSError,json.JSONDecodeError,ValueError) as exc: print(f"ERROR: {exc}",file=sys.stderr);return 2
 print(f"OK: {summary['parsed_record_count']} rules from {summary['source_file_count']} verified files; include refs={summary['include_reference_count']}; export disabled");return 0
if __name__=="__main__": raise SystemExit(main())
