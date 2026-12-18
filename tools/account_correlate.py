# =============================================================================
# tools/account_correlate.py - Find & score accounts related to a person
# -----------------------------------------------------------------------------
# Goes beyond "does this exact username exist?". Given a username plus optional
# identity clues (real name, bio terms, links), it:
#   1. Checks the username on real-JSON-API platforms (verified data).
#   2. Pulls each found profile's name / bio / links.
#   3. Scores how strongly each account matches the target using
#      tools/similarity.py -> a 0-100 similarity percentage.
# This surfaces side accounts / aliases and ranks them, instead of only the
# literal username. Public data only; matches are probabilistic.
# =============================================================================

import json
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor
from core.security import sanitize_text
from tools.common import safe_get
from tools import similarity


SCHEMA = {
    "type": "function",
    "function": {
        "name": "account_correlate",
        "description": (
            "Find accounts tied to a person beyond the exact username. Checks "
            "real-API platforms, reads name/bio/links, and returns each account "
            "with a 0-100 similarity percentage (side accounts / aliases). "
            "Provide clues (real name, bio terms) for better matching."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "username": {"type": "string", "description": "Primary username/handle"},
                "name": {"type": "string", "description": "Optional real/display name"},
                "clues": {"type": "string",
                          "description": "Optional bio keywords, links, or distinctive phrases to match against"},
                "threshold": {"type": "integer",
                              "description": "Only show accounts at/above this percent (default 0 = all)"},
            },
            "required": ["username"],
        },
    },
}


# Platforms whose profile can be read from a public JSON API (verified data):
# name -> (profile_url_template, api_url_template, field extractor)
# Each extractor returns {"name", "bio", "links"} from the parsed JSON dict.
def _extract_github(d):
    return {"name": d.get("name") or d.get("login") or "",
            "bio": d.get("bio") or "",
            "links": [x for x in (d.get("blog"), d.get("company"), d.get("twitter_username")) if x]}


def _extract_gitlab(d):
    return {"name": d.get("name") or d.get("username") or "",
            "bio": d.get("bio") or "",
            "links": [x for x in (d.get("web_url"),) if x]}


def _extract_dockerhub(d):
    return {"name": d.get("full_name") or d.get("username") or "",
            "bio": d.get("location") or "",
            "links": [x for x in (d.get("company"), d.get("profile_url")) if x]}


def _extract_huggingface(d):
    return {"name": d.get("fullname") or d.get("name") or "",
            "bio": d.get("bio") or "",
            "links": [x for x in (d.get("website"),) if x]}


def _extract_bluesky(d):
    return {"name": d.get("displayName") or d.get("handle") or "",
            "bio": d.get("description") or "",
            "links": []}


def _extract_npm(d):
    return {"name": d.get("name") or "", "bio": "", "links": []}


PROVIDERS = {
    "GitHub": ("https://github.com/{u}",
               "https://api.github.com/users/{u}", _extract_github),
    "GitLab": ("https://gitlab.com/{u}",
               "https://gitlab.com/api/v4/users?username={u}", _extract_gitlab),
    "Docker Hub": ("https://hub.docker.com/u/{u}",
                   "https://hub.docker.com/v2/users/{u}/", _extract_dockerhub),
    "Hugging Face": ("https://huggingface.co/{u}",
                     "https://huggingface.co/api/users/{u}/overview", _extract_huggingface),
    "Bluesky": ("https://bsky.app/profile/{u}",
                "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={u}", _extract_bluesky),
    "npm": ("https://www.npmjs.com/~{u}",
            "https://registry.npmjs.org/-/user/org.couchdb.user:{u}", _extract_npm),
}


def _bluesky_handle(u: str) -> str:
    return u if "." in u else f"{u}.bsky.social"


