"""SQLite knowledge store for Human Atlas."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "human_atlas.db"
PACKAGE_PATH = ROOT / "knowledge" / "package.json"
MEALS_PATH = ROOT / "knowledge" / "meals.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS entities (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  name TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  aliases_json TEXT NOT NULL DEFAULT '[]',
  tags_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sources (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  authors TEXT,
  year INTEGER,
  source_type TEXT,
  pmid TEXT,
  doi TEXT,
  url TEXT,
  notes TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
  id TEXT PRIMARY KEY,
  statement TEXT NOT NULL,
  subject_id TEXT,
  object_id TEXT,
  relation TEXT,
  evidence_grade TEXT,
  status TEXT NOT NULL DEFAULT 'emerging',
  population TEXT,
  context TEXT,
  dose TEXT,
  timing TEXT,
  cofactors TEXT,
  contraindications TEXT,
  interactions TEXT,
  last_reviewed_at TEXT,
  reviewed_by TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(subject_id) REFERENCES entities(id),
  FOREIGN KEY(object_id) REFERENCES entities(id)
);

CREATE TABLE IF NOT EXISTS claim_sources (
  claim_id TEXT NOT NULL,
  source_id TEXT NOT NULL,
  PRIMARY KEY (claim_id, source_id),
  FOREIGN KEY(claim_id) REFERENCES claims(id) ON DELETE CASCADE,
  FOREIGN KEY(source_id) REFERENCES sources(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS meals (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  goal_ids_json TEXT NOT NULL DEFAULT '[]',
  supports_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meal_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  meal_id TEXT NOT NULL,
  food_id TEXT,
  label TEXT,
  notes TEXT,
  FOREIGN KEY(meal_id) REFERENCES meals(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS literature_updates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fetched_at TEXT NOT NULL,
  entity_id TEXT,
  pipeline TEXT NOT NULL,
  title TEXT,
  pmid TEXT,
  doi TEXT,
  year INTEGER,
  study_type_guess TEXT,
  abstract TEXT,
  url TEXT,
  raw_json TEXT,
  UNIQUE(pipeline, pmid, doi, title)
);

CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type);
CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name);
CREATE INDEX IF NOT EXISTS idx_claims_status ON claims(status);
CREATE INDEX IF NOT EXISTS idx_lit_fetched ON literature_updates(fetched_at);
CREATE INDEX IF NOT EXISTS idx_lit_entity ON literature_updates(entity_id);
"""


def init_db() -> None:
    with db() as conn:
        conn.executescript(SCHEMA)


def row_to_entity(row: sqlite3.Row) -> dict[str, Any]:
    e = {
        "id": row["id"],
        "type": row["type"],
        "name": row["name"],
        "summary": row["summary"],
    }
    aliases = json.loads(row["aliases_json"] or "[]")
    tags = json.loads(row["tags_json"] or "[]")
    if aliases:
        e["aliases"] = aliases
    if tags:
        e["tags"] = tags
    return e


