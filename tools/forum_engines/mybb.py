# =============================================================================
# tools/forum_engines/mybb.py - MyBB adapter
# -----------------------------------------------------------------------------
# MyBB profiles: /member.php?action=profile&uid=<id> (numeric id) or
# /member.php?action=profile&username=<name>. Read the HTML page.
# =============================================================================

import re
from urllib.parse import quote_plus

from tools.common import safe_get, html_to_text
from tools.forum_engines.base import ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt


class MyBBEngine(ForumEngine):
    NAME = "MyBB"
    SIGNATURES = ("mybb", "powered by mybb", "mybb_theme")

    def profile(self, domain: str, uname: str) -> dict:
        base = self.base(domain)
        q = quote_plus(uname)
        cands = [
            f"{base}/member.php?action=profile&uid={q}",
            f"{base}/member.php?action=profile&username={q}",
            f"{base}/member.php?action=profile&u={q}",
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
            for label, pat in (("Joined", r"Joined\s*:?\s*([A-Za-z0-9 ,.]+)"),
                               ("Posts", r"Posts\s*:?\s*([\d,]+)")):
                m = re.search(pat, clean, re.I)
                if m:
                    fields[label] = m.group(1).strip()[:40]
            return profile_result(True, self.NAME, title=title, fields=fields, url=url)
        return profile_result(False, self.NAME, url=f"{base}/member.php?action=profile&uid={uname}",
                              note="; ".join(tried))