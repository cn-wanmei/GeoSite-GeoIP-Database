#!/usr/bin/env python3
"""Tests for the independent classification audit + build_id unification.

Synthetic fixtures only. Covers: taxonomy partition (exact-set /
attribute-subset / P1 / P2 approvable+not / P3 approvable+expanding / P4),
no-misapproval / no-missed-approval gates, detail-path guard,
version-correspondence/1 derivation + validation + schema, and the
cross-repo audit's Rules product-manifest contract handling
(bound / legacy-gap / invalid).
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import audit_mapping_classification as cls_mod  # noqa: E402
import version_correspondence as vc_mod  # noqa: E402
from test_audit_cross_repo_reconciliation import Fixture, write_json  # noqa: E402

V2 = cls_mod.V2FLY_FAMILY
SING = cls_mod.SING_FAMILY
SOURCE_REPO = {"repository": "cn-wanmei/GeoSite-GeoIP-Source",
               "commit_sha": "c" * 40}
DATABASE_REPO = {"repository": "cn-wanmei/GeoSite-GeoIP-Database",
                 "commit_sha": "d" * 40}
RULES_REPO = {"repository": "cn-wanmei/GeoSite-GeoIP-Rules",
              "commit_sha": "e" * 40}


def record(cid, family, label, value, rule_attrs=None):
    return {"canonical_id": cid, "source_family": family,
            "target_label": label, "matcher_type": "domain_suffix",
            "matcher_value": value, "label_attribute": None,
            "rule_attributes": rule_attrs or [], "logical_context": [],
            "invert": False, "public_export_allowed": False}


def candidates():
    """(label, v2 values, sing values, v2 rule_attrs, approval_class)"""
    p3_v2 = ["example", "a.example"] + [f"f{i}.example" for i in range(18)]
    p3_sing = ["example"] + [f"f{i}.example" for i in range(18)]
    exp_v2 = ["a.example"] + [f"f{i}.other" for i in range(19)]
    exp_sing = [f"f{i}.other" for i in range(19)]
    return [
        ("exact", ["a.example"], ["a.example"], None, "exact-set"),
        ("subset", ["b.example", "c.example"], ["b.example"], None,
         "attribute-subset"),
        ("p1", ["d.example"], ["d.example"], ["ads"],
         "matcher-equal-residual"),
        ("p2ok", ["fox", "a.fox", "b.fox"], [".fox", "a.fox", "b.fox"],
         ["ads"], "leading-dot-single-label"),
        ("p2tld", ["cn", "com"], [".cn", ".com"], ["ads"], None),
        ("p3ok", p3_v2, p3_sing, ["ads"], "matcher-subset-small"),
        ("p3exp", exp_v2, exp_sing, ["ads"], None),
        ("p4", ["p.example"], ["q.example"], None, None),
    ]


def build_fixture(root: Path, approve_labels=None):
    records, items, batches = [], [], []
    for label, v2_values, sing_values, attrs, approval_class in candidates():
        v2_records = [record(f"v-{label}-{i}", V2, label, v, attrs)
                      for i, v in enumerate(v2_values)]
        sing_records = [record(f"s-{label}-{i}", SING, label, v)
                        for i, v in enumerate(sing_values)]
        records += v2_records + sing_records
        vk = {cls_mod.semantic_v2(r, None) for r in v2_records}
        sk = {cls_mod.semantic_v2(r, None) for r in sing_records}
        overlap = vk & sk
        items.append({
            "mapping_type": "same-name-base-label",
            "sing_source_label": label, "v2fly_base_label": label,
            "attribute": None,
            "review_class": ("exact-set" if vk == sk and vk else
                             "partial-overlap" if overlap else "disjoint"),
            "v2fly_rule_count": len(vk), "sing_rule_count": len(sk),
            "exact_overlap_count": len(overlap),
            "v2fly_only_count": len(vk - sk),
            "sing_only_count": len(sk - vk),
            "v2fly_semantic_sha256": cls_mod.digest_set(vk),
            "sing_semantic_sha256": cls_mod.digest_set(sk),
            "overlap_semantic_sha256": cls_mod.digest_set(overlap),
            "stable_unstable_consistent": True,
            "provenance_complete": True,
            "approval_status": "pending", "public_export_allowed": False})
        approved = approval_class is not None if approve_labels is None \
            else label in approve_labels
        if approved:
            batch_items = [{
                "mapping_type": "same-name-base-label",
                "sing_source_label": label, "v2fly_base_label": label,
                "attribute": None, "rule_count": len(sk),
                "semantic_sha256": cls_mod.digest_set(sk)}]
            batches.append({
                "batch_id": f"fixture-{label}", "decision": "approve",
                "approval_class": approval_class or "exact-set",
                "signature_version": "semantic-signature/2",
                "items": batch_items,
                "items_sha256": cls_mod.sha256_text(
                    cls_mod.canon(batch_items)),
                "public_export_allowed": False})
    canonical = root / "canonical.jsonl"
    canonical.write_text("".join(json.dumps(r, sort_keys=True) + "\n"
                                 for r in records), encoding="utf-8")
    evidence = {
        "schema_version": "1.0.0", "policy_version": "stage2-mapping-approval/1",
        "signature_version": "semantic-signature/2",
        "canonical_input_sha256": cls_mod.sha256_file(canonical),
        "canonical_record_count": len(records), "source_snapshots": [],
        "candidate_count": len(items),
        "review_class_counts": dict(sorted(
            Counter(i["review_class"] for i in items).items())),
        "items": items, "public_export_allowed": False}
    evidence["evidence_sha256"] = cls_mod.sha256_text(cls_mod.canon({
        k: evidence[k] for k in ("policy_version", "signature_version",
                                 "canonical_input_sha256",
                                 "source_snapshots", "items")}))
    registry = {"schema_version": "1.0.0", "batches": batches,
                "public_export_allowed": False}
    aliases = [{"sing_source_label": b["items"][0]["sing_source_label"],
                "v2fly_base_label": b["items"][0]["v2fly_base_label"],
                "attribute": None, "mapping_type": "same-name-base-label",
                "rule_count": b["items"][0]["rule_count"],
                "mapping_decision": "approved", "license_status": "review",
                "public_export_allowed": False} for b in batches]
    alias = {"schema_version": "1.0.0", "alias_count": len(aliases),
             "evidence_sha256": evidence["evidence_sha256"],
             "aliases": aliases, "license_status": "review",
             "public_export_allowed": False}
    classification = {
        "public_export_allowed": False,
        "evidence_sha256": evidence["evidence_sha256"],
        "items": [
            {"mapping_type": "same-name-base-label",
             "sing_source_label": label, "v2fly_base_label": label,
             "attribute": None, "classification": taxonomy,
             "p2p3_tier": tier}
            for label, taxonomy, tier in [
                ("p1", "P1", "approvable-matcher-equal-residual"),
                ("p2ok", "P2", "approvable-leading-dot-single-label"),
                ("p2tld", "P2", "not-approvable-all-leading-dot-tld-set"),
                ("p3ok", "P3", "approvable-matcher-subset-small-covered"),
                ("p3exp", "P3", "not-approvable-small-expanding"),
                ("p4", "P4", "permanent-separate")]]}
    return canonical, evidence, registry, alias, classification


class ClassificationAuditTests(unittest.TestCase):
    def run_audit(self, approve_labels=None):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = build_fixture(Path(tmp), approve_labels)
            return cls_mod.audit(fixture[0], fixture[1], fixture[2],
                                 fixture[3], fixture[4])

    def test_partition_and_scope_pass(self):
        summary, detail = self.run_audit()
        self.assertEqual(summary["conclusion"], "pass", summary["errors"])
        self.assertEqual(summary["taxonomy_counts"], {
            "P1": 1, "P2": 2, "P3": 2, "P4": 1,
            "attribute-subset": 1, "exact-set": 1})
        scope = summary["approval_scope"]
        self.assertEqual((scope["active"], scope["pending"]), (5, 3))
        self.assertEqual(scope["pending_by_taxonomy"],
                         {"P2": 1, "P3": 1, "P4": 1})
        self.assertEqual(len(detail), 8)

    def test_misapproving_p4_fails(self):
        summary, _ = self.run_audit(
            approve_labels={"exact", "subset", "p1", "p2ok", "p3ok", "p4"})
        self.assertEqual(summary["conclusion"], "FAIL")
        self.assertIn("approval.no_misapproval", summary["errors"])

    def test_missed_approvable_fails(self):
        summary, _ = self.run_audit(
            approve_labels={"exact", "subset", "p2ok", "p3ok"})
        self.assertEqual(summary["conclusion"], "FAIL")
        self.assertIn("approval.no_missed_or_extra_approval",
                      summary["errors"])

    def test_detail_under_reports_refused(self):
        code = cls_mod.main([
            "--canonical-full", "x", "--evidence", "x", "--registry", "x",
            "--alias", "x", "--output-detail", "reports/detail.json"])
        self.assertEqual(code, 2)


class VersionCorrespondenceTests(unittest.TestCase):
    def test_derive_deterministic_and_content_bound(self):
        first = vc_mod.merged_build_id("20270101-aaaa", "a" * 64, "b" * 64,
                                       "c" * 64, 10, 5, 100)
        again = vc_mod.merged_build_id("20270101-aaaa", "a" * 64, "b" * 64,
                                       "c" * 64, 10, 5, 100)
        drifted = vc_mod.merged_build_id("20270101-aaaa", "a" * 64,
                                         "b" * 64, "c" * 64, 11, 5, 100)
        self.assertEqual(first, again)
        self.assertNotEqual(first, drifted)
        self.assertRegex(first, r"^20270101-[0-9a-f]{16}$")

    def test_rules_product_block_valid(self):
        block = vc_mod.make_block(
            "rules-product", "20270101-" + "0" * 16, "f" * 64,
            source_repository=SOURCE_REPO,
            database_repository=DATABASE_REPO,
            rules_repository=RULES_REPO, renderer_version="mihomo v1.19.36")
        self.assertEqual(vc_mod.validate_block(
            block, artifact_kind="rules-product",
            build_id="20270101-" + "0" * 16,
            snapshot_manifest_sha256="f" * 64,
            source_repository=SOURCE_REPO,
            database_repository=DATABASE_REPO,
            rules_repository=RULES_REPO), [])

    def test_rules_product_missing_renderer_and_commit_fails(self):
        block = vc_mod.make_block("rules-product", "20270101-" + "0" * 16,
                                  "f" * 64)
        errors = vc_mod.validate_block(block, artifact_kind="rules-product")
        self.assertIn("rules_repository:missing", errors)
        self.assertIn("renderer_version:missing", errors)

    def test_snapshot_block_must_not_carry_renderer(self):
        block = vc_mod.make_block(
            "merged-snapshot", "20270101-" + "0" * 16, "f" * 64,
            source_repository=SOURCE_REPO,
            database_repository=DATABASE_REPO,
            rules_repository=RULES_REPO, renderer_version="x")
        self.assertIn("renderer_fields:must_be_null_for_snapshot",
                      vc_mod.validate_block(block))

    def test_schema_accepts_rules_and_merged_blocks(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schemas"
                             / "version-correspondence.schema.json")
                            .read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema)
        rules_block = vc_mod.make_block(
            "rules-product", "20270101-" + "0" * 16, "f" * 64,
            source_repository=SOURCE_REPO,
            database_repository=DATABASE_REPO,
            rules_repository=RULES_REPO, renderer_version="sing-box 1.14.13")
        merged_block = vc_mod.make_block(
            "merged-snapshot", "20270101-" + "1" * 16, "f" * 64,
            source_repository=SOURCE_REPO,
            database_repository=DATABASE_REPO)
        self.assertEqual(list(validator.iter_errors(rules_block)), [])
        self.assertEqual(list(validator.iter_errors(merged_block)), [])
        bad = dict(rules_block, renderer_version=None)
        self.assertNotEqual(list(validator.iter_errors(bad)), [])


class RulesProductContractAuditTests(unittest.TestCase):
    def build_rules_root(self, root: Path, fx: Fixture, block_mode: str):
        import audit_cross_repo_reconciliation as audit_mod
        base_sha = audit_mod.sha256_file(fx.base_dir / "manifest.json")
        for client in ("mihomo", "sing-box", "egern"):
            client_dir = root / client
            client_dir.mkdir(parents=True)
            product_file = client_dir / "rules.txt"
            product_file.write_text("example\n", encoding="utf-8")
            manifest = {
                "schema_version": "1.0.0", "kind": f"internal-{client}-output",
                "client": client, "public_export": False,
                "build_id": "20270101-0000000000000001",
                "snapshot_manifest_sha256": base_sha,
                "accounting": {"input_records": 1, "rendered_records": 1,
                               "unsupported_records": 0,
                               "excluded_records": 0},
                "file_count": 1, "total_values": 1,
                "files": [{"path": "rules.txt",
                           "size_bytes": product_file.stat().st_size,
                           "sha256": audit_mod.sha256_file(product_file)}]}
            if block_mode != "legacy":
                manifest["version_correspondence"] = vc_mod.make_block(
                    "rules-product", "20270101-" + "0" * 16, base_sha,
                    source_repository=SOURCE_REPO,
                    database_repository=DATABASE_REPO,
                    rules_repository=RULES_REPO,
                    renderer_version=f"{client} fixture")
                # Product build_id is the base snapshot build_id; the
                # block must carry that same id.
                manifest["version_correspondence"]["build_id"] = \
                    "20270101-0000000000000001"
                if block_mode == "invalid":
                    manifest["version_correspondence"][
                        "rules_repository"] = {
                            "repository": "cn-wanmei/GeoSite-GeoIP-Rules",
                            "commit_sha": "not-a-commit"}
            write_json(client_dir / "product-manifest.json", manifest)
            (client_dir / "snapshot-manifest.json").write_bytes(
                (fx.base_dir / "manifest.json").read_bytes())
            write_json(client_dir / "attribution.json", {
                "build_id": "20270101-0000000000000001", "public_export": False,
                "sources": [{"source_id": sid, "license": lic,
                             "license_status": "approved"}
                            for sid, lic in
                            audit_mod.ALLOWED_PUBLIC_SOURCES.items()]})
        return root

    def run_with_rules(self, block_mode: str):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(Path(tmp) / "fx")
            rules_root = self.build_rules_root(
                Path(tmp) / "rules", fx, block_mode)
            return fx.run_audit(rules_internal_root=rules_root)

    def test_bound_block_passes(self):
        report = self.run_with_rules("bound")
        self.assertEqual(report["conclusion"], "pass", report["errors"])
        for client in ("mihomo", "sing-box", "egern"):
            block = report["rules_products"][client][
                "version_correspondence"]
            self.assertEqual(block["status"], "bound")
            self.assertEqual(block["rules_commit"], "e" * 40)
            self.assertTrue(block["renderer_version"])

    def test_legacy_block_recorded_as_gap(self):
        report = self.run_with_rules("legacy")
        self.assertEqual(report["conclusion"], "pass", report["errors"])
        for client in ("mihomo", "sing-box", "egern"):
            self.assertEqual(
                report["rules_products"][client]
                ["version_correspondence"]["status"], "legacy-gap")

    def test_invalid_block_fails(self):
        report = self.run_with_rules("invalid")
        self.assertEqual(report["conclusion"], "FAIL")


if __name__ == "__main__":
    unittest.main()
