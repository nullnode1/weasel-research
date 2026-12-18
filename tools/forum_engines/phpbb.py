# =============================================================================
# tools/forum_engines/phpbb.py - phpBB adapter
# -----------------------------------------------------------------------------
# phpBB profiles: /memberlist.php?mode=viewprofile&u=<id> (numeric id) or
# /memberlist.php?mode=viewprofile&un=<name>. The `u` form is the portable one, so
# when a name is given we first run phpBB's member search (mode=searchuser) and
# extract the numeric id from the first profile link, then read that page.
# =============================================================================

from urllib.parse import quote_plus

from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio, resolve_member_url,
    read_html_profile,
)


class PhpBBEngine(ForumEngine):
    NAME = "phpBB"
    SIGNATURES = ("phpbb", "powered by phpbb", "phpbb3_")

    def profile(self, domain: str, uname: str) -> dict:
        base = self.base(domain)
        q = quote_plus(uname)

        cands = []
        if not uname.strip().isdigit():
            uid = resolve_member_url(
                domain, uname,
                search_path=base + "/memberlist.php?mode=searchuser&username={u}",
                id_pattern=r"mode=viewprofile&(?:amp;)?u=(\d+)",
            )
            if uid:
                cands.append(f"{base}/memberlist.php?mode=viewprofile&u={uid}")
        cands += [
            f"{base}/memberlist.php?mode=viewprofile&u={q}",
            f"{base}/memberlist.php?mode=viewprofile&un={q}",
            f"{base}/memberlist.php?mode=viewprofile&u={q}&sid=",
        ]
        return read_html_profile(
            self.NAME, cands,
            f"{base}/memberlist.php?mode=viewprofile&u={uname}")