# =============================================================================
# tools/ecommerce_engines/bigcommerce.py - BigCommerce detector
# -----------------------------------------------------------------------------
# BigCommerce storefronts load assets from cdn*.bigcommerce.com and use
# /cart.php, /stencil/ (Stencil themes) routes.
# =============================================================================

from tools._engine_base import CmsEngine


class BigCommerce(CmsEngine):
    NAME = "BigCommerce"
    CATEGORY = "ecommerce"
    SIGNATURES = ("bigcommerce.com", "cdn11.bigcommerce.com", "/stencil/",
                  "bigcommerce-app")
    PATTERNS = (r'<meta[^>]+generator[^>]+bigcommerce',)
    API = "Storefront: /api/storefront/... ; product pages under /products/"
    NOTES = "SaaS e-commerce. Search: /search.php?search_query=<q> ; storefront data via GraphQL."
