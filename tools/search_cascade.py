# =============================================================================
# tools/search_cascade.py - One-shot "try everything" search (smart ladder)
# -----------------------------------------------------------------------------
# The agent should not have to try engine after engine by hand. This tool runs a
# LADDER of free search strategies and returns the first that produces useful
# results, reporting what it tried:
#
#   1) web_search  (parallel free engines: DDG/Bing/Brave/Mojeek/Wikipedia)
#   2) if empty/noisy -> browser_search (real browser; the USER solves any CAPTCHA)
#
# Use it when a query is niche/technical and plain web_search looks weak. It NEVER
# fabricates: if every step fails it says so and tells the user how to help.
# All produced text is prompt-injection-guarded by the underlying tools.
# =============================================================================

from tools import web_search


SCHEMA = {
    "type": "function",
    "function": {
        "name": "smart_search",
        "description": (
            "Best-effort web search that tries multiple strategies automatically: "
            "first the free multi-engine web_search; if that returns nothing useful, "
            "it opens a REAL browser (browser_search) where the USER can solve any "
            "CAPTCHA. Returns the first useful result set and what was tried. Use for "
            "niche/technical queries where web_search alone may be weak."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "count": {"type": "integer", "description": "Max results (default 6)"},
                "try_browser": {"type": "boolean",
                                "description": "If web_search is weak, also try the real browser (default true)"},
            },
            "required": ["query"],
        },
    },
}


def _weak(text: str) -> bool:
    """Heuristic: does a web_search result look empty/useless?"""
    if not text:
        return True
    low = text.lower()
    return ("no relevant results" in low or low.startswith("no results")
            or "returned nothing" in low)


def run(args: dict) -> str:
    """Ladder search: web_search then browser_search, returning the first hit."""
    query = str(args.get("query", "")).strip()
    if not query:
        return "query is required."
    try:
        count = max(1, min(int(args.get("count", 6) or 6), 12))
    except Exception:
        count = 6
    try_browser = args.get("try_browser", True)
    if isinstance(try_browser, str):
        try_browser = try_browser.lower() not in ("false", "0", "no", "")

    steps = []

    # 1) Free multi-engine search.
    try:
        web = web_search.run({"query": query, "count": count})
    except Exception as e:
        web = f"(web_search error: {type(e).__name__})"
    steps.append(f"[1] web_search (multi-engine): {_first_line(web)}")
    if not _weak(web):
        return (f"Smart search results for '{query}' (via web_search):\n{web}\n\n"
                f"Ladder:\n" + "\n".join(steps))

    if not try_browser:
        return (f"web_search was weak for '{query}' and browser fallback is disabled.\n"
                f"{web}\n\nLadder:\n" + "\n".join(steps))

    # 2) Real browser (user solves CAPTCHA). Import lazily so Playwright stays optional.
    try:
        from tools.browser import search as browser_search
    except Exception as e:
        return (f"web_search was weak and browser_search could not load "
                f"({type(e).__name__}: {e}).\nLadder:\n" + "\n".join(steps))

    # Only ONE browser attempt to avoid repeated CAPTCHA waits. DDG's HTML result
    # page is the most parseable; if the user solves the challenge it returns hits.
    engine = "duckduckgo"
    try:
        res = browser_search.run({"query": query, "engine": engine, "count": count,
                                  "wait_seconds": 180})
    except Exception as e:
        res = f"(browser_search error: {type(e).__name__})"
    steps.append(f"[2] browser_search ({engine}): {_first_line(res)}")
    if _browser_useful(res):
        return (f"Smart search results for '{query}' (via browser_search/{engine}):\n"
                f"{res}\n\nLadder:\n" + "\n".join(steps))

    # Everything failed: be honest and tell the user how to help.
    return (f"All search steps were weak for '{query}'.\n\n"
            "Tried:\n" + "\n".join(f"  {s}" for s in steps) +
            "\n\nThe free engines and the browser did not return usable results. "
            "If a browser window opened and showed a CAPTCHA, solve it and re-run. "
            "Otherwise: (a) use open_browser_session(url) to load a known site and "
            "browse it directly, (b) run this query yourself and paste the result "
            "links here, or (c) simplify the query.")


def _first_line(text: str) -> str:
    line = (text or "").strip().splitlines()
    return (line[0][:90] if line else "(empty)")


def _browser_useful(text: str) -> bool:
    """A browser_search result is useful if it contains at least one URL line."""
    if not text:
        return False
    low = text.lower()
    if "could not parse" in low or "needs playwright" in low or "could not run" in low:
        return False
    return "URL:" in text and text.count("URL:") >= 1
