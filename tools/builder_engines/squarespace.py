# =============================================================================
# tools/builder_engines/squarespace.py - Squarespace detector
# =============================================================================

from tools._engine_base import CmsEngine


class Squarespace(CmsEngine):
    NAME = "Squarespace"
    CATEGORY = "builder"
    SIGNATURES = ("static.squarespace.com", "squarespace-cdn.com", "squarespace.com/universal/")
    NOTES = "SaaS builder/portfolio. Content partly JS-rendered; use sitemap.xml."
