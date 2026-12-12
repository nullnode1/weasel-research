# =============================================================================
# tools/_engine_base.py - Shared base for all platform-engine packages
# -----------------------------------------------------------------------------
# One tiny base for every "engine" family (wiki, docs, cms, ecommerce, builder,
# static, forum detectors). Keeping the base here means the category packages
# (tools/wiki_engines, tools/docs_engines, ...) stay self-contained and avoid
# duplicating detect()/info() logic.
#
# A platform detector is a subclass that sets NAME + CATEGORY + SIGNATURES/
# PATTERNS + API/NOTES and (optionally) overrides detect().
# =============================================================================

import re


# Canonical category labels (each maps to a tools/<category>_engines/ package).
CATEGORIES = ("cms", "wiki", "docs", "ecommerce", "builder", "forum", "static")


class CmsEngine:
    """Base detector for one platform / knowledge-base / store."""

    NAME = "generic"
    CATEGORY = "cms"                 # one of CATEGORIES
    SIGNATURES = ()                  # lowercase substrings implying this platform
    PATTERNS = ()                    # optional regexes (case-insensitive)
    API = ""                         # useful content/search endpoints
    NOTES = ""                       # short research guidance

    def detect(self, html: str, url: str = "") -> bool:
        """Return True if the HTML looks like this platform."""
        low = (html or "").lower()
        if any(sig in low for sig in self.SIGNATURES):
            return True
        for pat in self.PATTERNS:
            try:
                if re.search(pat, low, re.I):
                    return True
            except re.error:
                continue
        return False

    def info(self) -> dict:
        """Static description: {name, category, api, notes}."""
        return {"name": self.NAME, "category": self.CATEGORY,
                "api": self.API, "notes": self.NOTES}
