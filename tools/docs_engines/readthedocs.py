# =============================================================================
# tools/docs_engines/readthedocs.py - Read the Docs / Sphinx / MkDocs detector
# -----------------------------------------------------------------------------
# Technical documentation built with Sphinx or MkDocs and often hosted on
# readthedocs.io. Pages are at /en/latest/<section>.html; a search index and
# sitemap.xml are usually available; Sphinx also publishes objects.inv.
# =============================================================================

from tools._engine_base import CmsEngine


class ReadTheDocs(CmsEngine):
    NAME = "Read the Docs / Sphinx / MkDocs"
    CATEGORY = "docs"
    SIGNATURES = ("readthedocs", "sphinx", "mkdocs", "_static/", "_sources/")
    PATTERNS = (r'<meta[^>]+name="generator"[^>]+(sphinx|mkdocs)',)
    API = "Sitemap: /sitemap.xml ; search index: /searchindex.js ; Sphinx: objects.inv"
    NOTES = "Technical docs (API/library manuals). Prefer /sitemap.xml and the built-in search index."
