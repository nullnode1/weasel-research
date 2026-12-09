# =============================================================================
# tools/cms_engines/base.py - Backward-compatible shim
# -----------------------------------------------------------------------------
# The shared base now lives in tools/_engine_base.py so every category package
# (wiki_engines, docs_engines, cms_engines, ...) can share it. This shim re-
# exports it so old imports keep working.
# =============================================================================

from tools._engine_base import CmsEngine, CATEGORIES

__all__ = ["CmsEngine", "CATEGORIES"]

