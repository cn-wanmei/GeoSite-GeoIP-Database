#!/usr/bin/env python3
"""Audit pinned MetaCubeX GeoSite generator configs and their external dependencies."""
from __future__ import annotations
import argparse,hashlib,json,sys
from collections import Counter,defaultdict
from pathlib import Path
import yaml
SOURCE_ID="geosite.metacubex.meta-rules-dat-config-files"
REPOSITORY="MetaCubeX/meta-rules-dat"
COMMIT="1c2632157e3aa3e80c66d0ac74a9bc620a61e18d"
CONFIGS=("configs/geosite.yaml","configs/geosite-lite.yaml")
def git_blob_sha(data:bytes)->str:
 return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()
def classify(item):
 if "base" in item:return {"kind":"v2fly-base-label","reference":item["base"],"license":"MIT","license_status":"approved","source":"v2fly/domain-list-community"}
 if "include" in item:return {"kind":"generator-config-include","reference":item["include"],"license":None,"license_status":"inherits-dependency","source":"MetaCubeX generator config"}
 if "file" in item:
  value=item["file"];prefix="./community/data/"
  if value.startswith(prefix):return {"kind":"v2fly-base-label","reference":value[len(prefix):],"license":"MIT","license_status":"approved","source":"v2fly/domain-list-community"}
  if value=="./gfwlist2dnsmasq/temp-gfwlist.txt":return {"kind":"generated-gfwlist","reference":value,"license":"LGPL-2.1 input; GPL-3.0 converter","license_status":"review","source":"gfwlist/gfwlist + cokebar/gfwlist2dnsmasq"}
  return {"kind":"local-file","reference":value,"license":None,"license_status":"review","source":"unresolved build-local file"}
 if "url" in item:
  url=item["url"]
  if "felixonmars/dnsmasq-china-list" in url:return {"kind":"external-url","reference":url,"license":"WTFPL-2.0","license_status":"approved","source":"felixonmars/dnsmasq-china-list"}
  if "crazy-max/WindowsSpyBlocker" in url:return {"kind":"external-url","reference":url,"license":"MIT","license_status":"approved","source":"crazy-max/WindowsSpyBlocker"}
  if "xishang0128/rules" in url:return {"kind":"external-url","reference":url,"license":None,"license_status":"review","source":"xishang0128/rules"}
  if "XIU2/TrackersListCollection" in url:return {"kind":"external-url","reference":url,"license":"GPL-3.0 project; mixed third-party list","license_status":"review","source":"XIU2/TrackersListCollection"}
  return {"kind":"external-url","reference":url,"license":None,"license_status":"review","source":"unreviewed external source"}
 raise ValueError(f"unsupported source descriptor: {item}")
def as_list(value,where):
 if value is None:return []
 if isinstance(value,dict):return [value]
 if isinstance(value,list) and all(isinstance(x,dict) for x in value):return value
 raise ValueError(f"{where}: expected mapping or list of mappings")
def audit(source_root:Path,manifest_path:Path):
 manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
 if manifest.get("source_id")!=SOURCE_ID or manifest.get("upstream_repository")!=REPOSITORY or manifest.get("commit_sha")!=COMMIT:raise ValueError("MetaCubeX manifest identity/commit mismatch")
 if manifest.get("license")!="GPL-3.0" or manifest.get("license_scope")!="repository":raise ValueError("MetaCubeX config repository license review mismatch")
 files={x["path"]:x for x in manifest.get("files",[])};configs=[];keys_by_file={}
 for rel in CONFIGS:
  if rel not in files:raise ValueError(f"manifest missing config {rel}")
  data=(source_root/rel).read_bytes();meta=files[rel]
  if len(data)!=meta.get("size_bytes") or hashlib.sha256(data).hexdigest()!=meta.get("sha256") or git_blob_sha(data)!=meta.get("git_blob_sha"):raise ValueError(f"source manifest integrity mismatch: {rel}")
  doc=yaml.safe_load(data)
  if not isinstance(doc,dict) or not isinstance(doc.get("rules"),dict):raise ValueError(f"invalid YAML rules mapping: {rel}")
  rules=doc["rules"];keys_by_file[rel]=set(rules);entries=[]
  for key,config in sorted(rules.items()):
   if not isinstance(key,str) or not isinstance(config,dict):raise ValueError(f"invalid rule config in {rel}: {key!r}")
   deps=[classify(x) for x in as_list(config.get("from"),f"{rel}:{key}:from")]
   includes=[d["reference"] for d in deps if d["kind"]=="generator-config-include"]
   direct_status="review" if any(d["license_status"]=="review" for d in deps) else "approved"
   entries.append({"key":key,"dependencies":deps,"includes":includes,"transformations":{"add":config.get("add",[]),"exclude":config.get("exclude",{}),"min_entries":config.get("min_entries")},"direct_license_status":direct_status,"license_status":direct_status,"config_license":"GPL-3.0","public_export_allowed":False})
  configs.append({"config_path":rel,"config_sha256":meta["sha256"],"config_git_blob_sha":meta["git_blob_sha"],"key_count":len(entries),"entries":entries})
 union=set().union(*keys_by_file.values())
 by_key=defaultdict(list)
 for cfg in configs:
  for entry in cfg["entries"]:by_key[entry["key"]].append(entry)
 for cfg in configs:
  for entry in cfg["entries"]:
   for target in entry["includes"]:
    if target not in union:raise ValueError(f"unresolved generator config include {entry['key']} -> {target}")
 cache={};active=set()
 def effective_status(key):
  if key in cache:return cache[key]
  if key in active:raise ValueError(f"generator config include cycle at {key}")
  active.add(key);statuses=[]
  for definition in by_key[key]:
   statuses.append(definition["direct_license_status"])
   statuses.extend(effective_status(target) for target in definition["includes"])
  active.remove(key)
  result="review" if "review" in statuses else "approved"
  cache[key]=result;return result
 for cfg in configs:
  for entry in cfg["entries"]:entry["license_status"]=effective_status(entry["key"])
 counts=Counter(x["license_status"] for c in configs for x in c["entries"])
 summary={"schema_version":"1.0.0","source_id":SOURCE_ID,"upstream_repository":REPOSITORY,"upstream_commit":COMMIT,"config_file_count":len(configs),"config_key_definition_count":sum(x["key_count"] for x in configs),"unique_config_key_count":len(union),"overlap_key_count":sum(1 for k in union if sum(k in s for s in keys_by_file.values())>1),"license_status_definition_counts":dict(sorted(counts.items())),"include_edge_count":sum(len(x["includes"]) for c in configs for x in c["entries"]),"unresolved_include_count":0,"public_export_allowed":False}
 return {"summary":summary,"captured_at":manifest.get("captured_at","2026-12-31T00:00:00Z"),"configs":configs}
