# =============================================================================
# tools/torrent_search.py - Search torrent metadata on 1337x.to (metadata only)
# Tries mirrors; if Cloudflare blocks them, falls back to a web search.
# =============================================================================

from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup
from core.security import sanitize_text, clean_untrusted
from tools.common import arg, safe_get
from tools import web_search

MIRRORS = ["https://1337x.to", "https://1337x.st", "https://x1337x.ws"]


SCHEMA = {
    "type": "function",
    "function": {
        "name": "torrent_search",
        "description": "Search torrent metadata (title, seeds, size) on 1337x.to. Metadata only; does not download.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keyword"},
                "category": {"type": "string", "description": "Optional: Movies, TV, Games, Music"},
            },
            "required": ["query"],
        },
    },
}


def _parse_rows(soup: BeautifulSoup) -> list:
    rows = []
    for tr in soup.select("table.table-list tbody tr")[:10]:
        title_tag = tr.select_one("td.name a:nth-of-type(2)") or tr.select_one("td.name a")
        seeds_tag = tr.select_one("td.seeds")
        leech_tag = tr.select_one("td.leeches")
        size_tag = tr.select_one("td.size")
        if not title_tag:
            continue
        rows.append({
            "title": title_tag.get_text(strip=True),
            "url": urljoin("https://1337x.to", title_tag.get("href", "")),
            "seeds": seeds_tag.get_text(strip=True) if seeds_tag else "?",
            "leech": leech_tag.get_text(strip=True) if leech_tag else "?",
            "size": size_tag.get_text(strip=True) if size_tag else "?",
        })
    return rows


def run(args: dict) -> str:
    """Search 1337x. Accepts query/category (TR fallback: sorgu/kategori)."""
    query = str(arg(args, "query", "sorgu")).strip()
    category = str(arg(args, "category", "kategori")).strip()
    if not query:
        return "Query is empty."

    cat_route = f"/Category/{quote_plus(category)}" if category else ""

    for mirror in MIRRORS:
        url = f"{mirror}{cat_route}/search/{quote_plus(query)}/1/"
        resp = safe_get(url)
        if resp is None or resp.status_code != 200:
            continue
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = _parse_rows(soup)
        if rows:
            out = [f"1337x results for '{query}' ({mirror}):"]
            for r in rows:
                out.append(f"- {r['title']}\n  URL: {r['url']}\n  "
                           f"Seeds: {r['seeds']}  Leech: {r['leech']}  Size: {r['size']}")
            # Titles/sizes are scraped from a third-party page: treat the listing as
            # untrusted data, keep our own NOTE outside it.
            listing = clean_untrusted("\n".join(out), 5800)
            return listing + "\n\nNOTE: metadata only."

    # Fallback: web search filtered by 1337x links
    raw = web_search.run({"query": f"1337x {query} torrent", "count": 10})
    kept = [ln for ln in raw.splitlines() if "1337x" in ln.lower() and "http" in ln.lower()]
    if kept:
        return ("1337x (via web search):\n" + "\n".join(kept) +
                "\n\nNOTE: mirrors blocked (Cloudflare).")
    return "1337x: no results or mirrors blocked."
