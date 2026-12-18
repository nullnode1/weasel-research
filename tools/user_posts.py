# =============================================================================
# tools/user_posts.py - Fetch a user's public posts (Bluesky / Reddit / Mastodon)
# All are public official APIs.
# =============================================================================

import json
import re
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from core.security import sanitize_text
from tools.common import safe_get, last_error, arg


# A Mastodon instance is a bare host like "mastodon.social" or "fosstodon.org".
# When the user writes "@name@server", the server part must be validated before it
# is dropped into a URL: input like "@bob@evil.com/path#" would otherwise produce
# "https://evil.com/path#/api/..." and hit the wrong host (or smuggle a fragment).
_INSTANCE_RE = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?:\.[a-z0-9-]{1,63})+$", re.I)


def _safe_instance(inst: str) -> str:
    """Return a validated Mastodon host, or the default instance when invalid."""
    inst = (inst or "").strip().lower().strip("/")
    # A port is allowed only as ":digits" at the end.
    parts = inst.split(":", 1)
    host = parts[0]
    if (len(parts) == 2 and not parts[1].isdigit()):
        return "mastodon.social"
    # Reject bare IPv4 addresses (an instance is a NAME; an IP is SSRF bait).
    if host and all(ch.isdigit() or ch == "." for ch in host):
        return "mastodon.social"
    if _INSTANCE_RE.match(host):
        return inst
    return "mastodon.social"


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
    if info is None:
        return f"Bluesky: could not reach API for '{user}' ({last_error() or 'no response'})."
    if info.status_code != 200:
        return f"Bluesky: '{user}' not found (HTTP {info.status_code})."
    try:
        prof = json.loads(info.text)
    except Exception as e:
        return f"Bluesky: invalid JSON response ({type(e).__name__})."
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
    last_reason = ""
    for host in ("https://old.reddit.com", "https://www.reddit.com"):
        resp = safe_get(f"{host}/user/{quote_plus(user)}/submitted.json?limit={limit}")
        if resp is None:
            last_reason = last_error() or "no response"
            continue
        if resp.status_code != 200:
            last_reason = f"HTTP {resp.status_code}"
            continue
        try:
            data = json.loads(resp.text)
            break
        except Exception as e:
            last_reason = f"invalid JSON ({type(e).__name__})"
            continue
    if data is None:
        return f"Reddit: could not read '{user}' ({last_reason or 'blocked'})."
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
    inst = _safe_instance(inst)
    acc = safe_get(f"https://{inst}/api/v1/accounts/lookup?acct={quote_plus(name)}")
    if acc is None:
        return f"Mastodon ({inst}): could not reach server ({last_error() or 'no response'})."
    if acc.status_code != 200:
        return f"Mastodon ({inst}): '{name}' not found (HTTP {acc.status_code})."
    try:
        aid = json.loads(acc.text).get("id")
    except Exception as e:
        return f"Mastodon: invalid JSON response ({type(e).__name__})."
    statuses = safe_get(f"https://{inst}/api/v1/accounts/{aid}/statuses?limit={limit}&exclude_replies=true")
    out = [f"Mastodon @{name}@{inst} posts:"]
    if statuses and statuses.status_code == 200:
        try:
            for s in json.loads(statuses.text)[:limit]:
                txt = BeautifulSoup(s.get("content", ""), "html.parser").get_text(" ", strip=True)
                out.append(f"- {txt[:220]}")
        except Exception as e:
            out.append(f"  (could not parse posts: {type(e).__name__})")
    elif statuses is None:
        out.append(f"  (statuses request failed: {last_error() or 'no response'})")
    else:
        out.append(f"  (statuses request failed: HTTP {statuses.status_code})")
    return sanitize_text("\n".join(out), 5000)


def run(args: dict) -> str:
    """Fetch posts by platform. Accepts username (TR fallback: kullanici)."""
    platform = str(args.get("platform", "")).lower().strip()
    user = arg(args, "username", "kullanici")
    try:
        limit = max(1, min(int(args.get("limit", 10) or 10), 25))
    except Exception:
        limit = 10
    if platform == "bluesky":
        return _bluesky(user, limit)
    if platform == "reddit":
        return _reddit(user, limit)
    if platform == "mastodon":
        return _mastodon(user, limit)
    return "Unsupported platform. Use: bluesky, reddit, mastodon."