def seed_from_package(force: bool = False) -> dict[str, int]:
    init_db()
    package = json.loads(PACKAGE_PATH.read_text(encoding="utf-8"))
    now = utc_now()
    counts = {"entities": 0, "sources": 0, "claims": 0, "meals": 0}

    with db() as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM entities").fetchone()["c"]
        if existing and not force:
            return {
                "entities": existing,
                "sources": conn.execute("SELECT COUNT(*) AS c FROM sources").fetchone()["c"],
                "claims": conn.execute("SELECT COUNT(*) AS c FROM claims").fetchone()["c"],
                "meals": conn.execute("SELECT COUNT(*) AS c FROM meals").fetchone()["c"],
                "skipped": 1,
            }

        if force:
            for table in (
                "meal_items",
                "meals",
                "claim_sources",
                "claims",
                "sources",
                "entities",
                "literature_updates",
            ):
                conn.execute(f"DELETE FROM {table}")

        for bucket in package["entities"].values():
            for ent in bucket:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO entities
                    (id, type, name, summary, aliases_json, tags_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ent["id"],
                        ent["type"],
                        ent["name"],
                        ent.get("summary") or "",
                        json.dumps(ent.get("aliases") or []),
                        json.dumps(ent.get("tags") or []),
                        now,
                        now,
                    ),
                )
                counts["entities"] += 1

        for src in package["sources"]:
            conn.execute(
                """
                INSERT OR REPLACE INTO sources
                (id, title, authors, year, source_type, pmid, doi, url, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    src["id"],
                    src["title"],
                    src.get("authors"),
                    src.get("year"),
                    src.get("source_type"),
                    src.get("pmid"),
                    src.get("doi"),
                    src.get("url"),
                    src.get("notes"),
                    now,
                ),
            )
            counts["sources"] += 1

        for claim in package["claims"]:
            conn.execute(
                """
                INSERT OR REPLACE INTO claims
                (id, statement, subject_id, object_id, relation, evidence_grade, status,
                 population, context, dose, timing, cofactors, contraindications, interactions,
                 last_reviewed_at, reviewed_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    claim["id"],
                    claim["statement"],
                    claim.get("subject_id"),
                    claim.get("object_id"),
                    claim.get("relation"),
                    claim.get("evidence_grade"),
                    claim.get("status") or "emerging",
                    claim.get("population"),
                    claim.get("context"),
                    claim.get("dose"),
                    claim.get("timing"),
                    claim.get("cofactors"),
                    claim.get("contraindications"),
                    claim.get("interactions"),
                    claim.get("last_reviewed_at"),
                    claim.get("reviewed_by"),
                    now,
                ),
            )
            conn.execute("DELETE FROM claim_sources WHERE claim_id = ?", (claim["id"],))
            for sid in claim.get("source_ids") or []:
                conn.execute(
                    "INSERT OR IGNORE INTO claim_sources (claim_id, source_id) VALUES (?, ?)",
                    (claim["id"], sid),
                )
            counts["claims"] += 1

        meals = []
        if MEALS_PATH.exists():
            meals = json.loads(MEALS_PATH.read_text(encoding="utf-8")).get("meals") or []
        for meal in meals:
            conn.execute(
                """
                INSERT OR REPLACE INTO meals
                (id, name, summary, goal_ids_json, supports_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    meal["id"],
                    meal["name"],
                    meal.get("summary") or "",
                    json.dumps(meal.get("goal_ids") or []),
                    json.dumps(meal.get("supports") or []),
                    now,
                    now,
                ),
            )
            conn.execute("DELETE FROM meal_items WHERE meal_id = ?", (meal["id"],))
            for item in meal.get("items") or []:
                conn.execute(
                    """
                    INSERT INTO meal_items (meal_id, food_id, label, notes)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        meal["id"],
                        item.get("food_id"),
                        item.get("label"),
                        item.get("notes"),
                    ),
                )
            counts["meals"] += 1

        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('package_version', ?)",
            (package.get("package_version"),),
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('seeded_at', ?)",
            (now,),
        )

    return counts


def search(q: str, type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
    ql = f"%{q.lower()}%"
    sql = """
      SELECT * FROM entities
      WHERE (lower(name) LIKE ? OR lower(summary) LIKE ? OR lower(aliases_json) LIKE ? OR lower(tags_json) LIKE ?)
    """
    params: list[Any] = [ql, ql, ql, ql]
    if type:
        sql += " AND type = ?"
        params.append(type)
    sql += " ORDER BY name LIMIT ?"
    params.append(limit)
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_entity(r) for r in rows]


def upsert_entity(data: dict[str, Any]) -> dict[str, Any]:
    now = utc_now()
    with db() as conn:
        conn.execute(
            """
            INSERT INTO entities (id, type, name, summary, aliases_json, tags_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              type=excluded.type,
              name=excluded.name,
              summary=excluded.summary,
              aliases_json=excluded.aliases_json,
              tags_json=excluded.tags_json,
              updated_at=excluded.updated_at
            """,
            (
                data["id"],
                data["type"],
                data["name"],
                data.get("summary") or "",
                json.dumps(data.get("aliases") or []),
                json.dumps(data.get("tags") or []),
                now,
                now,
            ),
        )
    return data


