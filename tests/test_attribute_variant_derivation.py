"""Sing A+C derivation summary + pending-30 closure guards (2027-01-02)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from attribute_variant_derivation import derive  # noqa: E402
from mapping_approval import check_public_summaries  # noqa: E402


def record(label, value, attrs=None, matcher="domain_suffix"):
    return {"dataset_kind": "geosite", "target_label": label,
            "matcher_type": matcher, "matcher_value": value,
            "rule_attributes": attrs or []}


class DeriveTest(unittest.TestCase):
    def test_counts_and_proofs(self):
        rows = [
            record("acfun", "ads.example.com", ["ads", "telemetry"]),
            record("acfun", "acfun.example.com"),
            record("google", "ad.example.com", ["ads"]),
            record("google", "both.example.com", ["ads", "telemetry"]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "canonical.jsonl")
            path.write_text("".join(json.dumps(r) + "\n" for r in rows))
            summary = derive(path, "0" * 40)
        self.assertEqual(summary["base_label_count"], 2)
        self.assertEqual(summary["exact_set_variant_count"], 3)
        self.assertEqual(summary["single_attribute_variant_count"], 4)
        self.assertEqual(summary["variant_category_count_after"], 6)
        # acfun@ads, acfun@telemetry, google@telemetry are new.
        self.assertEqual(summary["new_single_attribute_variant_count"], 3)
        self.assertEqual(
            summary["new_single_attribute_variant_rule_count"], 3)
        # google@ads grows by the ads+telemetry rule.
        self.assertEqual(summary["grown_single_attribute_variant_count"], 1)
        self.assertEqual(
            summary["grown_single_attribute_added_value_count"], 1)
        self.assertFalse(summary["sing_data_read"])
        self.assertTrue(summary["summary_only"])


class PublicSummaryTest(unittest.TestCase):
    def test_attribute_variant_summary_pin_20270102(self):
        summary = json.loads(
            (ROOT / "reports/attribute-variants/summary.json").read_text())
        self.assertEqual(summary["canonical_record_count"], 122094)
        self.assertEqual(summary["base_label_count"], 1572)
        self.assertEqual(summary["variant_category_count_before"], 502)
        self.assertEqual(summary["variant_category_count_after"], 602)
        self.assertEqual(summary["new_single_attribute_variant_count"], 100)
        self.assertEqual(
            summary["new_single_attribute_variant_rule_count"], 734)
        self.assertEqual(summary["grown_single_attribute_variant_count"],
                         101)
        self.assertEqual(
            summary["grown_single_attribute_added_value_count"], 2444)
        self.assertEqual(summary["license"], "MIT")
        self.assertFalse(summary["sing_data_read"])

    def test_pending30_closure_summary(self):
        summary = json.loads(
            (ROOT / "reports/mapping-approvals/"
             "pending30-closure-summary.json").read_text())
        self.assertEqual(summary["active_total"], 2005)
        self.assertEqual(summary["pending_total"], 30)
        self.assertEqual(
            sum(summary["conclusion_distribution"].values()), 30)
        self.assertEqual(summary["conclusions"],
                         {"permanent_separate": 8, "keep_pending": 22,
                          "approved_in_this_closure": 0})
        self.assertIs(summary["public_export_allowed"], False)
        self.assertEqual(summary["license_status"], "review")
        self.assertEqual(
            len(summary["internal_detail_file"]["sha256"]), 64)

    def test_public_reports_pass_r4_gate(self):
        self.assertEqual(check_public_summaries(ROOT / "reports"), [])


if __name__ == "__main__":
    unittest.main()
