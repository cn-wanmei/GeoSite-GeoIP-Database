#!/usr/bin/env python3
"""Validate a Database input manifest and enforce provenance/license gates."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = ROOT / "schemas" / "database-input-manifest.schema.json"


def validate_manifest(document: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for error in sorted(validator.iter_errors(document), key=lambda item: list(map(str, item.path))):
        location = ".".join(str(part) for part in error.absolute_path) or "$"
        errors.append(f"schema:{location}: {error.message}")

    if errors:
        return errors

    snapshots = document["source_snapshots"]
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for index, snapshot in enumerate(snapshots):
        key = (snapshot["source_id"], snapshot["snapshot_id"])
        if key in by_key:
            errors.append(f"duplicate source snapshot: {key[0]} / {key[1]}")
        by_key[key] = snapshot

        if snapshot["retention_policy"] == "temporary-processing-only" and not snapshot["delete_after"]:
            errors.append(f"temporary snapshot requires delete_after: {key[0]} / {key[1]}")

    coverage: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in document["obligation_coverage"]:
        key = (item["source_id"], item["snapshot_id"], item["obligation_id"])
        if key in coverage:
            errors.append(f"duplicate obligation coverage: {' / '.join(key)}")
        coverage[key] = item

    for record in document["records"]:
        for provenance in record["provenance"]:
            key = (provenance["source_id"], provenance["snapshot_id"])
            snapshot = by_key.get(key)
            if snapshot is None:
                errors.append(
                    f"record {record['record_id']} references unknown source snapshot: "
                    f"{key[0]} / {key[1]}"
                )
                continue
            known_obligations = {item["obligation_id"] for item in snapshot["obligations"]}
            carried_obligations = set(provenance["obligation_ids"])
            missing_obligations = known_obligations - carried_obligations
            for obligation_id in sorted(missing_obligations):
                errors.append(
                    f"record {record['record_id']} drops source obligation "
                    f"{obligation_id} for {key[0]} / {key[1]}"
                )
            for obligation_id in provenance["obligation_ids"]:
                if obligation_id not in known_obligations:
                    errors.append(
                        f"record {record['record_id']} references unknown obligation "
                        f"{obligation_id} for {key[0]} / {key[1]}"
                    )

    if document["publication_target"] == "public":
        for key, snapshot in by_key.items():
            if snapshot["license_status"] not in ("approved", "approved-with-obligations"):
                errors.append(
                    f"public publication blocked by license status {snapshot['license_status']}: "
                    f"{key[0]} / {key[1]}"
                )
            if not snapshot["public_distribution_allowed"]:
                errors.append(f"public distribution not allowed: {key[0]} / {key[1]}")
            for obligation in snapshot["obligations"]:
                obligation_key = (*key, obligation["obligation_id"])
                result = coverage.get(obligation_key)
                if result is None:
                    errors.append(
                        f"missing obligation coverage: {key[0]} / {key[1]} / "
                        f"{obligation['obligation_id']}"
                    )
                elif result["status"] == "pending":
                    errors.append(
                        f"pending obligation blocks publication: {key[0]} / {key[1]} / "
                        f"{obligation['obligation_id']}"
                    )
                elif not result["evidence_ref"]:
                    errors.append(
                        f"obligation coverage requires evidence_ref: {key[0]} / {key[1]} / "
                        f"{obligation['obligation_id']}"
                    )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Path to a Database input manifest JSON file")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args()

    try:
        document = json.loads(args.manifest.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: unable to read JSON input: {exc}", file=sys.stderr)
        return 2

    errors = validate_manifest(document, schema)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(
        "OK: Database manifest "
        f"({len(document['source_snapshots'])} source snapshots, "
        f"{len(document['records'])} records, "
        f"target={document['publication_target']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