def build_label_index(report):
 records=[]
 for cfg in report["configs"]:
  rel=cfg["config_path"]
  file_url=f"https://github.com/{REPOSITORY}/blob/{COMMIT}/{rel}"
  license_url=f"https://github.com/{REPOSITORY}/blob/{COMMIT}/LICENSE"
  for entry in cfg["entries"]:
   key=entry["key"]
   records.append({"record_id":f"generator-config-key:{SOURCE_ID}:{COMMIT}:{rel}:{key}",
    "dataset_kind":"geosite","record_kind":"generator-config-key","source_label":key,"base_label":key,"attribute":None,
    "source_snapshot":{"source_id":SOURCE_ID,"snapshot_id":f"{COMMIT}:{rel}","upstream_repository":REPOSITORY,
     "upstream_commit":COMMIT,"source_path":rel,"git_blob_sha":cfg["config_git_blob_sha"],
     "content_sha256":cfg["config_sha256"],"content_state":"collected","license_status":"approved",
     "license_scope":"repository","license_evidence_refs":[license_url,file_url]},
    "mapping":{"status":"not-applicable","normalized_label_id":None,"normalized_label":None,"evidence_refs":[]},
    "license_obligation_ids":[],"public_export_allowed":False})
 return {"schema_version":"1.0.0","generated_at":report["captured_at"],"records":records}
def markdown(report):
 s=report["summary"];lines=["# MetaCubeX GeoSite generator config 依赖审计（机器生成）","","## 汇总",f"- 固定 commit：{s['upstream_commit']}",f"- 配置文件：{s['config_file_count']}",f"- 配置定义：{s['config_key_definition_count']}",f"- 唯一配置键：{s['unique_config_key_count']}",f"- include edges：{s['include_edge_count']}",f"- unresolved includes：{s['unresolved_include_count']}","","## 逐配置键依赖","","| 配置文件 | key | 依赖来源 | 许可证状态 | 变换 |","|---|---|---|---|---|"]
 for cfg in report["configs"]:
  for e in cfg["entries"]:
   sources="; ".join(f"{d['source']}:{d['reference']}" for d in e["dependencies"]) or "none"
   transform=json.dumps(e["transformations"],ensure_ascii=False,sort_keys=True)
   lines.append(f"| {cfg['config_path']} | {e['key']} | {sources} | {e['license_status']} | {transform} |")
 lines+=["","## 许可证与分发边界","","- MetaCubeX 配置文件本身为 GPL-3.0；此许可不自动覆盖配置引用的第三方数据。","- xishang0128/rules、XIU2 混合列表和 GFWList 派生输入保持 review。","- 仅保留依赖证据；所有配置键 public_export_allowed=false。","- 此报告不把配置键当作已生成的域名规则，也不授权生成/分发 MetaCubeX 编译产物。"]
 return "\n".join(lines)+"\n"
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source-root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--json",type=Path,required=True);p.add_argument("--markdown",type=Path,required=True);p.add_argument("--index",type=Path,required=True);a=p.parse_args()
 try:r=audit(a.source_root,a.manifest)
 except (OSError,json.JSONDecodeError,yaml.YAMLError,ValueError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.json.parent.mkdir(parents=True,exist_ok=True);a.json.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text(markdown(r),encoding="utf-8")
 a.index.parent.mkdir(parents=True,exist_ok=True);a.index.write_text(json.dumps(build_label_index(r),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print(f"OK: {r['summary']['config_file_count']} config files, {r['summary']['unique_config_key_count']} unique keys, {r['summary']['include_edge_count']} includes; export disabled");return 0
if __name__=="__main__":raise SystemExit(main())
