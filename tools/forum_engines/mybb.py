# =============================================================================
# tools/forum_engines/mybb.py - MyBB adapter
# -----------------------------------------------------------------------------
# MyBB profiles: /member.php?action=profile&uid=<id> (numeric id) or
# /member.php?action=profile&username=<name>. The uid form is the reliable one, so
# when a name is given we first run the member list search (memberlist.php) and
# extract the uid from the first matching profile link, then read that page.
# =============================================================================

from urllib.parse import quote_plus

from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio, resolve_member_url,
    read_html_profile,
)


class MyBBEngine(ForumEngine):
    NAME = "MyBB"
    SIGNATURES = ("mybb", "powered by mybb", "mybb_theme")

    def profile(self, domain: str, uname: str) -> dict:
        base = self.base(domain)
        q = quote_plus(uname)

        cands = []
        if not uname.strip().isdigit():
            uid = resolve_member_url(
                domain, uname,
                search_path=base + "/memberlist.php?username={u}",
                id_pattern=r"action=profile&(?:amp;)?uid=(\d+)",
            )
            if uid:
                cands.append(f"{base}/member.php?action=profile&uid={uid}")
        cands += [
            f"{base}/member.php?action=profile&uid={q}",
            f"{base}/member.php?action=profile&username={q}",
            f"{base}/member.php?action=profile&u={q}",
        ]
        return read_html_profile(
            self.NAME, cands,
            f"{base}/member.php?action=profile&uid={uname}")