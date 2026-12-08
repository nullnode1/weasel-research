# =============================================================================
# tools/common.py - Shared helpers for all tools
# -----------------------------------------------------------------------------
# Core building blocks every tool uses: safe HTTP GET/POST, HTML to text.
# =============================================================================

import requests                          # HTTP
from bs4 import BeautifulSoup            # HTML
from core.security import is_safe_url    # SSRF guard


# Browser-like headers
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/122.0 Safari/537.36 DeepResearch/1.0"),
    "Accept-Language": "en",
}

TIMEOUT = 10              # seconds per request
MAX_DOWNLOAD = 2_000_000  # ~2 MB


def safe_get(url: str, method: str = "GET", data: dict = None, headers: dict = None):
    """Safe HTTP request (returns None on error). Guards against SSRF."""
    ok, _ = is_safe_url(url)
    if not ok:
        return None
    try:
        h = dict(HEADERS)
        if headers:
            h.update(headers)              # extra headers
        if method.upper() == "POST":
            resp = requests.post(url, headers=h, data=data, timeout=TIMEOUT, stream=True)
        else:
            resp = requests.get(url, headers=h, timeout=TIMEOUT, stream=True)

        # Redirect target must also be safe
        ok2, _ = is_safe_url(resp.url)
        if not ok2:
            resp.close()
            return None

        content = resp.raw.read(MAX_DOWNLOAD, decode_content=True)
        resp._content = content
        return resp
    except Exception:
        return None


def html_to_text(html: str) -> tuple:
    """Convert HTML to (title, plain text)."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    text = soup.get_text(separator="\n")
    return title, text
