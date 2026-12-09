# =============================================================================
# tools/extract_links.py - Extract all outbound links from a web page
# Very useful for person research: a profile page often links to socials/blogs.
# =============================================================================

from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from core.security import sanitize_text
from tools.common import safe_get, last_error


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
    url = str(args.get("url", "")).strip()
    same_only = bool(args.get("same_domain", False))
    if not url:
        return "URL is empty."

    resp = safe_get(url)
    if resp is None:
        return f"Page failed: {url} ({last_error() or 'no response'})"
    if resp.status_code != 200:
        return f"HTTP {resp.status_code}: {url}"

    base_host = urlparse(url).hostname or ""
    soup = BeautifulSoup(resp.text, "html.parser")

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
    header = f"Links on {url} ({len(out)}):\n"
    return sanitize_text(header + "\n".join(out[:120]), 6000)
