#!/usr/bin/env python3
"""Verify extracted claims with Gemini (google-genai) + optional google search grounding."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from pipelines.hybrid.common import (
    DATA_EXTRACTED,
    extract_json_object,
    load_dotenv,
    read_prompt,
    utc_now,
)


def mock_verify(extraction: dict) -> dict:
    results = []
    for claim in extraction.get("claims", []):
        if not claim.get("needs_external_verification", True):
            continue
        results.append(
            {
                "claim_text": claim.get("claim_text"),
                "verdict": "inconclusive",
                "confidence": 0.0,
                "rationale": "Mock verifier — set GEMINI_API_KEY and omit --mock for live search grounding.",
                "matched_sources": [],
            }
        )
    return {
        "schema_version": "1.0.0",
        "verified_at": utc_now(),
        "verifier": {"mode": "mock", "model": "mock-gemini"},
        "results": results,
    }


def gemini_verify(extraction: dict, model: str) -> dict:
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise SystemExit(
            "google-genai not installed. pip install -r pipelines/hybrid/requirements.txt"
        ) from exc

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise SystemExit("Set GEMINI_API_KEY or GOOGLE_API_KEY in environment or .env")

    client = genai.Client(api_key=api_key)
    system = read_prompt("verify_system.txt")
    user = (
        "Verify these extracted claims. Prefer matching PMID/DOI/registry records.\n\n"
        + json.dumps(extraction, ensure_ascii=False, indent=2)
    )

    # google_search tool when supported by the installed SDK / model
    config_kwargs: dict = {}
    try:
        config_kwargs["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    except Exception:
        config_kwargs = {}

    response = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.1,
            **config_kwargs,
        ),
    )
    text = getattr(response, "text", None) or str(response)
    payload = extract_json_object(text)
    payload["verified_at"] = utc_now()
    payload["verifier"] = {
        "mode": "google_gemini",
        "provider": "google",
        "model": model,
        "role": "google_check",
        "workspace_hint": (
            "Prefer Gemini API keys from Google AI Studio or Vertex AI under your "
            "Workspace/Cloud org so prompts are covered by enterprise data terms."
        ),
    }
    payload.setdefault("schema_version", "1.0.0")
    payload["stage"] = "google_check"
    return payload


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Gemini grounded claim verification")
    parser.add_argument(
        "--extracted",
        default=str(DATA_EXTRACTED / "latest.json"),
        help="Extraction JSON from extract_local",
    )
    parser.add_argument("--out", help="Verification JSON output path")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    path = Path(args.extracted)
    if not path.exists():
        raise SystemExit(f"Extraction file not found: {path}")
    extraction = json.loads(path.read_text(encoding="utf-8"))

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    if args.mock or os.getenv("HYBRID_FORCE_MOCK", "").lower() in {"1", "true", "yes"}:
        result = mock_verify(extraction)
    else:
        result = gemini_verify(extraction, model)

    out = Path(args.out) if args.out else path.with_name(path.stem + "_verified.json")
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    print(f"Results: {len(result.get('results', []))}")


if __name__ == "__main__":
    main()
