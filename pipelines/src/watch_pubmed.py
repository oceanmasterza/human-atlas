#!/usr/bin/env python3
"""Fetch PubMed candidates for configured watchlists into pipelines/queue/."""

from __future__ import annotations

import argparse
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
WATCHLISTS = ROOT / "pipelines" / "watchlists.yaml"
QUEUE_DIR = ROOT / "pipelines" / "queue"

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def load_watches(entity: str | None):
    data = yaml.safe_load(WATCHLISTS.read_text(encoding="utf-8"))
    watches = data["watches"]
    if entity:
        watches = [w for w in watches if w["entity_id"] == entity]
        if not watches:
            raise SystemExit(f"No watchlist for entity_id={entity}")
    return watches


def classify_study_type(title: str, publication_types: list[str]) -> str:
    blob = " ".join(publication_types + [title]).lower()
    if "meta-analysis" in blob:
        return "meta_analysis"
    if "systematic review" in blob or "systematic[sb]" in blob:
        return "systematic_review"
    if "guideline" in blob or "practice guideline" in blob:
        return "guideline"
    if "randomized" in blob or "randomised" in blob or "clinical trial" in blob:
        return "rct"
    if "cohort" in blob or "observational" in blob:
        return "observational"
    return "other"


def esearch(query: str, retmax: int) -> list[str]:
    r = requests.get(
        ESEARCH,
        params={"db": "pubmed", "term": query, "retmax": retmax, "retmode": "json"},
        timeout=60,
    )
    r.raise_for_status()
    return r.json().get("esearchresult", {}).get("idlist", [])


def efetch(pmids: list[str]) -> list[dict]:
    if not pmids:
        return []
    r = requests.get(
        EFETCH,
        params={"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"},
        timeout=120,
    )
    r.raise_for_status()
    root = ET.fromstring(r.text)
    articles = []
    for article in root.findall(".//PubmedArticle"):
        medline = article.find("MedlineCitation")
        pmid_el = medline.findtext("PMID") if medline is not None else None
        art = medline.find("Article") if medline is not None else None
        title = art.findtext("ArticleTitle") if art is not None else ""
        abstract_texts = []
        if art is not None:
            abstract = art.find("Abstract")
            if abstract is not None:
                for node in abstract.findall("AbstractText"):
                    abstract_texts.append("".join(node.itertext()))
        year = None
        if art is not None:
            y = art.findtext(".//JournalIssue/PubDate/Year")
            if y and y.isdigit():
                year = int(y)
        pub_types = []
        if art is not None:
            for pt in art.findall(".//PublicationType"):
                if pt.text:
                    pub_types.append(pt.text)
        doi = None
        for id_node in article.findall(".//ArticleId"):
            if id_node.get("IdType") == "doi" and id_node.text:
                doi = id_node.text
        articles.append(
            {
                "pmid": pmid_el,
                "doi": doi,
                "title": title or "",
                "year": year,
                "abstract": " ".join(abstract_texts)[:2000],
                "publication_types": pub_types,
                "study_type_guess": classify_study_type(title or "", pub_types),
            }
        )
    return articles


def main() -> None:
    parser = argparse.ArgumentParser(description="PubMed watch → review queue")
    parser.add_argument("--entity", help="Limit to one entity_id")
    parser.add_argument("--limit", type=int, default=5, help="Max results per watch")
    parser.add_argument("--sleep", type=float, default=0.35, help="Delay between NCBI calls")
    args = parser.parse_args()

    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    watches = load_watches(args.entity)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for watch in watches:
        print(f"Watching {watch['entity_id']} ...")
        try:
            pmids = esearch(watch["pubmed_query"], args.limit)
            time.sleep(args.sleep)
            articles = efetch(pmids)
        except requests.RequestException as exc:
            print(f"  WARN: network error for {watch['entity_id']}: {exc}")
            continue

        payload = {
            "status": "candidate",
            "pipeline": "pubmed",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "entity_id": watch["entity_id"],
            "watch_label": watch.get("label"),
            "query": watch["pubmed_query"],
            "candidates": articles,
            "editorial_note": "Do not auto-publish. Promote via knowledge PR after human review.",
        }
        safe = re.sub(r"[^a-z0-9_]+", "_", watch["entity_id"])
        out = QUEUE_DIR / f"pubmed_{safe}_{stamp}.json"
        out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  wrote {out.name} ({len(articles)} candidates)")
        time.sleep(args.sleep)


if __name__ == "__main__":
    main()
