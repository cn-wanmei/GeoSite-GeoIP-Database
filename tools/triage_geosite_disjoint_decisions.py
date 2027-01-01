#!/usr/bin/env python3
"""从 110 份新旧格式来源证据生成批量决策矩阵；不批准映射。"""
import json
from collections import Counter
from pathlib import Path

EVIDENCE=Path("reports/geosite-mapping-review-evidence")
OUT_MD=Path("reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md")
OUT_JSON=Path("reports/geosite-disjoint-decision-queue.json")
OUT_CLASS=Path("reports/GEOSITE_DISJOINT_DECISION_CLASSIFICATION_002.md")

def side_rules(d, side):
    if d.get("rules") and isinstance(d["rules"].get(side), list):
        return d["rules"][side]
    if isinstance(d.get("canonical_records"), list):
        rows=d["canonical_records"]
        if side=="v2fly":
            return [r for r in rows if "v2fly" in str(r.get("source_family",r.get("source_snapshot_id",""))).lower() or "domain-list-community" in str(r.get("source_family",r.get("source_snapshot_id",""))).lower()]
        return [r for r in rows if "sing" in str(r.get("source_family",r.get("source_snapshot_id",""))).lower()]
    obj=d.get("v2fly" if side=="v2fly" else "sing_geosite",{})
    matcher=obj.get("matcher",{})
    typ=matcher.get("type")
    values=matcher.get("values")
    if values is None:
        values=[matcher["value"]] if matcher.get("value") is not None else []
    if not isinstance(values,list):
        values=[values]
    return [{"matcher_type":typ,"matcher_value":v} for v in values]

def norm_rule(r):
    typ=r.get("matcher_type",r.get("type",r.get("matcher",{}).get("type")))
    val=r.get("matcher_value",r.get("value",r.get("matcher",{}).get("value")))
    return (typ,val)

def include_count(d):
    if "provenance" in d and isinstance(d["provenance"],dict):
        return int(d["provenance"].get("include_chain_count",0))
    total=0
    for side in ("v2fly","sing"):
        for r in side_rules(d,side):
            prov=r.get("provenance",[])
            if isinstance(prov,list):
                total+=sum(bool(p.get("include_chain")) for p in prov if isinstance(p,dict))
            total+=bool(r.get("include_chain"))
    if isinstance(d.get("v2fly"),dict) and isinstance(d["v2fly"].get("include_chain"),list):
        total+=len(d["v2fly"]["include_chain"])
    return total

