#!/usr/bin/env python3
"""从 110 份已校验来源证据生成批量决策矩阵；不批准映射。"""
import json
from collections import Counter
from pathlib import Path

EVIDENCE=Path("reports/geosite-mapping-review-evidence")
OUT_MD=Path("reports/GEOSITE_DISJOINT_DECISION_TRIAGE_002.md")
OUT_JSON=Path("reports/geosite-disjoint-decision-queue.json")

def main():
    files=sorted(EVIDENCE.glob("*.json"))
    docs=[]
    seen={}
    for path in files:
        d=json.loads(path.read_text(encoding="utf-8"))
        if d.get("review_type")!="geosite-disjoint-parallel-source-review":
            continue
        mid=d.get("mapping_id")
        if not mid:
            raise SystemExit(f"missing mapping_id: {path}")
        if mid in seen:
            raise SystemExit(f"duplicate mapping_id: {mid}")
        seen[mid]=path.name
        docs.append((path,d))
    if len(docs)!=110:
        raise SystemExit(f"expected 110 source-review evidence files, got {len(docs)}")
    groups=Counter()
    license=Counter()
    attr_pairs=Counter()
    include_total=0
    unique_files=set()
    entries=[]
    for path,d in docs:
        c=d["candidate"]; m=d["matcher_comparison"]; counts=d["candidate_counts"]
        vc=counts["v2fly"]; sc=counts["sing"]
        typed=m["typed_matcher_overlap"]
        values=m["same_value_overlap_ignoring_matcher_type"]
        va=set(m.get("v2fly_rule_attributes",[]))
        sa=set(m.get("sing_label_attributes",[]))
        if typed==vc==sc:
            group="A_full_typed_matcher"
            action="reject_direct_alias_until_attribute_policy"
        elif typed>0:
            group="B_partial_typed_overlap"
            action="split_common_subset_and_residuals"
        elif values>0:
            group="C_same_value_different_matcher"
            action="preserve_matcher_types_reject_direct_alias"
        else:
            group="D_no_value_overlap"
            action="reject_direct_alias_keep_independent_labels"
        groups[group]+=1
        attr_pairs["equal" if va==sa else "different"]+=1
        include=d.get("provenance",{}).get("include_chain_count",0)
        include_total+=include
        for ref in d.get("source_file_refs",[]):
            unique_files.add((ref.get("source_id"),ref.get("source_path")))
        for src,lic in d.get("source_license_evidence",{}).items():
            license[(src,lic.get("declared_license","UNDECLARED"),str(lic.get("license_file_present")))]+=1
        entries.append({
            "mapping_id":mid,
            "queue_position":c.get("queue_position"),
            "sing_source_label":c["sing_source_label"],
            "v2fly_base_label":c["v2fly_base_label"],
            "candidate_attribute":c.get("attribute"),
            "mapping_type":c.get("mapping_type"),
            "group":group,
            "v2fly_rule_count":vc,
            "sing_rule_count":sc,
            "typed_matcher_overlap":typed,
            "same_value_overlap":values,
            "v2fly_matcher_types":m.get("v2fly_matcher_counts",{}),
            "sing_matcher_types":m.get("sing_matcher_counts",{}),
            "v2fly_rule_attributes":sorted(va),
            "sing_label_attributes":sorted(sa),
            "attributes_equal":va==sa,
            "include_chain_count":include,
            "source_file_integrity":d.get("source_file_integrity"),
            "source_license_evidence":d.get("source_license_evidence",{}),
            "recommended_action":action,
            "approval_status":"pending",
            "public_export_allowed":False,
        })
    if sum(groups.values())!=110:
        raise SystemExit("group total mismatch")
    if groups["A_full_typed_matcher"]!=13 or groups["B_partial_typed_overlap"]!=4 or groups["C_same_value_different_matcher"]!=78 or groups["D_no_value_overlap"]!=15:
        raise SystemExit(f"unexpected group distribution: {groups}")
    if attr_pairs["equal"]!=0:
        raise SystemExit(f"unexpected strict attribute-equal candidates: {attr_pairs['equal']}")
    if any(e["source_file_integrity"]!="verified_against_pinned_Source_manifests" for e in entries):
        raise SystemExit("source integrity gate failed")
    payload={
        "schema_version":"1.0.0",
        "review_date":"2027-01-01",
        "evidence_count":len(entries),
        "group_counts":dict(groups),
        "attribute_set_comparison":dict(attr_pairs),
        "include_chain_reference_count":include_total,
        "unique_source_file_references":len(unique_files),
        "license_declarations":[{"source_id":k[0],"license":k[1],"license_file_present":k[2],"evidence_count":v} for k,v in sorted(license.items())],
        "approval_count":0,
        "pending_count":110,
        "override_count":0,
        "public_export_allowed":False,
        "entries":entries,
    }
    OUT_JSON.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    names={g:[e["sing_source_label"] for e in entries if e["group"]==g] for g in groups}
    lines=[
        "# GeoSite disjoint 110 项并行决策矩阵 002","",
        "- 输入：110 份来源级机器证据（批次 001 的 10 项 + 批次 002 的 100 项）。",
        "- 目标：统一确定直接 alias 风险、保留/拆分策略和后续阻断项；不是自动批准映射。",
        f"- 唯一候选：{len(entries)}；来源文件引用去重：{len(unique_files)}；include provenance 引用：{include_total}。","",
        "## 并行决策分组","",
        "| 组 | 数量 | 统一处置建议 |",
        "|---|---:|---|",
        "| A 完整 typed matcher/value 集合一致 | 13 | 拒绝直接 alias，先制定 rule_attributes 与 label_attribute 显式映射/保留策略 |",
        "| B 部分 typed matcher 重叠 | 4 | 拆共同子集与残差；保留 matcher、属性和 include provenance |",
        "| C 同值但 matcher 类型不同 | 78 | 保留原 matcher 类型；拒绝按值直接 alias，禁止 domain 自动扩展为 domain_suffix |",
        "| D 无 matcher_value 重叠 | 15 | 拒绝直接 alias，保留独立标签/独立规则集合 |","",
        "## 统一门禁结果","",
        f"- 严格属性集合一致：{attr_pairs['equal']} 项；属性集合不一致：{attr_pairs['different']} 项。",
        "- 所有 110 项来源文件完整性字段均为 verified_against_pinned_Source_manifests。",
        "- sing-geosite 许可证证据来自独立 LICENSE commit（GPL-3.0-or-later），与被审数据快照 commit 不同；不能仅凭该声明推断固定历史快照的法律适用范围，需继续确认。",
        "- 全部候选维持 pending；approved=0；override=0；production merge=0；public_export_allowed=false。","",
        "## A 组：完整 typed matcher/value 集合一致（13）","",
        ", ".join(names["A_full_typed_matcher"]),"",
        "13 项虽 matcher/value 集合完全一致，但 13/13 属性集合均不一致；不得静默折叠来源属性。","",
        "## B 组：部分 typed matcher 重叠（4）","",
        ", ".join(names["B_partial_typed_overlap"]),"",
        "共同子集只能按完整三元组（matcher_type、matcher_value、属性上下文）拆分；残差必须保留。","",
        "## C 组：同值但 matcher 类型不同（78）","",
        ", ".join(names["C_same_value_different_matcher"]),"",
        "主要风险为 v2fly domain 精确匹配与 sing domain_suffix 后缀匹配；相同字符串不构成等价表达式。","",
        "## D 组：无 matcher_value 重叠（15）","",
        ", ".join(names["D_no_value_overlap"]),"",
        "没有直接 alias 的值证据；保留独立标签，除非未来出现新的独立来源证据。","",
        "## 下一阶段可并行执行的工作包","",
        "1. **属性模型工作包：** 定义 rule_attributes、label_attribute、候选标签 attribute 的独立字段和组合语义；为 A/B 组提供可逆映射，不丢失原始值。",
        "2. **Matcher 语义工作包：** 为 domain、domain_suffix、domain_regex、ip_cidr 建立形式化匹配语义与保守转换规则；精确域名不得默认转换为后缀。",
        "3. **Include provenance 工作包：** 对所有非空 include_chain 做传递闭包、属性传播和循环检查；保持来源行号及 include_record_id。",
        "4. **许可证工作包：** 对 sing 固定数据 commit 与独立 GPL LICENSE commit 的时间关系、仓库历史和数据生成过程作独立授权审查；未解决前不把 sing 派生内容纳入公开分发。",
        "5. **规则保留工作包：** 为所有 110 项生成 source-preserving canonical representation，不做 label alias，不改生产数据库；完成后再做差异测试。","",
        "## 决策结论","",
        "**本批 110 项均不批准直接 alias。** 这是基于 matcher/属性/值证据的保守技术处置，不代表永久删除任何来源规则。所有原始规则及 provenance 必须保留；只有属性模型、matcher 语义和许可证三道门禁均通过后，才可另行批准可逆的 canonical mapping。","",
        "机器明细：reports/geosite-disjoint-decision-queue.json。",""
    ]
    OUT_MD.write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"evidence":len(entries),"groups":dict(groups),"attrs":dict(attr_pairs),"include_chains":include_total,"unique_source_file_refs":len(unique_files),"license_declarations":payload["license_declarations"],"approval_count":0},ensure_ascii=False))
if __name__=="__main__": main()
