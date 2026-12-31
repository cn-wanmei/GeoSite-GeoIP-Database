#!/usr/bin/env python3
"""Import supported Source GeoSite file-level manifests into a metadata-only label index."""
from __future__ import annotations
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA=ROOT/"schemas"/"geosite-label-index.schema.json"
SUPPORTED_SOURCES={
 "geosite.v2fly.domain-list-community":"v2fly",
 "geosite.sagernet.sing-geosite-stable":"sing",
 "geosite.sagernet.sing-geosite-unstable":"sing",
}

def label_from_path(source_id:str,source_path:str)->tuple[str,str,str|None]:
 kind=SUPPORTED_SOURCES.get(source_id)
 if kind=="v2fly":
  if not source_path.startswith("data/") or "/" in source_path[len("data/"):]:
   raise ValueError(f"unsupported v2fly GeoSite path: {source_path}")
  label=source_path[len("data/"):]
  if not label: raise ValueError("empty v2fly label")
  return "base-label",label,None
 if kind=="sing":
  name=Path(source_path).name
  if not name.startswith("geosite-") or not name.endswith(".srs"):
   raise ValueError(f"unsupported sing-geosite SRS path: {source_path}")
  label=name[len("geosite-"):-len(".srs")]
  if not label: raise ValueError("empty sing-geosite label")
  if "@" in label:
   base,attribute=label.split("@",1)
   if not base or not attribute: raise ValueError(f"invalid sing-geosite attribute label: {label}")
   return "attribute-variant",label,attribute
  return "base-label",label,None
 raise ValueError(f"unsupported source_id for GeoSite label import: {source_id}")

def convert_entry(entry:dict[str,Any])->dict[str,Any]:
 source_id=entry.get("source_id")
 if source_id not in SUPPORTED_SOURCES:
  raise ValueError(f"unsupported source_id for GeoSite label import: {source_id}")
 if entry.get("dataset_kind")!="geosite":
  raise ValueError(f"{source_id}: dataset_kind must be geosite")
 upstream=entry.get("upstream",{})
 snapshot=entry.get("snapshot",{})
 artifact=entry.get("artifact",{})
 license_review=entry.get("license_review",{})
 commit=upstream.get("commit_sha")
 path=upstream.get("source_path")
 blob=snapshot.get("tree_or_blob_sha")
 if not isinstance(commit,str) or len(commit)!=40:
  raise ValueError(f"{source_id}: invalid upstream commit SHA")
 if not isinstance(path,str) or not path:
  raise ValueError(f"{source_id}: missing upstream source_path")
 if not isinstance(blob,str) or len(blob)!=40:
  raise ValueError(f"{source_id} {path}: invalid Git blob SHA")
 repository=upstream.get("repository")
 if not isinstance(repository,str) or "/" not in repository:
  raise ValueError(f"{source_id}: missing upstream repository")
 status=license_review.get("status")
 if status not in {"approved","approved-with-obligations","review","restricted","blocked"}:
  raise ValueError(f"{source_id} {path}: invalid license status")
 evidence=license_review.get("evidence_urls") or []
 if not evidence:
  raise ValueError(f"{source_id} {path}: license evidence_urls required")
 obligations=license_review.get("obligation_ids") or entry.get("license_obligation_ids") or []
 if status=="approved-with-obligations" and not obligations:
  raise ValueError(f"{source_id} {path}: explicit obligation IDs required; descriptions are not stable IDs")
 sha=artifact.get("sha256")
 if sha is not None and (not isinstance(sha,str) or len(sha)!=64):
  raise ValueError(f"{source_id} {path}: invalid content SHA256")
 record_kind,label,attribute=label_from_path(source_id,path)
 base=label.split("@",1)[0]
 snapshot_id=f"{source_id}@{commit}"
 return {
  "record_id":f"geosite:{source_id}:{commit}:{label}",
  "dataset_kind":"geosite",
  "record_kind":record_kind,
  "source_label":label,
  "base_label":base,
  "attribute":attribute,
  "source_snapshot":{
   "source_id":source_id,
   "snapshot_id":snapshot_id,
   "upstream_repository":repository,
   "upstream_commit":commit,
   "source_path":path,
   "git_blob_sha":blob,
   "content_sha256":sha,
   "content_state":"collected" if sha else "not-collected",
   "license_status":status,
   "license_scope":license_review.get("license_scope","unknown"),
   "license_evidence_refs":evidence
  },
  "mapping":{"status":"unmapped","normalized_label_id":None,"normalized_label":None,"evidence_refs":[]},
  "license_obligation_ids":obligations,
  "public_export_allowed":False
 }

def import_jsonl(paths:list[Path])->dict[str,Any]:
 records=[]
 for path in paths:
  for line_number,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
   if not line.strip(): continue
   try: entry=json.loads(line)
   except json.JSONDecodeError as exc: raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
   if entry.get("dataset_kind")!="geosite": continue
   source_id=entry.get("source_id")
   if source_id not in SUPPORTED_SOURCES:
    print(f"SKIP unsupported GeoSite source_id={source_id} path={entry.get('upstream',{}).get('source_path')}; no label parser or explicit import policy",file=sys.stderr)
    continue
   records.append(convert_entry(entry))
 ids=[x["record_id"] for x in records]
 if len(ids)!=len(set(ids)): raise ValueError("duplicate record_id in imported Source manifests")
 return {"schema_version":"1.0.0","generated_at":datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00","Z"),"records":records}

def main()->int:
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--input",type=Path,action="append",required=True,help="Source file-level JSONL; repeat for multiple upstream scopes")
 parser.add_argument("--output",type=Path,required=True)
 parser.add_argument("--schema",type=Path,default=DEFAULT_SCHEMA)
 args=parser.parse_args()
 try:
  from validate_geosite_label_index import validate_index
  index=import_jsonl(args.input)
  schema=json.loads(args.schema.read_text(encoding="utf-8"))
  errors=validate_index(index,schema)
  if errors:
   for error in errors: print(f"ERROR: {error}",file=sys.stderr)
   return 1
  args.output.parent.mkdir(parents=True,exist_ok=True)
  args.output.write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 except (OSError,json.JSONDecodeError,ValueError) as exc:
  print(f"ERROR: {exc}",file=sys.stderr); return 2
 print(f"OK: imported {len(index['records'])} GeoSite source label records; metadata-only; public export disabled")
 return 0

if __name__=="__main__": raise SystemExit(main())
