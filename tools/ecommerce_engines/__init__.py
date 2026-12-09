# =============================================================================
# tools/ecommerce_engines/__init__.py - E-commerce platform detectors
# -----------------------------------------------------------------------------
# Online-store platforms: Shopify, WooCommerce (WordPress shop), Adobe Commerce/
# Magento, Shopier, PrestaShop, BigCommerce. Each is one module subclassing
# tools._engine_base.CmsEngine (CATEGORY="ecommerce").
# =============================================================================

from tools.ecommerce_engines.woocommerce import WooCommerce
from tools.ecommerce_engines.magento import Magento
from tools.ecommerce_engines.shopier import Shopier
from tools.ecommerce_engines.prestashop import PrestaShop
from tools.ecommerce_engines.bigcommerce import BigCommerce
from tools.ecommerce_engines.shopify import Shopify


# Specific shops first; WooCommerce before a generic WordPress match at the
# aggregator level (it also carries WordPress signatures).
DETECTORS = [
    WooCommerce(), Magento(), PrestaShop(), BigCommerce(), Shopier(), Shopify(),
]

__all__ = ["DETECTORS", "WooCommerce", "Magento", "PrestaShop",
           "BigCommerce", "Shopier", "Shopify"]

