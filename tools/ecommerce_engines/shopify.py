# =============================================================================
# tools/ecommerce_engines/shopify.py - Shopify detector
# =============================================================================

from tools._engine_base import CmsEngine


class Shopify(CmsEngine):
    NAME = "Shopify"
    CATEGORY = "ecommerce"
    SIGNATURES = ("cdn.shopify.com", "shopify.com", "myshopify.com", "shopify-section")
    API = "Public products.json: /products.json ; collections.json"
    NOTES = "E-commerce. Useful for product/store research; /products.json lists items."
