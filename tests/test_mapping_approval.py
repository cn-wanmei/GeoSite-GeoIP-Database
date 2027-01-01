import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mapping_approval import (audit_attribute_subset, build_alias_layer,
                              compute_evidence_sha256,
                              build_attribute_subset_batch, build_batch,
                              build_evidence, audit_sample,
                              classify_partial_disjoint,
                              eligible_attribute_subset, eligible_exact,
                              mapping_key, stratified_sample, validate_registry)

def snap(source_id, repo, commit="a" * 40, license_status="approved"):
    return {"source_id": source_id, "upstream_repository": repo, "upstream_commit": commit,
            "source_path": "x", "git_blob_sha": "b" * 40, "content_sha256": "c" * 64,
            "license": "MIT" if license_status == "approved" else "GPL-3.0-or-later",
            "license_status": license_status}

def rec(family, label, value, attrs=None, label_attr=None, snapshots=None):
    return {"schema_version": "1.0.0", "canonical_id": f"id:{family}:{label}:{value}",
            "dataset_kind": "geosite", "source_family": family, "target_label": label,
            "matcher_type": "domain_suffix", "matcher_value": value,
            "label_attribute": label_attr, "rule_attributes": attrs or [],
            "logical_context": [], "invert": False,
            "source_snapshots": snapshots or [], "provenance": [{"source_record_id": "r"}],
            "public_export_allowed": False}

V2 = "v2fly/domain-list-community"
SING = "SagerNet/sing-geosite"
V2_SNAP = [snap("geosite.v2fly.domain-list-community", V2)]
SING_SNAPS = [snap("geosite.sagernet.sing-geosite-stable", SING, license_status="review"),
              snap("geosite.sagernet.sing-geosite-unstable", SING, license_status="review")]

def fixture_records():
    return [
        # same-name exact
        rec(V2, "alpha", "alpha.example", snapshots=V2_SNAP),
        rec(SING, "alpha", "alpha.example", snapshots=SING_SNAPS),
        # attribute variant exact
        rec(V2, "beta", "ads.example", attrs=["ads"], snapshots=V2_SNAP),
        rec(V2, "beta", "beta.example", snapshots=V2_SNAP),
        rec(SING, "beta@ads", "ads.example", label_attr="ads", snapshots=SING_SNAPS),
        rec(SING, "beta", "beta.example", snapshots=SING_SNAPS),
        # partial
        rec(V2, "gamma", "g1.example", snapshots=V2_SNAP),
        rec(V2, "gamma", "g2.example", snapshots=V2_SNAP),
        rec(SING, "gamma", "g1.example", snapshots=SING_SNAPS),
        # disjoint
        rec(V2, "delta", "d1.example", snapshots=V2_SNAP),
        rec(SING, "delta", "d2.example", snapshots=SING_SNAPS),
        # exact sets but stable/unstable inconsistent (only stable snapshot)
        rec(V2, "epsilon", "e.example", snapshots=V2_SNAP),
        rec(SING, "epsilon", "e.example", snapshots=SING_SNAPS[:1]),
    ]

