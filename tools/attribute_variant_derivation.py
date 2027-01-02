#!/usr/bin/env python3
"""Attribute-variant derivation summary from v2fly canonical (sing A+C).

User decision A+C (2027-01-02): sing-geosite data is NOT released
(license_status=review, public_export_allowed=false, unchanged);
instead the attribute-variant categories are derived purely from
v2fly (MIT) canonical ``rule_attributes``:

    label@a   == {rules of label whose attributes contain a}
    label@a+b == {rules of label whose attribute set is exactly {a,b}}
                 (legacy exact-set variant, retained in Rules)

This tool reads ONLY a v2fly canonical JSONL (never sing data) and
emits a public summary: counts and SHA256 hashes, no rule detail.
It proves, on the input itself:

  * every single-attribute variant is a subset of its base label;
  * the union of exact-set variants equals the union of
    single-attribute variants (no rule gains or loses variant
    membership; derivation only re-partitions by attribute);
  * each exact-set variant is a subset of every single-attribute
    variant it names.

Rules consumes the same derivation in its IR layer
(tools/internal_snapshot.collect_ir) and re-proves it in the dist
canonical gate; this Database summary is the cross-repo count/hash
anchor for a given v2fly pin.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys


def _sha256_lines(lines) -> str:
    digest = hashlib.sha256()
    for line in sorted(lines):
        digest.update(line.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def derive(canonical_path: pathlib.Path,
           upstream_commit: str | None = None) -> dict:
    base: dict[str, set] = collections.defaultdict(set)
    exact: dict[str, set] = collections.defaultdict(set)
    single: dict[str, set] = collections.defaultdict(set)
    records = 0
    canonical_sha = hashlib.sha256()
    with canonical_path.open("rb") as fh:
        for raw in fh:
            if not raw.strip():
                continue
            canonical_sha.update(raw)
            record = json.loads(raw)
            if record.get("dataset_kind") not in (None, "geosite"):
                raise ValueError("input must be geosite canonical only")
            label = record["target_label"]
            value = (record["matcher_type"], record["matcher_value"])
            attrs = tuple(sorted(set(record.get("rule_attributes")
                                     or [])))
            records += 1
            base[label].add(value)
            if attrs:
                exact[f"{label}@" + "+".join(attrs)].add(value)
                for attr in attrs:
                    single[f"{label}@{attr}"].add(value)

    # Proofs (fail closed on any violation).
    for name, values in single.items():
        label = name.split("@", 1)[0]
        if not values <= base[label]:
            raise ValueError(f"derived variant {name} not subset of base")
    exact_union = set().union(*exact.values()) if exact else set()
    single_union = set().union(*single.values()) if single else set()
    # Union equality is per (label, matcher, value): rebuild with label.
    def labelled(variants):
        out = set()
        for name, values in variants.items():
            label = name.split("@", 1)[0]
            out.update((label, m, v) for m, v in values)
        return out
    if labelled(exact) != labelled(single):
        raise ValueError("exact/single variant union mismatch")
    for name, values in exact.items():
        label, attr_text = name.split("@", 1)
        for attr in attr_text.split("+"):
            if not values <= single[f"{label}@{attr}"]:
                raise ValueError(
                    f"exact variant {name} not subset of {label}@{attr}")

    new_single = sorted(set(single) - set(exact))
    grown = sorted(
        name for name in single
        if name in exact and single[name] != exact[name])
    by_attribute = collections.Counter(
        name.split("@", 1)[1] for name in single)
    new_by_attribute = collections.Counter(
        name.split("@", 1)[1] for name in new_single)
    return {
        "schema_version": "1.0.0",
        "derivation": "attribute-variant-derivation/1",
        "decision": "sing A+C (2027-01-02): sing data not released "
                    "(review-isolated); variants derived from v2fly "
                    "MIT canonical rule_attributes only",
        "source": "geosite.v2fly.domain-list-community",
        "upstream_commit": upstream_commit,
        "license": "MIT",
        "canonical_record_count": records,
        "canonical_sha256": canonical_sha.hexdigest(),
        "base_label_count": len(base),
        "exact_set_variant_count": len(exact),
        "single_attribute_variant_count": len(single),
        "variant_category_count_before": len(exact),
        "variant_category_count_after": len(set(exact) | set(single)),
        "new_single_attribute_variant_count": len(new_single),
        "new_single_attribute_variant_rule_count": sum(
            len(single[name]) for name in new_single),
        "grown_single_attribute_variant_count": len(grown),
        "grown_single_attribute_added_value_count": sum(
            len(single[name] - exact[name]) for name in grown),
        "single_attribute_variant_rule_count": sum(
            len(v) for v in single.values()),
        "exact_set_variant_rule_count": sum(
            len(v) for v in exact.values()),
        "single_attribute_variants_by_attribute": dict(
            sorted(by_attribute.items())),
        "new_variants_by_attribute": dict(
            sorted(new_by_attribute.items())),
        "derived_variant_names_sha256": _sha256_lines(single),
        "new_variant_names_sha256": _sha256_lines(new_single),
        "variant_values_sha256": _sha256_lines(
            f"{name}\t{m}\t{v}"
            for name, values in single.items() for m, v in values),
        "proofs": [
            "single-attribute variant subset of base label",
            "exact-set union == single-attribute union (labelled)",
            "exact-set variant subset of each named single variant",
        ],
        "summary_only": True,
        "sing_data_read": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", required=True, type=pathlib.Path,
                        help="v2fly canonical JSONL")
    parser.add_argument("--upstream-commit",
                        help="v2fly upstream commit pin")
    parser.add_argument("--out", type=pathlib.Path,
                        help="write summary JSON here (default stdout)")
    args = parser.parse_args(argv)
    summary = derive(args.canonical, args.upstream_commit)
    text = json.dumps(summary, ensure_ascii=False, indent=2,
                      sort_keys=True) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
