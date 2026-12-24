# =============================================================================
# tools/search_cascade.py - One-shot "try everything" search (smart ladder)
# -----------------------------------------------------------------------------
# The agent should not have to try engine after engine by hand. This tool runs a
# LADDER of free search strategies and returns the first that produces useful
# results, reporting what it tried:
#
#   1) web_search  (DuckDuckGo and Bing in parallel)
#   2) if empty/noisy -> browser_search (real browser; the USER solves any CAPTCHA)
#
# Use it as the first search for a niche query likely to need a browser. It NEVER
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
            "CAPTCHA. Use as the first search for niche queries. If you already ran "
            "web_search for the same query, call browser_search directly instead."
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
    if _has_result_url(web):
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
    if _has_result_url(res):
        return (f"Smart search results for '{query}' (via browser_search/{engine}):\n"
                f"{res}\n\nLadder:\n" + "\n".join(steps))

    # Everything failed: be honest and tell the user how to help.
    return (f"All search steps were weak for '{query}'.\n\n"
            "Tried:\n" + "\n".join(f"  {s}" for s in steps) +
            "\n\nThe free engines and the browser did not return usable results. "
            "If a browser window opened and showed a CAPTCHA, solve it and re-run. "
            "Otherwise: (a) read the known page directly with browser_fetch(url) "
            "in a real browser, (b) run this query yourself and paste the result "
            "links here, or (c) simplify the query.")


def _first_line(text: str) -> str:
    line = (text or "").strip().splitlines()
    return (line[0][:90] if line else "(empty)")


def _has_result_url(text: str) -> bool:
    """Both search tools use a dedicated URL line for each result."""
    return any(line.lstrip().startswith(("URL: https://", "URL: http://"))
               for line in (text or "").splitlines())
