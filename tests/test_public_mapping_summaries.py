"""R4 gate tests: public tree keeps summaries only, detail stays internal.

User decision A (2027-01-01): reports/mapping-approvals/ holds counts,
batch ids, hashes and conclusions; per-item alias/registry/partial detail
must never be written there again. These tests scan the current public
tree and prove the scanner/CLI refuse detail if a future PR reintroduces it.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mapping_approval import (  # noqa: E402
    build_public_summaries, check_public_summaries, is_public_mapping_path,
    refuse_public_detail_path, scan_public_mapping_detail)

PUBLIC_DIR = ROOT / "reports/mapping-approvals"


def load(name):
    return json.loads((PUBLIC_DIR / name).read_text(encoding="utf-8"))


class CurrentPublicTreeTests(unittest.TestCase):
    def test_public_summaries_pass_gate(self):
        self.assertEqual(check_public_summaries(PUBLIC_DIR), [])

    def test_summaries_carry_counts_batches_hashes_not_detail(self):
        alias = load("alias.json")
        self.assertTrue(alias["summary_only"])
        # Pin upgrade 2027-01-02: the five /2 batches were formally
        # invalidated by the new upstream pins, revoked append-only, and
        # re-approved under new evidence (fresh 5% sample audit).
        self.assertEqual(alias["alias_count"], 2005)
        self.assertEqual({b["batch_id"]: b["alias_count"]
                          for b in alias["batches"]},
                         {"stage2-exact-set-v2-pin20270102": 1475,
                          "stage2-attribute-subset-v2-pin20270102": 12,
                          "stage2-matcher-equal-residual-v2-pin20270102": 435,
                          "stage2-leading-dot-single-label-v2-pin20270102": 53,
                          "stage2-matcher-subset-small-v2-pin20270102": 30})
        self.assertTrue(all(len(b["aliases_sha256"]) == 64
                            for b in alias["batches"]))
        registry = load("registry.json")
        self.assertTrue(registry["summary_only"])
        self.assertEqual(registry["active_approval_count"], 2005)
        # append-only history: /1 1,654+21, /2 1,465+19+430+48+25,
        # pin-upgrade re-approval 1,475+12+435+53+30
        self.assertEqual(sum(b.get("item_count", 0) for b in registry["batches"]),
                         1654 + 21 + 1465 + 19 + 430 + 48 + 25
                         + 1475 + 12 + 435 + 53 + 30)
        self.assertEqual(
            {b["revokes_batch_id"] for b in registry["batches"]
             if b["decision"] == "revoke"},
            {"stage2-exact-set-20270101", "stage2-attribute-subset-20270101",
             "stage2-exact-set-v2-20270101",
             "stage2-attribute-subset-v2-20270101",
             "stage2-matcher-equal-residual-v2-20270101",
             "stage2-leading-dot-single-label-v2-20270102",
             "stage2-matcher-subset-small-v2-20270102"})
        self.assertTrue(all(len(b["items_sha256"]) == 64
                            for b in registry["batches"]
                            if b["decision"] == "approve"))
        partial = load("partial-disjoint-report.json")
        self.assertEqual(partial["partial_tier_counts"],
                         {"attribute-subset": 12, "small-diff": 4,
                          "other": 420})
        self.assertEqual(partial["partial_tier_summaries"]["attribute-subset"]
                         ["decision_counts"], {"approved": 12})
        self.assertEqual(partial["disjoint_count"], 124)
        self.assertEqual(partial["disjoint_decision_counts"], {"approved": 118, "pending": 6})
        evidence = load("evidence-summary.json")
        self.assertEqual(evidence["candidate_count"], 2035)
        for summary in (alias, registry, partial, evidence):
            self.assertIs(summary["public_export_allowed"], False)
            ref = summary["internal_detail_file"]
            self.assertEqual(len(ref["sha256"]), 64)
            self.assertGreater(ref["byte_size"], 0)


class ScannerRejectsDetailTests(unittest.TestCase):
    def test_detail_shapes_rejected(self):
        cases = [
            {"aliases": [{"sing_source_label": "a", "v2fly_base_label": "a"}]},
            {"batches": [{"items": [{"sing_source_label": "a"}]}]},
            {"sampling": {"sample_mapping_keys": ['["same-name-base-label","a","a",null]']}},
            {"partial_tiers": {"other": [{"sing_source_label": "a"}]}},
            {"disjoint": [{"v2fly_base_label": "a"}]},
            {"nested": {"semantic_sha256": "0" * 64}},
            {"note": '["attribute-variant-to-base-label","a@cn","a","cn"]'},
        ]
        for case in cases:
            self.assertTrue(scan_public_mapping_detail(case), case)

    def test_counts_and_hashes_allowed(self):
        ok = {"review_class_counts": {"disjoint": 24, "exact-set": 1654},
              "items_sha256": "0" * 64, "sample_keys_sha256": "1" * 64,
              "alias_count": 1675, "public_export_allowed": False}
        self.assertEqual(scan_public_mapping_detail(ok), [])

    def test_gate_rejects_detail_file_in_public_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "alias.json").write_text(json.dumps(
                {"aliases": [{"sing_source_label": "a"}],
                 "public_export_allowed": False}), encoding="utf-8")
            self.assertTrue(check_public_summaries(Path(tmp)))


class SummaryBuilderTests(unittest.TestCase):
    def test_build_from_internal_detail_yields_clean_summaries(self):
        detail = {
            "alias.json": {"schema_version": "1.0.0", "alias_count": 1,
                           "aliases": [{"mapping_batch_id": "b1",
                                        "mapping_type": "same-name-base-label",
                                        "sing_source_label": "a",
                                        "v2fly_base_label": "a"}],
                           "license_status": "review",
                           "public_export_allowed": False},
            "registry.json": {"schema_version": "1.0.0", "batches": [{
                "batch_id": "b1", "decision": "approve", "item_count": 1,
                "items_sha256": "0" * 64,
                "items": [{"mapping_type": "same-name-base-label",
                           "sing_source_label": "a",
                           "v2fly_base_label": "a", "attribute": None}],
                "sampling": {"rate": 1.0, "sample_count": 1,
                             "sample_keys_sha256": "1" * 64,
                             "sample_mapping_keys": ["k"],
                             "audit_result": "pass", "audit_error_count": 0},
                "public_export_allowed": False}],
                "public_export_allowed": False},
            "evidence-summary.json": {"candidate_count": 1,
                                      "public_export_allowed": False},
            "partial-disjoint-report.json": {
                "partial_tier_counts": {"other": 1},
                "partial_tiers": {"other": [{"decision": "pending",
                                             "sing_source_label": "a"}]},
                "disjoint_count": 0, "disjoint": [],
                "public_export_allowed": False},
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in detail.items():
                Path(tmp, name).write_text(json.dumps(data), encoding="utf-8")
            summaries = build_public_summaries(Path(tmp))
        for name, summary in summaries.items():
            self.assertEqual(scan_public_mapping_detail(summary), [], name)
            self.assertTrue(summary["summary_only"], name)
        self.assertEqual(summaries["alias.json"]["alias_count"], 1)
        self.assertEqual(
            summaries["registry.json"]["active_approval_count"], 1)


class CliRefusesPublicDetailPathTests(unittest.TestCase):
    def test_path_detection(self):
        self.assertTrue(is_public_mapping_path(
            "reports/mapping-approvals/alias.json"))
        self.assertTrue(is_public_mapping_path(
            "/repo/reports/mapping-approvals/registry.json"))
        self.assertFalse(is_public_mapping_path("/internal/alias.json"))
        with self.assertRaisesRegex(ValueError, "summaries only"):
            refuse_public_detail_path(
                Path("reports/mapping-approvals/alias.json"), "alias")

    def test_cli_alias_and_approve_refuse_public_output(self):
        tool = str(ROOT / "tools/mapping_approval.py")
        for argv in (
                ["alias", "--evidence", "x.json", "--registry", "y.json",
                 "--output", "reports/mapping-approvals/alias.json"],
                ["approve", "--evidence", "x.json", "--sample", "s.json",
                 "--audit", "a.json",
                 "--registry", "reports/mapping-approvals/registry.json",
                 "--batch-id", "b", "--approved-by", "u",
                 "--approved-at", "2027-01-01"],
                ["report-partial-disjoint", "--evidence", "x.json",
                 "--canonical", "c.jsonl",
                 "--output",
                 "reports/mapping-approvals/partial-disjoint-report.json"]):
            proc = subprocess.run([sys.executable, tool, *argv], cwd=ROOT,
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, argv)
            self.assertIn("summaries only", proc.stderr, argv)


if __name__ == "__main__":
    unittest.main()
