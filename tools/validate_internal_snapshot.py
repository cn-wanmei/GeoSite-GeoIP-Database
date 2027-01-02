#!/usr/bin/env python3
"""Validate an internal production snapshot (v2fly MIT + china-list WTFPL
+ ipverse CC0 + DB-IP Country Lite CC BY 4.0 + Loyalsoldier/geoip
GEOIP service sets CC-BY-SA-4.0/GPL-3.0 + MaxMind attribution).

Fail-closed checks: manifest JSON Schema (publication_target/public_export are
const), exact eight-source allowlist with approved licenses only (WTFPL only
for the felixonmars dnsmasq-china-list source, china-list
domain_suffix and google-cn/apple-cn domain/full-exact categories
only, never cn/geolocation-cn or google/apple; CC-BY-4.0 only for DB-IP Country Lite, geoip-country
category only, attribution mandatory, strictly separate from rir-country
RIR registration semantics), data file
existence/size/SHA256/record_count, counts reconciliation, canonical records
(public_export_allowed=false, approved source snapshots), GeoIP
source_file_id referential integrity and semantics tallies, and license text
copies under licenses/. Review/restricted sources are rejected here as well;
this validator never opens public export.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = ROOT / "schemas" / "internal-snapshot-manifest.schema.json"

# source_id -> (upstream_repository, license, license_scope)
ALLOWLIST = {
    "geosite.v2fly.domain-list-community": ("v2fly/domain-list-community", "MIT", "repository"),
    "geosite.felixonmars.dnsmasq-china-list": ("felixonmars/dnsmasq-china-list", "WTFPL", "repository"),
    "geoip.ipverse.as-ip-blocks": ("ipverse/as-ip-blocks", "CC0-1.0", "dataset"),
    "geoip.ipverse.as-metadata": ("ipverse/as-metadata", "CC0-1.0", "dataset"),
    "geoip.ipverse.country-ip-blocks": ("ipverse/country-ip-blocks", "CC0-1.0", "dataset"),
    "geoip.ipverse.geo-ip-blocks": ("ipverse/geo-ip-blocks", "CC0-1.0", "repository"),
    "geoip.dbip.lite": ("DB-IP official download portal", "CC-BY-4.0", "dataset"),
    "geoip.loyalsoldier.geoip": ("Loyalsoldier/geoip", "CC-BY-SA-4.0 AND GPL-3.0-only", "repository"),
}
DBIP_SOURCE_ID = "geoip.dbip.lite"
DBIP_ATTRIBUTION = "IP Geolocation by DB-IP — https://db-ip.com"
LOYAL_SOURCE_ID = "geoip.loyalsoldier.geoip"
LOYAL_ATTRIBUTION = (
    "GeoIP service prefix sets by Loyalsoldier/geoip "
    "(CC-BY-SA-4.0 / GPL-3.0); This product includes GeoLite2 data "
    "created by MaxMind, available from https://www.maxmind.com.")
LOYAL_CATEGORIES = ("cloudflare", "cloudfront", "facebook", "fastly", "google", "netflix", "private", "telegram", "tor", "twitter")
PRODUCTS = ("as-ip-blocks", "as-metadata", "country-ip-blocks", "geo-ip-blocks")
PRODUCT_SEMANTICS = {
    "as-ip-blocks": {"asn-origin-prefix", "asn-origin-metadata"},
    "as-metadata": {"asn-registration-metadata"},
    "country-ip-blocks": {"rir-delegated-country", "rir-delegated-country-metadata"},
    "geo-ip-blocks": {"network-registration-country", "network-registration-country-metadata"},
}
# path -> (role, source_id, schema)
EXPECTED_DATA_FILES = {
    "geosite/v2fly-canonical.jsonl": (
        "geosite-canonical",
        "geosite.v2fly.domain-list-community",
        "schemas/geosite-canonical-candidate.schema.json",
    ),
    "geosite/v2fly-summary.json": (
        "geosite-summary",
        "geosite.v2fly.domain-list-community",
        None,
    ),
    "geosite/china-list-canonical.jsonl": (
        "geosite-canonical",
        "geosite.felixonmars.dnsmasq-china-list",
        "schemas/geosite-canonical-candidate.schema.json",
    ),
    "geosite/china-list-summary.json": (
        "geosite-summary",
        "geosite.felixonmars.dnsmasq-china-list",
        None,
    ),
    "geosite/google-cn-canonical.jsonl": (
        "geosite-canonical",
        "geosite.felixonmars.dnsmasq-china-list",
        "schemas/geosite-canonical-candidate.schema.json",
    ),
    "geosite/google-cn-summary.json": (
        "geosite-summary",
        "geosite.felixonmars.dnsmasq-china-list",
        None,
    ),
    "geosite/apple-cn-canonical.jsonl": (
        "geosite-canonical",
        "geosite.felixonmars.dnsmasq-china-list",
        "schemas/geosite-canonical-candidate.schema.json",
    ),
    "geosite/apple-cn-summary.json": (
        "geosite-summary",
        "geosite.felixonmars.dnsmasq-china-list",
        None,
    ),
    "geoip/source-snapshots.json": ("geoip-source-snapshots", None, None),
    "geoip/dbip-country-lite.records.jsonl": (
        "geoip-records", DBIP_SOURCE_ID,
        "schemas/geoip-source-record.schema.json"),
    "geoip/dbip-country-lite.source-files.jsonl": (
        "geoip-source-files", DBIP_SOURCE_ID,
        "schemas/geoip-dbip-source-file.schema.json"),
    "geoip/dbip-country-lite-summary.json": (
        "geoip-summary", DBIP_SOURCE_ID, None),
    "geoip/loyalsoldier-geoip-service.records.jsonl": (
        "geoip-records", "geoip.loyalsoldier.geoip",
        "schemas/geoip-source-record.schema.json"),
    "geoip/loyalsoldier-geoip-service.source-files.jsonl": (
        "geoip-source-files", "geoip.loyalsoldier.geoip",
        "schemas/geoip-loyalsoldier-source-file.schema.json"),
    "geoip/loyalsoldier-geoip-service-summary.json": (
        "geoip-summary", "geoip.loyalsoldier.geoip", None),
}
for _product in PRODUCTS:
    EXPECTED_DATA_FILES[f"geoip/{_product}.records.jsonl"] = (
        "geoip-records",
        f"geoip.ipverse.{_product}",
        "schemas/geoip-source-record.schema.json",
    )
    EXPECTED_DATA_FILES[f"geoip/{_product}.source-files.jsonl"] = (
        "geoip-source-files",
        f"geoip.ipverse.{_product}",
        "schemas/geoip-source-file.schema.json",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_records(path: Path) -> int:
    """Record count convention: JSONL = non-empty lines, JSON document = 1."""
    if path.suffix == ".jsonl":
        count = 0
        with path.open("rb") as stream:
            for line in stream:
                if line.strip():
                    count += 1
        return count
    json.loads(path.read_text(encoding="utf-8"))
    return 1


def safe_relative(path: str) -> bool:
    pure = PurePosixPath(path)
    return not pure.is_absolute() and ".." not in pure.parts and bool(pure.parts)


def iter_jsonl(path: Path, errors: list[str]):
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"{path.name}:{number}: invalid JSON: {exc}")
                return


def validate_snapshot(snapshot_dir: Path, schema_path: Path = DEFAULT_SCHEMA) -> list[str]:
    errors: list[str] = []
    manifest_path = snapshot_dir / "manifest.json"
    if not manifest_path.is_file():
        return [f"manifest.json missing in {snapshot_dir}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"manifest.json unreadable: {exc}"]
    if not isinstance(manifest, dict):
        return ["manifest.json must be a JSON object"]

    # Explicit const checks first so failures are unambiguous even if the
    # schema file is swapped; schema validation below enforces them too.
    if manifest.get("publication_target") != "internal":
        errors.append("publication_target must be const 'internal'")
    if manifest.get("public_export") is not False:
        errors.append("public_export must be const false (public export stays disabled)")

    try:
        from jsonschema import Draft202012Validator

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        for error in sorted(
            Draft202012Validator(schema).iter_errors(manifest),
            key=lambda e: list(e.absolute_path),
        ):
            location = ".".join(str(p) for p in error.absolute_path) or "<root>"
            errors.append(f"schema: {location}: {error.message}")
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"schema unreadable: {exc}")
    if errors:
        # Structural problems make deeper reconciliation unreliable.
        return errors

    # --- source allowlist -------------------------------------------------
    sources = {item["source_id"]: item for item in manifest["sources"]}
    if set(sources) != set(ALLOWLIST) or len(manifest["sources"]) != len(ALLOWLIST):
        errors.append(
            "sources must be exactly the eight approved v2fly/china-list/ipverse/DB-IP/Loyalsoldier snapshots; "
            f"got {sorted(sources)}"
        )
    for source_id, item in sources.items():
        expected = ALLOWLIST.get(source_id)
        if expected is None:
            errors.append(f"source not in allowlist (review/restricted/unknown rejected): {source_id}")
            continue
        repository, license_name, scope = expected
        if item["upstream_repository"] != repository:
            errors.append(f"{source_id}: upstream_repository must be {repository}")
        if item["license"] != license_name or item["license_scope"] != scope:
            errors.append(f"{source_id}: license must be {license_name} ({scope})")
        if item["license_status"] != "approved":
            errors.append(f"{source_id}: license_status must be approved")
        if source_id == DBIP_SOURCE_ID:
            # CC BY 4.0 obligations are part of the gate, not metadata:
            # no attribution text / release pin, no snapshot.
            if item.get("attribution_text") != DBIP_ATTRIBUTION:
                errors.append(
                    "geoip.dbip.lite: attribution_text must be "
                    f"{DBIP_ATTRIBUTION!r}")
            if not item.get("upstream_release"):
                errors.append("geoip.dbip.lite: upstream_release is required")
        elif not item.get("upstream_commit"):
            errors.append(f"{source_id}: upstream_commit is required")
        if source_id == LOYAL_SOURCE_ID:
            # Dual license + MaxMind obligations are part of the
            # gate: no exact attribution / release pin, no snapshot.
            if item.get("attribution_text") != LOYAL_ATTRIBUTION:
                errors.append(
                    "geoip.loyalsoldier.geoip: attribution_text must "
                    f"be {LOYAL_ATTRIBUTION!r}")
            if not item.get("upstream_release"):
                errors.append(
                    "geoip.loyalsoldier.geoip: upstream_release is required")

    # --- data files -------------------------------------------------------
    data_files = {item["path"]: item for item in manifest["data_files"]}
    if len(data_files) != len(manifest["data_files"]):
        errors.append("data_files contains duplicate paths")
    if set(data_files) != set(EXPECTED_DATA_FILES):
        errors.append(
            "data_files must be exactly the expected snapshot layout; "
            f"missing={sorted(set(EXPECTED_DATA_FILES) - set(data_files))} "
            f"extra={sorted(set(data_files) - set(EXPECTED_DATA_FILES))}"
        )
    for path, item in data_files.items():
        if not safe_relative(path):
            errors.append(f"data file path is not a safe relative path: {path}")
            continue
        expected = EXPECTED_DATA_FILES.get(path)
        if expected and (item["role"], item["source_id"], item["schema"]) != expected:
            errors.append(f"{path}: role/source_id/schema must be {expected}")
        target = snapshot_dir / path
        if not target.is_file():
            errors.append(f"data file missing: {path}")
            continue
        if target.stat().st_size != item["size_bytes"]:
            errors.append(f"{path}: size_bytes mismatch manifest={item['size_bytes']} actual={target.stat().st_size}")
        if sha256_file(target) != item["sha256"]:
            errors.append(f"{path}: sha256 mismatch (tampered or stale manifest)")
        try:
            actual_count = count_records(target)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path}: record count unreadable: {exc}")
            continue
        if actual_count != item["record_count"]:
            errors.append(f"{path}: record_count mismatch manifest={item['record_count']} actual={actual_count}")

    # --- license files ------------------------------------------------------
    license_files = {item["source_id"]: item for item in manifest["license_files"]}
    if set(license_files) != set(ALLOWLIST):
        errors.append("license_files must cover exactly the eight allowlisted sources")
    loyal_license_paths = sorted(
        item["path"] for item in manifest["license_files"]
        if item["source_id"] == LOYAL_SOURCE_ID)
    if loyal_license_paths != [
            "licenses/loyalsoldier-CC-BY-SA-4.0-LICENSE",
            "licenses/loyalsoldier-GPL-3.0-LICENSE"]:
        errors.append(
            "loyalsoldier dual license texts (CC-BY-SA-4.0 + GPL-3.0) "
            f"must both ship, got {loyal_license_paths}")
    for item in manifest["license_files"]:
        source_id = item["source_id"]
        target = snapshot_dir / item["path"]
        if not target.is_file():
            errors.append(f"license file missing for {source_id}: {item['path']}")
            continue
        if target.stat().st_size != item["size_bytes"] or target.stat().st_size == 0:
            errors.append(f"{item['path']}: license size mismatch or empty")
        if sha256_file(target) != item["sha256"]:
            errors.append(f"{item['path']}: license sha256 mismatch")
        source = sources.get(source_id)
        # license_file_sha256 pins the primary (CC-BY-SA) text for
        # the dual-license loyalsoldier source; the GPL text is
        # pinned by path set above + its own sha256 entry.
        if source and source.get("license_file_sha256") \
                and source["license_file_sha256"] != item["sha256"] \
                and not item["path"].endswith("GPL-3.0-LICENSE"):
            errors.append(f"{item['path']}: sha256 differs from source license_file_sha256")

    if errors:
        return errors

    counts = manifest["counts"]

    # --- canonical records --------------------------------------------------
    canonical_path = snapshot_dir / "geosite" / "v2fly-canonical.jsonl"
    labels: set[str] = set()
    canonical_seen = 0
    for record in iter_jsonl(canonical_path, errors):
        canonical_seen += 1
        if record.get("public_export_allowed") is not False:
            errors.append("canonical record with public_export_allowed != false")
            break
        if record.get("source_family") != "v2fly/domain-list-community":
            errors.append(f"canonical record from non-v2fly family: {record.get('source_family')}")
            break
        snapshots = record.get("source_snapshots") or []
        if not snapshots or any(
            snap.get("license_status") != "approved" or snap.get("license") != "MIT"
            for snap in snapshots
        ):
            errors.append("canonical record source_snapshots must all be MIT/approved")
            break
        if record.get("target_label"):
            labels.add(record["target_label"])
    if canonical_seen != counts["v2fly"]["canonical_records"]:
        errors.append(
            f"counts.v2fly.canonical_records={counts['v2fly']['canonical_records']} actual={canonical_seen}"
        )
    if len(labels) != counts["v2fly"]["labels"]:
        errors.append(f"counts.v2fly.labels={counts['v2fly']['labels']} actual={len(labels)}")
    v2fly_source = sources["geosite.v2fly.domain-list-community"]
    if counts["v2fly"]["source_files"] != v2fly_source["file_count"]:
        errors.append("counts.v2fly.source_files differs from v2fly source file_count")

    # --- felixonmars canonical records (china-list/google-cn/apple-cn) ---
    # Own categories only, matcher pinned per label: china-list is
    # domain_suffix; google-cn/apple-cn are domain (full/exact,
    # MetaCubeX-equivalent). Any cn/geolocation-cn/google/apple label,
    # wrong matcher or non-WTFPL snapshot means semantic merging or
    # widening crept in; reject.
    felixonmars_categories = (
        ("china_list", "china-list", "domain_suffix",
         "geosite/china-list-canonical.jsonl"),
        ("google_cn", "google-cn", "domain",
         "geosite/google-cn-canonical.jsonl"),
        ("apple_cn", "apple-cn", "domain",
         "geosite/apple-cn-canonical.jsonl"),
    )
    felixonmars_source_files = 0
    for counts_key, label, matcher, rel_path in felixonmars_categories:
        cat_counts = counts[counts_key]
        felixonmars_source_files += cat_counts["source_files"]
        seen = 0
        values: set[str] = set()
        for record in iter_jsonl(snapshot_dir / rel_path, errors):
            seen += 1
            if record.get("public_export_allowed") is not False:
                errors.append(f"{label} canonical record with public_export_allowed != false")
                break
            if record.get("source_family") != "felixonmars/dnsmasq-china-list":
                errors.append(f"{label} record from wrong family: {record.get('source_family')}")
                break
            if record.get("target_label") != label:
                errors.append(
                    f"{label} record label must be {label} "
                    f"(never cn/geolocation-cn/google/apple), "
                    f"got {record.get('target_label')!r}")
                break
            if record.get("matcher_type") != matcher:
                errors.append(
                    f"{label} matcher must be {matcher}, "
                    f"got {record.get('matcher_type')!r}")
                break
            if record.get("rule_attributes"):
                errors.append(f"{label} records must not carry rule_attributes")
                break
            snapshots = record.get("source_snapshots") or []
            if not snapshots or any(
                snap.get("license_status") != "approved" or snap.get("license") != "WTFPL"
                or snap.get("source_id") != "geosite.felixonmars.dnsmasq-china-list"
                for snap in snapshots
            ):
                errors.append(f"{label} source_snapshots must all be WTFPL/approved felixonmars")
                break
            if record.get("matcher_value"):
                values.add(record["matcher_value"])
        if seen != cat_counts["canonical_records"]:
            errors.append(
                f"counts.{counts_key}.canonical_records={cat_counts['canonical_records']} actual={seen}")
        if len(values) != cat_counts["unique_domains"]:
            errors.append(
                f"counts.{counts_key}.unique_domains={cat_counts['unique_domains']} actual={len(values)}")
        if cat_counts["parsed_records"] - cat_counts["canonical_records"] != cat_counts["duplicate_records"]:
            errors.append(f"counts.{counts_key} parsed-canonical must equal duplicate_records")
        if (cat_counts["blank_lines"] + cat_counts["comment_lines"]
                + cat_counts["parsed_records"] != cat_counts["total_lines"]):
            errors.append(f"counts.{counts_key} blank+comment+parsed must equal total_lines")
    china_source = sources["geosite.felixonmars.dnsmasq-china-list"]
    if felixonmars_source_files != china_source["file_count"]:
        errors.append(
            "counts china_list+google_cn+apple_cn source_files "
            "differs from felixonmars source file_count")

    # --- GeoIP records: referential integrity + semantics -------------------
    semantics_tally: Counter = Counter()
    total_records = 0
    total_source_files = 0
    for product in PRODUCTS:
        source_id = f"geoip.ipverse.{product}"
        source = sources[source_id]
        file_ids: set[str] = set()
        files_seen = 0
        for entry in iter_jsonl(snapshot_dir / "geoip" / f"{product}.source-files.jsonl", errors):
            files_seen += 1
            file_ids.add(entry.get("source_file_id"))
            if entry.get("source_id") != source_id or entry.get("license") != "CC0-1.0":
                errors.append(f"{product}: source-file entry with wrong source_id/license")
                break
            if entry.get("commit_sha") != source["upstream_commit"]:
                errors.append(f"{product}: source-file commit differs from manifest upstream_commit")
                break
        if files_seen != source["file_count"]:
            errors.append(f"{product}: source-files count {files_seen} != source file_count {source['file_count']}")
        total_source_files += files_seen

        records_seen = 0
        for record in iter_jsonl(snapshot_dir / "geoip" / f"{product}.records.jsonl", errors):
            records_seen += 1
            if record.get("source_file_id") not in file_ids:
                errors.append(f"{product}: dangling source_file_id reference {record.get('source_file_id')}")
                break
            semantics = record.get("semantics")
            if semantics not in PRODUCT_SEMANTICS[product]:
                errors.append(f"{product}: unexpected semantics {semantics!r}")
                break
            semantics_tally[semantics] += 1
        if records_seen != counts["ipverse"]["by_product"][product]:
            errors.append(
                f"counts.ipverse.by_product.{product}={counts['ipverse']['by_product'][product]} actual={records_seen}"
            )
        total_records += records_seen

    ipverse_counts = counts["ipverse"]
    if ipverse_counts["source_files"] != total_source_files:
        errors.append(f"counts.ipverse.source_files={ipverse_counts['source_files']} actual={total_source_files}")
    if ipverse_counts["normalized_records"] != total_records:
        errors.append(f"counts.ipverse.normalized_records={ipverse_counts['normalized_records']} actual={total_records}")
    if sum(ipverse_counts["by_product"].values()) != ipverse_counts["normalized_records"]:
        errors.append("counts.ipverse.by_product does not sum to normalized_records")
    if sum(ipverse_counts["by_semantics"].values()) != ipverse_counts["normalized_records"]:
        errors.append("counts.ipverse.by_semantics does not sum to normalized_records")
    for semantics, expected_count in ipverse_counts["by_semantics"].items():
        if semantics_tally.get(semantics, 0) != expected_count:
            errors.append(
                f"counts.ipverse.by_semantics.{semantics}={expected_count} actual={semantics_tally.get(semantics, 0)}"
            )

    # --- DB-IP geoip-country records --------------------------------------
    # True IP geolocation country only: any other semantics, a missing
    # country code, a non-canonical CIDR or a duplicate (country, CIDR)
    # means registration data or corruption crept in; reject. Counts
    # must reconcile ranges -> canonical CIDRs per family/country.
    import ipaddress as _ipaddress
    dbip_counts = counts["dbip_country_lite"]
    dbip_source = sources[DBIP_SOURCE_ID]
    dbip_file_ids: set[str] = set()
    dbip_files_seen = 0
    for entry in iter_jsonl(
            snapshot_dir / "geoip" / "dbip-country-lite.source-files.jsonl",
            errors):
        dbip_files_seen += 1
        dbip_file_ids.add(entry.get("source_file_id"))
        if entry.get("source_id") != DBIP_SOURCE_ID \
                or entry.get("license") != "CC-BY-4.0" \
                or entry.get("attribution") != DBIP_ATTRIBUTION:
            errors.append("dbip source-file entry with wrong source/license/attribution")
            break
        if entry.get("release") != dbip_source.get("upstream_release"):
            errors.append("dbip source-file release differs from manifest upstream_release")
            break
    if dbip_files_seen != dbip_source["file_count"]:
        errors.append(
            f"dbip source-files count {dbip_files_seen} != source file_count "
            f"{dbip_source['file_count']}")
    dbip_seen = 0
    dbip_by_family = {4: 0, 6: 0}
    dbip_countries: set[str] = set()
    dbip_cn = dbip_zz = 0
    dbip_pairs: set[tuple[str, str]] = set()
    for record in iter_jsonl(
            snapshot_dir / "geoip" / "dbip-country-lite.records.jsonl",
            errors):
        dbip_seen += 1
        if record.get("source_file_id") not in dbip_file_ids:
            errors.append("dbip record with dangling source_file_id reference")
            break
        if record.get("dataset_kind") != "ip-prefix" \
                or record.get("semantics") != "ip-geolocation-country":
            errors.append(
                "dbip record must be ip-prefix/ip-geolocation-country "
                f"(geoip-country only), got {record.get('dataset_kind')!r}/"
                f"{record.get('semantics')!r}")
            break
        country = record.get("country_code")
        prefix = record.get("prefix")
        if not isinstance(country, str) or len(country) != 2 \
                or not country.isalpha() or country != country.upper():
            errors.append(f"dbip record invalid country_code {country!r}")
            break
        try:
            network = _ipaddress.ip_network(prefix, strict=True)
        except (ValueError, TypeError):
            errors.append(f"dbip record non-canonical CIDR {prefix!r}")
            break
        if record.get("address_family") != network.version:
            errors.append("dbip record address_family mismatch")
            break
        pair = (country, prefix)
        if pair in dbip_pairs:
            errors.append(f"dbip duplicate canonical record {pair}")
            break
        dbip_pairs.add(pair)
        dbip_by_family[network.version] += 1
        dbip_countries.add(country)
        if country == "CN":
            dbip_cn += 1
        elif country == "ZZ":
            dbip_zz += 1
    if dbip_seen != dbip_counts["canonical_records"]:
        errors.append(
            f"counts.dbip_country_lite.canonical_records="
            f"{dbip_counts['canonical_records']} actual={dbip_seen}")
    if dbip_by_family[4] != dbip_counts["cidr_count_ipv4"] \
            or dbip_by_family[6] != dbip_counts["cidr_count_ipv6"]:
        errors.append("counts.dbip_country_lite cidr family split mismatch")
    if len(dbip_countries) != dbip_counts["country_count"]:
        errors.append("counts.dbip_country_lite.country_count mismatch")
    if dbip_cn != dbip_counts["cn_cidrs"] or dbip_zz != dbip_counts["unknown_zz_cidrs"]:
        errors.append("counts.dbip_country_lite CN/ZZ cidr counts mismatch")
    if dbip_counts["range_count_ipv4"] + dbip_counts["range_count_ipv6"] \
            != dbip_counts["range_records"]:
        errors.append("counts.dbip_country_lite range family split mismatch")
    if dbip_counts["cidr_count_ipv4"] + dbip_counts["cidr_count_ipv6"] \
            != dbip_counts["canonical_records"]:
        errors.append("counts.dbip_country_lite canonical split mismatch")
    if dbip_counts["source_files"] != dbip_source["file_count"]:
        errors.append("counts.dbip_country_lite.source_files differs from source file_count")

    # --- Loyalsoldier geoip-service records ------------------------------
    # Service prefix sets only: any other semantics/category, a
    # missing MaxMind attribution or a count drift rejects. Never
    # geoip-country (geolocation) or rir-country (registration).
    loyal_counts = counts["loyalsoldier_geoip_service"]
    loyal_source = sources[LOYAL_SOURCE_ID]
    loyal_file_ids: dict[str, str] = {}
    for entry in iter_jsonl(
            snapshot_dir / "geoip"
            / "loyalsoldier-geoip-service.source-files.jsonl", errors):
        loyal_file_ids[entry.get("source_file_id")] = entry.get("category")
        if entry.get("source_id") != LOYAL_SOURCE_ID \
                or entry.get("license") != "CC-BY-SA-4.0 AND GPL-3.0-only" \
                or entry.get("attribution") != LOYAL_ATTRIBUTION \
                or entry.get("category") not in LOYAL_CATEGORIES:
            errors.append(
                "loyalsoldier source-file entry with wrong "
                "source/license/attribution/category")
        if entry.get("release") != loyal_source.get("upstream_release"):
            errors.append(
                "loyalsoldier source-file release differs from "
                "manifest upstream_release")
    if len(loyal_file_ids) != loyal_source["file_count"] \
            or set(loyal_file_ids.values()) != set(LOYAL_CATEGORIES):
        errors.append(
            "loyalsoldier source-files must cover exactly the ten "
            "service categories")
    loyal_seen = 0
    loyal_by_family = {4: 0, 6: 0}
    loyal_by_category: Counter = Counter()
    loyal_pairs: set[tuple[str, str]] = set()
    for record in iter_jsonl(
            snapshot_dir / "geoip"
            / "loyalsoldier-geoip-service.records.jsonl", errors):
        loyal_seen += 1
        category = record.get("category")
        if loyal_file_ids.get(record.get("source_file_id")) != category:
            errors.append(
                "loyalsoldier record source_file_id/category mismatch")
            break
        if record.get("dataset_kind") != "ip-prefix" \
                or record.get("semantics") != "service-prefix" \
                or category not in LOYAL_CATEGORIES \
                or record.get("country_code") is not None:
            errors.append(
                "loyalsoldier record must be ip-prefix/"
                "service-prefix with a service category and no "
                f"country_code, got {record.get('dataset_kind')!r}/"
                f"{record.get('semantics')!r}/{category!r}")
            break
        prefix = record.get("prefix")
        try:
            network = _ipaddress.ip_network(prefix, strict=True)
        except (ValueError, TypeError):
            errors.append(
                f"loyalsoldier record non-canonical CIDR {prefix!r}")
            break
        if str(network) != prefix \
                or record.get("address_family") != network.version:
            errors.append(
                "loyalsoldier record CIDR form/family mismatch")
            break
        pair = (category, prefix)
        if pair in loyal_pairs:
            errors.append(f"loyalsoldier duplicate record {pair}")
            break
        loyal_pairs.add(pair)
        loyal_by_family[network.version] += 1
        loyal_by_category[category] += 1
    if loyal_seen != loyal_counts["canonical_records"]:
        errors.append(
            "counts.loyalsoldier_geoip_service.canonical_records="
            f"{loyal_counts['canonical_records']} actual={loyal_seen}")
    if loyal_by_family[4] != loyal_counts["cidr_count_ipv4"] \
            or loyal_by_family[6] != loyal_counts["cidr_count_ipv6"]:
        errors.append(
            "counts.loyalsoldier_geoip_service family split mismatch")
    for category in LOYAL_CATEGORIES:
        if loyal_by_category.get(category, 0) != loyal_counts[
                f"{category}_records"]:
            errors.append(
                f"counts.loyalsoldier_geoip_service.{category}_records "
                "mismatch")
    if loyal_counts["source_files"] != loyal_source["file_count"] \
            or loyal_counts["category_count"] != len(LOYAL_CATEGORIES):
        errors.append(
            "counts.loyalsoldier_geoip_service source_files/"
            "category_count mismatch")

    # --- excluded_from_client reconciliation --------------------------------
    excluded = {item["semantics"]: item["record_count"] for item in manifest["excluded_from_client"]}
    if excluded.get("asn-origin-prefix") != ipverse_counts["by_semantics"]["asn-origin-prefix"]:
        errors.append("excluded_from_client asn-origin-prefix count must equal by_semantics count")
    country_metadata = (
        ipverse_counts["by_semantics"]["rir-delegated-country-metadata"]
        + ipverse_counts["by_semantics"]["network-registration-country-metadata"]
    )
    if excluded.get("country-metadata") != country_metadata:
        errors.append("excluded_from_client country-metadata count must equal metadata semantics sum")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_dir", type=Path, help="Snapshot directory containing manifest.json")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()
    errors = validate_snapshot(args.snapshot_dir, args.schema)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 2
    manifest = json.loads((args.snapshot_dir / "manifest.json").read_text(encoding="utf-8"))
    print(
        f"OK: internal snapshot {manifest['build_id']} validated; "
        f"canonical={manifest['counts']['v2fly']['canonical_records']} "
        f"china_list={manifest['counts']['china_list']['canonical_records']} "
        f"google_cn={manifest['counts']['google_cn']['canonical_records']} "
        f"apple_cn={manifest['counts']['apple_cn']['canonical_records']} "
        f"ipverse_records={manifest['counts']['ipverse']['normalized_records']} "
        f"ipverse_source_files={manifest['counts']['ipverse']['source_files']} "
        f"dbip_geoip_country={manifest['counts']['dbip_country_lite']['canonical_records']}; "
        "public_export=false"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
