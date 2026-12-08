# =============================================================================
# tools/common.py - Shared helpers for all tools
# -----------------------------------------------------------------------------
# Core building blocks every tool uses: safe HTTP GET/POST, HTML to text.
# =============================================================================

import time
import requests                          # HTTP
from bs4 import BeautifulSoup            # HTML
from core.security import is_safe_url    # SSRF guard


# Browser-like headers
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/122.0 Safari/537.36 DeepResearch/1.0"),
    "Accept-Language": "en",
}

TIMEOUT = 10              # seconds per request
MAX_DOWNLOAD = 2_000_000  # ~2 MB


# The reason the most recent safe_get() failed (diagnostics for callers).
# Format: None (last call succeeded) or "reason: detail".
_LAST_ERROR = None


def last_error() -> str:
    """Return the reason the last safe_get() failed, or None if it succeeded.

    Tools use this so a failure message can explain *why* (SSRF block, timeout,
    DNS error, HTTP 403, ...) instead of a generic 'bad response'.
    """
    return _LAST_ERROR


def safe_get(url: str, method: str = "GET", data: dict = None, headers: dict = None,
             timeout: int = None, retries: int = 2, diag: dict = None):
    """Safe HTTP request (returns the Response on success, None on error).

    Guards against SSRF and records the failure reason in ``last_error()`` and,
    if provided, in ``diag["error"]``. Retries transient failures
    (connection errors, 429/5xx) with a short exponential back-off.
    """
    global _LAST_ERROR
    _LAST_ERROR = None

    ok, reason = is_safe_url(url)
    if not ok:
        _LAST_ERROR = f"blocked (SSRF): {reason}"
        if diag is not None:
            diag["error"] = _LAST_ERROR
        return None
    timeout = TIMEOUT if timeout is None else timeout

    for attempt in range(retries + 1):
        try:
            h = dict(HEADERS)
            if headers:
                h.update(headers)              # extra headers
            if method.upper() == "POST":
                resp = requests.post(url, headers=h, data=data, timeout=timeout, stream=True)
            else:
                resp = requests.get(url, headers=h, data=data, timeout=timeout, stream=True)

            # Redirect target must also be safe
            ok2, reason2 = is_safe_url(resp.url)
            if not ok2:
                resp.close()
                _LAST_ERROR = f"redirect to unsafe target ({resp.url}): {reason2}"
                if diag is not None:
                    diag["error"] = _LAST_ERROR
                return None

            # Read the body exactly once (avoid premature-EOF from partial streams).
            if attempt < retries and (resp.status_code >= 500 or resp.status_code == 429):
                # Retryable server error / rate limit: back off and retry.
                _LAST_ERROR = f"HTTP {resp.status_code} (retrying)"
                resp.close()
                time.sleep(0.6 * (attempt + 1))
                continue

            resp._content = resp.raw.read(MAX_DOWNLOAD, decode_content=True)
            if resp.status_code >= 400:
                _LAST_ERROR = f"HTTP {resp.status_code}"
            else:
                _LAST_ERROR = None
            if diag is not None and _LAST_ERROR:
                diag["error"] = _LAST_ERROR
            return resp
        except requests.Timeout:
            _LAST_ERROR = f"timeout after {timeout}s"
        except requests.ConnectionError as e:
            _LAST_ERROR = f"connection error: {e}"
        except requests.RequestException as e:
            _LAST_ERROR = f"request error: {e}"
        except Exception as e:                       # never crash a tool
            _LAST_ERROR = f"unexpected error: {type(e).__name__}: {e}"

        if attempt < retries:
            time.sleep(0.6 * (attempt + 1))
            continue
        if diag is not None:
            diag["error"] = _LAST_ERROR
        return None
    return None


def html_to_text(html: str) -> tuple:
    """Convert HTML to (title, plain text)."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else ""
    text = soup.get_text(separator="\n")
    return title, text
