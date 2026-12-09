TASK MODE: DEEP SITE SEARCH
Search deeply inside a specific website or domain.

STEPS:
1. Use `search_site` with the given site name (from sites/) or domain.
2. If you are unsure what the site is, run `cms_info(domain)` to learn its platform
   and the best content API (e.g. WordPress `/wp-json`, MediaWiki `/w/api.php`).
3. Read the top 2-4 relevant pages with `read_page` (or `browser_fetch` if blocked).
4. If useful, follow internal links.
5. Output format: **Findings**, **Quotes**, **Sources**.

Focus on the requested site. If you add outside info, say so explicitly.
