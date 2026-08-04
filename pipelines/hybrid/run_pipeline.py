#!/usr/bin/env python3
"""
Full Human Atlas AI ingest pipeline:

  1) discover  — local model ranks new literature (swappable)
  2) research  — local model extracts structured claims (swappable)
  3) google_check — Gemini / Google Workspace API verifies
  4) atlas_queue — candidate JSON for human promotion into knowledge/

Local models never write knowledge/package.json directly.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from pipelines.hybrid.common import DATA_EXTRACTED, DATA_RAW, QUEUE, ROOT, load_dotenv, utc_now
from pipelines.hybrid.llm import describe_stack, resolve_endpoint

DATA_DISCOVERED = ROOT / "data" / "discovered"


def run_module(module: str, args: list[str]) -> None:
    cmd = [sys.executable, "-m", module, *args]
    print(">", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(ROOT))


def write_queue_candidate(
    discovery: dict | None,
    extraction: dict,
    verification: dict,
    source_path: str,
) -> Path:
    QUEUE.mkdir(parents=True, exist_ok=True)
    stamp = utc_now().replace(":", "").replace("-", "")[:15] + "Z"
    stem = Path(source_path).stem
    safe = re.sub(r"[^a-z0-9_]+", "_", stem.lower())[:60]
    out = QUEUE / f"hybrid_{safe}_{stamp}.json"
    payload = {
        "status": "candidate",
        "pipeline": "hybrid_ai",
        "stages": ["discover", "research", "google_check", "atlas_queue"],
        "fetched_at": utc_now(),
        "source_file": source_path,
        "models": {
            "discover": (discovery or {}).get("worker"),
            "research": extraction.get("extractor"),
            "google_check": verification.get("verifier"),
        },
        "editorial_note": (
            "AI pipeline candidate. Local discover+research, Google verification. "
            "Do not auto-publish; promote into knowledge/ only after human review."
        ),
        "discovery": discovery,
        "extraction": extraction,
        "verification": verification,
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def iter_inputs(input_dir: Path | None, input_file: Path | None) -> list[Path]:
    if input_file:
        return [input_file]
    assert input_dir is not None
    return sorted(
        p
        for p in input_dir.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".pdf", ".txt"}
        and not p.name.lower().startswith("readme")
    )


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Discover → research → Google check → Atlas queue")
    parser.add_argument("--input", help="Single PDF/text for research stage")
    parser.add_argument("--input-dir", help="Directory of PDFs/text (default data/raw_pdfs)")
    parser.add_argument("--discover-model", help="Swap discover model for this run")
    parser.add_argument("--research-model", help="Swap research/gruntwork model for this run")
    parser.add_argument("--skip-discover", action="store_true", help="Only research+verify inputs")
    parser.add_argument("--mock", action="store_true", help="Mock all AI stages")
    parser.add_argument(
        "--mock-verify",
        action="store_true",
        help="Real local models; mock Google checker",
    )
    parser.add_argument("--show-models", action="store_true", help="Print active models and exit")
    args = parser.parse_args()

    if args.show_models:
        print(describe_stack())
        return

    print("Active models:")
    print(describe_stack())
    print()

    discover_flags = []
    if args.discover_model:
        discover_flags += ["--model", args.discover_model]
    if args.mock:
        discover_flags += ["--mock"]

    research_flags = []
    if args.research_model:
        research_flags += ["--model", args.research_model]
    if args.mock:
        research_flags += ["--mock"]

    verify_flags = ["--mock"] if (args.mock or args.mock_verify) else []

    discovery = None
    if not args.skip_discover:
        DATA_DISCOVERED.mkdir(parents=True, exist_ok=True)
        disc_out = DATA_DISCOVERED / "latest_discovery.json"
        run_module(
            "pipelines.hybrid.discover",
            ["--out", str(disc_out), *discover_flags],
        )
        discovery = json.loads(disc_out.read_text(encoding="utf-8"))

    input_file = Path(args.input) if args.input else None
    input_dir = Path(args.input_dir) if args.input_dir else (None if input_file else DATA_RAW)
    if input_dir and not input_dir.exists():
        input_dir.mkdir(parents=True, exist_ok=True)

    files = iter_inputs(input_dir, input_file)
    if not files:
        fixture = Path(__file__).resolve().parent / "fixtures" / "sample_abstract.txt"
        print(f"No research inputs found; using fixture {fixture}")
        files = [fixture]

    DATA_EXTRACTED.mkdir(parents=True, exist_ok=True)
    # Resolve once so logs show what will be used even under --mock
    _ = resolve_endpoint("research", model_override=args.research_model)

    for path in files:
        extract_out = DATA_EXTRACTED / f"{path.stem}_extraction.json"
        verify_out = DATA_EXTRACTED / f"{path.stem}_verified.json"
        run_module(
            "pipelines.hybrid.extract_local",
            ["--input", str(path), "--out", str(extract_out), *research_flags],
        )
        run_module(
            "pipelines.hybrid.verify_gemini",
            ["--extracted", str(extract_out), "--out", str(verify_out), *verify_flags],
        )
        extraction = json.loads(extract_out.read_text(encoding="utf-8"))
        verification = json.loads(verify_out.read_text(encoding="utf-8"))
        queue_path = write_queue_candidate(discovery, extraction, verification, str(path))
        print(f"Atlas queue <- {queue_path.name}")


if __name__ == "__main__":
    main()
