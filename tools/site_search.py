# =============================================================================
# tools/site_search.py - Search within a specific site or a site module
# -----------------------------------------------------------------------------
# If a site name from sites/ is given, use its search module; else fall back
# to a "site:domain" query. Each site module is a simple JSON file.
# =============================================================================

from urllib.parse import quote_plus
from core import sites
from core.security import sanitize_text
from tools.common import safe_get, html_to_text
from tools import web_search


SCHEMA = {
    "type": "function",
    "function": {
        "name": "search_site",
        "description": "Search inside a specific site (by site name from sites/ or by domain).",
        "parameters": {
            "type": "object",
            "properties": {
                "site": {"type": "string", "description": "Site name (from sites/) or a domain"},
                "query": {"type": "string", "description": "Query"},
                "count": {"type": "integer"},
            },
            "required": ["site", "query"],
        },
    },
}


def run(args: dict) -> str:
    """Search in a site. Accepts site/query (TR fallback: alan_adi/sorgu)."""
    site_arg = str(args.get("site") or args.get("alan_adi") or "").strip()
    query = str(args.get("query") or args.get("sorgu") or "").strip()
    count = args.get("count", args.get("adet", 5))
    if not query:
        return "Query is empty."

    # 1) Is it a site module from sites/ ?
    site = sites.get_site(site_arg)
    if site:
        direct = site.get("search", "")
        if direct and "{q}" in direct:
            url = direct.replace("{q}", quote_plus(query))
            resp = safe_get(url)
            if resp is not None and resp.status_code == 200:
                title, text = html_to_text(resp.text)
                return sanitize_text(f"[{site['name']}] direct search: {url}\n\n{text}", 5000)
        result = web_search.run({"query": f"site:{site['domain']} {query}", "count": count, "engine": "bing"})
        return f"[{site['name']} · {site['domain']}]\n{result}"

    # 2) Treat as a domain
    domain = site_arg.replace("https://", "").replace("http://", "").strip("/")
    result = web_search.run({"query": f"site:{domain} {query}", "count": count, "engine": "bing"})
    return f"[Site: {domain}]\n{result}"
