# =============================================================================
# tools/search_engines/bing.py - Bing HTML backend (no API key)
# =============================================================================

import base64
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
from bs4 import BeautifulSoup
from tools.common import safe_get
from tools.search_engines.base import SearchEngine


def _decode_bing_url(href: str) -> str:
    """Decode a Bing redirect URL (bing.com/ck/a?u=a1<b64>) to the real address."""
    try:
        url = urlparse(urljoin("https://www.bing.com", href))
        host = url.hostname or ""
        if url.path != "/ck/a" or not (host == "bing.com" or host.endswith(".bing.com")):
            return href
        qs = parse_qs(url.query)
        u = qs.get("u", [""])[0]
        if u.startswith("a1"):
            raw = u[2:] + "=" * (-len(u[2:]) % 4)
            return base64.urlsafe_b64decode(raw).decode("utf-8", "ignore")
    except Exception:
        pass
    return href


class Bing(SearchEngine):
    NAME = "bing"

    def search(self, query: str, count: int = 5) -> list:
        out = []
        self.last_error = ""
        try:
            url = "https://www.bing.com/search?" + urlencode({"q": query, "count": count})
            diag = {}
            resp = safe_get(url, diag=diag)
            if resp is None:
                self.last_error = diag.get("error") or "request failed"
            elif resp.status_code != 200:
                self.last_error = f"HTTP {resp.status_code}"
            else:
                soup = BeautifulSoup(resp.text, "html.parser")
                for li in soup.select("li.b_algo")[:count]:
                    a = li.select_one("h2 a")
                    p = li.select_one("p")
                    if not a:
                        continue
                    out.append(self.result(a.get_text(strip=True),
                                           _decode_bing_url(a.get("href", "")),
                                           p.get_text(strip=True) if p else ""))
                if not out:
                    self.last_error = "layout changed / no results"
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
        if out:
            self.last_error = ""
        return out
