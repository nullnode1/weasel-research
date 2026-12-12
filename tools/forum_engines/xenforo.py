# =============================================================================
# tools/forum_engines/xenforo.py - XenForo adapter
# -----------------------------------------------------------------------------
# XenForo profiles live at /members/<name>/ or /members/<name>.<id>/ or
# /index.php?members/<name>. The page is plain HTML, so we flatten it once and pull
# the labelled fields (Joined / Messages / Reaction score / Location / Website /
# Bio) through the shared, multilingual extractor in base.py.
# =============================================================================

from urllib.parse import quote_plus

from tools.common import safe_get, html_to_text
from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio,
)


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
            fields = extract_profile_fields(text, resp.text)
            bio = extract_bio(text, resp.text)
            if bio:
                fields["Bio"] = bio
            elif "Bio" not in fields:
                fields["Excerpt"] = clean_excerpt(" ".join(text.split()))
            return profile_result(True, self.NAME, title=title, fields=fields, url=url)
        return profile_result(False, self.NAME, url=f"{base}/members/{username}/",
                              note="; ".join(tried))