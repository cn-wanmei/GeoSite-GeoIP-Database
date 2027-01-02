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
Matcher classes (2027-01-01, pending-548 classification): P1
matcher-equal-residual (matcher-only sets exactly equal, /2 difference
only v2fly residual attribute superset) is approved for this batch under
100% machine verification plus a stratified sample of at least 46
(small-diff all, special attributes covered); P3-small
matcher-subset-small (normalized sing matcher strict subset, <=20 and
<=5% v2fly-only) mechanism is implemented with 100% audit but deferred,
not approved in this batch; P2/P4 are never eligible. Eligibility must
match classification.json item for item or the whole batch pauses.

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
import argparse, hashlib, json, math, re, sys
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

# --- matcher-equal-residual (P1) / matcher-subset-small (P3-small) ---
# User-approved 2027-01-01 per pending-548 classification review, with the
# tightened gate adopted after independent review: this batch approves P1
# only (P3-small mechanism implemented but not approved in this batch).
# P1 (matcher-equal-residual): matcher-only sets (matcher_type/value,
# logical_context, invert; ALL attributes ignored, NO leading-dot
# normalization) are exactly equal, and on every shared matcher the sing
# residual effective attributes are equal to or a strict subset of the
# v2fly residual (never sing-superset, never incomparable), so the
# semantic-signature/2 difference is only v2fly residual attribute
# superset. Approval requires 100% machine verification of every eligible
# item (residual direction, stable/unstable consistency, source snapshot
# hashes/pins) plus a stratified sample audit of at least 46 items
# covering every small-diff item and every special attribute
# (ads/telemetry/cn/!cn); any inconsistency pauses the whole batch.
# P3-small (matcher-subset-small): under domain_suffix leading-dot
# normalization the sing matcher set is a strict subset of the v2fly set
# with 1..20 v2fly-only matchers and <=5% of v2fly_rule_count, same
# residual-direction rule; 100% audit. Approving it widens the sing label
# semantics to the v2fly superset (user-accepted in principle, deferred).
# P2 (leading-dot variants) and P4 (bidirectional differences) are never
# eligible under either class. Eligibility is recomputed from canonical
# records and must match classification.json's P1 / P3-small set item for
# item, or approval is refused (fail-closed). Approval never changes
# license_status (review) or public_export_allowed (false).
MATCHER_EQUAL_RESIDUAL = "matcher-equal-residual"
MATCHER_SUBSET_SMALL = "matcher-subset-small"
LEADING_DOT_SINGLE_LABEL = "leading-dot-single-label"
MATCHER_APPROVAL_CLASSES = (MATCHER_EQUAL_RESIDUAL, MATCHER_SUBSET_SMALL,
                            LEADING_DOT_SINGLE_LABEL)
_CLASSIFICATION_OF = {MATCHER_EQUAL_RESIDUAL: "P1", MATCHER_SUBSET_SMALL: "P3",
                      LEADING_DOT_SINGLE_LABEL: "P2"}
# canonical-leading-dot/1 (2027-01-02): canonical records always retain the
# original matcher_value (sing ".tld" is never rewritten to "tld" in
# canonical data); leading-dot normalization is a comparison proof only.
# P2 approvable tier: normalized matcher sets equal, 1..8 leading-dot
# domain_suffix rules, every leading-dot root is a single label, and the
# leading-dot rules are a minority (<50%) of the label -- the only host-set
# delta versus the v2fly side is the enumerated bare single-label root(s)
# (recorded by count/hash in the proof; root already covered by another
# sing matcher counts as covered, not delta). All-leading-dot TLD-set
# labels (dot rules == whole label) are NOT approvable under this class.
# P3-small is tightened the same day: besides <=20 / <=5%, every
# v2fly-only normalized matcher must already be host-covered by the sing
# set (overlap proof), so approval adds no new host except possibly the
# same enumerated bare single-label root(s). Expanding small items and
# large items stay pending.
V2_ID = "geosite.v2fly.domain-list-community"
P3_SMALL_MAX_V2FLY_ONLY = 20
P2_MAX_LEADING_DOT = 8
P1_SAMPLE_MINIMUM = 46
P2_SAMPLE_MINIMUM = 12
_SAMPLE_MINIMUM = {MATCHER_EQUAL_RESIDUAL: P1_SAMPLE_MINIMUM,
                   LEADING_DOT_SINGLE_LABEL: P2_SAMPLE_MINIMUM}
SPECIAL_ATTRIBUTES = ("ads", "telemetry", "cn", "!cn")
_EXPANSION_FIELDS = ("leading_dot_count", "leading_dot_single_label_count",
                     "leading_dot_roots_sha256", "bare_root_delta_count",
                     "bare_root_covered_count", "covered_v2fly_only_count",
                     "uncovered_v2fly_only_count")
_PROOF_FIELDS = ("classification", "leading_dot_normalized",
                 "v2fly_matcher_count", "sing_matcher_count",
                 "v2fly_matcher_sha256", "sing_matcher_sha256",
                 "matcher_v2fly_only_count", "matcher_sing_only_count",
                 "residual_equal_count", "residual_v2fly_superset_count",
                 "residual_other_count", "source_snapshot_count",
                 "source_snapshot_sha256")
# P1 batches approved 2027-01-01 bind proof_sha256 over _PROOF_FIELDS only;
# the two 2027-01-02 classes additionally bind the expansion proof fields.
_PROOF_FIELDS_BY_CLASS = {
    MATCHER_EQUAL_RESIDUAL: _PROOF_FIELDS,
    MATCHER_SUBSET_SMALL: _PROOF_FIELDS + _EXPANSION_FIELDS,
    LEADING_DOT_SINGLE_LABEL: _PROOF_FIELDS + _EXPANSION_FIELDS}

def matcher_key(record: dict, normalize_leading_dot: bool = False) -> str:
    """Matcher-only identity: type/value/logical_context/invert, no attributes.

    normalize_leading_dot strips exactly one leading dot from a
    domain_suffix value (P3-small口径 only; P1 never normalizes, because
    sing ".cn" means subdomains only while "cn" means itself+subdomains).
    """
    value = record.get("matcher_value")
    if (normalize_leading_dot and record.get("matcher_type") == "domain_suffix"
            and isinstance(value, str) and value.startswith(".")):
        value = value[1:]
    return canon({"matcher_type": record.get("matcher_type"), "matcher_value": value,
                  "logical_context": record.get("logical_context", []),
                  "invert": record.get("invert", False)})

def effective_residual_attributes(record: dict, mapping_attribute: str | None) -> frozenset:
    """Effective attributes minus the mapping attribute (semantic()/2 layers).

    effective = rule_attributes union {label_attribute}; for a variant
    mapping the mapped attribute itself is folded away, leaving the
    residual that distinguishes the two sides under /2.
    """
    effective = set(record.get("rule_attributes") or [])
    if record.get("label_attribute"):
        effective.add(record["label_attribute"])
    if mapping_attribute is not None:
        effective.discard(mapping_attribute)
    return frozenset(effective)

def _index_family(records, family: str) -> dict:
    by_label = defaultdict(list)
    for r in records:
        if r.get("source_family") != family:
            raise ValueError(f"expected only {family} records, got {r.get('source_family')!r}")
        by_label[r["target_label"]].append(r)
    return by_label

def _index_records(records):
    v2_by_label, sing_by_label = defaultdict(list), defaultdict(list)
    for r in records:
        if r.get("source_family") == V2:
            v2_by_label[r["target_label"]].append(r)
        elif r.get("source_family") == SING:
            sing_by_label[r["target_label"]].append(r)
        else:
            raise ValueError(f"unexpected source family: {r.get('source_family')!r}")
    return v2_by_label, sing_by_label

def _select_records(item: dict, v2_by_label: dict, sing_by_label: dict):
    variant = item["mapping_type"] == "attribute-variant-to-base-label"
    v2_records = [r for r in v2_by_label.get(item["v2fly_base_label"], [])
                  if not variant or item["attribute"] in (r.get("rule_attributes") or [])]
    return v2_records, list(sing_by_label.get(item["sing_source_label"], []))

