# =============================================================================
# core/sites.py - Site modules
# -----------------------------------------------------------------------------
# Each sites/<name>.json defines a custom search for one site.
# Schema:
# {
#   "name": "Example Site",                 // display name
#   "domain": "example.com",                // required
#   "search": "https://example.com/?q={q}", // optional direct search URL
#   "profile": "https://example.com/u/{u}", // optional profile URL
#   "engine": "site",                       // "site" (site: query) or "direct"
#   "tags": ["forum", "tech"]               // optional, free-form labels
# }
# Drop a new JSON file -> it appears automatically. Broken files are skipped.
# =============================================================================

import json
from pathlib import Path

SITES_DIR = Path(__file__).resolve().parent.parent / "sites"

_CACHE = None
_LOADED = False


def _read(path: Path) -> dict:
    """Read JSON safely."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_sites() -> dict:
    """Load all site definitions."""
    global _CACHE, _LOADED
    if _LOADED:
        return _CACHE
    _LOADED = True
    _CACHE = {}
    if not SITES_DIR.exists():
        return _CACHE
    for path in sorted(SITES_DIR.glob("*.json")):
        data = _read(path)
        if not data.get("name") or not data.get("domain"):
            continue
        key = path.stem
        data.setdefault("engine", "site")
        data.setdefault("tags", [])
        data["_file"] = path.name
        _CACHE[key] = data
    return _CACHE


def reload():
    """Reload site definitions."""
    global _LOADED
    _LOADED = False
    load_sites()


def list_sites(tag: str = None) -> list:
    """List sites; optional single tag filter."""
    sites = list(load_sites().values())
    if tag:
        return [s for s in sites if tag in s.get("tags", [])]
    return sites


def sites_dict() -> dict:
    """name -> domain mapping."""
    return {s["name"]: s["domain"] for s in list_sites()}


def get_site(name_or_domain: str) -> dict:
    """Find a site by name or domain.

    Matching precedence: exact domain > exact name > substring (name/domain),
    so a short query like "in" cannot shadow a more specific exact match.
    """
    q = (name_or_domain or "").lower().strip()
    if not q:
        return {}
    sites = load_sites().values()
    # 1) exact domain / name
    for s in sites:
        if q == s["domain"].lower() or q == s["name"].lower():
            return s
    # 2) substring fallback
    for s in sites:
        if q in s["name"].lower() or q in s["domain"].lower():
            return s
    return {}
