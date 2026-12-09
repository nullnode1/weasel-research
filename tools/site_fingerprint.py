# =============================================================================
# tools/site_fingerprint.py - Central platform fingerprinting registry
# -----------------------------------------------------------------------------
# Combines every category package into one detector list:
#   wiki_engines, docs_engines, cms_engines, ecommerce_engines,
#   builder_engines, static_engines   (and forum detection lives in forum_engines)
# The cms_info tool uses this to tell the agent WHAT KIND of site it is (category)
# and HOW to read it (API/endpoints).
#
# Adding a whole new category? Create tools/<cat>_engines/ with DETECTORS and add
# it to the imports + ALL_DETECTORS list here. Fully modular.
# =============================================================================

from tools.common import safe_get
from tools.forum_engines.base import BROWSER_HEADERS
from tools._engine_base import CATEGORIES

from tools.wiki_engines import DETECTORS as WIKI_DETECTORS
from tools.docs_engines import DETECTORS as DOCS_DETECTORS
from tools.cms_engines import DETECTORS as CMS_DETECTORS
from tools.ecommerce_engines import DETECTORS as ECOM_DETECTORS
from tools.builder_engines import DETECTORS as BUILDER_DETECTORS
from tools.static_engines import DETECTORS as STATIC_DETECTORS


# Specific knowledge-base / docs detectors first, then CMS, then builders, etc.
ALL_DETECTORS = (
    WIKI_DETECTORS + DOCS_DETECTORS + CMS_DETECTORS
    + ECOM_DETECTORS + BUILDER_DETECTORS + STATIC_DETECTORS
)


def names() -> list:
    """All detector display names, in order."""
    return [e.NAME for e in ALL_DETECTORS]


def categories() -> tuple:
    return CATEGORIES


def _fetch_home(domain: str) -> str:
    """Fetch a site's home page HTML (best effort)."""
    base = f"https://{domain.strip('/')}"
    resp = safe_get(base, headers=BROWSER_HEADERS)
    if resp is not None and resp.status_code == 200:
        return resp.text or ""
    return ""


def detect(domain: str, html: str = None, category: str = None) -> list:
    """Return matching detector info() dicts for a site.

    ``html`` may be supplied to avoid a network fetch (used by tests).
    ``category`` optionally filters to one category (e.g. "wiki", "docs").
    """
    if html is None:
        html = _fetch_home(domain)
    if not html:
        return []
    want = (category or "").strip().lower() or None
    matches = []
    for engine in ALL_DETECTORS:
        try:
            if engine.detect(html, domain):
                info = engine.info()
                if want and info.get("category") != want:
                    continue
                matches.append(info)
        except Exception:
            continue
    return matches


def engines_for_category(category: str) -> list:
    """Return the detector instances for one category (e.g. 'wiki')."""
    return [e for e in ALL_DETECTORS if e.CATEGORY == category]
