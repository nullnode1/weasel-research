TASK MODE: DEEP SITE SEARCH
Search deeply inside a specific website or domain.

STEPS:
1. Use `search_site` with the site name (from sites/) or domain.
2. Unsure what the site is? Run `cms_info(domain)` to learn its platform and best
   content API (WordPress `/wp-json`, MediaWiki `/w/api.php`, ...).
3. Read the top 2-4 relevant pages with `read_page`, or `browser_fetch(url)` when the
   site is protected / JS-rendered. Follow useful internal links.
4. Output: **Findings**, **Quotes**, **Sources**.

Focus on the requested site. If you add outside info, say so explicitly.
