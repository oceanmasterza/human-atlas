#!/usr/bin/env python3
"""Stage 2 — research/extract structured claims via swappable local OpenAI-compatible LLM."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from pipelines.hybrid.common import (
    DATA_EXTRACTED,
    extract_json_object,
    load_dotenv,
    read_input_text,
    read_prompt,
    utc_now,
)
from pipelines.hybrid.llm import resolve_endpoint

USER_TEMPLATE = """Extract claims from the following scientific text.

Return JSON with this shape:
{{
  "schema_version": "1.0.0",
  "stage": "research",
  "source_file": "{source_file}",
  "extracted_at": "{extracted_at}",
  "extractor": {{"mode": "local_llm", "role": "research", "model": "{model}", "base_url": "{base_url}", "provider": "{provider}"}},
  "study": {{
    "title": "...",
    "pmid": null,
    "doi": null,
    "year": null,
    "study_type_guess": "guideline|rct|meta_analysis|systematic_review|observational|mechanistic|other",
    "sample_size": null,
    "population": null,
    "abstract_or_excerpt": "<short excerpt>"
  }},
  "claims": [
    {{
      "claim_text": "...",
      "metric": null,
      "value": null,
      "comparator": null,
      "population": null,
      "suggested_subject": null,
      "suggested_object": null,
      "suggested_relation": "supports|may_support|associated_with|insufficient_evidence_for|modulates",
      "suggested_evidence_grade": null,
      "needs_external_verification": true,
      "verification_query": "search query to verify this claim"
    }}
  ],
  "notes": ""
}}

TEXT:
\"\"\"
{text}
\"\"\"
"""


def mock_extraction(source_file: str, text: str, model: str) -> dict:
    """Deterministic fixture-quality extraction for pipeline testing without GPUs."""
    lower = text.lower()
    claims = []
    if "triglyceride" in lower or "omega-3" in lower or "epa" in lower:
        claims.append(
            {
                "claim_text": "Prescription omega-3 fatty acids at about 4 g/day reduce triglycerides in hypertriglyceridemia.",
                "metric": "triglycerides",
                "value": "reduced",
                "comparator": "vs baseline / control in cited trials",
                "population": "Adults with hypertriglyceridemia",
                "suggested_subject": "supp_omega3",
                "suggested_object": "lipid_metabolism",
                "suggested_relation": "supports",
                "suggested_evidence_grade": "guideline",
                "needs_external_verification": True,
                "verification_query": "AHA omega-3 4 g/day hypertriglyceridemia science advisory 2019 PMID 31422671",
            }
        )
    if not claims:
        claims.append(
            {
                "claim_text": "Source text did not yield a clear numeric efficacy claim; needs human review.",
                "metric": None,
                "value": None,
                "comparator": None,
                "population": None,
                "suggested_subject": None,
                "suggested_object": None,
                "suggested_relation": "insufficient_evidence_for",
                "suggested_evidence_grade": "insufficient",
                "needs_external_verification": True,
                "verification_query": source_file,
            }
        )
    title_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), source_file)
    return {
        "schema_version": "1.0.0",
        "stage": "research",
        "source_file": source_file,
        "extracted_at": utc_now(),
        "extractor": {
            "mode": "mock",
            "role": "research",
            "model": model,
            "base_url": None,
            "provider": "mock",
        },
        "study": {
            "title": title_line[:240],
            "pmid": "31422671" if "31422671" in text or "aha" in lower else None,
            "doi": None,
            "year": 2019 if "2019" in text else None,
            "study_type_guess": "guideline" if "advisory" in lower or "guideline" in lower else "other",
            "sample_size": None,
            "population": "Adults with hypertriglyceridemia" if "triglyceride" in lower else None,
            "abstract_or_excerpt": text[:1200],
        },
        "claims": claims,
        "notes": "Mock research extraction. Swap LOCAL research model via models.yaml or --model.",
    }


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Stage 2: research/extract claims (swappable local model)"
    )
    parser.add_argument("--input", required=True, help="PDF or text file")
    parser.add_argument("--out", help="Output JSON path")
    parser.add_argument("--model", help="Override research model for this run only")
    parser.add_argument("--mock", action="store_true", help="Do not call local LLM")
    parser.add_argument("--max-chars", type=int, default=24000, help="Truncate input text")
    args = parser.parse_args()

    path = Path(args.input)
    if not path.exists():
        raise SystemExit(f"Input not found: {path}")

    text = read_input_text(path)
    if len(text) > args.max_chars:
        text = text[: args.max_chars] + "\n\n[TRUNCATED]"

    endpoint = resolve_endpoint("research", model_override=args.model)
    DATA_EXTRACTED.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else DATA_EXTRACTED / f"{path.stem}_extraction.json"

    if args.mock or os.getenv("HYBRID_FORCE_MOCK", "").lower() in {"1", "true", "yes"}:
        result = mock_extraction(str(path), text, endpoint.model)
    else:
        system = read_prompt("extract_system.txt")
        user = USER_TEMPLATE.format(
            source_file=str(path),
            extracted_at=utc_now(),
            model=endpoint.model,
            base_url=endpoint.base_url,
            provider=endpoint.provider,
            text=text,
        )
        raw = endpoint.chat(system, user)
        result = extract_json_object(raw)
        result.setdefault("schema_version", "1.0.0")
        result["stage"] = "research"
        result["source_file"] = str(path)
        result["extracted_at"] = utc_now()
        result["extractor"] = {
            "mode": "local_llm",
            "role": "research",
            "model": endpoint.model,
            "base_url": endpoint.base_url,
            "provider": endpoint.provider,
        }

    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    latest = DATA_EXTRACTED / "latest.json"
    latest.write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Wrote {out}")
    print(
        f"Research model={result.get('extractor', {}).get('model')} "
        f"claims={len(result.get('claims', []))}"
    )


if __name__ == "__main__":
    main()
