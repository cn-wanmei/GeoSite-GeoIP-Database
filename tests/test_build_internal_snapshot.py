import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_internal_snapshot import BuildError, CHINA_PIN, IPVERSE_PINS, LOYAL_ATTRIBUTION, LOYAL_PIN, V2FLY_PIN, build_snapshot, prune
from validate_internal_snapshot import validate_snapshot

NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def manifest_item(path: str, data: bytes) -> dict:
    return {"path": path, "git_blob_sha": blob_sha(data),
            "sha256": hashlib.sha256(data).hexdigest(), "size_bytes": len(data)}


def write(path: Path, data: bytes) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def build_fixture_source(root: Path) -> None:
    # --- v2fly (2 labels, include with attribute filter) ---
    v2fly = root / "sources/geosite/v2fly/domain-list-community"
    files = {
        "google": b"domain:example.com @cn\nfull:www.example.com\n",
        "cn": b"include:google @cn\ndomain:example.cn\n",
    }
    entries = []
    for label, data in sorted(files.items()):
        write(v2fly / "data" / label, data)
        entries.append(manifest_item(f"data/{label}", data))
    commit = V2FLY_PIN["upstream_commit"]
    write(v2fly / "LICENSE", b"MIT fixture license\n")
    write(v2fly / "UPSTREAM_MANIFEST.json", json.dumps({
        "schema_version": "1.0.0",
        "source_id": "geosite.v2fly.domain-list-community",
        "upstream_repository": "v2fly/domain-list-community",
        "commit_sha": commit,
        "license": "MIT",
        "license_scope": "repository",
        "license_status": "approved",
        "license_evidence_url": f"https://github.com/v2fly/domain-list-community/blob/{commit}/LICENSE",
        "captured_at": "2027-01-01T00:00:00Z",
        "file_count": len(entries),
        "files": entries,
    }).encode())

    # --- china-list (felixonmars, WTFPL, own category) ---
    china = root / "sources/geosite/felixonmars/dnsmasq-china-list"
    china_data = (b"# fixture\nserver=/example.com/114.114.114.114\n"
                  b"server=/example.com/114.114.114.114\nserver=/cn/114.114.114.114\n")
    write(china / "accelerated-domains.china.conf", china_data)
    google_data = (b"\n\n# Google\nserver=/www.gstatic.com/114.114.114.114\n"
                   b"server=/265.com/114.114.114.114\n")
    write(china / "google.china.conf", google_data)
    apple_data = (b"server=/apps.apple.com/114.114.114.114\n"
                  b"server=/a1.mzstatic.com/114.114.114.114\n")
    write(china / "apple.china.conf", apple_data)
    china_license = write(china / "LICENSE", b"WTFPL fixture license\n")
    write(china / "UPSTREAM_MANIFEST.json", json.dumps({
        "schema_version": "1.0.0",
        "source_id": "geosite.felixonmars.dnsmasq-china-list",
        "upstream_repository": "felixonmars/dnsmasq-china-list",
        "commit_sha": CHINA_PIN["upstream_commit"],
        "license": "WTFPL",
        "license_scope": "repository",
        "license_sha256": hashlib.sha256(china_license).hexdigest(),
        "captured_at": "2027-01-02T00:00:00Z",
        "file_count": 3,
        "files": [manifest_item("accelerated-domains.china.conf", china_data),
                  manifest_item("google.china.conf", google_data),
                  manifest_item("apple.china.conf", apple_data)],
    }).encode())

    # --- DB-IP Country Lite (CC BY 4.0, geoip-country) ---
    dbip = root / "sources/geoip/dbip/country-lite/2027-01"
    dbip_csv = (b"1.0.0.0,1.0.0.255,AU\n1.0.1.0,1.0.3.255,CN\n"
                b"2001:db8::,2001:db8::ffff,ZZ\n")
    dbip_gz = gzip.compress(dbip_csv, mtime=0)
    write(dbip / "dbip-country-lite-2027-01.csv.gz", dbip_gz)
    dbip_license = write(dbip / "LICENSE-CC-BY-4.0.txt",
                         b"CC BY 4.0 fixture legalcode\n")
    write(dbip / "UPSTREAM_MANIFEST.json", json.dumps({
        "schema_version": "1.0.0",
        "source_id": "geoip.dbip.lite",
        "upstream_repository": "DB-IP official download portal",
        "download_url": "https://download.db-ip.com/free/dbip-country-lite-2027-01.csv.gz",
        "release": "2027-01",
        "license": "CC-BY-4.0",
        "license_scope": "dataset",
        "license_status": "approved-with-obligations",
        "attribution": "IP Geolocation by DB-IP — https://db-ip.com",
        "captured_at": "2027-01-02T00:00:00Z",
        "official_md5": hashlib.md5(dbip_csv).hexdigest(),
        "official_sha1": hashlib.sha1(dbip_csv).hexdigest(),
        "license_file": "LICENSE-CC-BY-4.0.txt",
        "license_sha256": hashlib.sha256(dbip_license).hexdigest(),
        "file_count": 1,
        "files": [{
            "path": "dbip-country-lite-2027-01.csv.gz",
            "sha256": hashlib.sha256(dbip_gz).hexdigest(),
            "size_bytes": len(dbip_gz),
            "decompressed_sha256": hashlib.sha256(dbip_csv).hexdigest(),
            "decompressed_size_bytes": len(dbip_csv),
            "record_count": 3, "country_count": 3, "cidr_count": 4,
        }],
    }).encode())

    # --- Loyalsoldier GEOIP service sets (CC-BY-SA/GPL + MaxMind) ---
    loyal = root / "sources/geoip/loyalsoldier/service/202612310016"
    loyal_data = {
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
    loyal_files = []
    for category, data in loyal_data.items():
        write(loyal / "text" / f"{category}.txt", data)
        v6 = sum(1 for line in data.splitlines() if b":" in line)
        loyal_files.append({
            "category": category, "path": f"text/{category}.txt",
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
            "record_count": data.count(b"\n"),
            "cidr_count_ipv4": data.count(b"\n") - v6,
            "cidr_count_ipv6": v6,
        })
    loyal_cc = write(loyal / "LICENSE-CC-BY-SA-4.0.txt",
                     b"CC BY-SA 4.0 fixture legalcode\n")
    loyal_gpl = write(loyal / "LICENSE-GPL-3.0.txt",
                      b"GPL 3.0 fixture license\n")
    write(loyal / "UPSTREAM_MANIFEST.json", json.dumps({
        "schema_version": "1.0.0",
        "source_id": "geoip.loyalsoldier.geoip",
        "upstream_repository": "Loyalsoldier/geoip",
        "release": LOYAL_PIN["upstream_release"],
        "release_commit_sha": LOYAL_PIN["release_commit"],
        "license": "CC-BY-SA-4.0 AND GPL-3.0-only",
        "license_scope": "repository",
        "license_status": "approved-with-obligations",
        "attribution": LOYAL_ATTRIBUTION,
        "captured_at": "2027-01-02T00:00:00Z",
        "file_count": 10,
        "total_records": 11,
        "license_files": [
            {"path": "LICENSE-CC-BY-SA-4.0.txt",
             "sha256": hashlib.sha256(loyal_cc).hexdigest(),
             "size_bytes": len(loyal_cc)},
            {"path": "LICENSE-GPL-3.0.txt",
             "sha256": hashlib.sha256(loyal_gpl).hexdigest(),
             "size_bytes": len(loyal_gpl)},
        ],
        "files": loyal_files,
    }).encode())

    # --- ipverse four products, one structured file each (+ alternatives) ---
    prefix_doc = lambda extra: json.dumps({**extra, "prefixes": {"ipv4": ["192.0.2.0/24"], "ipv6": []}}).encode()
    product_files = {
        "as-ip-blocks": {
            "as/64500/aggregated.json": prefix_doc({
                "asn": 64500,
                "metadata": {"handle": "FIXTURE", "description": "Fixture AS",
                             "country": "China", "countryCode": "CN"},
            }),
            "as/64500/ipv4-aggregated.txt": b"192.0.2.0/24\n",
        },
        "as-metadata": {
            "as.csv": b"asn,handle,description,country-code\n64500,FIXTURE,Fixture AS,CN\n",
            "as.json": json.dumps([{"asn": 64500, "metadata": {"handle": "FIXTURE", "description": "Fixture AS", "countryCode": "CN"}}]).encode(),
        },
        "country-ip-blocks": {
            "cn/aggregated.json": prefix_doc({
                "country": "China", "countryCode": "CN", "delegationStatus": ["allocated"],
            }),
            "cn/ipv4-aggregated.txt": b"192.0.2.0/24\n",
        },
        "geo-ip-blocks": {
            "cn/aggregated.json": prefix_doc({"country": "China", "countryCode": "CN"}),
            "cn/ipv4-aggregated.txt": b"192.0.2.0/24\n",
        },
    }
    validation_counts = {"as-ip-blocks": 2, "as-metadata": 2, "country-ip-blocks": 2, "geo-ip-blocks": 2}
    for product, pin in IPVERSE_PINS.items():
        commit = pin["upstream_commit"]
        base = root / f"sources/geoip/ipverse/{product}/{commit}"
        license_data = write(base / "LICENSE", b"CC0 fixture license\n")
        readme_data = write(base / "README.md", b"fixture readme\n")
        items = []
        total = 0
        for relative, data in sorted(product_files[product].items()):
            write(base / relative, data)
            items.append(manifest_item(relative, data))
            total += len(data)
        summary_dir = root / f"manifests/generated/geoip/ipverse/{product}"
        manifest_jsonl = f"manifests/generated/geoip/ipverse/{product}/{commit}.jsonl"
        write(root / manifest_jsonl,
              "".join(json.dumps(item) + "\n" for item in items).encode())
        write(summary_dir / f"{commit}.json", json.dumps({
            "schema_version": "1.0.0",
            "source_id": pin["source_id"],
            "product": product,
            "upstream_repository": pin["upstream_repository"],
            "commit_sha": commit,
            "tree_sha": "1" * 40,
            "captured_at": "2027-01-01T00:00:00Z",
            "data_file_count": len(items),
            "data_total_bytes": total,
            "validation_record_count": validation_counts[product],
            "metadata_warning_count": 0,
            "manifest_jsonl": manifest_jsonl,
            "manifest_record_count": len(items),
            "license": "CC0-1.0",
            "license_scope": pin["license_scope"],
            "license_file_sha256": hashlib.sha256(license_data).hexdigest(),
            "license_file_blob_sha": blob_sha(license_data),
            "readme_sha256": hashlib.sha256(readme_data).hexdigest(),
            "readme_blob_sha": blob_sha(readme_data),
            "public_distribution_allowed": True,
        }).encode())


class BuildInternalSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.source = base / "source"
        self.output = base / "snapshots"
        build_fixture_source(self.source)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, **kwargs):
        kwargs.setdefault("source_commit", "f" * 40)
        kwargs.setdefault("database_commit", "0" * 40)
        kwargs.setdefault("min_free_bytes", 0)
        kwargs.setdefault("now", NOW)
        return build_snapshot(self.source, self.output, **kwargs)

    def test_end_to_end_fixture_build(self):
        result = self.build()
        snapshot = Path(result["path"])
        self.assertFalse(result["idempotent"])
        self.assertEqual(validate_snapshot(snapshot), [])
        self.assertEqual((self.output / "current").resolve(), snapshot.resolve())
        manifest = json.loads((snapshot / "manifest.json").read_text(encoding="utf-8"))
        self.assertIs(manifest["public_export"], False)
        self.assertEqual(manifest["publication_target"], "internal")
        self.assertEqual(len(manifest["sources"]), 8)
        self.assertTrue(all(s["license_status"] == "approved" for s in manifest["sources"]))
        self.assertEqual(manifest["counts"]["v2fly"], {
            "source_files": 2, "parsed_records": 4, "include_refs": 1,
            "expanded_contributions": 4, "canonical_records": 4, "labels": 2,
            "expanded_records_with_attributes": 2,
        })
        self.assertEqual(manifest["counts"]["ipverse"]["source_files"], 8)
        self.assertEqual(manifest["counts"]["ipverse"]["normalized_records"], 7)
        self.assertEqual(manifest["counts"]["ipverse"]["by_semantics"]["asn-origin-prefix"], 1)
        self.assertFalse((snapshot / "work").exists(), "intermediates must not be published")
        self.assertTrue((snapshot / "licenses" / "v2fly-LICENSE").is_file())
        self.assertTrue((snapshot / "licenses" / "china-list-LICENSE").is_file())
        self.assertTrue((snapshot / "licenses" / "dbip-CC-BY-4.0-LICENSE").is_file())
        self.assertTrue((snapshot / "licenses" / "loyalsoldier-CC-BY-SA-4.0-LICENSE").is_file())
        self.assertTrue((snapshot / "licenses" / "loyalsoldier-GPL-3.0-LICENSE").is_file())
        self.assertEqual(manifest["counts"]["loyalsoldier_geoip_service"], {
            "source_files": 10, "canonical_records": 11,
            "cidr_count_ipv4": 9, "cidr_count_ipv6": 2,
            "category_count": 10, "cloudflare_records": 1,
            "cloudfront_records": 1, "facebook_records": 1,
            "fastly_records": 1, "google_records": 2,
            "netflix_records": 1, "private_records": 1,
            "telegram_records": 1, "tor_records": 1,
            "twitter_records": 1,
        })
        loyal_source = next(s for s in manifest["sources"]
                            if s["source_id"] == "geoip.loyalsoldier.geoip")
        self.assertEqual(loyal_source["license"],
                         "CC-BY-SA-4.0 AND GPL-3.0-only")
        self.assertEqual(loyal_source["upstream_release"], "202612310016")
        self.assertIn("MaxMind", loyal_source["attribution_text"])
        self.assertEqual(manifest["counts"]["dbip_country_lite"], {
            "source_files": 1, "range_records": 3, "range_count_ipv4": 2,
            "range_count_ipv6": 1, "canonical_records": 4,
            "cidr_count_ipv4": 3, "cidr_count_ipv6": 1, "country_count": 3,
            "unknown_zz_ranges": 1, "unknown_zz_cidrs": 1,
            "cn_ranges": 1, "cn_cidrs": 2,
        })
        dbip_source = next(s for s in manifest["sources"]
                           if s["source_id"] == "geoip.dbip.lite")
        self.assertEqual(dbip_source["license"], "CC-BY-4.0")
        self.assertEqual(dbip_source["upstream_release"], "2027-01")
        self.assertEqual(dbip_source["attribution_text"],
                         "IP Geolocation by DB-IP — https://db-ip.com")
        self.assertEqual(manifest["schema_version"], "1.4.0")
        self.assertEqual(manifest["counts"]["china_list"], {
            "source_files": 1, "total_lines": 4, "blank_lines": 0,
            "comment_lines": 1, "parsed_records": 3, "unique_domains": 2,
            "duplicate_records": 1, "canonical_records": 2,
            "single_label_domains": 1,
        })
        self.assertEqual(manifest["counts"]["google_cn"], {
            "source_files": 1, "total_lines": 5, "blank_lines": 2,
            "comment_lines": 1, "parsed_records": 2, "unique_domains": 2,
            "duplicate_records": 0, "canonical_records": 2,
            "single_label_domains": 0,
        })
        self.assertEqual(manifest["counts"]["apple_cn"], {
            "source_files": 1, "total_lines": 2, "blank_lines": 0,
            "comment_lines": 0, "parsed_records": 2, "unique_domains": 2,
            "duplicate_records": 0, "canonical_records": 2,
            "single_label_domains": 0,
        })
        felixonmars_source = next(
            s for s in manifest["sources"]
            if s["source_id"] == "geosite.felixonmars.dnsmasq-china-list")
        self.assertEqual(felixonmars_source["file_count"], 3)
        for label in ("google-cn", "apple-cn"):
            vendor_records = [json.loads(line) for line in
                              (snapshot / f"geosite/{label}-canonical.jsonl")
                              .read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual({r["target_label"] for r in vendor_records}, {label})
            # Exact/full only: domain, never domain_suffix widening.
            self.assertEqual({r["matcher_type"] for r in vendor_records}, {"domain"})
            self.assertTrue((snapshot / f"geosite/{label}-summary.json").is_file())
        china_records = [json.loads(line) for line in
                         (snapshot / "geosite/china-list-canonical.jsonl")
                         .read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual({r["target_label"] for r in china_records}, {"china-list"})
        self.assertEqual({r["matcher_type"] for r in china_records}, {"domain_suffix"})
        self.assertTrue(all(
            snap["license"] == "WTFPL" and snap["license_status"] == "approved"
            for r in china_records for snap in r["source_snapshots"]))

    def test_idempotent_rerun_reuses_snapshot(self):
        first = self.build()
        manifest_before = (Path(first["path"]) / "manifest.json").read_bytes()
        second = self.build()
        self.assertTrue(second["idempotent"])
        self.assertEqual(first["build_id"], second["build_id"])
        self.assertEqual((Path(second["path"]) / "manifest.json").read_bytes(), manifest_before)

    def test_failure_preserves_previous_snapshot(self):
        first = self.build()
        current_before = (self.output / "current").resolve()
        # Corrupt one ipverse data file (hash mismatch) and force a new build_id
        # via a different date so the idempotent path cannot mask the failure.
        target = next(self.source.glob("sources/geoip/ipverse/as-ip-blocks/*/as/64500/aggregated.json"))
        target.write_bytes(target.read_bytes() + b" ")
        with self.assertRaises(BuildError):
            self.build(now=datetime(2027, 1, 2, tzinfo=timezone.utc))
        self.assertEqual((self.output / "current").resolve(), current_before)
        self.assertEqual(validate_snapshot(Path(first["path"])), [])
        self.assertTrue(list(self.output.glob(".failed-*")), "failed staging must be preserved")

    def test_pin_drift_refused(self):
        summary = next(self.source.glob("manifests/generated/geoip/ipverse/as-metadata/*.json"))
        data = json.loads(summary.read_text(encoding="utf-8"))
        data["license"] = "CC-BY-4.0"
        summary.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(BuildError, "pin drift"):
            self.build()
        self.assertFalse((self.output / "current").exists())

    def test_china_list_license_drift_refused(self):
        manifest_path = (self.source / "sources/geosite/felixonmars"
                         / "dnsmasq-china-list/UPSTREAM_MANIFEST.json")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        data["license_status"] = "review"
        manifest_path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(BuildError, "china-list license_status"):
            self.build()
        self.assertFalse((self.output / "current").exists())

    def test_space_precheck_fails_closed(self):
        with self.assertRaisesRegex(BuildError, "insufficient free space"):
            self.build(min_free_bytes=10**18)


class PruneTests(unittest.TestCase):
    def test_prune_keeps_three_and_never_current(self):
        import os, time
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = [f"2027010{i}-{'a'*16}" for i in range(1, 6)]
            for i, name in enumerate(names):
                d = root / name; d.mkdir()
                os.utime(d, (time.time() + i * 10, time.time() + i * 10))
            prune(root, keep=3, current_build_id=names[0])
            remaining = sorted(p.name for p in root.iterdir())
            self.assertIn(names[0], remaining)  # current never pruned
            self.assertIn(names[4], remaining)
            self.assertIn(names[3], remaining)
            self.assertNotIn(names[1], remaining)

if __name__ == "__main__":
    unittest.main()
