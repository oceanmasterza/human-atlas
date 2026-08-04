#!/usr/bin/env python3
"""
Turn a Google-verified hybrid queue candidate into a *draft* knowledge claim pack.

Writes data/drafts/*.json for human review — does NOT mutate knowledge/package.json.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pipelines.hybrid.common import ROOT, load_dotenv, utc_now

DRAFTS = ROOT / "data" / "drafts"


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s[:50] or "claim"


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Queue candidate → knowledge draft (human review)")
    parser.add_argument("--queue-file", required=True, help="pipelines/queue/hybrid_*.json")
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.5,
        help="Only draft claims with Google verdict supported/partially_supported and confidence>=this",
    )
    parser.add_argument("--include-partial", action="store_true", default=True)
    args = parser.parse_args()

    path = Path(args.queue_file)
    payload = json.loads(path.read_text(encoding="utf-8"))
    extraction = payload.get("extraction") or {}
    verification = payload.get("verification") or {}
    study = extraction.get("study") or {}
    verdicts = {
        r.get("claim_text"): r
        for r in verification.get("results") or []
        if r.get("claim_text")
    }

    allowed = {"supported"}
    if args.include_partial:
        allowed.add("partially_supported")

    draft_claims = []
    draft_sources = []
    pmid = study.get("pmid")
    doi = study.get("doi")
    src_id = None
    if pmid or doi:
        src_id = f"src_draft_{pmid or slug(doi or 'unknown')}"
        src = {
            "id": src_id,
            "title": study.get("title") or path.name,
            "year": study.get("year") or 2020,
            "source_type": study.get("study_type_guess") or "other",
        }
        if pmid:
            src["pmid"] = str(pmid)
        if doi:
            src["doi"] = doi
        draft_sources.append(src)

    for claim in extraction.get("claims") or []:
        text = claim.get("claim_text")
        v = verdicts.get(text) or {}
        verdict = v.get("verdict")
        conf = float(v.get("confidence") or 0)
        if verdict not in allowed or conf < args.min_confidence:
            # Still allow mock inconclusive through with emerging status for human triage
            if verdict not in allowed and verdict != "inconclusive":
                continue
        subject = claim.get("suggested_subject") or "unknown_subject"
        obj = claim.get("suggested_object") or "unknown_object"
        cid = f"claim_draft_{slug(subject)}_{slug(obj)}_{slug(text)[:20]}"
        status = "emerging"
        if verdict == "supported" and conf >= 0.8:
            status = "emerging"  # never auto-accepted
        entry = {
            "id": cid,
            "statement": text,
            "subject_id": subject,
            "object_id": obj,
            "relation": claim.get("suggested_relation") or "may_support",
            "evidence_grade": claim.get("suggested_evidence_grade") or "observational",
            "status": status,
            "population": claim.get("population"),
            "source_ids": [src_id] if src_id else [],
            "last_reviewed_at": utc_now()[:10],
            "reviewed_by": "ai-draft-pending-human",
            "google_verdict": verdict,
            "google_confidence": conf,
            "google_rationale": v.get("rationale"),
        }
        draft_claims.append({k: val for k, val in entry.items() if val is not None})

    DRAFTS.mkdir(parents=True, exist_ok=True)
    out = DRAFTS / f"{path.stem}_draft.json"
    doc = {
        "schema_version": "1.0.0",
        "stage": "atlas_draft",
        "created_at": utc_now(),
        "from_queue": str(path),
        "models": payload.get("models"),
        "disclaimer": "Draft only. Not part of published knowledge until human PR + editorial acceptance.",
        "sources": draft_sources,
        "claims": draft_claims,
    }
    out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({len(draft_claims)} draft claims)")
    print("Next: human edits draft, then merge into knowledge/package.json via PR.")


if __name__ == "__main__":
    main()
