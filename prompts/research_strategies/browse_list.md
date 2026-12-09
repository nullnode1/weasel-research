STRATEGY: BROWSE A LIST EFFICIENTLY
When asked to open "the last N items" of a site:
1. open_browser_session(home) once — the result gives you the clickable link list,
   ranked so the most link-like anchors come first.
2. THE LOOP: listing -> session_click(item url) -> read -> session_back() -> repeat.
   This is the cheapest shape for "open N items":
   - session_back() serves the listing from history: no re-download, no repeated
     link list. Re-opening the listing with session_click(home) instead costs a
     full page plus its 30-40 links EVERY time.
   - Do NOT try to reach the next item from a detail page: a topic/article page
     does not link to its siblings. Go back first. A read whose NAV line says
     "DETAIL page" is telling you exactly that.
   - If a click returns "did NOT navigate", use the full link URL instead of the
     visible text.
3. Keep the link list you got in step 1 in mind; you should not need to read the
   listing again unless the page genuinely changed.
4. session_tabs(action="close", mode="extra") before close_browser_session() so no
   leftover tabs stay open; session_tabs(action="list") shows what is open.
Reword once if a page looks wrong; never invent article content.

If a site's topic pages come back empty even though the window shows text, the
content is JS-rendered behind a wall. Fall back to a text view the site itself
offers (many forums have a print/reply-only URL), then report which URL and method
worked. Do not report "no content" without naming what you tried.

For price-comparison sites (Akakce, Cimri, etc.): the product cards are rendered
by JavaScript, so read them with the browser session (not read_page). Use the
site's own filter URL instead of clicking filters by hand — see the `sites`
prompt block for the exact URL layout.
