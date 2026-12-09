# =============================================================================
# tools/builder_engines/wix.py - Wix detector
# =============================================================================

from tools._engine_base import CmsEngine


class Wix(CmsEngine):
    NAME = "Wix"
    CATEGORY = "builder"
    SIGNATURES = ("wix.com", "wixstatic.com", "parastorage.com", "wix-code")
    PATTERNS = (r'<meta[^>]+generator[^>]+wix',)
    API = ""
    NOTES = "SaaS builder; content is JS-rendered. Use browser_fetch to render; sitemap.xml is the reliable extraction path."
