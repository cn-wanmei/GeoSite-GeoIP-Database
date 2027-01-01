"""Negative tests for ChatGPT independent-review remediation R1/R2/R3/R5/R6."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
from test_mapping_approval import SING, V2, fixture_records, rec  # noqa: E402
from mapping_approval import (  # noqa: E402
    LEGACY_SIGNATURE_VERSION, SIGNATURE_VERSION, audit_attribute_subset,
    audit_sample, build_alias_layer, build_attribute_subset_batch, build_batch,
    build_evidence, compute_evidence_sha256, eligible_attribute_subset,
    eligible_exact, mapping_key, semantic, sha256_text, canon,
    stratified_sample, validate_registry)
import atomic_publish  # noqa: E402


def evidence(signature_version=SIGNATURE_VERSION):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "canonical.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in fixture_records()),
                        encoding="utf-8")
        return build_evidence(path, signature_version)


def approved_registry(ev):
    records = fixture_records()
    sample = stratified_sample(eligible_exact(ev), 0.05, ev["evidence_sha256"], minimum=2)
    audit = audit_sample(ev, sample, [r for r in records if r["source_family"] == V2],
                         [r for r in records if r["source_family"] == SING])
    batch = build_batch(ev, sample, audit, "batch-1", "user", "2027-01-01")
    registry = {"schema_version": "1.0.0", "policy_version": batch["policy_version"],
                "batches": [batch], "public_export_allowed": False}
    return registry, sample, audit


def rehash(ev):
    ev["evidence_sha256"] = compute_evidence_sha256(ev)
    return ev


class R1SignatureTests(unittest.TestCase):
    def test_variant_label_attribute_normalization_equivalence(self):
        v2 = rec(V2, "beta", "ads.example", attrs=["ads"])
        sing = rec(SING, "beta@ads", "ads.example", label_attr="ads")
        self.assertEqual(semantic(v2, False, SIGNATURE_VERSION, "ads"),
                         semantic(sing, False, SIGNATURE_VERSION, "ads"))

    def test_label_attribute_mismatch_changes_signature(self):
        sing_ads = rec(SING, "beta@ads", "ads.example", label_attr="ads")
        sing_cn = rec(SING, "beta@cn", "ads.example", label_attr="cn")
        # wrong-variant sing record compared under the ads mapping
        self.assertNotEqual(semantic(sing_ads, False, SIGNATURE_VERSION, "ads"),
                            semantic(sing_cn, False, SIGNATURE_VERSION, "ads"))
        # v2fly record lacking the mapping attribute
        v2_no_attr = rec(V2, "beta", "ads.example", attrs=[])
        self.assertNotEqual(semantic(v2_no_attr, False, SIGNATURE_VERSION, "ads"),
                            semantic(sing_ads, False, SIGNATURE_VERSION, "ads"))
        # same-name: a variant record never equals the base record
        base = rec(SING, "beta", "ads.example")
        self.assertNotEqual(semantic(base, True, SIGNATURE_VERSION, None),
                            semantic(sing_ads, True, SIGNATURE_VERSION, None))
        # residual rule attributes still distinguish (all attributes signed)
        v2_extra = rec(V2, "beta", "ads.example", attrs=["ads", "cn"])
        self.assertNotEqual(semantic(v2_extra, False, SIGNATURE_VERSION, "ads"),
                            semantic(sing_ads, False, SIGNATURE_VERSION, "ads"))

    def test_legacy_v1_excluded_label_attribute_and_new_evidence_is_v2(self):
        a = rec(SING, "beta@ads", "x.example", label_attr="ads")
        b = rec(SING, "beta@cn", "x.example", label_attr="cn")
        self.assertEqual(semantic(a, False, LEGACY_SIGNATURE_VERSION, "ads"),
                         semantic(b, False, LEGACY_SIGNATURE_VERSION, "ads"))  # the R1 defect, frozen
        self.assertEqual(evidence()["signature_version"], "semantic-signature/2")

    def test_new_batch_refuses_legacy_evidence(self):
        ev1 = evidence(LEGACY_SIGNATURE_VERSION)
        records = fixture_records()
        sample = eligible_exact(ev1)
        audit = audit_sample(ev1, sample, [r for r in records if r["source_family"] == V2],
                             [r for r in records if r["source_family"] == SING])
        self.assertEqual(audit["result"], "pass")
        with self.assertRaisesRegex(ValueError, "semantic-signature/2"):
            build_batch(ev1, sample, audit, "b", "user", "2027-01-01")

    def test_legacy_batch_readable_only_with_bound_legacy_evidence(self):
        ev1 = evidence(LEGACY_SIGNATURE_VERSION)
        items = [{"mapping_type": x["mapping_type"], "sing_source_label": x["sing_source_label"],
                  "v2fly_base_label": x["v2fly_base_label"], "attribute": x["attribute"],
                  "rule_count": x["v2fly_rule_count"],
                  "semantic_sha256": x["v2fly_semantic_sha256"]}
                 for x in eligible_exact(ev1)]
        keys = [mapping_key(x) for x in items]
        legacy_batch = {
            "batch_id": "legacy-1", "decision": "approve",
            "policy_version": ev1["policy_version"],
            "signature_version": LEGACY_SIGNATURE_VERSION,
            "approved_by": "user", "approved_at": "2027-01-01",
            "evidence_sha256": ev1["evidence_sha256"],
            "canonical_input_sha256": ev1["canonical_input_sha256"],
            "source_snapshots": ev1["source_snapshots"],
            "item_count": len(items), "items_sha256": sha256_text(canon(items)),
            "items": items,
            "sampling": {"rate": 0.05, "sample_count": len(keys),
                         "sample_keys_sha256": sha256_text(canon(keys)),
                         "sample_mapping_keys": keys,
                         "audit_result": "pass", "audit_error_count": 0},
            "license_status_at_approval": "review", "public_export_allowed": False}
        registry = {"schema_version": "1.0.0", "policy_version": ev1["policy_version"],
                    "batches": [legacy_batch], "public_export_allowed": False}
        self.assertEqual(validate_registry(registry), [])
        self.assertEqual(build_alias_layer(ev1, registry)["alias_count"], len(items))
        # /2 evidence (revalidation) must not silently reuse the /1 approval
        with self.assertRaisesRegex(ValueError, "drifted"):
            build_alias_layer(evidence(), registry)


class R2AuditBindingTests(unittest.TestCase):
    def test_audit_outputs_carry_binding_and_batch_verifies_it(self):
        ev = evidence()
        registry, sample, audit = approved_registry(ev)
        for field in ("evidence_sha256", "signature_version", "sample_count",
                      "sample_mapping_keys", "sample_keys_sha256",
                      "error_count", "result"):
            self.assertIn(field, audit)
        self.assertEqual(audit["evidence_sha256"], ev["evidence_sha256"])
        self.assertEqual(validate_registry(registry), [])

    def test_unbound_or_mismatched_audit_refused(self):
        ev = evidence()
        records = fixture_records()
        sample = stratified_sample(eligible_exact(ev), 0.05, ev["evidence_sha256"], minimum=2)
        audit = audit_sample(ev, sample, [r for r in records if r["source_family"] == V2],
                             [r for r in records if r["source_family"] == SING])
        mutations = [
            {**audit, "evidence_sha256": "0" * 64},
            {**audit, "sample_keys_sha256": "0" * 64},
            {**audit, "sample_mapping_keys": audit["sample_mapping_keys"][::-1]},
            {**audit, "sample_count": audit["sample_count"] + 1},
            {**audit, "error_count": 1},
            {**audit, "result": "fail"},
            # pre-R2 audit shape: no binding fields at all
            {"sample_count": len(sample), "error_count": 0, "errors": [], "result": "pass"},
        ]
        for bad in mutations:
            with self.assertRaises(ValueError, msg=str(bad)):
                build_batch(ev, sample, bad, "b", "user", "2027-01-01")
        # sample that is not a subset of eligible items
        outsider = [x for x in ev["items"] if x["review_class"] == "disjoint"]
        with self.assertRaisesRegex(ValueError, "subset"):
            build_batch(ev, outsider, audit, "b", "user", "2027-01-01")

    def test_attribute_subset_audit_binding_refused_on_mismatch(self):
        ev = evidence()
        records = fixture_records()
        subset = eligible_attribute_subset(ev)
        audit = audit_attribute_subset(
            ev, subset, [r for r in records if r["source_family"] == V2],
            [r for r in records if r["source_family"] == SING])
        self.assertEqual(audit["evidence_sha256"], ev["evidence_sha256"])
        for bad in ({**audit, "evidence_sha256": "0" * 64},
                    {**audit, "sample_keys_sha256": "0" * 64},
                    {"sample_count": len(subset), "error_count": 0,
                     "errors": [], "result": "pass"}):
            with self.assertRaises(ValueError):
                build_attribute_subset_batch(ev, bad, "sub", "user", "2027-01-01")


class R3ApprovalInvalidationTests(unittest.TestCase):
    def test_batch_binding_drift_refused(self):
        ev = evidence()
        registry, _, _ = approved_registry(ev)
        # canonical input drift (legitimately regenerated evidence)
        drifted = rehash({**json.loads(json.dumps(ev)),
                          "canonical_input_sha256": "1" * 64})
        with self.assertRaisesRegex(ValueError, "drifted"):
            build_alias_layer(drifted, registry)
        # sing unstable commit drift
        drifted = json.loads(json.dumps(ev))
        for snap in drifted["source_snapshots"]:
            if snap["source_id"].endswith("unstable"):
                snap["upstream_commit"] = "f" * 40
        rehash(drifted)
        reg = json.loads(json.dumps(registry))  # isolate snapshot check
        reg["batches"][0]["evidence_sha256"] = drifted["evidence_sha256"]
        reg["batches"][0]["sampling"]["audit_evidence_sha256"] = drifted["evidence_sha256"]
        with self.assertRaisesRegex(ValueError, "source_snapshots drifted"):
            build_alias_layer(drifted, reg)
        # tampered evidence清单 (hash not recomputed)
        tampered = json.loads(json.dumps(ev))
        tampered["items"][0]["sing_semantic_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "evidence_sha256 mismatch"):
            build_alias_layer(tampered, registry)

    def test_dual_semantic_hash_drift_refused(self):
        ev = evidence()
        registry, _, _ = approved_registry(ev)
        batch = registry["batches"][0]
        self.assertTrue(all(i["sing_semantic_sha256"] == i["v2fly_semantic_sha256"]
                            == i["semantic_sha256"] for i in batch["items"]))
        for field in ("sing_semantic_sha256", "v2fly_semantic_sha256"):
            drifted = json.loads(json.dumps(ev))
            for item in drifted["items"]:
                if item["sing_source_label"] == "alpha":
                    item[field] = "0" * 64
            rehash(drifted)
            # isolate the per-item check: batch bound to this evidence,
            # but its approved item hashes are the old ones
            reg = json.loads(json.dumps(registry))
            reg["batches"][0]["evidence_sha256"] = drifted["evidence_sha256"]
            reg["batches"][0]["sampling"]["audit_evidence_sha256"] = drifted["evidence_sha256"]
            with self.assertRaisesRegex(ValueError, "drifted", msg=field):
                build_alias_layer(drifted, reg)


class R5SchemaValidationTests(unittest.TestCase):
    def test_validate_registry_runs_json_schema(self):
        ev = evidence()
        registry, _, _ = approved_registry(ev)
        self.assertEqual(validate_registry(registry), [])
        cases = []
        bad = json.loads(json.dumps(registry)); bad["unexpected"] = 1; cases.append(bad)
        bad = json.loads(json.dumps(registry))
        bad["batches"][0]["evidence_sha256"] = "not-a-hash"; cases.append(bad)
        bad = json.loads(json.dumps(registry))
        del bad["batches"][0]["evidence_sha256"]; cases.append(bad)
        bad = json.loads(json.dumps(registry))
        bad["batches"][0]["signature_version"] = "semantic-signature/99"; cases.append(bad)
        bad = json.loads(json.dumps(registry))
        bad["batches"][0]["items"][0]["sing_semantic_sha256"] = "zz"; cases.append(bad)
        for bad in cases:
            errors = validate_registry(bad)
            self.assertTrue(any(e.startswith("schema:") for e in errors), errors)

    def test_current_public_registry_is_summary_only(self):
        # R4 decision A: the public tree holds a count/hash summary, not the
        # per-item registry; validate_registry runs against the internal
        # detail registry (outside the public repo), whose sha256 is pinned
        # here. The summary itself must not validate as a detail registry.
        summary = json.loads(
            (ROOT / "reports/mapping-approvals/registry.json").read_text(encoding="utf-8"))
        self.assertTrue(summary["summary_only"])
        self.assertEqual(summary["active_approval_count"], 1484)
        self.assertTrue(all("items" not in b for b in summary["batches"]))
        self.assertEqual(len(summary["internal_detail_file"]["sha256"]), 64)
        self.assertNotEqual(validate_registry(summary), [])


class R6AtomicPublishTests(unittest.TestCase):
    def test_publish_dir_replaces_existing_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "out"
            target.mkdir(); (target / "old.txt").write_text("old")
            staging = atomic_publish.make_staging_dir(target)
            (staging / "new.txt").write_text("new")
            atomic_publish.publish_dir(staging, target)
            self.assertEqual((target / "new.txt").read_text(), "new")
            self.assertFalse((target / "old.txt").exists())
            self.assertFalse(staging.exists())
            self.assertEqual([p.name for p in root.iterdir()], ["out"])

    def test_publish_fallback_restores_previous_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "out"
            target.mkdir(); (target / "old.txt").write_text("old")
            staging = atomic_publish.make_staging_dir(target)
            (staging / "new.txt").write_text("new")
            real_rename = atomic_publish.os.rename
            calls = {"n": 0}
            def flaky_rename(a, b):
                calls["n"] += 1
                if calls["n"] == 2:  # staging -> target fails
                    raise OSError("simulated rename failure")
                return real_rename(a, b)
            with mock.patch.object(atomic_publish, "_rename_exchange", return_value=False), \
                    mock.patch.object(atomic_publish.os, "rename", flaky_rename):
                with self.assertRaises(OSError):
                    atomic_publish.publish_dir(staging, target)
            self.assertEqual((target / "old.txt").read_text(), "old")  # previous preserved

    def test_switch_current_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "v1").mkdir(); (root / "v2").mkdir()
            atomic_publish.switch_current_symlink(root, "v1")
            self.assertEqual((root / "current").resolve(), (root / "v1").resolve())
            atomic_publish.switch_current_symlink(root, "v2")
            self.assertEqual((root / "current").resolve(), (root / "v2").resolve())
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["current", "v1", "v2"])

    def test_merged_rebuild_replaces_and_failure_preserves_previous(self):
        from build_merged_geosite_snapshot import build as build_merged
        ev = evidence()
        registry, _, _ = approved_registry(ev)
        records = fixture_records()
        with tempfile.TemporaryDirectory() as tmp:
            canonical = Path(tmp) / "canonical.jsonl"
            canonical.write_text("".join(json.dumps(r) + "\n" for r in records),
                                 encoding="utf-8")
            out = Path(tmp) / "merged"
            build_merged(canonical, ev, registry, out, "id-1")
            first = (out / "manifest.json").read_text()
            build_merged(canonical, ev, registry, out, "id-2")  # replace existing
            self.assertIn("id-2", (out / "manifest.json").read_text())
            drifted = rehash({**json.loads(json.dumps(ev)),
                              "canonical_input_sha256": "2" * 64})
            with self.assertRaises(ValueError):
                build_merged(canonical, drifted, registry, out, "id-3")
            self.assertIn("id-2", (out / "manifest.json").read_text())  # previous intact
            self.assertNotEqual(first, (out / "manifest.json").read_text())


if __name__ == "__main__":
    unittest.main()
