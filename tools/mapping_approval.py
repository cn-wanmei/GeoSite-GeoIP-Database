#!/usr/bin/env python3
"""Stage-2 mapping approval mechanism: evidence, sampling audit, registry, alias merge.

Policy (approved by the user 2027-01-01, docs/STAGE2_DECISION_PACK.md §1):
exact-set mappings may be batch-approved only when every item machine-verifiably
satisfies the evidence standard (strict semantic-set equality under the frozen
signature definition, pinned input snapshots, stable/unstable consistency,
complete provenance) and a stratified 5% sample audit passes. The partial
attribute-subset subclass (sing semantic set a strict subset of the v2fly
set, machine-provable via sing_only_count=0 and overlap hash == sing hash)
may be approved as a separate batch under the same evidence standard with a
100% audit of the subclass (user-approved separately 2027-01-01); the reverse
subset direction is never eligible, because approving it would silently drop
sing-only rules. Approval is a
technical-equivalence decision only: it never changes license_status (sing
stays review) and never enables public export (public_export_allowed=false).
Merged output is an internal alias layer over the canonical records.

Review remediation 2027-01-01 (ChatGPT independent review R1/R2/R3/R5):
- R1: new evidence uses semantic-signature/2, which includes label_attribute
  (normalization documented in semantic()); /1 remains readable only for
  already-approved batches bound to their original evidence.
- R2: build_batch / build_attribute_subset_batch verify that the audit is
  bound to the current evidence and sample (evidence_sha256,
  sample_keys_sha256, sample_mapping_keys, sample_count, error_count=0,
  result=pass); unbound or mismatched audits are refused.
- R3: build_alias_layer revalidates every active batch against current
  evidence (evidence/canonical hashes, source_snapshots incl. sing stable
  and unstable commits, signature version, both semantic hashes per item);
  any drift invalidates the approval pending re-review (fail-closed).
- R5: validate_registry actually runs the JSON Schema in
  schemas/geosite-mapping-approval-registry.schema.json and merges schema
  errors with structural/hash errors.
- R4 (user decision A, 2027-01-01): the public repository keeps only
  counts / batch ids / hashes / conclusion summaries under
  reports/mapping-approvals/; per-item alias/registry/evidence detail
  lives in internal storage outside the public tree, identified in the
  public summaries by SHA256 only. Detail-producing CLI commands refuse
  to write under reports/mapping-approvals/ (use internal storage, then
  `summarize-public`); `check-public-summaries` scans the public tree
  and rejects per-item detail fields. Already-published detail remains
  in Git history/forks and cannot be erased by this change.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

POLICY_VERSION = "stage2-mapping-approval/1"
SIGNATURE_VERSION = "semantic-signature/2"
LEGACY_SIGNATURE_VERSION = "semantic-signature/1"
KNOWN_SIGNATURE_VERSIONS = (LEGACY_SIGNATURE_VERSION, SIGNATURE_VERSION)
REGISTRY_SCHEMA_PATH = (Path(__file__).resolve().parents[1] / "schemas"
                        / "geosite-mapping-approval-registry.schema.json")
V2 = "v2fly/domain-list-community"
SING = "SagerNet/sing-geosite"
STABLE_ID = "geosite.sagernet.sing-geosite-stable"
UNSTABLE_ID = "geosite.sagernet.sing-geosite-unstable"

def canon(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def semantic(record: dict, with_attributes: bool = True,
             signature_version: str = SIGNATURE_VERSION,
             mapping_attribute: str | None = None) -> str:
    """Frozen signature definition, versioned (docs/GEOSITE_SEMANTIC_SIGNATURE.md).

    semantic-signature/1 (legacy, read-only compatibility for batches
    approved under it): matcher_type, matcher_value, logical_context,
    invert, plus rule_attributes only for same-name comparisons
    (with_attributes=True). label_attribute was excluded -- the R1 defect:
    it contradicted the decision pack, which requires label attribute in
    the signature.

    semantic-signature/2 (current; all new evidence): matcher_type,
    matcher_value, label_attribute, rule_attributes, logical_context,
    invert are ALL included, after this normalization of the attribute
    layers (the two sources store the same scope in different layers):
      effective = set(rule_attributes) union ({label_attribute} if set)
      * variant comparison (mapping_attribute = the mapped attribute A):
        if A in effective, normalized label_attribute = A and normalized
        rule_attributes = sorted(effective - {A}). This folds the v2fly
        representation (label_attribute=None, A in rule_attributes) and
        the sing representation (label_attribute=A, rule_attributes=[])
        onto the same signature, while any residual attribute (e.g.
        v2fly [A, cn] vs sing @A) still distinguishes the records.
        If A not in effective, the record keeps its own label_attribute
        and rule_attributes, so a sing record from the wrong variant
        (label_attribute=cn compared under A=ads) or a v2fly record
        lacking A can never equal the @A side.
      * same-name comparison (mapping_attribute=None): label_attribute
        and rule_attributes are taken as-is, so a sing variant record
        (label_attribute set) never equals a same-name v2fly record.
    Intentional identification: only the layer carrying the mapping
    attribute is folded; canonical records always retain the original
    label_attribute / rule_attributes layers separately.
    """
    if signature_version == LEGACY_SIGNATURE_VERSION:
        d = {"matcher_type": record.get("matcher_type"), "matcher_value": record.get("matcher_value"),
             "logical_context": record.get("logical_context", []), "invert": record.get("invert", False)}
        if with_attributes:
            d["rule_attributes"] = sorted(record.get("rule_attributes") or [])
        return canon(d)
    if signature_version != SIGNATURE_VERSION:
        raise ValueError(f"unknown signature_version: {signature_version!r}")
    label_attribute = record.get("label_attribute")
    rule_attributes = sorted(set(record.get("rule_attributes") or []))
    if mapping_attribute is not None:
        effective = set(rule_attributes) | ({label_attribute} if label_attribute else set())
        if mapping_attribute in effective:
            label_attribute = mapping_attribute
            rule_attributes = sorted(effective - {mapping_attribute})
    return canon({"matcher_type": record.get("matcher_type"),
                  "matcher_value": record.get("matcher_value"),
                  "label_attribute": label_attribute,
                  "rule_attributes": rule_attributes,
                  "logical_context": record.get("logical_context", []),
                  "invert": record.get("invert", False)})

def digest_set(values) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode("utf-8")).hexdigest()

def mapping_key(item: dict) -> str:
    return canon([item["mapping_type"], item["sing_source_label"], item["v2fly_base_label"], item.get("attribute")])

def sample_keys_sha256(items) -> str:
    return sha256_text(canon([mapping_key(x) for x in items]))

def evidence_signature_version(evidence: dict) -> str:
    # Evidence written before signature versioning was recorded is /1 by
    # definition; anything else unknown is refused rather than guessed.
    version = evidence.get("signature_version", LEGACY_SIGNATURE_VERSION)
    if version not in KNOWN_SIGNATURE_VERSIONS:
        raise ValueError(f"unknown evidence signature_version: {version!r}")
    return version

def compute_evidence_sha256(evidence: dict) -> str:
    return sha256_text(canon({k: evidence[k] for k in
        ("policy_version", "signature_version", "canonical_input_sha256", "source_snapshots", "items")}))

def verify_evidence(evidence: dict) -> None:
    """Fail closed if the evidence清单 is internally inconsistent (R3)."""
    evidence_signature_version(evidence)
    if evidence.get("public_export_allowed") is not False:
        raise ValueError("evidence public_export_allowed must be false")
    if evidence.get("evidence_sha256") != compute_evidence_sha256(evidence):
        raise ValueError("evidence_sha256 mismatch: evidence清单 drifted or was tampered with; "
                         "approvals bound to it are invalidated pending re-review")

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

def build_evidence(canonical_path: Path, signature_version: str = SIGNATURE_VERSION) -> dict:
    """Build evidence under the current signature (/2) by default.

    signature_version=/1 exists only to reproduce/verify the evidence an
    already-approved legacy batch was bound to; new approvals must use /2
    (build_batch/build_attribute_subset_batch refuse /1 evidence).
    """
    if signature_version not in KNOWN_SIGNATURE_VERSIONS:
        raise ValueError(f"unknown signature_version: {signature_version!r}")
    records, canonical_sha = load_canonical(canonical_path)
    v2_base, sing_base, sing_variant, snapshots = candidate_sets(records)
    items = []
    def add(mapping_type, sing_label, base, attribute, v2_records, sing_records):
        variant = mapping_type == "attribute-variant-to-base-label"
        vk = {semantic(r, not variant, signature_version, attribute if variant else None)
              for r in v2_records}
        sk = {semantic(r, not variant, signature_version, attribute if variant else None)
              for r in sing_records}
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
        "signature_version": signature_version,
        "canonical_input_sha256": canonical_sha, "canonical_record_count": len(records),
        "source_snapshots": snapshots,
        "candidate_count": len(items), "review_class_counts": dict(sorted(classes.items())),
        "items": items, "public_export_allowed": False}
    evidence["evidence_sha256"] = compute_evidence_sha256(evidence)
    return evidence

def eligible_exact(evidence: dict) -> list:
    return [x for x in evidence["items"] if x["review_class"] == "exact-set"
            and x["stable_unstable_consistent"] and x["provenance_complete"]
            and x["v2fly_semantic_sha256"] == x["sing_semantic_sha256"]
            and x["v2fly_rule_count"] == x["sing_rule_count"] > 0]

def eligible_attribute_subset(evidence: dict) -> list:
    """Partial-overlap items where the sing set is a strict subset of v2fly.

    Machine proof: sing_only_count == 0, every sing rule overlaps
    (exact_overlap_count == sing_rule_count) and the overlap semantic hash
    equals the sing semantic hash, under the same stable/unstable and
    provenance gates as exact-set. v2fly_only_count > 0 keeps this disjoint
    from exact-set (already approved separately).
    """
    return [x for x in evidence["items"] if x["review_class"] == "partial-overlap"
            and x["stable_unstable_consistent"] and x["provenance_complete"]
            and x["sing_only_count"] == 0 and x["v2fly_only_count"] > 0
            and x["exact_overlap_count"] == x["sing_rule_count"] > 0
            and x["overlap_semantic_sha256"] == x["sing_semantic_sha256"]]

def _audit_binding(evidence: dict, sample: list) -> dict:
    """Fields binding an audit result to one evidence清单 and sample (R2)."""
    return {"evidence_sha256": evidence["evidence_sha256"],
            "signature_version": evidence_signature_version(evidence),
            "sample_count": len(sample),
            "sample_mapping_keys": [mapping_key(x) for x in sample],
            "sample_keys_sha256": sample_keys_sha256(sample)}

def _verify_audit_binding(evidence: dict, sample: list, audit: dict, what: str) -> None:
    """Refuse an audit not bound to this evidence/sample (R2, fail-closed).

    Audits produced before R2 lack the binding fields and are therefore
    refused for new batches; they remain historical records only.
    """
    if audit.get("result") != "pass" or audit.get("error_count") != 0:
        raise ValueError(f"{what} audit failed; batch approval is paused per policy")
    expected = _audit_binding(evidence, sample)
    for field in ("evidence_sha256", "signature_version", "sample_count",
                  "sample_mapping_keys", "sample_keys_sha256"):
        if audit.get(field) != expected[field]:
            raise ValueError(
                f"{what} audit is not bound to the current evidence/sample: "
                f"{field} mismatch (audit={audit.get(field)!r}, expected={expected[field]!r}); "
                "batch approval refused")

def _require_current_signature(evidence: dict) -> None:
    if evidence_signature_version(evidence) != SIGNATURE_VERSION:
        raise ValueError(
            f"new approvals require {SIGNATURE_VERSION} evidence; got "
            f"{evidence_signature_version(evidence)} (legacy evidence may only "
            "revalidate already-approved batches, R1)")

def audit_attribute_subset(evidence: dict, items: list, v2fly_records, sing_records) -> dict:
    """100% audit of the attribute-subset subclass from independent inputs."""
    verify_evidence(evidence)
    errors = []
    for item in items:
        vk, _ = semantic_sets_for(v2fly_records, item, evidence_signature_version(evidence))
        _, sk = semantic_sets_for(sing_records, item, evidence_signature_version(evidence))
        if digest_set(vk) != item["v2fly_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "v2fly semantic hash mismatch on independent recomputation"})
        if digest_set(sk) != item["sing_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "sing semantic hash mismatch on independent recomputation"})
        if not sk < vk:
            errors.append({"mapping_key": mapping_key(item), "error": "sing semantic set is not a strict subset of v2fly on independent recomputation"})
    return {**_audit_binding(evidence, items),
            "error_count": len(errors), "errors": errors,
            "result": "pass" if not errors else "fail"}

def build_attribute_subset_batch(evidence: dict, audit: dict, batch_id: str, approved_by: str, approved_at: str) -> dict:
    verify_evidence(evidence)
    _require_current_signature(evidence)
    items = eligible_attribute_subset(evidence)
    if not items:
        raise ValueError("no eligible attribute-subset items")
    if audit.get("sample_count") != len(items):
        raise ValueError("attribute-subset approval requires a 100% audit of the subclass")
    _verify_audit_binding(evidence, items, audit, "attribute-subset")
    batch_items = [{
        "mapping_type": x["mapping_type"], "sing_source_label": x["sing_source_label"],
        "v2fly_base_label": x["v2fly_base_label"], "attribute": x["attribute"],
        "rule_count": x["sing_rule_count"], "semantic_sha256": x["sing_semantic_sha256"],
        "sing_semantic_sha256": x["sing_semantic_sha256"],
        "v2fly_rule_count": x["v2fly_rule_count"],
        "v2fly_semantic_sha256": x["v2fly_semantic_sha256"],
        "sing_only_count": 0}
        for x in items]
    return {
        "batch_id": batch_id, "decision": "approve", "approval_class": "attribute-subset",
        "policy_version": POLICY_VERSION,
        "signature_version": evidence_signature_version(evidence),
        "approved_by": approved_by, "approved_at": approved_at,
        "evidence_sha256": evidence["evidence_sha256"],
        "canonical_input_sha256": evidence["canonical_input_sha256"],
        "source_snapshots": evidence["source_snapshots"],
        "item_count": len(batch_items),
        "items_sha256": sha256_text(canon(batch_items)),
        "items": batch_items,
        "sampling": {"rate": 1.0, "sample_count": len(items),
                     "sample_keys_sha256": sample_keys_sha256(items),
                     "sample_mapping_keys": [mapping_key(x) for x in items],
                     "audit_result": audit["result"], "audit_error_count": audit["error_count"],
                     "audit_evidence_sha256": audit["evidence_sha256"],
                     "audit_sample_keys_sha256": audit["sample_keys_sha256"]},
        "reason": "partial attribute-subset subclass: sing semantic set is a strict subset of the v2fly set (sing_only_count=0, overlap hash == sing hash); user approved this subclass as a separate batch 2027-01-01; 100% audit",
        "license_status_at_approval": "review", "public_export_allowed": False}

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

def semantic_sets_for(records, item, signature_version: str = SIGNATURE_VERSION):
    """Recompute both semantic sets for one mapping from canonical records."""
    variant = item["mapping_type"] == "attribute-variant-to-base-label"
    vk, sk = set(), set()
    for r in records:
        if r["source_family"] == V2 and r["target_label"] == item["v2fly_base_label"]:
            if variant and item["attribute"] not in (r.get("rule_attributes") or []):
                continue
            vk.add(semantic(r, not variant, signature_version,
                            item["attribute"] if variant else None))
        elif r["source_family"] == SING and r["target_label"] == item["sing_source_label"]:
            sk.add(semantic(r, not variant, signature_version,
                            item["attribute"] if variant else None))
    return vk, sk

def audit_sample(evidence: dict, sample: list, v2fly_records, sing_records) -> dict:
    """Independent sample audit: recompute sets from separately built inputs.

    v2fly_records / sing_records come from independent parse+canonicalize runs
    (v2fly-only and sing-only), not from the evidence canonical file. The
    result is bound to the evidence and sample清单 (R2).
    """
    verify_evidence(evidence)
    errors = []
    for item in sample:
        vk, _ = semantic_sets_for(v2fly_records, item, evidence_signature_version(evidence))
        _, sk = semantic_sets_for(sing_records, item, evidence_signature_version(evidence))
        if digest_set(vk) != item["v2fly_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "v2fly semantic hash mismatch on independent recomputation"})
        if digest_set(sk) != item["sing_semantic_sha256"]:
            errors.append({"mapping_key": mapping_key(item), "error": "sing semantic hash mismatch on independent recomputation"})
        if vk != sk:
            errors.append({"mapping_key": mapping_key(item), "error": "semantic sets not equal on independent recomputation"})
    return {**_audit_binding(evidence, sample),
            "error_count": len(errors), "errors": errors,
            "result": "pass" if not errors else "fail"}

def build_batch(evidence: dict, sample: list, audit: dict, batch_id: str, approved_by: str, approved_at: str) -> dict:
    verify_evidence(evidence)
    _require_current_signature(evidence)
    items = eligible_exact(evidence)
    if not items:
        raise ValueError("no eligible exact-set items")
    if not sample:
        raise ValueError("sample audit sample must not be empty; batch approval refused")
    eligible_keys = {mapping_key(x) for x in items}
    sample_keys = [mapping_key(x) for x in sample]
    if len(set(sample_keys)) != len(sample_keys) or not set(sample_keys) <= eligible_keys:
        raise ValueError("audit sample is not a duplicate-free subset of the eligible exact-set items; "
                         "batch approval refused")
    _verify_audit_binding(evidence, sample, audit, "sample")
    batch_items = [{
        "mapping_type": x["mapping_type"], "sing_source_label": x["sing_source_label"],
        "v2fly_base_label": x["v2fly_base_label"], "attribute": x["attribute"],
        "rule_count": x["v2fly_rule_count"], "semantic_sha256": x["v2fly_semantic_sha256"],
        "v2fly_semantic_sha256": x["v2fly_semantic_sha256"],
        "sing_semantic_sha256": x["sing_semantic_sha256"]}
        for x in items]
    return {
        "batch_id": batch_id, "decision": "approve", "approval_class": "exact-set",
        "policy_version": POLICY_VERSION,
        "signature_version": evidence_signature_version(evidence),
        "approved_by": approved_by, "approved_at": approved_at,
        "evidence_sha256": evidence["evidence_sha256"],
        "canonical_input_sha256": evidence["canonical_input_sha256"],
        "source_snapshots": evidence["source_snapshots"],
        "item_count": len(batch_items),
        "items_sha256": sha256_text(canon(batch_items)),
        "items": batch_items,
        "sampling": {"rate": 0.05, "sample_count": len(sample),
                     "sample_keys_sha256": sample_keys_sha256(sample),
                     "sample_mapping_keys": sample_keys,
                     "audit_result": audit["result"], "audit_error_count": audit["error_count"],
                     "audit_evidence_sha256": audit["evidence_sha256"],
                     "audit_sample_keys_sha256": audit["sample_keys_sha256"]},
        "license_status_at_approval": "review", "public_export_allowed": False}

def _schema_errors(registry: dict) -> list:
    """R5: actually run the registry JSON Schema; fail closed if unavailable."""
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return ["jsonschema package unavailable; registry schema validation cannot run (fail-closed)"]
    try:
        schema = json.loads(REGISTRY_SCHEMA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"registry schema unreadable at {REGISTRY_SCHEMA_PATH}: {exc} (fail-closed)"]
    errors = []
    for err in sorted(Draft202012Validator(schema).iter_errors(registry),
                      key=lambda e: [str(p) for p in e.absolute_path]):
        location = "/".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"schema: {location}: {err.message}")
    return errors

def validate_registry(registry: dict) -> list:
    """JSON Schema (R5) + structural/hash validation; [] means valid."""
    errors = _schema_errors(registry)
    if not isinstance(registry, dict):
        return errors + ["registry must be an object"]
    if registry.get("public_export_allowed") is not False:
        errors.append("registry public_export_allowed must be false")
    batches = registry.get("batches")
    if not isinstance(batches, list):
        return errors + ["batches must be an array"]
    seen_batches, active = set(), {}
    for batch in batches:
        if not isinstance(batch, dict):
            errors.append(f"batch must be an object: {batch!r}")
            continue
        bid = batch.get("batch_id")
        if not bid or bid in seen_batches:
            errors.append(f"duplicate/missing batch_id: {bid}")
            continue
        seen_batches.add(bid)
        if batch.get("public_export_allowed") is not False:
            errors.append(f"{bid}: public_export_allowed must be false")
        if batch.get("decision") == "approve":
            if batch.get("signature_version") not in KNOWN_SIGNATURE_VERSIONS:
                errors.append(f"{bid}: unknown/missing signature_version {batch.get('signature_version')!r}")
            items = batch.get("items", [])
            if not isinstance(items, list):
                errors.append(f"{bid}: items must be an array")
                continue
            if batch.get("item_count") != len(items):
                errors.append(f"{bid}: item_count mismatch")
            if batch.get("items_sha256") != sha256_text(canon(items)):
                errors.append(f"{bid}: items_sha256 mismatch")
            try:
                keys = [mapping_key(x) for x in items]
            except (KeyError, TypeError):
                errors.append(f"{bid}: item missing mapping key fields")
                continue
            if len(set(keys)) != len(keys):
                errors.append(f"{bid}: duplicate mapping keys")
            for key in keys:
                if key in active:
                    errors.append(f"{bid}: mapping already approved in {active[key]}: {key}")
                active[key] = bid
            if batch.get("approval_class") == "attribute-subset":
                for item in items:
                    if item.get("sing_only_count") != 0:
                        errors.append(f"{bid}: attribute-subset item must record sing_only_count=0: {mapping_key(item)}")
                    if not (0 < item.get("rule_count", 0) < item.get("v2fly_rule_count", 0)):
                        errors.append(f"{bid}: attribute-subset item rule_count must be a strict subset of v2fly_rule_count: {mapping_key(item)}")
                    if item.get("semantic_sha256") == item.get("v2fly_semantic_sha256"):
                        errors.append(f"{bid}: attribute-subset item semantic hash must differ from v2fly hash: {mapping_key(item)}")
                    if item.get("sing_semantic_sha256") not in (None, item.get("semantic_sha256")):
                        errors.append(f"{bid}: attribute-subset sing_semantic_sha256 must equal semantic_sha256: {mapping_key(item)}")
            elif batch.get("approval_class") not in (None, "exact-set"):
                errors.append(f"{bid}: unknown approval_class {batch.get('approval_class')}")
            else:
                for item in items:
                    # New exact-set items carry both hashes; legacy /1 items
                    # may omit them (see build_alias_layer migration rule).
                    for field in ("v2fly_semantic_sha256", "sing_semantic_sha256"):
                        if field in item and item[field] != item.get("semantic_sha256"):
                            errors.append(f"{bid}: exact-set {field} must equal semantic_sha256: {mapping_key(item)}")
            sampling = batch.get("sampling", {})
            if not isinstance(sampling, dict):
                errors.append(f"{bid}: sampling must be an object")
                continue
            if sampling.get("audit_result") != "pass" or sampling.get("audit_error_count") != 0:
                errors.append(f"{bid}: sampling audit must pass with zero errors")
            sample_keys = sampling.get("sample_mapping_keys", [])
            if sampling.get("sample_count") != len(sample_keys):
                errors.append(f"{bid}: sample_count mismatch")
            if len(set(sample_keys)) != len(sample_keys):
                errors.append(f"{bid}: duplicate sample mapping keys")
            if sampling.get("sample_keys_sha256") != sha256_text(canon(sample_keys)):
                errors.append(f"{bid}: sample_keys_sha256 mismatch")
            # R2 binding recorded at approval time, when present, must agree
            # with the batch's own evidence/sample (legacy batches predate it).
            if "audit_evidence_sha256" in sampling and \
                    sampling["audit_evidence_sha256"] != batch.get("evidence_sha256"):
                errors.append(f"{bid}: audit_evidence_sha256 does not match batch evidence_sha256")
            if "audit_sample_keys_sha256" in sampling and \
                    sampling["audit_sample_keys_sha256"] != sampling.get("sample_keys_sha256"):
                errors.append(f"{bid}: audit_sample_keys_sha256 does not match sample_keys_sha256")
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
    """mapping_key -> batch item (with batch binding) for active approvals."""
    active = {}
    for batch in registry.get("batches", []):
        if batch.get("decision") == "approve":
            for item in batch["items"]:
                active[mapping_key(item)] = {**item, "batch_id": batch["batch_id"],
                    "approval_class": batch.get("approval_class", "exact-set"),
                    "batch_signature_version": batch.get("signature_version"),
                    "batch_evidence_sha256": batch.get("evidence_sha256"),
                    "batch_canonical_input_sha256": batch.get("canonical_input_sha256"),
                    "batch_source_snapshots": batch.get("source_snapshots")}
        elif batch.get("decision") == "revoke":
            for key in [k for k, v in active.items() if v["batch_id"] == batch.get("revokes_batch_id")]:
                del active[key]
    return active

def _snapshots_canon(snapshots) -> str:
    return canon(sorted((canon(s) for s in (snapshots or []))))

def _verify_batch_binding(approved: dict, evidence: dict) -> None:
    """R3: an approval is valid only for the exact inputs it was bound to."""
    bid = approved["batch_id"]
    checks = [
        ("evidence_sha256", approved.get("batch_evidence_sha256"), evidence.get("evidence_sha256")),
        ("canonical_input_sha256", approved.get("batch_canonical_input_sha256"),
         evidence.get("canonical_input_sha256")),
        ("signature_version", approved.get("batch_signature_version"),
         evidence_signature_version(evidence)),
    ]
    for field, bound, current in checks:
        if bound != current:
            raise ValueError(
                f"batch {bid}: {field} drifted (approved={bound!r}, current={current!r}); "
                "approval invalidated pending re-review")
    if _snapshots_canon(approved.get("batch_source_snapshots")) != \
            _snapshots_canon(evidence.get("source_snapshots")):
        raise ValueError(
            f"batch {bid}: source_snapshots drifted (incl. sing stable/unstable commits); "
            "approval invalidated pending re-review")
    snapshot_ids = {s.get("source_id") for s in evidence.get("source_snapshots", [])}
    if not {STABLE_ID, UNSTABLE_ID}.issubset(snapshot_ids):
        raise ValueError(
            f"batch {bid}: evidence source_snapshots missing sing stable/unstable pins; "
            "approval invalidated pending re-review")

def build_alias_layer(evidence: dict, registry: dict) -> dict:
    """Internal alias layer: approved sing label -> v2fly label/attribute.

    Fails closed if any active approval no longer matches current evidence
    (input drift invalidates approval until re-review, per policy). R3:
    each active batch must still be bound to the current evidence hash,
    canonical input hash, source snapshots (incl. sing stable/unstable
    commits) and signature version, and each item's v2fly AND sing
    semantic hashes and counts must still match current evidence.

    Legacy migration rule: exact-set items approved under
    semantic-signature/1 predate the sing_semantic_sha256 /
    v2fly_semantic_sha256 item fields. They are accepted only when the
    full batch binding above matches the current (/1) evidence exactly
    AND the current item is still exact-set with
    v2fly_semantic_sha256 == sing_semantic_sha256 == semantic_sha256 --
    i.e. the sing hash is proven by the bound evidence, not assumed.
    Any binding drift (including /2 evidence) refuses legacy items, so
    revalidation under /2 requires a new batch; history is never edited.
    """
    verify_evidence(evidence)
    errors = validate_registry(registry)
    if errors:
        raise ValueError("invalid approval registry: " + "; ".join(errors))
    by_key = {mapping_key(x): x for x in evidence["items"]}
    aliases = []
    verified_batches = set()
    for key, approved in sorted(active_approvals(registry).items()):
        if approved["batch_id"] not in verified_batches:
            _verify_batch_binding(approved, evidence)
            verified_batches.add(approved["batch_id"])
        current = by_key.get(key)
        if current is None:
            raise ValueError(f"approved mapping missing from current evidence (input drift): {key}")
        if not (current["stable_unstable_consistent"] and current["provenance_complete"]):
            raise ValueError(f"approved mapping evidence drifted (stable/unstable or provenance gate), "
                             f"approval invalidated pending re-review: {key}")
        if approved.get("approval_class") == "attribute-subset":
            if (current["review_class"] != "partial-overlap" or current["sing_only_count"] != 0
                    or current["sing_semantic_sha256"] != approved["semantic_sha256"]
                    or current["sing_semantic_sha256"] != approved.get("sing_semantic_sha256",
                                                                        approved["semantic_sha256"])
                    or current["v2fly_semantic_sha256"] != approved.get("v2fly_semantic_sha256")
                    or current["sing_rule_count"] != approved["rule_count"]
                    or current["v2fly_rule_count"] != approved.get("v2fly_rule_count")):
                raise ValueError(f"approved mapping evidence drifted, approval invalidated pending re-review: {key}")
        elif (current["review_class"] != "exact-set"
              or current["v2fly_semantic_sha256"] != approved.get("v2fly_semantic_sha256",
                                                                   approved["semantic_sha256"])
              or current["sing_semantic_sha256"] != approved.get("sing_semantic_sha256",
                                                                  approved["semantic_sha256"])
              or current["v2fly_rule_count"] != approved["rule_count"]
              or current["sing_rule_count"] != approved["rule_count"]):
            raise ValueError(f"approved mapping evidence drifted, approval invalidated pending re-review: {key}")
        alias = {
            "sing_source_label": approved["sing_source_label"],
            "v2fly_base_label": approved["v2fly_base_label"], "attribute": approved["attribute"],
            "mapping_type": approved["mapping_type"], "rule_count": approved["rule_count"],
            "semantic_sha256": approved["semantic_sha256"], "mapping_batch_id": approved["batch_id"],
            "mapping_decision": "approved", "license_status": "review",
            "public_export_allowed": False}
        if approved.get("approval_class") == "attribute-subset":
            alias.update({"approval_class": "attribute-subset",
                          "v2fly_rule_count": approved["v2fly_rule_count"],
                          "v2fly_semantic_sha256": approved["v2fly_semantic_sha256"],
                          "sing_only_count": 0})
        aliases.append(alias)
    return {"schema_version": "1.0.0", "policy_version": POLICY_VERSION,
            "signature_version": evidence_signature_version(evidence),
            "evidence_sha256": evidence["evidence_sha256"],
            "canonical_input_sha256": evidence["canonical_input_sha256"],
            "alias_count": len(aliases), "aliases": aliases,
            "license_status": "review", "public_export_allowed": False}

def classify_partial_disjoint(evidence: dict, records) -> dict:
    """Tier partial-overlap items and list disjoint items for review.

    Tiers (decision pack §1.2): attribute-subset machine-provable (the sing
    semantic set is a strict subset of the v2fly set; separate batch approval
    required, not executed here), small-diff (diff <= 1% of smaller set and
    <= 10 rules; per-item review), other (stay pending). Disjoint items get
    per-item reports; a conclusion of permanent separation is valid.
    """
    verify_evidence(evidence)
    tiers = {"attribute-subset": [], "small-diff": [], "other": []}
    disjoint = []
    for item in evidence["items"]:
        if item["review_class"] == "partial-overlap":
            diff = item["v2fly_only_count"] + item["sing_only_count"]
            smaller = min(item["v2fly_rule_count"], item["sing_rule_count"])
            # only sing-subset-of-v2fly is machine-provable for approval;
            # the reverse direction would drop sing-only rules if merged
            subset = item["sing_only_count"] == 0 and item["v2fly_only_count"] > 0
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
            vk, sk = semantic_sets_for(records, item, evidence_signature_version(evidence))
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

# --- R4: public summaries only; per-item detail stays in internal storage ---
PUBLIC_MAPPING_DIR_PARTS = ("reports", "mapping-approvals")
# Keys that only ever appear in per-item mapping detail. Their presence in a
# public summary file means detail leaked back into the public tree.
FORBIDDEN_PUBLIC_DETAIL_KEYS = frozenset({
    "aliases", "items", "sample_mapping_keys", "partial_tiers", "disjoint",
    "sing_source_label", "v2fly_base_label", "mapping_key",
    "sing_matcher_counts", "v2fly_matcher_counts", "semantic_sha256",
    "sing_semantic_sha256", "v2fly_semantic_sha256", "overlap_semantic_sha256",
    "matcher_value",
})
R4_DECISION_NOTE = (
    "R4 user decision A (2027-01-01): public repository keeps counts, batch "
    "ids, hashes and conclusion summaries only; per-item mapping detail is "
    "held in internal storage outside the public tree and identified here "
    "by SHA256. Detail published before this decision remains in Git "
    "history/forks/clones and cannot be erased by summarizing the current "
    "tree. public_export_allowed=false is a data field, not access control.")

def is_public_mapping_path(path) -> bool:
    parts = Path(path).parts
    return any(parts[i:i + 2] == PUBLIC_MAPPING_DIR_PARTS
               for i in range(len(parts) - 1))

def refuse_public_detail_path(path, what: str) -> None:
    """Detail output must never be written into the public summary tree (R4)."""
    if is_public_mapping_path(path):
        raise ValueError(
            f"refusing to write {what} detail to public path {path}: "
            "reports/mapping-approvals/ holds summaries only (R4 decision A); "
            "write detail to internal storage and run summarize-public")

def scan_public_mapping_detail(obj, where: str = "$") -> list:
    """Return errors for any per-item mapping detail found in a summary."""
    errors = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            # Container keys are detail only when they actually hold entries
            # (e.g. review_class_counts.disjoint is a count, not detail);
            # label/hash keys are per-item detail by themselves.
            container = key in ("aliases", "items", "sample_mapping_keys",
                                "partial_tiers", "disjoint")
            if key in FORBIDDEN_PUBLIC_DETAIL_KEYS and (
                    not container or (isinstance(value, (list, dict)) and value)):
                errors.append(f"{where}.{key}: per-item mapping detail field "
                              "forbidden in public summaries (R4)")
            errors.extend(scan_public_mapping_detail(value, f"{where}.{key}"))
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            errors.extend(scan_public_mapping_detail(value, f"{where}[{i}]"))
    elif isinstance(obj, str):
        # a serialized mapping key: ["<mapping_type>", "<sing label>", ...]
        try:
            parsed = json.loads(obj)
        except (ValueError, TypeError):
            parsed = None
        if (isinstance(parsed, list) and len(parsed) == 4 and parsed[0] in
                ("same-name-base-label", "attribute-variant-to-base-label")):
            errors.append(f"{where}: serialized per-item mapping key "
                          "forbidden in public summaries (R4)")
    return errors

def check_public_summaries(directory: Path) -> list:
    """Scan every JSON file under the public mapping-approvals tree."""
    errors = []
    files = sorted(Path(directory).rglob("*.json"))
    if not files:
        return [f"no JSON summaries found under {directory}"]
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: unreadable JSON: {exc}")
            continue
        errors.extend(f"{path.name}: {e}"
                      for e in scan_public_mapping_detail(data))
        if isinstance(data, dict) and data.get("public_export_allowed") is not False:
            errors.append(f"{path.name}: public_export_allowed must be false")
    return errors

def _internal_detail_ref(filename: str, raw: bytes) -> dict:
    return {"filename": filename, "sha256": hashlib.sha256(raw).hexdigest(),
            "byte_size": len(raw),
            "storage": "internal storage outside the public repository "
                       "(identified by sha256 only; no detail in public tree)"}

def summarize_alias(alias: dict, raw: bytes) -> dict:
    by_batch = defaultdict(list)
    for entry in alias.get("aliases", []):
        by_batch[entry["mapping_batch_id"]].append(entry)
    return {
        "schema_version": alias.get("schema_version", "1.0.0"),
        "summary_only": True, "r4_decision": R4_DECISION_NOTE,
        "policy_version": alias.get("policy_version"),
        "evidence_sha256": alias.get("evidence_sha256"),
        "canonical_input_sha256": alias.get("canonical_input_sha256"),
        "alias_count": alias.get("alias_count", len(alias.get("aliases", []))),
        "mapping_type_counts": dict(sorted(Counter(
            e["mapping_type"] for e in alias.get("aliases", [])).items())),
        "batches": [{
            "batch_id": bid, "alias_count": len(entries),
            "mapping_type_counts": dict(sorted(Counter(
                e["mapping_type"] for e in entries).items())),
            "aliases_sha256": sha256_text(canon(entries)),
            "mapping_decision": "approved", "license_status": "review",
            "public_export_allowed": False}
            for bid, entries in sorted(by_batch.items())],
        "conclusion": "approved mappings are an internal alias layer only; "
                      "sing license_status stays review and public export "
                      "stays closed",
        "license_status": alias.get("license_status", "review"),
        "public_export_allowed": False,
        "internal_detail_file": _internal_detail_ref("alias.json", raw)}

def summarize_registry(registry: dict, raw: bytes) -> dict:
    batches = []
    for batch in registry.get("batches", []):
        sampling = batch.get("sampling") or {}
        summary = {k: batch[k] for k in (
            "batch_id", "decision", "approval_class", "policy_version",
            "signature_version", "approved_by", "approved_at",
            "evidence_sha256", "canonical_input_sha256", "source_snapshots",
            "item_count", "items_sha256", "reason", "revokes_batch_id",
            "license_status_at_approval") if k in batch}
        if "approval_class" not in summary and batch.get("decision") == "approve":
            summary["approval_class"] = "exact-set"
        if sampling:
            summary["sampling"] = {k: sampling[k] for k in (
                "rate", "sample_count", "sample_keys_sha256", "audit_result",
                "audit_error_count", "audit_evidence_sha256",
                "audit_sample_keys_sha256") if k in sampling}
        summary["public_export_allowed"] = False
        batches.append(summary)
    return {
        "schema_version": registry.get("schema_version", "1.0.0"),
        "summary_only": True, "r4_decision": R4_DECISION_NOTE,
        "policy_version": registry.get("policy_version"),
        "batch_count": len(batches), "batches": batches,
        "active_approval_count": len(active_approvals(registry)),
        "conclusion": "append-only approval batches summarized by count and "
                      "items_sha256; the authoritative per-item registry is "
                      "the internal detail file (validate-registry runs "
                      "against it, not against this summary)",
        "public_export_allowed": False,
        "internal_detail_file": _internal_detail_ref("registry.json", raw)}

def summarize_evidence_summary(evidence_summary: dict, raw: bytes) -> dict:
    # Already counts/hashes/audit conclusions only; keep verbatim and add
    # the R4 traceability fields. Scanner still rejects it if detail appears.
    summary = dict(evidence_summary)
    summary["summary_only"] = True
    summary["r4_decision"] = R4_DECISION_NOTE
    summary["public_export_allowed"] = False
    summary["internal_detail_file"] = _internal_detail_ref(
        "evidence-summary.json", raw)
    return summary

def summarize_partial_disjoint(report: dict, raw: bytes) -> dict:
    tiers = {}
    for tier, entries in (report.get("partial_tiers") or {}).items():
        tiers[tier] = {
            "count": len(entries),
            "decision_counts": dict(sorted(Counter(
                e.get("decision", "pending") for e in entries).items()))}
    disjoint = report.get("disjoint") or []
    return {
        "schema_version": report.get("schema_version", "1.0.0"),
        "summary_only": True, "r4_decision": R4_DECISION_NOTE,
        "evidence_sha256": report.get("evidence_sha256"),
        "partial_tier_counts": report.get("partial_tier_counts"),
        "partial_tier_summaries": tiers,
        "disjoint_count": report.get("disjoint_count", len(disjoint)),
        "disjoint_decision_counts": dict(sorted(Counter(
            e.get("decision", "pending") for e in disjoint).items())),
        "attribute_subset_approval": report.get("attribute_subset_approval"),
        "conclusion": "partial small-diff/other and disjoint items stay "
                      "pending per-item review; no new approvals in this "
                      "summary",
        "public_export_allowed": False,
        "internal_detail_file": _internal_detail_ref(
            "partial-disjoint-report.json", raw)}

SUMMARY_BUILDERS = {
    "alias.json": summarize_alias,
    "registry.json": summarize_registry,
    "evidence-summary.json": summarize_evidence_summary,
    "partial-disjoint-report.json": summarize_partial_disjoint,
}

def build_public_summaries(internal_dir: Path) -> dict:
    """filename -> summary dict, built from internal detail files."""
    summaries = {}
    for filename, builder in SUMMARY_BUILDERS.items():
        raw = (Path(internal_dir) / filename).read_bytes()
        summaries[filename] = builder(json.loads(raw.decode("utf-8")), raw)
    for filename, summary in summaries.items():
        errors = scan_public_mapping_detail(summary)
        if errors:
            raise ValueError(f"generated summary {filename} still contains "
                             "detail: " + "; ".join(errors))
    return summaries

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("evidence"); e.add_argument("--canonical", type=Path, required=True); e.add_argument("--output", type=Path, required=True)
    e.add_argument("--signature-version", default=SIGNATURE_VERSION, choices=KNOWN_SIGNATURE_VERSIONS,
                   help="default semantic-signature/2; /1 only to reproduce legacy bound evidence")
    s = sub.add_parser("sample"); s.add_argument("--evidence", type=Path, required=True); s.add_argument("--output", type=Path, required=True)
    s.add_argument("--rate", type=float, default=0.05)
    au = sub.add_parser("audit-sample"); au.add_argument("--evidence", type=Path, required=True)
    au.add_argument("--sample", type=Path, required=True); au.add_argument("--v2fly-canonical", type=Path, required=True)
    au.add_argument("--sing-canonical", type=Path, required=True); au.add_argument("--output", type=Path, required=True)
    ap = sub.add_parser("approve"); ap.add_argument("--evidence", type=Path, required=True)
    ap.add_argument("--sample", type=Path, required=True); ap.add_argument("--audit", type=Path, required=True)
    ap.add_argument("--registry", type=Path, required=True); ap.add_argument("--batch-id", required=True)
    ap.add_argument("--approved-by", required=True); ap.add_argument("--approved-at", required=True)
    aus = sub.add_parser("audit-attribute-subset"); aus.add_argument("--evidence", type=Path, required=True)
    aus.add_argument("--v2fly-canonical", type=Path, required=True)
    aus.add_argument("--sing-canonical", type=Path, required=True); aus.add_argument("--output", type=Path, required=True)
    aps = sub.add_parser("approve-attribute-subset"); aps.add_argument("--evidence", type=Path, required=True)
    aps.add_argument("--audit", type=Path, required=True)
    aps.add_argument("--registry", type=Path, required=True); aps.add_argument("--batch-id", required=True)
    aps.add_argument("--approved-by", required=True); aps.add_argument("--approved-at", required=True)
    v = sub.add_parser("validate-registry"); v.add_argument("--registry", type=Path, required=True)
    rp = sub.add_parser("report-partial-disjoint"); rp.add_argument("--evidence", type=Path, required=True)
    rp.add_argument("--canonical", type=Path, required=True); rp.add_argument("--output", type=Path, required=True)
    al = sub.add_parser("alias"); al.add_argument("--evidence", type=Path, required=True)
    al.add_argument("--registry", type=Path, required=True); al.add_argument("--output", type=Path, required=True)
    sp = sub.add_parser("summarize-public",
                        help="R4: build public count/hash summaries from internal detail files")
    sp.add_argument("--internal-dir", type=Path, required=True)
    sp.add_argument("--output-dir", type=Path, required=True)
    cp = sub.add_parser("check-public-summaries",
                        help="R4 gate: reject per-item detail in public summaries")
    cp.add_argument("--dir", type=Path, default=Path("reports/mapping-approvals"))
    a = p.parse_args()
    try:
        # R4: every detail-producing command refuses the public summary tree.
        if getattr(a, "output", None) is not None:
            refuse_public_detail_path(a.output, a.command)
        if a.command in ("approve", "approve-attribute-subset"):
            refuse_public_detail_path(a.registry, "registry")
        if a.command == "evidence":
            evidence = build_evidence(a.canonical, a.signature_version)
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
        elif a.command == "audit-attribute-subset":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            v2_records, _ = load_canonical(a.v2fly_canonical)
            sing_records, _ = load_canonical(a.sing_canonical)
            result = audit_attribute_subset(evidence, eligible_attribute_subset(evidence),
                                            v2_records, sing_records)
            a.output.parent.mkdir(parents=True, exist_ok=True)
            a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["result"] == "pass" else 3
        elif a.command == "approve-attribute-subset":
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            audit = json.loads(a.audit.read_text(encoding="utf-8"))
            batch = build_attribute_subset_batch(evidence, audit, a.batch_id, a.approved_by, a.approved_at)
            if a.registry.exists():
                registry = json.loads(a.registry.read_text(encoding="utf-8"))
            else:
                registry = {"schema_version": "1.0.0", "policy_version": POLICY_VERSION,
                            "batches": [], "public_export_allowed": False}
            registry["batches"].append(batch)  # append-only: history never rewritten
            errors = validate_registry(registry)
            if errors:
                raise ValueError("registry validation failed: " + "; ".join(errors))
            a.registry.parent.mkdir(parents=True, exist_ok=True)
            a.registry.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"batch_id": batch["batch_id"], "approved": batch["item_count"],
                              "active_approvals": len(active_approvals(registry))}, ensure_ascii=False))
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
        elif a.command == "summarize-public":
            summaries = build_public_summaries(a.internal_dir)
            a.output_dir.mkdir(parents=True, exist_ok=True)
            for filename, summary in summaries.items():
                (a.output_dir / filename).write_text(
                    json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
            errors = check_public_summaries(a.output_dir)
            if errors:
                raise ValueError("public summary gate failed: " + "; ".join(errors))
            print(json.dumps({"summaries": sorted(summaries),
                              "alias_count": summaries["alias.json"]["alias_count"],
                              "active_approval_count":
                                  summaries["registry.json"]["active_approval_count"]},
                             ensure_ascii=False))
        elif a.command == "check-public-summaries":
            errors = check_public_summaries(a.dir)
            print(json.dumps({"valid": not errors, "errors": errors},
                             ensure_ascii=False))
            return 0 if not errors else 3
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
