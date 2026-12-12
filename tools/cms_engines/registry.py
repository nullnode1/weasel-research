# =============================================================================
# tools/cms_engines/registry.py - Backward-compatible registry shim
# -----------------------------------------------------------------------------
# The real, category-aware registry is tools/site_fingerprint.py (it combines
# wiki/docs/cms/ecommerce/builder/static detectors). This shim keeps the old
# `from tools.cms_engines import registry; registry.detect(...)` working.
# =============================================================================

from tools import site_fingerprint


def detect(domain, html=None, category=None):
    return site_fingerprint.detect(domain, html=html, category=category)


def engine_names():
    return site_fingerprint.names()


def categories():
    return site_fingerprint.categories()

