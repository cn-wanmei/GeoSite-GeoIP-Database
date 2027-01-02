import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from parse_dbip_country_lite import ATTRIBUTION, parse  # noqa: E402

CSV = (b"1.0.0.0,1.0.0.255,AU\n1.0.1.0,1.0.3.255,CN\n"
       b"2001:db8::,2001:db8::ffff,ZZ\n")


def fixture(base: Path, csv_data: bytes = CSV, **manifest_overrides) -> Path:
    data_root = base / "2027-01"
    data_root.mkdir(parents=True)
    gz = gzip.compress(csv_data, mtime=0)
    (data_root / "dbip-country-lite-2027-01.csv.gz").write_bytes(gz)
    license_data = b"Attribution 4.0 International fixture\n"
    (data_root / "LICENSE-CC-BY-4.0.txt").write_bytes(license_data)
    manifest = {
        "source_id": "geoip.dbip.lite",
        "upstream_repository": "DB-IP official download portal",
        "download_url": "https://download.db-ip.com/free/dbip-country-lite-2027-01.csv.gz",
        "release": "2027-01",
        "license": "CC-BY-4.0",
        "license_scope": "dataset",
        "license_status": "approved-with-obligations",
        "attribution": ATTRIBUTION,
        "captured_at": "2027-01-02T00:00:00Z",
        "official_md5": hashlib.md5(csv_data).hexdigest(),
        "official_sha1": hashlib.sha1(csv_data).hexdigest(),
        "license_file": "LICENSE-CC-BY-4.0.txt",
        "license_sha256": hashlib.sha256(license_data).hexdigest(),
        "files": [{
            "path": "dbip-country-lite-2027-01.csv.gz",
            "sha256": hashlib.sha256(gz).hexdigest(),
            "size_bytes": len(gz),
            "decompressed_sha256": hashlib.sha256(csv_data).hexdigest(),
            "decompressed_size_bytes": len(csv_data),
            "record_count": 3,
            "country_count": 3,
            "cidr_count": 4,
        }],
    }
    manifest.update(manifest_overrides)
    (data_root / "UPSTREAM_MANIFEST.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    return data_root


class ParseDbipTests(unittest.TestCase):
    def test_ranges_decompose_to_geoip_country_cidrs(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            summary = parse(fixture(base), base / "out")
            self.assertEqual(summary["category"], "geoip-country")
            self.assertEqual(summary["semantics"], "ip-geolocation-country")
            self.assertEqual(summary["range_records"], 3)
            self.assertEqual(summary["canonical_records"], 4)
            self.assertEqual(summary["cn_cidrs"], 2)
            self.assertEqual(summary["unknown_zz_cidrs"], 1)
            records = [json.loads(line) for line in
                       (base / "out/dbip-country-lite.records.jsonl")
                       .read_text(encoding="utf-8").splitlines()]
            self.assertEqual(
                {(r["country_code"], r["prefix"]) for r in records},
                {("AU", "1.0.0.0/24"), ("CN", "1.0.1.0/24"),
                 ("CN", "1.0.2.0/23"), ("ZZ", "2001:db8::/112")})
            self.assertTrue(all(
                r["semantics"] == "ip-geolocation-country"
                and r["dataset_kind"] == "ip-prefix" for r in records))
            source_file = json.loads(
                (base / "out/dbip-country-lite.source-files.jsonl")
                .read_text(encoding="utf-8"))
            self.assertEqual(source_file["attribution"], ATTRIBUTION)
            self.assertEqual(source_file["license"], "CC-BY-4.0")

    def test_attribution_drift_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaisesRegex(ValueError, "attribution"):
                parse(fixture(base, attribution="someone else"), base / "out")

    def test_overlap_refused(self):
        bad = b"1.0.0.0,1.0.0.255,AU\n1.0.0.128,1.0.1.255,CN\n2001:db8::,2001:db8::ffff,ZZ\n"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaisesRegex(ValueError, "overlaps"):
                parse(fixture(base, csv_data=bad), base / "out")


if __name__ == "__main__":
    unittest.main()
