# =============================================================================
# tools/forum_engines/xenforo.py - XenForo adapter
# -----------------------------------------------------------------------------
# XenForo profiles live at /members/<name>/ or /members/<name>.<id>/ or
# /index.php?members/<name>. We read the page and pull the visible text.
# =============================================================================

import re
from urllib.parse import quote_plus

from tools.common import safe_get, html_to_text
from tools.forum_engines.base import ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt


class XenForoEngine(ForumEngine):
    NAME = "XenForo"
    SIGNATURES = ("xenforo", "data-template=\"forum", "js-xf-uniqueid")

    def profile(self, domain: str, username: str) -> dict:
        base = self.base(domain)
        q = quote_plus(username)
        cands = [
            f"{base}/members/{q}/",
            f"{base}/index.php?members/{q}/",
            f"{base}/members/{q}.{q}/",
        ]
        tried = []
        for url in cands:
            diag = {}
            resp = safe_get(url, headers=BROWSER_HEADERS, diag=diag)
            if resp is None:
                tried.append(f"{url} -> {diag.get('error', 'no response')}")
                continue
            if resp.status_code != 200:
                tried.append(f"{url} -> HTTP {resp.status_code}")
                continue
            title, text = html_to_text(resp.text)
            if len(text.strip()) < 200:
                tried.append(f"{url} -> too little text")
                continue
            clean = " ".join(text.split())
            fields = {"Excerpt": clean_excerpt(clean)}
            # XenForo member pages often show "Joined", "Messages", "Reaction score".
            for label, pat in (("Joined", r"Joined\s*:?\s*([A-Za-z0-9 ,.]+)"),
                               ("Messages", r"Messages\s*:?\s*([\d,]+)"),
                               ("Reaction score", r"Reaction score\s*:?\s*([\d,]+)")):
                m = re.search(pat, clean, re.I)
                if m:
                    fields[label] = m.group(1).strip()[:40]
            return profile_result(True, self.NAME, title=title, fields=fields, url=url)
        return profile_result(False, self.NAME, url=f"{base}/members/{username}/",
                              note="; ".join(tried))