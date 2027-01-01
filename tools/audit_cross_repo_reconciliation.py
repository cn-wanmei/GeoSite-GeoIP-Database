#!/usr/bin/env python3
"""Cross-repository version correspondence + record-level reconciliation audit.

ChatGPT forced-audit item 1 (2027-01-01). Establishes and verifies the
Source -> Database -> Rules version correspondence and reconciles, at record
level, the internal-production snapshot, the full v2fly+sing canonical, the
semantic-signature/2 evidence, the append-only approval registry, the merged
internal snapshot and the Rules internal client products. It also provides
the reverse-scan gate that must reject any public candidate tree containing
pending-mapping / sing-review / unauthorized / internal-path / attribution /
manifest inconsistencies.

Fail-closed: any mismatch is an error and the exit code is 2. The report is
summary-only (counts, hashes, batch ids); per-item mapping detail, pending
labels and record values are never emitted, so the report may live in the
public tree. Public export stays closed: this tool never authorizes it, and
the public-candidate scan rejects unless an explicit authorization flag is
given *and* every other gate passes.

All counts are derived dynamically from the registry / evidence / manifests
under audit; no active/pending/merged total is hard-coded as a gate.
Merged identity (verified below, not assumed):
  merged = canonical-full
           - sing records dropped under the active approved mappings
  retained sing records = exactly the pending scope (candidates minus
  active), internal-only, license review, public_export=false, and must
  never enter a public product.

Approval scope is proven per approval_class, recomputed from the canonical
records (never trusted from registry/evidence claims alone):
  exact-set              semantic-signature/2 sets equal;
  attribute-subset       sing semantic set is a true subset of v2fly;
  matcher-equal-residual raw typed matcher sets equal (a leading-dot-only
                         difference does NOT qualify) and every sing record
                         is residual-dominated by a v2fly record with the
                         same matcher (v2fly residual attributes are a
                         superset; sing-superset / incomparable residual
                         direction fails), semantic sets not already equal;
  matcher-subset-small   sing matcher set, after leading-dot normalization
                         of domain_suffix values, is a true subset of the
                         normalized v2fly matcher set with
                         1 <= norm_v2fly_only <= 20 and norm_v2fly_only
                         <= 5% of the normalized v2fly matcher count, every
                         v2fly-only matcher is already host-covered by the
                         sing set (overlap proof, uncovered=0; tightened
                         2027-01-02), and the same residual-domination
                         direction holds under normalized matcher matching;
  leading-dot-single-label (P2, canonical-leading-dot/1) normalized matcher
                         sets equal, 1..8 leading-dot domain_suffix rules,
                         all roots single-label, leading-dot rules a
                         minority (<50%) of the label, residual domination
                         under normalized matching; only host delta is the
                         bare single-label root(s). All-leading-dot TLD-set
                         labels never qualify.
Any other approval_class, a batch/item approval_class disagreement, or an
approved item whose class proof does not recompute (including disjoint
items with no proven class) fails the audit. Legacy batches without an
approval_class are inferred only as exact-set / attribute-subset from the
evidence proof shape; they can never silently become a matcher class.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from version_correspondence import (CONTRACT_VERSION, merged_build_id,
                                    validate_block)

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


APPROVAL_CLASSES = (
    "exact-set", "attribute-subset",
    "matcher-equal-residual", "matcher-subset-small",
    "leading-dot-single-label",
)
LEADING_DOT_MAX = 8
# matcher-subset-small bounds (user-approved small tier): the normalized
# v2fly-only matcher count must be at most 20 and at most 5% of the
# normalized v2fly matcher set.
MATCHER_SUBSET_SMALL_MAX_ONLY = 20
MATCHER_SUBSET_SMALL_MAX_ONLY_PERCENT = 5


def matcher_key(record: dict, normalized: bool = False) -> tuple:
    """Typed matcher identity. Normalization strips exactly one leading dot
    from a domain_suffix value (".example.com" -> "example.com"); it is used
    only where the approval class explicitly allows it."""
    value = record.get("matcher_value")
    if normalized and record.get("matcher_type") == "domain_suffix" \
            and isinstance(value, str) and value.startswith("."):
        value = value[1:]
    return (record.get("matcher_type"), value)


def residual_attributes(record: dict,
                        mapping_attribute: str | None) -> frozenset:
    """Attributes left after folding the mapping attribute, mirroring the
    semantic-signature/2 effective-attribute rule: effective =
    rule_attributes + {label_attribute}; the mapping attribute is removed
    only when present."""
    effective = set(record.get("rule_attributes") or [])
    if record.get("label_attribute"):
        effective.add(record["label_attribute"])
    if mapping_attribute is not None:
        effective.discard(mapping_attribute)
    return frozenset(effective)


def residual_direction_ok(v2_records: list[dict], sing_records: list[dict],
                          mapping_attribute: str | None,
                          normalized: bool = False) -> bool:
    """Every sing record must be dominated by a v2fly record with the same
    matcher (raw or normalized per class), the same logical_context/invert,
    and residual attributes that are a superset of the sing residual.
    Sing-superset or incomparable residuals therefore fail."""
    by_matcher: dict[tuple, list[dict]] = defaultdict(list)
    for record in v2_records:
        by_matcher[matcher_key(record, normalized)].append(record)
    for sing in sing_records:
        sing_residual = residual_attributes(sing, mapping_attribute)
        dominated = any(
            v2.get("logical_context", []) == sing.get("logical_context", [])
            and v2.get("invert", False) == sing.get("invert", False)
            and residual_attributes(v2, mapping_attribute) >= sing_residual
            for v2 in by_matcher.get(matcher_key(sing, normalized), []))
        if not dominated:
            return False
    return True


def _host_matches(host, matcher_type, value) -> bool:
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

def _matcher_covered(matcher, sing_matchers) -> bool:
    matcher_type, value = matcher
    if matcher in sing_matchers:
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
        return (("domain_suffix", "." + root) in sing_matchers
                and (("domain", root) in sing_matchers
                     or ("domain_suffix", root) in sing_matchers
                     or any(_host_matches(root, t, v)
                            for t, v in sing_matchers
                            if t in ("domain_keyword", "domain_regex"))))
    if matcher_type == "domain_keyword" and isinstance(value, str):
        return any(t == "domain_keyword" and isinstance(v, str) and v in value
                   for t, v in sing_matchers)
    return False

def _uncovered_v2fly_only(v2_records, sing_records) -> int:
    sing_matchers = {matcher_key(r) for r in sing_records}
    sing_norm = {matcher_key(r, normalized=True) for r in sing_records}
    originals = {}
    for r in v2_records:
        if matcher_key(r, normalized=True) not in sing_norm:
            originals[matcher_key(r, normalized=True)] = matcher_key(r)
    return sum(1 for m in originals.values()
               if not _matcher_covered(m, sing_matchers))

def approval_proof(approval_class: str | None, evidence_item: dict,
                   v2_semantics: set[str], sing_semantics: set[str],
                   v2_records: list[dict], sing_records: list[dict]) -> bool:
    """Recompute the machine proof for one approved item under its
    approval_class. v2_semantics/sing_semantics and the record lists are
    recomputed from canonical-full by the caller; evidence_item is used
    only for the mapping attribute and cross-checked counts elsewhere."""
    attr = evidence_item.get("attribute") \
        if evidence_item.get("mapping_type") \
        == "attribute-variant-to-base-label" else None
    if approval_class == "exact-set":
        return bool(v2_semantics) and v2_semantics == sing_semantics
    if approval_class == "attribute-subset":
        return bool(sing_semantics) and sing_semantics < v2_semantics
    if approval_class == "matcher-equal-residual":
        v2_matchers = {matcher_key(r) for r in v2_records}
        sing_matchers = {matcher_key(r) for r in sing_records}
        return (bool(sing_matchers)
                and v2_matchers == sing_matchers
                and v2_semantics != sing_semantics
                and residual_direction_ok(v2_records, sing_records, attr))
    if approval_class == "matcher-subset-small":
        v2_matchers = {matcher_key(r, normalized=True) for r in v2_records}
        sing_matchers = {matcher_key(r, normalized=True)
                         for r in sing_records}
        norm_v2fly_only = len(v2_matchers - sing_matchers)
        return (bool(sing_matchers)
                and sing_matchers < v2_matchers
                and 1 <= norm_v2fly_only <= MATCHER_SUBSET_SMALL_MAX_ONLY
                and norm_v2fly_only * 100
                <= MATCHER_SUBSET_SMALL_MAX_ONLY_PERCENT * len(v2_matchers)
                and _uncovered_v2fly_only(v2_records, sing_records) == 0
                and residual_direction_ok(v2_records, sing_records, attr,
                                          normalized=True))
    if approval_class == "leading-dot-single-label":
        v2_matchers = {matcher_key(r, normalized=True) for r in v2_records}
        sing_matchers = {matcher_key(r, normalized=True)
                         for r in sing_records}
        roots = {v[1:] for t, v in (matcher_key(r) for r in sing_records)
                 if t == "domain_suffix" and isinstance(v, str)
                 and v.startswith(".")}
        return (bool(sing_matchers)
                and v2_matchers == sing_matchers
                and v2_semantics != sing_semantics
                and 1 <= len(roots) <= LEADING_DOT_MAX
                and all("." not in r for r in roots)
                and len(roots) * 2 < len(sing_matchers)
                and residual_direction_ok(v2_records, sing_records, attr,
                                          normalized=True))
    return False


def resolve_approval_class(item: dict, evidence_item: dict | None) -> str | None:
    """Approval class declared on the item and/or its batch. A disagreement
    resolves to None (unprovable). Legacy items declaring no class are
    inferred only as exact-set / attribute-subset from the evidence shape;
    anything else (partial-unproven, disjoint) resolves to None and can
    never be approved without an explicit, proven class."""
    declared = {c for c in (item.get("approval_class"),
                            item.get("_batch_approval_class")) if c}
    if len(declared) > 1:
        return None
    if declared:
        return declared.pop()
    if evidence_item is None:
        return None
    if evidence_item.get("review_class") == "exact-set":
        return "exact-set"
    if evidence_item.get("review_class") == "partial-overlap" \
            and evidence_item.get("sing_only_count") == 0 \
            and evidence_item.get("exact_overlap_count") \
            == evidence_item.get("sing_rule_count") \
            and evidence_item.get("v2fly_rule_count", 0) \
            > evidence_item.get("sing_rule_count", 0):
        return "attribute-subset"
    return None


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


def safe_join(root: Path, rel: Any) -> Path | None:
    """Join a manifest-declared relative path under root, or None if it
    is absolute, traverses (".."/"."/empty/backslash components), or
    passes through a symlink component (including the final one) or
    resolves outside root. Manifest paths are untrusted input: a
    "../outside" entry with a matching hash must never verify."""
    if not isinstance(rel, str) or not rel or "\\" in rel or "\x00" in rel:
        return None
    parts = rel.split("/")
    if rel.startswith("/") or any(p in ("", ".", "..") for p in parts):
        return None
    path = Path(root)
    for part in parts:
        path = path / part
        if path.is_symlink():
            return None
    resolved_root = Path(root).resolve()
    resolved = path.resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        return None
    return path


def tree_files(root: Path) -> tuple[dict[str, Path], int, int]:
    """All regular files under root as {relative_posix: path}, plus
    counts of symlinks and non-regular entries. Symlinked directories
    are not descended into (their contents would escape both the scan
    and the manifest full-set check) and are counted as violations."""
    files: dict[str, Path] = {}
    symlinks = 0
    non_regular = 0
    root = Path(root)
    if root.is_symlink():
        return files, 1, 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        kept = []
        for name in dirnames:
            if (base / name).is_symlink():
                symlinks += 1
            else:
                kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = base / name
            if path.is_symlink():
                symlinks += 1
            elif not path.is_file():
                non_regular += 1
            else:
                files[path.relative_to(root).as_posix()] = path
    return files, symlinks, non_regular


def verify_data_files(audit: Audit, manifest: dict, root: Path,
                      label: str) -> None:
    bad = []
    listed = [entry.get("path") for entry in manifest.get("data_files", [])]
    if len(listed) != len(set(listed)):
        bad.append("duplicate_data_file_entries")
    for entry in manifest.get("data_files", []):
        path = safe_join(root, entry.get("path"))
        if path is None:
            bad.append(f"{entry.get('path')}:unsafe_path")
            continue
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
    # Full-set check: verifying only the listed files would let an
    # unlisted extra file (e.g. review data) ride along in the snapshot
    # tree. Only the manifest itself may be unlisted. Unlisted names are
    # reported as a count only (summary-only report).
    actual, symlinks, non_regular = tree_files(root)
    # licenses/ sidecars are part of the snapshot format (attribution
    # evidence), like the manifest itself; anything else unlisted fails.
    unlisted = {rel for rel in actual if rel not in set(listed)
                and rel != "manifest.json" and not rel.startswith("licenses/")}
    if unlisted:
        bad.append(f"unlisted_files:{len(unlisted)}")
    if symlinks:
        bad.append(f"symlink_entries:{symlinks}")
    if non_regular:
        bad.append(f"non_regular_entries:{non_regular}")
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
            item = dict(item, _batch_id=batch["batch_id"],
                        _batch_approval_class=batch.get("approval_class"))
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
    # Approved scope: resolve each active item's approval_class now; the
    # per-class machine proof itself is recomputed from canonical records
    # below (approval.scope_proven_by_approval_class). Counts are dynamic:
    # active/pending come from registry vs evidence, never hard-coded, so
    # approving a new batch automatically shrinks the pending set used by
    # the public-summary leak check and the reverse-scan gate.
    resolved_class = {key: resolve_approval_class(item, evidence_by_key.get(key))
                      for key, item in active.items()}
    active_by_class = Counter(c or "unresolved"
                              for c in resolved_class.values())
    audit.check("approval.active_items_unique",
                sum(len(b.get("items", [])) for b in active_batches)
                == len(active),
                {"active": len(active),
                 "active_batch_items": sum(
                     len(b.get("items", [])) for b in active_batches)})

    aliases = alias.get("aliases", [])
    alias_class_by_label = {a["sing_source_label"]: a.get("approval_class")
                            for a in aliases}
    audit.check("alias.matches_active_scope",
                alias.get("alias_count") == len(aliases) == len(active)
                and {a["sing_source_label"] for a in aliases} == approved_labels
                and all(a.get("mapping_decision") == "approved"
                        and a.get("license_status") == "review"
                        and a.get("public_export_allowed") is False
                        for a in aliases)
                # An alias declaring an approval_class must agree with the
                # registry-resolved class for that label.
                and all(alias_class_by_label.get(item["sing_source_label"])
                        in (None, resolved_class[key])
                        for key, item in active.items())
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
    # Recompute every candidate's semantic sets under /2 from the records,
    # and independently recompute the approval proof of every active item
    # under its approval_class (matcher equality/subset + residual
    # direction included). An approved disjoint/partial item whose class
    # proof does not recompute is a scope violation.
    mismatch = 0
    scope_bad_by_class: Counter = Counter()
    scope_proven = 0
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
        key = canon([item["mapping_type"], item["sing_source_label"],
                     item["v2fly_base_label"], item.get("attribute")])
        if key in active:
            approval_class = resolved_class.get(key)
            if approval_proof(approval_class, item, vk, sk,
                              v2_records, sing_records):
                scope_proven += 1
            else:
                scope_bad_by_class[approval_class or "unresolved"] += 1
    audit.check("canonical.evidence_recomputed_all_candidates",
                mismatch == 0,
                {"candidates": len(items), "mismatched": mismatch})
    # Active items with no evidence candidate can never be proven.
    scope_missing_evidence = len(set(active) - set(evidence_by_key))
    if scope_missing_evidence:
        scope_bad_by_class["missing-evidence"] += scope_missing_evidence
    audit.check("approval.scope_proven_by_approval_class",
                not scope_bad_by_class and scope_proven == len(active),
                {"active": len(active), "proven": scope_proven,
                 "active_by_approval_class":
                     dict(sorted(active_by_class.items())),
                 "bad_by_approval_class":
                     dict(sorted(scope_bad_by_class.items()))})

    # ---- Merged snapshot: dynamic record-level reconciliation ---------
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
    # version-correspondence/1: merged manifest must carry its own derived
    # build_id and a block binding the base snapshot manifest hash and the
    # Source/Database provenance commits (legacy merged manifests without
    # them fail closed; rebuild with the current builder).
    expected_merged_build_id = merged_build_id(
        build_id, canonical_sha, evidence.get("evidence_sha256"),
        registry_canonical_sha, len(active),
        merged_manifest.get("dropped_sing_record_count"),
        merged_manifest.get("merged_record_count"))
    merged_block_errors = validate_block(
        merged_manifest.get("version_correspondence"),
        artifact_kind="merged-snapshot",
        build_id=expected_merged_build_id,
        snapshot_manifest_sha256=base_manifest_sha,
        source_repository=base_manifest.get("source_repository"),
        database_repository=base_manifest.get("database_repository"))
    audit.check("merged.build_id_and_version_correspondence",
                merged_manifest.get("build_id")
                == expected_merged_build_id and not merged_block_errors,
                {"build_id": merged_manifest.get("build_id"),
                 "contract_version": CONTRACT_VERSION,
                 "errors": merged_block_errors})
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

    # ---- Public summaries: summary-only, no pending detail, and every
    # count / class count / evidence SHA a summary claims must match the
    # recomputation above (a stale or fabricated summary must not pass
    # on summary_only=true alone). Recursive; non-JSON files are scanned
    # for pending labels too, and unparseable JSON fails closed.
    if public_summaries_dir is not None:
        expected_summary = {
            "approval_scope": {
                "candidates": len(items),
                "active": len(active),
                "pending": len(pending_keys),
                "pending_by_class": dict(sorted(Counter(
                    i["review_class"] for i in pending_items).items())),
                "active_by_approval_class": dict(sorted(
                    active_by_class.items())),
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
            "version_correspondence": {
                "base_snapshot_build_id": build_id,
                "base_snapshot_manifest_sha256": base_manifest_sha,
                "canonical_full_sha256": canonical_sha,
                "evidence_sha256": evidence.get("evidence_sha256"),
                "evidence_file_sha256": sha256_file(evidence_path),
                "registry_file_sha256": sha256_file(registry_path),
                "registry_canonical_json_sha256": registry_canonical_sha,
                "alias_file_sha256": sha256_file(alias_path),
                "merged_manifest_sha256": sha256_file(
                    merged_dir / "manifest.json"),
                "merged_build_id": merged_manifest.get("build_id"),
                "contract_version": CONTRACT_VERSION,
            },
        }
        expected_batches = [
            {"batch_id": b["batch_id"],
             "approval_class": b.get("approval_class"),
             "item_count": len(b.get("items", [])),
             "items_sha256": b.get("items_sha256")}
            for b in active_batches]
        leak_files = []
        summary_counts_ok = True
        summary_mismatches: list[str] = []
        summary_files, summary_symlinks, _ = tree_files(
            public_summaries_dir)
        if summary_symlinks:
            summary_counts_ok = False
            summary_mismatches.append("symlink_entries")
        for rel, path in sorted(summary_files.items()):
            raw = path.read_bytes()
            # Pending-label scan on raw bytes (also catches non-UTF-8).
            tokens = set(re.findall(rb"[A-Za-z0-9@!_-]+", raw))
            if tokens & {label.encode() for label in pending_labels}:
                leak_files.append(rel)
            if not rel.endswith(".json"):
                continue
            try:
                doc = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                summary_counts_ok = False
                summary_mismatches.append(f"{rel}:unparseable")
                continue
            if not isinstance(doc, dict) \
                    or doc.get("summary_only") is not True:
                summary_counts_ok = False
                summary_mismatches.append(f"{rel}:not_summary_only")
                continue
            for section, expected in expected_summary.items():
                claimed = doc.get(section)
                if claimed is None:
                    continue
                if not isinstance(claimed, dict):
                    summary_counts_ok = False
                    summary_mismatches.append(f"{rel}:{section}")
                    continue
                for key, value in expected.items():
                    if key in claimed and claimed[key] != value:
                        summary_counts_ok = False
                        summary_mismatches.append(f"{rel}:{section}.{key}")
            claimed_batches = (doc.get("approval_scope") or {}).get(
                "active_batches")
            if claimed_batches is not None:
                def _batch_key(b):
                    return (b.get("batch_id"), b.get("item_count"),
                            b.get("items_sha256"))
                if not isinstance(claimed_batches, list) or \
                        sorted(map(_batch_key, claimed_batches)) != \
                        sorted(map(_batch_key, expected_batches)):
                    summary_counts_ok = False
                    summary_mismatches.append(
                        f"{rel}:approval_scope.active_batches")
            expect = doc.get("expect")
            if isinstance(expect, dict):
                flat = {f"{section}.{key}": value
                        for section, values in expected_summary.items()
                        for key, value in values.items()}
                for key, value in expect.items():
                    if key in flat and flat[key] != value:
                        summary_counts_ok = False
                        summary_mismatches.append(f"{rel}:expect.{key}")
        audit.check("public_summaries.summary_only_no_pending_detail",
                    summary_counts_ok and not leak_files,
                    {"files": sorted(summary_files),
                     "leak_files": leak_files,
                     "mismatches": summary_mismatches})

    # ---- Database -> Rules: internal client products --------------------
    rules_summary: dict[str, Any] = {}
    if rules_internal_root is not None:
        for client in ("mihomo", "sing-box", "egern"):
            client_dir = rules_internal_root / client
            product = load_json(client_dir / "product-manifest.json")
            attribution = load_json(client_dir / "attribution.json")
            accounting = product.get("accounting", {})
            files_bad = []
            listed = [e.get("path") for e in product.get("files", [])]
            if len(listed) != len(set(listed)):
                files_bad.append("duplicate_file_entries")
            for entry in product.get("files", []):
                path = safe_join(client_dir, entry.get("path"))
                if path is None or not path.is_file() \
                        or sha256_file(path) != entry.get("sha256") \
                        or path.stat().st_size != entry.get("size_bytes"):
                    files_bad.append(str(entry.get("path")))
            # Full-set: only known sidecars and licenses/ may be
            # unlisted; anything else is an unaudited extra file in the
            # client product. Names reported as a count only.
            actual, symlinks, non_regular = tree_files(client_dir)
            sidecars = {"product-manifest.json", "snapshot-manifest.json",
                        "unsupported-report.json", "INTERNAL_ONLY.txt",
                        "ATTRIBUTION.md", "attribution.json",
                        "internal-egern-manifest.json"}
            unlisted = {rel for rel in actual
                        if rel not in set(listed) and rel not in sidecars
                        and not rel.startswith("licenses/")}
            if unlisted:
                files_bad.append(f"unlisted_files:{len(unlisted)}")
            if symlinks:
                files_bad.append(f"symlink_entries:{symlinks}")
            if non_regular:
                files_bad.append(f"non_regular_entries:{non_regular}")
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
            # version-correspondence/1 for Rules products: a product
            # manifest embedding the block is validated strictly (Rules
            # commit + renderer_version required, snapshot binding must
            # match); a legacy manifest without the block is recorded as
            # a gap in the report, never silently treated as bound.
            product_block = product.get("version_correspondence")
            if product_block is None:
                block_status = "legacy-gap"
                block_errors = []
                rules_commit = None
                renderer_version = None
            else:
                block_errors = validate_block(
                    product_block, artifact_kind="rules-product",
                    build_id=build_id,
                    snapshot_manifest_sha256=base_manifest_sha,
                    source_repository=base_manifest.get(
                        "source_repository"),
                    database_repository=base_manifest.get(
                        "database_repository"))
                rules_repo = product_block.get("rules_repository") or {}
                if rules_repo.get("repository") != \
                        "cn-wanmei/GeoSite-GeoIP-Rules":
                    block_errors.append("rules_repository:mismatch")
                block_status = "bound" if not block_errors else "invalid"
                rules_commit = rules_repo.get("commit_sha")
                renderer_version = product_block.get("renderer_version")
            audit.check(
                f"rules.{client}.version_correspondence_recorded",
                block_status in ("bound", "legacy-gap"),
                {"status": block_status, "errors": block_errors,
                 "rules_commit": rules_commit,
                 "renderer_version": renderer_version})
            rules_summary[client] = {
                "version_correspondence": {
                    "status": block_status,
                    "rules_commit": rules_commit,
                    "renderer_version": renderer_version},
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
            "merged_build_id": merged_manifest.get("build_id"),
            "contract_version": CONTRACT_VERSION,
        },
        "approval_scope": {
            "candidates": len(items),
            "active": len(active),
            "active_by_approval_class": dict(sorted(active_by_class.items())),
            "active_batches": [
                {"batch_id": b["batch_id"],
                 "approval_class": b.get("approval_class"),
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
    rb'"license_status"\s*:\s*"(review|restricted|blocked)"'
    rb'|license_status\s*=\s*(review|restricted|blocked)')
_PUBLIC_CLOSED_RE = re.compile(
    rb'"public_export(_allowed)?"\s*:\s*false|public_export=false')


def scan_public_candidate(root: Path, pending_labels: set[str],
                          v2fly_labels: set[str], expected_build_id: str,
                          expected_snapshot_manifest_sha256: str,
                          authorized: bool) -> dict:
    """Reverse-scan gate for a would-be public product tree.

    Rejects (fail-closed) on: no explicit public-export authorization,
    pending-mapping leakage (byte-level, including non-UTF-8 binaries),
    sing/review provenance, internal paths or markers, symlinks,
    missing/inconsistent attribution (including attribution that does
    not itself authorize public export), and missing/inconsistent
    manifest binding (including unlisted extra files and unsafe
    "../"/absolute/symlinked manifest paths). A pending label that is also a v2fly base label may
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
    # Symlinks (file or directory) and non-regular entries are rejected
    # outright: a symlinked directory's contents would otherwise escape
    # the scan entirely, and a symlinked file ships content from outside
    # the candidate tree.
    actual_files, symlinks, non_regular = tree_files(root)
    if symlinks:
        violations["symlink_entries"] += symlinks
    if non_regular:
        violations["non_regular_entries"] += non_regular
    files_scanned = 0
    for rel, path in sorted(actual_files.items()):
        files_scanned += 1
        if path.stem in pending_only and "geosite" in rel:
            violations["pending_label_filename"] += 1
        # Byte-level scan for every file, including non-UTF-8 binaries:
        # a binary product (.dat/.mrs/.srs) embedding a pending label,
        # sing provenance or an internal path must not be skipped just
        # because it does not decode as UTF-8.
        raw = path.read_bytes()
        for marker in _INTERNAL_PATH_MARKERS:
            if marker.encode() in raw:
                violations[f"internal_marker:{marker}"] += 1
        for marker in _SING_MARKERS:
            if marker.encode() in raw:
                violations["sing_provenance"] += 1
        if _REVIEW_RE.search(raw):
            violations["review_license_status"] += 1
        if _PUBLIC_CLOSED_RE.search(raw):
            violations["public_export_closed_marker"] += 1
        if b'"sing_source_label"' in raw or b'"mapping_decision"' in raw:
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
    # Attribution gate: build binding, approved sources, and explicit
    # public authorization in the attribution itself (public_export=true,
    # no internal publication target). An attribution copied from an
    # internal product must not pass merely because its sources are
    # approved.
    attribution_path = root / "attribution.json"
    if attribution_path.is_symlink() or not attribution_path.is_file():
        violations["attribution_missing"] += 1
    else:
        try:
            attribution = load_json(attribution_path)
            sources = attribution.get("sources", [])
            if attribution.get("build_id") != expected_build_id:
                violations["attribution_build_id_mismatch"] += 1
            if attribution.get("public_export") is not True \
                    or attribution.get("public_export_allowed") is False \
                    or attribution.get("publication_target") \
                    not in (None, "public"):
                violations["attribution_public_export_not_authorized"] += 1
            source_ids = [s.get("source_id") for s in sources] \
                if isinstance(sources, list) else []
            if not sources or len(source_ids) != len(set(source_ids)) or any(
                    s.get("source_id") not in ALLOWED_PUBLIC_SOURCES
                    or s.get("license_status") != "approved"
                    or s.get("license")
                    != ALLOWED_PUBLIC_SOURCES.get(s.get("source_id"))
                    for s in sources):
                violations["attribution_source_not_approved"] += 1
        except (ValueError, OSError, AttributeError):
            violations["attribution_unreadable"] += 1
    # Manifest gate.
    manifest_path = next((root / name for name in
                          ("product-manifest.json", "manifest.json")
                          if (root / name).is_file()
                          and not (root / name).is_symlink()), None)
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
            manifest_sources = manifest.get("sources")
            if manifest_sources is not None and (
                    not isinstance(manifest_sources, list)
                    or any(s.get("source_id") not in ALLOWED_PUBLIC_SOURCES
                           or s.get("license_status") != "approved"
                           for s in manifest_sources)):
                violations["manifest_source_not_approved"] += 1
            entries = manifest.get("files")
            if not isinstance(entries, list) or not entries:
                violations["manifest_files_missing"] += 1
                entries = []
            listed = [e.get("path") if isinstance(e, dict) else None
                      for e in entries]
            if len(listed) != len(set(listed)):
                violations["manifest_duplicate_file_entries"] += 1
            if "file_count" in manifest \
                    and manifest["file_count"] != len(entries):
                violations["manifest_file_count_mismatch"] += 1
            for entry in entries:
                if not isinstance(entry, dict):
                    violations["manifest_file_hash_mismatch"] += 1
                    break
                # "../" / absolute / symlinked entries must never
                # verify against a file outside the candidate tree.
                path = safe_join(root, entry.get("path"))
                if path is None:
                    violations["manifest_unsafe_file_path"] += 1
                    break
                if not path.is_file() \
                        or sha256_file(path) != entry.get("sha256") \
                        or ("size_bytes" in entry
                            and path.stat().st_size != entry["size_bytes"]):
                    violations["manifest_file_hash_mismatch"] += 1
                    break
            # Full-set check: every file in the tree must be listed in
            # the manifest, except the manifest itself and attribution
            # sidecars. An unlisted extra file is unaudited content
            # riding along in a would-be public product (license files
            # must be listed too).
            allowed_unlisted = {manifest_path.name, "attribution.json",
                                "ATTRIBUTION.md"}
            unlisted = set(actual_files) - set(listed) - allowed_unlisted
            if unlisted:
                violations["manifest_unlisted_files"] += len(unlisted)
        except (ValueError, OSError, AttributeError):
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
