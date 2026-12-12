# =============================================================================
# tools/cms_engines/ghost.py - Ghost detector
# =============================================================================

from tools._engine_base import CmsEngine


class Ghost(CmsEngine):
    NAME = "Ghost"
    CATEGORY = "cms"
    SIGNATURES = ("ghost-url", "ghost.org", "/assets/built/", 'content="ghost')
    PATTERNS = (r'<meta[^>]+generator[^>]+ghost',)
    API = "Content API: /ghost/api/content/posts/?key=... ; sitemap at /sitemap.xml"
    NOTES = "Modern blogging platform. Author pages at /author/<slug>/."
