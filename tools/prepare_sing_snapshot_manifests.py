#!/usr/bin/env python3
"""Generate UPSTREAM_MANIFEST.json for a pinned sing-geosite SRS checkout.

Storage policy (2027-01-02): sing-geosite is license_status=review, so its
SRS content is never committed to public Git or uploaded as an artifact.
CI fetches the pinned upstream commits into a temporary directory and this
tool derives the per-file manifest (path/sha256/git_blob_sha/size_bytes)
that tools/parse_sing_geosite_srs.py verifies before decompiling. The
manifest is a local CI input only; it is not published.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BRANCHES = {
    "rule-set": "geosite.sagernet.sing-geosite-stable",
    "rule-set-unstable": "geosite.sagernet.sing-geosite-unstable",
}
LICENSE_COMMIT = "dd64ae0ebf2ee69166c0510042b3e96c085f27df"
REVIEW_REASON = (
    "Repository main LICENSE declares GPL-3.0-or-later; the pinned rule-set / "
    "rule-set-unstable snapshot commits are orphan root commits containing no "
    "LICENSE file. Applicability of the repository-level GPL license to these "
    "snapshots is not established; keep license_status=review, metadata-only "
    "in public trees, content only in internal storage / CI temp."
)


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def build_manifest(directory: Path, branch: str, commit: str) -> dict:
    if branch not in BRANCHES:
        raise ValueError(f"unsupported branch: {branch}")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError(f"invalid commit SHA: {commit}")
    if not directory.is_dir():
        raise ValueError(f"SRS directory missing: {directory}")
    files = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix == ".srs":
            payload = path.read_bytes()
            files.append({
                "path": path.name,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "git_blob_sha": git_blob_sha(payload),
                "size_bytes": len(payload),
            })
    if not files:
        raise ValueError(f"no SRS files in {directory}")
    return {
        "schema_version": "1.0.0",
        "source_id": BRANCHES[branch],
        "project_name": "sing-geosite",
        "upstream_repository": "SagerNet/sing-geosite",
        "upstream_url": "https://github.com/SagerNet/sing-geosite",
        "source_branch": branch,
        "source_path": "*.srs",
        "commit_sha": commit,
        "license": "GPL-3.0-or-later",
        "license_scope": "repository",
        "license_file": "LICENSE",
        "license_commit_sha": LICENSE_COMMIT,
        "license_url": f"https://github.com/SagerNet/sing-geosite/blob/{LICENSE_COMMIT}/LICENSE",
        "file_count": len(files),
        "files": files,
        "license_status": "review",
        "license_review_reason": REVIEW_REASON,
        "public_export_allowed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stable-dir", type=Path, required=True)
    parser.add_argument("--stable-commit", required=True)
    parser.add_argument("--unstable-dir", type=Path, required=True)
    parser.add_argument("--unstable-commit", required=True)
    args = parser.parse_args()
    try:
        for directory, branch, commit in (
            (args.stable_dir, "rule-set", args.stable_commit),
            (args.unstable_dir, "rule-set-unstable", args.unstable_commit),
        ):
            manifest = build_manifest(directory, branch, commit)
            out = directory / "UPSTREAM_MANIFEST.json"
            out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
            print(f"OK: {branch} {commit[:12]} manifest {manifest['file_count']} files -> {out}")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
