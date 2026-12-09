# =============================================================================
# tools/docs_engines/__init__.py - Documentation platform detectors
# -----------------------------------------------------------------------------
# Docs platforms: BookStack, GitBook, Read the Docs / Sphinx / MkDocs.
# Each is one module subclassing tools._engine_base.CmsEngine (CATEGORY="docs").
# =============================================================================

from tools.docs_engines.bookstack import BookStack
from tools.docs_engines.gitbook import GitBook
from tools.docs_engines.readthedocs import ReadTheDocs

DETECTORS = [BookStack(), GitBook(), ReadTheDocs()]

__all__ = ["DETECTORS", "BookStack", "GitBook", "ReadTheDocs"]
