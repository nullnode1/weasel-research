# =============================================================================
# tools/file_search.py - Search files online: GitHub, Internet Archive, web
# =============================================================================

import json
from urllib.parse import quote_plus
from core.security import sanitize_text
from tools.common import safe_get
from tools import web_search


SCHEMA = {
    "type": "function",
    "function": {
        "name": "file_search",
        "description": "Search files online via GitHub, Internet Archive and web (filetype:).",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "File name or topic"},
                "ext": {"type": "string", "description": "Optional extension: pdf, py, mp4, ..."},
                "source": {"type": "string", "enum": ["github", "archive", "web", "all"]},
            },
            "required": ["query"],
        },
    },
}


def _github_code(query: str) -> str:
    url = f"https://api.github.com/search/repositories?q={quote_plus(query)}&per_page=5"
    resp = safe_get(url, headers={"Accept": "application/vnd.github+json"})
    if resp is None or resp.status_code != 200:
        return "GitHub: no result."
    try:
        data = json.loads(resp.text)
    except Exception:
        return "GitHub: bad response."
    out = ["GitHub repositories:"]
    for item in data.get("items", [])[:5]:
        out.append(f"- {item.get('full_name')}  ({item.get('html_url')})  stars {item.get('stargazers_count',0)}")
    return "\n".join(out)


def _archive(query: str) -> str:
    url = (f"https://archive.org/advancedsearch.php?q={quote_plus(query)}"
           f"&fl[]=identifier&fl[]=title&fl[]=mediatype&rows=5&output=json")
    resp = safe_get(url)
    if resp is None or resp.status_code != 200:
        return "Archive: no result."
    try:
        docs = json.loads(resp.text).get("response", {}).get("docs", [])
    except Exception:
        return "Archive: bad response."
    out = ["Internet Archive:"]
    for d in docs[:5]:
        out.append(f"- {d.get('title','(no title)')} [{d.get('mediatype','')}]  https://archive.org/details/{d.get('identifier','')}")
    return "\n".join(out)


def _web(query: str, ext: str) -> str:
    q = f"{query} {ext} file" if ext else query
    raw = web_search.run({"query": q, "count": 8})
    if ext:
        kept = [ln for ln in raw.splitlines() if f".{ext}" in ln.lower() or "url:" in ln.lower()]
        if any(f".{ext}" in ln.lower() for ln in kept):
            return "Web:\n" + "\n".join(kept)
        return f"Web (no exact .{ext} filter):\n" + raw
    return "Web:\n" + raw


def run(args: dict) -> str:
    """Search files. Accepts query/ext/source (TR fallback: sorgu/dosya_tipi/kaynak)."""
    query = str(args.get("query") or args.get("sorgu") or "").strip()
    ext = str(args.get("ext") or args.get("dosya_tipi") or "").strip().lstrip(".")
    source = str(args.get("source") or args.get("kaynak") or "all").lower()
    if not query:
        return "Query is empty."

    blocks = [f"File search for '{query}' (type: {ext or 'any'}, source: {source})\n"]
    if source in ("github", "all"):
        blocks.append(_github_code(query))
    if source in ("archive", "all"):
        blocks.append(_archive(query))
    if source in ("web", "all"):
        blocks.append(_web(query, ext))
    return sanitize_text("\n\n".join(blocks), 7000)