class MappingApprovalTests(unittest.TestCase):
    def evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "canonical.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in fixture_records()), encoding="utf-8")
            return build_evidence(path)

    def test_evidence_classification_and_eligibility(self):
        ev = self.evidence()
        self.assertEqual(ev["review_class_counts"], {"disjoint": 1, "exact-set": 3, "partial-overlap": 2})
        eligible = eligible_exact(ev)
        # alpha, beta@ads eligible; epsilon excluded (stable/unstable inconsistent); beta same-name partial
        self.assertEqual(sorted(x["sing_source_label"] for x in eligible), ["alpha", "beta@ads"])
        self.assertFalse(ev["public_export_allowed"])

    def test_sampling_deterministic_stratified(self):
        items = [{"mapping_type": "same-name-base-label", "sing_source_label": f"s{i}",
                  "v2fly_base_label": f"s{i}", "attribute": None} for i in range(1200)]
        items += [{"mapping_type": "attribute-variant-to-base-label", "sing_source_label": f"v{i}@ads",
                   "v2fly_base_label": f"v{i}", "attribute": "ads"} for i in range(454)]
        sample = stratified_sample(items, 0.05, "seed")
        self.assertEqual(len(sample), 83)
        self.assertEqual(sample, stratified_sample(items, 0.05, "seed"))
        by_type = {}
        for x in sample:
            by_type[x["mapping_type"]] = by_type.get(x["mapping_type"], 0) + 1
        self.assertEqual(by_type, {"same-name-base-label": 60, "attribute-variant-to-base-label": 23})

    def test_batch_registry_alias_and_drift_fail_closed(self):
        ev = self.evidence()
        eligible = eligible_exact(ev)
        sample = stratified_sample(eligible, 0.05, ev["evidence_sha256"], minimum=2)
        records = fixture_records()
        audit = audit_sample(ev, sample,
                             [r for r in records if r["source_family"] == V2],
                             [r for r in records if r["source_family"] == SING])
        self.assertEqual(audit["result"], "pass")
        batch = build_batch(ev, sample, audit, "batch-1", "user", "2027-01-01")
        registry = {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
                    "batches": [batch], "public_export_allowed": False}
        self.assertEqual(validate_registry(registry), [])
        layer = build_alias_layer(ev, registry)
        self.assertEqual(layer["alias_count"], 2)
        self.assertTrue(all(a["license_status"] == "review" and not a["public_export_allowed"]
                            for a in layer["aliases"]))
        # drift: change one approved item hash in evidence -> alias build must refuse
        drifted = json.loads(json.dumps(ev))
        for item in drifted["items"]:
            if item["sing_source_label"] == "alpha":
                item["v2fly_semantic_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "drifted"):
            build_alias_layer(drifted, registry)
        # revoke removes approvals
        registry["batches"].append({"batch_id": "batch-2", "decision": "revoke",
                                     "policy_version": batch["policy_version"],
                                     "approved_by": "user", "approved_at": "2027-01-02",
                                     "revokes_batch_id": "batch-1", "public_export_allowed": False})
        self.assertEqual(validate_registry(registry), [])
        self.assertEqual(build_alias_layer(ev, registry)["alias_count"], 0)

    def test_audit_sample_detects_mismatch_and_blocks_batch(self):
        ev = self.evidence()
        sample = eligible_exact(ev)[:1]
        audit = audit_sample(ev, sample, [], [])
        self.assertEqual(audit["result"], "fail")
        with self.assertRaisesRegex(ValueError, "paused"):
            build_batch(ev, sample, audit, "b", "user", "2027-01-01")

    def test_registry_schema(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schemas/geosite-mapping-approval-registry.schema.json").read_text())
        ev = self.evidence()
        sample = stratified_sample(eligible_exact(ev), 0.05, ev["evidence_sha256"], minimum=1)
        records = fixture_records()
        audit = audit_sample(ev, sample, [r for r in records if r["source_family"] == V2],
                             [r for r in records if r["source_family"] == SING])
        batch = build_batch(ev, sample, audit, "batch-1", "user", "2027-01-01")
        registry = {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
                    "batches": [batch], "public_export_allowed": False}
        self.assertEqual(list(Draft202012Validator(schema).iter_errors(registry)), [])
        bad = json.loads(json.dumps(registry))
        bad["public_export_allowed"] = True
        self.assertTrue(list(Draft202012Validator(schema).iter_errors(bad)))

    def test_partial_disjoint_classification(self):
        ev = self.evidence()
        report = classify_partial_disjoint(ev, fixture_records())
        # gamma: sing subset of v2fly -> attribute-subset tier; beta same-name likewise
        self.assertEqual(report["partial_tier_counts"]["attribute-subset"], 2)
        self.assertEqual(report["disjoint_count"], 1)
        self.assertEqual(report["disjoint"][0]["sing_source_label"], "delta")
        self.assertEqual(report["disjoint"][0]["decision"], "pending")

    def test_attribute_subset_batch_alias_and_guards(self):
        ev = self.evidence()
        subset = eligible_attribute_subset(ev)
        # gamma (sing 1 of v2fly 2) and beta same-name (sing 1 of v2fly 2)
        self.assertEqual(sorted(x["sing_source_label"] for x in subset), ["beta", "gamma"])
        records = fixture_records()
        audit = audit_attribute_subset(ev, subset,
                                       [r for r in records if r["source_family"] == V2],
                                       [r for r in records if r["source_family"] == SING])
        self.assertEqual(audit["result"], "pass")
        # 100% audit is mandatory: a partial audit must be refused
        with self.assertRaisesRegex(ValueError, "100% audit"):
            build_attribute_subset_batch(ev, {**audit, "sample_count": 1}, "sub-1", "user", "2027-01-01")
        batch = build_attribute_subset_batch(ev, audit, "sub-1", "user", "2027-01-01")
        self.assertEqual(batch["approval_class"], "attribute-subset")
        self.assertTrue(all(i["sing_only_count"] == 0 and i["rule_count"] < i["v2fly_rule_count"]
                            for i in batch["items"]))
        registry = {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
                    "batches": [batch], "public_export_allowed": False}
        self.assertEqual(validate_registry(registry), [])
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schemas/geosite-mapping-approval-registry.schema.json").read_text())
        self.assertEqual(list(Draft202012Validator(schema).iter_errors(registry)), [])
        layer = build_alias_layer(ev, registry)
        self.assertEqual(layer["alias_count"], 2)
        self.assertTrue(all(a["approval_class"] == "attribute-subset"
                            and a["license_status"] == "review"
                            and not a["public_export_allowed"] for a in layer["aliases"]))
        # drift: sing set no longer a subset -> alias build must refuse
        drifted = json.loads(json.dumps(ev))
        for item in drifted["items"]:
            if item["sing_source_label"] == "gamma":
                item["sing_only_count"] = 1
        with self.assertRaisesRegex(ValueError, "drifted"):
            build_alias_layer(drifted, registry)
        # reverse subset (v2fly strict subset of sing) is never eligible/tiered
        rev = json.loads(json.dumps(ev))
        for item in rev["items"]:
            if item["sing_source_label"] == "gamma":
                item["v2fly_only_count"], item["sing_only_count"] = 0, 1
        rev["evidence_sha256"] = compute_evidence_sha256(rev)  # simulate a legitimately regenerated evidence清单
        self.assertNotIn("gamma", [x["sing_source_label"] for x in eligible_attribute_subset(rev)])
        report = classify_partial_disjoint(rev, records)
        self.assertNotIn("gamma", [x["sing_source_label"]
                                   for x in report["partial_tiers"]["attribute-subset"]])

    def test_merged_snapshot_build_and_schema(self):
        from build_merged_geosite_snapshot import build as build_merged
        from jsonschema import Draft202012Validator
        ev = self.evidence()
        sample = stratified_sample(eligible_exact(ev), 0.05, ev["evidence_sha256"], minimum=1)
        records = fixture_records()
        audit = audit_sample(ev, sample, [r for r in records if r["source_family"] == V2],
                             [r for r in records if r["source_family"] == SING])
        batch = build_batch(ev, sample, audit, "batch-1", "user", "2027-01-01")
        registry = {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
                    "batches": [batch], "public_export_allowed": False}
        with tempfile.TemporaryDirectory() as tmp:
            canonical = Path(tmp) / "canonical.jsonl"
            canonical.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
            out = Path(tmp) / "merged"
            manifest = build_merged(canonical, ev, registry, out, "20270101-test")
            # approved alpha + beta@ads drop 2 sing records from 13 total
            self.assertEqual(manifest["approved_mapping_count"], 2)
            self.assertEqual(manifest["dropped_sing_record_count"], 2)
            self.assertEqual(manifest["merged_record_count"], len(records) - 2)
            self.assertFalse(manifest["public_export"])
            schema = json.loads((ROOT / "schemas/geosite-merged-internal-snapshot-manifest.schema.json").read_text())
            self.assertEqual(list(Draft202012Validator(schema).iter_errors(manifest)), [])
            self.assertTrue((out / "merged-canonical.jsonl").is_file())
            self.assertTrue((out / "alias.json").is_file())

if __name__ == "__main__":
    unittest.main()