def _fetch_profile(name: str, provider: tuple, uname: str) -> dict:
    """Fetch one platform profile; return {platform,url,found,name,bio,links}."""
    prof_tmpl, api_tmpl, extract = provider
    api_u = _bluesky_handle(uname) if name == "Bluesky" else uname
    url = prof_tmpl.replace("{u}", uname)
    result = {"platform": name, "url": url, "found": False,
              "name": "", "bio": "", "links": [], "note": ""}
    diag = {}
    resp = safe_get(api_tmpl.replace("{u}", quote_plus(api_u)),
                    headers={"Accept": "application/json"}, diag=diag)
    if resp is None:
        result["note"] = f"no response ({diag.get('error', 'unknown')})"
        return result
    if resp.status_code == 404:
        return result   # not found
    if resp.status_code != 200:
        result["note"] = f"HTTP {resp.status_code}"
        return result
    try:
        data = json.loads(resp.text)
    except Exception as e:
        result["note"] = f"invalid JSON ({type(e).__name__})"
        return result

    # GitLab returns a list; only an EXACT username match counts (a partial match
    # from the search endpoint is a different account).
    if name == "GitLab":
        if not (isinstance(data, list) and data):
            return result
        exact = next((x for x in data
                      if str(x.get("username", "")).lower() == uname.lower()), None)
        if exact is None:
            return result
        data = exact
    elif (name == "GitHub" and isinstance(data, dict)
          and str(data.get("login") or "").lower() != uname.lower()):
        return result
    elif isinstance(data, dict) and data.get("error"):
        return result

    if not isinstance(data, dict):
        return result

    info = extract(data)
    result.update({
        "found": True,
        "name": info.get("name") or "",
        "bio": info.get("bio") or "",
        "links": [str(x) for x in (info.get("links") or []) if x],
    })
    return result


def run(args: dict) -> str:
    """Correlate accounts to a person and rank by similarity percentage."""
    uname = str(args.get("username", "")).strip().lstrip("@")
    if not uname:
        return "Username is empty."

    real_name = str(args.get("name", "")).strip()
    clues = str(args.get("clues", "")).strip()
    try:
        threshold = max(0, min(int(args.get("threshold", 0) or 0), 100))
    except Exception:
        threshold = 0

    # Gather profiles concurrently (one per platform).
    with ThreadPoolExecutor(max_workers=8) as pool:
        profiles = list(pool.map(lambda kv: _fetch_profile(kv[0], kv[1], uname),
                                 PROVIDERS.items()))

    found = [p for p in profiles if p["found"]]
    missing = [p for p in profiles if not p["found"]]

    # Score each found profile against the target identity.
    target_terms = " ".join(x for x in (real_name, clues) if x)
    clue_low = clues.lower()

    def _shared_links(links):
        if not clue_low:
            return 0
        count = 0
        for link in links:
            s = str(link).lower().strip().rstrip("/")
            if not s:
                continue
            host = s.split("//", 1)[-1].split("/", 1)[0]
            if s in clue_low or (host and host in clue_low):
                count += 1
        return count

    scored = []
    for p in found:
        m = similarity.score_match(
            username=uname, target_username=uname,
            display_name=p["name"], target_name=real_name or uname,
            bio=" ".join([p["bio"]] + p["links"]), target_terms=target_terms,
            shared_links=_shared_links(p["links"]),
        )
        scored.append((m["percent"], m, p))

    scored.sort(key=lambda t: t[0], reverse=True)

    out = [f"Account correlation for '{uname}'"
           + (f" (name: {real_name})" if real_name else "")
           + (f" (clues: {clues})" if clues else "") + ":"]

    shown = 0
    for percent, m, p in scored:
        if percent < threshold:
            continue
        shown += 1
        band = similarity.verdict(percent)
        evidence = []
        if p["name"] and real_name:
            evidence.append(f"name='{p['name']}'")
        if m["shared"]:
            evidence.append("shared: " + ", ".join(m["shared"][:6]))
        if not real_name and not clues:
            evidence.append("username exact (no clues to compare)")
        out.append(
            f"- [{percent}% · {band}] {p['platform']}: {p['url']}\n"
            f"    name={p['name'] or '-'!r}  bio={p['bio'][:80] or '-'}"
            + (f"  evidence: {'; '.join(evidence)}" if evidence else "")
        )

    if not shown:
        out.append("  (no account scored at/above the threshold)")

    # Platforms that responded but had no matching account.
    if missing:
        notes = [f"{p['platform']}({p['note'] or 'not found'})" for p in missing]
        out.append("\nNo verified account on: " + ", ".join(notes))

    out.append(
        "\nSCORING: username(35) + name(30) + bio/keyword(25) + shared links(10). "
        "A high % is a LEAD, not identity proof. Supply name/bio clues for sharper "
        "matching; confirm high scorers by opening the profile."
    )
    return sanitize_text("\n".join(out), 6000)


