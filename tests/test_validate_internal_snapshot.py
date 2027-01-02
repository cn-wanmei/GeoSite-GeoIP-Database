import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from validate_internal_snapshot import LOYAL_ATTRIBUTION, validate_snapshot

PINS = {
    "geosite.v2fly.domain-list-community": ("v2fly/domain-list-community", "MIT", "repository", "a" * 40),
    "geoip.ipverse.as-ip-blocks": ("ipverse/as-ip-blocks", "CC0-1.0", "dataset", "b" * 40),
    "geoip.ipverse.as-metadata": ("ipverse/as-metadata", "CC0-1.0", "dataset", "c" * 40),
    "geoip.ipverse.country-ip-blocks": ("ipverse/country-ip-blocks", "CC0-1.0", "dataset", "d" * 40),
    "geoip.ipverse.geo-ip-blocks": ("ipverse/geo-ip-blocks", "CC0-1.0", "repository", "e" * 40),
    "geosite.felixonmars.dnsmasq-china-list": ("felixonmars/dnsmasq-china-list", "WTFPL", "repository", "9" * 40),
    "geoip.dbip.lite": ("DB-IP official download portal", "CC-BY-4.0", "dataset", None),
    "geoip.loyalsoldier.geoip": ("Loyalsoldier/geoip", "CC-BY-SA-4.0 AND GPL-3.0-only", "repository", "5" * 40),
}
PRODUCT_SEMANTICS = {
    "as-ip-blocks": ["asn-origin-metadata", "asn-origin-prefix"],
    "as-metadata": ["asn-registration-metadata"],
    "country-ip-blocks": ["rir-delegated-country-metadata", "rir-delegated-country"],
    "geo-ip-blocks": ["network-registration-country-metadata", "network-registration-country"],
}


def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in records), encoding="utf-8")


def file_entry(root, path, role, source_id, schema):
    target = root / path
    data = target.read_bytes()
    count = sum(1 for line in data.splitlines() if line.strip()) if path.endswith(".jsonl") else 1
    return {
        "path": path,
        "role": role,
        "source_id": source_id,
        "record_count": count,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "schema": schema,
    }


