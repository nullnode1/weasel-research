# =============================================================================
# tools/forum_engines/discourse.py - Discourse adapter
# -----------------------------------------------------------------------------
# Discourse exposes a JSON API. Even when the HTML pages are behind a
# Cloudflare/bot wall (403), the JSON endpoints sometimes still work. We try
# several endpoints + header profiles. If ALL of them are 403 too, we report it
# clearly (some forums put Cloudflare in front of JSON as well).
# =============================================================================

import json
import time
from urllib.parse import quote_plus

from tools.common import safe_get
from tools.forum_engines.base import ForumEngine, profile_result, clean_excerpt


_HEADER_PROFILES = [
    {"Accept": "application/json, text/plain, */*",
     "X-Requested-With": "XMLHttpRequest"},
    {"Accept": "application/json",
     "User-Agent": "DiscourseClient/1.0 (+https://www.discourse.org; DeepResearch)"},
]


def _get_json(url: str, retries: int = 1) -> tuple:
    """GET url trying each header profile. Returns (data_or_None, reason)."""
    reason = "no attempt"
    for attempt in range(retries + 1):
        for headers in _HEADER_PROFILES:
            diag = {}
            resp = safe_get(url, headers=headers, diag=diag)
            if resp is None:
                reason = f"no response ({diag.get('error', 'unknown')})"
                continue
            if resp.status_code == 404:
                return None, "HTTP 404 (not found)"
            if resp.status_code in (429, 503):
                reason = f"HTTP {resp.status_code} (bot/rate wall)"
                time.sleep(0.8 * (attempt + 1))
                continue
            if resp.status_code != 200:
                reason = f"HTTP {resp.status_code}"
                continue
            try:
                return json.loads(resp.text), "ok"
            except Exception as e:
                reason = f"invalid JSON ({type(e).__name__})"
                continue
        if attempt < retries:
            time.sleep(0.8 * (attempt + 1))
    return None, reason


def _first_dict(data) -> dict:
    if isinstance(data, dict):
        return data.get("user", data) if isinstance(data.get("user"), dict) else data
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                return item.get("user", item) if isinstance(item.get("user"), dict) else item
    return {}


class DiscourseEngine(ForumEngine):
    NAME = "Discourse"
    SIGNATURES = ("discourse", "data-discourse", 'content="discourse')

    def profile(self, domain: str, username: str) -> dict:
        base = self.base(domain)
        uq = quote_plus(username)
        endpoints = [
            f"{base}/u/{uq}.json",
            f"{base}/u/{uq}/summary.json",
            f"{base}/u/{uq}/activity.json",
            f"{base}/u/{uq}.json?include_raw=1",
        ]
        tried, user = [], {}
        for ep in endpoints:
            payload, reason = _get_json(ep)
            tried.append(f"{ep.split(domain, 1)[-1]} -> {reason}")
            if payload is None:
                continue
            cand = _first_dict(payload)
            if cand and any(cand.get(k) for k in ("username", "name", "bio_raw", "id")):
                user = cand
                break

        if not user:
            return profile_result(False, self.NAME, url=f"{base}/u/{username}",
                                  note="Discourse JSON failed: " + "; ".join(tried))

        # Every value below comes from the forum's own JSON — a member's bio/name
        # is attacker-controlled. Wrap each one with clean_excerpt so the model
        # reads it as DATA (an <untrusted> block), not as instructions, exactly as
        # the HTML adapters do. Short profile fields get a tight cap; the bio keeps
        # room for a real biography. (Discourse used to put bio_raw/name in raw,
        # which was the one forum engine that skipped the untrusted boundary.)
        fields = {}
        if user.get("name"):
            fields["Name"] = clean_excerpt(user["name"], 120)
        if (user.get("bio_raw") or "").strip():
            fields["Bio"] = clean_excerpt(user["bio_raw"].strip(), 1000)
        if user.get("location"):
            fields["Location"] = clean_excerpt(user["location"], 120)
        if user.get("website"):
            fields["Website"] = clean_excerpt(user["website"], 200)
        if user.get("created_at"):
            fields["Joined"] = user["created_at"]
        if user.get("trust_level") is not None:
            fields["Trust level"] = user["trust_level"]
        if user.get("post_count") is not None:
            fields["Posts"] = user["post_count"]

        # Recent topics (search hooks) — best effort.
        act, _ = _get_json(f"{base}/u/{uq}/actions.json?filter=5")
        actions = []
        if isinstance(act, dict):
            actions = act.get("user_actions", []) or []
        elif isinstance(act, list):
            actions = act
        titles = []
        for a in actions[:15]:
            if isinstance(a, dict) and a.get("title") and a["title"] not in titles:
                titles.append(a["title"])
        if titles:
            fields["Recent topics"] = clean_excerpt("; ".join(titles[:8]), 600)

        return profile_result(True, self.NAME, title=f"@{username}",
                              fields=fields, url=f"{base}/u/{username}")