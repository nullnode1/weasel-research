# =============================================================================
# tools/cms_engines/engines.py - CMS platform detectors (category: cms)
# -----------------------------------------------------------------------------
# General-purpose content-management systems: WordPress, Drupal, Ghost, Joomla.
# Each lives in its own module. Other categories have their own packages:
# wiki_engines, docs_engines, ecommerce_engines, builder_engines, static_engines.
# All are aggregated by tools/site_fingerprint.
#
# Forums are NOT a CMS category here: forum software (Discourse, Flarum, XenForo,
# vBulletin, MyBB, phpBB) is handled by tools/forum_engines, where every engine is
# detected and read. Having a lone Discourse detector in this package made the two
# lists asymmetric without adding anything — `forum_info` already covers six
# engines, and `forum_profile` reads the profiles.
# =============================================================================

from tools.cms_engines.wordpress import WordPress
from tools.cms_engines.drupal import Drupal
from tools.cms_engines.ghost import Ghost
from tools.cms_engines.joomla import Joomla

DETECTORS = [WordPress(), Drupal(), Ghost(), Joomla()]

__all__ = ["DETECTORS", "WordPress", "Drupal", "Ghost", "Joomla"]