def build_fixture(root: Path) -> dict:
    canonical = [
        {
            "canonical_id": "geosite-canonical:" + "1" * 64,
            "source_family": "v2fly/domain-list-community",
            "target_label": "google",
            "public_export_allowed": False,
            "source_snapshots": [{"license": "MIT", "license_status": "approved"}],
        },
        {
            "canonical_id": "geosite-canonical:" + "2" * 64,
            "source_family": "v2fly/domain-list-community",
            "target_label": "cn",
            "public_export_allowed": False,
            "source_snapshots": [{"license": "MIT", "license_status": "approved"}],
        },
    ]
    write_jsonl(root / "geosite" / "v2fly-canonical.jsonl", canonical)
    china_canonical = [{
        "canonical_id": "geosite-canonical:" + "3" * 64,
        "source_family": "felixonmars/dnsmasq-china-list",
        "target_label": "china-list",
        "matcher_type": "domain_suffix",
        "matcher_value": "example.com",
        "public_export_allowed": False,
        "source_snapshots": [{
            "source_id": "geosite.felixonmars.dnsmasq-china-list",
            "license": "WTFPL", "license_status": "approved",
        }],
    }]
    write_jsonl(root / "geosite" / "china-list-canonical.jsonl", china_canonical)
    (root / "geosite" / "china-list-summary.json").write_text('{"parse": {}, "canonical": {}}\n')
    for label, value in (("google-cn", "www.gstatic.com"),
                         ("apple-cn", "apps.apple.com")):
        write_jsonl(root / "geosite" / f"{label}-canonical.jsonl", [{
            "canonical_id": "geosite-canonical:" + "4" * 64,
            "source_family": "felixonmars/dnsmasq-china-list",
            "target_label": label,
            "matcher_type": "domain",
            "matcher_value": value,
            "public_export_allowed": False,
            "source_snapshots": [{
                "source_id": "geosite.felixonmars.dnsmasq-china-list",
                "license": "WTFPL", "license_status": "approved",
            }],
        }])
        (root / "geosite" / f"{label}-summary.json").write_text(
            '{"parse": {}, "canonical": {}}\n')
    (root / "geosite" / "v2fly-summary.json").write_text('{"parse": {}, "expand": {}, "canonical": {}}\n')
    (root / "geoip").mkdir(parents=True, exist_ok=True)
    (root / "geoip" / "source-snapshots.json").write_text('{"schema_version": "1.0.0", "sources": []}\n')

    by_product = {}
    by_semantics = {
        "asn-origin-prefix": 0,
        "asn-origin-metadata": 0,
        "rir-delegated-country": 0,
        "rir-delegated-country-metadata": 0,
        "network-registration-country": 0,
        "network-registration-country-metadata": 0,
        "asn-registration-metadata": 0,
    }
    for product, semantics_list in PRODUCT_SEMANTICS.items():
        source_id = f"geoip.ipverse.{product}"
        commit = PINS[source_id][3]
        file_id = hashlib.sha256(f"{source_id}\0{commit}\0fixture".encode()).hexdigest()
        write_jsonl(
            root / "geoip" / f"{product}.source-files.jsonl",
            [{"source_file_id": file_id, "source_id": source_id, "license": "CC0-1.0", "commit_sha": commit}],
        )
        write_jsonl(
            root / "geoip" / f"{product}.records.jsonl",
            [{"semantics": s, "source_file_id": file_id} for s in semantics_list],
        )
        by_product[product] = len(semantics_list)
        for semantics in semantics_list:
            by_semantics[semantics] += 1

    # DB-IP geoip-country records (2 CIDRs: CN + ZZ)
    dbip_file_id = hashlib.sha256(b"geoip.dbip.lite\02027-01\0fixture").hexdigest()
    write_jsonl(
        root / "geoip" / "dbip-country-lite.source-files.jsonl",
        [{"source_file_id": dbip_file_id, "source_id": "geoip.dbip.lite",
          "license": "CC-BY-4.0", "release": "2027-01",
          "attribution": "IP Geolocation by DB-IP — https://db-ip.com"}],
    )
    write_jsonl(
        root / "geoip" / "dbip-country-lite.records.jsonl",
        [{"dataset_kind": "ip-prefix", "semantics": "ip-geolocation-country",
          "prefix": "192.0.2.0/24", "address_family": 4, "country_code": "CN",
          "source_file_id": dbip_file_id},
         {"dataset_kind": "ip-prefix", "semantics": "ip-geolocation-country",
          "prefix": "2001:db8::/112", "address_family": 6, "country_code": "ZZ",
          "source_file_id": dbip_file_id}],
    )
    (root / "geoip" / "dbip-country-lite-summary.json").write_text(
        '{"category": "geoip-country"}\n')

    # Loyalsoldier geoip-service records (10 categories, 11 CIDRs)
    loyal_records = []
    loyal_source_files = []
    for category, prefix, family in (
            ("google", "192.0.2.0/24", 4), ("google", "2001:db8::/32", 6),
            ("netflix", "198.51.100.0/24", 4),
            ("telegram", "203.0.113.0/24", 4),
            ("twitter", "2001:db8:1::/48", 6),
            ("cloudflare", "192.0.3.0/24", 4),
            ("cloudfront", "192.0.4.0/24", 4),
            ("facebook", "192.0.5.0/24", 4),
            ("fastly", "192.0.6.0/24", 4),
            ("private", "10.0.0.0/8", 4),
            ("tor", "192.0.7.0/24", 4)):
        file_id = hashlib.sha256(
            f"geoip.loyalsoldier.geoip\0202612310016\0{category}"
            .encode()).hexdigest()
        if category not in {e["category"] for e in loyal_source_files}:
            loyal_source_files.append({
                "source_file_id": file_id,
                "source_id": "geoip.loyalsoldier.geoip",
                "category": category,
                "license": "CC-BY-SA-4.0 AND GPL-3.0-only",
                "release": "202612310016",
                "attribution": LOYAL_ATTRIBUTION})
        loyal_records.append({
            "dataset_kind": "ip-prefix", "semantics": "service-prefix",
            "category": category, "prefix": prefix,
            "address_family": family, "country_code": None,
            "source_file_id": file_id})
    write_jsonl(root / "geoip" / "loyalsoldier-geoip-service.source-files.jsonl",
                loyal_source_files)
    write_jsonl(root / "geoip" / "loyalsoldier-geoip-service.records.jsonl",
                loyal_records)
    (root / "geoip" / "loyalsoldier-geoip-service-summary.json").write_text(
        '{"category": "geoip-service"}\n')

    sources = []
    license_files = []
    for source_id, (repository, license_name, scope, commit) in PINS.items():
        is_v2fly = source_id == "geosite.v2fly.domain-list-community"
        is_china = source_id == "geosite.felixonmars.dnsmasq-china-list"
        is_dbip = source_id == "geoip.dbip.lite"
        is_loyal = source_id == "geoip.loyalsoldier.geoip"
        license_path = ("licenses/v2fly-LICENSE" if is_v2fly else
                        "licenses/china-list-LICENSE" if is_china else
                        "licenses/dbip-CC-BY-4.0-LICENSE" if is_dbip else
                        "licenses/loyalsoldier-CC-BY-SA-4.0-LICENSE" if is_loyal else
                        f"licenses/ipverse-{source_id.rsplit('.', 1)[-1]}-LICENSE")
        target = root / license_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"{license_name} fixture license text for {repository}\n", encoding="utf-8")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        source_entry = {
                "source_id": source_id,
                "upstream_repository": repository,
                "license": license_name,
                "license_scope": scope,
                "license_status": "approved",
                "license_evidence_url": f"https://github.com/{repository}/blob/{commit}/LICENSE",
                "attribution_text": f"{repository} ({license_name})",
                "captured_at": "2027-01-01T00:00:00Z",
                "file_count": 2 if is_v2fly else 3 if is_china else 10 if is_loyal else 1,
                "total_bytes": 100,
                "license_file_sha256": digest,
            }
        if is_dbip:
            source_entry["upstream_release"] = "2027-01"
            source_entry["attribution_text"] = \
                "IP Geolocation by DB-IP — https://db-ip.com"
            source_entry["license_evidence_url"] = \
                "https://db-ip.com/db/download/ip-to-country-lite"
        else:
            source_entry["upstream_commit"] = commit
        if is_loyal:
            source_entry["upstream_release"] = "202612310016"
            source_entry["attribution_text"] = LOYAL_ATTRIBUTION
        sources.append(source_entry)
        license_files.append(
            {"path": license_path, "source_id": source_id, "size_bytes": target.stat().st_size, "sha256": digest}
        )
        if is_loyal:
            gpl_path = "licenses/loyalsoldier-GPL-3.0-LICENSE"
            gpl_target = root / gpl_path
            gpl_target.write_text("GPL 3.0 fixture license text\n",
                                  encoding="utf-8")
            license_files.append({
                "path": gpl_path, "source_id": source_id,
                "size_bytes": gpl_target.stat().st_size,
                "sha256": hashlib.sha256(
                    gpl_target.read_bytes()).hexdigest()})

    data_files = [
        file_entry(root, "geosite/v2fly-canonical.jsonl", "geosite-canonical",
                   "geosite.v2fly.domain-list-community", "schemas/geosite-canonical-candidate.schema.json"),
        file_entry(root, "geosite/v2fly-summary.json", "geosite-summary",
                   "geosite.v2fly.domain-list-community", None),
        file_entry(root, "geosite/china-list-canonical.jsonl", "geosite-canonical",
                   "geosite.felixonmars.dnsmasq-china-list", "schemas/geosite-canonical-candidate.schema.json"),
        file_entry(root, "geosite/china-list-summary.json", "geosite-summary",
                   "geosite.felixonmars.dnsmasq-china-list", None),
        file_entry(root, "geosite/google-cn-canonical.jsonl", "geosite-canonical",
                   "geosite.felixonmars.dnsmasq-china-list", "schemas/geosite-canonical-candidate.schema.json"),
        file_entry(root, "geosite/google-cn-summary.json", "geosite-summary",
                   "geosite.felixonmars.dnsmasq-china-list", None),
        file_entry(root, "geosite/apple-cn-canonical.jsonl", "geosite-canonical",
                   "geosite.felixonmars.dnsmasq-china-list", "schemas/geosite-canonical-candidate.schema.json"),
        file_entry(root, "geosite/apple-cn-summary.json", "geosite-summary",
                   "geosite.felixonmars.dnsmasq-china-list", None),
        file_entry(root, "geoip/source-snapshots.json", "geoip-source-snapshots", None, None),
    ]
    for product in PRODUCT_SEMANTICS:
        data_files.append(file_entry(root, f"geoip/{product}.records.jsonl", "geoip-records",
                                     f"geoip.ipverse.{product}", "schemas/geoip-source-record.schema.json"))
        data_files.append(file_entry(root, f"geoip/{product}.source-files.jsonl", "geoip-source-files",
                                     f"geoip.ipverse.{product}", "schemas/geoip-source-file.schema.json"))
    data_files.append(file_entry(root, "geoip/dbip-country-lite.records.jsonl", "geoip-records",
                                 "geoip.dbip.lite", "schemas/geoip-source-record.schema.json"))
    data_files.append(file_entry(root, "geoip/dbip-country-lite.source-files.jsonl", "geoip-source-files",
                                 "geoip.dbip.lite", "schemas/geoip-dbip-source-file.schema.json"))
    data_files.append(file_entry(root, "geoip/dbip-country-lite-summary.json", "geoip-summary",
                                 "geoip.dbip.lite", None))
    data_files.append(file_entry(root, "geoip/loyalsoldier-geoip-service.records.jsonl", "geoip-records",
                                 "geoip.loyalsoldier.geoip", "schemas/geoip-source-record.schema.json"))
    data_files.append(file_entry(root, "geoip/loyalsoldier-geoip-service.source-files.jsonl", "geoip-source-files",
                                 "geoip.loyalsoldier.geoip", "schemas/geoip-loyalsoldier-source-file.schema.json"))
    data_files.append(file_entry(root, "geoip/loyalsoldier-geoip-service-summary.json", "geoip-summary",
                                 "geoip.loyalsoldier.geoip", None))

    manifest = {
        "schema_version": "1.4.0",
        "snapshot_kind": "internal-production",
        "build_id": "20270101-0123456789abcdef",
        "generated_at": "2027-01-01T00:00:00Z",
        "publication_target": "internal",
        "public_export": False,
        "source_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Source", "commit_sha": "f" * 40},
        "database_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Database", "commit_sha": "0" * 40},
        "sources": sources,
        "data_files": data_files,
        "license_files": license_files,
        "counts": {
            "v2fly": {
                "source_files": 2,
                "parsed_records": 3,
                "include_refs": 1,
                "expanded_contributions": 2,
                "canonical_records": 2,
                "labels": 2,
                "expanded_records_with_attributes": 0,
            },
            "china_list": {
                "source_files": 1, "total_lines": 2, "blank_lines": 0,
                "comment_lines": 1, "parsed_records": 1, "unique_domains": 1,
                "duplicate_records": 0, "canonical_records": 1,
                "single_label_domains": 0,
            },
            "google_cn": {
                "source_files": 1, "total_lines": 1, "blank_lines": 0,
                "comment_lines": 0, "parsed_records": 1, "unique_domains": 1,
                "duplicate_records": 0, "canonical_records": 1,
                "single_label_domains": 0,
            },
            "apple_cn": {
                "source_files": 1, "total_lines": 1, "blank_lines": 0,
                "comment_lines": 0, "parsed_records": 1, "unique_domains": 1,
                "duplicate_records": 0, "canonical_records": 1,
                "single_label_domains": 0,
            },
            "dbip_country_lite": {
                "source_files": 1, "range_records": 2, "range_count_ipv4": 1,
                "range_count_ipv6": 1, "canonical_records": 2,
                "cidr_count_ipv4": 1, "cidr_count_ipv6": 1, "country_count": 2,
                "unknown_zz_ranges": 1, "unknown_zz_cidrs": 1,
                "cn_ranges": 1, "cn_cidrs": 1,
            },
            "loyalsoldier_geoip_service": {
                "source_files": 10, "canonical_records": 11,
                "cidr_count_ipv4": 9, "cidr_count_ipv6": 2,
                "category_count": 10, "cloudflare_records": 1,
                "cloudfront_records": 1, "facebook_records": 1,
                "fastly_records": 1, "google_records": 2,
                "netflix_records": 1, "private_records": 1,
                "telegram_records": 1, "tor_records": 1,
                "twitter_records": 1,
            },
            "ipverse": {
                "source_files": 4,
                "normalized_records": sum(by_product.values()),
                "by_product": by_product,
                "by_semantics": by_semantics,
            },
        },
        "excluded_from_client": [
            {"semantics": "asn-origin-prefix", "record_count": by_semantics["asn-origin-prefix"], "reason": "fixture"},
            {"semantics": "country-metadata", "record_count": 2, "reason": "fixture"},
        ],
        "generation": {
            "builder": "tools/build_internal_snapshot.py",
            "commands": ["python tools/build_internal_snapshot.py --source-root <source-root>"],
            "tool_versions": {"python": "3.12.3"},
        },
        "validation": {"status": "passed", "checks": ["schema", "sha256", "counts", "allowlist", "referential"]},
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


class ValidateInternalSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "snapshot"
        self.root.mkdir()
        self.manifest = build_fixture(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def rewrite_manifest(self, mutate):
        manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        mutate(manifest)
        (self.root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    def test_valid_fixture_passes(self):
        self.assertEqual(validate_snapshot(self.root), [])

    def test_public_export_true_rejected(self):
        self.rewrite_manifest(lambda m: m.__setitem__("public_export", True))
        errors = validate_snapshot(self.root)
        self.assertTrue(any("public_export" in e for e in errors), errors)

    def test_review_source_rejected(self):
        def mutate(m):
            m["sources"][0]["license_status"] = "review"

        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("license_status" in e for e in errors), errors)

    def test_unknown_source_rejected(self):
        def mutate(m):
            m["sources"][0]["source_id"] = "geosite.sagernet.sing-geosite"

        self.rewrite_manifest(mutate)
        self.assertTrue(validate_snapshot(self.root))

    def test_wtfpl_on_other_source_rejected(self):
        def mutate(m):
            for source in m["sources"]:
                if source["source_id"] == "geosite.v2fly.domain-list-community":
                    source["license"] = "WTFPL"

        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("license must be MIT" in e for e in errors), errors)

    def test_china_list_label_must_not_be_cn(self):
        path = self.root / "geosite" / "china-list-canonical.jsonl"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["target_label"] = "geolocation-cn"
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
        # Refresh manifest hash/size so only the semantic gate can reject.
        def mutate(m):
            for item in m["data_files"]:
                if item["path"] == "geosite/china-list-canonical.jsonl":
                    data = path.read_bytes()
                    item["size_bytes"] = len(data)
                    item["sha256"] = hashlib.sha256(data).hexdigest()

        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("never cn/geolocation-cn" in e for e in errors), errors)

    def test_google_cn_suffix_widening_rejected(self):
        path = self.root / "geosite" / "google-cn-canonical.jsonl"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["matcher_type"] = "domain_suffix"
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
        def mutate(m):
            for item in m["data_files"]:
                if item["path"] == "geosite/google-cn-canonical.jsonl":
                    data = path.read_bytes()
                    item["size_bytes"] = len(data)
                    item["sha256"] = hashlib.sha256(data).hexdigest()
        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("google-cn matcher must be domain" in e
                            for e in errors), errors)

    def test_sha_tamper_rejected(self):
        target = self.root / "geoip" / "as-metadata.records.jsonl"
        target.write_text(target.read_text(encoding="utf-8").replace("asn-registration", "asn-registratioX"))
        errors = validate_snapshot(self.root)
        self.assertTrue(any("sha256 mismatch" in e for e in errors), errors)

    def test_count_tamper_rejected(self):
        self.rewrite_manifest(lambda m: m["counts"]["ipverse"].__setitem__(
            "normalized_records", m["counts"]["ipverse"]["normalized_records"] + 1))
        errors = validate_snapshot(self.root)
        self.assertTrue(any("normalized_records" in e for e in errors), errors)

    def test_dangling_source_file_reference_rejected(self):
        target = self.root / "geoip" / "as-metadata.records.jsonl"
        record = json.loads(target.read_text(encoding="utf-8"))
        record["source_file_id"] = "9" * 64
        write_jsonl(target, [record])

        def mutate(m):
            for item in m["data_files"]:
                if item["path"] == "geoip/as-metadata.records.jsonl":
                    data = target.read_bytes()
                    item["size_bytes"] = len(data)
                    item["sha256"] = hashlib.sha256(data).hexdigest()

        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("dangling source_file_id" in e for e in errors), errors)

    def test_missing_license_rejected(self):
        (self.root / "licenses" / "v2fly-LICENSE").unlink()
        errors = validate_snapshot(self.root)
        self.assertTrue(any("license file missing" in e for e in errors), errors)

    def test_canonical_public_export_record_rejected(self):
        target = self.root / "geosite" / "v2fly-canonical.jsonl"
        records = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
        records[0]["public_export_allowed"] = True
        write_jsonl(target, records)

        def mutate(m):
            for item in m["data_files"]:
                if item["path"] == "geosite/v2fly-canonical.jsonl":
                    data = target.read_bytes()
                    item["size_bytes"] = len(data)
                    item["sha256"] = hashlib.sha256(data).hexdigest()

        self.rewrite_manifest(mutate)
        errors = validate_snapshot(self.root)
        self.assertTrue(any("public_export_allowed" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
