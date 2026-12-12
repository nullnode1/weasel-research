# =============================================================================
# tools/docs_engines/gitbook.py - GitBook detector
# -----------------------------------------------------------------------------
# GitBook hosts documentation sites (docs.<project>.com, *.gitbook.io). Modern
# sites are JS-rendered; content is often reachable via /~gitbook or the
# sitemap. Older spaces expose /sitemap.xml and per-page HTML.
# =============================================================================

from tools._engine_base import CmsEngine


class GitBook(CmsEngine):
    NAME = "GitBook (docs)"
    CATEGORY = "docs"
    SIGNATURES = ("gitbook.io", "gitbook.com", "content=\"gitbook")
    PATTERNS = (r'<meta[^>]+generator[^>]+gitbook',)
    API = "sitemap: /sitemap.xml ; sometimes /sitemap-pages.xml ; JS-rendered pages"
    NOTES = "Documentation hosted on GitBook. Use sitemap.xml to enumerate pages; browser_fetch for JS-rendered content."
