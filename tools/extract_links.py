# =============================================================================
# tools/extract_links.py - Extract all outbound links from a web page
# Very useful for person research: a profile page often links to socials/blogs.
# =============================================================================

from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from core.security import sanitize_text, clean_untrusted
from tools.common import fetch_text, arg


SCHEMA = {
    "type": "function",
    "function": {
        "name": "extract_links",
        "description": "Extract all links (socials, blogs, emails handled as links) from a page. Great for profiling.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Page URL to extract links from"},
                "same_domain": {"type": "boolean", "description": "Only keep links on the same domain (default false)"},
            },
            "required": ["url"],
        },
    },
}


def run(args: dict) -> str:
    """Extract links from a page."""
    url = str(arg(args, "url", "adres")).strip()
    raw_same = args.get("same_domain", False)
    if isinstance(raw_same, str):
        same_only = raw_same.strip().lower() in ("1", "true", "yes", "on")
    else:
        same_only = bool(raw_same)
    if not url:
        return "URL is empty."

    html, err = fetch_text(url)
    if err:
        return f"Page failed: {url} ({err})"

    base_host = urlparse(url).hostname or ""
    soup = BeautifulSoup(html, "html.parser")

    seen = set()
    out = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:")):
            # keep mailto separately
            if href.startswith("mailto:"):
                key = href
                if key not in seen:
                    seen.add(key)
                    out.append(f"- email: {href[7:]}")
            continue
        full = urljoin(url, href)
        host = urlparse(full).hostname or ""
        if same_only and host != base_host:
            continue
        if full in seen:
            continue
        seen.add(full)
        text = a.get_text(strip=True)[:40]
        out.append(f"- {text}  →  {full}")

    if not out:
        return f"No links found on {url}"
    # Anchor text and mailto targets are page-controlled: keep the header (the URL is
    # the caller's own) but wrap the extracted lines as untrusted data.
    listing = clean_untrusted(sanitize_text("\n".join(out[:120]), 5800), 6000)
    return f"Links on {url} ({len(out)}):\n{listing}"
