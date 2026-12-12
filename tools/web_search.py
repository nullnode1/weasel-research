# =============================================================================
# tools/web_search.py - General web search (multi-engine, relevance-filtered)
# -----------------------------------------------------------------------------
# Uses tools/search_engines/ (DuckDuckGo, Bing, Brave, Mojeek, Wikipedia) via the
# registry, so a single engine failing (rate limit/block) does not kill the
# search. Results are relevance-FILTERED so unrelated hits are dropped, and all
# returned text is treated as UNTRUSTED (prompt-injection guarded).
# =============================================================================

import re
from core.security import sanitize_text, clean_untrusted
from tools.search_engines import registry as search_registry


SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": ("Search the web across multiple free engines (auto-fallback). "
                        "Results are relevance-filtered so unrelated hits are dropped. "
                        "Use exact phrases in quotes for people/topics."),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query (use \"quotes\" for exact phrases)"},
                "count": {"type": "integer", "description": "Number of results (1-10)"},
                "engine": {"type": "string",
                           "enum": ["auto", "ddg", "bing", "brave", "mojeek", "wikipedia"],
                           "description": "Search engine ('auto' tries several in order)"},
            },
            "required": ["query"],
        },
    },
}


def _terms(query: str) -> list:
    """Extract meaningful search terms (strip quotes, site:, OR, etc.)."""
    q = query.lower()
    phrases = re.findall(r'"([^"]+)"', q)
    stripped = re.sub(r'"[^"]+"', " ", q)
    stripped = re.sub(r'\b(site|or|and|not)\b:?', " ", stripped)
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9._-]{2,}", stripped)]
    return phrases + words


def _relevant(item: dict, terms: list) -> bool:
    """True if the result mentions the query at all (lenient on purpose).

    Free engines return many near-hits whose snippet/URL contains only PART of a
    long query (e.g. just "freebsd" or "es8336"). Being too strict throws those
    away. So: keep a result if ANY meaningful term appears; only drop results
    when none of the query terms appear anywhere in title/snippet/url.
    """
    if not terms:
        return True
    hay = (item.get("title", "") + " " + item.get("snippet", "") + " " + item.get("url", "")).lower()
    return any(t in hay for t in terms)


def run(args: dict) -> str:
    """Search the web across engines (parallel), keep relevant hits."""
    query = str(args.get("query", "")).strip()
    engine = str(args.get("engine", "auto")).lower()
    try:
        count = max(1, min(int(args.get("count", 5)), 10))
    except Exception:
        count = 5
    if not query:
        return "Query is empty."

    terms = _terms(query)

    # Single engine requested: use it only. Otherwise run ALL engines in parallel
    # and merge — one noisy engine (e.g. Bing spam) can't hijack the result set,
    # because irrelevant hits are filtered out below.
    if engine and engine != "auto":
        raw, used = search_registry.search(query, count * 2, engine)
        inst = search_registry.get(engine)
        err = getattr(inst, "last_error", "") if inst else ""
        blocks = [{"engine": used or engine, "results": raw, "error": err}]
    else:
        blocks = search_registry.search_many(query, count * 2)

    merged, seen, engines_used = [], set(), []
    diag = []                       # per-engine status, so failures are visible
    for block in blocks:
        results = block.get("results") or []
        name = block.get("engine", "?")
        if results:
            engines_used.append(name)
            diag.append(f"{name}={len(results)}")
        else:
            diag.append(f"{name}=0({block.get('error') or 'blocked/empty'})")
        for r in results:
            u = (r.get("url") or "").strip()
            if not u or u in seen:
                continue
            if not _relevant(r, terms):
                continue            # drop spam / unrelated (e.g. "Lidl" ads)
            seen.add(u)
            merged.append(r)

    if not merged:
        return (f"No relevant results for: {query}\n"
                f"Engines: {', '.join(diag)}\n"
                "Free engines are often rate-limited/blocked (HTTP 202 'anomaly', "
                "403, 429). Options: retry in a minute, use browser_search / "
                "browser_fetch / browser_search (real browser, YOU solve any CAPTCHA), or give "
                "a direct URL.")

    final = merged[:count]
    lines = [f"- {r['title']}\n  URL: {r['url']}\n  {r['snippet']}" for r in final]
    note = f"(engines: {', '.join(engines_used) or 'none'}; {len(merged)} relevant)"
    body = sanitize_text("\n".join(lines), 6000)
    return clean_untrusted(body + "\n" + note, 6400)

