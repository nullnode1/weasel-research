# =============================================================================
# tools/web_search.py - General web search (multi-engine, relevance-filtered)
# -----------------------------------------------------------------------------
# Uses tools/search_engines/ (DuckDuckGo and Bing) via the
# registry, so a single engine failing (rate limit/block) does not kill the
# search. Results are ranked across engines before taking the top hits, and all
# returned text is treated as UNTRUSTED (prompt-injection guarded).
# =============================================================================

import re
from urllib.parse import unquote, urlsplit

from core.security import sanitize_text, clean_untrusted
from tools.search_engines import registry as search_registry


SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": ("Find candidate pages across free engines and rank their results together. "
                        "Put distinctive names in quotes to prioritize exact matches."),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query (use \"quotes\" for exact phrases)"},
                "count": {"type": "integer", "description": "Number of results (1-10)"},
                "engine": {"type": "string",
                           "enum": ["auto", *search_registry.names()],
                           "description": "Search engine ('auto' combines results from several)"},
            },
            "required": ["query"],
        },
    },
}


_SITE_SCOPE = re.compile(r'(?<!\S)site:(?:"([^"]+)"|(\S+))', re.IGNORECASE)
_FILE_SCOPE = re.compile(r'(?<!\S)(?:filetype|ext):(?:"[^"]+"|\S+)', re.IGNORECASE)
_WORD = re.compile(r"[^\W_]+")


def _words(text: str) -> list:
    # Match Turkish upper/lowercase names even when sources use different I forms.
    return _WORD.findall(text.casefold().replace("\u0307", "").replace("ı", "i"))


def search_host(value: str) -> str:
    """Normalize a site name supplied as a domain or URL."""
    value = value.strip()
    try:
        url = urlsplit(value if "://" in value or value.startswith("//") else "//" + value)
        host = (url.hostname or "").rstrip(".")
        if any(char.isspace() for char in host):
            return ""
        return host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        return ""


def _query_parts(query: str) -> tuple:
    query = query.replace("“", '"').replace("”", '"')
    domains = {search_host(quoted or bare) for quoted, bare in _SITE_SCOPE.findall(query)}
    domains.discard("")
    text = _FILE_SCOPE.sub(" ", _SITE_SCOPE.sub(" ", query))
    text = re.sub(r"\b(?:AND|OR|NOT)\b", " ", text)
    words = _words(text)
    terms = {word for word in words if len(word) > 1 or word.isdigit()} or set(words)
    phrases = {" ".join(_words(phrase)) for phrase in re.findall(r'"([^"]+)"', text)}
    phrases.discard("")
    return domains, terms, phrases


def _rank(item: dict, terms: set, phrases: set) -> tuple:
    """Prefer exact names and coverage; use engine order only to break ties."""
    title = _words(item.get("title") or "")
    snippet = _words(item.get("snippet") or "")
    url = _words(unquote(item.get("url") or ""))
    fields = [f" {' '.join(words)} " for words in (title, snippet, url)]
    return (
        sum(f" {phrase} " in fields[0] for phrase in phrases),
        sum(any(f" {phrase} " in field for field in fields) for phrase in phrases),
        len(terms.intersection(title + snippet + url)),
        len(terms.intersection(title)),
        len(terms.intersection(snippet)),
    )


def run(args: dict, *, domain: str = "") -> str:
    """Search the web across engines (parallel), keep relevant hits."""
    query = str(args.get("query", "")).strip()
    try:
        count = max(1, min(int(args.get("count", 5)), 10))
    except Exception:
        count = 5
    if not query:
        return "Query is empty."

    domains, terms, phrases = _query_parts(query)
    if domain:
        # search_site controls the scope even if the model includes another site:
        # operator in the query.
        domains = {domain}
        terms_query = _SITE_SCOPE.sub(" ", query).strip()
        query = f"site:{domain} {terms_query}".strip()

    # Old calls naming a removed engine fall back to auto.
    engine = search_registry.get(str(args.get("engine", "auto")))
    if engine is not None:
        raw, used = search_registry.search(query, count * 2, engine.NAME)
        blocks = [{"engine": used, "results": raw, "error": engine.last_error}]
    else:
        blocks = search_registry.search_many(query, count * 2)

    candidates = []
    diag = []                       # per-engine status, so failures are visible
    for block in blocks:
        results = block.get("results") or []
        name = block.get("engine", "?")
        if results:
            diag.append(f"{name}={len(results)}")
        else:
            diag.append(f"{name}=0({block.get('error') or 'blocked/empty'})")
        for r in results:
            u = (r.get("url") or "").strip()
            if not u:
                continue
            if domains:
                host = search_host(u)
                if not any(host == domain or host.endswith("." + domain) for domain in domains):
                    continue
            rank = _rank(r, terms, phrases)
            if not terms or any(rank):
                candidates.append((rank, name, r))

    merged = {}
    for _, name, result in sorted(candidates, key=lambda item: item[0], reverse=True):
        merged.setdefault(result["url"].strip(), (name, result))

    if not merged:
        return (f"No relevant results for: {query}\n"
                f"Engines: {', '.join(diag)}\n"
                "Free engines can be rate-limited or blocked (HTTP 202, 403, 429). "
                "Try a reworded query or another search method available in this mode.")

    final = list(merged.items())[:count]
    lines = [f"- {r['title']}\n  URL: {url}\n  {r['snippet']}" for url, (_, r) in final]
    engines_used = dict.fromkeys(name for _, (name, _) in final)
    note = f"(engines: {', '.join(engines_used) or 'none'}; {len(merged)} relevant)"
    body = sanitize_text("\n".join(lines), 6000)
    return clean_untrusted(body + "\n" + note, 6400)

