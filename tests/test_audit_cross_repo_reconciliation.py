#!/usr/bin/env python3
"""Tests for the cross-repo reconciliation audit + public reverse-scan gate.

Synthetic fixtures only; no real mapping detail is used. The default
fixture has 2 candidates (1 exact-set approved, 1 disjoint pending),
canonical 3 records, merged 2. Further fixtures exercise the per-
approval_class proofs (exact-set, attribute-subset, matcher-equal-
residual, matcher-subset-small) and dynamic active/pending/merged
counts. Deterministic and network-free.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import audit_cross_repo_reconciliation as audit_mod  # noqa: E402
import version_correspondence as vc_mod  # noqa: E402


def record(cid, family, label, value, attr=None, rule_attrs=None,
           matcher_type="domain_suffix"):
    return {
        "canonical_id": cid, "dataset_kind": "geosite",
        "source_family": family, "target_label": label,
        "matcher_type": matcher_type, "matcher_value": value,
        "label_attribute": attr, "rule_attributes": rule_attrs or [],
        "logical_context": [], "invert": False,
        "public_export_allowed": False,
        "provenance": {"fixture": True},
        "source_snapshots": [],
    }


def write_json(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def spec(label, v2, sing, approved=False, approval_class=None,
         placement="item"):
    """One candidate. v2/sing: lists of (value, opts) where opts may carry
    rule_attrs / attr / matcher_type. placement says where approval_class
    is declared: "item", "batch", "both" or "none" (legacy inference)."""
    return {"label": label, "v2": v2, "sing": sing, "approved": approved,
            "approval_class": approval_class, "placement": placement}


class Fixture:
    """Builds base/merged snapshots, evidence, registry and alias from a
    candidate spec list, deriving every count from the spec (mirroring the
    audit's dynamic-count requirement)."""

    def __init__(self, root: Path, candidates=None):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        v2f, singf = audit_mod.V2FLY_FAMILY, audit_mod.SING_FAMILY
        if candidates is None:
            candidates = [
                spec("alpha", [("a.example", {})], [("a.example", {})],
                     approved=True),  # legacy exact-set, no class declared
                spec("gamma-pending", [], [("g.example", {})]),
            ]
        self.records = []
        items = []
        approved_labels = set()
        for cand in candidates:
            label = cand["label"]
            v2_records, sing_records = [], []
            for i, (value, opts) in enumerate(cand["v2"]):
                rec = record(f"v-{label}-{i}", v2f, label, value,
                             attr=opts.get("attr"),
                             rule_attrs=opts.get("rule_attrs"),
                             matcher_type=opts.get("matcher_type",
                                                   "domain_suffix"))
                v2_records.append(rec)
            for i, (value, opts) in enumerate(cand["sing"]):
                rec = record(f"s-{label}-{i}", singf, label, value,
                             attr=opts.get("attr"),
                             rule_attrs=opts.get("rule_attrs"),
                             matcher_type=opts.get("matcher_type",
                                                   "domain_suffix"))
                sing_records.append(rec)
            self.records += v2_records + sing_records
            cand["_v2_records"], cand["_sing_records"] = v2_records, sing_records
            sem = audit_mod.semantic_v2
            vk = {sem(r, None) for r in v2_records}
            sk = {sem(r, None) for r in sing_records}
            overlap = vk & sk
            cls = ("exact-set" if vk == sk and vk else
                   "partial-overlap" if overlap else "disjoint")
            cand["_vk"], cand["_sk"] = vk, sk
            items.append({
                "mapping_type": "same-name-base-label",
                "sing_source_label": label, "v2fly_base_label": label,
                "attribute": None, "review_class": cls,
                "v2fly_rule_count": len(vk), "sing_rule_count": len(sk),
                "exact_overlap_count": len(overlap),
                "v2fly_only_count": len(vk - sk),
                "sing_only_count": len(sk - vk),
                "v2fly_semantic_sha256": audit_mod.digest_set(vk),
                "sing_semantic_sha256": audit_mod.digest_set(sk),
                "overlap_semantic_sha256": audit_mod.digest_set(overlap),
                "stable_unstable_consistent": True,
                "provenance_complete": True,
                "approval_status": "pending", "public_export_allowed": False,
            })
            if cand["approved"]:
                approved_labels.add(label)
        self.candidates = candidates
        self.items = items
        self.canonical = root / "canonical.jsonl"
        self.canonical.write_text(
            "".join(json.dumps(r, sort_keys=True) + "\n"
                    for r in self.records), encoding="utf-8")
        canonical_sha = audit_mod.sha256_file(self.canonical)

        from collections import Counter
        self.source_snapshots = [
            {"source_id": "geosite.sagernet.sing-geosite-stable",
             "upstream_repository": "SagerNet/sing-geosite",
             "upstream_commit": "5" * 40, "license": "GPL-3.0-or-later",
             "license_status": "review"},
            {"source_id": "geosite.v2fly.domain-list-community",
             "upstream_repository": "v2fly/domain-list-community",
             "upstream_commit": "a" * 40, "license": "MIT",
             "license_status": "approved"},
        ]
        evidence = {
            "schema_version": "1.0.0",
            "policy_version": "stage2-mapping-approval/1",
            "signature_version": "semantic-signature/2",
            "canonical_input_sha256": canonical_sha,
            "canonical_record_count": len(self.records),
            "source_snapshots": self.source_snapshots,
            "candidate_count": len(items),
            "review_class_counts": dict(sorted(
                Counter(i["review_class"] for i in items).items())),
            "items": items, "public_export_allowed": False,
        }
        evidence["evidence_sha256"] = audit_mod.sha256_text(audit_mod.canon({
            k: evidence[k] for k in ("policy_version", "signature_version",
                                     "canonical_input_sha256",
                                     "source_snapshots", "items")}))
        self.evidence = root / "evidence.json"
        write_json(self.evidence, evidence)
        self.evidence_doc = evidence

        # Registry: one batch per (approval_class, placement) group.
        batches = []
        groups: dict[tuple, list] = {}
        for cand, item in zip(candidates, items):
            if not cand["approved"]:
                continue
            batch_item = {
                "mapping_type": "same-name-base-label",
                "sing_source_label": cand["label"],
                "v2fly_base_label": cand["label"],
                "attribute": None, "rule_count": len(cand["_sk"]),
                "semantic_sha256": item["sing_semantic_sha256"],
                "sing_semantic_sha256": item["sing_semantic_sha256"],
                "v2fly_semantic_sha256": item["v2fly_semantic_sha256"],
            }
            if cand["approval_class"] and cand["placement"] in ("item", "both"):
                batch_item["approval_class"] = cand["approval_class"]
            key = (cand["approval_class"], cand["placement"])
            groups.setdefault(key, []).append(batch_item)
        for (approval_class, placement), batch_items in groups.items():
            batch = {
                "batch_id": f"fixture-{approval_class or 'legacy'}-{placement}",
                "decision": "approve",
                "signature_version": "semantic-signature/2",
                "evidence_sha256": evidence["evidence_sha256"],
                "canonical_input_sha256": canonical_sha,
                "license_status_at_approval": "review",
                "public_export_allowed": False,
                "items": batch_items,
                "items_sha256": audit_mod.sha256_text(
                    audit_mod.canon(batch_items)),
            }
            if approval_class and placement in ("batch", "both"):
                batch["approval_class"] = approval_class
            batches.append(batch)
        registry = {
            "schema_version": "1.0.0",
            "policy_version": "stage2-mapping-approval/1",
            "batches": batches,
            "public_export_allowed": False,
        }
        self.registry = root / "registry.json"
        write_json(self.registry, registry)
        self.registry_doc = registry

        aliases = []
        for cand, item in zip(candidates, items):
            if not cand["approved"]:
                continue
            entry = {
                "sing_source_label": cand["label"],
                "v2fly_base_label": cand["label"],
                "attribute": None, "mapping_type": "same-name-base-label",
                "mapping_batch_id": "fixture", "rule_count": len(cand["_sk"]),
                "semantic_sha256": item["sing_semantic_sha256"],
                "mapping_decision": "approved", "license_status": "review",
                "public_export_allowed": False,
            }
            if cand["approval_class"]:
                entry["approval_class"] = cand["approval_class"]
            aliases.append(entry)
        alias = {
            "schema_version": "1.0.0", "alias_count": len(aliases),
            "evidence_sha256": evidence["evidence_sha256"],
            "aliases": aliases,
            "license_status": "review", "public_export_allowed": False,
        }
        self.alias = root / "alias.json"
        write_json(self.alias, alias)

        # Base internal-production snapshot (v2fly + ipverse allowlist).
        self.base_dir = root / "base"
        self.base_dir.mkdir()
        sources = [
            {"source_id": sid, "upstream_repository": "fixture/" + sid,
             "upstream_commit": "b" * 40, "license": lic,
             "license_status": "approved"}
            for sid, lic in audit_mod.ALLOWED_PUBLIC_SOURCES.items()]
        v2_all = [r for r in self.records
                  if r["source_family"] == audit_mod.V2FLY_FAMILY]
        data = self.base_dir / "geosite" / "v2fly-canonical.jsonl"
        data.parent.mkdir()
        data.write_text("".join(
            json.dumps(r, sort_keys=True) + "\n" for r in v2_all),
            encoding="utf-8")
        write_json(self.base_dir / "manifest.json", {
            "schema_version": "1.0.0", "snapshot_kind": "internal-production",
            "build_id": "20270101-0000000000000001", "generated_at": "2027-01-01T00:00:00Z",
            "publication_target": "internal", "public_export": False,
            "source_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Source",
                                  "commit_sha": "c" * 40},
            "database_repository": {
                "repository": "cn-wanmei/GeoSite-GeoIP-Database",
                "commit_sha": "d" * 40},
            "sources": sources,
            "data_files": [{
                "path": "geosite/v2fly-canonical.jsonl",
                "role": "geosite-canonical",
                "source_id": "geosite.v2fly.domain-list-community",
                "record_count": len(v2_all), "size_bytes": data.stat().st_size,
                "sha256": audit_mod.sha256_file(data)}],
        })

        # Merged snapshot: canonical minus sing records under approved labels.
        self.merged_dir = root / "merged"
        self.merged_dir.mkdir()
        merged_records = [r for r in self.records
                          if not (r["source_family"] == audit_mod.SING_FAMILY
                                  and r["target_label"] in approved_labels)]
        dropped = len(self.records) - len(merged_records)
        merged_path = self.merged_dir / "merged-canonical.jsonl"
        merged_path.write_text("".join(
            json.dumps(r, sort_keys=True) + "\n" for r in merged_records),
            encoding="utf-8")
        alias_copy = self.merged_dir / "alias.json"
        alias_copy.write_bytes(self.alias.read_bytes())
        by_family = dict(sorted(Counter(
            r["source_family"] for r in merged_records).items()))
        registry_sha = audit_mod.sha256_text(json.dumps(
            registry, ensure_ascii=False, sort_keys=True))
        merged_build_id = vc_mod.merged_build_id(
            "20270101-0000000000000001", canonical_sha, evidence["evidence_sha256"],
            registry_sha, len(approved_labels), dropped,
            len(merged_records))
        write_json(self.merged_dir / "manifest.json", {
            "schema_version": "1.1.0",
            "build_id": merged_build_id,
            "version_correspondence": vc_mod.make_block(
                "merged-snapshot", merged_build_id,
                audit_mod.sha256_file(self.base_dir / "manifest.json"),
                source_repository={
                    "repository": "cn-wanmei/GeoSite-GeoIP-Source",
                    "commit_sha": "c" * 40},
                database_repository={
                    "repository": "cn-wanmei/GeoSite-GeoIP-Database",
                    "commit_sha": "d" * 40}),
            "snapshot_kind": "geosite-merged-internal",
            "policy_version": "stage2-mapping-approval/1",
            "base_snapshot_build_id": "20270101-0000000000000001",
            "canonical_input_sha256": canonical_sha,
            "canonical_record_count": len(self.records),
            "evidence_sha256": evidence["evidence_sha256"],
            "registry_sha256": registry_sha,
            "approved_mapping_count": len(approved_labels),
            "dropped_sing_record_count": dropped,
            "merged_record_count": len(merged_records),
            "merged_record_counts_by_family": by_family,
            "source_snapshots": self.source_snapshots,
            "data_files": [
                {"path": "merged-canonical.jsonl",
                 "role": "geosite-merged-canonical",
                 "record_count": len(merged_records),
                 "size_bytes": merged_path.stat().st_size,
                 "sha256": audit_mod.sha256_file(merged_path)},
                {"path": "alias.json", "role": "geosite-mapping-alias",
                 "record_count": len(aliases),
                 "size_bytes": alias_copy.stat().st_size,
                 "sha256": audit_mod.sha256_file(alias_copy)}],
            "license_status": "review", "public_export": False,
            "public_export_allowed": False,
        })

    def run_audit(self, **kwargs):
        return audit_mod.audit_all(
            self.base_dir, self.merged_dir, self.canonical, self.evidence,
            self.registry, self.alias, **kwargs)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_reconciliation_passes(self):
        report = self.fx.run_audit()
        self.assertEqual(report["conclusion"], "pass", report["errors"])
        self.assertEqual(report["approval_scope"]["active"], 1)
        self.assertEqual(report["approval_scope"]["pending"], 1)
        self.assertEqual(report["approval_scope"]["active_by_approval_class"],
                         {"exact-set": 1})
        rec = report["record_reconciliation"]
        self.assertEqual(
            (rec["canonical_total"], rec["dropped_approved_sing_records"],
             rec["merged_total"]), (3, 1, 2))

    def test_report_is_summary_only(self):
        report = self.fx.run_audit()
        for key in list(report):
            if key.startswith("_"):
                report.pop(key)
        text = json.dumps(report)
        self.assertNotIn("gamma-pending", text)
        self.assertNotIn("g.example", text)

    def test_tampered_merged_record_fails(self):
        path = self.fx.merged_dir / "merged-canonical.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        report = self.fx.run_audit()
        self.assertEqual(report["conclusion"], "FAIL")

    def test_approving_disjoint_item_fails_scope(self):
        registry = json.loads(self.fx.registry.read_text(encoding="utf-8"))
        item = dict(registry["batches"][0]["items"][0],
                    sing_source_label="gamma-pending",
                    v2fly_base_label="gamma-pending")
        registry["batches"][0]["items"].append(item)
        registry["batches"][0]["items_sha256"] = audit_mod.sha256_text(
            audit_mod.canon(registry["batches"][0]["items"]))
        write_json(self.fx.registry, registry)
        report = self.fx.run_audit()
        self.assertEqual(report["conclusion"], "FAIL")
        self.assertIn("approval.scope_proven_by_approval_class",
                      report["errors"])

    def test_correspondence_mismatch_fails(self):
        report = self.fx.run_audit(correspondence={
            "expect": {"approval_scope.active": 999}})
        self.assertEqual(report["conclusion"], "FAIL")


