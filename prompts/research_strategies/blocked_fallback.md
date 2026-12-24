STRATEGY: BLOCKED (403 / Cloudflare)
Try these steps in order when the relevant tool is offered:
1) Look for an archived copy.
2) Look up the site's platform to find its content/search API (WordPress /wp-json,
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
