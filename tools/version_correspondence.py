#!/usr/bin/env python3
"""Unified build_id / version-correspondence contract (version-correspondence/1).

Closes the two correspondence gaps recorded by the cross-repo audit
(docs/CROSS_REPO_RECONCILIATION_AUDIT.md):

1. the merged internal snapshot manifest had no build_id of its own and no
   repository commits -- it now carries a derived ``build_id`` plus a
   ``version_correspondence`` block;
2. Rules ``product-manifest.json`` did not embed the Rules repository
   commit -- the contract below defines the block every Rules product
   manifest must embed from now on, and the Database audit validates it
   (legacy products without the block are reported as a recorded gap,
   never silently treated as bound).

One block shape for every artifact kind (base snapshot, merged snapshot,
Rules client product)::

    "version_correspondence": {
      "contract_version": "version-correspondence/1",
      "artifact_kind": "base-snapshot" | "merged-snapshot" | "rules-product",
      "build_id": "YYYYMMDD-<16 hex>",
      "snapshot_manifest_sha256": "<sha256 of the base snapshot manifest>",
      "source_repository":   {"repository": ..., "commit_sha": ...} | null,
      "database_repository": {"repository": ..., "commit_sha": ...} | null,
      "rules_repository":    {"repository": ..., "commit_sha": ...} | null,
      "renderer_version": "<renderer/client version string>" | null
    }

Semantics (honest, no self-reference): ``source_repository`` /
``database_repository`` are the provenance commits bound in the base
internal-production snapshot manifest; an artifact cannot embed the merge
commit of the PR that introduces its own builder code, so the builder is
identified by ``contract_version`` + the derived ``build_id`` instead.
``rules_repository`` is the Rules repository commit checked out when the
product was rendered (known before rendering, so embedding it is exact)
and ``renderer_version`` is the pinned client/renderer version string the
product was rendered for. Both are required for ``rules-product`` and
must be null for snapshot artifacts (no renderer involved).

``build_id`` derivation is deterministic and content-bound: the date
prefix is inherited from the base snapshot build_id and the 16-hex suffix
is the first 16 hex chars of SHA256 over the canonical JSON of
{contract_version, artifact_kind, binding}, where ``binding`` carries the
input hashes/counts the artifact was derived from. Rebuilding from the
same inputs yields the same build_id; any input drift changes it.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

CONTRACT_VERSION = "version-correspondence/1"
BUILD_ID_RE = re.compile(r"^[0-9]{8}-[0-9a-f]{16}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ARTIFACT_KINDS = ("base-snapshot", "merged-snapshot", "rules-product")
REPOSITORY_FIELDS = ("source_repository", "database_repository",
                     "rules_repository")


def canon(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def derive_build_id(artifact_kind: str, base_build_id: str | None,
                    binding: dict) -> str:
    """Deterministic content-bound build_id in the unified format."""
    if artifact_kind not in ARTIFACT_KINDS:
        raise ValueError(f"unknown artifact_kind: {artifact_kind!r}")
    date = "00000000"
    if isinstance(base_build_id, str) and re.match(r"^[0-9]{8}-",
                                                   base_build_id):
        date = base_build_id[:8]
    digest = hashlib.sha256(canon({
        "contract_version": CONTRACT_VERSION,
        "artifact_kind": artifact_kind,
        "base_build_id": base_build_id,
        "binding": binding,
    }).encode("utf-8")).hexdigest()
    return f"{date}-{digest[:16]}"


def merged_build_id(base_build_id: str | None, canonical_input_sha256: str,
                    evidence_sha256: str, registry_sha256: str,
                    approved_mapping_count: int,
                    dropped_sing_record_count: int,
                    merged_record_count: int) -> str:
    return derive_build_id("merged-snapshot", base_build_id, {
        "canonical_input_sha256": canonical_input_sha256,
        "evidence_sha256": evidence_sha256,
        "registry_sha256": registry_sha256,
        "approved_mapping_count": approved_mapping_count,
        "dropped_sing_record_count": dropped_sing_record_count,
        "merged_record_count": merged_record_count,
    })


def make_block(artifact_kind: str, build_id: str,
               snapshot_manifest_sha256: str | None,
               source_repository: dict | None = None,
               database_repository: dict | None = None,
               rules_repository: dict | None = None,
               renderer_version: str | None = None) -> dict:
    return {
        "contract_version": CONTRACT_VERSION,
        "artifact_kind": artifact_kind,
        "build_id": build_id,
        "snapshot_manifest_sha256": snapshot_manifest_sha256,
        "source_repository": source_repository,
        "database_repository": database_repository,
        "rules_repository": rules_repository,
        "renderer_version": renderer_version,
    }


def _repository_errors(field: str, value: Any, required: bool) -> list[str]:
    if value is None:
        return [f"{field}:missing"] if required else []
    if not isinstance(value, dict) \
            or set(value) != {"repository", "commit_sha"} \
            or not isinstance(value.get("repository"), str) \
            or "/" not in value.get("repository", "") \
            or not COMMIT_RE.match(str(value.get("commit_sha", ""))):
        return [f"{field}:malformed"]
    return []


def validate_block(block: Any, *, artifact_kind: str | None = None,
                   build_id: str | None = None,
                   snapshot_manifest_sha256: str | None = None,
                   source_repository: dict | None = None,
                   database_repository: dict | None = None,
                   rules_repository: dict | None = None) -> list[str]:
    """Validate a version_correspondence block; returns error strings.

    Structural rules always apply. Any expected value passed by the caller
    (the audit, which knows the base snapshot) must match exactly.
    ``rules-product`` requires rules_repository + renderer_version;
    snapshot artifacts must carry both as null.
    """
    if not isinstance(block, dict):
        return ["version_correspondence:missing_or_not_object"]
    errors: list[str] = []
    if block.get("contract_version") != CONTRACT_VERSION:
        errors.append("contract_version:mismatch")
    kind = block.get("artifact_kind")
    if kind not in ARTIFACT_KINDS:
        errors.append("artifact_kind:unknown")
    if artifact_kind is not None and kind != artifact_kind:
        errors.append("artifact_kind:mismatch")
    if not BUILD_ID_RE.match(str(block.get("build_id", ""))):
        errors.append("build_id:malformed")
    if build_id is not None and block.get("build_id") != build_id:
        errors.append("build_id:mismatch")
    snap_sha = block.get("snapshot_manifest_sha256")
    if snap_sha is not None and not SHA256_RE.match(str(snap_sha)):
        errors.append("snapshot_manifest_sha256:malformed")
    if snapshot_manifest_sha256 is not None \
            and snap_sha != snapshot_manifest_sha256:
        errors.append("snapshot_manifest_sha256:mismatch")
    is_rules = kind == "rules-product"
    errors += _repository_errors("source_repository",
                                 block.get("source_repository"),
                                 required=False)
    errors += _repository_errors("database_repository",
                                 block.get("database_repository"),
                                 required=False)
    errors += _repository_errors("rules_repository",
                                 block.get("rules_repository"),
                                 required=is_rules)
    renderer = block.get("renderer_version")
    if is_rules:
        if not isinstance(renderer, str) or not renderer.strip():
            errors.append("renderer_version:missing")
    elif renderer is not None or block.get("rules_repository") is not None:
        errors.append("renderer_fields:must_be_null_for_snapshot")
    for field, expected in (("source_repository", source_repository),
                            ("database_repository", database_repository),
                            ("rules_repository", rules_repository)):
        if expected is not None and block.get(field) != expected:
            errors.append(f"{field}:mismatch")
    return errors
