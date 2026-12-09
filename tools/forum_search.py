# =============================================================================
# tools/forum_search.py - Search a username/topic across forums and community sites
# Pulls forum-type sites from sites/ (tagged "forum") plus any site tagged "tr",
# and falls back to a built-in list. No hard-coded country split.
# =============================================================================

from concurrent.futures import ThreadPoolExecutor
from core.security import sanitize_text
from tools import web_search
from core import sites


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


# Built-in fallback (used if sites/ has no tagged entries). Global by default.
FALLBACK_FORUMS = {
    "Reddit": "reddit.com",
    "Stack Overflow": "stackoverflow.com",
    "Quora": "quora.com",
    "Hacker News": "news.ycombinator.com",
    "DEV Community": "dev.to",
    "Lobsters": "lobste.rs",
}


def _forums() -> dict:
    """Collect forum/community domains from sites/ (tags: forum or tr), then fallback."""
    result = {}
    for s in sites.list_sites():
        tags = [t.lower() for t in s.get("tags", [])]
        if "forum" in tags or "tr" in tags:
            result[s["name"]] = s["domain"]
    for name, domain in FALLBACK_FORUMS.items():
        result.setdefault(name, domain)
    return result


def _site_query(domain: str, query: str) -> str:
    """Run a site: query (fast Bing path) and keep only lines from that domain."""
    raw = web_search.run({"query": f"site:{domain} {query}", "count": 2, "engine": "bing"})
    kept, block = [], []
    for line in raw.splitlines():
        if line.startswith("- "):
            if block and any(domain in b.lower() for b in block):
                kept.extend(block)
            block = [line]
        else:
            block.append(line)
    if block and any(domain in b.lower() for b in block):
        kept.extend(block)
    return "\n".join(kept) if kept else raw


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
        if "No results" in result or "no result" in result.lower():
            return f"### {name} ({domain})\n  (no result)"
        return f"### {name} ({domain})\n{result}"

    with ThreadPoolExecutor(max_workers=6) as pool:
        blocks = list(pool.map(worker, forum_items))

    header = f"Forum search for '{query}' ({len(forum_items)} sites)\n\n"
    return sanitize_text(header + "\n".join(blocks), 8000)
