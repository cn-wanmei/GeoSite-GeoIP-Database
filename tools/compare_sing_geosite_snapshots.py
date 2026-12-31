#!/usr/bin/env python3
"""Compare stable and unstable sing-geosite parsed rule semantics without merging snapshots."""
from __future__ import annotations
import argparse,json,sys
from collections import Counter,defaultdict
from pathlib import Path
def signature(r):
 # rule_set_version is a binary serialization/schema version, not domain semantics.
 # Logical child path indexes are provenance/position metadata; mode and invert carry semantics.
 contexts=[{"mode":x.get("mode"),"invert":x.get("invert",False)} for x in r.get("logical_context",[])]
 return json.dumps({"label":r.get("source_label"),"base_label":r.get("base_label"),"attribute":r.get("attribute"),
  "type":r.get("rule_type"),"value":r.get("rule_value"),
  "logical_context":contexts,"invert":r.get("invert")},ensure_ascii=False,sort_keys=True,separators=(",",":"))
def compare(path:Path):
 stable=Counter();unstable=Counter();stable_records=unstable_records=0
 stable_labels=Counter();unstable_labels=Counter();versions={"stable":Counter(),"unstable":Counter()}
 for no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
  if not line.strip():continue
  try:r=json.loads(line)
  except json.JSONDecodeError as exc:raise ValueError(f"invalid JSONL line {no}: {exc}") from exc
  source=r.get("source_snapshot",{}).get("source_id")
  if source=="geosite.sagernet.sing-geosite-stable":
   stable[signature(r)]+=1;stable_records+=1;stable_labels[r.get("source_label")]+=1;versions["stable"][str(r.get("rule_set_version"))]+=1
  elif source=="geosite.sagernet.sing-geosite-unstable":
   unstable[signature(r)]+=1;unstable_records+=1;unstable_labels[r.get("source_label")]+=1;versions["unstable"][str(r.get("rule_set_version"))]+=1
  else:raise ValueError(f"line {no}: unknown or missing stable/unstable source identity")
 added=unstable-stable;removed=stable-unstable
 per=defaultdict(lambda:{"stable_records":0,"unstable_records":0,"added_in_unstable":0,"removed_from_unstable":0})
 for sig,n in stable.items():per[json.loads(sig)["label"]]["stable_records"]+=n
 for sig,n in unstable.items():per[json.loads(sig)["label"]]["unstable_records"]+=n
 for sig,n in added.items():per[json.loads(sig)["label"]]["added_in_unstable"]+=n
 for sig,n in removed.items():per[json.loads(sig)["label"]]["removed_from_unstable"]+=n
 changed=[{"label":k,**v} for k,v in sorted(per.items()) if v["added_in_unstable"] or v["removed_from_unstable"]]
 return {"schema_version":"1.0.0","stable_source_id":"geosite.sagernet.sing-geosite-stable",
  "unstable_source_id":"geosite.sagernet.sing-geosite-unstable","stable_record_count":stable_records,
  "unstable_record_count":unstable_records,"stable_unique_semantic_rule_count":len(stable),
  "unstable_unique_semantic_rule_count":len(unstable),"common_unique_rule_count":len(stable.keys()&unstable.keys()),
  "added_in_unstable_record_count":sum(added.values()),"removed_from_unstable_record_count":sum(removed.values()),
  "stable_rule_set_version_counts":dict(sorted(versions["stable"].items())),
  "unstable_rule_set_version_counts":dict(sorted(versions["unstable"].items())),
  "stable_label_count":len(stable_labels),"unstable_label_count":len(unstable_labels),
  "changed_label_count":len(changed),"changed_labels":changed,
  "duplicate_multiplicity_diff_count":sum(1 for k in stable.keys()&unstable.keys() if stable[k]!=unstable[k]),
  "public_export_allowed":False,"snapshots_merged":False,
  "scope_note":"Semantic multiset comparison preserves attribute, rule type/value, logical mode/invert and rule-level invert; it intentionally excludes binary format version and child path indexes. Snapshot identities and provenance remain separate; this report does not authorize replacing stable with unstable."}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--jsonl",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--markdown",type=Path,required=True);a=p.parse_args()
 try:r=compare(a.jsonl)
 except (OSError,ValueError) as exc:print(f"ERROR: {exc}",file=sys.stderr);return 2
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 lines=["# sing-geosite stable / unstable 语义差异报告","","## 汇总",
 f"- stable records：{r['stable_record_count']:,}",
 f"- unstable records：{r['unstable_record_count']:,}",
 f"- stable unique semantic rules：{r['stable_unique_semantic_rule_count']:,}",
 f"- unstable unique semantic rules：{r['unstable_unique_semantic_rule_count']:,}",
 f"- common unique rules：{r['common_unique_rule_count']:,}",
 f"- added in unstable：{r['added_in_unstable_record_count']:,}",
 f"- removed from unstable：{r['removed_from_unstable_record_count']:,}",
 f"- labels with semantic changes：{r['changed_label_count']:,}",
 f"- duplicate multiplicity differences：{r['duplicate_multiplicity_diff_count']:,}",
 "","## 变化标签（按标签汇总）","","| 标签 | stable | unstable | unstable 新增 | unstable 移除 |","|---|---:|---:|---:|---:|"]
 for x in r["changed_labels"]:lines.append(f"| {x['label']} | {x['stable_records']} | {x['unstable_records']} | {x['added_in_unstable']} | {x['removed_from_unstable']} |")
 lines+=["","## 规则集版本分布","","stable："+json.dumps(r["stable_rule_set_version_counts"],ensure_ascii=False,sort_keys=True),
 "","unstable："+json.dumps(r["unstable_rule_set_version_counts"],ensure_ascii=False,sort_keys=True),
 "","## 边界","","- 不合并 stable 与 unstable，不覆盖任一快照。",
 "- 语义签名保留属性、rule-set version、logical context 和 invert。",
 "- 所有记录公开导出仍关闭。"]
 a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text("\n".join(lines)+"\n",encoding="utf-8")
 print(f"OK: stable={r['stable_record_count']} unstable={r['unstable_record_count']} added={r['added_in_unstable_record_count']} removed={r['removed_from_unstable_record_count']} changed_labels={r['changed_label_count']}");return 0
if __name__=="__main__":raise SystemExit(main())
