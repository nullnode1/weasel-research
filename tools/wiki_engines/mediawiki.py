# =============================================================================
# tools/wiki_engines/mediawiki.py - MediaWiki (Wikipedia/Wikimedia) detector
# =============================================================================

from tools._engine_base import CmsEngine


class MediaWiki(CmsEngine):
    NAME = "MediaWiki (Wikipedia / Wikimedia)"
    CATEGORY = "wiki"
    SIGNATURES = ("mediawiki", "wikipedia.org", "wikimedia", "mw-content-text")
    PATTERNS = (r'<meta[^>]+generator[^>]+mediawiki', r'/wiki/')
    API = "API: /w/api.php?action=query&list=search&srsearch=<q> ; /wiki/Special:Export"
    NOTES = "Wikipedia and its siblings. The wikipedia tool covers summaries; use api.php list=search for deeper queries and page info."
