# =============================================================================
# tools/discourse_profile.py - Read a profile from a Discourse forum via JSON API
# -----------------------------------------------------------------------------
# Many tech forums (incl. Turkish ones) run Discourse. Their HTML pages often
# block bots (403), but the JSON API usually works: <domain>/u/<user>.json
# This fetches bio, name, links and recent posts without scraping HTML.
# =============================================================================

import json
from urllib.parse import urlparse, quote_plus
from core.security import sanitize_text
from tools.common import safe_get


SCHEMA = {
    "type": "function",
    "function": {
        "name": "discourse_profile",
        "description": "Read a user's profile on a Discourse forum via its JSON API (works when HTML is 403). Give the forum domain and username.",
        "parameters": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Forum domain, e.g. btt.community"},
                "username": {"type": "string", "description": "Username"},
            },
            "required": ["domain", "username"],
        },
    },
}


def run(args: dict) -> str:
    """Fetch a Discourse user profile + recent activity."""
    domain = str(args.get("domain", "")).strip()
    uname = str(args.get("username", "")).strip().lstrip("@")
    if not domain or not uname:
        return "domain and username are required."

    # Normalize domain
    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    domain = domain.strip("/")

    base = f"https://{domain}"
    out = []

    # 1) Profile JSON
    resp = safe_get(f"{base}/u/{quote_plus(uname)}.json", headers={"Accept": "application/json"})
    if resp is None or resp.status_code != 200:
        # try /u/<user>/summary.json
        resp = safe_get(f"{base}/u/{quote_plus(uname)}/summary.json",
                        headers={"Accept": "application/json"})
    if resp is None or resp.status_code != 200:
        code = resp.status_code if resp is not None else "no response"
        return f"Discourse API failed for {domain}/u/{uname} ({code})."

    try:
        data = json.loads(resp.text)
    except Exception:
        return "Discourse did not return JSON."

    user = data.get("user", {}) if isinstance(data, dict) else {}
    if not user:
        return f"No profile data for {uname} on {domain}."

    name = user.get("name") or ""
    bio = (user.get("bio_raw") or "").strip()
    loc = user.get("location") or ""
    website = user.get("website") or ""
    created = user.get("created_at") or ""
    trust = user.get("trust_level")
    posts = user.get("post_count")

    out.append(f"Discourse profile @{uname} on {domain}:")
    if name:
        out.append(f"- Name: {name}")
    if bio:
        out.append(f"- Bio: {bio}")
    if loc:
        out.append(f"- Location: {loc}")
    if website:
        out.append(f"- Website: {website}")
    if created:
        out.append(f"- Joined: {created}")
    if trust is not None:
        out.append(f"- Trust level: {trust}")
    if posts is not None:
        out.append(f"- Posts: {posts}")
    out.append(f"- Profile URL: {base}/u/{uname}")

    # 2) Recent posts (topic titles give search hooks)
    act = safe_get(f"{base}/u/{quote_plus(uname)}/actions.json?filter=5",  # 5 = posts
                   headers={"Accept": "application/json"})
    if act is not None and act.status_code == 200:
        try:
            actions = json.loads(act.text).get("user_actions", [])
            titles = []
            for a in actions[:10]:
                title = a.get("title")
                if title and title not in titles:
                    titles.append(title)
            if titles:
                out.append("- Recent topics: " + "; ".join(titles[:8]))
        except Exception:
            pass

    out.append("\nUse 'Name'/'Bio' as extra search keys for cross-site lookup.")
    return sanitize_text("\n".join(out), 4000)
