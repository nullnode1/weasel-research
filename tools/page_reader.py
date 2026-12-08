# =============================================================================
# tools/page_reader.py - Read a web page
# =============================================================================

from core.security import sanitize_text        # Sanitize
from tools.common import safe_get, html_to_text, last_error  # Shared helpers


SCHEMA = {
    "type": "function",
    "function": {
        "name": "read_page",
        "description": "Read a web page's text content by URL.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Page URL"},
                "max_chars": {"type": "integer", "description": "Max characters to return"},
            },
            "required": ["url"],
        },
    },
}


def run(args: dict) -> str:
    """Read a page and return its text. Accepts url/max_chars (TR fallback: maks_karakter)."""
    url = args.get("url", "")
    cap_raw = args.get("max_chars", args.get("maks_karakter", 6000))
    try:
        cap = max(500, min(int(cap_raw), 12000))
    except Exception:
        cap = 6000
    resp = safe_get(url)
    if resp is None:
        return f"Page failed: {url} ({last_error() or 'no response'})"
    if resp.status_code != 200:
        return f"HTTP {resp.status_code}: {url}"
    title, text = html_to_text(resp.text)
    text = sanitize_text(text, max_len=cap)
    return f"TITLE: {title}\nURL: {url}\n\n{text}"