def _source_snapshot_digest(records):
    """(count, sha256) over unique source snapshot identities, or (0, None).

    Binds source_id/repository/commit/path plus git_blob_sha and
    content_sha256 (来源哈希) and license fields. Incomplete snapshot
    fields or conflicting hashes for one (source_id, source_path) yield
    (0, None), which makes the item ineligible / fails audit.
    """
    entries, seen = {}, {}
    for r in records:
        if not r.get("source_snapshots") or not r.get("provenance"):
            return 0, None
        for snap in r["source_snapshots"]:
            fields = [snap.get(k) for k in ("source_id", "upstream_repository",
                      "upstream_commit", "source_path", "git_blob_sha",
                      "content_sha256", "license", "license_status")]
            if not all(isinstance(x, str) and x for x in fields):
                return 0, None
            identity = (fields[0], fields[3])
            if identity in seen and seen[identity] != fields:
                return 0, None
            seen[identity] = fields
            entries[canon(fields)] = fields
    if not entries:
        return 0, None
    return len(entries), sha256_text(canon([entries[k] for k in sorted(entries)]))

def _snapshot_pins_ok(evidence: dict, v2_records, sing_records) -> bool:
    """Selected records must sit on the evidence-pinned snapshots.

    Every snapshot commit must equal the evidence pin for its source_id;
    sing records must each carry stable+unstable with license_status
    review; v2fly records must carry the v2fly source snapshot.
    """
    pins = {s["source_id"]: s["upstream_commit"]
            for s in evidence.get("source_snapshots", [])}
    if not {STABLE_ID, UNSTABLE_ID, V2_ID}.issubset(pins):
        return False
    for r in v2_records:
        snaps = r.get("source_snapshots") or []
        if V2_ID not in {s.get("source_id") for s in snaps}:
            return False
        if any(pins.get(s.get("source_id")) != s.get("upstream_commit") for s in snaps):
            return False
    for r in sing_records:
        snaps = r.get("source_snapshots") or []
        if not {STABLE_ID, UNSTABLE_ID}.issubset({s.get("source_id") for s in snaps}):
            return False
        if any(pins.get(s.get("source_id")) != s.get("upstream_commit")
               or s.get("license_status") != "review" for s in snaps):
            return False
    return True

def _host_matches(host: str, matcher_type, value) -> bool:
    """Host-set membership for one matcher (conservative, documented
    semantics: domain exact; domain_suffix ".x" subdomains only, "x"
    itself+subdomains; domain_keyword substring; domain_regex search)."""
    if not isinstance(value, str):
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