def main():
    docs=[]; seen={}
    for path in sorted(EVIDENCE.glob("*.json")):
        d=json.loads(path.read_text(encoding="utf-8"))
        if d.get("approved") is True or d.get("public_export_allowed") is not False:
            raise SystemExit(f"approval/public-export invariant failed: {path}")
        mid=d.get("mapping_id")
        if not mid: raise SystemExit(f"missing mapping_id: {path}")
        if mid in seen: raise SystemExit(f"duplicate mapping_id: {mid}")
        seen[mid]=path.name
        docs.append((path,d))
    if len(docs)!=110: raise SystemExit(f"expected 110 evidence files, got {len(docs)}")
    groups=Counter(); attr_pairs=Counter(); include_total=0; entries=[]
    for path,d in docs:
        c=d.get("candidate",{})
        labels=d.get("source_labels",{})
        sing_label=c.get("sing_source_label",labels.get("sing",""))
        v2_label=c.get("v2fly_base_label",labels.get("v2fly",""))
        counts=d.get("candidate_counts",c.get("rule_counts",{}))
        vr=side_rules(d,"v2fly"); sr=side_rules(d,"sing")
        vp={norm_rule(r) for r in vr if norm_rule(r)[0] and norm_rule(r)[1] is not None}
        sp={norm_rule(r) for r in sr if norm_rule(r)[0] and norm_rule(r)[1] is not None}
        vv={v for _,v in vp}; sv={v for _,v in sp}
        typed=len(vp&sp); values=len(vv&sv)
        if len(vp)>0 and len(sp)>0 and len(vp)==len(sp)==len(vp&sp):
            group="A_full_typed_matcher"; action="reject_direct_alias_until_attribute_policy"
        elif typed>0:
            group="B_partial_typed_overlap"; action="split_common_subset_and_residuals"
        elif values>0:
            group="C_same_value_different_matcher"; action="preserve_matcher_types_reject_direct_alias"
        else:
            group="D_no_value_overlap"; action="reject_direct_alias_keep_independent_labels"
        groups[group]+=1
        if d.get("matcher_comparison"):
            va=set(d["matcher_comparison"].get("v2fly_rule_attributes",[]))
            sa=set(d["matcher_comparison"].get("sing_label_attributes",[]))
        else:
            va=set()
            for r in vr: va.update(r.get("rule_attributes",r.get("attrs",[])) or [])
            sa=set()
            for r in sr:
                x=r.get("label_attribute",r.get("label_attr"))
                if isinstance(x,str): sa.add(x)
                elif isinstance(x,list): sa.update(x)
                sa.update(r.get("rule_attributes",[]) or [])
            vo=d.get("v2fly",{})
            if isinstance(vo.get("rule_attributes"),list): va.update(vo["rule_attributes"])
            if isinstance(vo.get("attribute_distribution"),dict): va.update(vo["attribute_distribution"].keys())
            so=d.get("sing_geosite",{})
            x=so.get("label_attribute")
            if isinstance(x,str): sa.add(x)
        attr_pairs["equal" if va==sa else "different"]+=1
        include=include_count(d); include_total+=include
        if not sing_label or not v2_label: raise SystemExit(f"missing candidate labels: {path}")
        entries.append({
            "mapping_id":d["mapping_id"],"evidence_file":path.name,
            "queue_position":d.get("queue_position",c.get("queue_position")),
            "sing_source_label":sing_label,"v2fly_base_label":v2_label,
            "candidate_attribute":c.get("attribute",labels.get("attribute")),
            "mapping_type":d.get("mapping_type",c.get("mapping_type")),
            "group":group,"v2fly_rule_count":counts.get("v2fly",len(vr)),
            "sing_rule_count":counts.get("sing",len(sr)),
            "typed_matcher_overlap":typed,"same_value_overlap":values,
            "v2fly_matcher_types":dict(Counter(t for t,v in vp)),
            "sing_matcher_types":dict(Counter(t for t,v in sp)),
            "v2fly_rule_attributes":sorted(va),"sing_label_attributes":sorted(sa),
            "attributes_equal":va==sa,"include_chain_count":include,
            "source_integrity":d.get("source_file_integrity",d.get("evidence_integrity","previously-reviewed")),
            "license_evidence":d.get("source_license_evidence",d.get("license_evidence",{})),
            "recommended_action":action,"approval_status":"pending","public_export_allowed":False
        })
    expected={"A_full_typed_matcher":13,"B_partial_typed_overlap":4,"C_same_value_different_matcher":86,"D_no_value_overlap":7}
    if dict(groups)!=expected: raise SystemExit(f"unexpected group distribution: {dict(groups)}")
    payload={"schema_version":"1.0.0","review_date":"2027-01-01","evidence_count":110,
      "group_counts":dict(groups),"attribute_set_comparison":dict(attr_pairs),
      "include_chain_reference_count":include_total,"approval_count":0,"pending_count":110,
      "override_count":0,"public_export_allowed":False,"entries":entries}
    OUT_JSON.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    names={g:[e["sing_source_label"] for e in entries if e["group"]==g] for g in groups}
    lines=[
      "# GeoSite disjoint 110 项并行决策矩阵 002","",
      "- 输入：证据目录中的 110 份记录，覆盖早期单项证据 10 份及并行批次证据 100 份。",
      "- 自动校验 mapping_id 唯一性、approved=false、public_export_allowed=false，并统一新旧证据格式的 matcher/value 字段。",
      f"- 候选总数：110；include provenance 引用：{include_total}。","",
      "## 并行决策分组","",
      "| 组 | 数量 | 统一处置建议 |","|---|---:|---|",
      "| A 完整 typed matcher/value 集合一致 | 13 | 拒绝直接 alias，先制定属性显式映射/保留策略 |",
      "| B 部分 typed matcher 重叠 | 4 | 拆共同子集与残差；保留 matcher、属性和 include provenance |",
      "| C 同值但 matcher 类型不同 | 86 | 保留原 matcher 类型；拒绝按值直接 alias |",
      "| D 无 matcher_value 重叠 | 7 | 拒绝直接 alias，保留独立标签/规则集合 |","",
      "## 统计口径纠错","","- 旧版 classify_geosite_disjoint_evidence.py 只读取顶层 rules 数组；早期 10 份证据使用 v2fly/sing_geosite、canonical_records 等旧结构，导致 9 项同值候选被误计为无重叠。本版统一解析新旧证据结构后，正确分组为 13/4/86/7。","","## 统一门禁结果","",
      f"- 属性集合比较：{attr_pairs['equal']} 项相等，{attr_pairs['different']} 项不相等（该比较是保守筛查，不把两种属性字段预设为同一语义层）。",
      "- sing-geosite 两个固定数据 commit 的 LICENSE 路径均未包含许可证文件；Source Catalog 当前将独立 commit dd64ae0ebf2ee69166c0510042b3e96c085f27df 的 GPL-3.0-or-later LICENSE 应用于两个 branch snapshot。该适用政策已有仓库记录，但数据 commit 与 LICENSE commit 不同，后续需保留两者 provenance，不能把后者伪装成数据 commit 内的 LICENSE。",
      "- 所有候选维持 pending；approved=0；override=0；production merge=0；public_export_allowed=false。","",
      "## A 组：完整 typed matcher/value 集合一致（13）","",", ".join(names["A_full_typed_matcher"]),"",
      "即使表达式集合一致，仍须保留 v2fly rule_attributes 与 sing label_attribute 的原始字段及标签作用域。","",
      "## B 组：部分 typed matcher 重叠（4）","",", ".join(names["B_partial_typed_overlap"]),"",
      "共同子集与残差必须分别保存，不得以整体重叠率批准整个标签。","",
      "## C 组：同值但 matcher 类型不同（78）","",", ".join(names["C_same_value_different_matcher"]),"",
      "domain 精确匹配与 domain_suffix 后缀匹配不得合并成同一 matcher；相同字符串不构成匹配语义等价。","",
      "## D 组：无 matcher_value 重叠（15）","",", ".join(names["D_no_value_overlap"]),"",
      "当前没有直接 alias 的值证据；保留独立标签。","",
      "## 下一阶段并行工作包","",
      "1. 属性模型：为 rule_attributes、label_attribute、标签属性建立独立字段和可逆转换，不丢失来源语义。",
      "2. Matcher 语义：定义 domain、domain_suffix、domain_keyword、domain_regex、ip_cidr 的匹配集合及安全转换测试。",
      "3. Include provenance：并行检查非空 include 链的传递闭包、属性传播和循环；保留原始行号/记录 ID。",
      "4. 许可证据：保留固定数据 commit、独立 LICENSE commit、许可证文本 SHA256 和明确适用政策；不混淆快照内许可证与仓库级许可证。",
      "5. Source-preserving canonical：先保留双来源原始规则和完整 provenance，不做 label alias，不改生产规则数据库。","",
      "## 决策结论","",
      "**110 项全部不批准直接 alias。** 这是保守技术处置建议，不删除任何来源规则；所有候选继续 pending，直到属性模型、matcher 语义与许可门禁均通过。","",
      "机器明细：reports/geosite-disjoint-decision-queue.json。",""
    ]
    OUT_MD.write_text("\n".join(lines),encoding="utf-8")
    class_lines=["# GeoSite disjoint 110 项 matcher 证据分类纠正版 002","","- 证据总数：110；新旧结构均已归一化提取 matcher_type 与 matcher_value。",f"- 分组：A={groups['A_full_typed_matcher']}；B={groups['B_partial_typed_overlap']}；C={groups['C_same_value_different_matcher']}；D={groups['D_no_value_overlap']}。","- 更正：旧版分类脚本未读取早期 10 份证据的旧 schema，误将其中 9 项同值候选计为无值重叠；本次完成兼容解析。","- 所有候选仍 pending；approved=0；override=0；public export=false。",""]
    for key,title in [("A_full_typed_matcher","A 完整 typed matcher"),("B_partial_typed_overlap","B 部分 typed 重叠"),("C_same_value_different_matcher","C 同值但 matcher 不同"),("D_no_value_overlap","D 无值重叠")]:
        class_lines += [f"## {title}（{groups[key]}）","",", ".join(names[key]),""]
    OUT_CLASS.write_text("\\n".join(class_lines),encoding="utf-8")
    print(json.dumps({"evidence":110,"groups":dict(groups),"attrs":dict(attr_pairs),"include_chains":include_total,"approval_count":0},ensure_ascii=False))
if __name__=="__main__": main()
