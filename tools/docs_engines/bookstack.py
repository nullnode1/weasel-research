# =============================================================================
# tools/docs_engines/bookstack.py - BookStack detector
# -----------------------------------------------------------------------------
# BookStack is a simple documentation / knowledge-base platform (books -> chapters
# -> pages). Public instances expose /books, /books/<slug>/page/<slug> and a REST
# API at /api/books, /api/search?query=<q> (needs an API token for most).
# =============================================================================

from tools._engine_base import CmsEngine


class BookStack(CmsEngine):
    NAME = "BookStack (docs/books)"
    CATEGORY = "docs"
    SIGNATURES = ("bookstack", "/books/", "bookstack-app")
    PATTERNS = (r'<meta[^>]+name="bookstack',)
    API = "REST (token): /api/books, /api/pages, /api/search?query=<q>"
    NOTES = "Docs organised as books/chapters/pages. Public pages are at /books/<book>/page/<slug>."
