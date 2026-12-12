# =============================================================================
# tools/cms_engines/drupal.py - Drupal detector
# =============================================================================

from tools._engine_base import CmsEngine


class Drupal(CmsEngine):
    NAME = "Drupal"
    CATEGORY = "cms"
    SIGNATURES = ("drupal", "/sites/default/files", "drupal-settings-json")
    PATTERNS = (r'<meta[^>]+generator[^>]+drupal',)
    API = "JSON:API: /jsonapi/node/article, /jsonapi/user/user"
    NOTES = "Government/edu sites often use Drupal. Try /user/register or /jsonapi."
