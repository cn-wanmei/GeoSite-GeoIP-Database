#!/usr/bin/env python3
"""Build source-family-isolated canonical GeoSite rule candidates with merged provenance."""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import defaultdict
from pathlib import Path
V2FLY_TYPE_MAP={"domain":"domain_suffix","full":"domain","keyword":"domain_keyword","regexp":"domain_regex"}
SING_TYPE_MAP={"domain":"domain","domain_suffix":"domain_suffix","domain_keyword":"domain_keyword","domain_regex":"domain_regex"}
CHINA_LIST_TYPE_MAP={"domain_suffix":"domain_suffix","domain":"domain"}
CHINA_LIST_LABEL_MATCHERS={"china-list":"domain_suffix","google-cn":"domain","apple-cn":"domain"}
def norm_value(kind,value):
 if not isinstance(value,str) or not value.strip():raise ValueError("empty rule value")
 value=value.strip()
 if kind in {"domain","domain_suffix"}:
  value=value.rstrip(".").lower()
  prefix=""
  if kind=="domain_suffix" and value.startswith("."):
   prefix="."
   value=value[1:]
   if value.startswith("."):raise ValueError("domain_suffix has multiple leading dots")
  try:value=prefix+value.encode("idna").decode("ascii")
  except UnicodeError as exc:raise ValueError(f"invalid IDNA domain value: {value}") from exc
 elif kind=="domain_keyword":value=value.casefold()
 return value
def context_semantics(value):
 if not isinstance(value,list):raise ValueError("logical_context must be a list")
 result=[]
 for item in value:
  if not isinstance(item,dict) or item.get("mode") not in {"and","or"}:raise ValueError("invalid logical context")
  result.append({"mode":item["mode"],"invert":bool(item.get("invert",False))})
 return result
def convert(record,kind):
 if kind=="v2fly":
  origin=record["origin"];snap=origin["source_snapshot"];source_label=record["target_label"]
  raw_type=record["rule_type"];label_attribute=None;attrs=record.get("attributes",[])
  logical=[];invert=False;source_record_id=origin["record_id"];chain=record.get("include_chain",[])
  raw_line=origin.get("raw_line")
 elif kind=="china-list":
  snap=record["source_snapshot"];source_label=record["source_label"];raw_type=record["rule_type"]
  if source_label not in CHINA_LIST_LABEL_MATCHERS:raise ValueError(f"china-list record label must be china-list/google-cn/apple-cn, got {source_label!r}")
  if record["rule_type"]!=CHINA_LIST_LABEL_MATCHERS[source_label]:raise ValueError(f"{source_label} records must be {CHINA_LIST_LABEL_MATCHERS[source_label]}, got {record['rule_type']!r} (google-cn/apple-cn are exact/full, china-list is suffix)")
  label_attribute=None;attrs=record.get("attributes",[]);logical=[];invert=False
  source_record_id=record["record_id"];chain=[];raw_line=record.get("raw_line")
 elif kind=="sing":
  snap=record["source_snapshot"];source_label=record["source_label"];raw_type=record["rule_type"]
  label_attribute=record.get("attribute");attrs=[];logical=context_semantics(record.get("logical_context",[]))
  invert=bool(record.get("invert",False));source_record_id=record["record_id"];chain=[];raw_line=None
 else:raise ValueError(f"unknown input kind {kind}")
 type_map={"v2fly":V2FLY_TYPE_MAP,"sing":SING_TYPE_MAP,"china-list":CHINA_LIST_TYPE_MAP}[kind]
 if raw_type not in type_map:raise ValueError(f"unsupported rule type: {raw_type}")
 matcher=type_map[raw_type];value=norm_value(matcher,record["rule_value"])
 if not isinstance(attrs,list) or any(not isinstance(x,str) for x in attrs):raise ValueError("invalid rule attributes")
 family=snap.get("upstream_repository")
 if not family:raise ValueError("missing upstream repository provenance")
 snapshot={"source_id":snap["source_id"],"upstream_repository":family,"upstream_commit":snap["upstream_commit"],
  "source_path":snap["source_path"],"git_blob_sha":snap["git_blob_sha"],"content_sha256":snap["content_sha256"]}
 for key in ("license","license_scope","license_status","license_commit","license_review_reason","license_evidence_url"):
  if key in snap:snapshot[key]=snap[key]
 if not all(snapshot.get(k) for k in ("license","license_scope","license_status","license_evidence_url")):
  raise ValueError("source snapshot is missing license provenance fields")
 provenance={"source_record_id":source_record_id,"origin_label":origin.get("source_label") if kind=="v2fly" else source_label,
  "source_line":snap.get("line_number"),"include_chain":chain,"raw_line":raw_line}
 return {"source_family":family,"target_label":source_label,"matcher_type":matcher,"matcher_value":value,
  "label_attribute":label_attribute,"rule_attributes":sorted(set(attrs)),"logical_context":logical,"invert":invert,
  "source_snapshot":snapshot,"provenance":provenance}
