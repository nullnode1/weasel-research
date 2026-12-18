# =============================================================================
# tools/cms_engines/wordpress.py - WordPress detector
# =============================================================================

from tools._engine_base import CmsEngine


class WordPress(CmsEngine):
    NAME = "WordPress"
    CATEGORY = "cms"
    SIGNATURES = ("wp-content", "wp-includes", "wp-json/wp/v2")
    PATTERNS = (r'<meta[^>]+generator[^>]+wordpress',)
    API = "REST API: /wp-json/wp/v2/posts, /wp-json/wp/v2/users, /wp-json/wp/v2/search"
    NOTES = "Most common CMS. Try /wp-json/wp/v2/users?search=<name> for authors."
