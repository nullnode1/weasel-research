# =============================================================================
# tools/file_search.py - Search files online: GitHub, Internet Archive, web
# =============================================================================

import json
from urllib.parse import quote_plus
from core.security import clean_untrusted, sanitize_tool_result
from tools.common import safe_get
from tools import web_search
from tools.common import arg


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
    return clean_untrusted("\n".join(out))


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
    return clean_untrusted("\n".join(out))


def _web(query: str, ext: str) -> str:
    """Web search, filtered by extension when one is given.

    web_search returns blocks shaped as:
        - Title
          URL: https://...
          snippet
    An extension filter therefore has to consider the WHOLE block: matching the
    extension against individual lines dropped the "  URL:" lines, which the old
    code treated as an automatic match (``"url:" in ln.lower()``) — so a diff that
    kept nothing but URLs still looked like a hit.
    """
    q = f"{query} filetype:{ext}" if ext else query
    raw = web_search.run({"query": q, "count": 10})
    if not ext:
        return "Web:\n" + raw

    # Split into per-result blocks ("- " starts a new one) and keep blocks that
    # mention the extension anywhere (title, URL or snippet).
    blocks, current = [], []
    for line in raw.splitlines():
        if line.startswith("- ") and current:
            blocks.append(current)
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(current)

    hits = [b for b in blocks if f".{ext}".lower() in "\n".join(b).lower()]
    if hits:
        matched = "\n".join(line for block in hits for line in block
                            if line not in ("<untrusted>", "</untrusted>"))
        return f"Web (.{ext} matches):\n" + clean_untrusted(matched)
    # Be explicit: the engine may have ignored filetype:, so the caller knows the
    # extension filter did not apply rather than assuming there were no results.
    return f"Web (no exact .{ext} match; showing unfiltered results):\n{raw}"


def run(args: dict) -> str:
    """Search files. Accepts query/ext/source (TR fallback: sorgu/dosya_tipi/kaynak)."""
    query = str(arg(args, "query", "sorgu")).strip()
    ext = str(arg(args, "ext", "dosya_tipi")).strip().lstrip(".")
    source = str(arg(args, "source", "kaynak", default="all")).lower()
    if not query:
        return "Query is empty."

    blocks = [f"File search for '{query}' (type: {ext or 'any'}, source: {source})\n"]
    if source in ("github", "all"):
        blocks.append(_github_code(query))
    if source in ("archive", "all"):
        blocks.append(_archive(query))
    if source in ("web", "all"):
        blocks.append(_web(query, ext))
    return sanitize_tool_result("\n\n".join(blocks), 7000)
