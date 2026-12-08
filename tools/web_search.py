# =============================================================================
# tools/web_search.py - General web search with relevance filtering
# -----------------------------------------------------------------------------
# Searches DuckDuckGo + Bing, then FILTERS results: a hit only counts if its
# title/snippet/URL actually contains the query's key terms. This kills the
# "ClassDojo / Lidl / Singapore Airlines" noise the engines sometimes return.
# =============================================================================

import base64
import re
from urllib.parse import urlencode, urlparse, parse_qs
from bs4 import BeautifulSoup
from core.security import sanitize_text
from tools.common import safe_get


SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web. Results are relevance-filtered so unrelated hits are dropped. Use exact phrases in quotes for people/topics.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query (use \"quotes\" for exact phrases)"},
                "count": {"type": "integer", "description": "Number of results (1-10)"},
                "engine": {"type": "string", "enum": ["auto", "bing", "ddg"], "description": "Search engine"},
            },
            "required": ["query"],
        },
    },
}


def _decode_bing_url(href: str) -> str:
    """Decode a Bing redirect URL to the real address."""
    try:
        if "bing.com/ck/a" not in href:
            return href
        qs = parse_qs(urlparse(href).query)
        u = qs.get("u", [""])[0]
        if u.startswith("a1"):
            raw = u[2:] + "=" * (-len(u[2:]) % 4)
            return base64.urlsafe_b64decode(raw).decode("utf-8", "ignore")
    except Exception:
        pass
    return href


def _ddg(query: str, count: int) -> list:
    """DuckDuckGo HTML search (POST). Returns list of dicts."""
    resp = safe_get("https://html.duckduckgo.com/html/", method="POST", data={"q": query})
    out = []
    if resp is not None and resp.status_code == 200:
        soup = BeautifulSoup(resp.text, "html.parser")
        for block in soup.select(".result")[:count]:
            a = block.select_one(".result__a")
            s = block.select_one(".result__snippet")
            if not a:
                continue
            out.append({
                "title": a.get_text(strip=True),
                "url": a.get("href", ""),
                "snippet": s.get_text(strip=True) if s else "",
            })
    if not out:
        resp = safe_get("https://lite.duckduckgo.com/lite/", method="POST", data={"q": query})
        if resp is not None and resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            for a in soup.select("a.result-link")[:count]:
                if a.get_text(strip=True) and a.get("href"):
                    out.append({"title": a.get_text(strip=True), "url": a.get("href"), "snippet": ""})
    return out


def _bing(query: str, count: int) -> list:
    """Bing HTML search. Returns list of dicts."""
    url = "https://www.bing.com/search?" + urlencode({"q": query, "count": count})
    resp = safe_get(url)
    out = []
    if resp is not None and resp.status_code == 200:
        soup = BeautifulSoup(resp.text, "html.parser")
        for li in soup.select("li.b_algo")[:count]:
            a = li.select_one("h2 a")
            p = li.select_one("p")
            if not a:
                continue
            out.append({
                "title": a.get_text(strip=True),
                "url": _decode_bing_url(a.get("href", "")),
                "snippet": p.get_text(strip=True) if p else "",
            })
    return out


def _terms(query: str) -> list:
    """Extract meaningful search terms (strip quotes, site:, OR, etc.)."""
    q = query.lower()
    # keep quoted phrases as single terms
    phrases = re.findall(r'"([^"]+)"', q)
    stripped = re.sub(r'"[^"]+"', " ", q)
    stripped = re.sub(r'\b(site|or|and|not)\b:?', " ", stripped)
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9._-]{2,}", stripped)]
    return phrases + words


def _relevant(item: dict, terms: list) -> bool:
    """True if the result actually mentions at least one key term."""
    if not terms:
        return True
    hay = (item.get("title", "") + " " + item.get("snippet", "") + " " + item.get("url", "")).lower()
    return any(t in hay for t in terms)


def run(args: dict) -> str:
    """Search the web with relevance filtering."""
    query = str(args.get("query", "")).strip()
    engine = str(args.get("engine", "auto")).lower()
    try:
        count = max(1, min(int(args.get("count", 5)), 10))
    except Exception:
        count = 5
    if not query:
        return "Query is empty."

    # Gather more than needed, then filter for relevance
    raw = []
    if engine == "bing":
        raw = _bing(query, count * 2)
    elif engine == "ddg":
        raw = _ddg(query, count * 2)
    else:
        raw = _ddg(query, count * 2) or _bing(query, count * 2)

    terms = _terms(query)
    relevant = [r for r in raw if _relevant(r, terms)]
    dropped = len(raw) - len(relevant)
    final = relevant[:count]

    if not final:
        if raw:
            return (f"No relevant results for: {query}\n"
                    f"(dropped {dropped} unrelated hits — engines returned noise; try a different query)")
        return f"No results for: {query}"

    lines = []
    for r in final:
        lines.append(f"- {r['title']}\n  URL: {r['url']}\n  {r['snippet']}")
    note = f"(+{dropped} unrelated dropped)" if dropped > 0 else ""
    return sanitize_text("\n".join(lines), 6000) + ("\n" + note if note else "")
