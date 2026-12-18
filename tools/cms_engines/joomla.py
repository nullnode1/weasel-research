# =============================================================================
# tools/cms_engines/joomla.py - Joomla detector
# =============================================================================

from tools._engine_base import CmsEngine


class Joomla(CmsEngine):
    NAME = "Joomla"
    CATEGORY = "cms"
    SIGNATURES = ("/media/system/js/", 'content="joomla', "option=com_")
    PATTERNS = (r'<meta[^>]+generator[^>]+joomla',)
    API = ""
    NOTES = "Classic CMS. /administrator/ backend; authors via /index.php?option=com_users."
