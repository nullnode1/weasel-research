# =============================================================================
# tools/wikipedia.py - Wikipedia topic summary (multi-language, redirect-aware)
# -----------------------------------------------------------------------------
# The old version hit the REST "page/summary/{query}" endpoint, which needs an
# EXACT page title. A natural query like "Mustafa Kemal Atatürk" is a redirect (the
# real article is "Atatürk"), and Wikipedia's summary endpoint answered 404 — so the
# tool reported "not found" even though the article exists. Fix: resolve the query
# to a real title with MediaWiki's search + redirects, THEN read the intro extract.
# =============================================================================

from urllib.parse import quote, urlencode
from core.security import sanitize_text, clean_untrusted
from tools.common import fetch_json, arg


SCHEMA = {
    "type": "function",
    "function": {
        "name": "wikipedia",
        "description": (
            "Get a topic summary from Wikipedia. Resolves redirects and search "
            "matches (try the requested language, then English)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Topic or page title"},
                "lang": {"type": "string", "description": "Language code: en, tr, de, ..."},
            },
            "required": ["query"],
        },
    },
}


_LANGS = ("tr", "en", "de", "fr", "es", "it", "pt", "ru", "ja", "zh", "ar", "fa")


def _resolve_title(lang: str, query: str) -> str:
    """Find the real article title for a natural query (search + redirects).

    Returns "" when nothing matches. Uses MediaWiki's opensearch (prefix + near
    matches), which resolves things like "Mustafa Kemal Atatürk" -> "Mustafa Kemal
    Atatürk" (a redirect) or "Atatürk" depending on the wiki.
    """
    url = (f"https://{lang}.wikipedia.org/w/api.php?" + urlencode({
        "action": "opensearch", "search": query, "limit": 1,
        "namespace": 0, "format": "json",
    }))
    d, err = fetch_json(url)
    if not err and isinstance(d, list) and len(d) >= 2 and d[1]:
        return str(d[1][0])
    return ""


def _extract(lang: str, title: str):
    """Fetch the intro extract for an exact title; follows redirects. -> (title, text, page_url)"""
    url = (f"https://{lang}.wikipedia.org/w/api.php?" + urlencode({
        "action": "query", "titles": title, "redirects": 1,
        "prop": "extracts", "exintro": 1, "explaintext": 1,
        "format": "json", "formatversion": 2,
    }))
    d, err = fetch_json(url)
    if err or not isinstance(d, dict):
        return "", "", ""
    pages = (d.get("query") or {}).get("pages") or []
    if not isinstance(pages, list) or not pages:
        return "", "", ""
    page = pages[0]
    if page.get("missing"):
        return "", "", ""
    real_title = page.get("title") or title
    text = (page.get("extract") or "").strip()
    page_url = (f"https://{lang}.wikipedia.org/wiki/"
                f"{quote(real_title.replace(' ', '_'), safe='')}")
    return real_title, text, page_url


def _rest_summary(lang: str, title: str):
    """Fallback: REST summary for an exact title (covers wikis without the query API)."""
    # A URL path needs %20/underscores, not quote_plus's '+'.
    path_title = quote(title.replace(" ", "_"), safe="")
    d, err = fetch_json(
        f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{path_title}")
    if err or not isinstance(d, dict):
        return "", "", ""
    page = (d.get("content_urls") or {}).get("desktop", {}).get("page", "")
    return d.get("title", title), (d.get("extract") or "").strip(), page


def run(args: dict) -> str:
    """Get a Wikipedia summary, resolving redirects. Accepts query/lang (TR: sorgu/dil)."""
    query = str(arg(args, "query", "sorgu")).strip()
    lang = str(arg(args, "lang", "dil", default="en")).lower()
    if lang not in _LANGS:
        lang = "en"
    if not query:
        return "Query is empty."

    tried = []
    for try_lang in dict.fromkeys((lang, "en")):
        # 1) Resolve the query to a real title (handles redirects / partial names).
        title = _resolve_title(try_lang, query) or query
        real, text, url = _extract(try_lang, title)
        if not text:
            real, text, url = _rest_summary(try_lang, title)
        if text:
            title_block = clean_untrusted(sanitize_text(real, 300), 400) if real else ""
            return (f"{title_block}\nURL: {url}\n\n"
                    f"{clean_untrusted(text, 2800)}")
        tried.append(try_lang)

    return (f"Wikipedia: '{query}' not found (tried: {', '.join(tried)}). "
            "Try a shorter or exact page title.")
