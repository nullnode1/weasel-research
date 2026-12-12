# =============================================================================
# tools/search_engines/base.py - Base class for search-engine backends
# -----------------------------------------------------------------------------
# Each free search backend (DuckDuckGo, Bing, Brave web, Mojeek, Startpage,
# SearXNG, Wikipedia search ...) is one module subclassing SearchEngine.
#
# To add an engine:
#   1) Create tools/search_engines/<name>.py
#   2) Subclass SearchEngine: set NAME + implement search(query, count) -> list
#      of {"title","url","snippet"} dicts (never raise; return [] on failure).
#   3) Register it in tools/search_engines/registry.py ENGINES list.
# The web_search tool then tries engines in order until one returns hits.
# =============================================================================


class SearchEngine:
    """One free search backend. Subclasses implement search()."""

    NAME = "generic"

    def __init__(self):
        # Reason this backend last produced nothing (HTTP 403, 429, parse ...).
        # Kept per-instance so parallel runs don't overwrite each other's status
        # (tools.common.last_error() is process-global and unsafe across threads).
        self.last_error = ""

    def search(self, query: str, count: int = 5) -> list:
        """Return up to ``count`` results as [{title, url, snippet}]. Never raise.

        On failure set ``self.last_error`` so the caller can report *why*.
        """
        raise NotImplementedError

    # -- helpers shared by subclasses -------------------------------------
    @staticmethod
    def result(title: str, url: str, snippet: str = "") -> dict:
        return {"title": (title or "").strip(),
                "url": (url or "").strip(),
                "snippet": (snippet or "").strip()}
