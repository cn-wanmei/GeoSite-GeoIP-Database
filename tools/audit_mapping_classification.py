#!/usr/bin/env python3
"""Independent classification audit for mapping approval scope.

Second implementation (2027-01-02, PR #14 follow-up item 1): recomputes,
from the canonical-full records alone, the classification of every
evidence candidate and the approval status of every active/pending item,
without importing ``tools/mapping_approval.py`` (the approval/classification
implementation under audit) or trusting its classification output. The
frozen definitions it reimplements are documented in
docs/GEOSITE_SEMANTIC_SIGNATURE.md (semantic-signature/2),
docs/P2_P3_LEADING_DOT_AND_SUBSET_POLICY.md (canonical-leading-dot/1) and
docs/CROSS_REPO_RECONCILIATION_AUDIT.md (approval classes).

Taxonomy (priority order, a partition of all candidates):
  exact-set         semantic-signature/2 sets equal and non-empty;
  attribute-subset  sing semantic set a strict subset of v2fly;
  P1                raw typed matcher sets equal (no leading-dot
                    normalization), residual attributes never sing-side
                    superset/incomparable (matcher-equal-residual);
  P2                matcher sets equal only after domain_suffix leading-dot
                    normalization, same residual direction
                    (leading-dot family);
  P3                sing matcher set a strict subset of v2fly after
                    leading-dot normalization, same residual direction
                    (matcher-subset family);
  P4                everything else (bidirectional real differences).

Matcher identity is type/value/logical_context/invert. Residual direction
compares, per shared matcher, the union of residual effective attributes
(rule_attributes + label_attribute, mapping attribute folded away) on each
side: equal or v2fly strict superset is acceptable, anything else is not.

Approvable tiers inside P2/P3 are recomputed with the tightened gates:
  P2 approvable: 1..8 leading-dot roots, all single-label, leading-dot
                 rules a minority (<50%) of the label;
  P3 approvable: normalized v2fly-only matchers 1..20 and <=5% of the
                 v2fly rule count, every v2fly-only matcher already
                 host-covered by the sing set (uncovered=0), all
                 leading-dot roots single-label.

The audit then verifies, fail-closed:
  * evidence review_class / counts / semantic hashes recompute exactly;
  * the internal classification file (P1-P4 + P2/P3 tiers for the former
    pending-548 pool) matches the recomputation item for item;
  * active scope = exact-set + attribute-subset + P1 + P2-approvable +
    P3-approvable, batch by batch, with no mis-approval (an active item
    outside its class proof) and no missed approval (an approvable item
    left pending, or a not-approvable/permanent item approved);
  * pending composition (P2 not-approvable / P3 not-approvable / P4);
  * alias layer equals the active scope; three-field decoupling
    (approved / license review / public_export_allowed=false) everywhere.

Outputs: a summary-only public report (counts, batch ids, hashes; the
tool refuses to write it if any pending label token would appear) and an
optional per-item detail file that must live outside any ``reports/``
tree (internal storage only, R4). This tool never changes approval state
and never authorizes public export.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

V2FLY_FAMILY = "v2fly/domain-list-community"
SING_FAMILY = "SagerNet/sing-geosite"
P2_MAX_LEADING_DOT = 8
P3_SMALL_MAX_V2FLY_ONLY = 20
TAXONOMY_OF_APPROVAL_CLASS = {
    "exact-set": "exact-set",
    "attribute-subset": "attribute-subset",
    "matcher-equal-residual": "P1",
    "leading-dot-single-label": "P2",
    "matcher-subset-small": "P3",
}


def canon(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def digest_set(values: set[str]) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode("utf-8")).hexdigest()


def mapping_key(item: dict) -> str:
    return canon([item["mapping_type"], item["sing_source_label"],
                  item["v2fly_base_label"], item.get("attribute")])


def semantic_v2(record: dict, mapping_attribute: str | None) -> str:
    label_attribute = record.get("label_attribute")
    rule_attributes = sorted(set(record.get("rule_attributes") or []))
    if mapping_attribute is not None:
        effective = set(rule_attributes) | (
            {label_attribute} if label_attribute else set())
        if mapping_attribute in effective:
            label_attribute = mapping_attribute
            rule_attributes = sorted(effective - {mapping_attribute})
    return canon({
        "matcher_type": record.get("matcher_type"),
        "matcher_value": record.get("matcher_value"),
        "label_attribute": label_attribute,
        "rule_attributes": rule_attributes,
        "logical_context": record.get("logical_context", []),
        "invert": record.get("invert", False),
    })


def matcher_key(record: dict, normalized: bool = False) -> str:
    value = record.get("matcher_value")
    if normalized and record.get("matcher_type") == "domain_suffix" \
            and isinstance(value, str) and value.startswith("."):
        value = value[1:]
    return canon({"matcher_type": record.get("matcher_type"),
                  "matcher_value": value,
                  "logical_context": record.get("logical_context", []),
                  "invert": record.get("invert", False)})


def residual_attributes(record: dict,
                        mapping_attribute: str | None) -> frozenset:
    effective = set(record.get("rule_attributes") or [])
    if record.get("label_attribute"):
        effective.add(record["label_attribute"])
    if mapping_attribute is not None:
        effective.discard(mapping_attribute)
    return frozenset(effective)


def residual_other_count(v2_records: list[dict], sing_records: list[dict],
                         mapping_attribute: str | None,
                         normalized: bool) -> int:
    """Shared matchers whose residual direction is sing-superset or
    incomparable (union of residual attributes per matcher, per side)."""
    def grouped(records: list[dict]) -> dict[str, set]:
        out: dict[str, set] = defaultdict(set)
        for record in records:
            out[matcher_key(record, normalized)] |= set(
                residual_attributes(record, mapping_attribute))
        return out
    v2_grouped, sing_grouped = grouped(v2_records), grouped(sing_records)
    return sum(1 for key in set(v2_grouped) & set(sing_grouped)
               if not sing_grouped[key] <= v2_grouped[key])


def host_matches(host: Any, matcher_type: Any, value: Any) -> bool:
    if not isinstance(host, str) or not isinstance(value, str):
        return False
    if matcher_type == "domain":
        return host == value
    if matcher_type == "domain_suffix":
        return host.endswith(value) if value.startswith(".") else (
            host == value or host.endswith("." + value))
    if matcher_type == "domain_keyword":
        return value in host
    if matcher_type == "domain_regex":
        try:
            return re.search(value, host) is not None
        except re.error:
            return False
    return False


def matcher_host_covered(matcher_type: Any, value: Any,
                         sing_matchers: set[tuple]) -> bool:
    """True only if the matcher's whole host set is provably inside the
    sing host set; anything unprovable is uncovered (fail-closed)."""
    if (matcher_type, value) in sing_matchers:
        return True
    if matcher_type == "domain" and isinstance(value, str):
        parts = value.split(".")
        parents = [".".join(parts[i:]) for i in range(len(parts))]
        if any(("domain_suffix", parent) in sing_matchers
               for parent in parents):
            return True
        if any(("domain_suffix", "." + parent) in sing_matchers
               for parent in parents[1:]):
            return True
        return any(host_matches(value, t, v) for t, v in sing_matchers
                   if t in ("domain_keyword", "domain_regex"))
    if matcher_type == "domain_suffix" and isinstance(value, str):
        root = value[1:] if value.startswith(".") else value
        parts = root.split(".")
        parents = [".".join(parts[i:]) for i in range(len(parts))]
        if any(("domain_suffix", parent) in sing_matchers
               for parent in parents):
            return True
        if value.startswith(".") and any(
                ("domain_suffix", "." + parent) in sing_matchers
                for parent in parents):
            return True
        if any(("domain_suffix", "." + parent) in sing_matchers
               for parent in parents[1:]):
            return True
        return (("domain_suffix", "." + root) in sing_matchers
                and (("domain", root) in sing_matchers
                     or ("domain_suffix", root) in sing_matchers
                     or any(host_matches(root, t, v)
                            for t, v in sing_matchers
                            if t in ("domain_keyword", "domain_regex"))))
    if matcher_type == "domain_keyword" and isinstance(value, str):
        return any(t == "domain_keyword" and isinstance(v, str)
                   and v in value for t, v in sing_matchers)
    return False


def expansion(v2_records: list[dict], sing_records: list[dict]) -> dict:
    sing_matchers = {(r.get("matcher_type"), r.get("matcher_value"))
                     for r in sing_records}
    v2_matchers = {(r.get("matcher_type"), r.get("matcher_value"))
                   for r in v2_records}

    def normalized(matchers: set[tuple]) -> set[tuple]:
        return {(t, v[1:] if t == "domain_suffix" and isinstance(v, str)
                 and v.startswith(".") else v) for t, v in matchers}

    roots = sorted({v[1:] for t, v in sing_matchers
                    if t == "domain_suffix" and isinstance(v, str)
                    and v.startswith(".")})
    v2_only = normalized(v2_matchers) - normalized(sing_matchers)
    originals = {}
    for t, v in v2_matchers:
        key = (t, v[1:] if t == "domain_suffix" and isinstance(v, str)
               and v.startswith(".") else v)
        if key in v2_only:
            originals[key] = (t, v)
    uncovered = sum(1 for m in originals.values()
                    if not matcher_host_covered(m[0], m[1], sing_matchers))
    return {
        "leading_dot_count": len(roots),
        "leading_dot_single_label_count":
            sum(1 for r in roots if "." not in r),
        "leading_dot_roots_sha256": sha256_text(canon(roots)),
        "covered_v2fly_only_count": len(v2_only) - uncovered,
        "uncovered_v2fly_only_count": uncovered,
    }


def classify(item: dict, v2_records: list[dict],
             sing_records: list[dict]) -> dict:
    """Recompute taxonomy + tier for one candidate from records only."""
    variant = item["mapping_type"] == "attribute-variant-to-base-label"
    attr = item.get("attribute") if variant else None
    vk = {semantic_v2(r, attr) for r in v2_records}
    sk = {semantic_v2(r, attr) for r in sing_records}
    overlap = vk & sk
    review_class = ("exact-set" if vk == sk and vk else
                    "partial-overlap" if overlap else "disjoint")
    raw_v = {matcher_key(r) for r in v2_records}
    raw_s = {matcher_key(r) for r in sing_records}
    norm_v = {matcher_key(r, normalized=True) for r in v2_records}
    norm_s = {matcher_key(r, normalized=True) for r in sing_records}
    exp = expansion(v2_records, sing_records)
    if vk == sk and vk:
        taxonomy = "exact-set"
    elif sk and sk < vk:
        taxonomy = "attribute-subset"
    elif raw_v == raw_s and raw_s and residual_other_count(
            v2_records, sing_records, attr, normalized=False) == 0:
        taxonomy = "P1"
    elif norm_v == norm_s and norm_s and residual_other_count(
            v2_records, sing_records, attr, normalized=True) == 0:
        taxonomy = "P2"
    elif norm_s and norm_s < norm_v and residual_other_count(
            v2_records, sing_records, attr, normalized=True) == 0:
        taxonomy = "P3"
    else:
        taxonomy = "P4"
    tier = None
    if taxonomy == "P1":
        tier = "approvable-matcher-equal-residual"
    elif taxonomy == "P2":
        approvable = (
            1 <= exp["leading_dot_count"] <= P2_MAX_LEADING_DOT
            and exp["leading_dot_single_label_count"]
            == exp["leading_dot_count"]
            and exp["leading_dot_count"] * 2 < len(norm_s)
            and exp["uncovered_v2fly_only_count"] == 0)
        tier = ("approvable-leading-dot-single-label" if approvable
                else "not-approvable-all-leading-dot-tld-set")
    elif taxonomy == "P3":
        only = len(norm_v - norm_s)
        small = 1 <= only <= P3_SMALL_MAX_V2FLY_ONLY \
            and only * 20 <= item["v2fly_rule_count"]
        approvable = (small
                      and exp["uncovered_v2fly_only_count"] == 0
                      and exp["leading_dot_single_label_count"]
                      == exp["leading_dot_count"])
        tier = ("approvable-matcher-subset-small-covered" if approvable
                else "not-approvable-small-expanding" if small
                else "not-approvable-large")
    elif taxonomy == "P4":
        tier = "permanent-separate"
    return {
        "review_class": review_class,
        "taxonomy": taxonomy,
        "tier": tier,
        "evidence_match": (
            review_class == item["review_class"]
            and len(vk) == item["v2fly_rule_count"]
            and len(sk) == item["sing_rule_count"]
            and len(overlap) == item["exact_overlap_count"]
            and digest_set(vk) == item["v2fly_semantic_sha256"]
            and digest_set(sk) == item["sing_semantic_sha256"]
            and digest_set(overlap) == item["overlap_semantic_sha256"]),
        "norm_v2fly_only": len(norm_v - norm_s),
        "norm_sing_only": len(norm_s - norm_v),
        **exp,
    }


def load_canonical_index(path: Path):
    v2_base: dict[str, list[dict]] = defaultdict(list)
    v2_variant: dict[tuple[str, str], list[dict]] = defaultdict(list)
    sing_by_label: dict[str, list[dict]] = defaultdict(list)
    family_counts: Counter = Counter()
    gate_bad = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            family_counts[record["source_family"]] += 1
            if record.get("public_export_allowed") is not False:
                gate_bad += 1
            if record["source_family"] == V2FLY_FAMILY:
                v2_base[record["target_label"]].append(record)
                for attr in set(record.get("rule_attributes") or []):
                    v2_variant[(record["target_label"], attr)].append(record)
            elif record["source_family"] == SING_FAMILY:
                sing_by_label[record["target_label"]].append(record)
            else:
                gate_bad += 1
    return v2_base, v2_variant, sing_by_label, family_counts, gate_bad


def audit(canonical_path: Path, evidence: dict, registry: dict,
          alias: dict, classification: dict | None) -> tuple[dict, list]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    def check(name: str, ok: bool, detail: Any = None) -> bool:
        entry = {"name": name, "status": "pass" if ok else "FAIL"}
        if detail is not None:
            entry["detail"] = detail
        checks.append(entry)
        if not ok:
            errors.append(name)
        return ok

    items = evidence.get("items", [])
    check("evidence.signature_v2_and_closed",
          evidence.get("signature_version") == "semantic-signature/2"
          and evidence.get("public_export_allowed") is False)
    check("evidence.sha256_self_consistent",
          evidence.get("evidence_sha256") == sha256_text(canon({
              k: evidence[k] for k in (
                  "policy_version", "signature_version",
                  "canonical_input_sha256", "source_snapshots", "items")})))
    canonical_sha = sha256_file(canonical_path)
    check("canonical.hash_bound_to_evidence",
          canonical_sha == evidence.get("canonical_input_sha256"),
          {"sha256": canonical_sha})
    v2_base, v2_variant, sing_by_label, family_counts, gate_bad = \
        load_canonical_index(canonical_path)
    check("canonical.record_count_and_gates",
          sum(family_counts.values())
          == evidence.get("canonical_record_count") and gate_bad == 0,
          {"total": sum(family_counts.values()),
           "by_family": dict(sorted(family_counts.items())),
           "gate_bad": gate_bad})

    recomputed: dict[str, dict] = {}
    detail_items = []
    for item in items:
        variant = item["mapping_type"] == "attribute-variant-to-base-label"
        if variant:
            v2_records = v2_variant.get(
                (item["v2fly_base_label"], item["attribute"]), [])
        else:
            v2_records = v2_base.get(item["v2fly_base_label"], [])
        sing_records = sing_by_label.get(item["sing_source_label"], [])
        result = classify(item, v2_records, sing_records)
        key = mapping_key(item)
        recomputed[key] = result
        detail_items.append({
            "mapping_type": item["mapping_type"],
            "sing_source_label": item["sing_source_label"],
            "v2fly_base_label": item["v2fly_base_label"],
            "attribute": item.get("attribute"),
            "review_class": result["review_class"],
            "taxonomy": result["taxonomy"],
            "tier": result["tier"],
            "sing_rule_count": item["sing_rule_count"],
            "v2fly_rule_count": item["v2fly_rule_count"],
        })
    taxonomy_counts = Counter(r["taxonomy"] for r in recomputed.values())
    tier_counts = Counter(r["tier"] for r in recomputed.values()
                          if r["tier"])
    check("evidence.recomputed_all_candidates",
          all(r["evidence_match"] for r in recomputed.values()),
          {"candidates": len(items),
           "mismatched": sum(1 for r in recomputed.values()
                             if not r["evidence_match"])})
    check("taxonomy.partition_of_candidates",
          sum(taxonomy_counts.values()) == len(items),
          {"taxonomy_counts": dict(sorted(taxonomy_counts.items())),
           "tier_counts": dict(sorted(tier_counts.items()))})

    # Internal classification file (former pending-548 pool) vs recompute.
    if classification is not None:
        class_items = classification.get("items", [])
        mismatched = 0
        for entry in class_items:
            result = recomputed.get(mapping_key(entry))
            if result is None or result["taxonomy"] != entry.get(
                    "classification") or (
                    entry.get("p2p3_tier") is not None
                    and result["tier"] != entry["p2p3_tier"]):
                mismatched += 1
        check("classification_file.matches_recomputation",
              classification.get("public_export_allowed") is False
              and classification.get("evidence_sha256")
              == evidence.get("evidence_sha256") and mismatched == 0,
              {"classification_items": len(class_items),
               "mismatched": mismatched})

    # Registry: active batches, revoked batches, per-batch composition.
    revoked = {b["revokes_batch_id"] for b in registry.get("batches", [])
               if b.get("decision") == "revoke"}
    active: dict[str, dict] = {}
    active_batches = []
    batch_errors = []
    for batch in registry.get("batches", []):
        if batch.get("decision") == "approve" and \
                batch.get("items_sha256") != sha256_text(
                    canon(batch.get("items", []))):
            batch_errors.append(batch["batch_id"])
        if batch.get("decision") != "approve" \
                or batch["batch_id"] in revoked:
            continue
        active_batches.append(batch)
        for item in batch.get("items", []):
            active[mapping_key(item)] = {
                **item, "_batch_id": batch["batch_id"],
                "_batch_approval_class": batch.get("approval_class")}
    check("registry.closed_and_batch_hashes",
          registry.get("public_export_allowed") is False
          and not batch_errors,
          {"batch_count": len(registry.get("batches", [])),
           "revoked": sorted(revoked), "bad": batch_errors})
    check("approval.active_items_unique_and_in_evidence",
          sum(len(b.get("items", [])) for b in active_batches)
          == len(active) and set(active) <= set(recomputed),
          {"active": len(active)})

    def approval_class_of(item: dict) -> str | None:
        declared = {c for c in (item.get("approval_class"),
                                item.get("_batch_approval_class")) if c}
        if len(declared) > 1:
            return None
        if declared:
            return declared.pop()
        taxonomy = recomputed[mapping_key(item)]["taxonomy"] \
            if mapping_key(item) in recomputed else None
        return taxonomy if taxonomy in ("exact-set", "attribute-subset") \
            else None

    # No mis-approval: every active item's taxonomy must be the one its
    # approval_class claims, and P2/P3 actives must be approvable-tier.
    misapproved = Counter()
    for key, item in active.items():
        approval_class = approval_class_of(item)
        result = recomputed.get(key)
        expected_taxonomy = TAXONOMY_OF_APPROVAL_CLASS.get(approval_class)
        if result is None or expected_taxonomy is None \
                or result["taxonomy"] != expected_taxonomy:
            misapproved[approval_class or "unresolved"] += 1
        elif approval_class == "leading-dot-single-label" and result[
                "tier"] != "approvable-leading-dot-single-label":
            misapproved[approval_class] += 1
        elif approval_class == "matcher-subset-small" and result[
                "tier"] != "approvable-matcher-subset-small-covered":
            misapproved[approval_class] += 1
    check("approval.no_misapproval", not misapproved,
          {"active": len(active),
           "misapproved_by_class": dict(sorted(misapproved.items()))})

    # No missed approval / no over-approval: the approvable universe is
    # exactly the active scope.
    approvable = {key for key, result in recomputed.items()
                  if result["taxonomy"] in ("exact-set", "attribute-subset",
                                            "P1")
                  or result["tier"] in (
                      "approvable-leading-dot-single-label",
                      "approvable-matcher-subset-small-covered")}
    check("approval.no_missed_or_extra_approval",
          approvable == set(active),
          {"approvable": len(approvable), "active": len(active),
           "missed": len(approvable - set(active)),
           "extra": len(set(active) - approvable)})

    pending_keys = set(recomputed) - set(active)
    pending_taxonomy = Counter(recomputed[k]["taxonomy"]
                               for k in pending_keys)
    pending_tiers = Counter(recomputed[k]["tier"] for k in pending_keys)
    pending_review = Counter(
        next(i["review_class"] for i in items if mapping_key(i) == k)
        for k in pending_keys)
    active_by_class = Counter(approval_class_of(i) or "unresolved"
                              for i in active.values())
    check("pending.composition",
          all(recomputed[k]["taxonomy"] in ("P2", "P3", "P4")
              for k in pending_keys),
          {"pending": len(pending_keys),
           "pending_by_taxonomy": dict(sorted(pending_taxonomy.items())),
           "pending_by_tier": dict(sorted(pending_tiers.items())),
           "pending_by_review_class":
               dict(sorted(pending_review.items()))})

    aliases = alias.get("aliases", [])
    active_labels = {i["sing_source_label"] for i in active.values()}
    check("alias.matches_active_scope_and_decoupling",
          alias.get("alias_count") == len(aliases) == len(active)
          and {a["sing_source_label"] for a in aliases} == active_labels
          and all(a.get("mapping_decision") == "approved"
                  and a.get("license_status") == "review"
                  and a.get("public_export_allowed") is False
                  for a in aliases)
          and alias.get("evidence_sha256")
          == evidence.get("evidence_sha256"),
          {"alias_count": len(aliases),
           "rule_count_sum": sum(a["rule_count"] for a in aliases)})

    for entry in detail_items:
        key = mapping_key(entry)
        entry["status"] = "active" if key in active else "pending"
        entry["batch_id"] = active[key]["_batch_id"] if key in active \
            else None
        entry["approval_class"] = approval_class_of(active[key]) \
            if key in active else None

    summary = {
        "schema_version": "1.0.0",
        "kind": "mapping-classification-independent-audit",
        "summary_only": True,
        "public_export": False,
        "license_status": "review",
        "conclusion": "pass" if not errors else "FAIL",
        "method": "second implementation recomputing semantic-signature/2, "
                  "matcher/residual taxonomy (exact-set/attribute-subset/"
                  "P1/P2/P3/P4) and P2/P3 approvable tiers from "
                  "canonical-full records; no import of the approval "
                  "implementation under audit",
        "candidates": len(items),
        "taxonomy_counts": dict(sorted(taxonomy_counts.items())),
        "tier_counts": dict(sorted(tier_counts.items())),
        "approval_scope": {
            "active": len(active),
            "active_by_approval_class": dict(sorted(
                active_by_class.items())),
            "active_batches": [
                {"batch_id": b["batch_id"],
                 "approval_class": b.get("approval_class"),
                 "item_count": len(b.get("items", [])),
                 "items_sha256": b.get("items_sha256")}
                for b in active_batches],
            "pending": len(pending_keys),
            "pending_by_taxonomy": dict(sorted(pending_taxonomy.items())),
            "pending_by_tier": dict(sorted(pending_tiers.items())),
            "pending_by_review_class": dict(sorted(
                pending_review.items())),
            "license_status": "review",
            "public_export_allowed": False,
        },
        "hashes": {
            "canonical_full_sha256": canonical_sha,
            "evidence_sha256": evidence.get("evidence_sha256"),
        },
        "checks": checks,
        "errors": errors,
        "_pending_labels": {next(
            i["sing_source_label"] for i in items if mapping_key(i) == k)
            for k in pending_keys},
    }
    return summary, detail_items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical-full", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--alias", type=Path, required=True)
    parser.add_argument("--classification", type=Path, default=None,
                        help="internal classification file to cross-check")
    parser.add_argument("--output-summary", type=Path, default=None,
                        help="summary-only public report JSON")
    parser.add_argument("--output-detail", type=Path, default=None,
                        help="per-item detail JSON (internal storage only; "
                             "refused under any reports/ tree)")
    args = parser.parse_args(argv)
    if args.output_detail is not None and \
            "reports" in args.output_detail.parts:
        print("ERROR: per-item detail must not be written under a "
              "reports/ tree (public); use internal storage",
              file=sys.stderr)
        return 2
    try:
        evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
        registry = json.loads(args.registry.read_text(encoding="utf-8"))
        alias = json.loads(args.alias.read_text(encoding="utf-8"))
        classification = json.loads(
            args.classification.read_text(encoding="utf-8")) \
            if args.classification else None
        summary, detail_items = audit(
            args.canonical_full, evidence, registry, alias, classification)
        summary["hashes"].update({
            "evidence_file_sha256": sha256_file(args.evidence),
            "registry_file_sha256": sha256_file(args.registry),
            "registry_canonical_json_sha256": sha256_text(json.dumps(
                registry, ensure_ascii=False, sort_keys=True)),
            "alias_file_sha256": sha256_file(args.alias),
        })
        if args.classification:
            summary["hashes"]["classification_file_sha256"] = sha256_file(
                args.classification)
        pending_labels = summary.pop("_pending_labels")
        if args.output_detail is not None:
            detail = {
                "schema_version": "1.0.0",
                "kind": "mapping-classification-independent-audit-detail",
                "license_status": "review",
                "public_export_allowed": False,
                "evidence_sha256": evidence.get("evidence_sha256"),
                "item_count": len(detail_items),
                "items": detail_items,
            }
            args.output_detail.parent.mkdir(parents=True, exist_ok=True)
            args.output_detail.write_text(
                json.dumps(detail, ensure_ascii=False, indent=2,
                           sort_keys=True) + "\n", encoding="utf-8")
            summary["hashes"]["detail_file_sha256"] = sha256_file(
                args.output_detail)
            summary["detail_item_count"] = len(detail_items)
        text = json.dumps(summary, ensure_ascii=False, indent=2,
                          sort_keys=True)
        tokens = set(re.findall(r"[A-Za-z0-9@!_-]+", text))
        if tokens & pending_labels:
            print("ERROR: summary would leak a pending label; refusing "
                  "to emit", file=sys.stderr)
            return 2
        if args.output_summary is not None:
            args.output_summary.parent.mkdir(parents=True, exist_ok=True)
            args.output_summary.write_text(text + "\n", encoding="utf-8")
        print(text)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0 if summary["conclusion"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
