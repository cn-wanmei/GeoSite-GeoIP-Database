#!/usr/bin/env python3
"""Validate parsed GeoSite rule JSONL and publication invariants."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA=ROOT/"schemas"/"geosite-rule-record.schema.json"
def validate_jsonl(path:Path,schema_path:Path):
 schema=json.loads(schema_path.read_text(encoding="utf-8"));validator=Draft202012Validator(schema,format_checker=FormatChecker());errors=[];seen=set();count=0
 for no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
  if not line.strip(): continue
  count+=1
  try: record=json.loads(line)
  except json.JSONDecodeError as exc: errors.append(f"line {no}: invalid JSON: {exc}");continue
  if not isinstance(record,dict): errors.append(f"line {no}: record must be a JSON object");continue
  for e in validator.iter_errors(record): errors.append(f"line {no}: {'.'.join(map(str,e.absolute_path)) or '$'}: {e.message}")
  rid=record.get("record_id")
  if isinstance(rid,str):
   if rid in seen: errors.append(f"line {no}: duplicate record_id {rid}")
   seen.add(rid)
  if record.get("public_export_allowed") is not False: errors.append(f"line {no}: public export must remain disabled")
  if record.get("rule_type")=="include" and record.get("record_kind")!="include-reference": errors.append(f"line {no}: include must be include-reference")
 return count,errors
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("jsonl",type=Path);p.add_argument("--schema",type=Path,default=DEFAULT_SCHEMA);a=p.parse_args()
 try: count,errors=validate_jsonl(a.jsonl,a.schema)
 except (OSError,json.JSONDecodeError) as exc: print(f"ERROR: {exc}",file=sys.stderr);return 2
 if errors:
  for e in errors: print(f"ERROR: {e}",file=sys.stderr)
  return 1
 print(f"OK: validated {count} GeoSite rule records; public export disabled");return 0
if __name__=="__main__": raise SystemExit(main())
