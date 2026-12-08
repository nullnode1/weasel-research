# =============================================================================
# tools/topic_hunt.py - Find where a topic/title/quote appears across the web
# -----------------------------------------------------------------------------
# Given a title or a distinctive phrase, searches many engines + specific sites
# (forums, Discourse, Reddit, news) to find OTHER sites that host the same topic.
# Great for "who else opened a thread about X" and cross-source verification.
# =============================================================================

from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor
from core.security import sanitize_text
from tools import web_search


SCHEMA = {
    "type": "function",
    "function": {
        "name": "topic_hunt",
        "description": "Search a title/distinctive phrase across the web AND specific forums/sites to find other pages or sites discussing the same topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "phrase": {"type": "string", "description": "The title or a distinctive phrase to hunt for"},
                "extra": {"type": "string", "description": "Optional extra keyword (e.g. a username or product)"},
            },
            "required": ["phrase"],
        },
    },
}


# Sites to sweep for the same topic (forums + communities)
SITE_SWEEP = [
    "reddit.com", "stackoverflow.com", "news.ycombinator.com", "lobste.rs",
    "discourse.org", "quora.com", "dev.to", "medium.com", "medium.com",
    "eksisozluk.com", "donanimhaber.com", "technopat.net", "uludagsozluk.com",
    "r10.net", "github.com", "gitlab.com", "forum.ubuntu-tr.net",
]


def _one(query: str) -> str:
    """Run a single web_search and return its raw text."""
    return web_search.run({"query": query, "count": 6})


def run(args: dict) -> str:
    """Hunt a phrase across many sites."""
    phrase = str(args.get("phrase", "")).strip()
    extra = str(args.get("extra", "")).strip()
    if not phrase:
        return "Phrase is empty."

    base_q = f'"{phrase}"' + (f" {extra}" if extra else "")
    queries = []

    # 1) Broad exact-phrase searches on different engines
    queries.append((base_q, "bing"))
    queries.append((base_q, "ddg"))
    if extra:
        queries.append((f'"{phrase}" "{extra}"', "bing"))

    # 2) site-restricted sweeps (only a subset likely to matter)
    for domain in SITE_SWEEP[:10]:
        queries.append((f"site:{domain} {phrase} {extra}".strip(), "bing"))

    def job(qe):
        q, engine = qe
        try:
            res = web_search.run({"query": q, "count": 5, "engine": engine})
        except Exception:
            res = ""
        return q, res

    blocks = []
    seen_urls = set()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for q, res in pool.map(job, queries):
            if "No results" in res or "No relevant results" in res or not res.strip():
                continue
            # Dedup by URL line
            keep = []
            for line in res.splitlines():
                if line.strip().startswith("URL:"):
                    u = line.strip()
                    if u in seen_urls:
                        continue
                    seen_urls.add(u)
                keep.append(line)
            if any("URL:" in ln for ln in keep):
                blocks.append(f"### {q}\n" + "\n".join(keep))

    if not blocks:
        return (f"No page found containing the exact phrase: {phrase}\n"
                "The topic may be unindexed or behind a login/Cloudflare wall.")

    out = [f"Pages/other sites matching '{phrase}':\n"] + blocks
    return sanitize_text("\n\n".join(out), 8000)
