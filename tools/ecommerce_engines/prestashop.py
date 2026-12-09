# =============================================================================
# tools/ecommerce_engines/prestashop.py - PrestaShop detector
# -----------------------------------------------------------------------------
# PrestaShop storefronts load /themes/<name>/assets, modules/prestashop, and
# expose /module/... routes; a version marker is often in the generator meta.
# =============================================================================

from tools._engine_base import CmsEngine


class PrestaShop(CmsEngine):
    NAME = "PrestaShop"
    CATEGORY = "ecommerce"
    SIGNATURES = ("prestashop", "/themes/classic/assets", "var prestashop",
                  "modules/ps_")
    PATTERNS = (r'<meta[^>]+generator[^>]+prestashop',)
    API = "Product pages under /<id>-<slug>.html ; search: /search?controller=search&s=<q>"
    NOTES = "Open-source e-commerce. Use the on-site search (?controller=search) and product URLs."
