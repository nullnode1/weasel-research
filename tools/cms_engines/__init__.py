# =============================================================================
# tools/cms_engines/__init__.py - CMS platform detectors (category: cms)
# -----------------------------------------------------------------------------
# General CMS detectors (WordPress, Drupal, Ghost, Joomla). Other platform
# categories live in their own packages (wiki_engines, docs_engines,
# ecommerce_engines, builder_engines, static_engines). All are combined by
# tools/site_fingerprint.py.
#
# Forum software is deliberately NOT here: tools/forum_engines covers six engines
# (Discourse, Flarum, XenForo, vBulletin, MyBB, phpBB) for detection AND profile
# reading, so a lone Discourse CMS adapter only made the lists asymmetric.
# =============================================================================

from tools.cms_engines.engines import DETECTORS
from tools.cms_engines.engines import WordPress, Drupal, Ghost, Joomla

# Backward-compatible registry: the real aggregator is tools/site_fingerprint.
from tools import site_fingerprint as _fp


def detect(domain, html=None, category=None):
    return _fp.detect(domain, html=html, category=category)


def engine_names():
    return _fp.names()


def categories():
    return _fp.categories()


__all__ = ["DETECTORS", "detect", "engine_names", "categories",
           "WordPress", "Drupal", "Ghost", "Joomla"]

