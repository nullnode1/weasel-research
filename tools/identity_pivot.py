# =============================================================================
# tools/identity_pivot.py - Pivot from a clue to new leads (smart research)
# -----------------------------------------------------------------------------
# When a person/thing is NOT found by the obvious name/username, this tool
# derives NEW search keys from a clue and searches them:
#   kind=project  -> "<project>" contributors / author / github
#   kind=username -> handle variants, "@handle", handle + github/forum
#   kind=person   -> "Full Name" github/linkedin/forum, slugified handle
#   kind=email    -> local-part handle searches
#   kind=url/link -> link:URL, host, slug searches
#   kind=topic    -> "<title>" forum/reddit/github
# Query generation lives in tools/pivot_strategies.py (data-driven). This tool
# runs them in parallel, de-dupes results, and returns compact leads.
# =============================================================================

from concurrent.futures import ThreadPoolExecutor
from core.security import sanitize_text
from tools import web_search
from tools import pivot_strategies


SCHEMA = {
    "type": "function",
    "function": {
        "name": "identity_pivot",
        "description": (
            "Smart fallback search: when a person/item is not found by its name/"
            "username, derive NEW search keys from a clue and search them. "
            "kind=person|username|project|repo|topic|title|thread|email|url|link. "
            "Example: kind=project value='Gocat' finds its authors/contributors."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "kind": {"type": "string",
                         "description": "Clue type: person, username, project, repo, topic, title, thread, email, url, link"},
                "value": {"type": "string", "description": "The clue itself (name, handle, project, title, email, URL)"},
                "extra": {"type": "string", "description": "Optional extra keyword (e.g. a place, tech, or username)"},
                "max_queries": {"type": "integer", "description": "Max derived queries to run (default 6)"},
            },
            "required": ["value"],
        },
    },
}


def _run_one(query: str) -> str:
    try:
        return web_search.run({"query": query, "count": 4})
    except Exception as e:
        return f"(search failed: {type(e).__name__})"


def run(args: dict) -> str:
    """Derive search keys from a clue and search them for new leads."""
    value = str(args.get("value", "")).strip()
    if not value:
        return "value is required."
    kind = str(args.get("kind", "person")).strip().lower()
    extra = str(args.get("extra", "")).strip()
    try:
        max_q = max(1, min(int(args.get("max_queries", 6) or 6), 10))
    except Exception:
        max_q = 6

    queries = pivot_strategies.generate(kind, value, extra)[:max_q]
    if not queries:
        return f"Could not derive search keys from '{value}'."

    results = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for q, res in zip(queries, pool.map(_run_one, queries)):
            if "No results" in res or "No relevant results" in res:
                continue
            results.append(f"### {q}\n{res}")

    out = [f"Identity pivot (kind={kind}, value='{value}'):",
           f"Ran {len(queries)} derived queries.\n"]
    if not results:
        out.append("No new leads found. Try a different 'kind' or add 'extra' "
                   "(e.g. a tech, place, or known username).")
    else:
        out.append("\n\n".join(results))
    out.append("\nTIP: treat these as LEADS — open the promising ones and confirm "
               "with compare_profiles / account_correlate before asserting identity.")
    return sanitize_text("\n".join(out), 8000)
