# =============================================================================
# tools/wiki_engines/dokuwiki.py - DokuWiki detector
# -----------------------------------------------------------------------------
# Lightweight wiki (no database). Pages use /doku.php?id=<page> and edit links
# at /doku.php?id=<page>&do=edit. Has an XML-RPC and a /lib/exe/ export path.
# =============================================================================

from tools._engine_base import CmsEngine


class DokuWiki(CmsEngine):
    NAME = "DokuWiki"
    CATEGORY = "wiki"
    SIGNATURES = ("dokuwiki", "/doku.php", "lib/exe/css.php")
    PATTERNS = (r'<meta[^>]+generator[^>]+dokuwiki',)
    API = "Pages: /doku.php?id=<page> ; raw: /_export/raw/<page> ; search: /doku.php?do=search&q=<q>"
    NOTES = "File-based wiki. Use ?do=search for search and /_export/raw/ for plain text."
