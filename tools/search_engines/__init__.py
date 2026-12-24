# =============================================================================
# tools/search_engines/__init__.py - Free search-engine backend package
# -----------------------------------------------------------------------------
# One module per backend (DuckDuckGo and Bing). The registry
# coordinates them (sequential fallback in "auto", or parallel via search_many).
# =============================================================================

from tools.search_engines import registry

__all__ = ["registry"]
