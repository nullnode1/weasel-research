# =============================================================================
# tools/builder_engines/webflow.py - Webflow detector
# =============================================================================

from tools._engine_base import CmsEngine


class Webflow(CmsEngine):
    NAME = "Webflow"
    CATEGORY = "builder"
    SIGNATURES = ("assets.website-files.com", "webflow.js", "data-wf-page")
    NOTES = "Design-focused builder. Sitemap at /sitemap.xml; blog often at /blog."
