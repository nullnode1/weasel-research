# =============================================================================
# tools/search_engines/mojeek.py - Mojeek HTML backend (no API key, independent)
# -----------------------------------------------------------------------------
# Mojeek is an independent index (not Bing/Google), which adds coverage variety.
# =============================================================================

from urllib.parse import urlencode
from bs4 import BeautifulSoup
from tools.common import safe_get
from tools.search_engines.base import SearchEngine


class Mojeek(SearchEngine):
    NAME = "mojeek"

    def search(self, query: str, count: int = 5) -> list:
        out = []
        self.last_error = ""
        try:
            url = "https://www.mojeek.com/search?" + urlencode({"q": query})
            diag = {}
            resp = safe_get(url, diag=diag)
            if resp is None:
                self.last_error = diag.get("error") or "request failed"
            elif resp.status_code != 200:
                self.last_error = f"HTTP {resp.status_code}"
            else:
                soup = BeautifulSoup(resp.text, "html.parser")
                for li in soup.select("ul.results-standard li")[:count]:
                    a = li.select_one("a.title") or li.select_one("h2 a")
                    p = li.select_one("p.s")
                    if not a or not a.get("href"):
                        continue
                    out.append(self.result(a.get_text(strip=True),
                                           a.get("href", ""),
                                           p.get_text(strip=True) if p else ""))
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
        if out:
            self.last_error = ""
        return out
