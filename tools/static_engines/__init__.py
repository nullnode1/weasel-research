# =============================================================================
# tools/static_engines/__init__.py - Static-site generator detectors
# -----------------------------------------------------------------------------
# Static site generators: Hugo, Jekyll, Astro, Eleventy, Gatsby, Next.js.
# =============================================================================

from tools.static_engines.static_site import StaticSite

DETECTORS = [StaticSite()]

__all__ = ["DETECTORS", "StaticSite"]
