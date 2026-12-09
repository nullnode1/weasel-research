# =============================================================================
# tools/cms_engines/joomla.py - Joomla detector
# =============================================================================

from tools._engine_base import CmsEngine


class Joomla(CmsEngine):
    NAME = "Joomla"
    CATEGORY = "cms"
    SIGNATURES = ("joomla", "/media/system/js/", 'content="joomla')
    PATTERNS = (r'<meta[^>]+generator[^>]+joomla',)
    API = ""
    NOTES = "Classic CMS. /administrator/ backend; authors via /index.php?option=com_users."
