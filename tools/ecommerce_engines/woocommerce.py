# =============================================================================
# tools/ecommerce_engines/woocommerce.py - WooCommerce (WordPress shop) detector
# -----------------------------------------------------------------------------
# WooCommerce is a WordPress plugin, so the page also carries WordPress markers.
# Useful endpoints: the WP REST API for products and the Store API.
# =============================================================================

from tools._engine_base import CmsEngine


class WooCommerce(CmsEngine):
    NAME = "WooCommerce (WordPress shop)"
    CATEGORY = "ecommerce"
    SIGNATURES = ("wc-block", "wp-content/plugins/woocommerce",
                  "wc-api", "add-to-cart=yes", "woocommerce-page")
    PATTERNS = (r'/wp-json/wc/store/', r'class="[^"]*woocommerce')
    API = ("Store API: /wp-json/wc/store/products ; WP REST: /wp-json/wc/v3/products "
           "(needs key) ; /?s=<q>&post_type=product")
    NOTES = "WordPress-based store. /wp-json/wc/store/products lists public products."
