#!/usr/bin/env python3
"""Validate canonical GeoSite candidate JSONL and fail closed on publication."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parents[1]
def validate(path,schema_path):
 schema=json.loads(schema_path.read_text(encoding="utf-8"));v=Draft202012Validator(schema,format_checker=FormatChecker());errors=[];seen=set();count=0
 for no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
  if not line.strip():continue
  count+=1
  try:r=json.loads(line)
  except json.JSONDecodeError as exc:errors.append(f"line {no}: invalid JSON {exc}");continue
  for e in v.iter_errors(r):errors.append(f"line {no}: {'.'.join(map(str,e.absolute_path)) or '$'}: {e.message}")
  cid=r.get("canonical_id")
  if cid in seen:errors.append(f"line {no}: duplicate canonical_id {cid}")
  seen.add(cid)
  if r.get("source_family") not in {x.get("upstream_repository") for x in r.get("source_snapshots",[])}:errors.append(f"line {no}: source_family missing from source_snapshots")
 return count,errors
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("jsonl",type=Path);p.add_argument("--schema",type=Path,default=ROOT/"schemas"/"geosite-canonical-candidate.schema.json");a=p.parse_args()
 try:count,errors=validate(a.jsonl,a.schema)
 except (OSError,json.JSONDecodeError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 if errors:
  for e in errors:print(f"ERROR: {e}",file=sys.stderr)
  return 1
 print(f"OK: validated {count} canonical GeoSite candidates; public export disabled");return 0
if __name__=="__main__":raise SystemExit(main())
