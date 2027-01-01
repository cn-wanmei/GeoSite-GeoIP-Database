#!/usr/bin/env python3
"""Build the internal merged GeoSite snapshot layer from approved mappings.

Consumes the full v2fly+sing canonical JSONL, the evidence清单 and the
append-only approval registry. Sing canonical records covered by an approved
exact-set alias are dropped (the v2fly records plus the alias layer represent
them); all other records are retained unchanged. This is an internal-only
artifact: sing license_status stays review and public_export stays false.
Any evidence drift, count mismatch or registry invalidity fails closed and
leaves the previous output untouched. Publication is crash-safe (R6):
staging is a unique sibling of the output (same filesystem), contents are
fsynced, and the swap uses renameat2(RENAME_EXCHANGE) where available
(see tools/atomic_publish.py for the fallback and its platform limits).
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atomic_publish import fsync_tree, make_staging_dir, publish_dir
from mapping_approval import (POLICY_VERSION, active_approvals, build_alias_layer,
                              load_canonical, mapping_key, validate_registry)

SING = "SagerNet/sing-geosite"

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def build(canonical_path: Path, evidence: dict, registry: dict, output_dir: Path,
          base_snapshot_build_id: str | None = None) -> dict:
    errors = validate_registry(registry)
    if errors:
        raise ValueError("invalid approval registry: " + "; ".join(errors))
    layer = build_alias_layer(evidence, registry)  # fail-closed on drift
    approved = active_approvals(registry)
    approved_sing_labels = {item["sing_source_label"] for item in approved.values()}
    expected_dropped = sum(item["rule_count"] for item in approved.values())
    records, canonical_sha = load_canonical(canonical_path)
    if canonical_sha != evidence["canonical_input_sha256"]:
        raise ValueError("canonical input hash does not match evidence (input drift)")
    if len(records) != evidence["canonical_record_count"]:
        raise ValueError("canonical record count does not match evidence")
    retained, dropped = [], 0
    family_counts = Counter()
    for record in records:
        if record["source_family"] == SING and record["target_label"] in approved_sing_labels:
            dropped += 1
            continue
        retained.append(record)
        family_counts[record["source_family"]] += 1
    if dropped != expected_dropped:
        raise ValueError(f"dropped sing records {dropped} != approved rule total {expected_dropped}")
    # Unique staging sibling of output_dir: same filesystem, so the final
    # rename/exchange is atomic and never a copy (R6).
    staging = make_staging_dir(output_dir, prefix=".staging-merged-")
    try:
        merged_path = staging / "merged-canonical.jsonl"
        with merged_path.open("w", encoding="utf-8", newline="\n") as fh:
            for record in retained:
                fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        alias_path = staging / "alias.json"
        alias_path.write_text(json.dumps(layer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest = {
            "schema_version": "1.0.0", "snapshot_kind": "geosite-merged-internal",
            "policy_version": POLICY_VERSION,
            "base_snapshot_build_id": base_snapshot_build_id,
            "canonical_input_sha256": canonical_sha,
            "canonical_record_count": len(records),
            "evidence_sha256": evidence["evidence_sha256"],
            "registry_sha256": hashlib.sha256(json.dumps(
                registry, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest(),
            "approved_mapping_count": len(approved),
            "dropped_sing_record_count": dropped,
            "merged_record_count": len(retained),
            "merged_record_counts_by_family": dict(sorted(family_counts.items())),
            "source_snapshots": evidence["source_snapshots"],
            "data_files": [
                {"path": "merged-canonical.jsonl", "role": "geosite-merged-canonical",
                 "record_count": len(retained), "size_bytes": merged_path.stat().st_size,
                 "sha256": sha256_file(merged_path)},
                {"path": "alias.json", "role": "geosite-mapping-alias",
                 "record_count": layer["alias_count"], "size_bytes": alias_path.stat().st_size,
                 "sha256": sha256_file(alias_path)}],
            "license_status": "review", "public_export": False,
            "public_export_allowed": False}
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        fsync_tree(staging)
        # Atomic swap with any previous output; on failure the previous
        # version remains in place (never rmtree-then-rename, R6).
        publish_dir(staging, output_dir)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return manifest

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--canonical", type=Path, required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--registry", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--base-snapshot-build-id", default=None)
    a = p.parse_args()
    try:
        evidence = json.loads(a.evidence.read_text(encoding="utf-8"))
        registry = json.loads(a.registry.read_text(encoding="utf-8"))
        manifest = build(a.canonical, evidence, registry, a.output_dir, a.base_snapshot_build_id)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"approved": manifest["approved_mapping_count"],
                      "dropped": manifest["dropped_sing_record_count"],
                      "merged": manifest["merged_record_count"],
                      "public_export": False}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
