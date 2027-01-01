import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mapping_approval import (audit_leading_dot_single_label,
                              audit_matcher_equal_residual,
                              audit_matcher_subset_small, build_alias_layer,
                              build_evidence,
                              build_leading_dot_single_label_batch,
                              build_matcher_equal_residual_batch,
                              build_matcher_subset_small_batch,
                              compute_evidence_sha256,
                              eligible_leading_dot_single_label,
                              eligible_matcher_equal_residual,
                              eligible_matcher_subset_small, mapping_key,
                              stratified_matcher_sample, validate_registry)

V2 = "v2fly/domain-list-community"
SING = "SagerNet/sing-geosite"

def snap(source_id, repo, license_status="approved"):
    return {"source_id": source_id, "upstream_repository": repo,
            "upstream_commit": "a" * 40, "source_path": "x",
            "git_blob_sha": "b" * 40, "content_sha256": "c" * 64,
            "license": "MIT" if license_status == "approved" else "GPL-3.0-or-later",
            "license_status": license_status}

V2_SNAP = [snap("geosite.v2fly.domain-list-community", V2)]
SING_SNAPS = [snap("geosite.sagernet.sing-geosite-stable", SING, "review"),
              snap("geosite.sagernet.sing-geosite-unstable", SING, "review")]

def rec(family, label, value, attrs=None, label_attr=None, snapshots=None):
    return {"schema_version": "1.0.0", "canonical_id": f"id:{family}:{label}:{value}",
            "dataset_kind": "geosite", "source_family": family, "target_label": label,
            "matcher_type": "domain_suffix", "matcher_value": value,
            "label_attribute": label_attr, "rule_attributes": attrs or [],
            "logical_context": [], "invert": False,
            "source_snapshots": snapshots or [], "provenance": [{"source_record_id": "r"}],
            "public_export_allowed": False}

