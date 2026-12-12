# =============================================================================
# core/config.py - Settings & provider management
# -----------------------------------------------------------------------------
# Provider registry: data/providers.json | User settings: ~/.deep_research/config.json
# API keys live in the vault (core/vault.py -> user.json).
# =============================================================================

import json
import os
from pathlib import Path


# Project root and data folder
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROVIDERS_FILE = DATA_DIR / "providers.json"

# User config file (hidden, in home)
CONFIG_DIR = Path.home() / ".deep_research"
CONFIG_FILE = CONFIG_DIR / "config.json"



# -----------------------------------------------------------------------------
# Load provider registry
# -----------------------------------------------------------------------------
# -----------------------------------------------------------------------------
# Diagnostics: reason the last config/provider load failed (None on success)
# -----------------------------------------------------------------------------
_LAST_ERROR = None


def last_error():
    """Return why the last config/provider load failed, or None on success."""
    return _LAST_ERROR


def load_providers() -> dict:
    """Read providers from data/providers.json."""
    global _LAST_ERROR
    try:
        raw = json.loads(PROVIDERS_FILE.read_text(encoding="utf-8"))
        providers = raw.get("providers", {})
        if not providers:
            _LAST_ERROR = "providers.json has no 'providers' entry"
        return providers
    except FileNotFoundError:
        _LAST_ERROR = f"provider registry not found: {PROVIDERS_FILE}"
        return {}
    except json.JSONDecodeError as e:
        _LAST_ERROR = f"providers.json is invalid JSON ({e.msg} at line {e.lineno})"
        return {}
    except Exception as e:
        _LAST_ERROR = f"could not read providers.json: {type(e).__name__}: {e}"
        return {}


# Load providers at import time
PROVIDERS = load_providers()


def get_provider(key: str) -> dict:
    """Provider info (falls back to the first provider)."""
    if not PROVIDERS:
        PROVIDERS.update(load_providers())
    return PROVIDERS.get(key, next(iter(PROVIDERS.values()), {}))


def list_provider_keys() -> list:
    """Provider keys in order."""
    return list(PROVIDERS.keys())


# -----------------------------------------------------------------------------
# Default settings
# -----------------------------------------------------------------------------
DEFAULTS = {
    "provider": "deepinfra",
    "model": "deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "base_url": "",
    "temperature": 0.3,
    "max_tokens": 3000,
    "language": "en",              # default language EN
    "max_tool_rounds": 30,         # legacy fallback; per-mode round_limits win
    "round_limits": {},            # per-mode overrides, e.g. {"simple":5,"chat":15,"deep":40}
    "token_budget": 80000,
    "browser_engine": "chromium",   # browser_fetch engine: chromium | firefox | webkit
    "keys": {},
}



def load_config() -> dict:
    """Load the config file (falls back to defaults on error, recording why)."""
    global _LAST_ERROR
    _LAST_ERROR = None
    data = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            _LAST_ERROR = f"config.json is invalid JSON ({e.msg} at line {e.lineno}); using defaults"
            data = {}
        except Exception as e:
            _LAST_ERROR = f"could not read config.json: {type(e).__name__}: {e}"
            data = {}
    config = dict(DEFAULTS)
    config.update(data)
    if not isinstance(config.get("keys"), dict):
        config["keys"] = {}
    return config


def save_config(config: dict) -> None:
    """Write config with 600 permission."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(CONFIG_FILE, 0o600)
    except Exception:
        pass


def set_key(config: dict, provider_key: str, api_key: str) -> dict:
    """Save a provider API key into the vault (user.json)."""
    from core import vault
    field = get_provider(provider_key)["key_name"]
    api_key = (api_key or "").strip()
    vault.remember_key(field, api_key)
    # keep a legacy copy in config too (harmless), but the vault is the source of truth
    config.setdefault("keys", {})[field] = api_key
    return config


def get_key(config: dict, provider_key: str) -> str:
    """Get a provider key from the vault first, then config fallback."""
    from core import vault
    field = get_provider(provider_key)["key_name"]
    key = vault.load_key(field)
    if key:
        return key
    return config.get("keys", {}).get(field, "")



def get_effective_settings(config: dict) -> dict:
    """Build effective settings for the active provider."""
    provider_key = config.get("provider", "deepinfra")
    provider = get_provider(provider_key)
    base_url = (config.get("base_url") or provider.get("base_url", "")).rstrip("/")
    return {
        "provider_key": provider_key,
        "provider_type": provider.get("type", "openai"),
        "base_url": base_url,
        "model": config.get("model") or provider.get("model", ""),
        "api_key": get_key(config, provider_key),
        "temperature": float(config.get("temperature", 0.3)),
        "max_tokens": int(config.get("max_tokens", 3000)),
        "language": config.get("language", "en"),
        "max_tool_rounds": int(config.get("max_tool_rounds", 30)),
        "round_limits": dict(config.get("round_limits") or {}),
        "token_budget": int(config.get("token_budget", 80000)),
        "browser_engine": config.get("browser_engine", "chromium"),
    }
