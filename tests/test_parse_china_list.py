import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from parse_china_list import CATEGORIES, DATA_FILE, parse_line, parse_tree
from validate_geosite_rule_records import validate_jsonl

COMMIT = "c" * 40
CONTENT = (
    "# comment\n"
    "\n"
    "server=/Example.COM/114.114.114.114\n"
    "server=/example.com/114.114.114.114\n"
    "server=/cn/114.114.114.114\n"
    "server=/xn--fiqs8s/114.114.114.114\n"
)


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def write_fixture(root: Path, content: str = CONTENT, **manifest_overrides) -> tuple[Path, Path]:
    data = content.encode()
    (root / DATA_FILE).write_bytes(data)
    manifest = {
        "schema_version": "1.0.0",
        "source_id": "geosite.felixonmars.dnsmasq-china-list",
        "upstream_repository": "felixonmars/dnsmasq-china-list",
        "commit_sha": COMMIT,
        "license": "WTFPL",
        "license_scope": "repository",
        "captured_at": "2027-01-02T00:00:00Z",
        "file_count": 1,
        "files": [{
            "path": DATA_FILE,
            "git_blob_sha": blob_sha(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
        }],
    }
    manifest.update(manifest_overrides)
    manifest_path = root / "UPSTREAM_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return root, manifest_path


class ParseChinaListTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_reconciles_every_line(self):
        data_root, manifest = write_fixture(self.root)
        records, summary = parse_tree(data_root, manifest)
        self.assertEqual(summary["total_lines"], 6)
        self.assertEqual(summary["comment_lines"], 1)
        self.assertEqual(summary["blank_lines"], 1)
        self.assertEqual(summary["parsed_record_count"], 4)
        self.assertEqual(summary["unique_domain_count"], 3)
        self.assertEqual(summary["duplicate_record_count"], 1)
        self.assertEqual(summary["single_label_count"], 2)
        self.assertEqual(summary["category"], "china-list")
        self.assertEqual(summary["resolver_counts"], {"114.114.114.114": 4})
        for record in records:
            self.assertEqual(record["source_label"], "china-list")
            self.assertNotIn(record["source_label"], {"cn", "geolocation-cn"})
            self.assertEqual(record["rule_type"], "domain_suffix")
            self.assertEqual(record["source_snapshot"]["license"], "WTFPL")
            self.assertEqual(record["source_snapshot"]["license_status"], "approved")
            self.assertIs(record["public_export_allowed"], False)
        self.assertEqual(records[0]["rule_value"], "example.com")

    def test_records_validate_against_schema(self):
        data_root, manifest = write_fixture(self.root)
        records, _ = parse_tree(data_root, manifest)
        jsonl = self.root / "china.jsonl"
        jsonl.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
        count, errors = validate_jsonl(jsonl, ROOT / "schemas/china-list-rule-record.schema.json")
        self.assertEqual(count, 4)
        self.assertEqual(errors, [])

    def test_google_apple_cn_are_exact_domain(self):
        # Vendor lists: google-cn/apple-cn, domain (full/exact) only,
        # MetaCubeX-equivalent; never domain_suffix widening.
        contents = {
            "google-cn": "\n\n# Google\nserver=/www.gstatic.com/114.114.114.114\n"
                         "server=/265.com/114.114.114.114\n",
            "apple-cn": "server=/apps.apple.com/114.114.114.114\n"
                        "server=/a1.mzstatic.com/114.114.114.114\n",
        }
        files = []
        for category, content in contents.items():
            data = content.encode()
            (self.root / CATEGORIES[category][0]).write_bytes(data)
            files.append({"path": CATEGORIES[category][0],
                          "git_blob_sha": blob_sha(data),
                          "sha256": hashlib.sha256(data).hexdigest(),
                          "size_bytes": len(data)})
        manifest = {
            "source_id": "geosite.felixonmars.dnsmasq-china-list",
            "upstream_repository": "felixonmars/dnsmasq-china-list",
            "commit_sha": COMMIT, "license": "WTFPL",
            "license_scope": "repository", "files": files,
        }
        manifest_path = self.root / "UPSTREAM_MANIFEST.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        for category, expected_lines in (("google-cn", 5), ("apple-cn", 2)):
            records, summary = parse_tree(self.root, manifest_path, category)
            self.assertEqual(summary["category"], category)
            self.assertEqual(summary["matcher_type"], "domain")
            self.assertEqual(summary["total_lines"], expected_lines)
            self.assertEqual(summary["parsed_record_count"], 2)
            self.assertEqual(summary["unique_domain_count"], 2)
            for record in records:
                self.assertEqual(record["source_label"], category)
                self.assertNotIn(record["source_label"],
                                 {"cn", "geolocation-cn", "google", "apple"})
                self.assertEqual(record["rule_type"], "domain")
            jsonl = self.root / f"{category}.jsonl"
            jsonl.write_text("".join(json.dumps(r) + "\n" for r in records),
                             encoding="utf-8")
            count, errors = validate_jsonl(
                jsonl, ROOT / "schemas/china-list-rule-record.schema.json")
            self.assertEqual((count, errors), (2, []))
            # Schema allOf: widening google-cn to domain_suffix fails.
            widened = [dict(r, rule_type="domain_suffix") for r in records]
            jsonl.write_text("".join(json.dumps(r) + "\n" for r in widened),
                             encoding="utf-8")
            _count, errors = validate_jsonl(
                jsonl, ROOT / "schemas/china-list-rule-record.schema.json")
            self.assertTrue(errors)
        with self.assertRaisesRegex(ValueError, "unknown china-list category"):
            parse_tree(self.root, manifest_path, "bogus-nxdomain")

    def test_wtfpl_gate_rejects_other_license(self):
        data_root, manifest = write_fixture(self.root, license="MIT")
        with self.assertRaisesRegex(ValueError, "WTFPL approval covers this source only"):
            parse_tree(data_root, manifest)

    def test_review_status_rejected_when_present(self):
        data_root, manifest = write_fixture(self.root, license_status="review")
        with self.assertRaisesRegex(ValueError, "license_status"):
            parse_tree(data_root, manifest)

    def test_hash_drift_rejected(self):
        data_root, manifest = write_fixture(self.root)
        (data_root / DATA_FILE).write_text(CONTENT + "server=/extra.example/1.1.1.1\n")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            parse_tree(data_root, manifest)

    def test_unknown_directive_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unsupported china-list line"):
            parse_line("bogus-nxdomain=114.114.114.114")
        with self.assertRaisesRegex(ValueError, "unsupported china-list line"):
            parse_line("address=/example.com/1.2.3.4")
        data_root, manifest = write_fixture(
            self.root, "server=/ok.example/1.1.1.1\nserver=/bad_domain!.example/1.1.1.1\n")
        with self.assertRaisesRegex(ValueError, "invalid china-list domain"):
            parse_tree(data_root, manifest)

    def test_leading_dot_and_wildcard_rejected(self):
        for line in ("server=/.example.com/1.1.1.1", "server=/*.example.com/1.1.1.1"):
            with self.assertRaises(ValueError):
                parse_line(line)


if __name__ == "__main__":
    unittest.main()
