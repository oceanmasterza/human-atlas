"""
Human Atlas API — SQLite-backed knowledge engine + auto-update + GUI.
Educational only. Not medical advice.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from db import (
    DB_PATH,
    get_meal,
    init_db,
    list_meals,
    recent_literature,
    row_to_entity,
    search as db_search,
    seed_from_package,
    stats,
    upsert_entity,
    upsert_meal,
    db,
)

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "apps" / "web"
DISCLAIMER_PATH = ROOT / "MEDICAL_DISCLAIMER.md"
VERSION_PATH = ROOT / "knowledge" / "VERSION"

app = FastAPI(
    title="Human Atlas Knowledge API",
    description="Searchable health knowledge engine with auto literature updates. Educational only.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class EntityIn(BaseModel):
    id: str = Field(..., pattern=r"^[a-z][a-z0-9_]*$")
    type: str
    name: str
    summary: str = ""
    aliases: list[str] = []
    tags: list[str] = []


class MealItemIn(BaseModel):
    food_id: str | None = None
    label: str | None = None
    notes: str | None = None


class MealIn(BaseModel):
    id: str = Field(..., pattern=r"^[a-z][a-z0-9_]*$")
    name: str
    summary: str = ""
    goal_ids: list[str] = []
    supports: list[str] = []
    items: list[MealItemIn] = []


@app.on_event("startup")
def startup() -> None:
    init_db()
    seed_from_package(force=False)


@app.get("/health")
def health():
    version = VERSION_PATH.read_text(encoding="utf-8").strip() if VERSION_PATH.exists() else "?"
    s = stats()
    return {
        "status": "ok",
        "knowledge_version": version,
        "db": str(DB_PATH),
        "counts": {
            "entities": s["entities"],
            "claims": s["claims"],
            "meals": s["meals"],
            "literature_updates": s["literature_updates"],
        },
    }


@app.get("/disclaimer", response_class=PlainTextResponse)
def disclaimer():
    return DISCLAIMER_PATH.read_text(encoding="utf-8")


@app.get("/v1/meta")
def meta():
    s = stats()
    return {
        "package_version": s.get("package_version"),
        "counts": s,
        "disclaimer": "Educational only. Not medical advice.",
    }


@app.post("/v1/admin/seed")
def admin_seed(force: bool = False):
    counts = seed_from_package(force=force)
    return {"ok": True, "counts": counts}


@app.post("/v1/admin/auto-update")
def admin_auto_update(
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(3, ge=1, le=20),
):
    """Trigger PubMed + OpenAlex recent literature search into DB + queue."""
    cmd = [
        sys.executable,
        str(ROOT / "pipelines" / "src" / "auto_update.py"),
        "--days",
        str(days),
        "--limit",
        str(limit),
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-2000:],
        "recent": recent_literature(limit=20),
    }


@app.get("/v1/search")
def search(q: str = Query(..., min_length=1), type: str | None = None, limit: int = 50):
    items = db_search(q, type=type, limit=limit)
    # also search meals by name/summary
    meals = []
    ql = q.lower()
    for m in list_meals():
        if ql in m["name"].lower() or ql in (m.get("summary") or "").lower():
            meals.append(m)
    claims = []
    with db() as conn:
        rows = conn.execute(
            """
            SELECT id, statement, subject_id, object_id, relation, evidence_grade, status
            FROM claims
            WHERE lower(statement) LIKE ?
            LIMIT ?
            """,
            (f"%{ql}%", limit),
        ).fetchall()
        claims = [dict(r) for r in rows]
    return {"q": q, "entities": items, "meals": meals[:limit], "claims": claims}


@app.get("/v1/entities")
def list_entities(type: str | None = None, q: str | None = None, limit: int = 200):
    if q:
        return {"count": None, "items": db_search(q, type=type, limit=limit)}
    sql = "SELECT * FROM entities"
    params: list[Any] = []
    if type:
        sql += " WHERE type = ?"
        params.append(type)
    sql += " ORDER BY name LIMIT ?"
    params.append(limit)
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    items = [row_to_entity(r) for r in rows]
    return {"count": len(items), "items": items}


@app.get("/v1/entities/{entity_id}")
def get_entity(entity_id: str):
    with db() as conn:
        row = conn.execute("SELECT * FROM entities WHERE id = ?", (entity_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Entity not found")
        claims = conn.execute(
            """
            SELECT * FROM claims
            WHERE subject_id = ? OR object_id = ?
            """,
            (entity_id, entity_id),
        ).fetchall()
    return {"entity": row_to_entity(row), "claims": [dict(c) for c in claims]}


@app.post("/v1/entities")
def create_entity(body: EntityIn):
    allowed = {
        "biological_process",
        "compound",
        "food",
        "supplement",
        "lifestyle_intervention",
        "goal",
        "condition",
    }
    if body.type not in allowed:
        raise HTTPException(400, f"type must be one of {sorted(allowed)}")
    return upsert_entity(body.model_dump())


@app.get("/v1/claims")
def list_claims(
    status: str | None = None,
    evidence_grade: str | None = None,
    subject_id: str | None = None,
    object_id: str | None = None,
    supports: str | None = None,
    limit: int = 200,
):
    sql = "SELECT * FROM claims WHERE 1=1"
    params: list[Any] = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if evidence_grade:
        sql += " AND evidence_grade = ?"
        params.append(evidence_grade)
    if subject_id:
        sql += " AND subject_id = ?"
        params.append(subject_id)
    if object_id:
        sql += " AND object_id = ?"
        params.append(object_id)
    if supports:
        sql += " AND object_id = ? AND relation IN ('supports', 'may_support')"
        params.append(supports)
    sql += " LIMIT ?"
    params.append(limit)
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return {"count": len(rows), "items": [dict(r) for r in rows]}


@app.get("/v1/claims/{claim_id}")
def get_claim(claim_id: str):
    with db() as conn:
        claim = conn.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if not claim:
            raise HTTPException(404, "Claim not found")
        sources = conn.execute(
            """
            SELECT s.* FROM sources s
            JOIN claim_sources cs ON cs.source_id = s.id
            WHERE cs.claim_id = ?
            """,
            (claim_id,),
        ).fetchall()
    return {"claim": dict(claim), "sources": [dict(s) for s in sources]}


@app.get("/v1/sources")
def list_sources(limit: int = 500):
    with db() as conn:
        rows = conn.execute("SELECT * FROM sources ORDER BY year DESC LIMIT ?", (limit,)).fetchall()
    return {"count": len(rows), "items": [dict(r) for r in rows]}


@app.get("/v1/graph/{entity_id}")
def graph_neighbors(entity_id: str):
    with db() as conn:
        ent = conn.execute("SELECT * FROM entities WHERE id = ?", (entity_id,)).fetchone()
        if not ent:
            raise HTTPException(404, "Entity not found")
        claims = conn.execute(
            "SELECT * FROM claims WHERE subject_id = ? OR object_id = ?",
            (entity_id, entity_id),
        ).fetchall()
        neighbor_ids = set()
        for c in claims:
            if c["subject_id"] == entity_id and c["object_id"]:
                neighbor_ids.add(c["object_id"])
            if c["object_id"] == entity_id and c["subject_id"]:
                neighbor_ids.add(c["subject_id"])
        neighbors = []
        for nid in sorted(neighbor_ids):
            nrow = conn.execute("SELECT * FROM entities WHERE id = ?", (nid,)).fetchone()
            if nrow:
                neighbors.append(row_to_entity(nrow))
    return {"entity": row_to_entity(ent), "neighbors": neighbors, "claims": [dict(c) for c in claims]}


@app.get("/v1/meals")
def meals_list():
    items = list_meals()
    return {"count": len(items), "items": items}


@app.get("/v1/meals/{meal_id}")
def meals_get(meal_id: str):
    m = get_meal(meal_id)
    if not m:
        raise HTTPException(404, "Meal not found")
    return m


@app.post("/v1/meals")
def meals_create(body: MealIn):
    return upsert_meal(body.model_dump())


@app.get("/v1/literature/recent")
def literature_recent(limit: int = 50, entity_id: str | None = None):
    return {"count": None, "items": recent_literature(limit=limit, entity_id=entity_id)}


@app.get("/v1/export")
def export_package():
    """Export DB entities/claims/sources as a package-shaped JSON."""
    with db() as conn:
        entities = [row_to_entity(r) for r in conn.execute("SELECT * FROM entities").fetchall()]
        claims = [dict(r) for r in conn.execute("SELECT * FROM claims").fetchall()]
        sources = [dict(r) for r in conn.execute("SELECT * FROM sources").fetchall()]
        for claim in claims:
            sids = conn.execute(
                "SELECT source_id FROM claim_sources WHERE claim_id = ?",
                (claim["id"],),
            ).fetchall()
            claim["source_ids"] = [s["source_id"] for s in sids]
    buckets: dict[str, list] = {
        "biological_processes": [],
        "compounds": [],
        "foods": [],
        "supplements": [],
        "lifestyle_interventions": [],
        "goals": [],
        "conditions": [],
    }
    type_map = {
        "biological_process": "biological_processes",
        "compound": "compounds",
        "food": "foods",
        "supplement": "supplements",
        "lifestyle_intervention": "lifestyle_interventions",
        "goal": "goals",
        "condition": "conditions",
    }
    for e in entities:
        bucket = type_map.get(e["type"])
        if bucket:
            buckets[bucket].append(e)
    return {
        "schema_version": "1.0.0",
        "package_version": stats().get("package_version"),
        "entities": buckets,
        "claims": claims,
        "sources": sources,
        "meals": list_meals(),
    }


# GUI
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def gui_index():
    index = WEB_DIR / "index.html"
    if not index.exists():
        raise HTTPException(404, "GUI not found")
    return FileResponse(index)
