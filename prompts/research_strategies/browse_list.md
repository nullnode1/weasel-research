STRATEGY: READING PROTECTED / JS / FORUM PAGES

browser_fetch reads one page at a time (rules are in base). The hard case is a
lazy-loaded forum/SPA: the page comes back with only "post by X" header lines and NO
bodies, because content renders as you scroll. Do NOT report "empty" and do NOT retry
the same url — switch to the site's full-text view:
  a) Discourse: append ?print=true to the topic url — returns EVERY post as HTML.
     phpBB / SMF: /viewtopic.php?...&view=print.
  b) The JSON API (cms_info(domain) says if one exists). Discourse: /t/<id>.json has
     posts[].cooked; /latest.json lists topics with their real ids.
Read that print/JSON url with browser_fetch (or read_page if it is not blocked).

"Open the newest N topics": read the listing once, take N topic urls from its text,
read each topic once (with ?print=true when lazy). One call per page.

PRICE-COMPARISON SITES (Akakce, Cimri, ...): product cards are JS-rendered — read with
browser_fetch (not read_page), and use the site's declared filter url (see the `sites`
block), never hand-clicked filters.
