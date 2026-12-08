# =============================================================================
# tools/user_posts.py - Fetch a user's public posts (bluesky
# All are public official APIs.
# =============================================================================

import json
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from core.security import sanitize_text
from tools.common import safe_get


SCHEMA = {
    "type": "function",
    "function": {
        "name": "user_posts",
        "description": "Fetch a user's public posts from Bluesky, Reddit or Mastodon.",
        "parameters": {
            "type": "object",
            "properties": {
                "platform": {"type": "string", "enum": ["bluesky", "reddit", "mastodon"]},
                "username": {"type": "string", "description": "Username (for mastodon use @name@server)"},
                "limit": {"type": "integer"},
            },
            "required": ["platform", "username"],
        },
    },
}


def _bluesky(user: str, limit: int) -> str:
    handle = user if "." in user else f"{user}.bsky.social"
    info = safe_get(f"https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={quote_plus(handle)}")
    if info is None or info.status_code != 200:
        return f"Bluesky: '{user}' not found."
    try:
        prof = json.loads(info.text)
    except Exception:
        return "Bluesky: bad response."
    feed = safe_get(f"https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
                    f"?actor={quote_plus(prof.get('did',''))}&limit={limit}")
    out = [f"Bluesky @{prof.get('handle')} | followers: {prof.get('followersCount','?')}"]
    if feed and feed.status_code == 200:
        try:
            for item in json.loads(feed.text).get("feed", [])[:limit]:
                txt = item.get("post", {}).get("record", {}).get("text", "").replace("\n", " ")
                if txt:
                    out.append(f"- {txt[:220]}")
        except Exception:
            pass
    return sanitize_text("\n".join(out), 5000)


def _reddit(user: str, limit: int) -> str:
    data = None
    for host in ("https://old.reddit.com", "https://www.reddit.com"):
        resp = safe_get(f"{host}/user/{quote_plus(user)}/submitted.json?limit={limit}")
        if resp is None or resp.status_code != 200:
            continue
        try:
            data = json.loads(resp.text)
            break
        except Exception:
            continue
    if data is None:
        return f"Reddit: could not read '{user}' (may be blocked)."
    out = [f"Reddit u/{user} posts:"]
    for child in data.get("data", {}).get("children", [])[:limit]:
        d = child.get("data", {})
        out.append(f"- [{d.get('subreddit','')}] {d.get('title','')} (score {d.get('score',0)})")
    return sanitize_text("\n".join(out), 5000)


def _mastodon(user: str, limit: int) -> str:
    inst = "mastodon.social"
    name = user.lstrip("@")
    if "@" in name:
        name, inst = name.split("@", 1)
    acc = safe_get(f"https://{inst}/api/v1/accounts/lookup?acct={quote_plus(name)}")
    if acc is None or acc.status_code != 200:
        return f"Mastodon ({inst}): '{name}' not found."
    try:
        aid = json.loads(acc.text).get("id")
    except Exception:
        return "Mastodon: bad response."
    statuses = safe_get(f"https://{inst}/api/v1/accounts/{aid}/statuses?limit={limit}&exclude_replies=true")
    out = [f"Mastodon @{name}@{inst} posts:"]
    if statuses and statuses.status_code == 200:
        try:
            for s in json.loads(statuses.text)[:limit]:
                txt = BeautifulSoup(s.get("content", ""), "html.parser").get_text(" ", strip=True)
                out.append(f"- {txt[:220]}")
        except Exception:
            pass
    return sanitize_text("\n".join(out), 5000)


def run(args: dict) -> str:
    """Fetch posts by platform. Accepts username (TR fallback: kullanici)."""
    platform = str(args.get("platform", "")).lower().strip()
    user = args.get("username") or args.get("kullanici") or ""
    limit = max(1, min(int(args.get("limit", 10) or 10), 25))
    if platform == "bluesky":
        return _bluesky(user, limit)
    if platform == "reddit":
        return _reddit(user, limit)
    if platform == "mastodon":
        return _mastodon(user, limit)
    return "Unsupported platform. Use: bluesky, reddit, mastodon."
