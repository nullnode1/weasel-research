# =============================================================================
# tools/ecommerce_engines/shopier.py - Shopier (Turkish storefront) detector
# -----------------------------------------------------------------------------
# Shopier is a popular Turkish e-commerce / payment storefront. Store pages live
# under shopier.com and product pages carry /shopier-profil or similar markers.
# =============================================================================

from tools._engine_base import CmsEngine


class Shopier(CmsEngine):
    NAME = "Shopier"
    CATEGORY = "ecommerce"
    SIGNATURES = ("shopier.com", "shopier-profil", "cdn.shopier")
    PATTERNS = (r'shopier\.com/(magaza|shop|urun)/',)
    API = "Store pages: shopier.com/shop/<name> ; product pages under /urun/"
    NOTES = "Turkish e-commerce storefront. Read store/product pages directly; no public list API."
