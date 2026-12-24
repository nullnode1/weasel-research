# =============================================================================
# tools/browser_search.py - Run a real search in the USER'S browser (free)
# -----------------------------------------------------------------------------
# When the free HTML search engines return poor results, the agent can run the
# query in a REAL, VISIBLE browser using the same human-in-the-loop
# bridge as browser_fetch. If a CAPTCHA appears, the USER solves it; then the
# result links are parsed and returned. Nothing is bypassed — a human proves they
# are human. All parsed text is UNTRUSTED and prompt-injection-guarded.
#
# Requires Playwright (optional). Without it, returns an install hint.
# =============================================================================

from urllib.parse import quote_plus, urljoin, urlsplit
from bs4 import BeautifulSoup
from core.security import is_safe_url, clean_untrusted
from tools.browser import fetch as browser_fetch
from tools.search_engines.bing import _decode_bing_url
from tools.search_engines.duckduckgo import _decode_ddg_url


SCHEMA = {
    "type": "function",
    "function": {
        "name": "browser_search",
        "description": (
            "Run a web search in a REAL visible browser (Google, Bing or DuckDuckGo) when the normal "
            "web_search returns poor results. The USER solves any CAPTCHA in the opened "
            "window; then result links are returned. Requires Playwright."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "engine": {"type": "string", "enum": ["google", "bing", "duckduckgo"],
                           "description": "Search site to open (default google)"},
                "count": {"type": "integer", "description": "Max results (default 8)"},
                "wait_seconds": {"type": "integer", "description": "Max seconds for manual solve (default 120)"},
            },
            "required": ["query"],
        },
    },
}


_SEARCH_URLS = {
    "google": "https://www.google.com/search?q={q}",
    "bing": "https://www.bing.com/search?q={q}",
    # html.duckduckgo.com is the non-JS result page (parseable); the JS app is not.
    "duckduckgo": "https://html.duckduckgo.com/html/?q={q}",
}

# Per-engine CSS selectors that point at the result anchors.
_RESULT_SELECTORS = {
    "duckduckgo": [".result .result__a", "a.result__a", "a.result-link"],
    "bing": ["li.b_algo h2 a", "h2 a"],
    "google": ["a h3", "div#search a h3", "a[href^='http'] h3"],
}
# Hosts that are navigation/ads, not real results.
_SKIP_DOMAINS = ("bing.com", "microsoft.com", "duckduckgo.com", "gstatic.com",
                 "googleusercontent.com", "w3.org")


def _result_url(href: str, engine: str) -> str:
    """Resolve a search result link before filtering out engine navigation."""
    if not href:
        return ""
    try:
        url = urljoin(_SEARCH_URLS[engine], href)
        if engine == "bing":
            url = _decode_bing_url(url)
        elif engine == "duckduckgo":
            url = _decode_ddg_url(url)
        parts = urlsplit(url)
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https") or not host:
        return ""
    if any(host == domain or host.endswith("." + domain) for domain in _SKIP_DOMAINS):
        return ""
    if ".google." in f".{host}" or ".yandex." in f".{host}":
        return ""
    return url


def _parse_results(html: str, engine: str, count: int) -> list:
    """Extract result links from a search results page HTML (multi-layout).

    Tries engine-specific selectors first (DDG result__a, Bing b_algo, Google
    h3-in-anchor), then a generic fallback of outbound anchors with longer text.
    """
    out, seen = [], set()
    soup = BeautifulSoup(html or "", "html.parser")

    def _add(title: str, url: str):
        title = " ".join((title or "").split())
        url = _result_url(url, engine)
        if not title or not url or url in seen:
            return
        seen.add(url)
        out.append(f"- {title}\n  URL: {url}")

    selectors = _RESULT_SELECTORS.get(engine, []) + ["a h3", "h2 a"]
    for sel in selectors:
        for a in soup.select(sel):
            # Some selectors hit the <h3>; climb to its anchor.
            node = a if a.name == "a" else a.find_parent("a")
            if not node:
                continue
            _add(node.get_text(" ", strip=True), node.get("href", ""))
            if len(out) >= count:
                return out
    if out:
        return out[:count]

    # Fallback: any outbound anchor with title-ish text.
    for a in soup.select("a[href^='http'], a[href^='//']"):
        txt = a.get_text(" ", strip=True)
        if len(txt) >= 15:
            _add(txt, a.get("href", ""))
        if len(out) >= count:
            break
    return out[:count]


def run(args: dict) -> str:
    """Search the web in a real visible browser (user solves CAPTCHA if any)."""
    query = str(args.get("query", "")).strip()
    if not query:
        return "query is required."
    engine = str(args.get("engine", "google")).strip().lower()
    if engine not in _SEARCH_URLS:
        engine = "google"
    try:
        count = max(1, min(int(args.get("count", 8) or 8), 15))
    except Exception:
        count = 8
    try:
        wait_seconds = max(15, min(int(args.get("wait_seconds", 120) or 120), 600))
    except Exception:
        wait_seconds = 120

    url = _SEARCH_URLS[engine].replace("{q}", quote_plus(query))
    ok, reason = is_safe_url(url)
    if not ok:
        return f"Blocked URL (SSRF guard): {reason}"

    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT

    try:
        res = browser_fetch._launch_and_read(url, wait_seconds)
    except Exception as e:
        return (f"browser_search failed ({type(e).__name__}: {e}). "
                "Ensure a display is available (on a server use xvfb-run).")

    if not res.get("ok"):
        return f"Could not run the search in a browser. {res.get('note', '')}"

    results = _parse_results(res.get("html", ""), engine, count)
    if not results:
        return (f"Opened {engine} for '{query}' but could not parse result links "
                "(page layout changed or still behind a challenge). Try web_search or "
                "paste the results here.")

    header = f"Browser search ({engine}) for '{query}':"
    return clean_untrusted(header + "\n" + "\n".join(results), 6000)
