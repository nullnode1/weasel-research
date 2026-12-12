# =============================================================================
# tools/wiki_engines/__init__.py - Wiki platform detectors
# -----------------------------------------------------------------------------
# Wiki knowledge-base platforms: MediaWiki (Wikipedia), Confluence, DokuWiki.
# Each is one module subclassing tools._engine_base.CmsEngine (CATEGORY="wiki").
# Exposes DETECTORS for the central site fingerprint.
# =============================================================================

from tools.wiki_engines.mediawiki import MediaWiki
from tools.wiki_engines.confluence import Confluence
from tools.wiki_engines.dokuwiki import DokuWiki

DETECTORS = [MediaWiki(), Confluence(), DokuWiki()]

__all__ = ["DETECTORS", "MediaWiki", "Confluence", "DokuWiki"]
