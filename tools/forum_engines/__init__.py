# =============================================================================
# tools/forum_engines/__init__.py - Forum engine adapters package
# -----------------------------------------------------------------------------
# Each supported forum software is one module that subclasses ForumEngine.
# The registry auto-detects the software and reads the profile. To add a forum
# engine, drop a new module here and register it in registry.ENGINES.
# =============================================================================

from tools.forum_engines import registry

__all__ = ["registry"]
