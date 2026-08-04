#!/usr/bin/env python3
"""Stage 1 — local model ranks/discovers literature worth researching."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from pipelines.hybrid.common import (
    DATA_EXTRACTED,
    QUEUE,
    extract_json_object,
    load_dotenv,
    read_prompt,
    utc_now,
)
from pipelines.hybrid.llm import resolve_endpoint

DATA_DISCOVERED = Path(__file__).resolve().parents[2] / "data" / "discovered"


def load_watch_candidates(limit: int) -> list[dict]:
    """Collect recent PubMed/OpenAlex queue files as discovery input."""
    items: list[dict] = []
    if not QUEUE.exists():
        return items
    files = sorted(QUEUE.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in files:
        if path.name.startswith("hybrid_"):
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        pipeline = payload.get("pipeline")
        entity_id = payload.get("entity_id")
        for c in payload.get("candidates") or []:
            items.append(
                {
                    "from_file": path.name,
                    "pipeline": pipeline,
                    "entity_id": entity_id,
                    "title": c.get("title"),
                    "pmid": c.get("pmid"),
                    "doi": c.get("doi"),
                    "year": c.get("year"),
                    "study_type_guess": c.get("study_type_guess"),
                    "abstract": (c.get("abstract") or "")[:800],
                }
            )
            if len(items) >= limit:
                return items
    return items


def mock_discover(hits: list[dict], model: str) -> dict:
    selected = []
    for h in hits[:10]:
        title = (h.get("title") or "").lower()
        st = (h.get("study_type_guess") or "").lower()
        priority = 3
        if "meta" in st or "systematic" in st or "guideline" in st:
            priority = 5
        elif "rct" in st or "random" in title:
            priority = 4
        selected.append(
            {
                **h,
                "priority": priority,
                "reason": "Mock discover ranking by study_type_guess/title heuristics",
                "research_recommended": priority >= 3,
            }
        )
    selected.sort(key=lambda x: x["priority"], reverse=True)
    return {
        "schema_version": "1.0.0",
        "stage": "discover",
        "discovered_at": utc_now(),
        "worker": {"mode": "mock", "role": "discover", "model": model},
        "input_count": len(hits),
        "items": selected,
        "notes": "Mock discovery. Replace with local LLM ranking when Ollama is up.",
    }


def llm_discover(hits: list[dict], endpoint) -> dict:
    system = read_prompt("discover_system.txt")
    user = (
        "Rank these literature hits for deep research. Return JSON:\n"
        "{\n"
        '  "schema_version": "1.0.0",\n'
        '  "stage": "discover",\n'
        '  "items": [\n'
        "    {\n"
        '      "title": "...", "pmid": null, "doi": null, "year": null,\n'
        '      "entity_id": null, "priority": 1, "reason": "...",\n'
        '      "research_recommended": true\n'
        "    }\n"
        "  ],\n"
        '  "notes": ""\n'
        "}\n\n"
        f"HITS:\n{json.dumps(hits, ensure_ascii=False, indent=2)}"
    )
    raw = endpoint.chat(system, user)
    result = extract_json_object(raw)
    result["schema_version"] = "1.0.0"
    result["stage"] = "discover"
    result["discovered_at"] = utc_now()
    result["worker"] = {
        "mode": "local_llm",
        "role": "discover",
        "model": endpoint.model,
        "base_url": endpoint.base_url,
        "provider": endpoint.provider,
    }
    result["input_count"] = len(hits)
    return result


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Stage 1: discover / rank new literature")
    parser.add_argument("--limit", type=int, default=25, help="Max watch hits to consider")
    parser.add_argument("--input-json", help="Optional JSON list of hits (skip queue scan)")
    parser.add_argument("--out", help="Output discovery JSON")
    parser.add_argument("--model", help="Override discover model for this run")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    if args.input_json:
        hits = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
        if isinstance(hits, dict) and "items" in hits:
            hits = hits["items"]
    else:
        hits = load_watch_candidates(args.limit)

    endpoint = resolve_endpoint("discover", model_override=args.model)
    DATA_DISCOVERED.mkdir(parents=True, exist_ok=True)

    if args.mock or os.getenv("HYBRID_FORCE_MOCK", "").lower() in {"1", "true", "yes"}:
        if not hits:
            hits = [
                {
                    "title": "Omega-3 Fatty Acids for Hypertriglyceridemia (AHA Science Advisory)",
                    "pmid": "31422671",
                    "doi": None,
                    "year": 2019,
                    "study_type_guess": "guideline",
                    "entity_id": "epa_dha",
                    "abstract": "Prescription omega-3 at 4 g/day for triglycerides.",
                }
            ]
        result = mock_discover(hits, endpoint.model)
    else:
        if not hits:
            raise SystemExit(
                "No watch candidates found. Run PubMed/OpenAlex watch first, or pass --input-json / --mock."
            )
        result = llm_discover(hits, endpoint)

    out = Path(args.out) if args.out else DATA_DISCOVERED / "latest_discovery.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (DATA_DISCOVERED / "latest.json").write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
    rec = sum(1 for i in result.get("items", []) if i.get("research_recommended"))
    print(f"Wrote {out}")
    print(f"Discover model={result.get('worker', {}).get('model')} recommended={rec}/{len(result.get('items', []))}")


if __name__ == "__main__":
    main()
