#!/usr/bin/env python3
"""Tests for the cross-repo reconciliation audit + public reverse-scan gate.

Synthetic fixture: 2 candidates (1 exact-set approved, 1 disjoint pending),
canonical 4 records, merged 3. No real mapping detail is used. The fixture
is deterministic and network-free so CI failures are reproducible locally.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import audit_cross_repo_reconciliation as audit_mod  # noqa: E402


def record(cid, family, label, value, attr=None, rule_attrs=None):
    return {
        "canonical_id": cid, "dataset_kind": "geosite",
        "source_family": family, "target_label": label,
        "matcher_type": "domain_suffix", "matcher_value": value,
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


class Fixture:
    def __init__(self, root: Path):
        self.root = root
        v2, sing = audit_mod.V2FLY_FAMILY, audit_mod.SING_FAMILY
        self.records = [
            record("v1", v2, "alpha", "a.example"),
            record("s1", sing, "alpha", "a.example"),
            record("v2", v2, "beta", "b.example"),
            record("s2", sing, "gamma-pending", "g.example"),
        ]
        self.canonical = root / "canonical.jsonl"
        self.canonical.write_text(
            "".join(json.dumps(r, sort_keys=True) + "\n"
                    for r in self.records), encoding="utf-8")
        canonical_sha = audit_mod.sha256_file(self.canonical)

        def item(label, base, cls, vk, sk):
            overlap = vk & sk
            return {
                "mapping_type": "same-name-base-label",
                "sing_source_label": label, "v2fly_base_label": base,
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
            }

        sem = audit_mod.semantic_v2
        items = [
            item("alpha", "alpha", "exact-set",
                 {sem(self.records[0], None)}, {sem(self.records[1], None)}),
            item("gamma-pending", "gamma-pending", "disjoint",
                 set(), {sem(self.records[3], None)}),
        ]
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
            "canonical_record_count": 4,
            "source_snapshots": self.source_snapshots,
            "candidate_count": 2,
            "review_class_counts": {"disjoint": 1, "exact-set": 1},
            "items": items, "public_export_allowed": False,
        }
        evidence["evidence_sha256"] = audit_mod.sha256_text(audit_mod.canon({
            k: evidence[k] for k in ("policy_version", "signature_version",
                                     "canonical_input_sha256",
                                     "source_snapshots", "items")}))
        self.evidence = root / "evidence.json"
        write_json(self.evidence, evidence)
        self.evidence_doc = evidence

        batch_items = [{
            "mapping_type": "same-name-base-label",
            "sing_source_label": "alpha", "v2fly_base_label": "alpha",
            "attribute": None, "rule_count": 1,
            "semantic_sha256": items[0]["sing_semantic_sha256"],
            "sing_semantic_sha256": items[0]["sing_semantic_sha256"],
            "v2fly_semantic_sha256": items[0]["v2fly_semantic_sha256"],
        }]
        registry = {
            "schema_version": "1.0.0",
            "policy_version": "stage2-mapping-approval/1",
            "batches": [{
                "batch_id": "fixture-exact", "decision": "approve",
                "signature_version": "semantic-signature/2",
                "evidence_sha256": evidence["evidence_sha256"],
                "canonical_input_sha256": canonical_sha,
                "license_status_at_approval": "review",
                "public_export_allowed": False,
                "items": batch_items,
                "items_sha256": audit_mod.sha256_text(
                    audit_mod.canon(batch_items)),
            }],
            "public_export_allowed": False,
        }
        self.registry = root / "registry.json"
        write_json(self.registry, registry)
        self.registry_doc = registry

        alias = {
            "schema_version": "1.0.0", "alias_count": 1,
            "evidence_sha256": evidence["evidence_sha256"],
            "aliases": [{
                "sing_source_label": "alpha", "v2fly_base_label": "alpha",
                "attribute": None, "mapping_type": "same-name-base-label",
                "mapping_batch_id": "fixture-exact", "rule_count": 1,
                "semantic_sha256": items[0]["sing_semantic_sha256"],
                "mapping_decision": "approved", "license_status": "review",
                "public_export_allowed": False,
            }],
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
        data = self.base_dir / "geosite" / "v2fly-canonical.jsonl"
        data.parent.mkdir()
        data.write_text("".join(
            json.dumps(r, sort_keys=True) + "\n"
            for r in (self.records[0], self.records[2])), encoding="utf-8")
        write_json(self.base_dir / "manifest.json", {
            "schema_version": "1.0.0", "snapshot_kind": "internal-production",
            "build_id": "fixture-build-1", "generated_at": "2027-01-01T00:00:00Z",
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
                "record_count": 2, "size_bytes": data.stat().st_size,
                "sha256": audit_mod.sha256_file(data)}],
        })

        # Merged snapshot: canonical minus approved sing record s1.
        self.merged_dir = root / "merged"
        self.merged_dir.mkdir()
        merged_records = [r for r in self.records if r["canonical_id"] != "s1"]
        merged_path = self.merged_dir / "merged-canonical.jsonl"
        merged_path.write_text("".join(
            json.dumps(r, sort_keys=True) + "\n" for r in merged_records),
            encoding="utf-8")
        alias_copy = self.merged_dir / "alias.json"
        alias_copy.write_bytes(self.alias.read_bytes())
        write_json(self.merged_dir / "manifest.json", {
            "schema_version": "1.0.0",
            "snapshot_kind": "geosite-merged-internal",
            "policy_version": "stage2-mapping-approval/1",
            "base_snapshot_build_id": "fixture-build-1",
            "canonical_input_sha256": canonical_sha,
            "canonical_record_count": 4,
            "evidence_sha256": evidence["evidence_sha256"],
            "registry_sha256": audit_mod.sha256_text(json.dumps(
                registry, ensure_ascii=False, sort_keys=True)),
            "approved_mapping_count": 1, "dropped_sing_record_count": 1,
            "merged_record_count": 3,
            "merged_record_counts_by_family": {
                audit_mod.SING_FAMILY: 1, audit_mod.V2FLY_FAMILY: 2},
            "source_snapshots": self.source_snapshots,
            "data_files": [
                {"path": "merged-canonical.jsonl",
                 "role": "geosite-merged-canonical", "record_count": 3,
                 "size_bytes": merged_path.stat().st_size,
                 "sha256": audit_mod.sha256_file(merged_path)},
                {"path": "alias.json", "role": "geosite-mapping-alias",
                 "record_count": 1, "size_bytes": alias_copy.stat().st_size,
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
        rec = report["record_reconciliation"]
        self.assertEqual(
            (rec["canonical_total"], rec["dropped_approved_sing_records"],
             rec["merged_total"]), (4, 1, 3))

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
        self.assertIn("approval.scope_exact_or_proven_subset_only",
                      report["errors"])

    def test_correspondence_mismatch_fails(self):
        report = self.fx.run_audit(correspondence={
            "expect": {"approval_scope.active": 999}})
        self.assertEqual(report["conclusion"], "FAIL")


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
            "build_id": "fixture-build-1", "public_export": True,
            "sources": [{"source_id": "geosite.v2fly.domain-list-community",
                         "license": "MIT", "license_status": "approved"}]})
        write_json(candidate / "product-manifest.json", {
            "build_id": "fixture-build-1",
            "snapshot_manifest_sha256": "e" * 64,
            "public_export": authorized_manifest,
            "files": [{"path": "geosite/alpha.yaml",
                       "sha256": audit_mod.sha256_file(payload)}]})
        for rel, text in (extra_files or {}).items():
            path = candidate / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return candidate

    def scan(self, candidate, authorized=True):
        return audit_mod.scan_public_candidate(
            candidate, self.pending, self.v2fly, "fixture-build-1",
            "e" * 64, authorized=authorized)

    def test_clean_authorized_candidate_accepted(self):
        result = self.scan(self.make_candidate())
        self.assertEqual(result["decision"], "accept", result)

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


if __name__ == "__main__":
    unittest.main()
