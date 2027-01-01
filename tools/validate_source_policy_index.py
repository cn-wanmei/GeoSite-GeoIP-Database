#!/usr/bin/env python3
"""Validate Source's mutable current license-policy index against immutable manifests."""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

def revision_for(rows: list[dict[str, Any]]) -> str:
    policies = []
    for row in rows:
        policies.append({
            "license_review": row.get("license_review", {}),
            "collection_policy": row.get("collection_policy", {}),
            "policy_tags": [tag for tag in row.get("tags", []) if str(tag).startswith("license-")],
        })
    canonical = json.dumps(policies, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16]

def validate_policy_index(index: dict[str, Any], manifest_dir: Path) -> list[str]:
    errors: list[str] = []
    if index.get("schema_version") != "1.0.0" or index.get("index_type") != "mutable-current-license-policy-pointer":
        return ["unsupported or invalid policy index schema/type"]
    entries = index.get("sources")
    if not isinstance(entries, list):
        return ["policy index sources must be an array"]
    seen: set[str] = set()
    for entry in entries:
        source_id = entry.get("source_id")
        if not isinstance(source_id, str) or not source_id:
            errors.append("policy index entry has empty source_id")
            continue
        if source_id in seen:
            errors.append(f"duplicate policy index source_id: {source_id}")
            continue
        seen.add(source_id)
        commit = entry.get("upstream_commit")
        revision = entry.get("policy_revision")
        filename = entry.get("manifest_path")
        if not isinstance(commit, str) or len(commit) != 40:
            errors.append(f"{source_id}: invalid upstream_commit")
            continue
        if not isinstance(revision, str) or len(revision) != 16:
            errors.append(f"{source_id}: invalid policy_revision")
            continue
        if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(f".policy-{revision}.jsonl"):
            errors.append(f"{source_id}: unsafe or mismatched manifest_path")
            continue
        path = manifest_dir / filename
        if not path.is_file():
            errors.append(f"{source_id}: current policy manifest missing: {filename}")
            continue
        rows: list[dict[str, Any]] = []
        try:
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        errors.append(f"{source_id}:{number}: invalid JSONL: {exc}")
                        rows = []
                        break
        except OSError as exc:
            errors.append(f"{source_id}: cannot read {filename}: {exc}")
            continue
        if not rows:
            errors.append(f"{source_id}: current policy manifest is empty or invalid")
            continue
        if any(row.get("source_id") != source_id for row in rows):
            errors.append(f"{source_id}: manifest contains another source_id")
        if any(row.get("upstream", {}).get("commit_sha") != commit for row in rows):
            errors.append(f"{source_id}: manifest commit differs from current policy index")
        actual_revision = revision_for(rows)
        if actual_revision != revision:
            errors.append(f"{source_id}: policy revision mismatch: index={revision}, manifest={actual_revision}")
        statuses = {row.get("license_review", {}).get("status", "review") for row in rows}
        public_values = {bool(row.get("collection_policy", {}).get("public_distribution_allowed", False)) for row in rows}
        if statuses != {entry.get("license_status")}:
            errors.append(f"{source_id}: license status differs from current policy index")
        if public_values != {bool(entry.get("public_distribution_allowed", False))}:
            errors.append(f"{source_id}: public_distribution_allowed differs from current policy index")
        if entry.get("license_status") in {"review", "restricted", "blocked"} and entry.get("public_distribution_allowed"):
            errors.append(f"{source_id}: non-approved policy cannot allow public distribution")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="Source manifests/generated/geosite/license-policy-index.json")
    parser.add_argument("--manifest-dir", type=Path, help="Directory containing the indexed immutable JSONL manifests; defaults to index parent")
    args = parser.parse_args()
    try:
        index = json.loads(args.index.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read policy index: {exc}", file=sys.stderr)
        return 2
    errors = validate_policy_index(index, args.manifest_dir or args.index.parent)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: current Source license policy index ({len(index['sources'])} sources)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
