#!/usr/bin/env python3
"""
Automatically search PubMed + OpenAlex for recent medical/health literature updates.

Writes:
  - pipelines/queue/*.json (candidates)
  - data/human_atlas.db literature_updates table

Does NOT auto-publish into knowledge claims.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from db import init_db, insert_literature, utc_now  # noqa: E402

WATCHLISTS = ROOT / "pipelines" / "watchlists.yaml"
QUEUE = ROOT / "pipelines" / "queue"
ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
OPENALEX = "https://api.openalex.org/works"


def classify_study_type(title: str, publication_types: list[str]) -> str:
    blob = " ".join(publication_types + [title]).lower()
    if "meta-analysis" in blob:
        return "meta_analysis"
    if "systematic" in blob:
        return "systematic_review"
    if "guideline" in blob:
        return "guideline"
    if "randomized" in blob or "randomised" in blob or "clinical trial" in blob:
        return "rct"
    if "cohort" in blob or "observational" in blob:
        return "observational"
    return "other"


def pubmed_recent(query: str, days: int, retmax: int) -> list[dict]:
    mindate = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y/%m/%d")
    maxdate = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    r = requests.get(
        ESEARCH,
        params={
            "db": "pubmed",
            "term": query,
            "retmax": retmax,
            "retmode": "json",
            "datetype": "pdat",
            "mindate": mindate,
            "maxdate": maxdate,
            "sort": "most+recent",
        },
        timeout=60,
    )
    r.raise_for_status()
    pmids = r.json().get("esearchresult", {}).get("idlist", [])
    if not pmids:
        return []
    time.sleep(0.34)
    fr = requests.get(
        EFETCH,
        params={"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"},
        timeout=120,
    )
    fr.raise_for_status()
    root = ET.fromstring(fr.text)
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
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid_el}/" if pmid_el else None,
            }
        )
    return articles


def openalex_recent(query: str, days: int, retmax: int) -> list[dict]:
    from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    r = requests.get(
        OPENALEX,
        params={
            "search": query,
            "per_page": retmax,
            "sort": "publication_date:desc",
            "filter": f"from_publication_date:{from_date}",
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
        if ids.get("pmid"):
            pmid = str(ids["pmid"]).rstrip("/").split("/")[-1]
        doi = None
        if ids.get("doi"):
            doi = str(ids["doi"]).replace("https://doi.org/", "")
        results.append(
            {
                "openalex_id": work.get("id"),
                "pmid": pmid,
                "doi": doi,
                "title": title,
                "year": work.get("publication_year"),
                "abstract": "",
                "concepts": concepts,
                "study_type_guess": classify_study_type(title, concepts),
                "url": ids.get("doi") or work.get("id"),
                "cited_by_count": work.get("cited_by_count"),
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-search recent health literature")
    parser.add_argument("--days", type=int, default=30, help="Look back N days")
    parser.add_argument("--limit", type=int, default=5, help="Max hits per watch per source")
    parser.add_argument("--entity", help="Limit to one watch entity_id")
    parser.add_argument("--pubmed-only", action="store_true")
    parser.add_argument("--openalex-only", action="store_true")
    parser.add_argument("--sleep", type=float, default=0.35)
    args = parser.parse_args()

    init_db()
    QUEUE.mkdir(parents=True, exist_ok=True)
    watches = yaml.safe_load(WATCHLISTS.read_text(encoding="utf-8"))["watches"]
    if args.entity:
        watches = [w for w in watches if w["entity_id"] == args.entity]
        if not watches:
            print(f"No watch for {args.entity}")
            return 1

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    total_articles = 0
    lit_rows: list[dict] = []

    for watch in watches:
        eid = watch["entity_id"]
        print(f"== {eid} ==")

        if not args.openalex_only:
            try:
                articles = pubmed_recent(watch["pubmed_query"], args.days, args.limit)
                payload = {
                    "status": "candidate",
                    "pipeline": "pubmed_auto",
                    "fetched_at": utc_now(),
                    "entity_id": eid,
                    "watch_label": watch.get("label"),
                    "query": watch["pubmed_query"],
                    "days": args.days,
                    "candidates": articles,
                    "editorial_note": "Auto literature search. Not published knowledge.",
                }
                safe = re.sub(r"[^a-z0-9_]+", "_", eid)
                out = QUEUE / f"pubmed_auto_{safe}_{stamp}.json"
                out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"  PubMed: {len(articles)} -> {out.name}")
                total_articles += len(articles)
                for a in articles:
                    lit_rows.append(
                        {
                            "fetched_at": utc_now(),
                            "entity_id": eid,
                            "pipeline": "pubmed_auto",
                            **a,
                            "raw": a,
                        }
                    )
            except requests.RequestException as exc:
                print(f"  PubMed WARN: {exc}")
            time.sleep(args.sleep)

        if not args.pubmed_only:
            try:
                articles = openalex_recent(
                    watch.get("openalex_search") or watch.get("label"),
                    args.days,
                    args.limit,
                )
                payload = {
                    "status": "candidate",
                    "pipeline": "openalex_auto",
                    "fetched_at": utc_now(),
                    "entity_id": eid,
                    "watch_label": watch.get("label"),
                    "query": watch.get("openalex_search"),
                    "days": args.days,
                    "candidates": articles,
                    "editorial_note": "Auto literature search. Not published knowledge.",
                }
                safe = re.sub(r"[^a-z0-9_]+", "_", eid)
                out = QUEUE / f"openalex_auto_{safe}_{stamp}.json"
                out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"  OpenAlex: {len(articles)} -> {out.name}")
                total_articles += len(articles)
                for a in articles:
                    lit_rows.append(
                        {
                            "fetched_at": utc_now(),
                            "entity_id": eid,
                            "pipeline": "openalex_auto",
                            **a,
                            "raw": a,
                        }
                    )
            except requests.RequestException as exc:
                print(f"  OpenAlex WARN: {exc}")
            time.sleep(args.sleep)

    inserted = insert_literature(lit_rows)
    print(f"Done. articles_seen={total_articles} db_inserted={inserted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
