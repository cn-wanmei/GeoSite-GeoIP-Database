#!/usr/bin/env python3
"""Parse felixonmars/dnsmasq-china-list accelerated domains into rule records.

Semantics (user decision 2027-01-02): the upstream
``accelerated-domains.china.conf`` list becomes its own GeoSite category
``china-list`` with ``domain_suffix`` matchers. dnsmasq
``server=/<domain>/<resolver>`` means "this domain and its subdomains use
the given resolver", which is exactly domain_suffix matching; the resolver
address itself carries no routing semantics and is preserved only in
provenance (``resolver`` field / raw line).

``china-list`` is NOT ``cn`` and NOT ``geolocation-cn``: those v2fly
categories are curated include trees, while china-list is the upstream
"accelerated in mainland China" domain list (NS/resolution based). The
categories overlap but neither contains the other by construction; this
parser never merges, renames or substitutes them. ``apple.china.conf`` /
``google.china.conf`` (optional vendor lists) and ``bogus-nxdomain``
(NXDOMAIN hijack addresses, not domains) are deliberately out of scope.

License gate: WTFPL (repository scope) is approved for this source only
(user decision 2027-01-02). Any other license, source identity, commit
drift against the Source manifest, or file hash mismatch fails closed.
Records still carry ``public_export_allowed=false``; snapshot-level
publication decisions live in the snapshot manifest, not per record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

SOURCE_ID = "geosite.felixonmars.dnsmasq-china-list"
REPOSITORY = "felixonmars/dnsmasq-china-list"
CATEGORY = "china-list"
DATA_FILE = "accelerated-domains.china.conf"
LICENSE = "WTFPL"
LICENSE_SCOPE = "repository"
LICENSE_URL = "https://github.com/felixonmars/dnsmasq-china-list/blob/{commit}/LICENSE"

SERVER_RE = re.compile(r"^server=/([^/\s]+)/([^/\s]*)$")
# LDH labels (punycode included); single-label TLD entries such as "cn"
# are valid upstream entries and stay domain_suffix matchers.
DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def parse_line(line: str) -> tuple[str, str] | None:
    """Return (domain, resolver) or None for blank/comment lines.

    Anything else that is not exactly ``server=/<domain>/<resolver>``
    raises: silently skipping unknown dnsmasq directives would lose rules.
    """
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    match = SERVER_RE.match(stripped)
    if not match:
        raise ValueError(f"unsupported china-list line: {line.rstrip()!r}")
    domain, resolver = match.groups()
    domain = domain.rstrip(".").lower()
    if domain.startswith(".") or not DOMAIN_RE.match(domain):
        raise ValueError(f"invalid china-list domain: {domain!r} in line {line.rstrip()!r}")
    try:
        domain = domain.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"invalid IDNA china-list domain: {domain!r}") from exc
    return domain, resolver


def load_manifest(manifest_path: Path) -> tuple[dict, dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checks = {
        "source_id": SOURCE_ID,
        "upstream_repository": REPOSITORY,
        "license": LICENSE,
        "license_scope": LICENSE_SCOPE,
    }
    for key, expected in checks.items():
        if manifest.get(key) != expected:
            raise ValueError(
                f"china-list manifest {key}={manifest.get(key)!r}, expected {expected!r} "
                "(WTFPL approval covers this source only; drift refused)"
            )
    # Source manifests historically omit license_status; when present it
    # must be approved. Approval itself is pinned by the snapshot builder.
    status = manifest.get("license_status")
    if status is not None and status != "approved":
        raise ValueError(f"china-list license_status={status!r}, expected 'approved'")
    commit = manifest.get("commit_sha")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("china-list manifest commit_sha must be a full commit SHA")
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("china-list manifest files must be a list")
    matches = [item for item in entries if item.get("path") == DATA_FILE]
    if len(matches) != 1:
        raise ValueError(f"china-list manifest must list {DATA_FILE} exactly once, got {len(matches)}")
    return manifest, matches[0]


def parse_tree(data_root: Path, manifest_path: Path) -> tuple[list[dict], dict]:
    manifest, entry = load_manifest(manifest_path)
    commit = manifest["commit_sha"]
    data_path = data_root / DATA_FILE
    if not data_path.is_file():
        raise ValueError(f"china-list data file missing: {data_path}")
    payload = data_path.read_bytes()
    sha256 = hashlib.sha256(payload).hexdigest()
    blob = git_blob_sha(payload)
    if len(payload) != entry.get("size_bytes"):
        raise ValueError(f"size mismatch: {DATA_FILE}")
    if sha256 != entry.get("sha256"):
        raise ValueError(f"SHA256 mismatch: {DATA_FILE}")
    if blob != entry.get("git_blob_sha"):
        raise ValueError(f"Git blob SHA mismatch: {DATA_FILE}")
    try:
        content = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"non-UTF-8 file: {DATA_FILE}") from exc

    records: list[dict] = []
    resolvers: Counter = Counter()
    blank = comment = 0
    lines = content.splitlines()
    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            blank += 1
            continue
        if stripped.startswith("#"):
            comment += 1
            continue
        try:
            parsed = parse_line(line)
        except ValueError as exc:
            raise ValueError(f"{DATA_FILE}:{line_no}: {exc}") from exc
        assert parsed is not None
        domain, resolver = parsed
        resolvers[resolver] += 1
        records.append({
            "schema_version": "1.0.0",
            "record_id": f"geosite-rule:{SOURCE_ID}:{commit}:{CATEGORY}:{line_no}",
            "dataset_kind": "geosite",
            "record_kind": "domain-rule",
            "source_label": CATEGORY,
            "rule_type": "domain_suffix",
            "rule_value": domain,
            "resolver": resolver,
            "attributes": [],
            "source_snapshot": {
                "source_id": SOURCE_ID,
                "upstream_repository": REPOSITORY,
                "upstream_commit": commit,
                "source_path": DATA_FILE,
                "line_number": line_no,
                "git_blob_sha": blob,
                "content_sha256": sha256,
                "license": LICENSE,
                "license_scope": LICENSE_SCOPE,
                "license_status": "approved",
                "license_evidence_url": LICENSE_URL.format(commit=commit),
            },
            "raw_line": line,
            "public_export_allowed": False,
        })

    unique_domains = {record["rule_value"] for record in records}
    summary = {
        "schema_version": "1.0.0",
        "source_id": SOURCE_ID,
        "upstream_repository": REPOSITORY,
        "upstream_commit": commit,
        "category": CATEGORY,
        "matcher_type": "domain_suffix",
        "source_file": DATA_FILE,
        "source_bytes": len(payload),
        "content_sha256": sha256,
        "git_blob_sha": blob,
        "total_lines": len(lines),
        "blank_lines": blank,
        "comment_lines": comment,
        "parsed_record_count": len(records),
        "unique_domain_count": len(unique_domains),
        "duplicate_record_count": len(records) - len(unique_domains),
        "single_label_count": sum(1 for d in unique_domains if "." not in d),
        "resolver_counts": dict(sorted(resolvers.items())),
        "content_sha256_verified": True,
        "git_blob_sha_verified": True,
        "public_export_allowed": False,
        "scope_note": (
            "china-list is the felixonmars accelerated-domains list as its own "
            "domain_suffix category; it is not cn/geolocation-cn and is never "
            "merged into them. apple/google vendor lists and bogus-nxdomain "
            "are out of scope. WTFPL approved for this source only "
            "(user decision 2027-01-02)."
        ),
    }
    # Reconciliation identity: every upstream line is accounted for.
    if blank + comment + len(records) != len(lines):
        raise ValueError("china-list line reconciliation failed")
    return records, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, required=True,
                        help="Source tree dir containing accelerated-domains.china.conf")
    parser.add_argument("--manifest", type=Path, required=True,
                        help="Source UPSTREAM_MANIFEST.json for dnsmasq-china-list")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    try:
        records, summary = parse_tree(args.data_root, args.manifest)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(
        f"OK: {summary['parsed_record_count']} china-list domain_suffix records "
        f"({summary['unique_domain_count']} unique, "
        f"{summary['duplicate_record_count']} duplicates) from {DATA_FILE}; "
        "export disabled"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
