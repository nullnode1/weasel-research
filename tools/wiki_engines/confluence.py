# =============================================================================
# tools/wiki_engines/confluence.py - Atlassian Confluence detector
# -----------------------------------------------------------------------------
# Confluence is a very common enterprise WIKI / documentation platform.
# Public spaces expose pages at /wiki/spaces/<KEY>/pages/<id> and /display/<KEY>/
# and sometimes a REST API at /wiki/rest/api/content?title=<q> (public spaces).
# =============================================================================

from tools._engine_base import CmsEngine


class Confluence(CmsEngine):
    NAME = "Confluence (Atlassian wiki)"
    CATEGORY = "wiki"
    SIGNATURES = ("atl.general", "ajs-version-number", "/wiki/spaces/",
                  "confluence-base-url")
    PATTERNS = (r'<meta[^>]+name="ajs-version-number"[^>]+confluence',)
    API = "REST (public spaces): /wiki/rest/api/content?title=<q> ; /wiki/rest/api/search?cql=text~\"<q>\""
    NOTES = "Enterprise wiki/docs. Public spaces are readable; private ones need login. Try the CQL search endpoint."
