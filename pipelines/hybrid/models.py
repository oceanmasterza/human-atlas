#!/usr/bin/env python3
"""List / set / preset swappable local models for discover + research roles."""

from __future__ import annotations

import argparse
import json

from pipelines.hybrid.common import load_dotenv
from pipelines.hybrid.llm import (
    apply_preset,
    describe_stack,
    list_presets,
    load_models_config,
    resolve_endpoint,
    set_role_model,
)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Manage Human Atlas local LLM roles")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("show", help="Show active discover/research/google endpoints")
    p_list = sub.add_parser("list", help="Show models.yaml + presets")
    p_list.add_argument("--json", action="store_true")

    p_set = sub.add_parser("set", help="Set model for a role")
    p_set.add_argument("role", choices=["discover", "research"])
    p_set.add_argument("model", help="Ollama/vLLM model id")

    p_preset = sub.add_parser("preset", help="Apply a named preset from models.yaml")
    p_preset.add_argument("name")

    args = parser.parse_args()

    if args.cmd == "show":
        print(describe_stack())
        return

    if args.cmd == "list":
        cfg = load_models_config()
        if args.json:
            print(json.dumps(cfg, indent=2))
        else:
            print("Defaults:", cfg.get("defaults"))
            print("Roles:")
            for role, meta in (cfg.get("roles") or {}).items():
                ep = resolve_endpoint(role)
                print(f"  {role}: yaml={meta.get('model')} → active={ep.model}")
            print("Presets:", ", ".join(sorted(list_presets())))
        return

    if args.cmd == "set":
        set_role_model(args.role, args.model)
        print(f"Set {args.role} -> {args.model}")
        print(describe_stack())
        return

    if args.cmd == "preset":
        apply_preset(args.name)
        print(f"Applied preset {args.name}")
        print(describe_stack())
        return


if __name__ == "__main__":
    main()