def matcher_values(prefix, count):
    return [(f"{prefix}{i}.example", {}) for i in range(count)]


class ApprovalClassTests(unittest.TestCase):
    """Per-approval_class proof recomputation + dynamic counts."""

    def run_fixture(self, candidates):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Fixture(Path(tmp.name), candidates).run_audit()

    def test_all_classes_approved_dynamic_counts(self):
        # exact-set (legacy, undeclared) + attribute-subset (item class) +
        # matcher-equal-residual (batch class; semantic-disjoint because
        # v2fly carries a residual attribute sing lacks) +
        # matcher-subset-small (item class; sing leading-dot normalized
        # true subset, norm_v2fly_only=1 of 20 = 5%) + 1 pending.
        subset_v2 = [("example", {})] + matcher_values("s", 39)
        subset_sing = [(".example", {})] + matcher_values("s", 37)
        report = self.run_fixture([
            spec("alpha", [("a.example", {})], [("a.example", {})],
                 approved=True),
            spec("subset", [("x.example", {}), ("y.example", {})],
                 [("x.example", {})], approved=True,
                 approval_class="attribute-subset"),
            spec("residual",
                 [("r.example", {"rule_attrs": ["cn"]}),
                  ("r2.example", {"rule_attrs": ["cn", "ads"]})],
                 [("r.example", {}),
                  ("r2.example", {"rule_attrs": ["ads"]})],
                 approved=True, approval_class="matcher-equal-residual",
                 placement="batch"),
            spec("small", subset_v2, subset_sing, approved=True,
                 approval_class="matcher-subset-small"),
            spec("gamma-pending", [], [("g.example", {})]),
        ])
        self.assertEqual(report["conclusion"], "pass", report["errors"])
        scope = report["approval_scope"]
        self.assertEqual((scope["candidates"], scope["active"],
                          scope["pending"]), (5, 4, 1))
        self.assertEqual(scope["active_by_approval_class"], {
            "attribute-subset": 1, "exact-set": 1,
            "matcher-equal-residual": 1, "matcher-subset-small": 1})
        rec = report["record_reconciliation"]
        # canonical 2+3+4+78+1=88; dropped sing 1+1+2+38=42; merged 46.
        self.assertEqual(
            (rec["canonical_total"], rec["dropped_approved_sing_records"],
             rec["merged_total"], rec["retained_pending_sing_labels"]),
            (88, 42, 46, 1))
        # Pending set for the reverse scan shrank dynamically to the one
        # unapproved label; approved labels are no longer pending.
        self.assertEqual(report["_pending_labels"], {"gamma-pending"})

    def test_matcher_equal_residual_leading_dot_only_fails(self):
        # P2 shape: matcher sets equal only after leading-dot
        # normalization -> raw matcher sets differ -> P1 proof must fail.
        report = self.run_fixture([
            spec("dotvariant", [("d.example", {})], [(".d.example", {})],
                 approved=True, approval_class="matcher-equal-residual"),
        ])
        self.assertEqual(report["conclusion"], "FAIL")
        self.assertIn("approval.scope_proven_by_approval_class",
                      report["errors"])

    def test_matcher_equal_residual_sing_superset_fails(self):
        # Residual direction reversed: sing carries an attribute v2fly
        # lacks -> approving would silently drop it -> proof must fail.
        report = self.run_fixture([
            spec("reversed", [("r.example", {})],
                 [("r.example", {"rule_attrs": ["cn"]})],
                 approved=True, approval_class="matcher-equal-residual"),
        ])
        self.assertEqual(report["conclusion"], "FAIL")
        self.assertIn("approval.scope_proven_by_approval_class",
                      report["errors"])

    def test_matcher_subset_small_over_percent_fails(self):
        # norm_v2fly_only=2 of 20 = 10% > 5% -> outside the small tier.
        report = self.run_fixture([
            spec("small", matcher_values("s", 20), matcher_values("s", 18),
                 approved=True, approval_class="matcher-subset-small"),
        ])
        self.assertEqual(report["conclusion"], "FAIL")
        self.assertIn("approval.scope_proven_by_approval_class",
                      report["errors"])

    def test_matcher_subset_small_sing_not_subset_fails(self):
        # Sing has a matcher v2fly lacks (bidirectional difference, P4
        # shape) -> subset proof must fail.
        sing = matcher_values("s", 19) + [("other.example", {})]
        report = self.run_fixture([
            spec("small", matcher_values("s", 20), sing,
                 approved=True, approval_class="matcher-subset-small"),
        ])
        self.assertEqual(report["conclusion"], "FAIL")

    def test_unknown_and_disagreeing_approval_class_fail(self):
        for candidates in (
            [spec("alpha", [("a.example", {})], [("a.example", {})],
                  approved=True, approval_class="made-up-class")],
            # item declares one class, batch another (placement="both"
            # would agree; simulate disagreement via two groups is not
            # possible in the builder, so use resolve directly below).
        ):
            report = self.run_fixture(candidates)
            self.assertEqual(report["conclusion"], "FAIL")
            self.assertIn("approval.scope_proven_by_approval_class",
                          report["errors"])
        item = {"approval_class": "matcher-equal-residual",
                "_batch_approval_class": "matcher-subset-small"}
        self.assertIsNone(audit_mod.resolve_approval_class(item, None))

    def test_subset_small_absolute_bound(self):
        # norm_v2fly_only=21 exceeds the <=20 cap even at 4.2% of 500.
        v2 = [record("vparent", audit_mod.V2FLY_FAMILY, "small", "example")]
        v2 += [record(f"v{i}", audit_mod.V2FLY_FAMILY, "small",
                      f"s{i}.example") for i in range(499)]
        sing = [record("sparent", audit_mod.SING_FAMILY, "small", ".example")]
        sing += [record(f"s{i}", audit_mod.SING_FAMILY, "small",
                        f"s{i}.example") for i in range(478)]
        ev = {"mapping_type": "same-name-base-label", "attribute": None}
        self.assertFalse(audit_mod.approval_proof(
            "matcher-subset-small", ev, set(), set(), v2, sing))
        sing.append(record("s478", audit_mod.SING_FAMILY, "small",
                           "s478.example"))
        self.assertTrue(audit_mod.approval_proof(
            "matcher-subset-small", ev, set(), set(), v2, sing))


class PublicScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.pending = {"gamma-pending", "alpha"}
        self.v2fly = {"alpha", "beta"}

    def tearDown(self):
        self.tmp.cleanup()

    def make_candidate(self, extra_files=None, authorized_manifest=True):
        candidate = self.root / "candidate"
        candidate.mkdir(exist_ok=True)
        payload = candidate / "geosite" / "alpha.yaml"
        payload.parent.mkdir(exist_ok=True)
        payload.write_text("payload:\n  - DOMAIN-SUFFIX,a.example\n",
                           encoding="utf-8")
        write_json(candidate / "attribution.json", {
            "build_id": "20270101-0000000000000001", "public_export": True,
            "sources": [{"source_id": "geosite.v2fly.domain-list-community",
                         "license": "MIT", "license_status": "approved"}]})
        write_json(candidate / "product-manifest.json", {
            "build_id": "20270101-0000000000000001",
            "snapshot_manifest_sha256": "e" * 64,
            "public_export": authorized_manifest,
            "files": [{"path": "geosite/alpha.yaml",
                       "sha256": audit_mod.sha256_file(payload)}]})
        for rel, text in (extra_files or {}).items():
            path = candidate / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return candidate

    def scan(self, candidate, authorized=True, pending=None):
        return audit_mod.scan_public_candidate(
            candidate, self.pending if pending is None else pending,
            self.v2fly, "20270101-0000000000000001", "e" * 64, authorized=authorized)

    def test_clean_authorized_candidate_accepted(self):
        result = self.scan(self.make_candidate())
        self.assertEqual(result["decision"], "accept", result)

    def test_pending_set_updates_dynamically_after_approval(self):
        # alpha approved in the fixture -> no longer pending -> a clean
        # candidate naming alpha as a v2fly category is accepted, while
        # the still-pending label is rejected.
        fx = Fixture(self.root / "fx")
        report = fx.run_audit()
        self.assertEqual(report["_pending_labels"], {"gamma-pending"})
        clean = self.scan(self.make_candidate(),
                          pending=report["_pending_labels"])
        self.assertEqual(clean["decision"], "accept", clean)
        leaky = self.make_candidate(
            {"geosite/gamma-pending.yaml": "payload:\n  - DOMAIN,g.example\n"})
        result = self.scan(leaky, pending=report["_pending_labels"])
        self.assertEqual(result["decision"], "reject")

    def test_unauthorized_always_rejected(self):
        result = self.scan(self.make_candidate(), authorized=False)
        self.assertEqual(result["decision"], "reject")
        self.assertIn("unauthorized_public_export", result["violations"])

    def test_pending_only_label_rejected(self):
        candidate = self.make_candidate(
            {"geosite/gamma-pending.yaml": "payload:\n  - DOMAIN,g.example\n"})
        result = self.scan(candidate)
        self.assertEqual(result["decision"], "reject")
        self.assertTrue(any(k.startswith("pending_label")
                            for k in result["violations"]))

    def test_sing_review_and_internal_path_rejected(self):
        candidate = self.make_candidate({"notes.txt":
            "source SagerNet/sing-geosite /home/user/hidden_files "
            '"license_status": "review"\n'})
        result = self.scan(candidate)
        self.assertEqual(result["decision"], "reject")
        for key in ("sing_provenance", "review_license_status"):
            self.assertIn(key, result["violations"])
        self.assertTrue(any(k.startswith("internal_marker")
                            for k in result["violations"]))

    def test_manifest_and_attribution_mismatch_rejected(self):
        candidate = self.make_candidate()
        manifest = json.loads(
            (candidate / "product-manifest.json").read_text(encoding="utf-8"))
        manifest["build_id"] = "other-build"
        write_json(candidate / "product-manifest.json", manifest)
        result = self.scan(candidate)
        self.assertIn("manifest_build_id_mismatch", result["violations"])

    def test_missing_attribution_rejected(self):
        candidate = self.make_candidate()
        (candidate / "attribution.json").unlink()
        result = self.scan(candidate)
        self.assertIn("attribution_missing", result["violations"])