def upsert_meal(data: dict[str, Any]) -> dict[str, Any]:
    now = utc_now()
    with db() as conn:
        conn.execute(
            """
            INSERT INTO meals (id, name, summary, goal_ids_json, supports_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
              name=excluded.name,
              summary=excluded.summary,
              goal_ids_json=excluded.goal_ids_json,
              supports_json=excluded.supports_json,
              updated_at=excluded.updated_at
            """,
            (
                data["id"],
                data["name"],
                data.get("summary") or "",
                json.dumps(data.get("goal_ids") or []),
                json.dumps(data.get("supports") or []),
                now,
                now,
            ),
        )
        conn.execute("DELETE FROM meal_items WHERE meal_id = ?", (data["id"],))
        for item in data.get("items") or []:
            conn.execute(
                "INSERT INTO meal_items (meal_id, food_id, label, notes) VALUES (?, ?, ?, ?)",
                (data["id"], item.get("food_id"), item.get("label"), item.get("notes")),
            )
    return get_meal(data["id"])


def get_meal(meal_id: str) -> dict[str, Any] | None:
    with db() as conn:
        row = conn.execute("SELECT * FROM meals WHERE id = ?", (meal_id,)).fetchone()
        if not row:
            return None
        items = conn.execute(
            "SELECT food_id, label, notes FROM meal_items WHERE meal_id = ?", (meal_id,)
        ).fetchall()
    return {
        "id": row["id"],
        "name": row["name"],
        "summary": row["summary"],
        "goal_ids": json.loads(row["goal_ids_json"] or "[]"),
        "supports": json.loads(row["supports_json"] or "[]"),
        "items": [dict(i) for i in items],
    }


def list_meals() -> list[dict[str, Any]]:
    with db() as conn:
        rows = conn.execute("SELECT id FROM meals ORDER BY name").fetchall()
    return [m for mid in rows if (m := get_meal(mid["id"]))]


def insert_literature(rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    n = 0
    with db() as conn:
        for r in rows:
            before = conn.total_changes
            conn.execute(
                """
                INSERT OR IGNORE INTO literature_updates
                (fetched_at, entity_id, pipeline, title, pmid, doi, year,
                 study_type_guess, abstract, url, raw_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r.get("fetched_at") or utc_now(),
                    r.get("entity_id"),
                    r["pipeline"],
                    r.get("title"),
                    r.get("pmid"),
                    r.get("doi"),
                    r.get("year"),
                    r.get("study_type_guess"),
                    r.get("abstract"),
                    r.get("url"),
                    json.dumps(r.get("raw") or r),
                ),
            )
            if conn.total_changes > before:
                n += 1
    return n


def recent_literature(limit: int = 50, entity_id: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM literature_updates"
    params: list[Any] = []
    if entity_id:
        sql += " WHERE entity_id = ?"
        params.append(entity_id)
    sql += " ORDER BY fetched_at DESC, id DESC LIMIT ?"
    params.append(limit)
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "id": r["id"],
                "fetched_at": r["fetched_at"],
                "entity_id": r["entity_id"],
                "pipeline": r["pipeline"],
                "title": r["title"],
                "pmid": r["pmid"],
                "doi": r["doi"],
                "year": r["year"],
                "study_type_guess": r["study_type_guess"],
                "abstract": r["abstract"],
                "url": r["url"]
                or (f"https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/" if r["pmid"] else None),
            }
        )
    return out


def stats() -> dict[str, Any]:
    with db() as conn:
        def c(table: str) -> int:
            return conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]

        by_type = {
            r["type"]: r["c"]
            for r in conn.execute(
                "SELECT type, COUNT(*) AS c FROM entities GROUP BY type"
            ).fetchall()
        }
        version = conn.execute(
            "SELECT value FROM meta WHERE key = 'package_version'"
        ).fetchone()
        return {
            "entities": c("entities"),
            "sources": c("sources"),
            "claims": c("claims"),
            "meals": c("meals"),
            "literature_updates": c("literature_updates"),
            "entities_by_type": by_type,
            "package_version": version["value"] if version else None,
            "db_path": str(DB_PATH),
        }
