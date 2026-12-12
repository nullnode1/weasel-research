# =============================================================================
# tools/forum_engines/phpbb.py - phpBB adapter
# -----------------------------------------------------------------------------
# phpBB profiles: /memberlist.php?mode=viewprofile&u=<id> (numeric id) or
# /memberlist.php?mode=viewprofile&un=<name>. The `u` form is the portable one, so
# when a name is given we first run phpBB's member search (mode=searchuser) and
# extract the numeric id from the first profile link, then read that page.
# =============================================================================

from urllib.parse import quote_plus

from tools.common import safe_get, html_to_text
from tools.forum_engines.base import (
    ForumEngine, profile_result, BROWSER_HEADERS, clean_excerpt,
    extract_profile_fields, extract_bio, resolve_member_url,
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
        return profile_result(False, self.NAME, url=f"{base}/memberlist.php?mode=viewprofile&u={uname}",
                              note="; ".join(tried))