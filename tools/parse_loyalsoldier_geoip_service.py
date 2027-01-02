#!/usr/bin/env python3
"""Parse Loyalsoldier/geoip service sets into geoip-service records.

Input is the pinned Source archive
(sources/geoip/loyalsoldier/service/202612310016/, CC-BY-SA-4.0 +
GPL-3.0 dual license with MaxMind GeoLite2 attribution/EULA
obligations, user-approved 2027-01-02). Each upstream CIDR line
becomes one ip-prefix record with semantics ``service-prefix`` and
category google/netflix/telegram/twitter. This is a service prefix
set: strictly separate from geoip-country (DB-IP IP geolocation
country) and rir-country (RIR registration country); the three
semantics, namespaces and directories must never merge or
impersonate each other.

Fail-closed: UPSTREAM_MANIFEST pin/license/attribution drift,
archive hash/count mismatch, non-canonical CIDRs and duplicate
(category, CIDR) records all refuse parsing. Attribution is carried
in the summary and source-file records; the snapshot builder copies
it plus both license texts into the manifest/license files.
Latest-version-only retention (superseded versions destroyed
within 30 days) is documented in Source docs/GEOIP_SERVICE.md.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import sys
from collections import Counter
from pathlib import Path

SOURCE_ID = "geoip.loyalsoldier.geoip"
RELEASE = "202612310016"
LICENSE = "CC-BY-SA-4.0 AND GPL-3.0-only"
ATTRIBUTION = (
    "GeoIP service prefix sets by Loyalsoldier/geoip "
    "(CC-BY-SA-4.0 / GPL-3.0); This product includes GeoLite2 data "
    "created by MaxMind, available from https://www.maxmind.com.")
SEMANTICS = "service-prefix"
CATEGORIES = ("google", "netflix", "telegram", "twitter")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_file_id(category: str) -> str:
    return hashlib.sha256(
        f"{SOURCE_ID}\0{RELEASE}\0text/{category}.txt".encode()
    ).hexdigest()


def record_id(category: str, prefix: str) -> str:
    return hashlib.sha256(
        f"{SOURCE_ID}\0{RELEASE}\0{category}\0{prefix}".encode()
    ).hexdigest()


def load_manifest(data_root: Path) -> dict:
    path = data_root / "UPSTREAM_MANIFEST.json"
    if not path.is_file():
        raise ValueError(
            f"Loyalsoldier UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": SOURCE_ID,
        "release": RELEASE,
        "license": LICENSE,
        "license_scope": "repository",
        "license_status": "approved-with-obligations",
        "attribution": ATTRIBUTION,
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise ValueError(
                f"Loyalsoldier manifest {key}={manifest.get(key)!r}, "
                f"expected {expected!r} (pin/license/attribution "
                "drift refused)")
    files = manifest.get("files") or []
    if sorted(f.get("category") for f in files) != sorted(CATEGORIES):
        raise ValueError(
            "Loyalsoldier manifest must list exactly the four "
            "service categories google/netflix/telegram/twitter")
    return manifest


def parse(data_root: Path, output_dir: Path) -> dict:
    manifest = load_manifest(data_root)
    by_category = {f["category"]: f for f in manifest["files"]}
    output_dir.mkdir(parents=True, exist_ok=True)
    records_path = output_dir / "loyalsoldier-geoip-service.records.jsonl"
    per_category: dict[str, dict] = {}
    seen: set[tuple[str, str]] = set()
    total = 0
    families = {4: 0, 6: 0}
    with records_path.open("w", encoding="utf-8") as out:
        for category in CATEGORIES:
            info = by_category[category]
            path = data_root / "text" / f"{category}.txt"
            if not path.is_file():
                raise ValueError(f"Loyalsoldier archive missing: {path}")
            data = path.read_bytes()
            if len(data) != info["size_bytes"] \
                    or sha256(data) != info["sha256"]:
                raise ValueError(
                    f"{category}: size/sha256 mismatch vs manifest")
            lines = [line.strip() for line in
                     data.decode("utf-8").splitlines() if line.strip()]
            if len(lines) != info["record_count"]:
                raise ValueError(
                    f"{category}: line count {len(lines)} != manifest "
                    f"{info['record_count']}")
            cat_families = {4: 0, 6: 0}
            for line in lines:
                try:
                    network = ipaddress.ip_network(line, strict=True)
                except ValueError as exc:
                    raise ValueError(
                        f"{category}: non-canonical CIDR {line!r}: {exc}")
                if str(network) != line:
                    raise ValueError(
                        f"{category}: CIDR not canonical {line!r}")
                key = (category, line)
                if key in seen:
                    raise ValueError(f"duplicate canonical record {key}")
                seen.add(key)
                cat_families[network.version] += 1
                families[network.version] += 1
                total += 1
                out.write(json.dumps({
                    "schema_version": "1.0.0",
                    "record_id": record_id(category, line),
                    "dataset_kind": "ip-prefix",
                    "semantics": SEMANTICS,
                    "category": category,
                    "prefix": line,
                    "address_family": network.version,
                    "asn": None,
                    "country_name": None,
                    "country_code": None,
                    "delegation_status": [],
                    "export_mode": None,
                    "metadata": {},
                    "source_file_id": source_file_id(category),
                }, ensure_ascii=False, sort_keys=True) + "\n")
            if cat_families[4] != info["cidr_count_ipv4"] \
                    or cat_families[6] != info["cidr_count_ipv6"]:
                raise ValueError(
                    f"{category}: family split {cat_families} != "
                    "manifest")
            per_category[category] = {
                "canonical_records": len(lines),
                "cidr_count_ipv4": cat_families[4],
                "cidr_count_ipv6": cat_families[6],
            }
    if total != manifest["total_records"]:
        raise ValueError(
            f"total records {total} != manifest "
            f"{manifest['total_records']}")

    license_files = {f["path"]: f for f in manifest["license_files"]}
    source_file_records = []
    for category in CATEGORIES:
        info = by_category[category]
        source_file_records.append({
            "schema_version": "1.0.0",
            "source_file_id": source_file_id(category),
            "source_id": SOURCE_ID,
            "product": "geoip-service",
            "category": category,
            "repository": "Loyalsoldier/geoip",
            "release": RELEASE,
            "release_commit_sha": manifest["release_commit_sha"],
            "source_path": f"text/{category}.txt",
            "download_url": (
                "https://raw.githubusercontent.com/Loyalsoldier/geoip/"
                f"{manifest['release_commit_sha']}/text/{category}.txt"),
            "sha256": info["sha256"],
            "size_bytes": info["size_bytes"],
            "record_count": info["record_count"],
            "license": LICENSE,
            "license_scope": "repository",
            "license_status": "approved-with-obligations",
            "attribution": ATTRIBUTION,
            "captured_at": manifest["captured_at"],
            "license_files": [
                {"path": name,
                 "sha256": license_files[name]["sha256"]}
                for name in ("LICENSE-CC-BY-SA-4.0.txt",
                             "LICENSE-GPL-3.0.txt")],
        })
    (output_dir / "loyalsoldier-geoip-service.source-files.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                for r in source_file_records), encoding="utf-8")

    summary = {
        "schema_version": "1.0.0",
        "source_id": SOURCE_ID,
        "release": RELEASE,
        "category": "geoip-service",
        "semantics": SEMANTICS,
        "license": LICENSE,
        "attribution": ATTRIBUTION,
        "source_files": len(CATEGORIES),
        "canonical_records": total,
        "cidr_count_ipv4": families[4],
        "cidr_count_ipv6": families[6],
        "category_count": len(CATEGORIES),
        "by_category": per_category,
        "google_records": per_category["google"]["canonical_records"],
        "netflix_records": per_category["netflix"]["canonical_records"],
        "telegram_records": per_category["telegram"]["canonical_records"],
        "twitter_records": per_category["twitter"]["canonical_records"],
        "public_export_allowed": False,
    }
    (output_dir / "loyalsoldier-geoip-service-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"Loyalsoldier geoip-service {RELEASE}: records={total} "
          f"by_category={ {c: per_category[c]['canonical_records'] for c in CATEGORIES} } "
          f"attribution={ATTRIBUTION}")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True,
                        help="Source archive dir "
                             "(…/loyalsoldier/service/202612310016)")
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
