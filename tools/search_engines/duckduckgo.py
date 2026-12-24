# =============================================================================
# tools/search_engines/duckduckgo.py - DuckDuckGo HTML backend (no API key)
# =============================================================================

from urllib.parse import parse_qs, urljoin, urlsplit
from bs4 import BeautifulSoup
from tools.common import safe_get
from tools.search_engines.base import SearchEngine


def _decode_ddg_url(href: str) -> str:
    """Unwrap DuckDuckGo result links, including relative and // redirects."""
    try:
        parts = urlsplit(urljoin("https://duckduckgo.com", href))
        host = parts.hostname or ""
        if parts.path == "/l/" and (host == "duckduckgo.com" or host.endswith(".duckduckgo.com")):
            return parse_qs(parts.query).get("uddg", [href])[0]
    except ValueError:
        pass
    return href


class DuckDuckGo(SearchEngine):
    NAME = "ddg"

    @staticmethod
    def _blocked(html: str) -> bool:
        """True if DuckDuckGo returned its 'anomaly'/CAPTCHA page instead of results."""
        low = (html or "").lower()
        return ("anomaly" in low or "detected unusual traffic" in low
                or "challenge" in low and "result__a" not in low)

    def search(self, query: str, count: int = 5) -> list:
        out = []
        self.last_error = ""
        # Main HTML endpoint (POST)
        try:
            diag = {}
            resp = safe_get("https://html.duckduckgo.com/html/", method="POST",
                            data={"q": query}, diag=diag)
            if resp is None:
                self.last_error = diag.get("error") or "request failed"
            elif resp.status_code == 202 or self._blocked(resp.text):
                self.last_error = "HTTP 202 anomaly (IP rate-limited by DuckDuckGo)"
            elif resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                for block in soup.select(".result")[:count]:
                    a = block.select_one(".result__a")
                    s = block.select_one(".result__snippet")
                    if not a:
                        continue
                    out.append(self.result(a.get_text(strip=True),
                                            _decode_ddg_url(a.get("href", "")),
                                           s.get_text(strip=True) if s else ""))
            else:
                self.last_error = f"HTTP {resp.status_code}"
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"
        # Lite fallback
        if not out:
            try:
                diag = {}
                resp = safe_get("https://lite.duckduckgo.com/lite/", method="POST",
                                data={"q": query}, diag=diag)
                if resp is None:
                    if not self.last_error:
                        self.last_error = diag.get("error") or "request failed"
                elif (resp.status_code == 200
                        and not self._blocked(resp.text)):
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for a in soup.select("a.result-link")[:count]:
                        if a.get_text(strip=True) and a.get("href"):
                            out.append(self.result(a.get_text(strip=True), _decode_ddg_url(a["href"])))
            except Exception:
                pass
        if out:
            self.last_error = ""
        return out