def canonicalize(v2fly_jsonl:Path|None=None,sing_jsonl:Path|None=None,china_list_jsonl:Path|None=None):
 groups={};cross=defaultdict(set);input_counts=defaultdict(int)
 def add(path,kind):
  with path.open(encoding="utf-8") as fh:
   for no,line in enumerate(fh,1):
    if not line.strip():continue
    try:r=json.loads(line)
    except json.JSONDecodeError as exc:raise ValueError(f"{path} line {no}: invalid JSON: {exc}") from exc
    item=convert(r,kind);family=item["source_family"];input_counts[family]+=1
    sig_obj={k:item[k] for k in ("source_family","target_label","matcher_type","matcher_value","label_attribute","rule_attributes","logical_context","invert")}
    sig=json.dumps(sig_obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    cross_obj={k:item[k] for k in ("target_label","matcher_type","matcher_value","label_attribute","rule_attributes","logical_context","invert")}
    cross_sig=json.dumps(cross_obj,ensure_ascii=False,sort_keys=True,separators=(",",":"));cross[cross_sig].add(family)
    group=groups.setdefault(sig,{"signature":sig_obj,"snapshots":{},"provenance":{}})
    ss=item["source_snapshot"];sk=json.dumps(ss,sort_keys=True,separators=(",",":"));group["snapshots"][sk]=ss
    pv=item["provenance"];pk=json.dumps(pv,ensure_ascii=False,sort_keys=True,separators=(",",":"));group["provenance"][pk]=pv
 if v2fly_jsonl is None and sing_jsonl is None and china_list_jsonl is None:
  raise ValueError("at least one input (--v2fly/--sing/--china-list) is required")
 input_families=[]
 if v2fly_jsonl is not None:
  input_families.append("v2fly/domain-list-community");add(v2fly_jsonl,"v2fly")
 if sing_jsonl is not None:
  input_families.append("SagerNet/sing-geosite");add(sing_jsonl,"sing")
 if china_list_jsonl is not None:
  input_families.append("felixonmars/dnsmasq-china-list");add(china_list_jsonl,"china-list")
 output=[]
 for sig,g in sorted(groups.items()):
  canonical_id="geosite-canonical:"+hashlib.sha256(sig.encode("utf-8")).hexdigest()
  s=g["signature"]
  output.append({"schema_version":"1.0.0","canonical_id":canonical_id,"dataset_kind":"geosite",
   **s,"source_snapshots":[g["snapshots"][k] for k in sorted(g["snapshots"])],
   "provenance":[g["provenance"][k] for k in sorted(g["provenance"])],
   "public_export_allowed":False})
 cross_groups=[v for v in cross.values() if len(v)>1]
 summary={"schema_version":"1.0.0","input_record_count":sum(input_counts.values()),
  "input_record_counts_by_source_family":dict(sorted(input_counts.items())),
  "canonical_record_count":len(output),"merged_duplicate_contribution_count":sum(input_counts.values())-len(output),
  "source_snapshot_reference_count":sum(len(x["source_snapshots"]) for x in output),
  "provenance_reference_count":sum(len(x["provenance"]) for x in output),
  "cross_source_exact_candidate_group_count":len(cross_groups),
  "cross_source_auto_merge_performed":False,"public_export_allowed":False,"input_families":input_families,
  "normalization":{"v2fly_domain":"domain_suffix","v2fly_full":"domain","v2fly_keyword":"domain_keyword","v2fly_regexp":"domain_regex",
   "sing_domain":"domain","sing_domain_suffix":"domain_suffix","sing_domain_keyword":"domain_keyword","sing_domain_regex":"domain_regex","china_list_server":"domain_suffix (category china-list; not cn/geolocation-cn)","google_cn_server":"domain (full/exact, MetaCubeX-equivalent; not google)","apple_cn_server":"domain (full/exact, MetaCubeX-equivalent; not apple)"},
  "scope_note":"Exact deduplication only within source family, target label, matcher, value, attributes and logical semantics. Stable/unstable identical records merge with both snapshots retained. v2fly, sing and china-list families remain isolated; china-list/google-cn/apple-cn are their own categories and are never merged into cn/geolocation-cn or google/apple; no cross-source auto merge or publication approval."}
 return output,summary
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--v2fly",type=Path,default=None,help="v2fly expanded JSONL; omit only for china-list-only builds");p.add_argument("--sing",type=Path,default=None,help="Optional sing-geosite JSONL; omit for v2fly-only internal builds");p.add_argument("--china-list",type=Path,default=None,help="Optional felixonmars dnsmasq-china-list JSONL (china-list domain_suffix, or google-cn/apple-cn domain/full exact; one category per file in snapshot builds)");p.add_argument("--output",type=Path,required=True);p.add_argument("--summary",type=Path,required=True);a=p.parse_args()
 try:records,summary=canonicalize(a.v2fly,a.sing,a.china_list)
 except (OSError,KeyError,TypeError,ValueError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.output.parent.mkdir(parents=True,exist_ok=True)
 with a.output.open("w",encoding="utf-8") as fh:
  for x in records:fh.write(json.dumps(x,ensure_ascii=False,sort_keys=True)+"\n")
 a.summary.parent.mkdir(parents=True,exist_ok=True);a.summary.write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(f"OK: {summary['input_record_count']} inputs -> {summary['canonical_record_count']} canonical candidates; cross-source auto-merge disabled; export disabled");return 0
if __name__=="__main__":raise SystemExit(main())
