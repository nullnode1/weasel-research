# =============================================================================
# core/vault.py - User state that persists across sessions
# -----------------------------------------------------------------------------
# Stored at ~/.deep_research/user.json with 600 permissions:
#   - api_keys: real keys (needed to call the API). We also store a SHA-256
#     fingerprint of each key so we can verify it was not tampered with.
#   - last: quick "remember last session" data (provider, model, language,
#     last mode, last token count) so the app greets you with your setup.
#   - stats: lightweight usage counters.
# NOTE: API keys must be usable, so they cannot be one-way hashed. We keep them
# 600-protected and store a fingerprint for integrity checks.
# =============================================================================

import hashlib
import json
import os
from pathlib import Path

VAULT_DIR = Path.home() / ".deep_research"
VAULT_FILE = VAULT_DIR / "user.json"

_DEFAULT = {"api_keys": {}, "key_fingerprints": {}, "last": {}, "stats": {}}


def _load() -> dict:
    try:
        data = json.loads(VAULT_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    for k, v in _DEFAULT.items():
        data.setdefault(k, {} if isinstance(v, dict) else v)
    return data


def _save(data: dict) -> None:
    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    VAULT_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(VAULT_FILE, 0o600)
    except Exception:
        pass


def fingerprint(api_key: str) -> str:
    """One-way SHA-256 fingerprint of a key (for integrity check, never reversed)."""
    return hashlib.sha256((api_key or "").encode("utf-8")).hexdigest()


def remember_key(field: str, api_key: str) -> None:
    """Persist an API key + its fingerprint."""
    data = _load()
    data["api_keys"][field] = api_key
    data["key_fingerprints"][field] = fingerprint(api_key)
    _save(data)


def load_key(field: str) -> str:
    """Load a stored API key (verifies fingerprint; returns '' if tampered)."""
    data = _load()
    key = data.get("api_keys", {}).get(field, "")
    if key:
        expected = data.get("key_fingerprints", {}).get(field)
        if expected and fingerprint(key) != expected:
            return ""                     # tampered -> ignore
    return key


def forget_key(field: str) -> None:
    """Remove a stored key."""
    data = _load()
    data.get("api_keys", {}).pop(field, None)
    data.get("key_fingerprints", {}).pop(field, None)
    _save(data)


def remember_session(**kwargs) -> None:
    """Store last-session fields (provider, model, language, ...)."""
    data = _load()
    data["last"].update(kwargs)
    _save(data)


def last_session() -> dict:
    """Return remembered last-session fields."""
    return _load().get("last", {})


def bump_stat(name: str, amount: int = 1) -> None:
    """Increment a usage counter."""
    data = _load()
    stats = data.setdefault("stats", {})
    stats[name] = int(stats.get(name, 0)) + amount
    _save(data)


def stats() -> dict:
    """Return usage counters."""
    return _load().get("stats", {})
