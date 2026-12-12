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


def build_site_url(name_or_domain: str, pattern_key: str = None, **values) -> str:
    """Fill a site's URL template from its JSON ``url_patterns`` block.

    Sites that use a non-obvious URL layout (e.g. Akakce's
    ``/cep-telefonu.html/139593,1150-50000tl``) can declare templates in their
    JSON; this turns them into a concrete URL so the agent does not have to guess
    (and so it cannot cut a long URL by hand).

    Example::

        build_site_url("akakce", "category_with_filters",
                       category="cep-telefonu", brand_id="139593",
                       min_price="1150", max_price="50000")
        -> "https://www.akakce.com/cep-telefonu.html/139593,1150-50000tl"

    An unknown site / pattern, or a template with a missing value, returns "".
    """
    site = get_site(name_or_domain)
    patterns = site.get("url_patterns") or {}
    if not patterns:
        return ""
    if not pattern_key:
        pattern_key = "search"
    template = patterns.get(pattern_key)
    if not template:
        return ""
    try:
        url = template.format(**values)
    except (KeyError, IndexError):
        return ""
    # An unfilled placeholder must never leak into a URL.
    if "{" in url or "}" in url:
        return ""
    return url


def site_patterns(name_or_domain: str) -> dict:
    """Return a site's ``url_patterns`` / ``examples`` / notes (for the prompt)."""
    site = get_site(name_or_domain)
    if not site:
        return {}
    return {
        "name": site.get("name", ""),
        "domain": site.get("domain", ""),
        "patterns": site.get("url_patterns") or {},
        "examples": site.get("examples") or {},
        "notes": site.get("notes", ""),
        "warnings": site.get("warnings") or [],
    }
