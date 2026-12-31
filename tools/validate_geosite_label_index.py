#!/usr/bin/env python3
"""Validate metadata-only GeoSite source label records."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from typing import Any
from jsonschema import Draft202012Validator, FormatChecker

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA=ROOT/"schemas"/"geosite-label-index.schema.json"

def validate_index(document:dict[str,Any],schema:dict[str,Any])->list[str]:
 errors=[]
 validator=Draft202012Validator(schema,format_checker=FormatChecker())
 for error in sorted(validator.iter_errors(document),key=lambda e:list(map(str,e.path))):
  location=".".join(str(x) for x in error.absolute_path) or "$"
  errors.append(f"schema:{location}: {error.message}")
 if errors: return errors
 seen_ids=set()
 seen_source_keys=set()
 for record in document["records"]:
  rid=record["record_id"]
  if rid in seen_ids: errors.append(f"duplicate record_id: {rid}")
  seen_ids.add(rid)
  source=record["source_snapshot"]
  source_key=(source["source_id"],source["upstream_commit"],source["source_path"],record["source_label"])
  if source_key in seen_source_keys: errors.append(f"duplicate source label identity: {' / '.join(source_key)}")
  seen_source_keys.add(source_key)
  kind=record["record_kind"]
  label=record["source_label"]
  base=record["base_label"]
  attribute=record["attribute"]
  if kind=="base-label":
   if attribute is not None: errors.append(f"{rid}: base-label must not carry attribute")
   if label!=base: errors.append(f"{rid}: base-label source_label must equal base_label")
   if "@" in label: errors.append(f"{rid}: base-label cannot contain @ attribute suffix")
  elif kind=="attribute-variant":
   if not attribute: errors.append(f"{rid}: attribute-variant requires attribute")
   if label!=f"{base}@{attribute}": errors.append(f"{rid}: source_label must equal base_label@attribute")
  elif kind=="generator-config-key":
   if attribute is not None: errors.append(f"{rid}: generator-config-key cannot carry attribute")
   if record["mapping"]["status"]!="not-applicable": errors.append(f"{rid}: generator-config-key mapping must be not-applicable")
   if record["public_export_allowed"]: errors.append(f"{rid}: generator-config-key cannot be publicly exported as a rule")
  mapping=record["mapping"]
  if mapping["status"]=="approved":
   if not mapping["normalized_label_id"] or not mapping["normalized_label"] or not mapping["evidence_refs"]:
    errors.append(f"{rid}: approved mapping requires normalized identity and evidence")
  elif mapping["status"]=="unmapped":
   if mapping["normalized_label_id"] is not None or mapping["normalized_label"] is not None:
    errors.append(f"{rid}: unmapped record must not claim a normalized label")
  if source["content_state"]=="not-collected" and source["content_sha256"] is not None:
   errors.append(f"{rid}: not-collected content cannot claim content_sha256")
  if source["content_state"] in ("collected","derived") and source["content_sha256"] is None:
   errors.append(f"{rid}: collected/derived content requires content_sha256")
  if source["license_status"] in ("review","restricted","blocked") and record["public_export_allowed"]:
   errors.append(f"{rid}: non-approved source cannot be publicly exported")
  if source["license_status"]=="approved-with-obligations" and not record["license_obligation_ids"]:
   errors.append(f"{rid}: approved-with-obligations requires obligation IDs")
 return errors

def main()->int:
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("index",type=Path)
 parser.add_argument("--schema",type=Path,default=DEFAULT_SCHEMA)
 args=parser.parse_args()
 try:
  document=json.loads(args.index.read_text(encoding="utf-8"))
  schema=json.loads(args.schema.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as exc:
  print(f"ERROR: unable to read JSON input: {exc}",file=sys.stderr); return 2
 errors=validate_index(document,schema)
 if errors:
  for error in errors: print(f"ERROR: {error}",file=sys.stderr)
  return 1
 print(f"OK: GeoSite label index ({len(document['records'])} source label records; metadata-only; public export disabled)")
 return 0

if __name__=="__main__": raise SystemExit(main())
