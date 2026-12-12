# =============================================================================
# tools/site_url.py - Build a correct URL for ANY site in sites/
# -----------------------------------------------------------------------------
# WHY: 153 sites declare their URL layouts, but only a handful fit in the system
# prompt (see core.prompts._site_help — the block is capped on purpose). Printing
# all of them up front would cost ~21k tokens, and most are irrelevant to any
# given question. So the layouts are loaded LAZILY instead: this tool shows a
# site's templates (with examples) on demand, or fills one in and returns the URL.
#
# The model must not guess URL shapes: Akakce's filter segment
# (/cep-telefonu.html/139593,1150-50000tl) is impossible to invent. Filling a
# declared template is the only reliable way to reach a filtered listing.
# A template with a missing value returns "" — never a half-built URL.
# =============================================================================

from core.security import sanitize_text
from core import sites


SCHEMA = {
    "type": "function",
    "function": {
        "name": "site_url",
        "description": (
            "Get the correct URL layout for a site (from sites/*.json) or build a "
            "filled-in URL from it. ALWAYS prefer this over guessing a URL's shape. "
            "Call with only 'site' to see the site's templates + examples, then call "
            "again with 'pattern' and 'values' to get the final URL. Returns an error "
            "when a required placeholder is missing (no half-built URLs)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "site": {"type": "string",
                         "description": "Site name or domain from sites/ (e.g. 'github', 'trendyol.com')"},
                "pattern": {"type": "string",
                            "description": "Template key, e.g. 'search', 'category_sorted'. Omit to list them."},
                "values": {"type": "object",
                           "description": "Placeholder values, e.g. {\"q\":\"samsung\",\"min_price\":\"0\"}"},
            },
            "required": ["site"],
        },
    },
}


# Order matters: most useful first, so a listing is readable top-down.
_PATTERN_ORDER = ("search", "category", "category_with_filters", "category_sorted",
                  "category_filters_sorted", "search_sorted_price",
                  "search_price_range", "product", "profile")


def _ordered(patterns: dict) -> list:
    """Template keys in display order (unknown keys last, alphabetical)."""
    known = [k for k in _PATTERN_ORDER if k in patterns]
    rest = sorted(k for k in patterns if k not in _PATTERN_ORDER)
    return known + rest


def _describe(site: dict) -> str:
    """Human/LLM readable listing of a site's layouts."""
    patterns = site.get("url_patterns") or {}
    if not patterns:
        # Fall back to the plain fields every site already has, so the tool is
        # still useful for a site with no url_patterns block.
        lines = [f"{site.get('name')} ({site.get('domain')}) — no url_patterns declared."]
        if site.get("search") and "{q}" in site["search"]:
            lines.append(f"  search: {site['search']}")
        if site.get("profile"):
            lines.append(f"  profile: {site['profile']}")
        lines.append("  Use search_site(site, query) or fill {q} yourself; nothing else "
                     "is guaranteed for this site.")
        return "\n".join(lines)

    out = [f"{site.get('name')} ({site.get('domain')}) — URL patterns:"]
    for key in _ordered(patterns):
        out.append(f"  {key}: {patterns[key]}")
    examples = site.get("examples") or {}
    if examples:
        out.append("  Examples:")
        for label, url in examples.items():
            out.append(f"    {label}: {url}")
    if site.get("known_categories"):
        items = list(site["known_categories"].items())[:8]
        out.append("  known_categories: " + ", ".join(k for k, _ in items))
    if site.get("known_brand_ids"):
        items = list(site["known_brand_ids"].items())[:8]
        out.append("  known_brand_ids: " + ", ".join(f"{k}={v}" for k, v in items))
    if site.get("sort_values"):
        out.append("  sort_values: " + ", ".join(f"{k}={v}"
                                                 for k, v in site["sort_values"].items()))
    for warn in (site.get("warnings") or [])[:4]:
        out.append(f"  ! {warn}")
    return "\n".join(out)


def run(args: dict) -> str:
    """List a site's URL layouts, or build one from a template."""
    name = str(args.get("site", "") or "").strip()
    if not name:
        return "site is required (a name or domain from sites/)."

    site = sites.get_site(name)
    if not site:
        return (f"Unknown site: {name}. Call list_sites to see the catalogue, or "
                "use web_search / search_site instead.")

    pattern = str(args.get("pattern", "") or "").strip()
    if not pattern:
        # Discovery call: show the layouts so the model can pick one.
        return sanitize_text(_describe(site), 3000)

    patterns = site.get("url_patterns") or {}
    if pattern not in patterns:
        available = ", ".join(_ordered(patterns)) or "(none)"
        return (f"{site.get('name')} has no '{pattern}' template. "
                f"Available: {available}")

    raw = args.get("values") or {}
    if not isinstance(raw, dict):
        return 'values must be an object, e.g. {"q":"term"}.'
    # Normalise: template.format needs strings, and a caller sending numbers
    # (prices) should not crash the format call.
    values = {str(k): str(v) for k, v in raw.items() if v is not None}

    url = sites.build_site_url(name, pattern, **values)
    if not url:
        # build_site_url returns "" for a missing value or an unknown template.
        # Say WHICH placeholders the template needs so the model can retry.
        needed = [part.split("}")[0] for part in patterns[pattern].split("{")[1:]]
        missing = [p for p in needed if p not in values]
        if missing:
            return (f"Missing value(s) for '{pattern}' on {site.get('name')}: "
                    f"{', '.join(missing)}. Template needs: {patterns[pattern]}")
        return (f"Could not build '{pattern}' for {site.get('name')}. "
                f"Template: {patterns[pattern]}")

    return f"{url}\n\n(template: {patterns[pattern]})"
