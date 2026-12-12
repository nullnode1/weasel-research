# =============================================================================
# tools/ecommerce_engines/magento.py - Adobe Commerce / Magento detector
# -----------------------------------------------------------------------------
# Magento (now Adobe Commerce) stores expose /rest/V1/... JSON, static frontend
# assets under /static/version..., and require.js based storefronts.
# =============================================================================

from tools._engine_base import CmsEngine


class Magento(CmsEngine):
    NAME = "Adobe Commerce / Magento"
    CATEGORY = "ecommerce"
    SIGNATURES = ("magento", "mage/cookies", "/static/version", "requirejs/require",
                  "data-mage-init")
    PATTERNS = (r'<meta[^>]+name="generator"[^>]+magento', r'/pub/static/')
    API = "REST: /rest/V1/products?searchCriteria[filter_groups]... ; GraphQL: /graphql"
    NOTES = "Enterprise e-commerce. Public catalog may be reachable via GraphQL /graphql or the search page."
