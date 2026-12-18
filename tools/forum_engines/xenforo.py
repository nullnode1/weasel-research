# =============================================================================
# tools/forum_engines/xenforo.py - XenForo adapter
# -----------------------------------------------------------------------------
# XenForo profiles live at /members/<name>/ or /members/<name>.<id>/ or
# /index.php?members/<name>. The page is plain HTML, so we flatten it once and pull
# the labelled fields (Joined / Messages / Reaction score / Location / Website /
# Bio) through the shared, multilingual extractor in base.py.
# =============================================================================

from urllib.parse import quote_plus

from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio, read_html_profile,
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
        return read_html_profile(self.NAME, cands, f"{base}/members/{username}/")