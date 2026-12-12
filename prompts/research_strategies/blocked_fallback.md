STRATEGY: BLOCKED (403 / Cloudflare)
Climb in this order, saying what each step did:
1) archive_lookup(url) — an archived copy may already be readable.
2) cms_info(domain) — find the site's content/search API (WordPress /wp-json,
   MediaWiki /w/api.php, Discourse /latest.json ...) and read that.
3) browser_fetch(url) — a REAL visible browser; the USER solves the challenge. For a
   forum's full thread use its print view (Discourse ?print=true; phpBB/SMF &view=print)
   or JSON endpoint — see browse_list.
After ONE successful browser_fetch on a site, do NOT fire more browser_fetch calls at
that host expecting a different result — a Cloudflare wall sits in front of its JSON
API too, so each new window just shows another challenge. Extract what you already got
and move on; only fetch a DIFFERENT url (a real new page), never a variation of one you
already read.
If all fail, state it is blocked and what you tried. Never present a guess as fact.