def fixture_records():
    records = [
        # P1 same-name: matcher equal, v2fly residual [cn] superset of sing []
        rec(V2, "alpha", "a.example", attrs=["cn"], snapshots=V2_SNAP),
        rec(V2, "alpha", "b.example", attrs=["cn"], snapshots=V2_SNAP),
        rec(SING, "alpha", "a.example", snapshots=SING_SNAPS),
        rec(SING, "alpha", "b.example", snapshots=SING_SNAPS),
        # P1 variant: residual superset on x, equal on y
        rec(V2, "beta", "x.example", attrs=["ads", "cn"], snapshots=V2_SNAP),
        rec(V2, "beta", "y.example", attrs=["ads"], snapshots=V2_SNAP),
        rec(SING, "beta@ads", "x.example", label_attr="ads", snapshots=SING_SNAPS),
        rec(SING, "beta@ads", "y.example", label_attr="ads", snapshots=SING_SNAPS),
        # P2 leading-dot but multi-label root: never approvable
        rec(V2, "dotty", "example.com", attrs=["cn"], snapshots=V2_SNAP),
        rec(SING, "dotty", ".example.com", snapshots=SING_SNAPS),
        # P2 approvable: one single-label leading-dot root, minority of label
        rec(V2, "brand", "brand", attrs=["cn"], snapshots=V2_SNAP),
        rec(V2, "brand", "a.brand.example", attrs=["cn"], snapshots=V2_SNAP),
        rec(V2, "brand", "b.brand.example", attrs=["cn"], snapshots=V2_SNAP),
        rec(SING, "brand", ".brand", snapshots=SING_SNAPS),
        rec(SING, "brand", "a.brand.example", snapshots=SING_SNAPS),
        rec(SING, "brand", "b.brand.example", snapshots=SING_SNAPS),
        # P2 all-leading-dot TLD set: not approvable
        rec(V2, "tldset", "aa", attrs=["cn"], snapshots=V2_SNAP),
        rec(V2, "tldset", "bb", attrs=["cn"], snapshots=V2_SNAP),
        rec(SING, "tldset", ".aa", snapshots=SING_SNAPS),
        rec(SING, "tldset", ".bb", snapshots=SING_SNAPS),
        # sing residual superset: never eligible
        rec(V2, "bad", "m.example", snapshots=V2_SNAP),
        rec(SING, "bad", "m.example", attrs=["cn"], snapshots=SING_SNAPS),
        # exact-set: covered by the earlier class
        rec(V2, "exact", "e.example", snapshots=V2_SNAP),
        rec(SING, "exact", "e.example", snapshots=SING_SNAPS),
        # P1-shaped but stable/unstable inconsistent: gate excludes
        rec(V2, "eps", "eps.example", attrs=["cn"], snapshots=V2_SNAP),
        rec(SING, "eps", "eps.example", snapshots=SING_SNAPS[:1]),
    ]
    # P3-small covered: normalized sing subset, 2 v2fly-only of 40
    # (<=20, <=5%) already host-covered by sing ".example" parent suffix
    records.append(rec(V2, "sub", "example", attrs=["cn"], snapshots=V2_SNAP))
    for i in range(39):
        records.append(rec(V2, "sub", f"v{i}.example", attrs=["cn"], snapshots=V2_SNAP))
    records.append(rec(SING, "sub", ".example", snapshots=SING_SNAPS))
    for i in range(37):
        records.append(rec(SING, "sub", f"v{i}.example", snapshots=SING_SNAPS))
    # P3-small expanding: 1 v2fly-only of 40 but not host-covered
    for i in range(40):
        records.append(rec(V2, "expand", f"e{i}.example", attrs=["cn"],
                           snapshots=V2_SNAP))
    for i in range(39):
        records.append(rec(SING, "expand", f"e{i}.example",
                           snapshots=SING_SNAPS))
    # P3 but too large a share: 20 v2fly-only of 30 (>5%)
    for i in range(30):
        records.append(rec(V2, "bigsub", f"w{i}.example", attrs=["cn"], snapshots=V2_SNAP))
    for i in range(10):
        records.append(rec(SING, "bigsub", f"w{i}.example", snapshots=SING_SNAPS))
    # attribute-subset (semantic subset): covered by the earlier class even
    # though the normalized matcher subset is small
    for i in range(40):
        records.append(rec(V2, "subset", f"s{i}.example", snapshots=V2_SNAP))
    for i in range(39):
        records.append(rec(SING, "subset", f"s{i}.example", snapshots=SING_SNAPS))
    return records

def evidence_for(records):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "canonical.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        return build_evidence(path)

def classification_for(evidence, specs):
    """specs: (sing_label, classification, tier, norm_v2fly_only, residual_dirs)"""
    by_label = {x["sing_source_label"]: x for x in evidence["items"]}
    items = []
    for spec in specs:
        label, cls, tier, norm_only, residual_dirs = spec[:5]
        extras = spec[5] if len(spec) > 5 else {}
        item = by_label[label]
        items.append({
            "tier": tier, "sing_source_label": label,
            "v2fly_base_label": item["v2fly_base_label"],
            "mapping_type": item["mapping_type"], "attribute": item["attribute"],
            "classification": cls,
            "v2fly_rule_count": item["v2fly_rule_count"],
            "sing_rule_count": item["sing_rule_count"],
            "exact_overlap_count": item["exact_overlap_count"],
            "v2fly_only_count": item["v2fly_only_count"],
            "sing_only_count": item["sing_only_count"],
            "norm_v2fly_only": norm_only, "norm_sing_only": 0,
            "leading_dot_sing_rules": extras.get("leading_dot_sing_rules", 0),
            "uncovered_v2fly_only_count":
                extras.get("uncovered_v2fly_only_count", 0),
            "residual_dirs": residual_dirs,
            "decision": "pending", "license_status": "review",
            "public_export_allowed": False})
    return {"schema_version": "1.0.0", "evidence_sha256": evidence["evidence_sha256"],
            "items": items, "license_status": "review",
            "public_export_allowed": False}

