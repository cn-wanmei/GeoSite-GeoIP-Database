#!/usr/bin/env python3
"""Build the internal production snapshot (v2fly MIT + china-list WTFPL
+ ipverse CC0 + DB-IP Country Lite CC BY 4.0 + Loyalsoldier/geoip
GEOIP service sets CC-BY-SA-4.0/GPL-3.0 with MaxMind attribution).

Orchestrates the existing parse/expand/canonicalize (v2fly-only) and
parse_ipverse tools as subprocesses into a staging directory, writes
manifest.json last, validates the whole snapshot, then atomically publishes
it (fsync + os.rename from a same-filesystem staging sibling; the target
name never exists beforehand, so rename is the atomic publish) and
switches the `current` symlink (temporary symlink + os.replace, then
parent-directory fsync; see tools/atomic_publish.py, R6). Any failure
renames staging to `.failed-<build_id>-<timestamp>` for inspection and leaves
the previous snapshot and `current` untouched. Public export stays disabled:
the manifest schema pins public_export=false and only the eight
approved sources below may enter; sing/review data is never read. WTFPL is
approved for the felixonmars dnsmasq-china-list source only (user
decision 2027-01-02) and its records form three separate categories:
china-list (domain_suffix) plus google-cn/apple-cn (domain, i.e.
full/exact, MetaCubeX meta-rules-dat equivalent; narrower than the
dnsmasq suffix semantics of the vendor files), never merged into
cn/geolocation-cn or google/apple. CC-BY-4.0
is approved-with-obligations for DB-IP Country Lite only: its records
form the geoip-country category (IP geolocation country, semantics
ip-geolocation-country), strictly separate from rir-country (RIR
registration country), and the DB-IP attribution text plus CC BY 4.0
legalcode must ship in the snapshot or the build fails.
CC-BY-SA-4.0 AND GPL-3.0-only is approved-with-obligations for the
Loyalsoldier/geoip service sets (10 categories) only
(user decision 2027-01-02): records form the geoip-service category
(semantics service-prefix), strictly separate from geoip-country and
rir-country, both license texts plus the MaxMind attribution must
ship, and only the latest version is distributed (superseded
versions destroyed within 30 days; Source docs/GEOIP_SERVICE.md).

build_id is deterministic for a given UTC date: sha256 over the sorted
upstream source pins plus the builder and manifest-schema file hashes.
Re-running with identical inputs reuses the existing validated snapshot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from atomic_publish import fsync_dir, fsync_tree, switch_current_symlink
from validate_internal_snapshot import EXPECTED_DATA_FILES, sha256_file, validate_snapshot

BUILDER_VERSION = "1.0.0"
SCHEMA_PATH = ROOT / "schemas" / "internal-snapshot-manifest.schema.json"

V2FLY_SOURCE_ID = "geosite.v2fly.domain-list-community"
V2FLY_PIN = {
    "upstream_repository": "v2fly/domain-list-community",
    "upstream_commit": "6b562c47662274fd1c274e0ff6add469d31e3d14",
    "license": "MIT",
    "license_scope": "repository",
}
CHINA_SOURCE_ID = "geosite.felixonmars.dnsmasq-china-list"
CHINA_PIN = {
    "upstream_repository": "felixonmars/dnsmasq-china-list",
    "upstream_commit": "1353593db277f38fc4fad54ead95b9671183c342",
    "license": "WTFPL",
    "license_scope": "repository",
}
LOYAL_SOURCE_ID = "geoip.loyalsoldier.geoip"
LOYAL_LICENSE = "CC-BY-SA-4.0 AND GPL-3.0-only"
LOYAL_ATTRIBUTION = (
    "GeoIP service prefix sets by Loyalsoldier/geoip "
    "(CC-BY-SA-4.0 / GPL-3.0); This product includes GeoLite2 data "
    "created by MaxMind, available from https://www.maxmind.com.")
LOYAL_PIN = {
    "upstream_repository": "Loyalsoldier/geoip",
    "upstream_release": "202612310016",
    "release_commit": "5f9d62ce7792bc54d7ce7597baed6194d9519b3a",
    "license": LOYAL_LICENSE,
    "license_scope": "repository",
    "attribution_text": LOYAL_ATTRIBUTION,
}
DBIP_SOURCE_ID = "geoip.dbip.lite"
DBIP_PIN = {
    "upstream_repository": "DB-IP official download portal",
    "upstream_release": "2027-01",
    "license": "CC-BY-4.0",
    "license_scope": "dataset",
    "attribution_text": "IP Geolocation by DB-IP — https://db-ip.com",
}
# product -> pinned upstream snapshot (changing a pin requires a reviewed PR)
IPVERSE_PINS = {
    "as-ip-blocks": {
        "source_id": "geoip.ipverse.as-ip-blocks",
        "upstream_repository": "ipverse/as-ip-blocks",
        "upstream_commit": "40ffa5748c259b53601693136b2c0c2edeab875e",
        "license": "CC0-1.0",
        "license_scope": "dataset",
    },
    "as-metadata": {
        "source_id": "geoip.ipverse.as-metadata",
        "upstream_repository": "ipverse/as-metadata",
        "upstream_commit": "9559136c58f952ffdb49409b60df0b61d646746a",
        "license": "CC0-1.0",
        "license_scope": "dataset",
    },
    "country-ip-blocks": {
        "source_id": "geoip.ipverse.country-ip-blocks",
        "upstream_repository": "ipverse/country-ip-blocks",
        "upstream_commit": "fb7e0ec0b31775074eb1c5c6e663561a657ce99c",
        "license": "CC0-1.0",
        "license_scope": "dataset",
    },
    "geo-ip-blocks": {
        "source_id": "geoip.ipverse.geo-ip-blocks",
        "upstream_repository": "ipverse/geo-ip-blocks",
        "upstream_commit": "30183ebfa7696511c2cb0f0516def6d171176695",
        "license": "CC0-1.0",
        "license_scope": "repository",
    },
}

# Truth counts for the pinned inputs (pin upgrade reconciliation 2027-01-02).
# Asserted only with --assert-pinned-counts; a deviation fails the build and
# must be investigated, never accommodated by editing these numbers silently.
PINNED_COUNTS = {
    "v2fly": {
        "source_files": 1572,
        "parsed_records": 43759,
        "include_refs": 1836,
        "expanded_contributions": 125297,
        "canonical_records": 122094,
        "labels": 1572,
        "expanded_records_with_attributes": 11970,
    },
    # felixonmars 1353593d (Source pin): 107,651 lines = 6 comments +
    # 107,645 server=/domain/ entries, all unique, canonical 107,645.
    "china_list": {
        "source_files": 1,
        "total_lines": 107651,
        "blank_lines": 0,
        "comment_lines": 6,
        "parsed_records": 107645,
        "unique_domains": 107645,
        "duplicate_records": 0,
        "canonical_records": 107645,
        "single_label_domains": 6,
    },
    # google.china.conf: 117 lines = 3 blank + 2 comments + 112
    # server=/ entries, all unique, canonical 112 (domain/full exact).
    "google_cn": {
        "source_files": 1,
        "total_lines": 117,
        "blank_lines": 3,
        "comment_lines": 2,
        "parsed_records": 112,
        "unique_domains": 112,
        "duplicate_records": 0,
        "canonical_records": 112,
        "single_label_domains": 0,
    },
    # apple.china.conf: 165 lines, all server=/ entries, all unique,
    # canonical 165 (domain/full exact).
    "apple_cn": {
        "source_files": 1,
        "total_lines": 165,
        "blank_lines": 0,
        "comment_lines": 0,
        "parsed_records": 165,
        "unique_domains": 165,
        "duplicate_records": 0,
        "canonical_records": 165,
        "single_label_domains": 0,
    },
    # DB-IP Country Lite 2027-01 CSV: 664,531 ranges -> 1,318,583
    # minimal CIDRs, 251 country codes (ZZ unknown preserved).
    "dbip_country_lite": {
        "source_files": 1,
        "range_records": 664531,
        "range_count_ipv4": 373805,
        "range_count_ipv6": 290726,
        "canonical_records": 1318583,
        "cidr_count_ipv4": 612591,
        "cidr_count_ipv6": 705992,
        "country_count": 251,
        "unknown_zz_ranges": 18,
        "unknown_zz_cidrs": 18,
        "cn_ranges": 9970,
        "cn_cidrs": 15353,
    },
    # Loyalsoldier/geoip 202612310016 service sets: 9,039 CIDRs.
    "loyalsoldier_geoip_service": {
        "source_files": 10,
        "canonical_records": 9039,
        "cidr_count_ipv4": 5010,
        "cidr_count_ipv6": 4029,
        "category_count": 10,
        "cloudflare_records": 917,
        "cloudfront_records": 249,
        "facebook_records": 124,
        "fastly_records": 95,
        "google_records": 6733,
        "netflix_records": 122,
        "private_records": 28,
        "telegram_records": 12,
        "tor_records": 739,
        "twitter_records": 20,
    },
    "ipverse": {
        "source_files": 294767,
        "normalized_records": 1698102,
        "by_product": {
            "as-ip-blocks": 625709,
            "as-metadata": 126896,
            "country-ip-blocks": 250989,
            "geo-ip-blocks": 694508,
        },
        "by_semantics": {
            "asn-origin-prefix": 527943,
            "asn-origin-metadata": 97766,
            "rir-delegated-country": 250751,
            "rir-delegated-country-metadata": 238,
            "network-registration-country": 694255,
            "network-registration-country-metadata": 253,
            "asn-registration-metadata": 126896,
        },
    },
}


class BuildError(RuntimeError):
    pass


def git_head(path: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    sha = result.stdout.strip()
    return sha if result.returncode == 0 and len(sha) == 40 else None


def compute_build_id(now: datetime) -> str:
    pins = sorted(
        [f"{V2FLY_SOURCE_ID}@{V2FLY_PIN['upstream_commit']}",
         f"{CHINA_SOURCE_ID}@{CHINA_PIN['upstream_commit']}",
         f"{DBIP_SOURCE_ID}@{DBIP_PIN['upstream_release']}",
         f"{LOYAL_SOURCE_ID}@{LOYAL_PIN['upstream_release']}"]
        + [f"{pin['source_id']}@{pin['upstream_commit']}" for pin in IPVERSE_PINS.values()]
    )
    material = {
        "pins": pins,
        "builder_version": BUILDER_VERSION,
        "builder_sha256": sha256_file(Path(__file__).resolve()),
        "schema_sha256": sha256_file(SCHEMA_PATH),
    }
    digest = hashlib.sha256(
        json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return f"{now.strftime('%Y%m%d')}-{digest[:16]}"


def load_v2fly_manifest(source_root: Path) -> dict:
    path = source_root / "sources/geosite/v2fly/domain-list-community/UPSTREAM_MANIFEST.json"
    if not path.is_file():
        raise BuildError(f"v2fly UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": V2FLY_SOURCE_ID,
        "upstream_repository": V2FLY_PIN["upstream_repository"],
        "commit_sha": V2FLY_PIN["upstream_commit"],
        "license": "MIT",
        "license_scope": "repository",
        "license_status": "approved",
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise BuildError(f"v2fly manifest {key}={manifest.get(key)!r}, expected {expected!r} (pin drift refused)")
    return manifest


def load_china_manifest(source_root: Path) -> dict:
    path = (source_root
            / "sources/geosite/felixonmars/dnsmasq-china-list/UPSTREAM_MANIFEST.json")
    if not path.is_file():
        raise BuildError(f"china-list UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": CHINA_SOURCE_ID,
        "upstream_repository": CHINA_PIN["upstream_repository"],
        "commit_sha": CHINA_PIN["upstream_commit"],
        "license": "WTFPL",
        "license_scope": "repository",
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise BuildError(
                f"china-list manifest {key}={manifest.get(key)!r}, expected {expected!r} "
                "(pin drift refused; WTFPL approval covers this source only)")
    status = manifest.get("license_status")
    if status is not None and status != "approved":
        raise BuildError(f"china-list license_status={status!r}, expected 'approved'")
    return manifest


def load_dbip_manifest(source_root: Path) -> dict:
    path = (source_root
            / "sources/geoip/dbip/country-lite/2027-01/UPSTREAM_MANIFEST.json")
    if not path.is_file():
        raise BuildError(f"DB-IP UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": DBIP_SOURCE_ID,
        "upstream_repository": DBIP_PIN["upstream_repository"],
        "release": DBIP_PIN["upstream_release"],
        "license": "CC-BY-4.0",
        "license_scope": "dataset",
        "license_status": "approved-with-obligations",
        "attribution": DBIP_PIN["attribution_text"],
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise BuildError(
                f"DB-IP manifest {key}={manifest.get(key)!r}, expected "
                f"{expected!r} (pin/license/attribution drift refused; "
                "CC-BY-4.0 approval covers this source only)")
    return manifest


def load_loyal_manifest(source_root: Path) -> dict:
    path = (source_root
            / "sources/geoip/loyalsoldier/service/202612310016"
            / "UPSTREAM_MANIFEST.json")
    if not path.is_file():
        raise BuildError(f"Loyalsoldier UPSTREAM_MANIFEST.json missing: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    checks = {
        "source_id": LOYAL_SOURCE_ID,
        "upstream_repository": LOYAL_PIN["upstream_repository"],
        "release": LOYAL_PIN["upstream_release"],
        "release_commit_sha": LOYAL_PIN["release_commit"],
        "license": LOYAL_LICENSE,
        "license_scope": "repository",
        "license_status": "approved-with-obligations",
        "attribution": LOYAL_ATTRIBUTION,
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise BuildError(
                f"Loyalsoldier manifest {key}={manifest.get(key)!r}, expected "
                f"{expected!r} (pin/license/attribution drift refused; "
                "CC-BY-SA/GPL approval covers the four service "
                "categories of this release only)")
    return manifest


def load_ipverse_summaries(source_root: Path) -> dict[str, dict]:
    summary_dir = source_root / "manifests/generated/geoip/ipverse"
    summaries = {}
    for product, pin in IPVERSE_PINS.items():
        # Storage policy (2027-01-02): old and new pin summaries coexist in
        # Git; select exactly the pinned commit summary, fail closed if absent.
        summary_path = summary_dir / product / f"{pin['upstream_commit']}.json"
        if not summary_path.is_file():
            raise BuildError(f"{product}: pinned summary JSON missing: {summary_path}")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        checks = {
            "source_id": pin["source_id"],
            "upstream_repository": pin["upstream_repository"],
            "commit_sha": pin["upstream_commit"],
            "license": "CC0-1.0",
            "license_scope": pin["license_scope"],
            "public_distribution_allowed": True,
        }
        for key, expected in checks.items():
            if summary.get(key) != expected:
                raise BuildError(
                    f"{product} summary {key}={summary.get(key)!r}, expected {expected!r} (pin drift refused)"
                )
        summaries[product] = summary
    return summaries


def run_step(name: str, argv: list[str], recorded: list[str], display: str) -> None:
    print(f"[build] {name}: {display}", flush=True)
    recorded.append(display)
    result = subprocess.run(argv)
    if result.returncode != 0:
        raise BuildError(f"step {name} failed with exit {result.returncode}: {display}")


def count_jsonl(path: Path) -> int:
    count = 0
    with path.open("rb") as stream:
        for line in stream:
            if line.strip():
                count += 1
    return count


def switch_current(output_root: Path, build_id: str) -> None:
    # Atomic symlink swap + parent fsync (R6); unique temp name avoids
    # clobbering a concurrent switch.
    switch_current_symlink(output_root, build_id)


def prune(output_root: Path, keep: int, current_build_id: str) -> None:
    snapshots = [
        p for p in output_root.iterdir()
        if p.is_dir() and not p.is_symlink() and len(p.name) == 25 and p.name[8] == "-"
    ]
    snapshots.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    kept = 0
    for path in snapshots:
        if path.name == current_build_id or kept < keep:
            kept += 1
            continue
        shutil.rmtree(path)
        print(f"[build] pruned old snapshot {path.name}", flush=True)


def build_snapshot(
    source_root: Path,
    output_root: Path,
    keep: int = 3,
    source_commit: str | None = None,
    database_commit: str | None = None,
    assert_pinned_counts: bool = False,
    min_free_bytes: int = 2 * 1024**3,
    now: datetime | None = None,
) -> dict:
    started = time.monotonic()
    now = now or datetime.now(timezone.utc)
    source_root = source_root.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    output_root = output_root.resolve()

    free = shutil.disk_usage(output_root).free
    if free < min_free_bytes:
        raise BuildError(
            f"insufficient free space at {output_root}: {free} bytes < required {min_free_bytes} "
            "(snapshot intermediates exceed tmpfs; build on workspace disk)"
        )

    v2fly_manifest = load_v2fly_manifest(source_root)
    china_manifest = load_china_manifest(source_root)
    dbip_manifest = load_dbip_manifest(source_root)
    loyal_manifest = load_loyal_manifest(source_root)
    ipverse_summaries = load_ipverse_summaries(source_root)

    source_commit = source_commit or git_head(source_root)
    if not source_commit:
        raise BuildError("cannot resolve Source commit; pass --source-commit")
    database_commit = database_commit or os.environ.get("GITHUB_SHA") or git_head(ROOT)
    if not database_commit or len(database_commit) != 40:
        raise BuildError("cannot resolve Database commit; pass --database-commit")

    build_id = compute_build_id(now)
    target = output_root / build_id
    if target.is_dir():
        errors = validate_snapshot(target)
        if errors:
            raise BuildError(f"existing snapshot {build_id} failed validation, refusing to overwrite: {errors}")
        existing = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
        pins_match = {
            s["source_id"]: s.get("upstream_commit") or s.get("upstream_release")
            for s in existing["sources"]} == {
            V2FLY_SOURCE_ID: V2FLY_PIN["upstream_commit"],
            CHINA_SOURCE_ID: CHINA_PIN["upstream_commit"],
            DBIP_SOURCE_ID: DBIP_PIN["upstream_release"],
            LOYAL_SOURCE_ID: LOYAL_PIN["release_commit"],
            **{pin["source_id"]: pin["upstream_commit"] for pin in IPVERSE_PINS.values()},
        }
        if not pins_match:
            raise BuildError(f"existing snapshot {build_id} has different source pins; refusing to reuse")
        switch_current(output_root, build_id)
        print(f"[build] idempotent: snapshot {build_id} already published and valid; current switched", flush=True)
        return {"build_id": build_id, "path": str(target), "idempotent": True,
                "elapsed_seconds": round(time.monotonic() - started, 3)}

    staging = output_root / f".staging-{build_id}"
    if staging.exists():
        raise BuildError(f"staging directory already exists (concurrent build?): {staging}")
    (staging / "geosite").mkdir(parents=True)
    (staging / "geoip").mkdir()
    (staging / "licenses").mkdir()
    work = staging / "work"
    work.mkdir()
    commands: list[str] = []
    python = sys.executable
    v2fly_root = source_root / "sources/geosite/v2fly/domain-list-community"
    china_root = source_root / "sources/geosite/felixonmars/dnsmasq-china-list"
    dbip_root = source_root / "sources/geoip/dbip/country-lite/2027-01"
    loyal_root = (source_root
                  / "sources/geoip/loyalsoldier/service/202612310016")
    try:
        steps = [
            ("parse-v2fly",
             [python, str(ROOT / "tools/parse_v2fly_geosite.py"),
              "--data-root", str(v2fly_root / "data"),
              "--manifest", str(v2fly_root / "UPSTREAM_MANIFEST.json"),
              "--output", str(work / "v2fly-rules.jsonl"),
              "--summary", str(work / "v2fly-parse-summary.json")],
             "python tools/parse_v2fly_geosite.py --data-root <source-root>/sources/geosite/v2fly/domain-list-community/data --manifest <source-root>/sources/geosite/v2fly/domain-list-community/UPSTREAM_MANIFEST.json --output <staging>/work/v2fly-rules.jsonl --summary <staging>/work/v2fly-parse-summary.json"),
            ("validate-v2fly-records",
             [python, str(ROOT / "tools/validate_geosite_rule_records.py"), str(work / "v2fly-rules.jsonl")],
             "python tools/validate_geosite_rule_records.py <staging>/work/v2fly-rules.jsonl"),
            ("expand-v2fly",
             [python, str(ROOT / "tools/expand_v2fly_includes.py"),
              "--jsonl", str(work / "v2fly-rules.jsonl"),
              "--manifest", str(v2fly_root / "UPSTREAM_MANIFEST.json"),
              "--output", str(work / "v2fly-expanded.jsonl"),
              "--summary", str(work / "v2fly-expand-summary.json")],
             "python tools/expand_v2fly_includes.py --jsonl <staging>/work/v2fly-rules.jsonl --manifest <source-root>/sources/geosite/v2fly/domain-list-community/UPSTREAM_MANIFEST.json --output <staging>/work/v2fly-expanded.jsonl --summary <staging>/work/v2fly-expand-summary.json"),
            ("canonicalize-v2fly-only",
             [python, str(ROOT / "tools/canonicalize_geosite_candidates.py"),
              "--v2fly", str(work / "v2fly-expanded.jsonl"),
              "--output", str(staging / "geosite/v2fly-canonical.jsonl"),
              "--summary", str(work / "v2fly-canonical-summary.json")],
             "python tools/canonicalize_geosite_candidates.py --v2fly <staging>/work/v2fly-expanded.jsonl --output <staging>/geosite/v2fly-canonical.jsonl --summary <staging>/work/v2fly-canonical-summary.json  # no --sing: review data excluded"),
            ("validate-canonical",
             [python, str(ROOT / "tools/validate_geosite_canonical_candidates.py"),
              str(staging / "geosite/v2fly-canonical.jsonl")],
             "python tools/validate_geosite_canonical_candidates.py <staging>/geosite/v2fly-canonical.jsonl"),
            ("parse-china-list",
             [python, str(ROOT / "tools/parse_china_list.py"),
              "--data-root", str(china_root),
              "--manifest", str(china_root / "UPSTREAM_MANIFEST.json"),
              "--output", str(work / "china-list-rules.jsonl"),
              "--summary", str(work / "china-list-parse-summary.json")],
             "python tools/parse_china_list.py --data-root <source-root>/sources/geosite/felixonmars/dnsmasq-china-list --manifest <source-root>/sources/geosite/felixonmars/dnsmasq-china-list/UPSTREAM_MANIFEST.json --output <staging>/work/china-list-rules.jsonl --summary <staging>/work/china-list-parse-summary.json"),
            ("validate-china-list-records",
             [python, str(ROOT / "tools/validate_geosite_rule_records.py"),
              "--schema", str(ROOT / "schemas/china-list-rule-record.schema.json"),
              str(work / "china-list-rules.jsonl")],
             "python tools/validate_geosite_rule_records.py --schema schemas/china-list-rule-record.schema.json <staging>/work/china-list-rules.jsonl"),
            ("canonicalize-china-list",
             [python, str(ROOT / "tools/canonicalize_geosite_candidates.py"),
              "--china-list", str(work / "china-list-rules.jsonl"),
              "--output", str(staging / "geosite/china-list-canonical.jsonl"),
              "--summary", str(work / "china-list-canonical-summary.json")],
             "python tools/canonicalize_geosite_candidates.py --china-list <staging>/work/china-list-rules.jsonl --output <staging>/geosite/china-list-canonical.jsonl --summary <staging>/work/china-list-canonical-summary.json  # category china-list only; never cn/geolocation-cn"),
            ("validate-china-list-canonical",
             [python, str(ROOT / "tools/validate_geosite_canonical_candidates.py"),
              str(staging / "geosite/china-list-canonical.jsonl")],
             "python tools/validate_geosite_canonical_candidates.py <staging>/geosite/china-list-canonical.jsonl"),
            *[(step_name, argv, display)
              for label in ("google-cn", "apple-cn")
              for step_name, argv, display in (
                  (f"parse-{label}",
                   [python, str(ROOT / "tools/parse_china_list.py"),
                    "--category", label,
                    "--data-root", str(china_root),
                    "--manifest", str(china_root / "UPSTREAM_MANIFEST.json"),
                    "--output", str(work / f"{label}-rules.jsonl"),
                    "--summary", str(work / f"{label}-parse-summary.json")],
                   f"python tools/parse_china_list.py --category {label} --data-root <source-root>/sources/geosite/felixonmars/dnsmasq-china-list --manifest <source-root>/sources/geosite/felixonmars/dnsmasq-china-list/UPSTREAM_MANIFEST.json --output <staging>/work/{label}-rules.jsonl --summary <staging>/work/{label}-parse-summary.json  # domain/full exact, MetaCubeX-equivalent"),
                  (f"validate-{label}-records",
                   [python, str(ROOT / "tools/validate_geosite_rule_records.py"),
                    "--schema", str(ROOT / "schemas/china-list-rule-record.schema.json"),
                    str(work / f"{label}-rules.jsonl")],
                   f"python tools/validate_geosite_rule_records.py --schema schemas/china-list-rule-record.schema.json <staging>/work/{label}-rules.jsonl"),
                  (f"canonicalize-{label}",
                   [python, str(ROOT / "tools/canonicalize_geosite_candidates.py"),
                    "--china-list", str(work / f"{label}-rules.jsonl"),
                    "--output", str(staging / f"geosite/{label}-canonical.jsonl"),
                    "--summary", str(work / f"{label}-canonical-summary.json")],
                   f"python tools/canonicalize_geosite_candidates.py --china-list <staging>/work/{label}-rules.jsonl --output <staging>/geosite/{label}-canonical.jsonl --summary <staging>/work/{label}-canonical-summary.json  # category {label} only, independent canonical"),
                  (f"validate-{label}-canonical",
                   [python, str(ROOT / "tools/validate_geosite_canonical_candidates.py"),
                    str(staging / f"geosite/{label}-canonical.jsonl")],
                   f"python tools/validate_geosite_canonical_candidates.py <staging>/geosite/{label}-canonical.jsonl"),
              )],
            ("parse-ipverse",
             [python, str(ROOT / "tools/parse_ipverse_geoip.py"),
              "--source-root", str(source_root),
              "--summary-dir", str(source_root / "manifests/generated/geoip/ipverse"),
              *[arg for product, pin in IPVERSE_PINS.items()
                for arg in ("--pin", f"{product}={pin['upstream_commit']}")],
              "--output-dir", str(staging / "geoip"),
              "--schema", str(ROOT / "schemas/geoip-source-record.schema.json"),
              "--source-file-schema", str(ROOT / "schemas/geoip-source-file.schema.json")],
             "python tools/parse_ipverse_geoip.py --source-root <source-root> --summary-dir <source-root>/manifests/generated/geoip/ipverse --output-dir <staging>/geoip --schema schemas/geoip-source-record.schema.json --source-file-schema schemas/geoip-source-file.schema.json"),
            ("parse-dbip-country-lite",
             [python, str(ROOT / "tools/parse_dbip_country_lite.py"),
              "--data-root", str(dbip_root),
              "--output-dir", str(staging / "geoip")],
             "python tools/parse_dbip_country_lite.py --data-root <source-root>/sources/geoip/dbip/country-lite/2027-01 --output-dir <staging>/geoip  # geoip-country only; never rir-country"),
            ("parse-loyalsoldier-geoip-service",
             [python, str(ROOT / "tools/parse_loyalsoldier_geoip_service.py"),
              "--data-root", str(loyal_root),
              "--output-dir", str(staging / "geoip")],
             "python tools/parse_loyalsoldier_geoip_service.py --data-root <source-root>/sources/geoip/loyalsoldier/service/202612310016 --output-dir <staging>/geoip  # geoip-service only; never geoip-country/rir-country"),
        ]
        for name, argv, display in steps:
            run_step(name, argv, commands, display)

        parse_summary = json.loads((work / "v2fly-parse-summary.json").read_text(encoding="utf-8"))
        expand_report = json.loads((work / "v2fly-expand-summary.json").read_text(encoding="utf-8"))
        canonical_summary = json.loads((work / "v2fly-canonical-summary.json").read_text(encoding="utf-8"))
        if canonical_summary.get("input_families") != ["v2fly/domain-list-community"]:
            raise BuildError(f"canonical input_families must be v2fly-only, got {canonical_summary.get('input_families')}")
        if canonical_summary.get("public_export_allowed") is not False:
            raise BuildError("canonical public_export_allowed must be false")
        (staging / "geosite/v2fly-summary.json").write_text(
            json.dumps({"parse": parse_summary, "expand": expand_report["summary"],
                        "canonical": canonical_summary}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        felixonmars_summaries = {}
        for label in ("china-list", "google-cn", "apple-cn"):
            parse_summary_cat = json.loads(
                (work / f"{label}-parse-summary.json").read_text(encoding="utf-8"))
            canonical_summary_cat = json.loads(
                (work / f"{label}-canonical-summary.json").read_text(encoding="utf-8"))
            if canonical_summary_cat.get("input_families") != ["felixonmars/dnsmasq-china-list"]:
                raise BuildError(
                    f"{label} canonical input_families must be felixonmars-only, "
                    f"got {canonical_summary_cat.get('input_families')}")
            if canonical_summary_cat.get("public_export_allowed") is not False:
                raise BuildError(f"{label} canonical public_export_allowed must be false")
            expected_matcher = "domain_suffix" if label == "china-list" else "domain"
            if parse_summary_cat.get("category") != label \
                    or parse_summary_cat.get("matcher_type") != expected_matcher:
                raise BuildError(
                    f"{label} parse category/matcher must be "
                    f"{label}/{expected_matcher}, got "
                    f"{parse_summary_cat.get('category')}/"
                    f"{parse_summary_cat.get('matcher_type')}")
            (staging / f"geosite/{label}-summary.json").write_text(
                json.dumps({"parse": parse_summary_cat,
                            "canonical": canonical_summary_cat},
                           ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            felixonmars_summaries[label] = (parse_summary_cat, canonical_summary_cat)
        china_parse_summary, china_canonical_summary = felixonmars_summaries["china-list"]

        expanded_with_attributes = 0
        with (work / "v2fly-expanded.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip() and json.loads(line).get("attributes"):
                    expanded_with_attributes += 1
        labels = set()
        with (staging / "geosite/v2fly-canonical.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    labels.add(json.loads(line)["target_label"])

        dbip_summary = json.loads(
            (staging / "geoip/dbip-country-lite-summary.json")
            .read_text(encoding="utf-8"))
        if dbip_summary.get("category") != "geoip-country" \
                or dbip_summary.get("semantics") != "ip-geolocation-country" \
                or dbip_summary.get("attribution") != DBIP_PIN["attribution_text"] \
                or dbip_summary.get("public_export_allowed") is not False:
            raise BuildError(
                "DB-IP summary must be geoip-country/ip-geolocation-country "
                "with DB-IP attribution and public_export_allowed=false")

        loyal_summary = json.loads(
            (staging / "geoip/loyalsoldier-geoip-service-summary.json")
            .read_text(encoding="utf-8"))
        if loyal_summary.get("category") != "geoip-service" \
                or loyal_summary.get("semantics") != "service-prefix" \
                or loyal_summary.get("attribution") != LOYAL_ATTRIBUTION \
                or loyal_summary.get("license") != LOYAL_LICENSE \
                or loyal_summary.get("public_export_allowed") is not False:
            raise BuildError(
                "Loyalsoldier summary must be geoip-service/"
                "service-prefix with CC-BY-SA/GPL + MaxMind "
                "attribution and public_export_allowed=false")

        by_product: dict[str, int] = {}
        by_semantics: Counter = Counter()
        source_files_total = 0
        for product in IPVERSE_PINS:
            records_path = staging / "geoip" / f"{product}.records.jsonl"
            count = 0
            with records_path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        count += 1
                        by_semantics[json.loads(line)["semantics"]] += 1
            by_product[product] = count
            source_files_total += count_jsonl(staging / "geoip" / f"{product}.source-files.jsonl")

        counts = {
            "v2fly": {
                "source_files": parse_summary["source_file_count"],
                "parsed_records": parse_summary["parsed_record_count"],
                "include_refs": parse_summary["include_reference_count"],
                "expanded_contributions": expand_report["summary"]["expanded_contribution_count"],
                "canonical_records": canonical_summary["canonical_record_count"],
                "labels": len(labels),
                "expanded_records_with_attributes": expanded_with_attributes,
            },
            "china_list": {
                "source_files": 1,
                "total_lines": china_parse_summary["total_lines"],
                "blank_lines": china_parse_summary["blank_lines"],
                "comment_lines": china_parse_summary["comment_lines"],
                "parsed_records": china_parse_summary["parsed_record_count"],
                "unique_domains": china_parse_summary["unique_domain_count"],
                "duplicate_records": china_parse_summary["duplicate_record_count"],
                "canonical_records": china_canonical_summary["canonical_record_count"],
                "single_label_domains": china_parse_summary["single_label_count"],
            },
            **{
                label.replace("-", "_"): {
                    "source_files": 1,
                    "total_lines": felixonmars_summaries[label][0]["total_lines"],
                    "blank_lines": felixonmars_summaries[label][0]["blank_lines"],
                    "comment_lines": felixonmars_summaries[label][0]["comment_lines"],
                    "parsed_records": felixonmars_summaries[label][0]["parsed_record_count"],
                    "unique_domains": felixonmars_summaries[label][0]["unique_domain_count"],
                    "duplicate_records": felixonmars_summaries[label][0]["duplicate_record_count"],
                    "canonical_records": felixonmars_summaries[label][1]["canonical_record_count"],
                    "single_label_domains": felixonmars_summaries[label][0]["single_label_count"],
                }
                for label in ("google-cn", "apple-cn")
            },
            "dbip_country_lite": {
                key: dbip_summary[key]
                for key in PINNED_COUNTS["dbip_country_lite"]
            },
            "loyalsoldier_geoip_service": {
                key: loyal_summary[key]
                for key in PINNED_COUNTS["loyalsoldier_geoip_service"]
            },
            "ipverse": {
                "source_files": source_files_total,
                "normalized_records": sum(by_product.values()),
                "by_product": by_product,
                "by_semantics": {key: by_semantics.get(key, 0) for key in PINNED_COUNTS["ipverse"]["by_semantics"]},
            },
        }
        if assert_pinned_counts and counts != PINNED_COUNTS:
            raise BuildError(
                "pinned count reconciliation failed (investigate, do not edit expectations): "
                f"expected={json.dumps(PINNED_COUNTS, sort_keys=True)} actual={json.dumps(counts, sort_keys=True)}"
            )

        # License text copies (MIT notice obligation; CC0 provenance evidence).
        license_sources = {
            V2FLY_SOURCE_ID: (v2fly_root / "LICENSE", "licenses/v2fly-LICENSE", None),
            CHINA_SOURCE_ID: (china_root / "LICENSE", "licenses/china-list-LICENSE",
                              china_manifest.get("license_sha256")),
            DBIP_SOURCE_ID: (dbip_root / "LICENSE-CC-BY-4.0.txt",
                             "licenses/dbip-CC-BY-4.0-LICENSE",
                             dbip_manifest.get("license_sha256")),
        }
        # Dual license: both texts ship; the second file is added
        # as an extra license_files entry for the same source below.
        license_sources[LOYAL_SOURCE_ID] = (
            loyal_root / "LICENSE-CC-BY-SA-4.0.txt",
            "licenses/loyalsoldier-CC-BY-SA-4.0-LICENSE",
            next(f["sha256"] for f in loyal_manifest["license_files"]
                 if f["path"] == "LICENSE-CC-BY-SA-4.0.txt"),
        )
        for product, pin in IPVERSE_PINS.items():
            license_sources[pin["source_id"]] = (
                source_root / f"sources/geoip/ipverse/{product}/{pin['upstream_commit']}/LICENSE",
                f"licenses/ipverse-{product}-LICENSE",
                ipverse_summaries[product]["license_file_sha256"],
            )
        license_files = []
        license_sha = {}
        for source_id, (origin, relative, expected_sha) in license_sources.items():
            if not origin.is_file():
                raise BuildError(f"license file missing for {source_id}: {origin}")
            destination = staging / relative
            shutil.copyfile(origin, destination)
            digest = sha256_file(destination)
            if expected_sha and digest != expected_sha:
                raise BuildError(f"{source_id}: LICENSE sha256 {digest} != summary {expected_sha}")
            license_sha[source_id] = digest
            license_files.append({"path": relative, "source_id": source_id,
                                  "size_bytes": destination.stat().st_size, "sha256": digest})
        gpl_origin = loyal_root / "LICENSE-GPL-3.0.txt"
        gpl_relative = "licenses/loyalsoldier-GPL-3.0-LICENSE"
        if not gpl_origin.is_file():
            raise BuildError(f"license file missing for {LOYAL_SOURCE_ID}: {gpl_origin}")
        shutil.copyfile(gpl_origin, staging / gpl_relative)
        gpl_digest = sha256_file(staging / gpl_relative)
        gpl_expected = next(f["sha256"] for f in loyal_manifest["license_files"]
                            if f["path"] == "LICENSE-GPL-3.0.txt")
        if gpl_digest != gpl_expected:
            raise BuildError(
                f"{LOYAL_SOURCE_ID}: GPL LICENSE sha256 {gpl_digest} "
                f"!= manifest {gpl_expected}")
        license_files.append({
            "path": gpl_relative, "source_id": LOYAL_SOURCE_ID,
            "size_bytes": (staging / gpl_relative).stat().st_size,
            "sha256": gpl_digest})

        sources = [{
            "source_id": V2FLY_SOURCE_ID,
            "upstream_repository": V2FLY_PIN["upstream_repository"],
            "upstream_commit": V2FLY_PIN["upstream_commit"],
            "license": "MIT",
            "license_scope": "repository",
            "license_status": "approved",
            "license_evidence_url": v2fly_manifest["license_evidence_url"],
            "attribution_text": "Domain List Community by v2fly contributors (MIT)",
            "captured_at": v2fly_manifest["captured_at"],
            "file_count": v2fly_manifest["file_count"],
            "total_bytes": parse_summary["source_bytes"],
            "license_file_sha256": license_sha[V2FLY_SOURCE_ID],
        }]
        sources.append({
            "source_id": CHINA_SOURCE_ID,
            "upstream_repository": CHINA_PIN["upstream_repository"],
            "upstream_commit": CHINA_PIN["upstream_commit"],
            "license": "WTFPL",
            "license_scope": "repository",
            "license_status": "approved",
            "license_evidence_url": (
                f"https://github.com/{CHINA_PIN['upstream_repository']}"
                f"/blob/{CHINA_PIN['upstream_commit']}/LICENSE"),
            "attribution_text": "dnsmasq-china-list by Felix Yan and contributors (WTFPL)",
            "captured_at": china_manifest.get("captured_at", ""),
            "file_count": 3,
            "total_bytes": sum(
                felixonmars_summaries[label][0]["source_bytes"]
                for label in ("china-list", "google-cn", "apple-cn")),
            "license_file_sha256": license_sha[CHINA_SOURCE_ID],
        })
        sources.append({
            "source_id": DBIP_SOURCE_ID,
            "upstream_repository": DBIP_PIN["upstream_repository"],
            "upstream_release": DBIP_PIN["upstream_release"],
            "license": "CC-BY-4.0",
            "license_scope": "dataset",
            # Obligations (attribution + link) are satisfied by this
            # manifest entry, the shipped legalcode and the Rules
            # attribution chain; the validator rejects the snapshot
            # without the exact attribution text.
            "license_status": "approved",
            "license_evidence_url": "https://db-ip.com/db/download/ip-to-country-lite",
            "attribution_text": DBIP_PIN["attribution_text"],
            "attribution_url": "https://db-ip.com",
            "captured_at": dbip_manifest.get("captured_at", ""),
            "file_count": 1,
            "total_bytes": dbip_manifest["files"][0]["size_bytes"],
            "license_file_sha256": license_sha[DBIP_SOURCE_ID],
        })
        sources.append({
            "source_id": LOYAL_SOURCE_ID,
            "upstream_repository": LOYAL_PIN["upstream_repository"],
            "upstream_commit": LOYAL_PIN["release_commit"],
            "upstream_release": LOYAL_PIN["upstream_release"],
            "license": LOYAL_LICENSE,
            "license_scope": "repository",
            # Obligations (dual license texts, MaxMind attribution,
            # share-alike, latest-only/30-day destruction) are
            # satisfied by this manifest entry, the shipped license
            # texts and the Rules attribution chain; the validator
            # rejects the snapshot without the exact attribution.
            "license_status": "approved",
            "license_evidence_url": "https://github.com/Loyalsoldier/geoip/blob/master/README.md",
            "attribution_text": LOYAL_ATTRIBUTION,
            "attribution_url": "https://www.maxmind.com",
            "captured_at": loyal_manifest.get("captured_at", ""),
            "file_count": loyal_manifest["file_count"],
            "total_bytes": sum(f["size_bytes"]
                               for f in loyal_manifest["files"]),
            "license_file_sha256": license_sha[LOYAL_SOURCE_ID],
        })
        for product, pin in IPVERSE_PINS.items():
            summary = ipverse_summaries[product]
            sources.append({
                "source_id": pin["source_id"],
                "upstream_repository": pin["upstream_repository"],
                "upstream_commit": pin["upstream_commit"],
                "license": "CC0-1.0",
                "license_scope": pin["license_scope"],
                "license_status": "approved",
                "license_evidence_url": f"https://github.com/{pin['upstream_repository']}/blob/{pin['upstream_commit']}/LICENSE",
                "attribution_text": f"{pin['upstream_repository']} (CC0-1.0)",
                "captured_at": summary["captured_at"],
                "file_count": summary["data_file_count"],
                "total_bytes": summary["data_total_bytes"],
                "tree_sha": summary["tree_sha"],
                "license_file_sha256": summary["license_file_sha256"],
                "readme_sha256": summary["readme_sha256"],
            })

        # Intermediates never enter the published snapshot.
        shutil.rmtree(work)

        data_files = []
        for path, (role, source_id, schema) in EXPECTED_DATA_FILES.items():
            target_file = staging / path
            if not target_file.is_file():
                raise BuildError(f"expected snapshot file missing: {path}")
            data_files.append({
                "path": path,
                "role": role,
                "source_id": source_id,
                "record_count": count_jsonl(target_file) if path.endswith(".jsonl") else 1,
                "size_bytes": target_file.stat().st_size,
                "sha256": sha256_file(target_file),
                "schema": schema,
            })

        try:
            from importlib.metadata import version as pkg_version

            jsonschema_version = pkg_version("jsonschema")
        except Exception:
            jsonschema_version = "unknown"
        manifest = {
            "schema_version": "1.4.0",
            "snapshot_kind": "internal-production",
            "build_id": build_id,
            "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "publication_target": "internal",
            "public_export": False,
            "source_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Source", "commit_sha": source_commit},
            "database_repository": {"repository": "cn-wanmei/GeoSite-GeoIP-Database", "commit_sha": database_commit},
            "sources": sources,
            "data_files": data_files,
            "license_files": license_files,
            "counts": counts,
            "excluded_from_client": [
                {"semantics": "asn-origin-prefix",
                 "record_count": counts["ipverse"]["by_semantics"]["asn-origin-prefix"],
                 "reason": "per-ASN client files (~190k) are out of stage-1 scope; data is fully retained in the snapshot for a stage-3 presentation decision"},
                {"semantics": "country-metadata",
                 "record_count": counts["ipverse"]["by_semantics"]["rir-delegated-country-metadata"]
                 + counts["ipverse"]["by_semantics"]["network-registration-country-metadata"],
                 "reason": "country metadata produces no client rules (renderer skips it)"},
            ],
            "generation": {
                "builder": "tools/build_internal_snapshot.py",
                "commands": commands + ["python tools/validate_internal_snapshot.py <snapshot-dir>"],
                "tool_versions": {"python": sys.version.split()[0], "jsonschema": jsonschema_version,
                                  "builder": BUILDER_VERSION},
            },
            "validation": {"status": "passed",
                           "checks": ["schema", "const", "allowlist", "sha256", "counts", "referential", "licenses"]},
        }
        # Manifest is written last: its presence means the snapshot is complete.
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        errors = validate_snapshot(staging)
        if errors:
            raise BuildError(f"snapshot validation failed: {errors}")
        print(f"[build] validation passed for {build_id}", flush=True)

        fsync_tree(staging)
        # staging is a sibling of target under output_root (same
        # filesystem) and target does not exist, so rename publishes the
        # complete snapshot atomically; fsync the parent so the rename
        # itself is durable before switching `current` (R6). If the
        # switch then fails, `current` still points at the previous
        # snapshot and a rerun idempotently completes the switch.
        if staging.stat().st_dev != output_root.stat().st_dev:
            raise BuildError("staging and output_root are on different filesystems; atomic publish impossible")
        os.rename(staging, target)
        fsync_dir(output_root)
        switch_current(output_root, build_id)
        prune(output_root, keep, build_id)
    except BaseException:
        if staging.exists():
            failed = output_root / f".failed-{build_id}-{now.strftime('%Y%m%dT%H%M%S')}"
            if failed.exists():
                shutil.rmtree(failed)
            os.rename(staging, failed)
            for old in output_root.glob(".failed-*"):
                if old != failed:
                    shutil.rmtree(old, ignore_errors=True)
            print(f"[build] FAILED; staging preserved at {failed}; current untouched", file=sys.stderr, flush=True)
        raise

    total_bytes = sum(p.stat().st_size for p in target.rglob("*") if p.is_file())
    elapsed = round(time.monotonic() - started, 3)
    print(f"[build] published {build_id} at {target} ({total_bytes} bytes, {elapsed}s); "
          f"canonical={counts['v2fly']['canonical_records']} "
          f"china_list={counts['china_list']['canonical_records']} "
          f"google_cn={counts['google_cn']['canonical_records']} "
          f"apple_cn={counts['apple_cn']['canonical_records']} "
          f"dbip_geoip_country={counts['dbip_country_lite']['canonical_records']} "
          f"geoip_service={counts['loyalsoldier_geoip_service']['canonical_records']} "
          f"ipverse={counts['ipverse']['normalized_records']}; "
          "public_export=false", flush=True)
    return {"build_id": build_id, "path": str(target), "idempotent": False,
            "total_bytes": total_bytes, "elapsed_seconds": elapsed, "counts": counts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Checked-out GeoSite-GeoIP-Source root")
    parser.add_argument("--output-root", type=Path, default=ROOT / "build" / "snapshots",
                        help="Snapshot root on workspace disk (never /tmp tmpfs)")
    parser.add_argument("--keep", type=int, default=3, help="Successful snapshots to retain")
    parser.add_argument("--source-commit", help="Source commit SHA (default: git HEAD of --source-root)")
    parser.add_argument("--database-commit", help="Database commit SHA (default: GITHUB_SHA or git HEAD)")
    parser.add_argument("--assert-pinned-counts", "--assert-stage1-counts",
                        dest="assert_pinned_counts", action="store_true",
                        help="Fail unless counts equal the stage-1 reconciliation truth values")
    parser.add_argument("--min-free-gb", type=float, default=2.0, help="Free-space precheck threshold")
    args = parser.parse_args()
    try:
        build_snapshot(
            args.source_root, args.output_root, keep=args.keep,
            source_commit=args.source_commit, database_commit=args.database_commit,
            assert_pinned_counts=args.assert_pinned_counts,
            min_free_bytes=int(args.min_free_gb * 1024**3),
        )
    except (BuildError, OSError, KeyError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
