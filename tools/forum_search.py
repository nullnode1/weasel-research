# =============================================================================
# tools/forum_search.py - Search a username/topic across forums and community sites
# Pulls sites tagged "forum" from sites/ and supplements them with a built-in list.
# =============================================================================

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from core import sites
from core.security import clean_untrusted, sanitize_tool_result
from tools.search_engines import registry as search_registry


SCHEMA = {
    "type": "function",
    "function": {
        "name": "forum_search",
        "description": "Search a username or topic across many forums and community sites.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Username or topic"},
                "max_forums": {"type": "integer", "description": "Max number of sites to query (default 6)"},
            },
            "required": ["query"],
        },
    },
}


# Built-in communities supplement the catalogue.
FALLBACK_FORUMS = {
    "Reddit": "reddit.com",
    "Stack Overflow": "stackoverflow.com",
    "Quora": "quora.com",
    "Hacker News": "news.ycombinator.com",
    "DEV Community": "dev.to",
    "Lobsters": "lobste.rs",
}


def _forums() -> dict:
    """Collect forum/community domains from the catalogue and built-in list."""
    result = {}
    for site in sites.list_sites():
        if any(tag.lower() == "forum" for tag in site.get("tags", [])):
            result[site["name"]] = site["domain"]
    for name, domain in FALLBACK_FORUMS.items():
        result.setdefault(name, domain)
    return result


def _site_query(domain: str, query: str) -> str:
    """Try search engines in order until one returns a result from the forum."""
    domain = domain.lower().rstrip(".")

    def on_forum(item: dict) -> bool:
        try:
            url = urlsplit(item.get("url", ""))
            host = (url.hostname or "").rstrip(".")
        except ValueError:
            return False
        return url.scheme in ("http", "https") and (host == domain or host.endswith("." + domain))

    results, _ = search_registry.search(f"site:{domain} {query}", 4, accept=on_forum)
    return "\n".join(f"- {r['title']}\n  URL: {r['url']}\n  {r['snippet']}" for r in results[:2])


def run(args: dict) -> str:
    """Search across forums."""
    query = str(args.get("query", "")).strip()
    if not query:
        return "Query is empty."

    max_forums = args.get("max_forums", 6)
    try:
        max_forums = max(1, min(int(max_forums), 12))
    except Exception:
        max_forums = 6

    forum_items = list(_forums().items())[:max_forums]

    def worker(item):
        name, domain = item
        result = _site_query(domain, query)
        body = clean_untrusted(result, 2500) if result else "  (no result)"
        return f"### {name} ({domain})\n{body}"

    with ThreadPoolExecutor(max_workers=6) as pool:
        blocks = list(pool.map(worker, forum_items))

    header = f"Forum search for '{query}' ({len(forum_items)} sites)\n\n"
    return sanitize_tool_result(header + "\n".join(blocks), 8000)
