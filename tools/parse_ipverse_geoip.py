#!/usr/bin/env python3
"""Parse ipverse GeoIP products while preserving product-specific semantics and file provenance."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

PRODUCTS = {
    "as-ip-blocks": ("geoip.ipverse.as-ip-blocks", "ipverse/as-ip-blocks", "asn-origin-prefix"),
    "country-ip-blocks": ("geoip.ipverse.country-ip-blocks", "ipverse/country-ip-blocks", "rir-delegated-country"),
    "geo-ip-blocks": ("geoip.ipverse.geo-ip-blocks", "ipverse/geo-ip-blocks", "network-registration-country"),
    "as-metadata": ("geoip.ipverse.as-metadata", "ipverse/as-metadata", "asn-registration-metadata"),
}

def record_id(source_id: str, commit: str, path: str, value: str) -> str:
    return hashlib.sha256(f"{source_id}\0{commit}\0{path}\0{value}".encode()).hexdigest()

def verify_file(path: Path, item: dict[str, Any]) -> bytes:
    data = path.read_bytes()
    if len(data) != item["size_bytes"]:
        raise ValueError(f"{path}: size mismatch expected={item['size_bytes']} actual={len(data)}")
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["sha256"]:
        raise ValueError(f"{path}: SHA256 mismatch")
    git_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if git_blob != item["git_blob_sha"]:
        raise ValueError(f"{path}: Git blob SHA mismatch")
    return data

def source_file_id(source_id: str, commit: str, source_path: str) -> str:
    return hashlib.sha256((source_id + chr(0) + commit + chr(0) + source_path).encode()).hexdigest()

def build_source_file_record(product: str, source_path: str, commit: str, item: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
    source_id, repository, _ = PRODUCTS[product]
    return {
        "schema_version": "1.0.0",
        "source_file_id": source_file_id(source_id, commit, source_path),
        "source_id": source_id,
        "product": product,
        "repository": repository,
        "commit_sha": commit,
        "source_path": source_path,
        "git_blob_sha": item["git_blob_sha"],
        "sha256": item["sha256"],
        "size_bytes": item["size_bytes"],
        "license": "CC0-1.0",
        "license_scope": summary["license_scope"],
        "captured_at": summary["captured_at"],
        "tree_sha": summary["tree_sha"],
        "license_file_sha256": summary["license_file_sha256"],
        "license_file_blob_sha": summary["license_file_blob_sha"],
        "readme_sha256": summary["readme_sha256"],
        "readme_blob_sha": summary["readme_blob_sha"],
    }

def parse_prefix_document(product: str, source_path: str, data: bytes, commit: str, item: dict[str, Any]) -> list[dict[str, Any]]:
    if product not in {"as-ip-blocks", "country-ip-blocks", "geo-ip-blocks"}:
        raise ValueError(f"unsupported prefix product: {product}")
    doc = json.loads(data)
    source_id, repository, semantics = PRODUCTS[product]
    asn = None
    if product == "as-ip-blocks":
        asn = doc.get("asn")
        if not isinstance(asn, int) or asn < 0:
            raise ValueError(f"{source_path}: invalid ASN")
        match = re.fullmatch(r"as/(\d+)/aggregated\.json", source_path)
        if not match or int(match.group(1)) != asn:
            raise ValueError(f"{source_path}: ASN does not match source path")
        metadata = doc.get("metadata") or {}
        country_name = metadata.get("country")
        country_code = metadata.get("countryCode")
        delegation_status = []
        export_mode = None
    else:
        country_name = doc.get("country")
        country_code = doc.get("countryCode")
        metadata = {}
        delegation_status = doc.get("delegationStatus", []) if product == "country-ip-blocks" else []
        export_mode = doc.get("exportMode")
        if not isinstance(country_code, str) or not re.fullmatch(r"[A-Z]{2}", country_code):
            raise ValueError(f"{source_path}: invalid countryCode")
        if product == "country-ip-blocks" and not isinstance(delegation_status, list):
            raise ValueError(f"{source_path}: delegationStatus must be an array")
    prefixes = doc.get("prefixes")
    if not isinstance(prefixes, dict):
        raise ValueError(f"{source_path}: missing prefixes object")
    result = []
    if product == "as-ip-blocks":
        result.append({
            "schema_version": "1.0.0",
            "record_id": record_id(source_id, commit, source_path, f"AS{asn}:metadata"),
            "dataset_kind": "asn-metadata",
            "semantics": "asn-origin-metadata",
            "prefix": None,
            "address_family": None,
            "asn": asn,
            "country_name": country_name,
            "country_code": country_code,
            "delegation_status": [],
            "export_mode": None,
            "metadata": metadata,
            "source_file_id": source_file_id(source_id, commit, source_path),
        })
    else:
        country_semantics = "rir-delegated-country-metadata" if product == "country-ip-blocks" else "network-registration-country-metadata"
        result.append({
            "schema_version": "1.0.0",
            "record_id": record_id(source_id, commit, source_path, f"{country_code}:metadata"),
            "dataset_kind": "country-metadata",
            "semantics": country_semantics,
            "prefix": None,
            "address_family": None,
            "asn": None,
            "country_name": country_name,
            "country_code": country_code,
            "delegation_status": delegation_status,
            "export_mode": export_mode,
            "metadata": metadata,
            "source_file_id": source_file_id(source_id, commit, source_path),
        })
    for family, version in (("ipv4", 4), ("ipv6", 6)):
        values = prefixes.get(family, [])
        if not isinstance(values, list):
            raise ValueError(f"{source_path}: {family} prefixes must be an array")
        for raw in values:
            network = ipaddress.ip_network(raw, strict=True)
            if network.version != version:
                raise ValueError(f"{source_path}: {raw} is in the wrong address family")
            result.append({
                "schema_version": "1.0.0",
                "record_id": record_id(source_id, commit, source_path, str(network)),
                "dataset_kind": "ip-prefix",
                "semantics": semantics,
                "prefix": str(network),
                "address_family": version,
                "asn": asn,
                "country_name": country_name,
                "country_code": country_code,
                "delegation_status": delegation_status,
                "export_mode": export_mode,
                "metadata": metadata,
                "source_file_id": source_file_id(source_id, commit, source_path),
            })
    return result

def parse_as_metadata_csv(source_path: str, data: bytes, commit: str, item: dict[str, Any]) -> list[dict[str, Any]]:
    source_id, repository, _ = PRODUCTS["as-metadata"]
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    required = {"asn", "handle", "description", "country-code"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError("as.csv missing required columns")
    result = []
    for line_number, row in enumerate(reader, 2):
        try:
            asn = int(row["asn"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{source_path}:{line_number}: invalid ASN") from exc
        country = row.get("country-code") or None
        if country is not None and not re.fullmatch(r"[A-Z]{2}", country):
            raise ValueError(f"{source_path}:{line_number}: invalid country-code")
        result.append({
            "schema_version": "1.0.0",
            "record_id": record_id(source_id, commit, source_path, str(asn)),
            "dataset_kind": "asn-metadata",
            "semantics": "asn-registration-metadata",
            "asn": asn,
            "country_name": None,
            "country_code": country,
            "delegation_status": [],
            "export_mode": None,
            "metadata": {"handle": row.get("handle") or None, "description": row.get("description") or None},
            "source_file_id": source_file_id(source_id, commit, source_path),
        })
    return result

def check_as_metadata_parity(csv_data: bytes, json_data: bytes) -> dict[str, int]:
    """Fail-closed parity gate between as.csv (normalized) and as.json (raw).

    Row count, ASN sequence (hence set and order), handle and description must
    match exactly. The only allowed difference is unknown-country encoding:
    CSV ``XX`` corresponds to JSON ``countryCode: null`` (2027-01-01 parity
    review: 126,882 rows each, 305 such items, zero other differences).
    """
    reader = csv.DictReader(io.StringIO(csv_data.decode("utf-8-sig"), newline=""))
    required = {"asn", "handle", "description", "country-code"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError("as.csv missing required columns for parity check")
    csv_rows = []
    for line_number, row in enumerate(reader, 2):
        try:
            asn = int(row["asn"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"as.csv:{line_number}: invalid ASN for parity check") from exc
        csv_rows.append((asn, row.get("handle") or None, row.get("description") or None, row.get("country-code") or None))
    try:
        doc = json.loads(json_data)
    except json.JSONDecodeError as exc:
        raise ValueError(f"as.json: invalid JSON for parity check: {exc}") from exc
    if not isinstance(doc, list):
        raise ValueError("as.json: top level must be an array for parity check")
    json_rows = []
    for index, entry in enumerate(doc):
        if not isinstance(entry, dict) or not isinstance(entry.get("asn"), int) or not isinstance(entry.get("metadata"), dict):
            raise ValueError(f"as.json[{index}]: missing asn/metadata for parity check")
        metadata = entry["metadata"]
        json_rows.append((entry["asn"], metadata.get("handle") or None, metadata.get("description") or None, metadata.get("countryCode")))
    if len(csv_rows) != len(json_rows):
        raise ValueError(f"as-metadata parity: row count mismatch csv={len(csv_rows)} json={len(json_rows)}")
    unknown_country = 0
    for (csv_asn, csv_handle, csv_desc, csv_country), (json_asn, json_handle, json_desc, json_country) in zip(csv_rows, json_rows):
        if csv_asn != json_asn:
            raise ValueError(f"as-metadata parity: ASN sequence mismatch csv={csv_asn} json={json_asn}")
        if csv_handle != json_handle or csv_desc != json_desc:
            raise ValueError(f"as-metadata parity: handle/description mismatch for AS{csv_asn}")
        if csv_country == "XX" and json_country is None:
            unknown_country += 1
        elif csv_country != json_country:
            raise ValueError(f"as-metadata parity: country mismatch for AS{csv_asn} csv={csv_country!r} json={json_country!r}")
    asns = [row[0] for row in csv_rows]
    if len(set(asns)) != len(asns):
        raise ValueError("as-metadata parity: duplicate ASN in as.csv/as.json")
    return {"row_count": len(csv_rows), "unknown_country_count": unknown_country}

def load_manifest(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                try:
                    yield json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{number}: invalid JSONL") from exc

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Checked-out Source repository root")
    parser.add_argument("--summary-dir", type=Path, required=True, help="Directory with four product summary JSON manifests")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--source-file-schema", type=Path, required=True)
    parser.add_argument("--pin", action="append", default=[], metavar="PRODUCT=COMMIT",
                        help="Pinned upstream commit per product; required when "
                             "old and new pin summaries coexist (storage policy)")
    args = parser.parse_args()
    from jsonschema import Draft202012Validator
    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    file_schema = json.loads(args.source_file_schema.read_text(encoding="utf-8"))
    file_validator = Draft202012Validator(file_schema)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    total_records = 0
    total_files = 0
    snapshots = []
    pins = {}
    for entry in args.pin:
        product, sep, commit = entry.partition("=")
        if not sep or product not in PRODUCTS or len(commit) != 40:
            raise ValueError(f"invalid --pin {entry!r}; expected PRODUCT=<40-char commit>")
        pins[product] = commit
    for product, (source_id, repository, semantics) in PRODUCTS.items():
        if product in pins:
            summary_path = args.summary_dir / product / f"{pins[product]}.json"
            if not summary_path.is_file():
                raise ValueError(f"{product}: pinned summary JSON missing: {summary_path}")
            summary_files = [summary_path]
        else:
            summary_files = sorted((args.summary_dir / product).glob("*.json"))
            if len(summary_files) != 1:
                raise ValueError(f"{product}: expected exactly one pinned summary JSON, found {len(summary_files)} (pass --pin when old/new summaries coexist)")
        summary = json.loads(summary_files[0].read_text(encoding="utf-8"))
        if product in pins and summary.get("commit_sha") != pins[product]:
            raise ValueError(f"{product}: summary commit {summary.get('commit_sha')} != pin {pins[product]}")
        if summary.get("license") != "CC0-1.0" or summary.get("public_distribution_allowed") is not True:
            raise ValueError(f"{product}: Source license/public policy is not approved")
        commit = summary["commit_sha"]
        manifest_path = args.source_root / summary["manifest_jsonl"]
        records_path = args.output_dir / f"{product}.records.jsonl"
        files_path = args.output_dir / f"{product}.source-files.jsonl"
        record_count = 0
        file_count = 0
        file_bytes = 0
        warning_file_count = 0
        unparsed_files = []
        as_csv_data = None
        as_json_data = None
        parity = None
        with records_path.open("w", encoding="utf-8", newline="\n") as records_output, files_path.open("w", encoding="utf-8", newline="\n") as files_output:
            for item in load_manifest(manifest_path):
                source_file = args.source_root / "sources" / "geoip" / "ipverse" / product / commit / item["path"]
                data = verify_file(source_file, item)
                file_record = build_source_file_record(product, item["path"], commit, item, summary)
                file_errors = list(file_validator.iter_errors(file_record))
                if file_errors:
                    raise ValueError(f"{product}/{item['path']}: source file schema validation failed: {file_errors[0].message}")
                files_output.write(json.dumps(file_record, ensure_ascii=False, sort_keys=True) + chr(10))
                file_count += 1
                file_bytes += item["size_bytes"]
                if product in {"as-ip-blocks", "country-ip-blocks", "geo-ip-blocks"}:
                    if item["path"].endswith(".json"):
                        if product == "as-ip-blocks":
                            metadata = (json.loads(data).get("metadata") or {})
                            if not metadata.get("handle") or not metadata.get("description"):
                                warning_file_count += 1
                        records = parse_prefix_document(product, item["path"], data, commit, item)
                    elif item["path"].endswith(".txt"):
                        # Plaintext IPv4/IPv6 exports duplicate the structured JSON; inventory and hash them, but normalize JSON only.
                        unparsed_files.append(item["path"])
                        continue
                    else:
                        raise ValueError(f"{product}: unsupported file format {item['path']}")
                elif item["path"] == "as.csv":
                    as_csv_data = data
                    records = parse_as_metadata_csv(item["path"], data, commit, item)
                elif item["path"] == "as.json":
                    # as.json is hash-verified, inventoried and parity-checked
                    # against as.csv below; only as.csv is normalized.
                    as_json_data = data
                    unparsed_files.append(item["path"])
                    continue
                else:
                    raise ValueError(f"{product}: unsupported file format {item['path']}")
                for record in records:
                    errors = list(validator.iter_errors(record))
                    if errors:
                        raise ValueError(f"{product}/{item['path']}: record schema validation failed: {errors[0].message}")
                    records_output.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + chr(10))
                    record_count += 1
        expected_files = summary["data_file_count"]
        expected_manifest_records = summary["manifest_record_count"]
        if file_count != expected_files or file_count != expected_manifest_records:
            raise ValueError(f"{product}: file inventory count mismatch expected={expected_files}/{expected_manifest_records} actual={file_count}")
        if file_bytes != summary["data_total_bytes"]:
            raise ValueError(f"{product}: total byte count mismatch expected={summary['data_total_bytes']} actual={file_bytes}")
        if warning_file_count != summary["metadata_warning_count"]:
            raise ValueError(f"{product}: metadata warning count mismatch expected={summary['metadata_warning_count']} actual={warning_file_count}")
        if product in {"as-ip-blocks", "country-ip-blocks", "geo-ip-blocks"} and record_count != summary["validation_record_count"]:
            raise ValueError(f"{product}: normalized prefix count mismatch expected={summary['validation_record_count']} actual={record_count}")
        if product == "as-metadata":
            expected_csv_rows = summary["validation_record_count"] // 2
            if summary["validation_record_count"] % 2 or record_count != expected_csv_rows:
                raise ValueError(f"as-metadata: CSV normalized row count mismatch expected={expected_csv_rows} actual={record_count}")
            if set(unparsed_files) != {"as.json"}:
                raise ValueError(f"as-metadata: expected only as.json to remain raw, got {unparsed_files}")
            if as_csv_data is None or as_json_data is None:
                raise ValueError("as-metadata: as.csv/as.json missing for parity check")
            parity = check_as_metadata_parity(as_csv_data, as_json_data)
            if parity["row_count"] != record_count:
                raise ValueError(f"as-metadata parity: row count {parity['row_count']} != normalized records {record_count}")
        snapshots.append({
            "source_id": source_id,
            "product": product,
            "repository": repository,
            "commit_sha": commit,
            "tree_sha": summary["tree_sha"],
            "captured_at": summary["captured_at"],
            "license": summary["license"],
            "license_scope": summary["license_scope"],
            "license_file_sha256": summary["license_file_sha256"],
            "license_file_blob_sha": summary["license_file_blob_sha"],
            "readme_sha256": summary["readme_sha256"],
            "readme_blob_sha": summary["readme_blob_sha"],
            "data_file_count": summary["data_file_count"],
            "data_total_bytes": summary["data_total_bytes"],
            "metadata_warning_count": summary["metadata_warning_count"],
            "source_files_inventory": files_path.name,
            "normalized_records": records_path.name,
            "source_files_verified": file_count,
            "source_file_bytes_verified": file_bytes,
            "metadata_warning_count_verified": warning_file_count,
            "normalized_record_count": record_count,
            "unparsed_files": unparsed_files,
            "raw_alternative_file_count": len(unparsed_files),
            "as_metadata_parity": parity,
        })
        total_files += file_count
        total_records += record_count
        print(f"{product}: {file_count} source files verified; {record_count} normalized records")
    (args.output_dir / "source-snapshots.json").write_text(
        json.dumps({"schema_version": "1.0.0", "sources": snapshots}, ensure_ascii=False, indent=2) + chr(10),
        encoding="utf-8",
    )
    print(f"IPVERSE GEOIP PARSE OK: {total_files} source files verified; {total_records} normalized records; as.json retained but not normalized")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
