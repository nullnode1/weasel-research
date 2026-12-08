# =============================================================================
# tools/page_snapshot.py - Save a cleaned text snapshot of a page to a file
# =============================================================================

import time
from core.security import sanitize_text, safe_write_report
from tools.common import safe_get, html_to_text, last_error


SCHEMA = {
    "type": "function",
    "function": {
        "name": "snapshot_page",
        "description": "Save a cleaned text snapshot of a web page to a file.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "filename": {"type": "string", "description": "Optional filename"},
            },
            "required": ["url"],
        },
    },
}


def run(args: dict) -> str:
    """Snapshot a page and save it. Accepts url/filename (TR fallback: dosya)."""
    url = args.get("url", "")
    resp = safe_get(url)
    if resp is None:
        return f"Snapshot failed: {url} ({last_error() or 'no response'})"
    title, text = html_to_text(resp.text)
    text = sanitize_text(text, max_len=40000)

    filename = args.get("filename") or args.get("dosya") or ""
    if not filename:
        host = url.split("://")[-1].split("/")[0]
        filename = f"snapshot_{host}_{int(time.time())}"

    header = f"# Page Snapshot\nSource: {url}\nTitle: {title}\n\n"
    path = safe_write_report(filename, header + text)
    return f"Saved: {path}\nTitle: {title}\n{text[:400]}..."