class MaliciousCandidateTests(PublicScanTests):
    """Regression: reverse-scan gate must not be bypassable via binary
    payloads, unlisted files, unsafe manifest paths, symlinks, or an
    attribution that does not authorize public export."""

    def rewrite_manifest(self, candidate, mutate):
        manifest = json.loads(
            (candidate / "product-manifest.json").read_text(encoding="utf-8"))
        mutate(manifest)
        write_json(candidate / "product-manifest.json", manifest)
        return manifest

    def test_binary_non_utf8_pending_and_sing_rejected(self):
        candidate = self.make_candidate()
        blob = candidate / "geosite.dat"
        blob.write_bytes(b"\xff\xfe gamma-pending SagerNet/sing-geosite "
                         b"/home/user/hidden_files")
        self.rewrite_manifest(candidate, lambda m: m["files"].append(
            {"path": "geosite.dat",
             "sha256": audit_mod.sha256_file(blob)}))
        result = self.scan(candidate)
        self.assertEqual(result["decision"], "reject", result)
        self.assertIn("pending_label_content", result["violations"])
        self.assertIn("sing_provenance", result["violations"])

    def test_unlisted_extra_file_rejected(self):
        candidate = self.make_candidate({"extra.txt": "hello\n"})
        result = self.scan(candidate)
        self.assertEqual(result["decision"], "reject", result)
        self.assertIn("manifest_unlisted_files", result["violations"])

    def test_manifest_traversal_and_absolute_paths_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("outside\n", encoding="utf-8")
        for evil in ("../outside.txt", str(outside)):
            candidate = self.make_candidate()
            self.rewrite_manifest(candidate, lambda m, evil=evil: m.update(
                files=[{"path": evil,
                        "sha256": audit_mod.sha256_file(outside)}]))
            result = self.scan(candidate)
            self.assertEqual(result["decision"], "reject", (evil, result))
            self.assertIn("manifest_unsafe_file_path", result["violations"])

    def test_symlink_file_and_dir_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("clean\n", encoding="utf-8")
        candidate = self.make_candidate()
        (candidate / "link.txt").symlink_to(outside)
        self.rewrite_manifest(candidate, lambda m: m["files"].append(
            {"path": "link.txt",
             "sha256": audit_mod.sha256_file(outside)}))
        result = self.scan(candidate)
        self.assertEqual(result["decision"], "reject", result)
        self.assertIn("symlink_entries", result["violations"])
        # Symlinked directory: contents must not escape the scan.
        candidate2 = self.make_candidate()
        secret = self.root / "secret"
        secret.mkdir(exist_ok=True)
        (secret / "gamma-pending.yaml").write_text("x\n", encoding="utf-8")
        (candidate2 / "linked").symlink_to(secret, target_is_directory=True)
        result = self.scan(candidate2)
        self.assertEqual(result["decision"], "reject", result)
        self.assertIn("symlink_entries", result["violations"])

    def test_attribution_without_public_authorization_rejected(self):
        for mutate in (
                lambda a: a.pop("public_export"),
                lambda a: a.update(publication_target="internal")):
            candidate = self.make_candidate()
            attribution = json.loads(
                (candidate / "attribution.json").read_text(encoding="utf-8"))
            mutate(attribution)
            write_json(candidate / "attribution.json", attribution)
            result = self.scan(candidate)
            self.assertEqual(result["decision"], "reject", result)
            self.assertIn("attribution_public_export_not_authorized",
                          result["violations"])


class SummaryAndFullSetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.fx = Fixture(self.root / "fx")

    def tearDown(self):
        self.tmp.cleanup()

    def write_summary(self, doc):
        summaries = self.root / "summaries"
        summaries.mkdir(exist_ok=True)
        write_json(summaries / "audit-summary.json", doc)
        return summaries

    def test_summary_wrong_counts_and_evidence_sha_fails(self):
        summaries = self.write_summary({
            "summary_only": True,
            "approval_scope": {"active": 999, "pending": 0,
                               "pending_by_class": {}},
            "record_reconciliation": {"canonical_total": 999},
            "version_correspondence": {"evidence_sha256": "0" * 64}})
        report = self.fx.run_audit(public_summaries_dir=summaries)
        self.assertEqual(report["conclusion"], "FAIL", report["errors"])
        self.assertIn("public_summaries.summary_only_no_pending_detail",
                      report["errors"])

    def test_summary_correct_counts_and_evidence_sha_passes(self):
        summaries = self.write_summary({
            "summary_only": True,
            "approval_scope": {
                "active": 1, "pending": 1,
                "pending_by_class": {"disjoint": 1},
                "active_by_approval_class": {"exact-set": 1}},
            "record_reconciliation": {"canonical_total": 3,
                                      "merged_total": 2},
            "version_correspondence": {
                "evidence_sha256": self.fx.evidence_doc["evidence_sha256"]}})
        report = self.fx.run_audit(public_summaries_dir=summaries)
        self.assertEqual(report["conclusion"], "pass", report["errors"])

    def test_unlisted_extra_file_in_snapshot_fails(self):
        (self.fx.base_dir / "extra-review.jsonl").write_text(
            "{}\n", encoding="utf-8")
        report = self.fx.run_audit()
        self.assertEqual(report["conclusion"], "FAIL", report["errors"])
        self.assertIn("base.data_files_hash_size_count", report["errors"])

    def test_data_file_traversal_path_fails(self):
        outside = self.root / "outside.jsonl"
        outside.write_text("{}\n", encoding="utf-8")
        manifest_path = self.fx.base_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["data_files"] = [{
            "path": "../outside.jsonl", "role": "geosite-canonical",
            "source_id": "geosite.v2fly.domain-list-community",
            "record_count": 1, "size_bytes": outside.stat().st_size,
            "sha256": audit_mod.sha256_file(outside)}]
        write_json(manifest_path, manifest)
        report = self.fx.run_audit()
        self.assertEqual(report["conclusion"], "FAIL", report["errors"])
        self.assertIn("base.data_files_hash_size_count", report["errors"])


if __name__ == "__main__":
    unittest.main()
