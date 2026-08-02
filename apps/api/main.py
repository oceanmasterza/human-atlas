"""
Human Atlas read API — serves the knowledge package as a stable client interface.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_PATH = ROOT / "knowledge" / "package.json"
VERSION_PATH = ROOT / "knowledge" / "VERSION"
DISCLAIMER_PATH = ROOT / "MEDICAL_DISCLAIMER.md"

app = FastAPI(
    title="Human Atlas Knowledge API",
    description=(
        "Read-only API over the Human Atlas knowledge engine. "
        "Educational only — not medical advice. See /disclaimer."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def load_package() -> dict[str, Any]:
    with PACKAGE_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def all_entities(package: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for bucket in package["entities"].values():
        for ent in bucket:
            out[ent["id"]] = ent
    return out


@app.get("/health")
def health():
    version = VERSION_PATH.read_text(encoding="utf-8").strip()
    return {"status": "ok", "knowledge_version": version}


@app.get("/disclaimer", response_class=PlainTextResponse)
def disclaimer():
    return DISCLAIMER_PATH.read_text(encoding="utf-8")


@app.get("/v1/meta")
def meta():
    package = load_package()
    entities = package["entities"]
    return {
        "schema_version": package["schema_version"],
        "package_version": package["package_version"],
        "updated_at": package.get("updated_at"),
        "counts": {
            "biological_processes": len(entities["biological_processes"]),
            "compounds": len(entities["compounds"]),
            "foods": len(entities["foods"]),
            "supplements": len(entities["supplements"]),
            "lifestyle_interventions": len(entities["lifestyle_interventions"]),
            "goals": len(entities["goals"]),
            "conditions": len(entities["conditions"]),
            "claims": len(package["claims"]),
            "sources": len(package["sources"]),
        },
        "disclaimer": "Educational only. Not medical advice.",
    }


@app.get("/v1/entities")
def list_entities(
    type: str | None = Query(default=None, description="Filter by entity type"),
    q: str | None = Query(default=None, description="Case-insensitive name/summary search"),
):
    package = load_package()
    items = list(all_entities(package).values())
    if type:
        items = [e for e in items if e["type"] == type]
    if q:
        ql = q.lower()
        items = [
            e
            for e in items
            if ql in e["name"].lower()
            or ql in e["summary"].lower()
            or any(ql in a.lower() for a in e.get("aliases", []))
        ]
    return {"count": len(items), "items": items}


@app.get("/v1/entities/{entity_id}")
def get_entity(entity_id: str):
    package = load_package()
    ent = all_entities(package).get(entity_id)
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found")
    related_claims = [
        c
        for c in package["claims"]
        if c["subject_id"] == entity_id or c["object_id"] == entity_id
    ]
    return {"entity": ent, "claims": related_claims}


@app.get("/v1/claims")
def list_claims(
    status: str | None = None,
    evidence_grade: str | None = None,
    subject_id: str | None = None,
    object_id: str | None = None,
    supports: str | None = Query(
        default=None,
        description="Entity id: return claims that support/may_support this object",
    ),
):
    package = load_package()
    items = package["claims"]
    if status:
        items = [c for c in items if c["status"] == status]
    if evidence_grade:
        items = [c for c in items if c["evidence_grade"] == evidence_grade]
    if subject_id:
        items = [c for c in items if c["subject_id"] == subject_id]
    if object_id:
        items = [c for c in items if c["object_id"] == object_id]
    if supports:
        items = [
            c
            for c in items
            if c["object_id"] == supports and c["relation"] in {"supports", "may_support"}
        ]
    return {"count": len(items), "items": items}


@app.get("/v1/claims/{claim_id}")
def get_claim(claim_id: str):
    package = load_package()
    for claim in package["claims"]:
        if claim["id"] == claim_id:
            sources = [s for s in package["sources"] if s["id"] in claim["source_ids"]]
            return {"claim": claim, "sources": sources}
    raise HTTPException(status_code=404, detail="Claim not found")


@app.get("/v1/sources")
def list_sources():
    package = load_package()
    return {"count": len(package["sources"]), "items": package["sources"]}


@app.get("/v1/sources/{source_id}")
def get_source(source_id: str):
    package = load_package()
    for source in package["sources"]:
        if source["id"] == source_id:
            citing = [c for c in package["claims"] if source_id in c["source_ids"]]
            return {"source": source, "claims": citing}
    raise HTTPException(status_code=404, detail="Source not found")


@app.get("/v1/graph/{entity_id}")
def graph_neighbors(entity_id: str):
    """Traverse claims connected to an entity (one hop)."""
    package = load_package()
    entities = all_entities(package)
    if entity_id not in entities:
        raise HTTPException(status_code=404, detail="Entity not found")
    edges = []
    neighbor_ids: set[str] = set()
    for claim in package["claims"]:
        if claim["subject_id"] == entity_id:
            edges.append(claim)
            neighbor_ids.add(claim["object_id"])
        elif claim["object_id"] == entity_id:
            edges.append(claim)
            neighbor_ids.add(claim["subject_id"])
    return {
        "entity": entities[entity_id],
        "neighbors": [entities[i] for i in sorted(neighbor_ids) if i in entities],
        "claims": edges,
    }


@app.get("/v1/export")
def export_package():
    """Full knowledge dump for open-source consumers."""
    return load_package()
