#!/usr/bin/env python3
"""Check Ollama / Open WebUI / Gemini readiness for the hybrid pipeline."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import requests

from pipelines.hybrid.common import ROOT, load_dotenv


def ok(msg: str) -> None:
    print(f"  OK  {msg}")


def bad(msg: str) -> None:
    print(f"  FAIL  {msg}")


def warn(msg: str) -> None:
    print(f"  WARN  {msg}")


def check_env() -> dict:
    print("\n[1] Environment + model roles")
    env_path = ROOT / ".env"
    if env_path.exists():
        ok(f".env present at {env_path}")
    else:
        warn(".env missing — copy .env.example to .env")
    load_dotenv()
    try:
        from pipelines.hybrid.llm import describe_stack, resolve_endpoint

        print("       " + describe_stack().replace("\n", "\n       "))
        research = resolve_endpoint("research")
        return {
            "provider": research.provider,
            "base": research.base_url,
            "model": research.model,
        }
    except Exception as exc:  # noqa: BLE001
        warn(f"model config: {exc}")
        provider = os.getenv("LOCAL_LLM_PROVIDER", "ollama")
        base = os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
        model = os.getenv("LOCAL_LLM_MODEL", "llama3.1:8b-instruct-q4_K_M")
        return {"provider": provider, "base": base, "model": model}


def check_ollama(base: str, model: str) -> bool:
    print("\n[2] Ollama")
    # /v1 or /api — derive host
    host = base.replace("/v1", "").rstrip("/")
    if host.endswith("/v1"):
        host = host[:-3]
    tags_url = host.rstrip("/") + "/api/tags"
    try:
        r = requests.get(tags_url, timeout=5)
        r.raise_for_status()
        data = r.json()
        names = [m.get("name") for m in data.get("models", [])]
        ok(f"reachable at {tags_url} ({len(names)} model(s))")
        if names:
            print("       " + ", ".join(names[:12]) + (" ..." if len(names) > 12 else ""))
        # model match: allow tag prefix
        matched = any(n == model or n.startswith(model.split(":")[0]) for n in names)
        if any(n == model for n in names):
            ok(f"configured model pulled: {model}")
        elif matched:
            warn(f"exact tag {model!r} not found; related tags exist — ollama pull {model}")
        else:
            warn(f"model {model!r} not in ollama list — run: ollama pull {model}")
        return True
    except requests.RequestException as exc:
        bad(f"Ollama not reachable ({exc})")
        print("       Install from https://ollama.com/download/windows and start the app")
        return False


def check_openai_compat(base: str, model: str) -> bool:
    print("\n[3] OpenAI-compatible /v1")
    url = base.rstrip("/") + "/models"
    try:
        r = requests.get(url, headers={"Authorization": "Bearer ollama"}, timeout=5)
        r.raise_for_status()
        ok(f"GET {url}")
        return True
    except requests.RequestException as exc:
        bad(f"/v1/models failed ({exc})")
        return False


def check_open_webui() -> None:
    print("\n[4] Open WebUI (optional)")
    url = os.getenv("OPEN_WEBUI_URL", "http://127.0.0.1:8081").rstrip("/")
    try:
        cfg = requests.get(url + "/api/config", timeout=5)
        if cfg.status_code == 200:
            name = (cfg.json() or {}).get("name", "")
            if "open webui" in str(name).lower():
                ok(f"{name} at {url} (version {(cfg.json() or {}).get('version')})")
                return
        r = requests.get(url, timeout=5)
        if r.status_code < 500:
            warn(
                f"{url} responded {r.status_code} but /api/config is not Open WebUI "
                f"(another app may be on that port). Expected port 8081."
            )
        else:
            warn(f"{url} returned {r.status_code}")
    except requests.RequestException:
        warn(f"not running at {url} — start: pipelines\\hybrid\\serve\\start_open_webui.bat")


def check_gemini() -> None:
    print("\n[5] Gemini")
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if key:
        ok("GEMINI_API_KEY / GOOGLE_API_KEY is set")
    else:
        warn("no Gemini key — use --mock or --mock-verify until configured")


def live_extract(model: str) -> int:
    print("\n[6] Live extract smoke test")
    fixture = ROOT / "pipelines" / "hybrid" / "fixtures" / "sample_abstract.txt"
    cmd = [
        sys.executable,
        "-m",
        "pipelines.hybrid.extract_local",
        "--input",
        str(fixture),
    ]
    print(">", " ".join(cmd))
    try:
        subprocess.check_call(cmd, cwd=str(ROOT))
        latest = ROOT / "data" / "extracted" / "latest.json"
        data = json.loads(latest.read_text(encoding="utf-8"))
        n = len(data.get("claims", []))
        mode = (data.get("extractor") or {}).get("mode")
        ok(f"extraction mode={mode} claims={n} model_cfg={model}")
        return 0
    except subprocess.CalledProcessError:
        bad("live extract failed")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Human Atlas local AI stack check")
    parser.add_argument(
        "--live-extract",
        action="store_true",
        help="Call Ollama via extract_local on the sample fixture",
    )
    args = parser.parse_args()

    print("Human Atlas hybrid stack check")
    cfg = check_env()
    ollama_ok = check_ollama(cfg["base"], cfg["model"])
    if ollama_ok:
        check_openai_compat(cfg["base"], cfg["model"])
    check_open_webui()
    check_gemini()

    if args.live_extract:
        if not ollama_ok:
            bad("skip live extract — Ollama not up")
            return 1
        return live_extract(cfg["model"])

    print("\nNext:")
    print("  1. copy .env.example .env")
    print("  2. ollama pull llama3.1:8b-instruct-q4_K_M")
    print("  3. python -m pipelines.hybrid.check_stack --live-extract")
    print("  4. Optional: start Open WebUI (see pipelines/hybrid/serve/OPEN_WEBUI_OLLAMA.md)")
    return 0 if ollama_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
