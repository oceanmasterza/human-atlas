"""Resolve swappable local LLM roles (discover / research) + OpenAI-compatible calls."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from pipelines.hybrid.common import HYBRID, openai_chat, read_prompt

MODELS_PATH = HYBRID / "models.yaml"


@dataclass
class LLMEndpoint:
    role: str
    provider: str
    base_url: str
    model: str
    api_key: str

    def chat(self, system: str, user: str) -> str:
        return openai_chat(self.base_url, self.model, system, user, api_key=self.api_key)


def load_models_config() -> dict[str, Any]:
    return yaml.safe_load(MODELS_PATH.read_text(encoding="utf-8"))


def list_presets() -> dict[str, dict[str, str]]:
    cfg = load_models_config()
    return cfg.get("presets") or {}


def resolve_endpoint(role: str, model_override: str | None = None) -> LLMEndpoint:
    """
    Resolution order for model id:
      1. CLI override (model_override)
      2. Env LOCAL_LLM_MODEL_<ROLE> e.g. LOCAL_LLM_MODEL_RESEARCH
      3. Env LOCAL_LLM_MODEL (applies to all local roles if set)
      4. models.yaml roles.<role>.model
    Endpoint URL/key:
      role yaml → defaults → env LOCAL_LLM_BASE_URL / LOCAL_LLM_API_KEY
    """
    if role not in {"discover", "research"}:
        raise ValueError(f"Unknown local role: {role}")

    cfg = load_models_config()
    defaults = cfg.get("defaults") or {}
    role_cfg = (cfg.get("roles") or {}).get(role) or {}

    env_role = os.getenv(f"LOCAL_LLM_MODEL_{role.upper()}")
    env_all = os.getenv("LOCAL_LLM_MODEL")
    model = model_override or env_role or env_all or role_cfg.get("model")
    if not model:
        raise RuntimeError(f"No model configured for role={role}")

    base_url = (
        role_cfg.get("base_url")
        or os.getenv("LOCAL_LLM_BASE_URL")
        or defaults.get("base_url")
        or "http://127.0.0.1:11434/v1"
    )
    api_key = (
        role_cfg.get("api_key")
        or os.getenv("LOCAL_LLM_API_KEY")
        or defaults.get("api_key")
        or "ollama"
    )
    provider = (
        role_cfg.get("provider")
        or os.getenv("LOCAL_LLM_PROVIDER")
        or defaults.get("provider")
        or "ollama"
    )
    return LLMEndpoint(role=role, provider=provider, base_url=base_url, model=model, api_key=api_key)


def apply_preset(name: str) -> None:
    """Write preset model ids into models.yaml roles (keeps provider/base_url)."""
    cfg = load_models_config()
    presets = cfg.get("presets") or {}
    if name not in presets:
        known = ", ".join(sorted(presets)) or "(none)"
        raise SystemExit(f"Unknown preset {name!r}. Known: {known}")
    for role, model in presets[name].items():
        if role not in cfg["roles"]:
            raise SystemExit(f"Preset references unknown role {role}")
        cfg["roles"][role]["model"] = model
    MODELS_PATH.write_text(
        yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def set_role_model(role: str, model: str) -> None:
    cfg = load_models_config()
    if role not in cfg.get("roles", {}):
        raise SystemExit(f"Unknown role {role!r}")
    cfg["roles"][role]["model"] = model
    MODELS_PATH.write_text(
        yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def describe_stack() -> str:
    lines = []
    for role in ("discover", "research"):
        try:
            ep = resolve_endpoint(role)
            lines.append(f"{role}: {ep.model} @ {ep.base_url} ({ep.provider})")
        except Exception as exc:  # noqa: BLE001
            lines.append(f"{role}: ERROR {exc}")
    gmodel = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    gkey = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    lines.append(f"google_check: {gmodel} (key_set={gkey})")
    return "\n".join(lines)