def main_classification(evidence):
    return classification_for(evidence, [
        ("alpha", "P1", "other", 0, {"v2fly_residual_superset": 2}),
        ("beta@ads", "P1", "disjoint", 0, {"equal": 1, "v2fly_residual_superset": 1}),
        ("dotty", "P2", "disjoint", 0, {"v2fly_residual_superset": 1},
         {"leading_dot_sing_rules": 1}),
        ("brand", "P2", "other", 0, {"v2fly_residual_superset": 3},
         {"leading_dot_sing_rules": 1}),
        ("tldset", "P2", "disjoint", 0, {"v2fly_residual_superset": 2},
         {"leading_dot_sing_rules": 2}),
        ("bad", "P4", "other", 0, {"sing_residual_superset": 1}),
        ("sub", "P3", "other", 2, {"v2fly_residual_superset": 38}),
        ("expand", "P3", "other", 1, {"v2fly_residual_superset": 39},
         {"uncovered_v2fly_only_count": 1}),
        ("bigsub", "P3", "other", 20, {"v2fly_residual_superset": 10},
         {"uncovered_v2fly_only_count": 20}),
    ])

def registry_for(batch):
    return {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
            "batches": [batch], "public_export_allowed": False}

class MatcherClassTests(unittest.TestCase):
    def setUp(self):
        self.records = fixture_records()
        self.evidence = evidence_for(self.records)
        self.classification = main_classification(self.evidence)
        self.v2_records = [r for r in self.records if r["source_family"] == V2]
        self.sing_records = [r for r in self.records if r["source_family"] == SING]

    def test_eligibility_proof_and_exclusions(self):
        p1 = eligible_matcher_equal_residual(self.evidence, self.records,
                                             self.classification)
        self.assertEqual(sorted(x["sing_source_label"] for x in p1),
                         ["alpha", "beta@ads"])
        alpha = next(x for x in p1 if x["sing_source_label"] == "alpha")
        beta = next(x for x in p1 if x["sing_source_label"] == "beta@ads")
        self.assertEqual(alpha["proof"]["v2fly_matcher_count"], 2)
        self.assertEqual(alpha["proof"]["residual_v2fly_superset_count"], 2)
        self.assertEqual(alpha["proof"]["residual_equal_count"], 0)
        self.assertFalse(alpha["proof"]["leading_dot_normalized"])
        self.assertEqual(alpha["proof"]["v2fly_matcher_sha256"],
                         alpha["proof"]["sing_matcher_sha256"])
        self.assertEqual(beta["proof"]["residual_equal_count"], 1)
        self.assertTrue(alpha["proof"]["source_snapshot_sha256"])
        p3 = eligible_matcher_subset_small(self.evidence, self.records,
                                           self.classification)
        self.assertEqual([x["sing_source_label"] for x in p3], ["sub"])
        proof = p3[0]["proof"]
        self.assertTrue(proof["leading_dot_normalized"])
        self.assertEqual((proof["sing_matcher_count"], proof["v2fly_matcher_count"],
                          proof["matcher_v2fly_only_count"],
                          proof["matcher_sing_only_count"]), (38, 40, 2, 0))
        self.assertEqual(proof["uncovered_v2fly_only_count"], 0)
        self.assertEqual(proof["covered_v2fly_only_count"], 2)
        self.assertEqual(proof["bare_root_delta_count"], 1)
        p2 = eligible_leading_dot_single_label(self.evidence, self.records,
                                               self.classification)
        self.assertEqual([x["sing_source_label"] for x in p2], ["brand"])
        self.assertEqual(p2[0]["proof"]["leading_dot_count"], 1)
        self.assertEqual(p2[0]["proof"]["bare_root_delta_count"], 1)
        # dotty (multi-label root), tldset (all-leading-dot), bad (sing
        # superset), expand (small but expanding), bigsub (>5%), exact,
        # subset (attribute-subset) and eps (stable/unstable) excluded
        eligible_labels = {x["sing_source_label"] for x in p1 + p2 + p3}
        self.assertTrue(eligible_labels.isdisjoint(
            {"dotty", "tldset", "bad", "expand", "bigsub", "exact",
             "subset", "eps"}))

    def test_classification_mismatch_fails_closed(self):
        # missing P1 entry
        broken = json.loads(json.dumps(self.classification))
        broken["items"] = [x for x in broken["items"]
                           if x["sing_source_label"] != "alpha"]
        with self.assertRaisesRegex(ValueError, "does not match classification"):
            eligible_matcher_equal_residual(self.evidence, self.records, broken)
        # sing-superset item claimed as P1
        broken = json.loads(json.dumps(self.classification))
        for entry in broken["items"]:
            if entry["sing_source_label"] == "bad":
                entry["classification"] = "P1"
        with self.assertRaisesRegex(ValueError, "does not match classification"):
            eligible_matcher_equal_residual(self.evidence, self.records, broken)
        # residual direction detail tampered
        broken = json.loads(json.dumps(self.classification))
        for entry in broken["items"]:
            if entry["sing_source_label"] == "alpha":
                entry["residual_dirs"] = {"equal": 2}
        with self.assertRaisesRegex(ValueError, "residual_dirs mismatch"):
            eligible_matcher_equal_residual(self.evidence, self.records, broken)
        # classification bound to another evidence
        broken = json.loads(json.dumps(self.classification))
        broken["evidence_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "not bound to this evidence"):
            eligible_matcher_equal_residual(self.evidence, self.records, broken)

    def test_p1_batch_audit_alias_three_fields(self):
        p1 = eligible_matcher_equal_residual(self.evidence, self.records,
                                             self.classification)
        sample = stratified_matcher_sample(p1, self.classification,
                                           self.evidence["evidence_sha256"])
        self.assertEqual(len(sample), 2)  # fewer than 46 eligible: sample all
        audit = audit_matcher_equal_residual(self.evidence, p1, sample,
                                             self.v2_records, self.sing_records,
                                             self.classification)
        self.assertEqual(audit["result"], "pass")
        self.assertEqual(audit["full_verified_count"], 2)
        batch = build_matcher_equal_residual_batch(
            self.evidence, self.records, self.classification, sample, audit,
            "p1-1", "user", "2027-01-01")
        self.assertEqual(batch["approval_class"], "matcher-equal-residual")
        self.assertEqual(batch["license_status_at_approval"], "review")
        self.assertFalse(batch["public_export_allowed"])
        registry = registry_for(batch)
        self.assertEqual(validate_registry(registry), [])
        layer = build_alias_layer(self.evidence, registry, records=self.records,
                                  classification=self.classification)
        self.assertEqual(layer["alias_count"], 2)
        for alias in layer["aliases"]:
            self.assertEqual(alias["mapping_decision"], "approved")
            self.assertEqual(alias["license_status"], "review")
            self.assertFalse(alias["public_export_allowed"])
            self.assertEqual(alias["approval_class"], "matcher-equal-residual")
            self.assertEqual(alias["classification"], "P1")
            self.assertTrue(alias["proof_sha256"])
        # unbound audit (classification hash) refused
        with self.assertRaisesRegex(ValueError, "not bound"):
            build_matcher_equal_residual_batch(
                self.evidence, self.records, self.classification, sample,
                {**audit, "classification_sha256": "0" * 64},
                "p1-2", "user", "2027-01-01")
        # undersized sample refused before batch construction
        with self.assertRaisesRegex(ValueError, "at least 2"):
            build_matcher_equal_residual_batch(
                self.evidence, self.records, self.classification, sample[:1],
                audit, "p1-3", "user", "2027-01-01")
        # tampered independent input fails the full verification
        tampered_sing = [dict(r) for r in self.sing_records]
        for r in tampered_sing:
            if r["target_label"] == "alpha" and r["matcher_value"] == "a.example":
                r["matcher_value"] = "evil.example"
        bad_audit = audit_matcher_equal_residual(
            self.evidence, p1, sample, self.v2_records, tampered_sing,
            self.classification)
        self.assertEqual(bad_audit["result"], "fail")
        self.assertLess(bad_audit["full_verified_count"], 2)
        with self.assertRaisesRegex(ValueError, "paused"):
            build_matcher_equal_residual_batch(
                self.evidence, self.records, self.classification, sample,
                bad_audit, "p1-4", "user", "2027-01-01")

    def test_p3_batch_alias_and_full_audit_binding(self):
        p3 = eligible_matcher_subset_small(self.evidence, self.records,
                                           self.classification)
        audit = audit_matcher_subset_small(self.evidence, p3, self.v2_records,
                                           self.sing_records, self.classification)
        self.assertEqual(audit["result"], "pass")
        self.assertEqual(audit["full_verified_count"], audit["sample_count"])
        batch = build_matcher_subset_small_batch(
            self.evidence, self.records, self.classification, audit,
            "p3-1", "user", "2027-01-01")
        self.assertEqual(batch["approval_class"], "matcher-subset-small")
        self.assertEqual(batch["sampling"]["rate"], 1.0)
        registry = registry_for(batch)
        self.assertEqual(validate_registry(registry), [])
        layer = build_alias_layer(self.evidence, registry, records=self.records,
                                  classification=self.classification)
        self.assertEqual(layer["alias_count"], 1)
        alias = layer["aliases"][0]
        self.assertEqual((alias["mapping_decision"], alias["license_status"],
                          alias["public_export_allowed"]),
                         ("approved", "review", False))
        self.assertEqual(alias["matcher_v2fly_only_count"], 2)
        # partial audit refused
        with self.assertRaisesRegex(ValueError, "not bound"):
            build_matcher_subset_small_batch(
                self.evidence, self.records, self.classification,
                {**audit, "full_verified_count": 0}, "p3-2", "user", "2027-01-01")

    def test_p2_batch_alias_and_tamper(self):
        p2 = eligible_leading_dot_single_label(self.evidence, self.records,
                                               self.classification)
        sample = stratified_matcher_sample(
            p2, self.classification, self.evidence["evidence_sha256"],
            minimum=12)
        audit = audit_leading_dot_single_label(
            self.evidence, p2, sample, self.v2_records, self.sing_records,
            self.classification)
        self.assertEqual(audit["result"], "pass")
        batch = build_leading_dot_single_label_batch(
            self.evidence, self.records, self.classification, sample, audit,
            "p2-1", "user", "2027-01-02")
        self.assertEqual(batch["approval_class"], "leading-dot-single-label")
        registry = registry_for(batch)
        self.assertEqual(validate_registry(registry), [])
        layer = build_alias_layer(self.evidence, registry,
                                  records=self.records,
                                  classification=self.classification)
        alias = layer["aliases"][0]
        self.assertEqual((alias["mapping_decision"], alias["license_status"],
                          alias["public_export_allowed"]),
                         ("approved", "review", False))
        self.assertEqual(alias["bare_root_delta_count"], 1)
        tampered = json.loads(json.dumps(registry))
        tampered["batches"][0]["items"][0]["uncovered_v2fly_only_count"] = 1
        self.assertTrue(validate_registry(tampered))

    def test_sampler_stratified_46_coverage(self):
        items, cls_items = [], []
        attributes = [None, "ads", "telemetry", "cn", "!cn"]
        for i in range(120):
            attribute = attributes[i % len(attributes)]
            label = f"label{i}" + (f"@{attribute}" if attribute else "")
            item = {"mapping_type": "attribute-variant-to-base-label" if attribute
                    else "same-name-base-label",
                    "sing_source_label": label, "v2fly_base_label": f"label{i}",
                    "attribute": attribute}
            items.append(item)
            cls_items.append({**item, "tier": "small-diff" if i < 3 else
                              ("disjoint" if i % 3 else "other")})
        classification = {"items": cls_items}
        sample = stratified_matcher_sample(items, classification, "seed")
        self.assertEqual(len(sample), 46)
        self.assertEqual(sample, stratified_matcher_sample(items, classification, "seed"))
        sampled = {mapping_key(x) for x in sample}
        small = {mapping_key(x) for x in cls_items if x["tier"] == "small-diff"}
        self.assertTrue(small <= sampled)
        self.assertEqual({x["attribute"] for x in sample} & set(attributes[1:]),
                         set(attributes[1:]))

    def test_p1_sample_gate_46_small_diff_and_special_attribute(self):
        records = []
        for i in range(49):
            records.append(rec(V2, f"p{i:02d}", f"p{i}.example", attrs=["cn"],
                               snapshots=V2_SNAP))
            records.append(rec(SING, f"p{i:02d}", f"p{i}.example",
                              snapshots=SING_SNAPS))
        records.append(rec(V2, "special", "sp.example", attrs=["ads", "cn"],
                           snapshots=V2_SNAP))
        records.append(rec(SING, "special@ads", "sp.example", label_attr="ads",
                           snapshots=SING_SNAPS))
        evidence = evidence_for(records)
        specs = [(f"p{i:02d}", "P1", "small-diff" if i == 0 else "other", 0,
                  {"v2fly_residual_superset": 1}) for i in range(49)]
        specs.append(("special@ads", "P1", "other", 0,
                      {"v2fly_residual_superset": 1}))
        classification = classification_for(evidence, specs)
        eligible = eligible_matcher_equal_residual(evidence, records, classification)
        self.assertEqual(len(eligible), 50)
        v2_records = [r for r in records if r["source_family"] == V2]
        sing_records = [r for r in records if r["source_family"] == SING]
        sample = stratified_matcher_sample(eligible, classification,
                                          evidence["evidence_sha256"])
        self.assertEqual(len(sample), 46)
        self.assertIn("p00", [x["sing_source_label"] for x in sample])
        self.assertIn("special@ads", [x["sing_source_label"] for x in sample])
        audit = audit_matcher_equal_residual(evidence, eligible, sample,
                                             v2_records, sing_records, classification)
        self.assertEqual((audit["result"], audit["full_verified_count"]), ("pass", 50))
        batch = build_matcher_equal_residual_batch(
            evidence, records, classification, sample, audit,
            "p1-big", "user", "2027-01-01")
        self.assertEqual(validate_registry(registry_for(batch)), [])
        # 45-item sample refused even with a bound audit
        short = sample[:45]
        short_audit = audit_matcher_equal_residual(
            evidence, eligible, short, v2_records, sing_records, classification)
        self.assertEqual(short_audit["result"], "fail")
        with self.assertRaisesRegex(ValueError, "at least 46"):
            build_matcher_equal_residual_batch(
                evidence, records, classification, short, short_audit,
                "p1-short", "user", "2027-01-01")
        # 46 items but missing the small-diff item refused
        no_small = [x for x in eligible if x["sing_source_label"] != "p00"][:46]
        with self.assertRaisesRegex(ValueError, "small-diff"):
            build_matcher_equal_residual_batch(
                evidence, records, classification, no_small, audit,
                "p1-nosmall", "user", "2027-01-01")
        # 46 items but missing the special-attribute item refused
        no_special = [x for x in eligible
                      if x["sing_source_label"] != "special@ads"][:46]
        with self.assertRaisesRegex(ValueError, "special attributes"):
            build_matcher_equal_residual_batch(
                evidence, records, classification, no_special, audit,
                "p1-nospecial", "user", "2027-01-01")

    def test_registry_tamper_and_alias_drift_fail_closed(self):
        p1 = eligible_matcher_equal_residual(self.evidence, self.records,
                                             self.classification)
        sample = stratified_matcher_sample(p1, self.classification, "seed")
        audit = audit_matcher_equal_residual(self.evidence, p1, sample,
                                             self.v2_records, self.sing_records,
                                             self.classification)
        batch = build_matcher_equal_residual_batch(
            self.evidence, self.records, self.classification, sample, audit,
            "p1-1", "user", "2027-01-01")
        registry = registry_for(batch)
        tampered = json.loads(json.dumps(registry))
        tampered["batches"][0]["items"][0]["residual_other_count"] = 1
        self.assertTrue(validate_registry(tampered))
        tampered = json.loads(json.dumps(registry))
        tampered["batches"][0]["items"][0]["v2fly_matcher_count"] += 1
        self.assertTrue(any("proof_sha256" in e or "matcher" in e
                            for e in validate_registry(tampered)))
        tampered = json.loads(json.dumps(registry))
        tampered["batches"][0]["sampling"]["full_verified_count"] = 1
        self.assertTrue(any("100%" in e for e in validate_registry(tampered)))
        tampered = json.loads(json.dumps(registry))
        del tampered["batches"][0]["classification_sha256"]
        self.assertTrue(validate_registry(tampered))
        # evidence drift (hash recomputed, batch binding now stale)
        drifted = json.loads(json.dumps(self.evidence))
        for item in drifted["items"]:
            if item["sing_source_label"] == "alpha":
                item["sing_semantic_sha256"] = "0" * 64
        drifted["evidence_sha256"] = compute_evidence_sha256(drifted)
        with self.assertRaisesRegex(ValueError, "drifted"):
            build_alias_layer(drifted, registry)
        # canonical proof drift with unchanged evidence
        drifted_records = [dict(r) for r in self.records]
        for r in drifted_records:
            if r["target_label"] == "alpha" and r["source_family"] == SING \
                    and r["matcher_value"] == "a.example":
                r["matcher_value"] = "evil.example"
        with self.assertRaisesRegex(ValueError, "proof drifted"):
            build_alias_layer(self.evidence, registry, records=drifted_records,
                              classification=self.classification)
        # classification drift
        drifted_cls = json.loads(json.dumps(self.classification))
        drifted_cls["items"][0]["tier"] = "disjoint"
        with self.assertRaisesRegex(ValueError, "classification drifted"):
            build_alias_layer(self.evidence, registry, records=self.records,
                              classification=drifted_cls)

    def test_cli_sample_audit_approve_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            def write(name, obj):
                path = tmp / name
                if isinstance(obj, list):
                    path.write_text("".join(json.dumps(r) + "\n" for r in obj),
                                    encoding="utf-8")
                else:
                    path.write_text(json.dumps(obj, ensure_ascii=False),
                                    encoding="utf-8")
                return path
            evidence = write("evidence.json", self.evidence)
            canonical = write("canonical.jsonl", self.records)
            classification = write("classification.json", self.classification)
            v2_canonical = write("v2.jsonl", self.v2_records)
            sing_canonical = write("sing.jsonl", self.sing_records)
            cli = [sys.executable, str(ROOT / "tools/mapping_approval.py")]
            def run(*args):
                out = subprocess.run(cli + list(args), capture_output=True, text=True)
                self.assertEqual(out.returncode, 0, out.stderr)
                return json.loads(out.stdout)
            sample = tmp / "sample.json"
            result = run("sample-matcher-equal-residual", "--evidence", str(evidence),
                         "--canonical", str(canonical),
                         "--classification", str(classification),
                         "--output", str(sample))
            self.assertEqual((result["eligible_count"], result["sample_count"]), (2, 2))
            audit = tmp / "audit.json"
            result = run("audit-matcher-equal-residual", "--evidence", str(evidence),
                         "--canonical", str(canonical),
                         "--classification", str(classification),
                         "--sample", str(sample),
                         "--v2fly-canonical", str(v2_canonical),
                         "--sing-canonical", str(sing_canonical),
                         "--output", str(audit))
            self.assertEqual((result["result"], result["full_verified_count"]),
                             ("pass", 2))
            registry = tmp / "registry.json"
            result = run("approve-matcher-equal-residual", "--evidence", str(evidence),
                         "--canonical", str(canonical),
                         "--classification", str(classification),
                         "--sample", str(sample), "--audit", str(audit),
                         "--registry", str(registry), "--batch-id", "p1-cli",
                         "--approved-by", "user", "--approved-at", "2027-01-01")
            self.assertEqual(result["approved"], 2)
            result = run("validate-registry", "--registry", str(registry))
            self.assertTrue(result["valid"])
            alias = tmp / "alias.json"
            result = run("alias", "--evidence", str(evidence),
                         "--registry", str(registry), "--output", str(alias),
                         "--canonical", str(canonical),
                         "--classification", str(classification))
            self.assertEqual(result["alias_count"], 2)

if __name__ == "__main__":
    unittest.main()
