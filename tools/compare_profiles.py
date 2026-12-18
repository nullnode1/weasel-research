# =============================================================================
# tools/compare_profiles.py - Compare two profiles to decide if they're the same person
# -----------------------------------------------------------------------------
# Reads up to two profile URLs, extracts name/bio/links text, and computes a
# simple overlap score (shared tokens) + shared domains/links. Helps separate
# "same username, different people" from "same person on two sites".
# =============================================================================

import re
from urllib.parse import urlparse
from core.security import sanitize_text, clean_untrusted
from tools.common import fetch_text, html_to_text


SCHEMA = {
    "type": "function",
    "function": {
        "name": "compare_profiles",
        "description": "Compare two profile pages (name/bio/links) to estimate whether they belong to the same person.",
        "parameters": {
            "type": "object",
            "properties": {
                "url_a": {"type": "string", "description": "First profile URL"},
                "url_b": {"type": "string", "description": "Second profile URL"},
            },
            "required": ["url_a", "url_b"],
        },
    },
}


_STOP = set("""the and for with your you from this that have has are was were http https com www
profile user account home about contact blog page site not but all can will say said their them
they its our out one two new more most like follow followers following bio name login sign""".split())


def _profile_text(url: str) -> dict:
    """Fetch a profile and extract title + main text + outbound link hosts."""
    html, err = fetch_text(url)
    if err:
        return {"ok": False, "url": url, "text": "", "links": set(), "title": ""}
    title, text = html_to_text(html)
    text = text.lower()
    # collect link hosts via a light regex on raw HTML
    hosts = set()
    for m in re.findall(r'https?://([^/"\'\s]+)', html[:200000]):
        h = m.lower().replace("www.", "")
        if h and "github" not in h and "twitter" not in h and "facebook" not in h:
            hosts.add(h)
    return {"ok": True, "url": url, "text": text, "links": hosts, "title": title}


def _tokens(text: str) -> set:
    words = re.findall(r"[a-z0-9][a-z0-9._-]{2,}", text)
    return {w for w in words if w not in _STOP and len(w) > 2}


def run(args: dict) -> str:
    """Compare two profiles."""
    ua = str(args.get("url_a", "")).strip()
    ub = str(args.get("url_b", "")).strip()
    if not ua or not ub:
        return "Both url_a and url_b are required."

    a = _profile_text(ua)
    b = _profile_text(ub)
    problems = []
    if not a["ok"]:
        problems.append(f"Could not read: {ua}")
    if not b["ok"]:
        problems.append(f"Could not read: {ub}")
    if problems:
        return "\n".join(problems) + "\n(bot wall / 403 — cannot compare reliably)"

    ta, tb = _tokens(a["text"]), _tokens(b["text"])
    common = ta & tb
    # ignore very generic tokens by requiring length or rarity
    meaningful = sorted({w for w in common if len(w) >= 4})
    jaccard = (len(ta & tb) / len(ta | tb)) if (ta | tb) else 0

    shared_links = (a["links"] & b["links"])
    own_hosts = {h for h in (urlparse(ua).hostname, urlparse(ub).hostname) if h}
    shared_links = {h for h in shared_links if not any(h.endswith(x) for x in own_hosts)}

    # score
    score = 0
    if meaningful:
        score += min(50, len(meaningful) * 4)
    if jaccard > 0.15:
        score += 25
    if shared_links:
        score += min(25, len(shared_links) * 10)

    verdict = ("LIKELY SAME" if score >= 55 else
               "POSSIBLY SAME" if score >= 30 else
               "LIKELY DIFFERENT")

    title_a = clean_untrusted(sanitize_text(a["title"][:120], 120), 220) if a["title"] else ""
    title_b = clean_untrusted(sanitize_text(b["title"][:120], 120), 220) if b["title"] else ""
    out = [
        f"Compare profiles:",
        f"- A: {ua}\n  {title_a}",
        f"- B: {ub}\n  {title_b}",
        f"\nShared keywords ({len(meaningful)}): " + (", ".join(meaningful[:25]) or "(none)"),
        f"Text overlap (Jaccard): {jaccard:.2f}",
        f"Shared outbound domains: " + (", ".join(sorted(shared_links)) or "(none)"),
        f"\nVerdict: {verdict} (score {score}/100)",
        "NOTE: heuristic only — confirm by eye on shared links/name.",
    ]
    return sanitize_text("\n".join(out), 4000)
