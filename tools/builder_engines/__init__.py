# =============================================================================
# tools/builder_engines/__init__.py - Website-builder platform detectors
# -----------------------------------------------------------------------------
# SaaS site builders: Wix, Squarespace, Webflow.
# =============================================================================

from tools.builder_engines.wix import Wix
from tools.builder_engines.squarespace import Squarespace
from tools.builder_engines.webflow import Webflow

DETECTORS = [Wix(), Squarespace(), Webflow()]

__all__ = ["DETECTORS", "Wix", "Squarespace", "Webflow"]
