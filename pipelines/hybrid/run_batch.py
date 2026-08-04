#!/usr/bin/env python3
"""Batch: extract → verify → write hybrid candidate into pipelines/queue/."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from pipelines.hybrid.common import DATA_EXTRACTED, DATA_RAW, QUEUE, load_dotenv, utc_now


def run_module(module: str, args: list[str]) -> None:
    cmd = [sys.executable, "-m", module, *args]
    print(">", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(Path(__file__).resolve().parents[2]))


def write_queue_candidate(extraction: dict, verification: dict, source_path: str) -> Path:
    QUEUE.mkdir(parents=True, exist_ok=True)
    stamp = utc_now().replace(":", "").replace("-", "")[:15] + "Z"
    stem = Path(source_path).stem
    safe = re.sub(r"[^a-z0-9_]+", "_", stem.lower())[:60]
    out = QUEUE / f"hybrid_{safe}_{stamp}.json"
    payload = {
        "status": "candidate",
        "pipeline": "hybrid_ai",
        "fetched_at": utc_now(),
        "source_file": source_path,
        "editorial_note": (
            "Hybrid AI candidate. Local extraction + Gemini verify. "
            "Do not auto-publish; promote via knowledge PR after human review."
        ),
        "extraction": extraction,
        "verification": verification,
    }
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def iter_inputs(input_dir: Path | None, input_file: Path | None) -> list[Path]:
    if input_file:
        return [input_file]
    assert input_dir is not None
    files = sorted(
        p
        for p in input_dir.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".pdf", ".txt"}
        and not p.name.lower().startswith("readme")
    )
    return files


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Hybrid AI batch ingest")
    parser.add_argument("--input", help="Single PDF/text file")
    parser.add_argument("--input-dir", help="Directory of PDFs/text (default data/raw_pdfs)")
    parser.add_argument("--mock", action="store_true", help="Mock local LLM and Gemini")
    parser.add_argument(
        "--mock-verify",
        action="store_true",
        help="Real local extract; mock Gemini verify (until API key is set)",
    )
    args = parser.parse_args()

    input_file = Path(args.input) if args.input else None
    input_dir = Path(args.input_dir) if args.input_dir else (None if input_file else DATA_RAW)

    if input_dir and not input_dir.exists():
        input_dir.mkdir(parents=True, exist_ok=True)

    files = iter_inputs(input_dir, input_file)
    if not files:
        fixture = Path(__file__).resolve().parent / "fixtures" / "sample_abstract.txt"
        print(f"No inputs found; using fixture {fixture}")
        files = [fixture]

    extract_flags = ["--mock"] if args.mock else []
    verify_flags = ["--mock"] if (args.mock or args.mock_verify) else []
    DATA_EXTRACTED.mkdir(parents=True, exist_ok=True)

    for path in files:
        extract_out = DATA_EXTRACTED / f"{path.stem}_extraction.json"
        verify_out = DATA_EXTRACTED / f"{path.stem}_verified.json"
        run_module(
            "pipelines.hybrid.extract_local",
            ["--input", str(path), "--out", str(extract_out), *extract_flags],
        )
        run_module(
            "pipelines.hybrid.verify_gemini",
            ["--extracted", str(extract_out), "--out", str(verify_out), *verify_flags],
        )
        extraction = json.loads(extract_out.read_text(encoding="utf-8"))
        verification = json.loads(verify_out.read_text(encoding="utf-8"))
        queue_path = write_queue_candidate(extraction, verification, str(path))
        print(f"Queued {queue_path.name}")


if __name__ == "__main__":
    main()
