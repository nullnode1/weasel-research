# =============================================================================
# core/vault.py - User state that persists across sessions
# -----------------------------------------------------------------------------
# Stored at ~/.deep_research/user.json with 600 permissions:
#   - api_keys: real keys (needed to call the API).
#   - key_fingerprints: SHA-256 digest of each key. This is an INTEGRITY check,
#     not a security boundary: it catches a corrupted/partially-edited key file,
#     but an attacker who can write the file can also rewrite the fingerprint.
#     Real protection comes from the 600 file permission on the vault.
#   - last: quick "remember last session" data (provider, model, language,
#     last mode, last token count) so the app greets you with your setup.
#   - stats: lightweight usage counters.
# NOTE: API keys must be usable, so they cannot be one-way hashed. We keep them
# 600-protected and store a fingerprint only to detect accidental corruption.
# =============================================================================

import hashlib
import json
from pathlib import Path

from core.storage import atomic_write_text

VAULT_DIR = Path.home() / ".deep_research"
VAULT_FILE = VAULT_DIR / "user.json"

_DEFAULT = {"api_keys": {}, "key_fingerprints": {}, "last": {}, "stats": {}}

# Reason the last vault load/save failed (diagnostics). None if it worked.
_LAST_ERROR = None


def last_error():
    """Return why the last vault read/write failed, or None on success."""
    return _LAST_ERROR


def _load() -> dict:
    global _LAST_ERROR
    _LAST_ERROR = None
    try:
        data = json.loads(VAULT_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            _LAST_ERROR = "vault file is not a JSON object (reset to defaults)"
            data = {}
    except FileNotFoundError:
        data = {}                      # first run: not an error
    except json.JSONDecodeError as e:
        _LAST_ERROR = f"vault file is corrupted JSON ({e.msg} at line {e.lineno})"
        data = {}
    except Exception as e:
        _LAST_ERROR = f"could not read vault: {type(e).__name__}: {e}"
        data = {}
    for k, v in _DEFAULT.items():
        data.setdefault(k, {} if isinstance(v, dict) else v)
        if isinstance(v, dict) and not isinstance(data.get(k), dict):
            data[k] = {}
    return data


def _save(data: dict) -> None:
    global _LAST_ERROR
    _LAST_ERROR = None
    try:
        VAULT_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        atomic_write_text(VAULT_FILE, json.dumps(data, indent=2, ensure_ascii=False))
    except Exception as e:
        _LAST_ERROR = f"could not write vault: {type(e).__name__}: {e}"


def fingerprint(api_key: str) -> str:
    """One-way SHA-256 fingerprint of a key (for integrity check, never reversed)."""
    return hashlib.sha256((api_key or "").encode("utf-8")).hexdigest()


def remember_key(field: str, api_key: str) -> None:
    """Persist an API key + its fingerprint."""
    data = _load()
    if _LAST_ERROR:
        raise OSError(_LAST_ERROR)
    data["api_keys"][field] = api_key
    data["key_fingerprints"][field] = fingerprint(api_key)
    _save(data)
    if _LAST_ERROR:
        raise OSError(_LAST_ERROR)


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
    if _LAST_ERROR:
        return
    data.get("api_keys", {}).pop(field, None)
    data.get("key_fingerprints", {}).pop(field, None)
    _save(data)


def remember_session(**kwargs) -> None:
    """Store last-session fields (provider, model, language, ...)."""
    data = _load()
    if _LAST_ERROR:
        return
    data["last"].update(kwargs)
    _save(data)


def last_session() -> dict:
    """Return remembered last-session fields."""
    return _load().get("last", {})


def bump_stat(name: str, amount: int = 1) -> None:
    """Increment a usage counter."""
    data = _load()
    if _LAST_ERROR:
        return
    stats = data.setdefault("stats", {})
    stats[name] = int(stats.get(name, 0)) + amount
    _save(data)


def stats() -> dict:
    """Return usage counters."""
    return _load().get("stats", {})
