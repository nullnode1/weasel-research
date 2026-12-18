# =============================================================================
# tools/forum_engines/vbulletin.py - vBulletin adapter
# -----------------------------------------------------------------------------
# vBulletin profiles: /member.php?u=<id> or /member.php?<id>-<username>. The URL
# needs a NUMERIC user id, so a bare username 404s. We first resolve the id by
# running the site's own member search (memberlist.php?do=search&userlist=...)
# and grabbing the first "member.php?u=<id>" link, then read the profile page and
# pull labelled fields via the shared extractor.
# =============================================================================

from urllib.parse import quote_plus

from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio, resolve_member_url,
    read_html_profile,
)


class VBulletinEngine(ForumEngine):
    NAME = "vBulletin"
    SIGNATURES = ("vbulletin", "vb_login", "content=\"vbulletin")

    def profile(self, domain: str, uname: str) -> dict:
        base = self.base(domain)
        q = quote_plus(uname)

        cands = []
        # Resolve a numeric id first when the user gave a name, not a number.
        if not uname.strip().isdigit():
            mid = resolve_member_url(
                domain, uname,
                search_path=base + "/memberlist.php?do=search&userlist={u}",
                id_pattern=r"member\.php\?(?:u=|[\d]+-)[\"']?(\d+)",
            )
            if mid:
                cands.append(f"{base}/member.php?u={mid}")
        cands += [
            f"{base}/member.php?u={q}",
            f"{base}/member.php?{q}",
            f"{base}/member.php?username={q}",
            f"{base}/members/{q}/",
        ]
        return read_html_profile(self.NAME, cands, f"{base}/member.php?u={uname}")