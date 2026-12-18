# =============================================================================
# tools/search_engines/wikipedia.py - Wikipedia search backend (no API key)
# -----------------------------------------------------------------------------
# Wikipedia's own search API is excellent for technical / niche TERMS that
# generic web engines miss (e.g. chip names, firmware, drivers). Uses the public
# MediaWiki action=opensearch endpoint (returns title + snippet + URL).
# =============================================================================

import json
from urllib.parse import urlencode
from tools.common import safe_get
from tools.search_engines.base import SearchEngine


class WikipediaSearch(SearchEngine):
    NAME = "wikipedia"

    def search(self, query: str, count: int = 5) -> list:
        out = []
        self.last_error = ""
        for lang in ("en", "tr"):
            try:
                url = f"https://{lang}.wikipedia.org/w/api.php?" + urlencode({
                    "action": "opensearch", "search": query, "limit": count,
                    "namespace": 0, "format": "json",
                })
                diag = {}
                resp = safe_get(url, headers={"Accept": "application/json"}, diag=diag)
                if resp is None:
                    self.last_error = diag.get("error") or "request failed"
                    continue
                if resp.status_code != 200:
                    self.last_error = f"HTTP {resp.status_code}"
                    continue
                data = json.loads(resp.text)
                # opensearch returns [query, [titles], [snippets], [urls]]
                if isinstance(data, list) and len(data) >= 4:
                    for title, snip, link in zip(data[1], data[2], data[3]):
                        out.append(self.result(title, link, snip))
                if len(out) >= count:
                    break
            except Exception as e:
                self.last_error = f"{type(e).__name__}: {e}"
                continue
        if out:
            self.last_error = ""
        return out[:count]
