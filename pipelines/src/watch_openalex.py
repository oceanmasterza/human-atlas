#!/usr/bin/env python3
"""Fetch OpenAlex candidates for configured watchlists into pipelines/queue/."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
WATCHLISTS = ROOT / "pipelines" / "watchlists.yaml"
QUEUE_DIR = ROOT / "pipelines" / "queue"
OPENALEX = "https://api.openalex.org/works"


def load_watches(entity: str | None):
    data = yaml.safe_load(WATCHLISTS.read_text(encoding="utf-8"))
    watches = data["watches"]
    if entity:
        watches = [w for w in watches if w["entity_id"] == entity]
        if not watches:
            raise SystemExit(f"No watchlist for entity_id={entity}")
    return watches


def classify_study_type(title: str, concepts: list[str]) -> str:
    blob = " ".join([title] + concepts).lower()
    if "meta-analysis" in blob:
        return "meta_analysis"
    if "systematic review" in blob:
        return "systematic_review"
    if "guideline" in blob:
        return "guideline"
    if "randomized" in blob or "randomised" in blob or "clinical trial" in blob:
        return "rct"
    return "other"


def search_openalex(query: str, per_page: int) -> list[dict]:
    r = requests.get(
        OPENALEX,
        params={
            "search": query,
            "per_page": per_page,
            "sort": "publication_date:desc",
            "mailto": "humanatlas-pipelines@example.org",
        },
        timeout=60,
    )
    r.raise_for_status()
    results = []
    for work in r.json().get("results", []):
        title = work.get("display_name") or ""
        concepts = [c.get("display_name", "") for c in work.get("concepts", [])[:8]]
        ids = work.get("ids") or {}
        pmid = None
        pmid_url = ids.get("pmid")
        if pmid_url:
            pmid = str(pmid_url).rstrip("/").split("/")[-1]
        doi = None
        if ids.get("doi"):
            doi = str(ids["doi"]).replace("https://doi.org/", "")
        abstract = work.get("abstract")
        # OpenAlex sometimes returns inverted abstract index; skip complex rebuild in stub
        if isinstance(abstract, dict):
            abstract = None
        results.append(
            {
                "openalex_id": work.get("id"),
                "pmid": pmid,
                "doi": doi,
                "title": title,
                "year": work.get("publication_year"),
                "abstract": (abstract or "")[:2000],
                "concepts": concepts,
                "study_type_guess": classify_study_type(title, concepts),
                "cited_by_count": work.get("cited_by_count"),
            }
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenAlex watch → review queue")
    parser.add_argument("--entity", help="Limit to one entity_id")
    parser.add_argument("--limit", type=int, default=5, help="Max results per watch")
    args = parser.parse_args()

    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    watches = load_watches(args.entity)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for watch in watches:
        print(f"Watching {watch['entity_id']} via OpenAlex ...")
        query = watch.get("openalex_search") or watch.get("label")
        try:
            articles = search_openalex(query, args.limit)
        except requests.RequestException as exc:
            print(f"  WARN: network error for {watch['entity_id']}: {exc}")
            continue

        payload = {
            "status": "candidate",
            "pipeline": "openalex",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "entity_id": watch["entity_id"],
            "watch_label": watch.get("label"),
            "query": query,
            "candidates": articles,
            "editorial_note": "Do not auto-publish. Promote via knowledge PR after human review.",
        }
        safe = re.sub(r"[^a-z0-9_]+", "_", watch["entity_id"])
        out = QUEUE_DIR / f"openalex_{safe}_{stamp}.json"
        out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  wrote {out.name} ({len(articles)} candidates)")


if __name__ == "__main__":
    main()
