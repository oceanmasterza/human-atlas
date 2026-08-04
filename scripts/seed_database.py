#!/usr/bin/env python3
"""Initialize SQLite DB and seed from knowledge package + meals."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from db import seed_from_package, stats  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    counts = seed_from_package(force=args.force)
    print("Seeded:", counts)
    print("Stats:", stats())


if __name__ == "__main__":
    main()
