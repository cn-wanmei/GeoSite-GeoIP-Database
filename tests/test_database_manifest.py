import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from validate_database_manifest import DEFAULT_SCHEMA, validate_manifest  # noqa: E402

SCHEMA = json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))
FIXTURES = ROOT / "tests" / "fixtures"


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class DatabaseManifestTests(unittest.TestCase):
    def test_internal_review_source_is_valid_but_not_public(self):
        manifest = load_fixture("database_manifest_internal_review.json")
        self.assertEqual(validate_manifest(manifest, SCHEMA), [])

    def test_dbip_public_fixture_requires_and_carries_all_obligations(self):
        manifest = load_fixture("database_manifest_dbip_public.json")
        self.assertEqual(validate_manifest(manifest, SCHEMA), [])

    def test_review_source_cannot_be_public(self):
        manifest = load_fixture("database_manifest_internal_review.json")
        manifest["publication_target"] = "public"
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("license status review" in error for error in errors))
        self.assertTrue(any("public distribution not allowed" in error for error in errors))

    def test_missing_obligation_coverage_blocks_publication(self):
        manifest = load_fixture("database_manifest_dbip_public.json")
        manifest["obligation_coverage"].pop()
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("missing obligation coverage" in error for error in errors))

    def test_pending_obligation_blocks_publication(self):
        manifest = load_fixture("database_manifest_dbip_public.json")
        manifest["obligation_coverage"][0]["status"] = "pending"
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("pending obligation blocks publication" in error for error in errors))

    def test_provenance_must_resolve_to_snapshot(self):
        manifest = load_fixture("database_manifest_internal_review.json")
        manifest["records"][0]["provenance"][0]["snapshot_id"] = "missing-snapshot"
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("unknown source snapshot" in error for error in errors))

    def test_provenance_cannot_reference_unknown_obligation(self):
        manifest = load_fixture("database_manifest_dbip_public.json")
        manifest["records"][0]["provenance"][0]["obligation_ids"].append("not-defined")
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("unknown obligation" in error for error in errors))

    def test_provenance_must_carry_all_source_obligations(self):
        manifest = load_fixture("database_manifest_dbip_public.json")
        manifest["records"][0]["provenance"][0]["obligation_ids"].remove("dbip-web-link")
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("drops source obligation dbip-web-link" in error for error in errors))

    def test_duplicate_snapshot_identity_is_rejected(self):
        manifest = load_fixture("database_manifest_internal_review.json")
        manifest["source_snapshots"].append(copy.deepcopy(manifest["source_snapshots"][0]))
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("duplicate source snapshot" in error for error in errors))

    def test_temporary_snapshot_requires_delete_after(self):
        manifest = load_fixture("database_manifest_internal_review.json")
        snapshot = manifest["source_snapshots"][0]
        snapshot["retention_policy"] = "temporary-processing-only"
        errors = validate_manifest(manifest, SCHEMA)
        self.assertTrue(any("delete_after" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
