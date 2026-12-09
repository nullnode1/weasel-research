# =============================================================================
# tools/static_engines/static_site.py - Static site generator detector
# =============================================================================

from tools._engine_base import CmsEngine


class StaticSite(CmsEngine):
    NAME = "Static site (Hugo / Jekyll / Astro ...)"
    CATEGORY = "static"
    SIGNATURES = ("hugo", "jekyll", "gohugo.io")
    PATTERNS = (r'<meta[^>]+generator[^>]+(hugo|jekyll|astro|eleventy|gatsby|next\.js)',)
    API = "RSS/Atom: /feed.xml, /index.xml, /rss.xml ; sitemap: /sitemap.xml"
    NOTES = "Generated static site. Feeds and sitemap are the best research entry points."
