#!/usr/bin/env python3
"""Cross-repository version correspondence + record-level reconciliation audit.

ChatGPT forced-audit item 1 (2027-01-01). Establishes and verifies the
Source -> Database -> Rules version correspondence and reconciles, at record
level, the internal-production snapshot, the full v2fly+sing canonical, the
semantic-signature/2 evidence, the append-only approval registry (active
1,484), the merged internal snapshot (234,737) and the Rules internal client
products. It also provides the reverse-scan gate that must reject any public
candidate tree containing pending-mapping / sing-review / unauthorized /
internal-path / attribution / manifest inconsistencies.

Fail-closed: any mismatch is an error and the exit code is 2. The report is
summary-only (counts, hashes, batch ids); per-item mapping detail, pending
labels and record values are never emitted, so the report may live in the
public tree. Public export stays closed: this tool never authorizes it, and
the public-candidate scan rejects unless an explicit authorization flag is
given *and* every other gate passes.

234,737 meaning (verified below, not assumed):
  canonical-full 251,107 (v2fly 122,085 + sing 129,022)
  - sing records dropped under the 1,484 approved mappings: 16,370
  = merged 234,737 (v2fly 122,085 + sing retained under the 548 pending
    mappings 112,652). The merged snapshot is internal-only, license
    review, public_export=false; the retained sing records are exactly the
    pending scope and must never enter a public product.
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
ALLOWED_PUBLIC_SOURCES = {
    "geosite.v2fly.domain-list-community": "MIT",
    "geoip.ipverse.as-ip-blocks": "CC0-1.0",
    "geoip.ipverse.as-metadata": "CC0-1.0",
    "geoip.ipverse.country-ip-blocks": "CC0-1.0",
    "geoip.ipverse.geo-ip-blocks": "CC0-1.0",
}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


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


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def semantic_v2(record: dict, mapping_attribute: str | None) -> str:
    """semantic-signature/2, reimplemented here for independent recomputation
    (frozen definition: docs/GEOSITE_SEMANTIC_SIGNATURE.md)."""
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


def digest_set(values: set[str]) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode("utf-8")).hexdigest()


class Audit:
    def __init__(self) -> None:
        self.checks: list[dict[str, Any]] = []
        self.errors: list[str] = []

    def check(self, name: str, ok: bool, detail: Any = None) -> bool:
        entry: dict[str, Any] = {"name": name, "status": "pass" if ok else "FAIL"}
        if detail is not None:
            entry["detail"] = detail
        self.checks.append(entry)
        if not ok:
            self.errors.append(name)
        return ok


def verify_data_files(audit: Audit, manifest: dict, root: Path,
                      label: str) -> None:
    bad = []
    for entry in manifest.get("data_files", []):
        path = root / entry["path"]
        if not path.is_file():
            bad.append(f"{entry['path']}:missing")
            continue
        digest = hashlib.sha256()
        lines = 0
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                digest.update(chunk)
                lines += chunk.count(b"\n")
        if entry.get("sha256") != digest.hexdigest():
            bad.append(f"{entry['path']}:sha256")
        if "size_bytes" in entry and entry["size_bytes"] != path.stat().st_size:
            bad.append(f"{entry['path']}:size")
        if "record_count" in entry and entry["path"].endswith(".jsonl"):
            if entry["record_count"] != lines:
                bad.append(f"{entry['path']}:record_count")
    audit.check(f"{label}.data_files_hash_size_count", not bad,
                {"files": len(manifest.get("data_files", [])), "bad": bad})


def active_and_revoked(registry: dict) -> tuple[dict, set[str], list[dict]]:
    revoked = {b["revokes_batch_id"] for b in registry.get("batches", [])
               if b.get("decision") == "revoke"}
    active: dict[str, dict] = {}
    active_batches = []
    for batch in registry.get("batches", []):
        if batch.get("decision") != "approve" or batch["batch_id"] in revoked:
            continue
        active_batches.append(batch)
        for item in batch.get("items", []):
            key = canon([item["mapping_type"], item["sing_source_label"],
                         item["v2fly_base_label"], item.get("attribute")])
            item = dict(item, _batch_id=batch["batch_id"])
            active[key] = item
    return active, revoked, active_batches


def audit_all(base_dir: Path, merged_dir: Path, canonical_path: Path,
              evidence_path: Path, registry_path: Path, alias_path: Path,
              public_summaries_dir: Path | None = None,
              rules_internal_root: Path | None = None,
              correspondence: dict | None = None) -> dict:
    audit = Audit()
    base_manifest = load_json(base_dir / "manifest.json")
    merged_manifest = load_json(merged_dir / "manifest.json")
    evidence = load_json(evidence_path)
    registry = load_json(registry_path)
    alias = load_json(alias_path)

    # ---- Source -> Database: base internal-production snapshot ----------
    audit.check("base.kind_internal_production",
                base_manifest.get("snapshot_kind") == "internal-production")
    audit.check("base.public_export_closed",
                base_manifest.get("public_export") is False
                and base_manifest.get("publication_target") == "internal")
    build_id = base_manifest.get("build_id", "")
    audit.check("base.build_id_present", bool(build_id), {"build_id": build_id})
    for field in ("source_repository", "database_repository"):
        repo = base_manifest.get(field, {})
        audit.check(f"base.{field}_commit_bound",
                    bool(COMMIT_RE.match(str(repo.get("commit_sha", "")))),
                    {"repository": repo.get("repository"),
                     "commit_sha": repo.get("commit_sha")})
    base_sources = {s["source_id"]: s for s in base_manifest.get("sources", [])}
    audit.check(
        "base.sources_allowlist_approved_no_sing",
        set(base_sources) == set(ALLOWED_PUBLIC_SOURCES)
        and all(s.get("license") == ALLOWED_PUBLIC_SOURCES[sid]
                and s.get("license_status") == "approved"
                and COMMIT_RE.match(str(s.get("upstream_commit", "")))
                for sid, s in base_sources.items()),
        {"sources": sorted(base_sources)})
    verify_data_files(audit, base_manifest, base_dir, "base")
    base_manifest_sha = sha256_file(base_dir / "manifest.json")

    # ---- Evidence / registry / alias (internal detail, summary out) -----
    audit.check("evidence.signature_v2",
                evidence.get("signature_version") == "semantic-signature/2")
    audit.check("evidence.public_export_closed",
                evidence.get("public_export_allowed") is False)
    recomputed_evidence_sha = sha256_text(canon({
        k: evidence[k] for k in ("policy_version", "signature_version",
                                 "canonical_input_sha256", "source_snapshots",
                                 "items")}))
    audit.check("evidence.sha256_self_consistent",
                evidence.get("evidence_sha256") == recomputed_evidence_sha,
                {"evidence_sha256": evidence.get("evidence_sha256")})
    items = evidence.get("items", [])
    classes = Counter(i["review_class"] for i in items)
    audit.check("evidence.candidate_and_classes",
                evidence.get("candidate_count") == len(items)
                and dict(sorted(classes.items()))
                == evidence.get("review_class_counts"),
                {"candidate_count": len(items),
                 "review_class_counts": dict(sorted(classes.items()))})
    audit.check("evidence.sing_rule_count_sum_positive",
                sum(i["sing_rule_count"] for i in items) > 0,
                {"sing_rule_count_sum": sum(i["sing_rule_count"] for i in items)})

    active, revoked, active_batches = active_and_revoked(registry)
    audit.check("registry.public_export_closed",
                registry.get("public_export_allowed") is False)
    batch_errors = []
    for batch in registry.get("batches", []):
        if batch.get("decision") == "approve":
            if batch.get("items_sha256") != sha256_text(
                    canon(batch.get("items", []))):
                batch_errors.append(batch["batch_id"] + ":items_sha256")
            if batch.get("public_export_allowed") is not False:
                batch_errors.append(batch["batch_id"] + ":public_export")
    audit.check("registry.batch_items_hashes", not batch_errors,
                {"batch_count": len(registry.get("batches", [])),
                 "revoked": sorted(revoked), "bad": batch_errors})
    for batch in active_batches:
        audit.check(f"registry.active_batch.{batch['batch_id']}_bound",
                    batch.get("signature_version") == "semantic-signature/2"
                    and batch.get("evidence_sha256")
                    == evidence.get("evidence_sha256")
                    and batch.get("canonical_input_sha256")
                    == evidence.get("canonical_input_sha256")
                    and batch.get("license_status_at_approval") == "review"
                    and batch.get("public_export_allowed") is False,
                    {"item_count": len(batch.get("items", [])),
                     "items_sha256": batch.get("items_sha256")})

    evidence_by_key = {
        canon([i["mapping_type"], i["sing_source_label"],
               i["v2fly_base_label"], i.get("attribute")]): i for i in items}
    pending_keys = set(evidence_by_key) - set(active)
    pending_items = [evidence_by_key[k] for k in pending_keys]
    pending_labels = {i["sing_source_label"] for i in pending_items}
    approved_labels = {i["sing_source_label"] for i in active.values()}
    audit.check("approval.active_plus_pending_equals_candidates",
                len(active) + len(pending_keys) == len(items)
                and not (approved_labels & pending_labels),
                {"active": len(active), "pending": len(pending_keys),
                 "candidates": len(items),
                 "pending_by_class": dict(sorted(Counter(
                     i["review_class"] for i in pending_items).items()))})
    # Approved scope must be exactly exact-set + proven attribute-subset.
    scope_bad = 0
    for key, item in active.items():
        ev = evidence_by_key.get(key)
        if ev is None:
            scope_bad += 1
        elif ev["review_class"] == "exact-set":
            if not (ev["sing_only_count"] == 0 and ev["v2fly_only_count"] == 0
                    and ev["v2fly_semantic_sha256"]
                    == ev["sing_semantic_sha256"]):
                scope_bad += 1
        elif ev["review_class"] == "partial-overlap":
            if not (ev["sing_only_count"] == 0
                    and ev["exact_overlap_count"] == ev["sing_rule_count"]
                    and ev["overlap_semantic_sha256"]
                    == ev["sing_semantic_sha256"]):
                scope_bad += 1
        else:
            scope_bad += 1
    audit.check("approval.scope_exact_or_proven_subset_only", scope_bad == 0,
                {"bad": scope_bad})

    aliases = alias.get("aliases", [])
    audit.check("alias.matches_active_scope",
                alias.get("alias_count") == len(aliases) == len(active)
                and {a["sing_source_label"] for a in aliases} == approved_labels
                and all(a.get("mapping_decision") == "approved"
                        and a.get("license_status") == "review"
                        and a.get("public_export_allowed") is False
                        for a in aliases)
                and alias.get("evidence_sha256")
                == evidence.get("evidence_sha256"),
                {"alias_count": len(aliases),
                 "rule_count_sum": sum(a["rule_count"] for a in aliases)})

    # ---- Canonical-full record-level recomputation ----------------------
    canonical_sha = sha256_file(canonical_path)
    audit.check("canonical.hash_bound_to_evidence",
                canonical_sha == evidence.get("canonical_input_sha256"),
                {"sha256": canonical_sha})
    v2_base: dict[str, list[dict]] = defaultdict(list)
    v2_variant: dict[tuple[str, str], list[dict]] = defaultdict(list)
    sing_base: dict[str, list[dict]] = defaultdict(list)
    sing_variant: dict[tuple[str, str], list[dict]] = defaultdict(list)
    canonical_ids: set[str] = set()
    family_counts: Counter = Counter()
    approved_sing_ids: set[str] = set()
    pending_sing_ids: set[str] = set()
    record_gate_bad = 0
    with canonical_path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            family = record["source_family"]
            family_counts[family] += 1
            canonical_ids.add(record["canonical_id"])
            if record.get("public_export_allowed") is not False:
                record_gate_bad += 1
            if family == V2FLY_FAMILY:
                v2_base[record["target_label"]].append(record)
                for attr in set(record.get("rule_attributes") or []):
                    v2_variant[(record["target_label"], attr)].append(record)
            elif family == SING_FAMILY:
                label = record["target_label"]
                if label in approved_labels:
                    approved_sing_ids.add(record["canonical_id"])
                elif label in pending_labels:
                    pending_sing_ids.add(record["canonical_id"])
                else:
                    record_gate_bad += 1
                if record.get("label_attribute"):
                    base_label, attr = label.split("@", 1)
                    sing_variant[(base_label, attr)].append(record)
                else:
                    sing_base[label].append(record)
            else:
                record_gate_bad += 1
    audit.check("canonical.record_count_and_families",
                sum(family_counts.values())
                == evidence.get("canonical_record_count")
                and len(canonical_ids) == sum(family_counts.values()),
                {"total": sum(family_counts.values()),
                 "by_family": dict(sorted(family_counts.items()))})
    audit.check("canonical.sing_records_partitioned_by_candidates",
                sum(i["sing_rule_count"] for i in items)
                == family_counts.get(SING_FAMILY, 0)
                and len(approved_sing_ids)
                == sum(evidence_by_key[k]["sing_rule_count"] for k in active)
                and len(pending_sing_ids)
                == sum(i["sing_rule_count"] for i in pending_items),
                {"sing_family_records": family_counts.get(SING_FAMILY, 0)})
    audit.check("canonical.record_gates", record_gate_bad == 0,
                {"bad": record_gate_bad,
                 "approved_sing_records": len(approved_sing_ids),
                 "pending_sing_records": len(pending_sing_ids)})
    # Recompute every candidate's semantic sets under /2 from the records.
    mismatch = 0
    for item in items:
        variant = item["mapping_type"] == "attribute-variant-to-base-label"
        attr = item.get("attribute") if variant else None
        if variant:
            v2_records = v2_variant.get((item["v2fly_base_label"], attr), [])
            sing_records = sing_variant.get(
                (item["v2fly_base_label"], attr), [])
        else:
            v2_records = v2_base.get(item["v2fly_base_label"], [])
            sing_records = sing_base.get(item["sing_source_label"], [])
        vk = {semantic_v2(r, attr) for r in v2_records}
        sk = {semantic_v2(r, attr) for r in sing_records}
        overlap = vk & sk
        cls = ("exact-set" if vk == sk and vk else
               "partial-overlap" if overlap else "disjoint")
        if not (cls == item["review_class"]
                and len(vk) == item["v2fly_rule_count"]
                and len(sk) == item["sing_rule_count"]
                and len(overlap) == item["exact_overlap_count"]
                and digest_set(vk) == item["v2fly_semantic_sha256"]
                and digest_set(sk) == item["sing_semantic_sha256"]
                and digest_set(overlap) == item["overlap_semantic_sha256"]):
            mismatch += 1
    audit.check("canonical.evidence_recomputed_all_candidates",
                mismatch == 0,
                {"candidates": len(items), "mismatched": mismatch})

    # ---- Merged snapshot: the 234,737 reconciliation --------------------
    audit.check("merged.kind_and_closed",
                merged_manifest.get("snapshot_kind")
                == "geosite-merged-internal"
                and merged_manifest.get("public_export") is False
                and merged_manifest.get("public_export_allowed") is False
                and merged_manifest.get("license_status") == "review")
    audit.check("merged.base_snapshot_bound",
                merged_manifest.get("base_snapshot_build_id") == build_id,
                {"base_snapshot_build_id":
                 merged_manifest.get("base_snapshot_build_id")})
    registry_canonical_sha = sha256_text(json.dumps(
        registry, ensure_ascii=False, sort_keys=True))
    audit.check("merged.manifest_bindings",
                merged_manifest.get("canonical_input_sha256") == canonical_sha
                and merged_manifest.get("canonical_record_count")
                == sum(family_counts.values())
                and merged_manifest.get("evidence_sha256")
                == evidence.get("evidence_sha256")
                and merged_manifest.get("registry_sha256")
                == registry_canonical_sha
                and merged_manifest.get("approved_mapping_count") == len(active)
                and merged_manifest.get("source_snapshots")
                == evidence.get("source_snapshots"),
                {"registry_canonical_json_sha256": registry_canonical_sha})
    verify_data_files(audit, merged_manifest, merged_dir, "merged")
    merged_ids: set[str] = set()
    merged_family: Counter = Counter()
    merged_sing_labels: set[str] = set()
    merged_gate_bad = 0
    with (merged_dir / "merged-canonical.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            merged_ids.add(record["canonical_id"])
            merged_family[record["source_family"]] += 1
            if record.get("public_export_allowed") is not False:
                merged_gate_bad += 1
            if record["source_family"] == SING_FAMILY:
                merged_sing_labels.add(record["target_label"])
    dropped = sum(family_counts.values()) - len(merged_ids)
    audit.check(
        "merged.record_level_identity",
        merged_ids == canonical_ids - approved_sing_ids
        and len(approved_sing_ids) == dropped
        and merged_sing_labels == pending_labels
        and merged_gate_bad == 0,
        {"canonical": sum(family_counts.values()),
         "dropped_approved_sing": dropped,
         "merged": len(merged_ids),
         "merged_by_family": dict(sorted(merged_family.items())),
         "retained_sing_labels": len(merged_sing_labels),
         "meaning": "merged = canonical - sing records under approved "
                    "mappings; retained sing = pending scope only, "
                    "internal/review, never public"})
    audit.check("merged.manifest_counts",
                merged_manifest.get("merged_record_count") == len(merged_ids)
                and merged_manifest.get("dropped_sing_record_count") == dropped
                and merged_manifest.get("merged_record_counts_by_family")
                == dict(sorted(merged_family.items())))

    # ---- Public summaries: summary-only, no pending detail --------------
    if public_summaries_dir is not None:
        leak_files = []
        summary_counts_ok = True
        for path in sorted(public_summaries_dir.glob("*.json")):
            text = path.read_text(encoding="utf-8")
            doc = json.loads(text)
            if doc.get("summary_only") is not True:
                summary_counts_ok = False
            # A pending label appearing as a JSON string value in a public
            # summary is detail leakage (batch ids/hashes are fine).
            values = set(re.findall(r'"([^"]+)"', text))
            if values & pending_labels:
                leak_files.append(path.name)
        audit.check("public_summaries.summary_only_no_pending_detail",
                    summary_counts_ok and not leak_files,
                    {"files": sorted(p.name for p in
                                     public_summaries_dir.glob("*.json")),
                     "leak_files": leak_files})

    # ---- Database -> Rules: internal client products --------------------
    rules_summary: dict[str, Any] = {}
    if rules_internal_root is not None:
        for client in ("mihomo", "sing-box", "egern"):
            client_dir = rules_internal_root / client
            product = load_json(client_dir / "product-manifest.json")
            attribution = load_json(client_dir / "attribution.json")
            accounting = product.get("accounting", {})
            files_bad = []
            for entry in product.get("files", []):
                path = client_dir / entry["path"]
                if not path.is_file() or sha256_file(path) != entry["sha256"] \
                        or path.stat().st_size != entry["size_bytes"]:
                    files_bad.append(entry["path"])
            ok = (
                product.get("public_export") is False
                and product.get("build_id") == build_id
                and product.get("snapshot_manifest_sha256")
                == base_manifest_sha
                and sha256_file(client_dir / "snapshot-manifest.json")
                == base_manifest_sha
                and product.get("file_count") == len(product.get("files", []))
                and not files_bad
                and accounting.get("input_records")
                == accounting.get("rendered_records", 0)
                + accounting.get("unsupported_records", 0)
                + accounting.get("excluded_records", 0)
                and attribution.get("build_id") == build_id
                and attribution.get("public_export") is False
                and {s["source_id"] for s in attribution.get("sources", [])}
                == set(ALLOWED_PUBLIC_SOURCES)
                and all(s.get("license_status") == "approved"
                        for s in attribution.get("sources", [])))
            rules_summary[client] = {
                "file_count": product.get("file_count"),
                "total_values": product.get("total_values"),
                "accounting": accounting,
                "product_manifest_sha256": sha256_file(
                    client_dir / "product-manifest.json"),
                "files_verified": len(product.get("files", [])),
                "files_bad": files_bad[:5],
            }
            audit.check(f"rules.{client}_bound_to_base_snapshot", ok,
                        rules_summary[client])

    report = {
        "schema_version": "1.0.0",
        "kind": "cross-repo-reconciliation-audit",
        "summary_only": True,
        "public_export": False,
        "license_status": "review",
        "conclusion": "pass" if not audit.errors else "FAIL",
        "version_correspondence": {
            "base_snapshot_build_id": build_id,
            "base_snapshot_manifest_sha256": base_manifest_sha,
            "source_repository": base_manifest.get("source_repository"),
            "database_repository": base_manifest.get("database_repository"),
            "upstream_sources": [
                {"source_id": s["source_id"],
                 "upstream_repository": s.get("upstream_repository"),
                 "upstream_commit": s.get("upstream_commit"),
                 "license": s.get("license"),
                 "license_status": s.get("license_status")}
                for s in sorted(base_manifest.get("sources", []),
                                key=lambda x: x["source_id"])],
            "merged_source_snapshots": merged_manifest.get("source_snapshots"),
            "canonical_full_sha256": canonical_sha,
            "evidence_sha256": evidence.get("evidence_sha256"),
            "evidence_file_sha256": sha256_file(evidence_path),
            "registry_file_sha256": sha256_file(registry_path),
            "registry_canonical_json_sha256": registry_canonical_sha,
            "alias_file_sha256": sha256_file(alias_path),
            "merged_manifest_sha256": sha256_file(
                merged_dir / "manifest.json"),
        },
        "approval_scope": {
            "active": len(active),
            "active_batches": [
                {"batch_id": b["batch_id"],
                 "item_count": len(b.get("items", [])),
                 "items_sha256": b.get("items_sha256")}
                for b in active_batches],
            "pending": len(pending_keys),
            "pending_by_class": dict(sorted(Counter(
                i["review_class"] for i in pending_items).items())),
            "license_status": "review",
            "public_export_allowed": False,
        },
        "record_reconciliation": {
            "canonical_total": sum(family_counts.values()),
            "canonical_by_family": dict(sorted(family_counts.items())),
            "dropped_approved_sing_records": dropped,
            "merged_total": len(merged_ids),
            "merged_by_family": dict(sorted(merged_family.items())),
            "retained_pending_sing_labels": len(merged_sing_labels),
        },
        "rules_products": rules_summary,
        "checks": audit.checks,
        "errors": audit.errors,
    }
    if correspondence is not None:
        mismatched = []
        for key, expected in correspondence.get("expect", {}).items():
            actual: Any = report
            for part in key.split("."):
                actual = actual.get(part) if isinstance(actual, dict) else None
            if actual != expected:
                mismatched.append(key)
        audit.check("correspondence.expected_values_match", not mismatched,
                    {"mismatched_keys": mismatched})
        report["checks"] = audit.checks
        report["errors"] = audit.errors
        report["conclusion"] = "pass" if not audit.errors else "FAIL"
    # Stash label sets for the reverse-scan gate without emitting them.
    report["_pending_labels"] = pending_labels
    report["_v2fly_labels"] = set(v2_base)
    report["_build_id"] = build_id
    report["_base_manifest_sha256"] = base_manifest_sha
    return report


_INTERNAL_PATH_MARKERS = (
    "/home/", "hidden_files", "workspace/goals", "INTERNAL ONLY",
    "internal-production", "geosite-merged-internal", "merged-canonical",
)
_SING_MARKERS = (
    "SagerNet/sing-geosite", "geosite.sagernet", "sing-geosite-stable",
    "sing-geosite-unstable",
)
_REVIEW_RE = re.compile(
    r'"license_status"\s*:\s*"(review|restricted|blocked)"'
    r'|license_status\s*=\s*(review|restricted|blocked)')
_PUBLIC_CLOSED_RE = re.compile(
    r'"public_export(_allowed)?"\s*:\s*false|public_export=false')


def scan_public_candidate(root: Path, pending_labels: set[str],
                          v2fly_labels: set[str], expected_build_id: str,
                          expected_snapshot_manifest_sha256: str,
                          authorized: bool) -> dict:
    """Reverse-scan gate for a would-be public product tree.

    Rejects (fail-closed) on: no explicit public-export authorization,
    pending-mapping leakage, sing/review provenance, internal paths or
    markers, missing/inconsistent attribution, and missing/inconsistent
    manifest binding. A pending label that is also a v2fly base label may
    legitimately appear as a v2fly category name; it is rejected only with
    sing/mapping context on the same line, or as structured mapping detail.
    Pending labels with no v2fly counterpart are rejected on any whole-token
    occurrence. Violation details are counts/categories only, never labels.
    """
    violations: Counter = Counter()
    if not authorized:
        violations["unauthorized_public_export"] += 1
    pending_only = {label.split("@", 1)[0] for label in pending_labels} \
        - v2fly_labels

    pending_only_bytes = {label.encode() for label in pending_only}
    pending_bytes = {label.encode() for label in pending_labels}
    token_re = re.compile(rb"[A-Za-z0-9@!_-]+")
    files_scanned = 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        files_scanned += 1
        rel = str(path.relative_to(root))
        if path.stem in pending_only and "geosite" in rel:
            violations["pending_label_filename"] += 1
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue  # binary product; manifest hash check covers identity
        for marker in _INTERNAL_PATH_MARKERS:
            if marker in text:
                violations[f"internal_marker:{marker}"] += 1
        for marker in _SING_MARKERS:
            if marker in text:
                violations["sing_provenance"] += 1
        if _REVIEW_RE.search(text):
            violations["review_license_status"] += 1
        if _PUBLIC_CLOSED_RE.search(text):
            violations["public_export_closed_marker"] += 1
        if '"sing_source_label"' in text or '"mapping_decision"' in text:
            violations["mapping_detail"] += 1
        tokens = set(token_re.findall(raw))
        if tokens & pending_only_bytes:
            violations["pending_label_content"] += 1
        elif tokens & pending_bytes:
            # Pending label overlapping a v2fly name: reject only with
            # sing/mapping context on a matching line.
            context_tokens = {b"sing-geosite", b"sagernet", b"sing_source_label",
                              b"mapping", b"alias", b"pending"}
            pending_lower = {label.lower() for label in pending_bytes}
            for line in raw.splitlines():
                line_tokens = set(token_re.findall(line.lower()))
                if line_tokens & pending_lower and line_tokens & context_tokens:
                    violations["pending_label_mapping_context"] += 1
                    break
    # Attribution gate.
    attribution_path = root / "attribution.json"
    if not attribution_path.is_file():
        violations["attribution_missing"] += 1
    else:
        try:
            attribution = load_json(attribution_path)
            sources = attribution.get("sources", [])
            if attribution.get("build_id") != expected_build_id:
                violations["attribution_build_id_mismatch"] += 1
            if not sources or any(
                    s.get("source_id") not in ALLOWED_PUBLIC_SOURCES
                    or s.get("license_status") != "approved"
                    or s.get("license")
                    != ALLOWED_PUBLIC_SOURCES.get(s.get("source_id"))
                    for s in sources):
                violations["attribution_source_not_approved"] += 1
        except (ValueError, OSError):
            violations["attribution_unreadable"] += 1
    # Manifest gate.
    manifest_path = next((root / name for name in
                          ("product-manifest.json", "manifest.json")
                          if (root / name).is_file()), None)
    if manifest_path is None:
        violations["manifest_missing"] += 1
    else:
        try:
            manifest = load_json(manifest_path)
            if manifest.get("build_id") != expected_build_id:
                violations["manifest_build_id_mismatch"] += 1
            if manifest.get("snapshot_manifest_sha256") \
                    != expected_snapshot_manifest_sha256:
                violations["manifest_snapshot_hash_mismatch"] += 1
            if manifest.get("public_export") is not True:
                violations["manifest_public_export_not_true"] += 1
            for entry in manifest.get("files", []):
                path = root / entry["path"]
                if not path.is_file() \
                        or sha256_file(path) != entry.get("sha256"):
                    violations["manifest_file_hash_mismatch"] += 1
                    break
        except (ValueError, OSError):
            violations["manifest_unreadable"] += 1
    return {
        "candidate": root.name,
        "files_scanned": files_scanned,
        "authorized": authorized,
        "decision": "reject" if violations else "accept",
        "violations": dict(sorted(violations.items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-snapshot-dir", type=Path, required=True)
    parser.add_argument("--merged-snapshot-dir", type=Path, required=True)
    parser.add_argument("--canonical-full", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--alias", type=Path, required=True)
    parser.add_argument("--public-summaries-dir", type=Path, default=None)
    parser.add_argument("--rules-internal-root", type=Path, default=None)
    parser.add_argument("--correspondence", type=Path, default=None,
                        help="JSON with an 'expect' map of dotted report "
                             "keys to expected summary values")
    parser.add_argument("--scan-public-candidate", type=Path, action="append",
                        default=[], help="tree to reverse-scan as a would-be "
                                         "public product (repeatable)")
    parser.add_argument("--public-export-authorized", action="store_true",
                        help="explicit user authorization for public export; "
                             "without it every candidate is rejected")
    parser.add_argument("--output", type=Path, default=None,
                        help="write the summary-only report JSON here")
    args = parser.parse_args(argv)
    try:
        correspondence = load_json(args.correspondence) \
            if args.correspondence else None
        report = audit_all(
            args.base_snapshot_dir, args.merged_snapshot_dir,
            args.canonical_full, args.evidence, args.registry, args.alias,
            public_summaries_dir=args.public_summaries_dir,
            rules_internal_root=args.rules_internal_root,
            correspondence=correspondence)
        pending_labels = report.pop("_pending_labels")
        v2fly_labels = report.pop("_v2fly_labels")
        build_id = report.pop("_build_id")
        base_manifest_sha = report.pop("_base_manifest_sha256")
        report["public_candidate_scans"] = [
            scan_public_candidate(
                candidate, pending_labels, v2fly_labels, build_id,
                base_manifest_sha,
                authorized=args.public_export_authorized)
            for candidate in args.scan_public_candidate]
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["conclusion"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
