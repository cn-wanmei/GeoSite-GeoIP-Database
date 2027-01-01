#!/usr/bin/env python3
"""Stage-2 mapping approval mechanism: evidence, sampling audit, registry, alias merge.

Policy (approved by the user 2027-01-01, docs/STAGE2_DECISION_PACK.md §1):
exact-set mappings may be batch-approved only when every item machine-verifiably
satisfies the evidence standard (strict semantic-set equality under the frozen
signature definition, pinned input snapshots, stable/unstable consistency,
complete provenance) and a stratified 5% sample audit passes. Approval is a
technical-equivalence decision only: it never changes license_status (sing
stays review) and never enables public export (public_export_allowed=false).
Merged output is an internal alias layer over the canonical records.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

POLICY_VERSION = "stage2-mapping-approval/1"
SIGNATURE_VERSION = "semantic-signature/1"
V2 = "v2fly/domain-list-community"
SING = "SagerNet/sing-geosite"
STABLE_ID = "geosite.sagernet.sing-geosite-stable"
UNSTABLE_ID = "geosite.sagernet.sing-geosite-unstable"

def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def semantic(record: dict, with_attributes: bool) -> str:
    """Frozen signature definition (SIGNATURE_VERSION).

    Same-name mappings include rule_attributes; attribute variants compare the
    attribute-filtered v2fly subset against the sing base@attr label, so
    attributes are excluded on both sides. label_attribute is excluded: for
    same-name labels it is None on both sides, for variants it is the mapping
    attribute itself.
    """
    d = {"matcher_type": record.get("matcher_type"), "matcher_value": record.get("matcher_value"),
         "logical_context": record.get("logical_context", []), "invert": record.get("invert", False)}
    if with_attributes:
        d["rule_attributes"] = sorted(record.get("rule_attributes") or [])
    return canon(d)

def digest_set(values) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode("utf-8")).hexdigest()

def mapping_key(item: dict) -> str:
    return canon([item["mapping_type"], item["sing_source_label"], item["v2fly_base_label"], item.get("attribute")])

def load_canonical(path: Path):
    digest = hashlib.sha256()
    records = []
    with path.open("rb") as fh:
        for line in fh:
            digest.update(line)
            if line.strip():
                records.append(json.loads(line))
    return records, digest.hexdigest()

def candidate_sets(records):
    """Return per-candidate semantic sets plus snapshot/license evidence."""
    v2_base = defaultdict(list)      # label -> records
    sing_base = defaultdict(list)    # label -> records (no attribute)
    sing_variant = defaultdict(list) # (base, attr) -> records
    snapshots = {}
    for r in records:
        family, label = r["source_family"], r["target_label"]
        for snap in r.get("source_snapshots", []):
            snapshots[(snap["source_id"], snap["upstream_commit"])] = {
                "source_id": snap["source_id"], "upstream_repository": snap["upstream_repository"],
                "upstream_commit": snap["upstream_commit"], "license": snap.get("license"),
                "license_status": snap.get("license_status")}
        if family == V2:
            v2_base[label].append(r)
        elif family == SING:
            if r.get("label_attribute"):
                base, attr = label.split("@", 1)
                sing_variant[(base, attr)].append(r)
            else:
                sing_base[label].append(r)
        else:
            raise ValueError(f"unexpected source family: {family}")
    return v2_base, sing_base, sing_variant, [snapshots[k] for k in sorted(snapshots)]

def sing_consistency(sing_records) -> bool:
    """Every sing canonical record must carry both stable and unstable snapshots.

    Canonicalize merges identical stable/unstable records and retains both
    snapshots; a record with only one snapshot proves the two snapshots
    disagree on that rule, which downgrades the mapping to manual review.
    """
    for r in sing_records:
        ids = {s["source_id"] for s in r.get("source_snapshots", [])}
        if not {STABLE_ID, UNSTABLE_ID}.issubset(ids):
            return False
    return True

def build_evidence(canonical_path: Path) -> dict:
    records, canonical_sha = load_canonical(canonical_path)
    v2_base, sing_base, sing_variant, snapshots = candidate_sets(records)
    items = []
    def add(mapping_type, sing_label, base, attribute, v2_records, sing_records):
        variant = mapping_type == "attribute-variant-to-base-label"
        vk = {semantic(r, not variant) for r in v2_records}
        sk = {semantic(r, not variant) for r in sing_records}
        overlap = vk & sk
        if vk == sk and vk:
            cls = "exact-set"
        elif overlap:
            cls = "partial-overlap"
        else:
            cls = "disjoint"
        provenance_complete = all(r.get("source_snapshots") and r.get("provenance") for r in v2_records + sing_records)
        items.append({
            "mapping_type": mapping_type, "sing_source_label": sing_label,
            "v2fly_base_label": base, "attribute": attribute, "review_class": cls,
            "v2fly_rule_count": len(vk), "sing_rule_count": len(sk),
            "exact_overlap_count": len(overlap),
            "v2fly_only_count": len(vk - sk), "sing_only_count": len(sk - vk),
            "v2fly_semantic_sha256": digest_set(vk), "sing_semantic_sha256": digest_set(sk),
            "overlap_semantic_sha256": digest_set(overlap),
            "stable_unstable_consistent": sing_consistency(sing_records),
            "provenance_complete": provenance_complete,
            "approval_status": "pending", "public_export_allowed": False})
    for label in sorted(set(v2_base) & set(sing_base)):
        add("same-name-base-label", label, label, None, v2_base[label], sing_base[label])
    v2_attr_pairs = {(label, attr) for label, recs in v2_base.items() for r in recs for attr in (r.get("rule_attributes") or [])}
    for base, attr in sorted(set(sing_variant) | v2_attr_pairs):
        sing_records = sing_variant.get((base, attr), [])
        if not sing_records:
            continue
        v2_records = [r for r in v2_base.get(base, []) if attr in (r.get("rule_attributes") or [])]
        add("attribute-variant-to-base-label", f"{base}@{attr}", base, attr, v2_records, sing_records)
    items.sort(key=mapping_key)
    classes = Counter(x["review_class"] for x in items)
    evidence = {
        "schema_version": "1.0.0", "policy_version": POLICY_VERSION,
        "signature_version": SIGNATURE_VERSION,
        "canonical_input_sha256": canonical_sha, "canonical_record_count": len(records),
        "source_snapshots": snapshots,
        "candidate_count": len(items), "review_class_counts": dict(sorted(classes.items())),
        "items": items, "public_export_allowed": False}
    evidence["evidence_sha256"] = sha256_text(canon({k: evidence[k] for k in
        ("policy_version", "signature_version", "canonical_input_sha256", "source_snapshots", "items")}))
    return evidence

def eligible_exact(evidence: dict) -> list:
    return [x for x in evidence["items"] if x["review_class"] == "exact-set"
            and x["stable_unstable_consistent"] and x["provenance_complete"]
            and x["v2fly_semantic_sha256"] == x["sing_semantic_sha256"]
            and x["v2fly_rule_count"] == x["sing_rule_count"] > 0]

def stratified_sample(items: list, rate: float, seed: str, minimum: int = 50) -> list:
    """Deterministic stratified sample by mapping_type, proportional allocation."""
    if not items:
        return []
    total = min(len(items), max(minimum, math.ceil(rate * len(items))))
    strata = defaultdict(list)
    for x in items:
        strata[x["mapping_type"]].append(x)
    quotas = {}
    assigned = 0
    for name in sorted(strata):
        quota = total * len(strata[name]) // len(items)
        quotas[name] = quota
        assigned += quota
    # distribute remainder by largest fractional part (deterministic)
    def fraction(name):
        return (total * len(strata[name]) / len(items)) - quotas[name]
    for name in sorted(strata, key=lambda n: (-fraction(n), n)):
        if assigned >= total:
            break
        quotas[name] += 1
        assigned += 1
    sample = []
    for name in sorted(strata):
        ranked = sorted(strata[name], key=lambda x: sha256_text(seed + "\0" + mapping_key(x)))
        sample.extend(ranked[:quotas[name]])
    return sorted(sample, key=mapping_key)

def semantic_sets_for(records, item):
    """Recompute both semantic sets for one mapping from canonical records."""
    variant = item["mapping_type"] == "attribute-variant-to-base-label"
    vk, sk = set(), set()
    for r in records:
        if r["source_family"] == V2 and r["target_label"] == item["v2fly_base_label"]:
            if variant and item["attribute"] not in (r.get("rule_attributes") or []):
                continue
            vk.add(semantic(r, not variant))
        elif r["source_family"] == SING and r["target_label"] == item["sing_source_label"]:
            sk.add(semantic(r, not variant))
    return vk, sk

def audit_sample(evidence: dict, sample: list, v2fly_records, sing_records) -> dict:
    """Independent sample audit: recompute sets from separately built inputs.

    v2fly_records / sing_records come from independent parse+canonicalize runs
    (v2fly-only and sing-only), not from the evidence canonical file.
    """
    errors = []
    for item in sample:
        vk, _ = semantic_sets_for(v2fly_records, item)
        _, sk = semantic_sets_for(sing_records, item)
        if digest_set(vk) != item["v2fly_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "v2fly semantic hash mismatch on independent recomputation"})
        if digest_set(sk) != item["sing_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "sing semantic hash mismatch on independent recomputation"})
        if vk != sk:
            errors.append({"mapping_key": mapping_key(item), "error": "semantic sets not equal on independent recomputation"})
    return {"sample_count": len(sample), "error_count": len(errors), "errors": errors,
            "result": "pass" if not errors else "fail"}

def build_batch(evidence: dict, sample: list, audit: dict, batch_id: str, approved_by: str, approved_at: str) -> dict:
    if audit["result"] != "pass":
        raise ValueError("sample audit failed; batch approval is paused per policy")
    items = eligible_exact(evidence)
    if not items:
        raise ValueError("no eligible exact-set items")
    batch_items = [{
        "mapping_type": x["mapping_type"], "sing_source_label": x["sing_source_label"],
        "v2fly_base_label": x["v2fly_base_label"], "attribute": x["attribute"],
        "rule_count": x["v2fly_rule_count"], "semantic_sha256": x["v2fly_semantic_sha256"]}
        for x in items]
    return {
        "batch_id": batch_id, "decision": "approve", "policy_version": POLICY_VERSION,
        "signature_version": SIGNATURE_VERSION, "approved_by": approved_by, "approved_at": approved_at,
        "evidence_sha256": evidence["evidence_sha256"],
        "canonical_input_sha256": evidence["canonical_input_sha256"],
        "source_snapshots": evidence["source_snapshots"],
        "item_count": len(batch_items),
        "items_sha256": sha256_text(canon(batch_items)),
        "items": batch_items,
        "sampling": {"rate": 0.05, "sample_count": len(sample),
                     "sample_keys_sha256": sha256_text(canon([mapping_key(x) for x in sample])),
                     "sample_mapping_keys": [mapping_key(x) for x in sample],
                     "audit_result": audit["result"], "audit_error_count": audit["error_count"]},
        "license_status_at_approval": "review", "public_export_allowed": False}

def validate_registry(registry: dict) -> list:
    """Structural + hash validation; returns list of error strings (empty = valid)."""
    errors = []
    if registry.get("public_export_allowed") is not False:
        errors.append("registry public_export_allowed must be false")
    batches = registry.get("batches")
    if not isinstance(batches, list):
        return errors + ["batches must be an array"]
    seen_batches, active = set(), {}
    for batch in batches:
        bid = batch.get("batch_id")
        if not bid or bid in seen_batches:
            errors.append(f"duplicate/missing batch_id: {bid}")
            continue
        seen_batches.add(bid)
        if batch.get("public_export_allowed") is not False:
            errors.append(f"{bid}: public_export_allowed must be false")
        if batch.get("decision") == "approve":
            items = batch.get("items", [])
            if batch.get("item_count") != len(items):
                errors.append(f"{bid}: item_count mismatch")
            if batch.get("items_sha256") != sha256_text(canon(items)):
                errors.append(f"{bid}: items_sha256 mismatch")
            keys = [mapping_key(x) for x in items]
            if len(set(keys)) != len(keys):
                errors.append(f"{bid}: duplicate mapping keys")
            for key in keys:
                if key in active:
                    errors.append(f"{bid}: mapping already approved in {active[key]}: {key}")
                active[key] = bid
            sampling = batch.get("sampling", {})
            if sampling.get("audit_result") != "pass" or sampling.get("audit_error_count") != 0:
                errors.append(f"{bid}: sampling audit must pass with zero errors")
            if sampling.get("sample_count") != len(sampling.get("sample_mapping_keys", [])):
                errors.append(f"{bid}: sample_count mismatch")
        elif batch.get("decision") == "revoke":
            target = batch.get("revokes_batch_id")
            if target not in seen_batches:
                errors.append(f"{bid}: revokes unknown batch {target}")
            for key in [k for k, v in active.items() if v == target]:
                del active[key]
        else:
            errors.append(f"{bid}: unknown decision {batch.get('decision')}")
    return errors

def active_approvals(registry: dict) -> dict:
    """mapping_key -> batch item for currently active (non-revoked) approvals."""
    active = {}
    for batch in registry.get("batches", []):
        if batch.get("decision") == "approve":
            for item in batch["items"]:
                active[mapping_key(item)] = {**item, "batch_id": batch["batch_id"]}
        elif batch.get("decision") == "revoke":
            for key in [k for k, v in active.items() if v["batch_id"] == batch.get("revokes_batch_id")]:
                del active[key]
    return active

def build_alias_layer(evidence: dict, registry: dict) -> dict:
    """Internal alias layer: approved sing label -> v2fly label/attribute.

    Fails closed if any active approval no longer matches current evidence
    (input drift invalidates approval until re-review, per policy).
    """
    errors = validate_registry(registry)
    if errors:
        raise ValueError("invalid approval registry: " + "; ".join(errors))
    by_key = {mapping_key(x): x for x in evidence["items"]}
    aliases = []
    for key, approved in sorted(active_approvals(registry).items()):
        current = by_key.get(key)
        if current is None:
            raise ValueError(f"approved mapping missing from current evidence (input drift): {key}")
        if current["review_class"] != "exact-set" or current["v2fly_semantic_sha256"] != approved["semantic_sha256"]:
            raise ValueError(f"approved mapping evidence drifted, approval invalidated pending re-review: {key}")
        aliases.append({
            "sing_source_label": approved["sing_source_label"],
            "v2fly_base_label": approved["v2fly_base_label"], "attribute": approved["attribute"],
            "mapping_type": approved["mapping_type"], "rule_count": approved["rule_count"],
            "semantic_sha256": approved["semantic_sha256"], "mapping_batch_id": approved["batch_id"],
            "mapping_decision": "approved", "license_status": "review",
            "public_export_allowed": False})
    return {"schema_version": "1.0.0", "policy_version": POLICY_VERSION,
            "evidence_sha256": evidence["evidence_sha256"],
            "canonical_input_sha256": evidence["canonical_input_sha256"],
            "alias_count": len(aliases), "aliases": aliases,
            "license_status": "review", "public_export_allowed": False}

def classify_partial_disjoint(evidence: dict, records) -> dict:
    """Tier partial-overlap items and list disjoint items for review.

    Tiers (decision pack §1.2): attribute-subset machine-provable (one side's
    semantic set is a strict subset of the other; separate batch approval
    required, not executed here), small-diff (diff <= 1% of smaller set and
    <= 10 rules; per-item review), other (stay pending). Disjoint items get
    per-item reports; a conclusion of permanent separation is valid.
    """
    tiers = {"attribute-subset": [], "small-diff": [], "other": []}
    disjoint = []
    for item in evidence["items"]:
        if item["review_class"] == "partial-overlap":
            diff = item["v2fly_only_count"] + item["sing_only_count"]
            smaller = min(item["v2fly_rule_count"], item["sing_rule_count"])
            subset = item["v2fly_only_count"] == 0 or item["sing_only_count"] == 0
            if subset:
                tier = "attribute-subset"
            elif diff <= 10 and smaller > 0 and diff <= 0.01 * smaller:
                tier = "small-diff"
            else:
                tier = "other"
            tiers[tier].append({**{k: item[k] for k in
                ("mapping_type", "sing_source_label", "v2fly_base_label", "attribute",
                 "v2fly_rule_count", "sing_rule_count", "exact_overlap_count",
                 "v2fly_only_count", "sing_only_count")}, "tier": tier,
                "decision": "pending"})
        elif item["review_class"] == "disjoint":
            vk, sk = semantic_sets_for(records, item)
            def matcher_counts(keys):
                return dict(Counter(json.loads(k)["matcher_type"] for k in keys))
            disjoint.append({**{k: item[k] for k in
                ("mapping_type", "sing_source_label", "v2fly_base_label", "attribute",
                 "v2fly_rule_count", "sing_rule_count")},
                "v2fly_matcher_counts": matcher_counts(vk),
                "sing_matcher_counts": matcher_counts(sk),
                "decision": "pending",
                "note": "逐项审查标签定义/matcher/来源范围；可结论为永久分开维护"})
    return {"schema_version": "1.0.0", "evidence_sha256": evidence["evidence_sha256"],
            "partial_tier_counts": {k: len(v) for k, v in tiers.items()},
            "partial_tiers": tiers, "disjoint_count": len(disjoint), "disjoint": disjoint,
            "public_export_allowed": False}

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("evidence"); e.add_argument("--canonical", type=Path, required=True); e.add_argument("--output", type=Path, required=True)
    s = sub.add_parser("sample"); s.add_argument("--evidence", type=Path, required=True); s.add_argument("--output", type=Path, required=True)
    s.add_argument("--rate", type=float, default=0.05)
    au = sub.add_parser("audit-sample"); au.add_argument("--evidence", type=Path, required=True)
    au.add_argument("--sample", type=Path, required=True); au.add_argument("--v2fly-canonical", type=Path, required=True)
    au.add_argument("--sing-canonical", type=Path, required=True); au.add_argument("--output", type=Path, required=True)
    ap = sub.add_parser("approve"); ap.add_argument("--evidence", type=Path, required=True)
    ap.add_argument("--sample", type=Path, required=True); ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--registry", type=Path, required=True); ap.add_argument("--batch-id", required=True)
    ap.add_argument("--approved-by", required=True); ap.add_argument("--approved-at", required=True)
    v = sub.add_parser("validate-registry"); v.add_argument("--registry", type=Path, required=True)
    rp = sub.add_parser("report-partial-disjoint"); rp.add_argument("--evidence", type=Path, required=True)
    rp.add_argument("--canonical", type=Path, required=True); rp.add_argument("--output", type=Path, required=True)
    al = sub.add_parser("alias"); al.add_argument("--evidence", type=Path, required=True)
    al.add_argument("--registry", type=Path, required=True); al.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    try:
        if a.command == "evidence":
            evidence = build_evidence(a.canonical)
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"candidates": evidence["candidate_count"], "classes": evidence["review_class_counts"],
                              "eligible_exact": len(eligible_exact(evidence)),
                              "evidence_sha256": evidence["evidence_sha256"]}, ensure_ascii=False))
        elif a.command == "sample":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            sample = stratified_sample(eligible_exact(evidence), a.rate, evidence["evidence_sha256"])
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps({"rate": a.rate, "seed_evidence_sha256": evidence["evidence_sha256"],
                                            "sample_count": len(sample), "items": sample},
                                           ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"sample_count": len(sample),
                              "by_type": dict(Counter(x["mapping_type"] for x in sample))}, ensure_ascii=False))
        elif a.command == "audit-sample":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            sample = json.loads(a.sample.read_text(encoding="utf-8"))["items"]
            v2_records, _ = load_canonical(a.v2fly_canonical)
            sing_records, _ = load_canonical(a.sing_canonical)
            result = audit_sample(evidence, sample, v2_records, sing_records)
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["result"] == "pass" else 3
        elif a.command == "approve":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            sample = json.loads(a.sample.read_text(encoding="utf-8"))["items"]
            audit = json.loads(a.audit.read_text(encoding="utf-8"))
            batch = build_batch(evidence, sample, audit, a.batch_id, a.approved_by, a.approved_at)
            if a.registry.exists():
                registry = json.loads(a.registry.read_text(encoding="utf-8"))
            else:
                registry = {"schema_version": "1.0.0", "policy_version": POLICY_VERSION,
                            "batches": [], "public_export_allowed": False}
            registry["batches"].append(batch)
            errors = validate_registry(registry)
            if errors:
                raise ValueError("registry validation failed: " + "; ".join(errors))
            a.registry.parent.mkdir(parents=True, exist_ok=True)
            a.registry.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"batch_id": batch["batch_id"], "approved": batch["item_count"],
                              "sample_count": len(sample)}, ensure_ascii=False))
        elif a.command == "validate-registry":
            registry = json.loads(a.registry.read_text(encoding="utf-8"))
            errors = validate_registry(registry)
            print(json.dumps({"valid": not errors, "errors": errors,
                              "active_approvals": len(active_approvals(registry))}, ensure_ascii=False))
            return 0 if not errors else 3
        elif a.command == "report-partial-disjoint":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            records, _ = load_canonical(a.canonical)
            report = classify_partial_disjoint(evidence, records)
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"partial_tier_counts": report["partial_tier_counts"],
                              "disjoint_count": report["disjoint_count"]}, ensure_ascii=False))
        elif a.command == "alias":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            registry = json.loads(a.registry.read_text(encoding="utf-8"))
            layer = build_alias_layer(evidence, registry)
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps(layer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"alias_count": layer["alias_count"]}, ensure_ascii=False))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
