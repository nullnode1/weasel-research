# =============================================================================
# tools/page_snapshot.py - Save a cleaned text snapshot of a page to a file
# -----------------------------------------------------------------------------
# Why a separate tool: read_page returns text to the model (token cost, capped),
# while a snapshot keeps the WHOLE cleaned page on disk for later re-reading or for
# the user to open. Both share the same extractor, so the saved file is exactly the
# text the agent would have seen — no menus, ads or cookie banners.
# =============================================================================

import re
import time

from core.security import sanitize_text, safe_write_report, clean_untrusted
from tools.common import fetch_text, html_to_text, arg


SCHEMA = {
    "type": "function",
    "function": {
        "name": "snapshot_page",
        "description": (
            "Download a web page, extract its main text and save it as a Markdown "
            "file in the reports folder. Use when you want to KEEP the full page "
            "(longer than a read_page result) or to cite it later. Returns the saved "
            "path plus a short preview of the content."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full page URL to snapshot"},
                "filename": {"type": "string",
                             "description": "Optional file name (no path); a slug of the title is used otherwise"},
            },
            "required": ["url"],
        },
    },
}


# Give the model enough of the saved text to reason about without paying for the
# whole page again — the full copy is on disk and can be re-read by filename.
_PREVIEW_CHARS = 1500


def _slug(text: str, fallback: str = "page") -> str:
    """URL/title -> a short, filesystem-safe stem."""
    text = re.sub(r"^\w+://", "", text or "")
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_")
    return (text[:60] or fallback)


def run(args: dict) -> str:
    """Snapshot a page and save it. Accepts url/filename (TR fallback: dosya)."""
    url = str(arg(args, "url", "adres")).strip()
    if not url:
        return "url is required."

    html, err = fetch_text(url)
    if err:
        # Name the URL and the reason: "Snapshot failed:" with no URL hid which
        # fetch actually failed when the agent retried a few candidates.
        hint = (" Try archive_lookup(url) or browser_fetch if the site blocks bots."
                if err.startswith("HTTP") else "")
        return f"Snapshot failed for {url}: {err}.{hint}"

    # Same extractor read_page uses, so the saved text matches what the agent sees.
    from tools.article_extract import extract_with_fallback
    title, text = extract_with_fallback(html, html_to_text)
    text = sanitize_text(text, max_len=200_000)
    if len(text.strip()) < 80:
        return (f"Snapshot of {url} is empty: the page text is too short "
                f"({len(text.strip())} chars). It may be JavaScript-rendered — "
                "use browser_fetch instead.")

    filename = str(args.get("filename") or args.get("dosya") or "").strip()
    if not filename:
        # Title slug first (readable), timestamp appended so two snapshots of the
        # same site never overwrite each other.
        stem = _slug(title, "") or _slug(url.split("://", 1)[-1].split("/")[0])
        filename = f"snapshot_{stem}_{time.strftime('%Y%m%d_%H%M%S')}"

    # Title is page-controlled: sanitise it before it lands in the saved file (which
    # the reports screen renders as Markdown) and in the preview returned to the model.
    header = (f"# Page Snapshot\n\n**Source:** {url}\n**Title:** {sanitize_text(title, 300)}\n"
              f"**Saved:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n---\n\n")
    try:
        path = safe_write_report(filename, header + text)
    except Exception as e:
        return f"Snapshot fetched but could not be saved: {type(e).__name__}: {e}"

    preview = clean_untrusted(text[:_PREVIEW_CHARS], _PREVIEW_CHARS + 200)
    more = "" if len(text) <= _PREVIEW_CHARS else f"\n…({len(text)} chars total saved)"
    title_block = clean_untrusted(sanitize_text(title, 300), 400) if title else ""
    return (f"Saved: {path}\n{title_block}\nChars: {len(text)}\n\n"
            f"{preview}{more}")
