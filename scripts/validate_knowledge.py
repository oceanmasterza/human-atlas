#!/usr/bin/env python3
"""Validate knowledge/package.json against schema/knowledge.schema.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import jsonschema
    from jsonschema import Draft202012Validator
except ImportError:
    print("Install dependencies: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schema" / "knowledge.schema.json"
PACKAGE_PATH = ROOT / "knowledge" / "package.json"
VERSION_PATH = ROOT / "knowledge" / "VERSION"


def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    schema = load_json(SCHEMA_PATH)
    package = load_json(PACKAGE_PATH)
    version = VERSION_PATH.read_text(encoding="utf-8").strip()

    if package.get("package_version") != version:
        print(
            f"ERROR: package_version {package.get('package_version')!r} "
            f"does not match knowledge/VERSION {version!r}",
            file=sys.stderr,
        )
        return 1

    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(package), key=lambda e: list(e.path))
    if errors:
        for err in errors:
            path = ".".join(str(p) for p in err.path) or "<root>"
            print(f"SCHEMA: {path}: {err.message}", file=sys.stderr)
        print(f"{len(errors)} schema error(s)", file=sys.stderr)
        return 1

    # Referential integrity
    entity_ids: set[str] = set()
    for bucket in package["entities"].values():
        for ent in bucket:
            if ent["id"] in entity_ids:
                print(f"ERROR: duplicate entity id {ent['id']}", file=sys.stderr)
                return 1
            entity_ids.add(ent["id"])

    source_ids = {s["id"] for s in package["sources"]}
    if len(source_ids) != len(package["sources"]):
        print("ERROR: duplicate source ids", file=sys.stderr)
        return 1

    claim_ids: set[str] = set()
    for claim in package["claims"]:
        if claim["id"] in claim_ids:
            print(f"ERROR: duplicate claim id {claim['id']}", file=sys.stderr)
            return 1
        claim_ids.add(claim["id"])
        if claim["subject_id"] not in entity_ids:
            print(f"ERROR: {claim['id']} subject_id missing: {claim['subject_id']}", file=sys.stderr)
            return 1
        if claim["object_id"] not in entity_ids:
            print(f"ERROR: {claim['id']} object_id missing: {claim['object_id']}", file=sys.stderr)
            return 1
        for sid in claim["source_ids"]:
            if sid not in source_ids:
                print(f"ERROR: {claim['id']} unknown source_id: {sid}", file=sys.stderr)
                return 1
        if claim["status"] == "withdrawn" and not claim.get("withdrawal_reason"):
            print(f"ERROR: withdrawn claim {claim['id']} needs withdrawal_reason", file=sys.stderr)
            return 1
        if claim["evidence_grade"] == "mechanistic" and claim["status"] == "accepted":
            print(
                f"ERROR: {claim['id']} cannot be accepted on mechanistic grade alone",
                file=sys.stderr,
            )
            return 1
        if claim["evidence_grade"] == "insufficient" and claim["status"] == "accepted":
            print(
                f"ERROR: {claim['id']} cannot be accepted with insufficient grade",
                file=sys.stderr,
            )
            return 1

    n_proc = len(package["entities"]["biological_processes"])
    n_int = (
        len(package["entities"]["compounds"])
        + len(package["entities"]["foods"])
        + len(package["entities"]["supplements"])
        + len(package["entities"]["lifestyle_interventions"])
    )
    print(
        f"OK: knowledge@{version} — {n_proc} processes, {n_int} interventions, "
        f"{len(package['claims'])} claims, {len(package['sources'])} sources"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
