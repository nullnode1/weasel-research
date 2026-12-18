# =============================================================================
# tools/common.py - Shared helpers for all tools
# -----------------------------------------------------------------------------
# Core building blocks every tool uses: safe HTTP GET/POST, HTML to text.
# =============================================================================

import time
import requests                          # HTTP
from urllib.parse import urljoin         # redirect resolution
from bs4 import BeautifulSoup            # HTML
from core.security import is_safe_url    # SSRF guard


# Browser-like headers.
# IMPORTANT: do NOT append a product token (e.g. "DeepResearch/1.0") to the
# User-Agent. Many free search engines (DuckDuckGo, Ecosia, Mojeek, Bing) treat
# an unknown product suffix as a bot and answer with a 202 "anomaly" page or a
# 403 — so *every* search silently returned zero results. A plain, current
# Chrome UA on the real desktop platform is what an ordinary visitor sends.
import sys as _sys

_UA_CHROME = {
    "linux": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "darwin": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "win32": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}
USER_AGENT = _UA_CHROME.get(_sys.platform, _UA_CHROME["linux"])

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-Dest": "document",
    "Upgrade-Insecure-Requests": "1",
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


def _fix_encoding(resp) -> None:
    """Set the correct response encoding so Turkish/accented text is not mojibake.

    ``requests`` falls back to ISO-8859-1 whenever the server omits a charset,
    which turns "Fiyatları" into "FiyatlarÄ±" (UTF-8 bytes read as Latin-1). This
    is very visible on Turkish shopping sites (Akakce, n11, Trendyol).

    Order of preference: an explicit charset in the Content-Type header, then the
    HTML <meta charset> declaration, then UTF-8.
    """
    try:
        ctype = resp.headers.get("Content-Type", "") or ""
        declared = ""
        if "charset=" in ctype.lower():
            declared = (ctype.lower().split("charset=", 1)[1]
                        .split(";")[0].strip().strip("\"'"))
        if not declared:
            # Peek at the first bytes for <meta charset=...> / <meta http-equiv=...>
            head = (resp.content or b"")[:2048].decode("ascii", "ignore").lower()
            for marker in ("charset=",):
                if marker in head:
                    frag = head.split(marker, 1)[1][:40]
                    cand = frag.strip().strip("\"'").split("\"")[0].split("'")[0]
                    cand = cand.split(">")[0].split(";")[0].strip()
                    if cand.startswith(("utf-8", "utf8")):
                        declared = "utf-8"
                    elif cand.startswith(("windows-1254", "iso-8859-9", "cp1254")):
                        declared = cand
                    elif cand.startswith(("iso-8859", "latin", "windows-125")):
                        declared = cand
                    break
        if not declared:
            declared = "utf-8"
        # Never trust the latin-1 default that requests applies.
        if declared in ("iso-8859-1", "latin-1", "latin1") and not ctype:
            declared = "utf-8"
        resp.encoding = declared
    except Exception:
        # Never let an encoding guess break a fetch; keep requests' default.
        pass


def _request_following_safe_redirects(method: str, url: str, headers: dict,
                                       data, timeout: int, max_hops: int = 5):
    """Make one request, following redirects MANUALLY and validating every hop.

    CRITICAL for SSRF safety: ``requests`` follows redirects automatically by
    default, so by the time the caller inspects ``resp.url`` the request to an
    intermediate private/short-lived host has ALREADY been sent. A chain like
    ``public -> http://127.0.0.1/ -> public`` would reach localhost before anyone
    could object. Here we disable automatic redirects and re-validate each
    ``Location`` with ``is_safe_url`` BEFORE requesting it, so an internal hop is
    never contacted. Returns the final Response, or None when a redirect points at
    an unsafe target (with ``last_error`` set).
    """
    global _LAST_ERROR
    current = url
    for _hop in range(max_hops + 1):
        if method.upper() == "POST":
            resp = requests.post(current, headers=headers, data=data,
                                 timeout=timeout, stream=True, allow_redirects=False)
        else:
            resp = requests.get(current, headers=headers, data=data,
                                timeout=timeout, stream=True, allow_redirects=False)
        # 3xx that requests would normally auto-follow: inspect the target first.
        if resp.status_code in (301, 302, 303, 307, 308):
            location = resp.headers.get("Location", "")
            resp.close()
            if not location:
                _LAST_ERROR = f"HTTP {resp.status_code} redirect with no Location"
                return None
            nxt = urljoin(current, location)
            ok, reason = is_safe_url(nxt)
            if not ok:
                _LAST_ERROR = f"redirect to unsafe target ({nxt}): {reason}"
                return None
            # 301/302/303 -> GET; 307/308 keep the method (and body).
            if resp.status_code in (301, 302, 303) or method.upper() != "POST":
                method = "GET"
                data = None
            current = nxt
            continue
        return resp
    _LAST_ERROR = f"too many redirects (> {max_hops})"
    return None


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
            resp = _request_following_safe_redirects(method, url, h, data, timeout)
            if resp is None:
                # A blocked redirect is final — retrying cannot make it safe.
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
            _fix_encoding(resp)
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


# -----------------------------------------------------------------------------
# Convenience wrappers: the "GET -> (data, error)" shape most tools hand-roll
# -----------------------------------------------------------------------------
def arg(args: dict, *names, default=""):
    """Return the first present, non-empty value from ``args`` for ``names``.

    Several tools accept English keys plus a Turkish fallback (``query``/``sorgu``,
    ``url``/``adres``) so a user typing Turkish still works. That lookup used to be
    copy-pasted as ``args.get("query") or args.get("sorgu") or ""`` in a dozen
    places; this centralises it. ``default`` is returned when none is set.
    """
    for name in names:
        if name in args and args.get(name) not in (None, ""):
            return args.get(name)
    return default


def fetch_text(url: str, *, headers: dict = None, max_chars: int = None,
               timeout: int = None, retries: int = 2) -> tuple:
    """GET ``url`` and return ``(text, error)``. ``error`` is ``""`` on success.

    Collapses the repeated pattern of calling ``safe_get`` and then checking
    ``resp is None`` / ``status_code != 200`` while reading ``last_error()``. The
    error string always names the reason (SSRF block, timeout, HTTP 404, ...), so a
    tool can hand it straight back to the model. Uses a per-call ``diag`` dict (not
    the process-global ``last_error``) so parallel engine threads cannot cross-
    contaminate each other's reason.
    """
    diag = {}
    resp = safe_get(url, headers=headers, timeout=timeout, retries=retries, diag=diag)
    if resp is None:
        return "", diag.get("error") or _LAST_ERROR or "request failed"
    if resp.status_code != 200:
        return "", f"HTTP {resp.status_code}"
    text = resp.text or ""
    if max_chars is not None:
        text = text[:max_chars]
    return text, ""


def fetch_json(url: str, *, headers: dict = None, timeout: int = None,
               retries: int = 2) -> tuple:
    """GET ``url`` and return ``(data, error)`` for a JSON response.

    ``data`` is the parsed object (or ``None``); ``error`` is ``""`` on success.
    On a non-200 response or invalid JSON the reason is returned instead of raising.
    """
    import json as _json
    h = {"Accept": "application/json"}
    if headers:
        h.update(headers)
    text, err = fetch_text(url, headers=h, timeout=timeout, retries=retries)
    if err:
        return None, err
    try:
        return _json.loads(text), ""
    except Exception as e:
        return None, f"invalid JSON ({type(e).__name__})"
