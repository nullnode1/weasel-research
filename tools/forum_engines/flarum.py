# =============================================================================
# tools/forum_engines/flarum.py - Flarum adapter
# -----------------------------------------------------------------------------
# Flarum profiles: /u/<username>. It also exposes a JSON API at
# /api/users?filter[q]=<username>. We try JSON first, then the HTML page.
# =============================================================================

import json
from urllib.parse import quote_plus

from tools.common import safe_get, html_to_text
from tools.forum_engines.base import ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt


class FlarumEngine(ForumEngine):
    NAME = "Flarum"
    SIGNATURES = ("flarum", "data-flarum", "content=\"flarum")

    def profile(self, domain: str, uname: str) -> dict:
        base = self.base(domain)
        q = quote_plus(uname)

        # 1) JSON API
        api = f"{base}/api/users?filter%5Bq%5D={q}"
        resp = safe_get(api, headers={"Accept": "application/json"})
        if resp is not None and resp.status_code == 200:
            try:
                data = json.loads(resp.text).get("data", [])
                if data:
                    attrs = data[0].get("attributes", {})
                    fields = {}
                    # Free-text fields (display name, bio) are attacker-controlled
                    # forum data, so they must be wrapped as untrusted — the HTML
                    # fallback already uses clean_excerpt; the JSON path used to
                    # put them in raw. Structured fields (joinTime, counts) stay as-is.
                    for k, label in (("displayName", "Name"), ("username", "Username"),
                                     ("bio", "Bio"), ("joinTime", "Joined"),
                                     ("discussionCount", "Discussions"),
                                     ("commentCount", "Comments")):
                        if not attrs.get(k):
                            continue
                        if k in ("displayName", "username"):
                            fields[label] = clean_excerpt(attrs[k], 120)
                        elif k == "bio":
                            fields[label] = clean_excerpt(attrs[k], 1000)
                        else:
                            fields[label] = attrs[k]
                    if fields:
                        return profile_result(True, self.NAME, title=f"@{uname}",
                                              fields=fields, url=f"{base}/u/{uname}")
            except Exception:
                pass

        # 2) HTML fallback
        diag = {}
        resp = safe_get(f"{base}/u/{q}", headers=BROWSER_HEADERS, diag=diag)
        if resp is not None and resp.status_code == 200:
            title, text = html_to_text(resp.text)
            if len(text.strip()) >= 200:
                return profile_result(True, self.NAME, title=title,
                                      fields={"Excerpt": clean_excerpt(text)},
                                      url=f"{base}/u/{uname}")
        return profile_result(False, self.NAME, url=f"{base}/u/{uname}",
                              note=diag.get("error", "no profile data"))