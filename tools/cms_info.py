# =============================================================================
# tools/cms_info.py - Detect which CMS / platform a site runs
# -----------------------------------------------------------------------------
# Lets the agent understand a site before researching it: what CMS / wiki / docs
# platform it uses (WordPress, Drupal, Ghost, Wix, MediaWiki, Confluence,
# DokuWiki, BookStack, GitBook, Read the Docs, Joomla, Shopify, Squarespace,
# Webflow, static sites, forums ...) and the most useful content/search APIs.
# Detectors live in per-category packages (tools/wiki_engines, docs_engines,
# cms_engines, ecommerce_engines, builder_engines, static_engines) and are
# combined by tools/site_fingerprint.py.
# =============================================================================

from urllib.parse import urlparse
from tools import site_fingerprint


SCHEMA = {
    "type": "function",
    "function": {
        "name": "cms_info",
        "description": (
            "Detect which CMS / platform a site runs and get its useful content/search "
            "API endpoints. Covers CMS (WordPress, Drupal, Ghost, Joomla), e-commerce "
            "(Shopify), builders (Wix, Squarespace, Webflow), wikis (MediaWiki, "
            "Confluence, DokuWiki) and docs platforms (BookStack, GitBook, Read the "
            "Docs), plus static sites and forums. Give the domain or URL."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Site domain or full URL"},
                "category": {
                    "type": "string",
                    "enum": ["cms", "wiki", "docs", "ecommerce", "builder", "forum", "static"],
                    "description": "Optional: only report matches in this category (e.g. 'wiki', 'docs')",
                },
            },
            "required": ["domain"],
        },
    },
}


def run(args: dict) -> str:
    """Return the detected platform(s) and useful API hints for a domain."""
    domain = str(args.get("domain", "")).strip()
    if not domain:
        return "domain is required."
    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    domain = domain.strip("/")

    category = str(args.get("category", "")).strip().lower() or None
    matches = site_fingerprint.detect(domain, category=category)
    supported = ", ".join(site_fingerprint.names())

    if not matches:
        extra = f" in category '{category}'" if category else ""
        return (f"Could not fingerprint a known platform{extra} for {domain} "
                "(site may block bots, be offline, or use an unsupported platform).\n"
                f"Known platforms: {supported}.\n"
                "Fallback: use read_page / web_search / search_site on the site.")

    out = [f"Detected platform for {domain}:"]
    for m in matches:
        cat = m.get("category", "")
        out.append(f"- {m['name']}" + (f"  [{cat}]" if cat else ""))
        if m.get("api"):
            out.append(f"    API: {m['api']}")
        if m.get("notes"):
            out.append(f"    Tip: {m['notes']}")
    out.append("\nUse the API endpoints above to fetch structured content for research.")
    return "\n".join(out)