def _matcher_host_covered(matcher_type, value, sing_matchers) -> bool:
    """True only if the v2fly matcher's whole host set is provably inside
    the sing host set (suffix/domain/keyword containment; regex only when
    identical). Anything unprovable counts as uncovered (fail-closed)."""
    if (matcher_type, value) in sing_matchers:
        return True
    if matcher_type == "domain" and isinstance(value, str):
        parts = value.split(".")
        parents = [".".join(parts[i:]) for i in range(len(parts))]
        if ("domain", value) in sing_matchers:
            return True
        if any(("domain_suffix", parent) in sing_matchers
               for parent in parents):
            return True
        if any(("domain_suffix", "." + parent) in sing_matchers
               for parent in parents[1:]):
            return True
        return any(_host_matches(value, t, v) for t, v in sing_matchers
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
        # root itself covered exactly + subdomains covered by ".root"
        if (("domain_suffix", "." + root) in sing_matchers
                and (("domain", root) in sing_matchers
                     or ("domain_suffix", root) in sing_matchers
                     or any(_host_matches(root, t, v)
                            for t, v in sing_matchers
                            if t in ("domain_keyword", "domain_regex")))):
            return True
        return False
    if matcher_type == "domain_keyword" and isinstance(value, str):
        return any(t == "domain_keyword" and isinstance(v, str) and v in value
                   for t, v in sing_matchers)
    return False

def _expansion_proof(v2_records, sing_records) -> dict:
    """Overlap/expansion proof: leading-dot roots and v2fly-only coverage.

    Computed on normalized matcher identity; original matcher values are
    retained everywhere else (canonical-leading-dot/1)."""
    sing_matchers = {(r.get("matcher_type"), r.get("matcher_value"))
                     for r in sing_records}
    v2_matchers = {(r.get("matcher_type"), r.get("matcher_value"))
                   for r in v2_records}
    def normalized(matchers):
        return {(t, v[1:] if t == "domain_suffix" and isinstance(v, str)
                 and v.startswith(".") else v) for t, v in matchers}
    roots = sorted({v[1:] for t, v in sing_matchers
                    if t == "domain_suffix" and isinstance(v, str)
                    and v.startswith(".")})
    covered_roots = [r for r in roots
                     if ("domain", r) in sing_matchers
                     or ("domain_suffix", r) in sing_matchers
                     or any(_host_matches(r, t, v) for t, v in sing_matchers
                            if t in ("domain_keyword", "domain_regex"))]
    v2_only = normalized(v2_matchers) - normalized(sing_matchers)
    # original v2fly matcher for each normalized v2fly-only identity
    originals = {}
    for t, v in v2_matchers:
        key = (t, v[1:] if t == "domain_suffix" and isinstance(v, str)
               and v.startswith(".") else v)
        if key in v2_only:
            originals[key] = (t, v)
    uncovered = [m for m in originals.values()
                 if not _matcher_host_covered(m[0], m[1], sing_matchers)]
    return {
        "leading_dot_count": len(roots),
        "leading_dot_single_label_count": sum(1 for r in roots if "." not in r),
        "leading_dot_roots_sha256": sha256_text(canon(roots)),
        "bare_root_delta_count": len(roots) - len(covered_roots),
        "bare_root_covered_count": len(covered_roots),
        "covered_v2fly_only_count": len(v2_only) - len(uncovered),
        "uncovered_v2fly_only_count": len(uncovered)}

def matcher_proof(item: dict, v2_records, sing_records, approval_class: str) -> dict:
    """Recompute the matcher/residual proof for one mapping from records.

    Residual direction per shared matcher compares the union of residual
    effective attributes over that matcher's records on each side:
    equal, v2fly_residual_superset (sing strict subset), or other
    (sing superset / incomparable -- always disqualifying).
    """
    if approval_class not in MATCHER_APPROVAL_CLASSES:
        raise ValueError(f"unknown matcher approval_class: {approval_class!r}")
    normalize = approval_class != MATCHER_EQUAL_RESIDUAL
    mapping_attribute = (item["attribute"]
                         if item["mapping_type"] == "attribute-variant-to-base-label"
                         else None)
    def by_matcher(records):
        grouped = defaultdict(set)
        for r in records:
            grouped[matcher_key(r, normalize)] |= set(
                effective_residual_attributes(r, mapping_attribute))
        return grouped
    v2_matchers, sing_matchers = by_matcher(v2_records), by_matcher(sing_records)
    residual = Counter()
    for key in set(v2_matchers) & set(sing_matchers):
        if sing_matchers[key] == v2_matchers[key]:
            residual["equal"] += 1
        elif sing_matchers[key] < v2_matchers[key]:
            residual["v2fly_residual_superset"] += 1
        else:
            residual["other"] += 1
    expansion = _expansion_proof(v2_records, sing_records)
    snap_count, snap_sha = _source_snapshot_digest(list(v2_records) + list(sing_records))
    proof = {
        "classification": _CLASSIFICATION_OF[approval_class],
        "leading_dot_normalized": normalize,
        "v2fly_matcher_count": len(v2_matchers),
        "sing_matcher_count": len(sing_matchers),
        "v2fly_matcher_sha256": digest_set(v2_matchers),
        "sing_matcher_sha256": digest_set(sing_matchers),
        "matcher_v2fly_only_count": len(set(v2_matchers) - set(sing_matchers)),
        "matcher_sing_only_count": len(set(sing_matchers) - set(v2_matchers)),
        "residual_equal_count": residual["equal"],
        "residual_v2fly_superset_count": residual["v2fly_residual_superset"],
        "residual_other_count": residual["other"],
        "source_snapshot_count": snap_count,
        "source_snapshot_sha256": snap_sha, **expansion}
    proof["proof_sha256"] = sha256_text(canon(
        {f: proof[f] for f in _PROOF_FIELDS_BY_CLASS[approval_class]}))
    return proof

def _proof_ok(item: dict, proof: dict, approval_class: str) -> bool:
    if proof["residual_other_count"] != 0 or proof["source_snapshot_sha256"] is None:
        return False
    if approval_class == MATCHER_EQUAL_RESIDUAL:
        return (proof["v2fly_matcher_count"] == proof["sing_matcher_count"] > 0
                and proof["matcher_v2fly_only_count"] == 0
                and proof["matcher_sing_only_count"] == 0
                and proof["v2fly_matcher_sha256"] == proof["sing_matcher_sha256"])
    if approval_class == LEADING_DOT_SINGLE_LABEL:
        return (proof["v2fly_matcher_count"] == proof["sing_matcher_count"] > 0
                and proof["matcher_v2fly_only_count"] == 0
                and proof["matcher_sing_only_count"] == 0
                and proof["v2fly_matcher_sha256"] == proof["sing_matcher_sha256"]
                and 1 <= proof["leading_dot_count"] <= P2_MAX_LEADING_DOT
                and proof["leading_dot_single_label_count"]
                    == proof["leading_dot_count"]
                and proof["leading_dot_count"] * 2 < proof["sing_matcher_count"]
                and proof["uncovered_v2fly_only_count"] == 0
                and proof["bare_root_delta_count"]
                    + proof["bare_root_covered_count"]
                    == proof["leading_dot_count"])
    only = proof["matcher_v2fly_only_count"]
    return (0 < proof["sing_matcher_count"] < proof["v2fly_matcher_count"]
            and proof["matcher_sing_only_count"] == 0
            and 1 <= only <= P3_SMALL_MAX_V2FLY_ONLY
            and only * 20 <= item["v2fly_rule_count"]  # only <= 5% of v2fly
            and proof["uncovered_v2fly_only_count"] == 0
            and proof["leading_dot_single_label_count"]
                == proof["leading_dot_count"])

def _matcher_eligible(evidence: dict, records, approval_class: str) -> list:
    """Recompute eligibility from canonical records (no classification input).

    Scope is the pending pool: exact-set and attribute-subset items are
    already covered by earlier classes and are never re-approved here.
    """
    v2_by_label, sing_by_label = _index_records(records)
    subset_keys = {mapping_key(x) for x in eligible_attribute_subset(evidence)}
    eligible = []
    for item in evidence["items"]:
        if item["review_class"] not in ("partial-overlap", "disjoint"):
            continue
        if mapping_key(item) in subset_keys:
            continue
        if not (item["stable_unstable_consistent"] and item["provenance_complete"]):
            continue
        if item["v2fly_rule_count"] <= 0 or item["sing_rule_count"] <= 0:
            continue
        if item["v2fly_semantic_sha256"] == item["sing_semantic_sha256"]:
            continue
        v2_records, sing_records = _select_records(item, v2_by_label, sing_by_label)
        if not v2_records or not sing_records:
            continue
        if not _snapshot_pins_ok(evidence, v2_records, sing_records):
            continue
        proof = matcher_proof(item, v2_records, sing_records, approval_class)
        if _proof_ok(item, proof, approval_class):
            eligible.append({**item, "classification": proof["classification"],
                             "proof": proof})
    return sorted(eligible, key=mapping_key)

def classification_sha256(classification: dict) -> str:
    return sha256_text(canon(classification))

def _classification_expected(classification: dict, approval_class: str) -> dict:
    """mapping_key -> classification item for P1 / P3-small (fail-closed)."""
    if not isinstance(classification, dict) or not isinstance(classification.get("items"), list):
        raise ValueError("classification must be an object with an items array")
    if classification.get("public_export_allowed") is not False:
        raise ValueError("classification public_export_allowed must be false")
    if classification.get("license_status") != "review":
        raise ValueError("classification license_status must be review")
    expected, seen = {}, set()
    for entry in classification["items"]:
        try:
            key = mapping_key(entry)
        except (KeyError, TypeError) as exc:
            raise ValueError(f"classification item missing mapping key fields: {entry!r}") from exc
        if key in seen:
            raise ValueError(f"duplicate classification mapping key: {key}")
        seen.add(key)
        if entry.get("classification") != _CLASSIFICATION_OF[approval_class]:
            continue
        if approval_class == MATCHER_SUBSET_SMALL:
            only = entry.get("norm_v2fly_only")
            if not (isinstance(only, int) and 1 <= only <= P3_SMALL_MAX_V2FLY_ONLY
                    and isinstance(entry.get("v2fly_rule_count"), int)
                    and only * 20 <= entry["v2fly_rule_count"]
                    and entry.get("uncovered_v2fly_only_count") == 0):
                continue
        if approval_class == LEADING_DOT_SINGLE_LABEL:
            dots = entry.get("leading_dot_sing_rules")
            if not (isinstance(dots, int) and 1 <= dots <= P2_MAX_LEADING_DOT
                    and isinstance(entry.get("sing_rule_count"), int)
                    and dots * 2 < entry["sing_rule_count"]
                    and entry.get("uncovered_v2fly_only_count") == 0):
                continue
        if entry.get("decision") != "pending":
            raise ValueError(f"classification item is not pending: {key}")
        if entry.get("license_status", "review") != "review" \
                or entry.get("public_export_allowed", False) is not False:
            raise ValueError(f"classification item license/export gate violated: {key}")
        expected[key] = entry
    return expected

def _eligible_matcher(evidence: dict, records, classification: dict,
                      approval_class: str) -> list:
    """Eligible items, only if recomputation == classification set exactly."""
    verify_evidence(evidence)
    _require_current_signature(evidence)
    if classification.get("evidence_sha256") != evidence["evidence_sha256"]:
        raise ValueError(
            f"classification is not bound to this evidence: classification "
            f"evidence_sha256={classification.get('evidence_sha256')!r}, "
            f"evidence={evidence['evidence_sha256']!r}; approval refused")
    expected = _classification_expected(classification, approval_class)
    eligible = _matcher_eligible(evidence, records, approval_class)
    recomputed = {mapping_key(x): x for x in eligible}
    if set(recomputed) != set(expected):
        raise ValueError(
            f"{approval_class} eligibility recomputed from canonical records "
            f"({len(recomputed)} items) does not match classification "
            f"{_CLASSIFICATION_OF[approval_class]} set ({len(expected)} items); "
            f"missing={sorted(set(expected) - set(recomputed))[:5]} "
            f"extra={sorted(set(recomputed) - set(expected))[:5]}; "
            "whole batch paused (fail-closed)")
    for key, item in recomputed.items():
        entry, proof = expected[key], item["proof"]
        for field in ("v2fly_rule_count", "sing_rule_count", "exact_overlap_count",
                      "v2fly_only_count", "sing_only_count"):
            if entry.get(field) != item[field]:
                raise ValueError(f"classification {field} mismatch for {key}: "
                                 f"classification={entry.get(field)!r} evidence={item[field]!r}; "
                                 "whole batch paused (fail-closed)")
        residual_dirs = {k: v for k, v in
                         (("equal", proof["residual_equal_count"]),
                          ("v2fly_residual_superset", proof["residual_v2fly_superset_count"]))
                         if v}
        if entry.get("residual_dirs") != residual_dirs:
            raise ValueError(f"classification residual_dirs mismatch for {key}: "
                             f"classification={entry.get('residual_dirs')!r} "
                             f"recomputed={residual_dirs!r}; whole batch paused (fail-closed)")
        if entry.get("norm_v2fly_only") != proof["matcher_v2fly_only_count"] \
                or entry.get("norm_sing_only") != proof["matcher_sing_only_count"]:
            raise ValueError(f"classification norm matcher counts mismatch for {key}; "
                             "whole batch paused (fail-closed)")
    return eligible

def eligible_matcher_equal_residual(evidence: dict, records, classification: dict) -> list:
    """P1 items with proof; raises unless recomputation == classification P1."""
    return _eligible_matcher(evidence, records, classification, MATCHER_EQUAL_RESIDUAL)

def eligible_matcher_subset_small(evidence: dict, records, classification: dict) -> list:
    """P3-small items with proof; raises unless recomputation == classification."""
    return _eligible_matcher(evidence, records, classification, MATCHER_SUBSET_SMALL)

def eligible_leading_dot_single_label(evidence: dict, records,
                                      classification: dict) -> list:
    """P2 approvable-tier items; raises unless recomputation == classification."""
    return _eligible_matcher(evidence, records, classification,
                             LEADING_DOT_SINGLE_LABEL)

def stratified_matcher_sample(items: list, classification: dict, seed: str,
                              minimum: int = P1_SAMPLE_MINIMUM,
                              rate: float = 0.05) -> list:
    """Deterministic stratified P1 sample: >=46, small-diff all, attrs covered.

    Strata are (classification tier, attribute); every small-diff item and
    the top-ranked item of each attribute value present are mandatory,
    the rest is proportional allocation with hash ranking by seed.
    """
    if not items:
        return []
    tiers = {}
    for entry in classification.get("items", []):
        try:
            tiers[mapping_key(entry)] = entry.get("tier")
        except (KeyError, TypeError):
            continue
    target = min(len(items), max(minimum, math.ceil(rate * len(items))))
    ranked = sorted(items, key=lambda x: sha256_text(seed + "\0" + mapping_key(x)))
    chosen, chosen_keys = [], set()
    def take(item):
        if mapping_key(item) not in chosen_keys:
            chosen.append(item)
            chosen_keys.add(mapping_key(item))
    for item in ranked:
        if tiers.get(mapping_key(item)) == "small-diff":
            take(item)
    for attribute in sorted({x.get("attribute") for x in items},
                            key=lambda a: (a is None, a)):
        take(next(x for x in ranked if x.get("attribute") == attribute))
    strata = defaultdict(list)
    for item in ranked:
        if mapping_key(item) not in chosen_keys:
            strata[(tiers.get(mapping_key(item)), item.get("attribute"))].append(item)
    remaining = target - len(chosen)
    if remaining > 0 and strata:
        total = sum(len(v) for v in strata.values())
        quotas = {name: remaining * len(v) // total for name, v in strata.items()}
        assigned = sum(quotas.values())
        def fraction(name):
            return remaining * len(strata[name]) / total - quotas[name]
        for name in sorted(strata, key=lambda n: (-fraction(n), str(n))):
            if assigned >= remaining:
                break
            quotas[name] += 1
            assigned += 1
        for name in sorted(strata, key=str):
            for item in strata[name][:quotas[name]]:
                take(item)
    for item in ranked:  # rounding shortfall, deterministic fill
        if len(chosen) >= target:
            break
        take(item)
    return sorted(chosen, key=mapping_key)

def _verify_matcher_sample(items: list, sample: list, classification: dict,
                           approval_class: str = MATCHER_EQUAL_RESIDUAL) -> None:
    """Sample gate: subset, class minimum (or all), small-diff + special attrs."""
    item_keys = {mapping_key(x) for x in items}
    sample_keys = [mapping_key(x) for x in sample]
    if not sample or len(set(sample_keys)) != len(sample_keys) \
            or not set(sample_keys) <= item_keys:
        raise ValueError("audit sample is not a duplicate-free subset of the "
                         "eligible items; whole batch paused (fail-closed)")
    minimum = min(_SAMPLE_MINIMUM[approval_class], len(items))
    if len(sample) < minimum:
        raise ValueError(f"stratified sample must contain at least {minimum} "
                         f"items, got {len(sample)}; whole batch paused (fail-closed)")
    tiers = {}
    for entry in classification.get("items", []):
        try:
            tiers[mapping_key(entry)] = entry.get("tier")
        except (KeyError, TypeError):
            continue
    missing_small = [mapping_key(x) for x in items
                     if tiers.get(mapping_key(x)) == "small-diff"
                     and mapping_key(x) not in set(sample_keys)]
    if missing_small:
        raise ValueError(f"P1 sample must include every small-diff item; "
                         f"missing={missing_small}; whole batch paused (fail-closed)")
    present_special = {x.get("attribute") for x in items} & set(SPECIAL_ATTRIBUTES)
    sampled_special = {x.get("attribute") for x in sample} & set(SPECIAL_ATTRIBUTES)
    if present_special != sampled_special:
        raise ValueError(f"P1 sample must cover special attributes "
                         f"{sorted(present_special)}; sampled={sorted(sampled_special)}; "
                         "whole batch paused (fail-closed)")

def _semantic_sets_indexed(item: dict, v2_by_label: dict, sing_by_label: dict):
    variant = item["mapping_type"] == "attribute-variant-to-base-label"
    v2_records, sing_records = _select_records(item, v2_by_label, sing_by_label)
    vk = {semantic(r, not variant, SIGNATURE_VERSION,
                   item["attribute"] if variant else None) for r in v2_records}
    sk = {semantic(r, not variant, SIGNATURE_VERSION,
                   item["attribute"] if variant else None) for r in sing_records}
    return vk, sk

def _audit_matcher(evidence: dict, items: list, sample: list, v2fly_records,
                   sing_records, classification: dict, approval_class: str) -> dict:
    """100% machine verification from independent inputs + sample binding.

    Every eligible item is recomputed from the independent v2fly/sing
    record lists: matcher/residual proof (incl. residual direction and
    source snapshot hash digest), semantic hashes/counts,
    stable/unstable consistency, provenance and snapshot pins. The
    sample (P1 stratified >=46; P3-small = all items) is bound to the
    evidence/classification/proofs; any error fails the whole audit.
    """
    verify_evidence(evidence)
    _require_current_signature(evidence)
    errors = []
    if classification.get("evidence_sha256") != evidence["evidence_sha256"]:
        errors.append({"error": "classification is not bound to this evidence"})
    try:
        expected = _classification_expected(classification, approval_class)
    except ValueError as exc:
        expected = {}
        errors.append({"error": str(exc)})
    if {mapping_key(x) for x in items} != set(expected):
        errors.append({"error": f"eligible set does not match classification "
                                f"{_CLASSIFICATION_OF[approval_class]} set"})
    if approval_class in _SAMPLE_MINIMUM:
        try:
            _verify_matcher_sample(items, sample, classification, approval_class)
        except ValueError as exc:
            errors.append({"error": str(exc)})
    elif [mapping_key(x) for x in sample] != [mapping_key(x) for x in items]:
        errors.append({"error": "matcher-subset-small requires a 100% audit "
                                "(sample must be every eligible item, in order)"})
    try:
        v2_by_label = _index_family(v2fly_records, V2)
        sing_by_label = _index_family(sing_records, SING)
    except ValueError as exc:
        v2_by_label, sing_by_label = {}, {}
        errors.append({"error": str(exc)})
    verified = 0
    for item in items:
        key = mapping_key(item)
        item_errors = []
        v2_records, sing_records_sel = _select_records(item, v2_by_label, sing_by_label)
        if not v2_records or not sing_records_sel:
            item_errors.append("missing independent records for mapping")
        else:
            proof = matcher_proof(item, v2_records, sing_records_sel, approval_class)
            if proof != item.get("proof"):
                item_errors.append("matcher/residual/source-hash proof mismatch "
                                   "on independent recomputation")
            if not _proof_ok(item, proof, approval_class):
                item_errors.append("matcher proof does not satisfy the approval class")
            vk, sk = _semantic_sets_indexed(item, v2_by_label, sing_by_label)
            if digest_set(vk) != item["v2fly_semantic_sha256"] \
                    or len(vk) != item["v2fly_rule_count"]:
                item_errors.append("v2fly semantic hash/count mismatch on "
                                   "independent recomputation")
            if digest_set(sk) != item["sing_semantic_sha256"] \
                    or len(sk) != item["sing_rule_count"]:
                item_errors.append("sing semantic hash/count mismatch on "
                                   "independent recomputation")
            if not sing_consistency(sing_records_sel):
                item_errors.append("stable/unstable inconsistent on independent "
                                   "recomputation")
            if not all(r.get("source_snapshots") and r.get("provenance")
                       for r in v2_records + sing_records_sel):
                item_errors.append("provenance incomplete on independent recomputation")
            if not _snapshot_pins_ok(evidence, v2_records, sing_records_sel):
                item_errors.append("source snapshot pins/license mismatch on "
                                   "independent recomputation")
        if item_errors:
            errors.extend({"mapping_key": key, "error": e} for e in item_errors)
        else:
            verified += 1
    return {**_audit_binding(evidence, sample),
            "approval_class": approval_class,
            "classification_sha256": classification_sha256(classification),
            "eligible_count": len(items),
            "full_verified_count": verified,
            "eligible_proof_sha256": sha256_text(canon(
                [(x.get("proof") or {}).get("proof_sha256") for x in items])),
            "error_count": len(errors), "errors": errors,
            "result": "pass" if not errors else "fail",
            "method": "100% machine verification of every eligible item from "
                      "independent v2fly/sing inputs (matcher set, residual "
                      "direction, semantic hashes, stable/unstable, provenance, "
                      "source snapshot pins and hashes) plus bound sample audit; "
                      "any inconsistency pauses the whole batch"}

def audit_matcher_equal_residual(evidence: dict, items: list, sample: list,
                                 v2fly_records, sing_records,
                                 classification: dict) -> dict:
    """P1 audit: 430/430-style full verification + stratified sample >=46."""
    return _audit_matcher(evidence, items, sample, v2fly_records, sing_records,
                          classification, MATCHER_EQUAL_RESIDUAL)

def audit_matcher_subset_small(evidence: dict, items: list, v2fly_records,
                               sing_records, classification: dict) -> dict:
    """P3-small audit: 100% verification of every eligible item."""
    return _audit_matcher(evidence, items, items, v2fly_records, sing_records,
                          classification, MATCHER_SUBSET_SMALL)

def audit_leading_dot_single_label(evidence: dict, items: list, sample: list,
                                   v2fly_records, sing_records,
                                   classification: dict) -> dict:
    """P2 audit: 100% verification + stratified sample >=12."""
    return _audit_matcher(evidence, items, sample, v2fly_records, sing_records,
                          classification, LEADING_DOT_SINGLE_LABEL)

def _build_matcher_batch(evidence: dict, records, classification: dict,
                         sample: list, audit: dict, batch_id: str,
                         approved_by: str, approved_at: str,
                         approval_class: str, reason: str) -> dict:
    verify_evidence(evidence)
    _require_current_signature(evidence)
    eligible = _eligible_matcher(evidence, records, classification, approval_class)
    if not eligible:
        raise ValueError(f"no eligible {approval_class} items")
    if approval_class in _SAMPLE_MINIMUM:
        _verify_matcher_sample(eligible, sample, classification, approval_class)
    else:
        sample = eligible
    _verify_audit_binding(evidence, sample, audit, approval_class)
    binding_checks = [
        ("approval_class", audit.get("approval_class"), approval_class),
        ("classification_sha256", audit.get("classification_sha256"),
         classification_sha256(classification)),
        ("eligible_count", audit.get("eligible_count"), len(eligible)),
        ("full_verified_count", audit.get("full_verified_count"), len(eligible)),
        ("eligible_proof_sha256", audit.get("eligible_proof_sha256"),
         sha256_text(canon([x["proof"]["proof_sha256"] for x in eligible]))),
    ]
    for field, bound, current in binding_checks:
        if bound != current:
            raise ValueError(
                f"{approval_class} audit is not bound to the current "
                f"classification/eligible set: {field} mismatch "
                f"(audit={bound!r}, expected={current!r}); whole batch paused "
                "(fail-closed)")
    batch_items = [{
        "mapping_type": x["mapping_type"], "sing_source_label": x["sing_source_label"],
        "v2fly_base_label": x["v2fly_base_label"], "attribute": x["attribute"],
        "rule_count": x["sing_rule_count"], "semantic_sha256": x["sing_semantic_sha256"],
        "sing_rule_count": x["sing_rule_count"],
        "sing_semantic_sha256": x["sing_semantic_sha256"],
        "v2fly_rule_count": x["v2fly_rule_count"],
        "v2fly_semantic_sha256": x["v2fly_semantic_sha256"],
        **{field: x["proof"][field]
           for field in _PROOF_FIELDS_BY_CLASS[approval_class]},
        "proof_sha256": x["proof"]["proof_sha256"]}
        for x in eligible]
    return {
        "batch_id": batch_id, "decision": "approve", "approval_class": approval_class,
        "policy_version": POLICY_VERSION,
        "signature_version": evidence_signature_version(evidence),
        "approved_by": approved_by, "approved_at": approved_at,
        "evidence_sha256": evidence["evidence_sha256"],
        "canonical_input_sha256": evidence["canonical_input_sha256"],
        "classification_sha256": classification_sha256(classification),
        "source_snapshots": evidence["source_snapshots"],
        "item_count": len(batch_items),
        "items_sha256": sha256_text(canon(batch_items)),
        "items": batch_items,
        "sampling": {"rate": len(sample) / len(eligible),
                     "sample_count": len(sample),
                     "sample_keys_sha256": sample_keys_sha256(sample),
                     "sample_mapping_keys": [mapping_key(x) for x in sample],
                     "audit_result": audit["result"],
                     "audit_error_count": audit["error_count"],
                     "audit_evidence_sha256": audit["evidence_sha256"],
                     "audit_sample_keys_sha256": audit["sample_keys_sha256"],
                     "audit_classification_sha256": audit["classification_sha256"],
                     "full_verified_count": audit["full_verified_count"]},
        "reason": reason,
        "license_status_at_approval": "review", "public_export_allowed": False}

def build_matcher_equal_residual_batch(evidence: dict, records,
                                       classification: dict, sample: list,
                                       audit: dict, batch_id: str,
                                       approved_by: str, approved_at: str) -> dict:
    """Append-only P1 batch; recomputes eligibility, refuses any drift."""
    return _build_matcher_batch(
        evidence, records, classification, sample, audit, batch_id,
        approved_by, approved_at, MATCHER_EQUAL_RESIDUAL,
        "P1 matcher-equal-residual: matcher-only sets exactly equal (no "
        "leading-dot normalization), /2 difference only v2fly residual "
        "attribute superset; eligibility recomputed from canonical records "
        "matches classification P1 item for item; 100% machine verification "
        "(residual direction, stable/unstable, source hashes) plus stratified "
        "sample audit >=46 covering small-diff and special attributes; user "
        "approved P1 only 2027-01-01 (P3 deferred, P2/P4 not approved)")

def build_matcher_subset_small_batch(evidence: dict, records,
                                     classification: dict, audit: dict,
                                     batch_id: str, approved_by: str,
                                     approved_at: str) -> dict:
    """Append-only P3-small batch (mechanism only; not approved this batch)."""
    return _build_matcher_batch(
        evidence, records, classification, [], audit, batch_id,
        approved_by, approved_at, MATCHER_SUBSET_SMALL,
        "P3-small matcher-subset-small (tightened 2027-01-02): sing matcher "
        "set a strict subset of v2fly under domain_suffix leading-dot "
        "normalization, v2fly-only matchers <=20 and <=5% of "
        "v2fly_rule_count AND every v2fly-only matcher already host-covered "
        "by the sing set (overlap proof, uncovered=0), residual direction "
        "only equal/v2fly-superset; the only possible host delta is the "
        "enumerated bare single-label root(s) of leading-dot rules; "
        "eligibility recomputed from canonical records matches "
        "classification item for item; 100% audit")

def build_leading_dot_single_label_batch(evidence: dict, records,
                                         classification: dict, sample: list,
                                         audit: dict, batch_id: str,
                                         approved_by: str,
                                         approved_at: str) -> dict:
    """Append-only P2 approvable-tier batch (canonical-leading-dot/1)."""
    return _build_matcher_batch(
        evidence, records, classification, sample, audit, batch_id,
        approved_by, approved_at, LEADING_DOT_SINGLE_LABEL,
        "P2 leading-dot-single-label (canonical-leading-dot/1): canonical "
        "retains original matcher values; normalized matcher sets equal, "
        "1..8 leading-dot domain_suffix rules, all roots single-label, "
        "leading-dot rules a minority of the label, residual direction only "
        "equal/v2fly-superset; only host delta is the enumerated bare "
        "single-label root(s); all-leading-dot TLD-set labels excluded; "
        "100% machine verification plus stratified sample >=12")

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
            elif batch.get("approval_class") in MATCHER_APPROVAL_CLASSES:
                cls = batch["approval_class"]
                if batch.get("signature_version") != SIGNATURE_VERSION:
                    errors.append(f"{bid}: {cls} requires {SIGNATURE_VERSION} evidence")
                if not (isinstance(batch.get("classification_sha256"), str)
                        and len(batch["classification_sha256"]) == 64):
                    errors.append(f"{bid}: {cls} batch must bind classification_sha256")
                for item in items:
                    key = mapping_key(item)
                    def bad(msg):
                        errors.append(f"{bid}: {cls} {msg}: {key}")
                    if item.get("classification") != _CLASSIFICATION_OF[cls]:
                        bad("item classification mismatch")
                    if item.get("leading_dot_normalized") is not (cls != MATCHER_EQUAL_RESIDUAL):
                        bad("leading_dot_normalized mismatch")
                    counts = [item.get(f) for f in (
                        "v2fly_matcher_count", "sing_matcher_count",
                        "matcher_v2fly_only_count", "matcher_sing_only_count",
                        "residual_equal_count", "residual_v2fly_superset_count",
                        "residual_other_count", "source_snapshot_count",
                        "sing_rule_count", "v2fly_rule_count", "rule_count")]
                    if not all(isinstance(c, int) and not isinstance(c, bool) for c in counts):
                        bad("proof counts must be integers")
                        continue
                    if item["rule_count"] != item["sing_rule_count"] or item["rule_count"] < 1:
                        bad("rule_count must equal sing_rule_count")
                    if item.get("semantic_sha256") != item.get("sing_semantic_sha256"):
                        bad("semantic_sha256 must equal sing_semantic_sha256")
                    if item.get("v2fly_semantic_sha256") == item.get("sing_semantic_sha256"):
                        bad("semantic hashes must differ (else exact-set)")
                    if item["residual_other_count"] != 0:
                        bad("residual_other_count must be 0 (sing-superset/incomparable)")
                    if item["residual_equal_count"] + item["residual_v2fly_superset_count"] \
                            != item["sing_matcher_count"]:
                        bad("residual direction counts must sum to sing_matcher_count")
                    if item["source_snapshot_count"] < 1:
                        bad("source_snapshot_count must be >= 1")
                    proof = {f: item.get(f)
                             for f in _PROOF_FIELDS_BY_CLASS[cls]}
                    if item.get("proof_sha256") != sha256_text(canon(proof)):
                        bad("proof_sha256 mismatch")
                    if cls == MATCHER_EQUAL_RESIDUAL:
                        if not (item["v2fly_matcher_count"] == item["sing_matcher_count"] > 0
                                and item["matcher_v2fly_only_count"] == 0
                                and item["matcher_sing_only_count"] == 0
                                and item.get("v2fly_matcher_sha256")
                                == item.get("sing_matcher_sha256")):
                            bad("matcher sets must be exactly equal")
                    elif cls == LEADING_DOT_SINGLE_LABEL:
                        if not (item["v2fly_matcher_count"] == item["sing_matcher_count"] > 0
                                and item["matcher_v2fly_only_count"] == 0
                                and item["matcher_sing_only_count"] == 0
                                and item.get("v2fly_matcher_sha256")
                                == item.get("sing_matcher_sha256")
                                and isinstance(item.get("leading_dot_count"), int)
                                and 1 <= item["leading_dot_count"] <= P2_MAX_LEADING_DOT
                                and item.get("leading_dot_single_label_count")
                                    == item["leading_dot_count"]
                                and item["leading_dot_count"] * 2
                                    < item["sing_matcher_count"]
                                and item.get("uncovered_v2fly_only_count") == 0
                                and item.get("bare_root_delta_count", -1)
                                    + item.get("bare_root_covered_count", -1)
                                    == item["leading_dot_count"]):
                            bad("leading-dot single-label tier proof invalid")
                    else:
                        only = item["matcher_v2fly_only_count"]
                        if not (0 < item["sing_matcher_count"] < item["v2fly_matcher_count"]
                                and item["matcher_sing_only_count"] == 0
                                and item["v2fly_matcher_count"] - item["sing_matcher_count"] == only
                                and 1 <= only <= P3_SMALL_MAX_V2FLY_ONLY
                                and only * 20 <= item["v2fly_rule_count"]
                                and item.get("uncovered_v2fly_only_count") == 0
                                and item.get("leading_dot_single_label_count")
                                    == item.get("leading_dot_count")
                                and item.get("v2fly_matcher_sha256")
                                != item.get("sing_matcher_sha256")):
                            bad("normalized sing matcher set must be a small strict subset")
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
            if batch.get("approval_class") in MATCHER_APPROVAL_CLASSES:
                cls = batch["approval_class"]
                if sampling.get("full_verified_count") != len(items):
                    errors.append(f"{bid}: {cls} requires 100% machine verification "
                                  "(full_verified_count == item_count)")
                if sampling.get("audit_classification_sha256") != batch.get("classification_sha256"):
                    errors.append(f"{bid}: audit_classification_sha256 does not match "
                                  "batch classification_sha256")
                if not set(sample_keys) <= set(keys):
                    errors.append(f"{bid}: sample mapping keys must be a subset of items")
                if cls in _SAMPLE_MINIMUM:
                    if len(sample_keys) < min(_SAMPLE_MINIMUM[cls], len(items)):
                        errors.append(f"{bid}: stratified sample must contain at "
                                      f"least {min(_SAMPLE_MINIMUM[cls], len(items))} items")
                elif len(sample_keys) != len(items) or sampling.get("rate") != 1.0:
                    errors.append(f"{bid}: matcher-subset-small requires a 100% audit sample")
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
                    "batch_source_snapshots": batch.get("source_snapshots"),
                    "batch_classification_sha256": batch.get("classification_sha256")}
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

def build_alias_layer(evidence: dict, registry: dict, records=None,
                      classification: dict | None = None) -> dict:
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

    Matcher classes (matcher-equal-residual / matcher-subset-small) are
    revalidated against current evidence semantic hashes/counts and
    review class; when canonical records are supplied the matcher/
    residual/source-hash proof is recomputed and must equal the approved
    proof, and when classification is supplied its hash must equal the
    batch binding and the mapping must still be in the P1/P3-small set.
    Any drift fails closed. Alias entries keep the three-field
    decoupling: mapping_decision=approved, license_status=review,
    public_export_allowed=false.
    """
    verify_evidence(evidence)
    errors = validate_registry(registry)
    if errors:
        raise ValueError("invalid approval registry: " + "; ".join(errors))
    by_key = {mapping_key(x): x for x in evidence["items"]}
    matcher_index = _index_records(records) if records is not None else None
    # classification may be one dict or a list of classification versions;
    # each matcher batch is revalidated against the exact classification
    # hash it bound at approval time (append-only classification evolution).
    classification_keys = {}
    if classification is not None:
        versions = classification if isinstance(classification, list) \
            else [classification]
        for version in versions:
            if version.get("evidence_sha256") != evidence["evidence_sha256"]:
                raise ValueError("classification is not bound to current evidence; "
                                 "approval invalidated pending re-review")
            classification_keys[classification_sha256(version)] = {
                cls: set(_classification_expected(version, cls))
                for cls in MATCHER_APPROVAL_CLASSES}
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
        if approved.get("approval_class") in MATCHER_APPROVAL_CLASSES:
            cls = approved["approval_class"]
            if (current["review_class"] not in ("partial-overlap", "disjoint")
                    or current["sing_semantic_sha256"] != approved["semantic_sha256"]
                    or current["sing_semantic_sha256"] != approved.get("sing_semantic_sha256")
                    or current["v2fly_semantic_sha256"] != approved.get("v2fly_semantic_sha256")
                    or current["sing_rule_count"] != approved["rule_count"]
                    or current["sing_rule_count"] != approved.get("sing_rule_count")
                    or current["v2fly_rule_count"] != approved.get("v2fly_rule_count")):
                raise ValueError(f"approved mapping evidence drifted, approval invalidated pending re-review: {key}")
            if classification is not None and (
                    approved.get("batch_classification_sha256")
                    not in classification_keys
                    or key not in classification_keys[
                        approved["batch_classification_sha256"]][cls]):
                raise ValueError(f"approved mapping classification drifted, approval invalidated pending re-review: {key}")
            if matcher_index is not None:
                v2_records, sing_records = _select_records(current, *matcher_index)
                proof = matcher_proof(current, v2_records, sing_records, cls)
                if not _proof_ok(current, proof, cls) or any(
                        proof[f] != approved.get(f)
                        for f in _PROOF_FIELDS_BY_CLASS[cls]) \
                        or proof["proof_sha256"] != approved.get("proof_sha256"):
                    raise ValueError(f"approved mapping matcher proof drifted, approval invalidated pending re-review: {key}")
        elif approved.get("approval_class") == "attribute-subset":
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
        elif approved.get("approval_class") in MATCHER_APPROVAL_CLASSES:
            alias.update({"approval_class": approved["approval_class"],
                          "classification": approved["classification"],
                          "sing_rule_count": approved["sing_rule_count"],
                          "sing_semantic_sha256": approved["sing_semantic_sha256"],
                          "v2fly_rule_count": approved["v2fly_rule_count"],
                          "v2fly_semantic_sha256": approved["v2fly_semantic_sha256"],
                          **{f: approved[f]
                             for f in _PROOF_FIELDS_BY_CLASS[cls]
                             if f != "classification"},
                          "proof_sha256": approved["proof_sha256"]})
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
    "sing_source_label", "v2fly_base_label", "mapping_key", "mapping_id",
    "sing_matcher_counts", "v2fly_matcher_counts", "semantic_sha256",
    "sing_semantic_sha256", "v2fly_semantic_sha256", "overlap_semantic_sha256",
    "v2fly_matcher_sha256", "sing_matcher_sha256", "source_snapshot_sha256",
    "proof_sha256", "matcher_value", "canonical_id", "source_labels",
    "candidates", "entries", "rules",
})
# Container keys are detail only when they actually hold entries (e.g.
# review_class_counts.disjoint / candidate_count are counts, not detail);
# "rules" is detail only when it holds per-side rule lists (a Rules-repo
# product summary block named "rules" is not rule detail).
PUBLIC_DETAIL_CONTAINER_KEYS = frozenset({
    "aliases", "items", "sample_mapping_keys", "partial_tiers", "disjoint",
    "candidates", "entries"})
# JSON-shaped detail markers in text reports (Markdown/JSONL). Prose that
# merely names a field is not detail; a serialized field/value pair is.
PUBLIC_DETAIL_TEXT_PATTERNS = (
    re.compile(r'"matcher_value"\s*:'),
    re.compile(r'"canonical_id"\s*:'),
    re.compile(r'"sing_source_label"\s*:'),
    re.compile(r'"v2fly_base_label"\s*:'),
    re.compile(r"geosite-canonical:[0-9a-f]{64}"),
    re.compile(r'"rules"\s*:\s*\{\s*"(?:sing|v2fly)"\s*:\s*\[\s*\{'),
)
R4_DECISION_NOTE = (
    "R4 user decision A (2027-01-01): public repository keeps counts, batch "
    "ids, hashes and conclusion summaries only; per-item mapping detail is "
    "held in internal storage outside the public tree and identified here "
    "by SHA256. Detail published before this decision remains in Git "
    "history/forks/clones and cannot be erased by summarizing the current "
    "tree. public_export_allowed=false is a data field, not access control.")

def is_public_mapping_path(path) -> bool:
    # Claude review fix A (2027-01-02): the whole public reports/ tree is
    # summaries-only, not just reports/mapping-approvals/.
    return "reports" in Path(path).parts

def refuse_public_detail_path(path, what: str) -> None:
    """Detail output must never be written into the public summary tree (R4)."""
    if is_public_mapping_path(path):
        raise ValueError(
            f"refusing to write {what} detail to public path {path}: "
            "reports/ holds summaries only (R4 decision A, extended "
            "2027-01-02 to the whole reports tree); "
            "write detail to internal storage and run summarize-public")

def scan_public_mapping_detail(obj, where: str = "$") -> list:
    """Return errors for any per-item mapping detail found in a summary."""
    errors = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            # Container keys are detail only when they actually hold entries
            # (e.g. review_class_counts.disjoint is a count, not detail);
            # label/hash keys are per-item detail by themselves.
            container = key in PUBLIC_DETAIL_CONTAINER_KEYS
            rules_detail = key == "rules" and (
                (isinstance(value, dict) and any(
                    isinstance(value.get(side), list) and value[side]
                    for side in ("sing", "v2fly")))
                or (isinstance(value, list) and bool(value)))
            if key in FORBIDDEN_PUBLIC_DETAIL_KEYS and (
                    rules_detail
                    or (key != "rules" and (
                        not container
                        or (isinstance(value, (list, dict)) and value)))):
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
    """Scan the whole public reports tree for per-item sing review detail.

    Claude review fix A (2027-01-02): evidence/batch/disjoint detail lived
    under reports/ outside mapping-approvals/ and escaped the R4 gate.
    Every JSON/JSONL/Markdown/text file under the given directory (the
    full reports/ tree in CI) is scanned; counts, hashes and conclusions
    stay allowed.
    """
    errors = []
    root = Path(directory)
    files = sorted(p for p in root.rglob("*")
                   if p.is_file() and p.suffix in (".json", ".jsonl", ".md", ".txt"))
    if not files:
        return [f"no report files found under {directory}"]
    # The mapping-approvals summaries must each pin public_export_allowed
    # false; elsewhere in reports/ the field is enforced when present
    # (some count/hash summaries predate the field).
    strict_export = root.name == "mapping-approvals"
    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{rel}: unreadable: {exc}")
            continue
        if path.suffix == ".json":
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: unreadable JSON: {exc}")
                continue
            errors.extend(f"{rel}: {e}"
                          for e in scan_public_mapping_detail(data))
            if isinstance(data, dict) and (
                    (strict_export
                     and data.get("public_export_allowed") is not False)
                    or ("public_export_allowed" in data
                        and data["public_export_allowed"] is not False)):
                errors.append(f"{rel}: public_export_allowed must be false")
        elif path.suffix == ".jsonl":
            for i, line in enumerate(text.splitlines()):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as exc:
                    errors.append(f"{rel}[{i}]: unreadable JSONL: {exc}")
                    continue
                errors.extend(f"{rel}[{i}]: {e}"
                              for e in scan_public_mapping_detail(data))
        else:
            for pattern in PUBLIC_DETAIL_TEXT_PATTERNS:
                if pattern.search(text):
                    errors.append(
                        f"{rel}: serialized per-item sing review detail "
                        f"({pattern.pattern}) forbidden in public reports "
                        "(R4, extended 2027-01-02)")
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
            "evidence_sha256", "canonical_input_sha256", "classification_sha256",
            "source_snapshots",
            "item_count", "items_sha256", "reason", "revokes_batch_id",
            "license_status_at_approval") if k in batch}
        if "approval_class" not in summary and batch.get("decision") == "approve":
            summary["approval_class"] = "exact-set"
        if sampling:
            summary["sampling"] = {k: sampling[k] for k in (
                "rate", "sample_count", "sample_keys_sha256", "audit_result",
                "audit_error_count", "audit_evidence_sha256",
                "audit_sample_keys_sha256", "audit_classification_sha256",
                "full_verified_count") if k in sampling}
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
    for name in ("sample-matcher-equal-residual", "audit-matcher-equal-residual",
                 "approve-matcher-equal-residual", "audit-matcher-subset-small",
                 "approve-matcher-subset-small",
                 "sample-leading-dot-single-label",
                 "audit-leading-dot-single-label",
                 "approve-leading-dot-single-label"):
        mp = sub.add_parser(name)
        mp.add_argument("--evidence", type=Path, required=True)
        mp.add_argument("--canonical", type=Path, required=True)
        mp.add_argument("--classification", type=Path, required=True)
        if name.startswith("audit-"):
            mp.add_argument("--v2fly-canonical", type=Path, required=True)
            mp.add_argument("--sing-canonical", type=Path, required=True)
        if name.startswith("sample-") or name.startswith("audit-"):
            mp.add_argument("--output", type=Path, required=True)
        if name.startswith("audit-") and not name.endswith("matcher-subset-small"):
            mp.add_argument("--sample", type=Path, required=True)
        if name.startswith("approve-"):
            mp.add_argument("--audit", type=Path, required=True)
            mp.add_argument("--registry", type=Path, required=True)
            mp.add_argument("--batch-id", required=True)
            mp.add_argument("--approved-by", required=True)
            mp.add_argument("--approved-at", required=True)
        if name.startswith("approve-") and not name.endswith("matcher-subset-small"):
            mp.add_argument("--sample", type=Path, required=True)
    v = sub.add_parser("validate-registry"); v.add_argument("--registry", type=Path, required=True)
    rp = sub.add_parser("report-partial-disjoint"); rp.add_argument("--evidence", type=Path, required=True)
    rp.add_argument("--canonical", type=Path, required=True); rp.add_argument("--output", type=Path, required=True)
    al = sub.add_parser("alias"); al.add_argument("--evidence", type=Path, required=True)
    al.add_argument("--registry", type=Path, required=True); al.add_argument("--output", type=Path, required=True)
    al.add_argument("--canonical", type=Path, default=None,
                    help="optional: recompute matcher proofs from canonical records")
    al.add_argument("--classification", type=Path, default=None,
                    help="optional: verify matcher batch classification binding")
    sp = sub.add_parser("summarize-public",
                        help="R4: build public count/hash summaries from internal detail files")
    sp.add_argument("--internal-dir", type=Path, required=True)
    sp.add_argument("--output-dir", type=Path, required=True)
    cp = sub.add_parser("check-public-summaries",
                        help="R4 gate: reject per-item detail in public summaries")
    cp.add_argument("--dir", type=Path, default=Path("reports"))
    a = p.parse_args()
    try:
        # R4: every detail-producing command refuses the public summary tree.
        if getattr(a, "output", None) is not None:
            refuse_public_detail_path(a.output, a.command)
        if a.command.startswith("approve"):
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
        elif a.command.startswith(("sample-", "audit-", "approve-")) and \
                a.command.rsplit("-", 2)[-2:] and a.command in (
                    "sample-matcher-equal-residual",
                    "audit-matcher-equal-residual",
                    "approve-matcher-equal-residual",
                    "audit-matcher-subset-small",
                    "approve-matcher-subset-small",
                    "sample-leading-dot-single-label",
                    "audit-leading-dot-single-label",
                    "approve-leading-dot-single-label"):
            evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
            records, _ = load_canonical(a.canonical)
            classification = json.loads(a.classification.read_text(encoding="utf-8"))
            if a.command.endswith("matcher-equal-residual"):
                eligible = eligible_matcher_equal_residual(evidence, records, classification)
            elif a.command.endswith("leading-dot-single-label"):
                eligible = eligible_leading_dot_single_label(
                    evidence, records, classification)
            else:
                eligible = eligible_matcher_subset_small(evidence, records, classification)
            if a.command.startswith("sample-"):
                minimum = (P2_SAMPLE_MINIMUM
                           if a.command.endswith("leading-dot-single-label")
                           else P1_SAMPLE_MINIMUM)
                sample = stratified_matcher_sample(
                    eligible, classification, evidence["evidence_sha256"],
                    minimum=minimum)
                a.output.parent.mkdir(parents=True, exist_ok=True)
                a.output.write_text(json.dumps(
                    {"sample_count": len(sample), "eligible_count": len(eligible),
                     "items": sample}, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
                print(json.dumps({"eligible_count": len(eligible),
                                  "sample_count": len(sample),
                                  "sample_attributes": dict(sorted(Counter(
                                      str(x["attribute"]) for x in sample).items()))},
                                 ensure_ascii=False))
            elif a.command.startswith("audit-"):
                v2_records, _ = load_canonical(a.v2fly_canonical)
                sing_records, _ = load_canonical(a.sing_canonical)
                if not a.command.endswith("matcher-subset-small"):
                    sample_keys = [mapping_key(x) for x in
                                   json.loads(a.sample.read_text(encoding="utf-8"))["items"]]
                    by_key = {mapping_key(x): x for x in eligible}
                    if any(k not in by_key for k in sample_keys):
                        raise ValueError("sample contains non-eligible mapping keys")
                    sample = [by_key[k] for k in sample_keys]
                    audit_fn = (audit_leading_dot_single_label
                                if a.command.endswith("leading-dot-single-label")
                                else audit_matcher_equal_residual)
                    result = audit_fn(
                        evidence, eligible, sample, v2_records, sing_records, classification)
                else:
                    result = audit_matcher_subset_small(
                        evidence, eligible, v2_records, sing_records, classification)
                a.output.parent.mkdir(parents=True, exist_ok=True)
                a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
                print(json.dumps({k: result[k] for k in
                                  ("approval_class", "eligible_count",
                                   "full_verified_count", "sample_count",
                                   "error_count", "result")}, ensure_ascii=False))
                return 0 if result["result"] == "pass" else 3
            else:
                audit = json.loads(a.audit.read_text(encoding="utf-8"))
                if not a.command.endswith("matcher-subset-small"):
                    sample_keys = [mapping_key(x) for x in
                                   json.loads(a.sample.read_text(encoding="utf-8"))["items"]]
                    by_key = {mapping_key(x): x for x in eligible}
                    if any(k not in by_key for k in sample_keys):
                        raise ValueError("sample contains non-eligible mapping keys")
                    sample = [by_key[k] for k in sample_keys]
                    build_fn = (build_leading_dot_single_label_batch
                                if a.command.endswith("leading-dot-single-label")
                                else build_matcher_equal_residual_batch)
                    batch = build_fn(
                        evidence, records, classification, sample, audit,
                        a.batch_id, a.approved_by, a.approved_at)
                else:
                    batch = build_matcher_subset_small_batch(
                        evidence, records, classification, audit,
                        a.batch_id, a.approved_by, a.approved_at)
                if a.registry.exists():
                    registry = json.loads(a.registry.read_text(encoding="utf-8"))
                else:
                    registry = {"schema_version": "1.0.0", "policy_version": POLICY_VERSION,
                                "batches": [], "public_export_allowed": False}
                registry["batches"].append(batch)  # append-only
                errors = validate_registry(registry)
                if errors:
                    raise ValueError("registry validation failed: " + "; ".join(errors))
                a.registry.parent.mkdir(parents=True, exist_ok=True)
                a.registry.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
                print(json.dumps({"batch_id": batch["batch_id"],
                                  "approval_class": batch["approval_class"],
                                  "approved": batch["item_count"],
                                  "full_verified_count": batch["sampling"]["full_verified_count"],
                                  "sample_count": batch["sampling"]["sample_count"],
                                  "active_approvals": len(active_approvals(registry))},
                                 ensure_ascii=False))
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
            layer = build_alias_layer(
                evidence, registry,
                records=load_canonical(a.canonical)[0] if a.canonical else None,
                classification=(json.loads(a.classification.read_text(encoding="utf-8"))
                                if a.classification else None))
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
