# =============================================================================
# tools/wikipedia.py - Wikipedia topic summary (tr/en)
# =============================================================================

import json
from urllib.parse import quote_plus
from core.security import sanitize_text
from tools.common import safe_get


SCHEMA = {
    "type": "function",
    "function": {
        "name": "wikipedia",
        "description": "Get a topic summary from Wikipedia (try the requested language, then English).",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Topic"},
                "lang": {"type": "string", "description": "Language code: en, tr, de, ..."},
            },
            "required": ["query"],
        },
    },
}


def run(args: dict) -> str:
    """Get a Wikipedia summary. Accepts query/lang (TR fallback: sorgu/dil)."""
    query = str(args.get("query") or args.get("sorgu") or "").strip()
    lang = str(args.get("lang") or args.get("dil") or "en").lower()
    if lang not in ("tr", "en", "de", "fr", "es", "it", "pt", "ru", "ja", "zh", "ar", "fa"):
        lang = "en"

    for try_lang in (lang, "en"):
        resp = safe_get(f"https://{try_lang}.wikipedia.org/api/rest_v1/page/summary/{quote_plus(query)}")
        if resp is not None and resp.status_code == 200:
            try:
                d = json.loads(resp.text)
            except Exception:
                continue
            page = d.get("content_urls", {}).get("desktop", {}).get("page", "")
            return sanitize_text(f"{d.get('title','')}\n{d.get('extract','')}\nURL: {page}", 3000)
    return f"Wikipedia: '{query}' not found."
