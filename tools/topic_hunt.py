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


# Sites to sweep for the same topic (forums + communities).
# Covers many forum engines: Discourse, XenForo, vBulletin, MyBB, phpBB, and large
# general communities. Every entry is a PUBLIC, well-known site — this is a list of
# places to look, not a list of people or pages to target.
#
# Keep it geographically balanced on purpose: the project ships 50 UI languages,
# so an English/Turkish-only sweep would quietly bias every result toward those two
# audiences. Add a site when it is a major public community in a language we ship.
SITE_SWEEP = [
    # Global (English)
    "reddit.com", "stackoverflow.com", "news.ycombinator.com", "lobste.rs",
    "discourse.org", "quora.com", "dev.to", "medium.com",
    # Turkish
    "eksisozluk.com", "donanimhaber.com", "technopat.net", "uludagsozluk.com",
    "r10.net", "forum.ubuntu-tr.net",
    # Spanish / Portuguese
    "forocoches.com", "mundodvd.com", "clubedohardware.com.br",
    # German
    "gutefrage.net", "computerbase.de", "heise.de",
    # French
    "jeuxvideo.com", "commentcamarche.net",
    # Japanese / Chinese / Korean
    "5ch.net", "zhihu.com", "tieba.baidu.com", "clien.net",
    # Russian / Arabic-community sites
    "habr.com", "3dnews.ru", "arabdict.com",
    # Code hosting
    "github.com", "gitlab.com",
    # Forum software project sites (their own communities)
    "xenforo.com", "vbulletin.com", "mybb.com", "phpbb.com",
]


def _one(query: str) -> str:
    """Run a single web_search and return its raw text."""
    return web_search.run({"query": query, "count": 6})


def _balanced_sweep(limit: int = 12) -> list:
    """Pick an evenly spread subset of SITE_SWEEP across all regions.

    Taking ``SITE_SWEEP[:10]`` only ever queried the first English/Turkish
    entries, so the Spanish/German/French/Asian/Russian communities the list was
    built to cover were silently never searched. Even sampling keeps the number
    of queries bounded while touching every region.
    """
    n = len(SITE_SWEEP)
    if n <= limit:
        return list(SITE_SWEEP)
    if limit <= 1:
        return [SITE_SWEEP[0]]
    step = (n - 1) / (limit - 1)
    return [SITE_SWEEP[round(i * step)] for i in range(limit)]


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

    # 2) site-restricted sweeps (balanced sample across all regions)
    for domain in _balanced_sweep():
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
