# =============================================================================
# tools/site_search.py - Search within a specific site or a site module
# -----------------------------------------------------------------------------
# If a site name from sites/ is given, use its search module; else fall back
# to a "site:domain" query. Each site module is a simple JSON file.
# =============================================================================

from urllib.parse import quote_plus
from core import sites
from core.security import sanitize_text, clean_untrusted
from tools.common import fetch_text, html_to_text, arg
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
    site_arg = str(arg(args, "site", "alan_adi")).strip()
    query = str(arg(args, "query", "sorgu")).strip()
    count = arg(args, "count", "adet", default=5)
    if not query:
        return "Query is empty."

    # 1) Is it a site module from sites/ ?
    site = sites.get_site(site_arg)
    if site:
        direct = site.get("search", "")
        if direct and "{q}" in direct:
            url = direct.replace("{q}", quote_plus(query))
            html, err = fetch_text(url)
            if not err:
                title, text = html_to_text(html)
                # Direct-search page text is untrusted third-party content: mark it
                # as data. (The other branch reuses web_search, already wrapped.)
                body = clean_untrusted(sanitize_text(text, 4800), 5100)
                return f"[{site['name']}] direct search: {url}\n\n{body}"
        result = web_search.run({"query": f"site:{site['domain']} {query}", "count": count, "engine": "bing"})
        return f"[{site['name']} · {site['domain']}]\n{result}"

    # 2) Treat as a domain
    domain = site_arg.replace("https://", "").replace("http://", "").strip("/")
    result = web_search.run({"query": f"site:{domain} {query}", "count": count, "engine": "bing"})
    return f"[Site: {domain}]\n{result}"
