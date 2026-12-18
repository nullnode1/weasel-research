# =============================================================================
# tools/archive_lookup.py - Read a page from web archives (Wayback / archive.today)
# -----------------------------------------------------------------------------
# When a live page is blocked (403/Cloudflare), an archived copy may still be
# readable. This tool fetches the newest Wayback snapshot and returns its text.
# =============================================================================

import json
from urllib.parse import quote
from core.security import sanitize_text, clean_untrusted
from tools.common import safe_get, html_to_text


SCHEMA = {
    "type": "function",
    "function": {
        "name": "archive_lookup",
        "description": "Fetch an archived (Wayback Machine) copy of a URL — useful when the live page is 403/Cloudflare.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The live URL to look up in the archive"},
                "max_chars": {"type": "integer", "description": "Max characters to return"},
            },
            "required": ["url"],
        },
    },
}


def run(args: dict) -> str:
    """Look up an archived copy."""
    url = str(args.get("url", "")).strip()
    if not url:
        return "URL is empty."
    try:
        cap = max(800, min(int(args.get("max_chars", 6000)), 12000))
    except Exception:
        cap = 6000

    # 1) Ask the Wayback availability API for the closest snapshot
    api = f"https://archive.org/wayback/available?url={quote(url, safe='')}"
    resp = safe_get(api, headers={"Accept": "application/json"})
    snapshot = ""
    if resp is not None and resp.status_code == 200:
        try:
            data = json.loads(resp.text)
            snap = data.get("archived_snapshots", {}).get("closest", {})
            if snap.get("available") and snap.get("url"):
                snapshot = snap["url"]
        except Exception:
            pass

    if not snapshot:
        return (f"No archived snapshot found for: {url}\n"
                "Try opening the page in a browser, or use a different source.")

    # 2) Fetch the snapshot (prefer id_ suffix for raw content)
    raw_url = snapshot.replace("/http", "id_/http", 1) if "/http" in snapshot else snapshot
    page = safe_get(raw_url)
    if page is None or page.status_code != 200:
        page = safe_get(snapshot)
    if page is None or page.status_code != 200:
        return f"Snapshot exists but could not be fetched: {snapshot}"

    title, text = html_to_text(page.text)
    text = sanitize_text(text, max_len=cap)
    # The archived page (and its <title>) is untrusted third-party content: wrap the
    # body and title as data so a hostile <title> cannot inject instructions.
    title_block = clean_untrusted(sanitize_text(title, 300), 400) if title else ""
    return (f"ARCHIVED COPY ({snapshot})\n{title_block}\n"
            f"URL: {url}\n\n{clean_untrusted(text, cap + 300)}")
