# =============================================================================
# core/i18n.py - Multi-language support
# -----------------------------------------------------------------------------
# Language files: languages/<code>.json  (en, tr, de, fr ... 50 langs)
# How it works:
#   1) Read every *.json in languages/
#   2) Each file is a flat dict: {"menu.start": "...", ...}
#   3) Missing keys fall back to English (en), then to the key itself
#   4) Broken files are skipped silently
# A user just translates a copy of en.json -> a new language is ready.
# =============================================================================

import json
from pathlib import Path

LANG_DIR = Path(__file__).resolve().parent.parent / "languages"

_CACHE = {}          # code -> dict
_FALLBACK = {}       # english dict
_LOADED = False


def _read_json(path: Path) -> dict:
    """Read a json file safely (returns {} on error)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _load_all():
    """Load all language files once."""
    global _LOADED, _FALLBACK
    if _LOADED:
        return
    _LOADED = True
    if not LANG_DIR.exists():
        return
    for path in sorted(LANG_DIR.glob("*.json")):
        code = path.stem
        data = _read_json(path)
        if isinstance(data, dict) and data:
            _CACHE[code] = data
    _FALLBACK = _CACHE.get("en", {})


def available_languages() -> list:
    """Return [(code, native_name, english_name), ...]."""
    _load_all()
    result = []
    for code, data in sorted(_CACHE.items()):
        m = data.get("_meta", {})
        result.append((code, m.get("native", code), m.get("name", code)))
    if not result:
        result.append(("en", "English", "English"))
    return result


def language_codes() -> list:
    """Return just the list of codes."""
    return [c for c, _, _ in available_languages()]


def has_language(code: str) -> bool:
    """Return True if the language exists."""
    _load_all()
    return code in _CACHE


def meta(code: str) -> dict:
    """Return a language's _meta dict."""
    _load_all()
    return (_CACHE.get(code) or {}).get("_meta", {})


def t(key: str, lang: str = "en", **fmt) -> str:
    """
    Get a translation.
    Falls back to en, then to the key itself. fmt fills {placeholders}.
    """
    _load_all()
    table = _CACHE.get(lang) or {}
    value = table.get(key)
    if value is None:
        value = _FALLBACK.get(key, key)
    if fmt:
        try:
            value = value.format(**fmt)
        except Exception:
            pass
    return value


def reload():
    """Reload languages (for dev)."""
    global _LOADED
    _LOADED = False
    _CACHE.clear()
    _load_all()
