"""Loyalsoldier GEOIP service parser guards (geoip-service)."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from parse_loyalsoldier_geoip_service import (  # noqa: E402
    ATTRIBUTION, parse)

DATA = {
        "cloudflare": b"192.0.3.0/24\n",
        "cloudfront": b"192.0.4.0/24\n",
        "facebook": b"192.0.5.0/24\n",
        "fastly": b"192.0.6.0/24\n",
        "private": b"10.0.0.0/8\n",
        "tor": b"192.0.7.0/24\n",
    "google": b"192.0.2.0/24\n2001:db8::/32\n",
    "netflix": b"198.51.100.0/24\n",
    "telegram": b"203.0.113.0/24\n",
    "twitter": b"2001:db8:1::/48\n",
}


def build_archive(root: Path, manifest_mutate=None) -> Path:
    archive = root / "202612310016"
    files = []
    for category, data in DATA.items():
        path = archive / "text" / f"{category}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        v6 = sum(1 for line in data.splitlines() if b":" in line)
        files.append({
            "category": category, "path": f"text/{category}.txt",
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
            "record_count": data.count(b"\n"),
            "cidr_count_ipv4": data.count(b"\n") - v6,
            "cidr_count_ipv6": v6,
        })
    manifest = {
        "source_id": "geoip.loyalsoldier.geoip",
        "release": "202612310016",
        "release_commit_sha": "5" * 40,
        "license": "CC-BY-SA-4.0 AND GPL-3.0-only",
        "license_scope": "repository",
        "license_status": "approved-with-obligations",
        "attribution": ATTRIBUTION,
        "captured_at": "2027-01-02T00:00:00Z",
        "file_count": 10,
        "total_records": 11,
        "license_files": [
            {"path": "LICENSE-CC-BY-SA-4.0.txt", "sha256": "a" * 64},
            {"path": "LICENSE-GPL-3.0.txt", "sha256": "b" * 64},
        ],
        "files": files,
    }
    if manifest_mutate:
        manifest_mutate(manifest)
    (archive / "UPSTREAM_MANIFEST.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    return archive


class ParseLoyalsoldierGeoipServiceTests(unittest.TestCase):
    def test_parse_categories_semantics_attribution(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build_archive(Path(tmp))
            out = Path(tmp) / "out"
            summary = parse(archive, out)
            self.assertEqual(summary["category"], "geoip-service")
            self.assertEqual(summary["semantics"], "service-prefix")
            self.assertEqual(summary["canonical_records"], 11)
            self.assertEqual(summary["google_records"], 2)
            self.assertIn("MaxMind", summary["attribution"])
            records = [json.loads(line) for line in
                       (out / "loyalsoldier-geoip-service.records.jsonl")
                       .read_text(encoding="utf-8").splitlines()]
            self.assertEqual(
                {(r["category"], r["prefix"]) for r in records},
                {("cloudflare", "192.0.3.0/24"), ("cloudfront", "192.0.4.0/24"),
                 ("facebook", "192.0.5.0/24"), ("fastly", "192.0.6.0/24"),
                 ("private", "10.0.0.0/8"), ("tor", "192.0.7.0/24"),
                 ("google", "192.0.2.0/24"), ("google", "2001:db8::/32"),
                 ("netflix", "198.51.100.0/24"),
                 ("telegram", "203.0.113.0/24"),
                 ("twitter", "2001:db8:1::/48")})
            self.assertTrue(all(
                r["semantics"] == "service-prefix"
                and r["country_code"] is None for r in records))
            source_files = [json.loads(line) for line in
                            (out / "loyalsoldier-geoip-service"
                             ".source-files.jsonl")
                            .read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(source_files), 10)
            self.assertTrue(all(
                len(e["license_files"]) == 2 for e in source_files))

    def test_license_drift_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build_archive(
                Path(tmp),
                lambda m: m.update(license="CC-BY-SA-4.0"))
            with self.assertRaises(ValueError):
                parse(archive, Path(tmp) / "out")

    def test_hash_drift_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build_archive(Path(tmp))
            (archive / "text" / "google.txt").write_bytes(
                b"192.0.2.0/25\n2001:db8::/32\n")
            with self.assertRaises(ValueError):
                parse(archive, Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
