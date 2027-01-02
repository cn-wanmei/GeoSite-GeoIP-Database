#!/usr/bin/env python3
"""Parse DB-IP Country Lite ranges into geoip-country canonical records.

Input is the pinned Source archive
(sources/geoip/dbip/country-lite/2027-01/, CC BY 4.0). Each upstream
range row (start, end, country_code) decomposes into its minimal CIDR
set; every CIDR becomes one ip-prefix record with semantics
``ip-geolocation-country``. This is true IP geolocation country and is
strictly separate from ipverse ``rir-delegated-country`` (RIR
registration country, rendered as rir-country): the two semantics,
namespaces and directories must never merge or impersonate each other.
ZZ (unknown/reserved) is preserved, never silently dropped.

Fail-closed: UPSTREAM_MANIFEST pin/license/attribution drift, archive
hash mismatch, official MD5/SHA1 mismatch, overlapping/inverted
ranges, invalid country codes and duplicate (country, CIDR) records
all refuse parsing. Attribution ("IP Geolocation by DB-IP —
https://db-ip.com") is carried in the summary and source-file record;
the snapshot builder copies it into the manifest and license files.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import ipaddress
import json
import re
import sys
from collections import Counter
from pathlib import Path

SOURCE_ID = "geoip.dbip.lite"
RELEASE = "2027-01"
FILE_NAME = f"dbip-country-lite-{RELEASE}.csv.gz"
ATTRIBUTION = "IP Geolocation by DB-IP — https://db-ip.com"
SEMANTICS = "ip-geolocation-country"
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_file_id() -> str:
    return hashlib.sha256(
        f"{SOURCE_ID}\0{RELEASE}\0{FILE_NAME}".encode()).hexdigest()


def record_id(country: str, prefix: str) -> str:
    return hashlib.sha256(
        f"{SOURCE_ID}\0{RELEASE}\0{country}\0{prefix}".encode()).hexdigest()


def load_manifest(data_root: Path) -> dict:
    path = data_root / "UPSTREAM_MANIFEST.json"
    if not path.is_file():
        raise ValueError(f"DB-IP UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": SOURCE_ID,
        "release": RELEASE,
        "license": "CC-BY-4.0",
        "license_scope": "dataset",
        "license_status": "approved-with-obligations",
        "attribution": ATTRIBUTION,
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise ValueError(
                f"DB-IP manifest {key}={manifest.get(key)!r}, expected "
                f"{expected!r} (pin/license/attribution drift refused)")
    files = manifest.get("files") or []
    if len(files) != 1 or files[0].get("path") != FILE_NAME:
        raise ValueError("DB-IP manifest must list exactly the pinned csv.gz")
    return manifest


def parse(data_root: Path, output_dir: Path) -> dict:
    manifest = load_manifest(data_root)
    file_info = manifest["files"][0]
    gz_path = data_root / FILE_NAME
    if not gz_path.is_file():
        raise ValueError(f"DB-IP archive missing: {gz_path}")
    gz_data = gz_path.read_bytes()
    if len(gz_data) != file_info["size_bytes"] \
            or sha256(gz_data) != file_info["sha256"]:
        raise ValueError("DB-IP csv.gz size/sha256 mismatch vs manifest")
    try:
        payload = gzip.decompress(gz_data)
    except OSError as exc:
        raise ValueError(f"DB-IP gzip integrity check failed: {exc}")
    if sha256(payload) != file_info["decompressed_sha256"] \
            or len(payload) != file_info["decompressed_size_bytes"]:
        raise ValueError("DB-IP decompressed CSV size/sha256 mismatch")
    if hashlib.md5(payload).hexdigest() != manifest["official_md5"] \
            or hashlib.sha1(payload).hexdigest() != manifest["official_sha1"]:
        raise ValueError("DB-IP official MD5/SHA1 mismatch (decompressed CSV)")

    rows = list(csv.reader(io.StringIO(payload.decode("utf-8"))))
    if len(rows) != file_info["record_count"]:
        raise ValueError(
            f"DB-IP row count {len(rows)} != manifest "
            f"{file_info['record_count']}")

    output_dir.mkdir(parents=True, exist_ok=True)
    records_path = output_dir / "dbip-country-lite.records.jsonl"
    countries: Counter = Counter()
    cidr_by_country: Counter = Counter()
    ranges = {4: 0, 6: 0}
    cidrs = {4: 0, 6: 0}
    seen: set[tuple[str, str]] = set()
    prev_end = {4: -1, 6: -1}
    file_id = source_file_id()
    with records_path.open("w", encoding="utf-8") as out:
        for number, row in enumerate(rows, 1):
            if len(row) != 3:
                raise ValueError(f"row {number}: expected 3 fields, got {row!r}")
            start_raw, end_raw, country = row
            if not COUNTRY_RE.match(country):
                raise ValueError(f"row {number}: invalid country_code {country!r}")
            try:
                start = ipaddress.ip_address(start_raw)
                end = ipaddress.ip_address(end_raw)
            except ValueError as exc:
                raise ValueError(f"row {number}: invalid IP range: {exc}")
            if start.version != end.version or start > end:
                raise ValueError(f"row {number}: inverted/mixed range {row!r}")
            if int(start) <= prev_end[start.version]:
                raise ValueError(f"row {number}: range overlaps previous range")
            prev_end[start.version] = int(end)
            countries[country] += 1
            ranges[start.version] += 1
            for network in ipaddress.summarize_address_range(start, end):
                prefix = str(network)
                key = (country, prefix)
                if key in seen:
                    raise ValueError(f"duplicate canonical record {key}")
                seen.add(key)
                cidrs[start.version] += 1
                cidr_by_country[country] += 1
                out.write(json.dumps({
                    "schema_version": "1.0.0",
                    "record_id": record_id(country, prefix),
                    "dataset_kind": "ip-prefix",
                    "semantics": SEMANTICS,
                    "prefix": prefix,
                    "address_family": start.version,
                    "asn": None,
                    "country_name": None,
                    "country_code": country,
                    "delegation_status": [],
                    "export_mode": None,
                    "metadata": {},
                    "source_file_id": file_id,
                }, ensure_ascii=False, sort_keys=True) + "\n")

    total_cidrs = sum(cidrs.values())
    if total_cidrs != file_info["cidr_count"]:
        raise ValueError(
            f"DB-IP CIDR count {total_cidrs} != manifest "
            f"{file_info['cidr_count']}")
    if len(countries) != file_info["country_count"]:
        raise ValueError("DB-IP country count mismatch vs manifest")

    source_file_record = {
        "schema_version": "1.0.0",
        "source_file_id": file_id,
        "source_id": SOURCE_ID,
        "product": "country-lite",
        "repository": "DB-IP official download portal",
        "release": RELEASE,
        "source_path": FILE_NAME,
        "download_url": manifest["download_url"],
        "sha256": file_info["sha256"],
        "size_bytes": file_info["size_bytes"],
        "decompressed_sha256": file_info["decompressed_sha256"],
        "decompressed_size_bytes": file_info["decompressed_size_bytes"],
        "official_md5": manifest["official_md5"],
        "official_sha1": manifest["official_sha1"],
        "license": "CC-BY-4.0",
        "license_scope": "dataset",
        "license_status": "approved-with-obligations",
        "attribution": ATTRIBUTION,
        "captured_at": manifest["captured_at"],
        "license_file": manifest["license_file"],
        "license_file_sha256": manifest["license_sha256"],
    }
    (output_dir / "dbip-country-lite.source-files.jsonl").write_text(
        json.dumps(source_file_record, ensure_ascii=False, sort_keys=True)
        + "\n", encoding="utf-8")

    summary = {
        "schema_version": "1.0.0",
        "source_id": SOURCE_ID,
        "release": RELEASE,
        "category": "geoip-country",
        "semantics": SEMANTICS,
        "license": "CC-BY-4.0",
        "attribution": ATTRIBUTION,
        "source_files": 1,
        "range_records": len(rows),
        "range_count_ipv4": ranges[4],
        "range_count_ipv6": ranges[6],
        "canonical_records": total_cidrs,
        "cidr_count_ipv4": cidrs[4],
        "cidr_count_ipv6": cidrs[6],
        "country_count": len(countries),
        "unknown_zz_ranges": countries.get("ZZ", 0),
        "unknown_zz_cidrs": cidr_by_country.get("ZZ", 0),
        "cn_ranges": countries.get("CN", 0),
        "cn_cidrs": cidr_by_country.get("CN", 0),
        "public_export_allowed": False,
    }
    (output_dir / "dbip-country-lite-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"DB-IP Country Lite {RELEASE}: ranges={len(rows)} "
          f"canonical_cidrs={total_cidrs} countries={len(countries)} "
          f"attribution={ATTRIBUTION}")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True,
                        help="Source archive dir (…/dbip/country-lite/2027-01)")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        parse(args.data_root, args.output_dir)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
