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
        providers = raw.get("providers", {}) if isinstance(raw, dict) else {}
        if not isinstance(providers, dict):
            _LAST_ERROR = "providers.json 'providers' is not an object"
            return {}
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



def _read_config_data() -> dict:
    """Read config.json safely ({} on missing/corrupt, with _LAST_ERROR set)."""
    global _LAST_ERROR
    _LAST_ERROR = None
    if not CONFIG_FILE.exists():
        return {}
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        _LAST_ERROR = f"config.json is invalid JSON ({e.msg} at line {e.lineno}); using defaults"
        return {}
    except Exception as e:
        _LAST_ERROR = f"could not read config.json: {type(e).__name__}: {e}"
        return {}
    return data if isinstance(data, dict) else {}


def _merge_config(data: dict) -> dict:
    config = dict(DEFAULTS)
    config.update(data)
    if not isinstance(config.get("keys"), dict):
        config["keys"] = {}
    if not isinstance(config.get("round_limits"), dict):
        config["round_limits"] = {}
    return config


def load_config() -> dict:
    """Load the config file (falls back to defaults on error, recording why)."""
    return _merge_config(_read_config_data())


def load_config_with_explicit() -> tuple:
    """Load config plus the set of keys the user explicitly put in config.json.

    Startup needs this to know whether a saved ``vault.last_session()`` value
    may fill a missing setting or must not override an explicit config value.
    """
    data = _read_config_data()
    return _merge_config(data), set(data.keys())


def merge_last_session(config: dict, explicit_keys, last: dict) -> dict:
    """Apply remembered-session values ONLY where config.json is silent.

    Regression: main() restored the vault's last provider/language/model AFTER
    load_config() and overwrote explicit config.json values. The model condition
    was tautological (provider had just been copied from the same dict), so a
    model edited in config.json was ignored on every startup. Explicit config
    always wins now; the vault is only a fallback for keys absent from the file.
    """
    explicit = set(explicit_keys or ())
    if not isinstance(last, dict):
        return config
    if "provider" not in explicit and last.get("provider"):
        config["provider"] = last["provider"]
    if "language" not in explicit and last.get("language"):
        config["language"] = last["language"]
    if ("model" not in explicit and last.get("model")
            and last.get("provider") == config.get("provider")):
        config["model"] = last["model"]
    return config


def save_config(config: dict) -> None:
    """Write config with 600 permission from the first byte."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(CONFIG_FILE), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(config, indent=2, ensure_ascii=False))
    try:
        os.chmod(CONFIG_FILE, 0o600)
    except Exception:
        pass


def set_key(config: dict, provider_key: str, api_key: str) -> dict:
    """Save a provider API key into the vault (user.json).

    The plaintext legacy copy in config.json is no longer written; an old key
    already present there is removed when the key is updated.
    """
    from core import vault
    field = get_provider(provider_key).get("key_name", provider_key)
    api_key = (api_key or "").strip()
    vault.remember_key(field, api_key)
    keys = config.get("keys")
    if isinstance(keys, dict):
        keys.pop(field, None)
    return config


def get_key(config: dict, provider_key: str) -> str:
    """Get a provider key from the vault first, then legacy config fallback."""
    from core import vault
    field = get_provider(provider_key).get("key_name", provider_key)
    key = vault.load_key(field)
    if key:
        return key
    keys = config.get("keys")
    if isinstance(keys, dict):
        return keys.get(field, "")
    return ""



def _as_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def get_effective_settings(config: dict) -> dict:
    """Build effective settings for the active provider."""
    provider_key = config.get("provider", "deepinfra")
    provider = get_provider(provider_key)
    base_url = (config.get("base_url") or provider.get("base_url", "")).rstrip("/")
    limits = config.get("round_limits")
    return {
        "provider_key": provider_key,
        "provider_type": provider.get("type", "openai"),
        "base_url": base_url,
        "model": config.get("model") or provider.get("model", ""),
        "api_key": get_key(config, provider_key),
        "temperature": _as_float(config.get("temperature", 0.3), 0.3),
        "max_tokens": _as_int(config.get("max_tokens", 3000), 3000),
        "language": config.get("language", "en"),
        "max_tool_rounds": _as_int(config.get("max_tool_rounds", 30), 30),
        "round_limits": dict(limits) if isinstance(limits, dict) else {},
        "token_budget": _as_int(config.get("token_budget", 80000), 80000),
        "browser_engine": config.get("browser_engine", "chromium"),
    }
