# =============================================================================
# tools/search_engines/brave.py - Brave Search HTML backend (no API key)
# -----------------------------------------------------------------------------
# Uses the public brave.com/search HTML page (not the paid API). Brave has its
# own independent index, which helps with niche/technical queries.
# =============================================================================

from urllib.parse import urlencode
from bs4 import BeautifulSoup
from tools.common import safe_get
from tools.search_engines.base import SearchEngine


class Brave(SearchEngine):
    NAME = "brave"

    def search(self, query: str, count: int = 5) -> list:
        out = []
        self.last_error = ""
        try:
            url = "https://search.brave.com/search?" + urlencode({"q": query})
            diag = {}
            resp = safe_get(url, headers={"Accept": "text/html"}, diag=diag)
            if resp is None:
                self.last_error = diag.get("error") or "request failed"
            elif resp.status_code == 429:
                self.last_error = "HTTP 429 (Brave rate-limited this IP)"
            elif resp.status_code != 200:
                self.last_error = f"HTTP {resp.status_code}"
            else:
                soup = BeautifulSoup(resp.text, "html.parser")
                # Brave result blocks: a.snippet-title / div.snippet
                for block in soup.select("div.snippet")[:count]:
                    a = block.select_one("a.snippet-title, a[href^='http']")
                    if not a or not a.get("href"):
                        continue
                    p = block.select_one(".snippet-description, .snippet-content")
                    out.append(self.result(
                        a.get_text(strip=True), a.get("href", ""),
                        p.get_text(strip=True) if p else ""))
                if not out:
                    self.last_error = "layout changed / JS-only page"
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
        if out:
            self.last_error = ""
        return out
