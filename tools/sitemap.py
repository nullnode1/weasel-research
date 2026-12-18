# =============================================================================
# tools/sitemap.py - Discover URLs from a site's robots.txt + sitemap.xml
# -----------------------------------------------------------------------------
# Research often starts with "which pages exist on this site?". Search engines
# index only part of a site; a sitemap lists the pages the owner declares,
# including forum threads, docs and product pages. This tool reads robots.txt
# for Sitemap: entries, falls back to common sitemap paths, follows a sitemap
# index to its child sitemaps, and returns a filtered URL list.
#
# The fetched XML/URLs are untrusted third-party data: the listing is wrapped in
# an <untrusted> block before it reaches the model.
# =============================================================================

import html
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from core.security import is_safe_url, sanitize_text, clean_untrusted
from tools.common import fetch_text, arg


SCHEMA = {
    "type": "function",
    "function": {
        "name": "sitemap",
        "description": (
            "Discover page URLs on a site from robots.txt and sitemap.xml (including "
            "sitemap indexes). Useful for finding docs, forum threads or product pages "
            "that search results miss. Returns URLs wrapped as untrusted data."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string",
                        "description": "Site root URL/domain (or a direct sitemap URL)"},
                "contains": {"type": "string",
                             "description": "Optional case-insensitive substring filter on URLs"},
                "limit": {"type": "integer",
                          "description": "Max URLs to return (default 50, max 200)"},
                "max_sitemaps": {"type": "integer",
                                 "description": "Max sitemap files to fetch (default 5, max 10)"},
            },
            "required": ["url"],
        },
    },
}

_LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.IGNORECASE)


def _parse_sitemap(text: str) -> tuple:
    """Return (locs, is_index) for a sitemap/sitemap-index/plain URL list."""
    text = (text or "").strip()
    if not text:
        return [], False
    try:
        root = ET.fromstring(text)
    except Exception:
        # Not well-formed XML: accept a plain-text URL list or extract <loc> tags.
        if "<loc" in text.lower():
            locs = [html.unescape(x) for x in _LOC_RE.findall(text)]
            return locs, False
        locs = [ln.strip() for ln in text.splitlines()
                if ln.strip().startswith(("http://", "https://"))]
        return locs, False
    tag = root.tag.lower()
    is_index = tag.endswith("sitemapindex")
    locs = []
    for el in root.iter():
        if el.tag.lower().endswith("loc") and el.text and el.text.strip():
            locs.append(el.text.strip())
    return locs, is_index


def _robots_sitemaps(origin: str) -> list:
    """Read Sitemap: lines from <origin>/robots.txt (best effort)."""
    text, err = fetch_text(origin + "/robots.txt", retries=1)
    if err or not text:
        return []
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line.lower().startswith("sitemap:"):
            value = line.split(":", 1)[1].strip()
            if value.startswith(("http://", "https://")):
                out.append(value)
    return out


def _dedupe(items: list) -> list:
    seen, out = set(), []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def run(args: dict) -> str:
    """Discover URLs from robots.txt + sitemap.xml for a site."""
    raw = str(arg(args, "url", "adres")).strip()
    if not raw:
        return "url is required."
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw

    ok, reason = is_safe_url(raw)
    if not ok:
        return f"Blocked URL (SSRF guard): {reason}"

    try:
        limit = max(1, min(int(args.get("limit", 50) or 50), 200))
    except Exception:
        limit = 50
    try:
        max_sitemaps = max(1, min(int(args.get("max_sitemaps", 5) or 5), 10))
    except Exception:
        max_sitemaps = 5
    contains = str(args.get("contains", "") or "").strip().lower()

    parsed = urlparse(raw)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    path_low = parsed.path.lower()
    looks_like_sitemap = (path_low.endswith(".xml")
                          or "sitemap" in path_low)

    if looks_like_sitemap:
        queue = [raw]
    else:
        queue = _robots_sitemaps(origin)
        queue += [
            origin + "/sitemap.xml",
            origin + "/sitemap_index.xml",
            origin + "/sitemap-index.xml",
            origin + "/wp-sitemap.xml",
        ]
    queue = _dedupe(queue)[:max_sitemaps * 2]

    seen_sitemaps, used, tried = set(), [], []
    urls, seen_urls = [], set()
    processed = 0

    while queue and processed < max_sitemaps and len(urls) < limit:
        sm = queue.pop(0)
        if sm in seen_sitemaps:
            continue
        seen_sitemaps.add(sm)
        ok_sm, why_sm = is_safe_url(sm)
        if not ok_sm:
            tried.append(f"{sm} -> blocked ({why_sm})")
            continue
        text, err = fetch_text(sm, retries=1)
        if err:
            tried.append(f"{sm} -> {err}")
            continue
        locs, is_index = _parse_sitemap(text)
        if not locs:
            tried.append(f"{sm} -> no <loc> entries")
            continue
        processed += 1
        used.append(sm)
        if is_index:
            for child in locs:
                if child not in seen_sitemaps and child not in queue:
                    queue.append(child)
            continue
        for loc in locs:
            if contains and contains not in loc.lower():
                continue
            if loc not in seen_urls:
                seen_urls.add(loc)
                urls.append(loc)
                if len(urls) >= limit:
                    break

    if not urls:
        detail = "; ".join(tried[:6]) or "no sitemap files found"
        return (f"No sitemap URLs found for {origin}.\n"
                f"Tried: {sanitize_text(detail, 1000)}\n"
                "The site may not publish a sitemap, or it may be behind a bot wall.")

    sources = sanitize_text(", ".join(used[:5]), 500)
    listing = clean_untrusted("\n".join(urls), 6000)
    return (f"Site map for {origin}: {len(urls)} URL(s) "
            f"from {len(used)} sitemap(s)\nSources: {sources}\n\n{listing}")
