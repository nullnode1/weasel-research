# =============================================================================
# core/security.py - Security helpers
# -----------------------------------------------------------------------------
# The app's shield:
#   1) Only http/https URLs
#   2) Block localhost & private networks (SSRF)
#   3) URL length limit
#   4) Text sanitization
#   5) Safe file writing (reports only)
# =============================================================================

import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import urlparse


# Constants
ALLOWED_SCHEMES = ("http", "https")
MAX_URL_LENGTH = 2048
REPORTS_DIR = Path(__file__).resolve().parent.parent / "raporlar"


# -----------------------------------------------------------------------------
# 1) URL validation
# -----------------------------------------------------------------------------
def is_safe_url(url: str) -> tuple:
    """Is the URL safe? -> (safe: bool, reason: str)."""
    if not url or not isinstance(url, str):
        return False, "Empty URL."
    if len(url) > MAX_URL_LENGTH:
        return False, "URL too long."

    parsed = urlparse(url)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        return False, f"Blocked scheme: {parsed.scheme}"

    host = parsed.hostname
    if not host:
        return False, "No hostname."

    if host.lower() in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False, "Localhost blocked."

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, "Private IP blocked."
    except ValueError:
        pass

    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, "Domain points to internal network."
    except (socket.gaierror, Exception):
        pass

    return True, "ok"


# -----------------------------------------------------------------------------
# 2) Text sanitization
# -----------------------------------------------------------------------------
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(text: str, max_len: int = 20000) -> str:
    """Make text safe: strip control chars, collapse blank lines, limit length."""
    if not text:
        return ""
    text = _CONTROL_CHARS.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) > max_len:
        text = text[:max_len] + "\n...(truncated)"
    return text.strip()


# -----------------------------------------------------------------------------
# 3) Safe file writing (reports only)
# -----------------------------------------------------------------------------
def safe_write_report(filename: str, content: str) -> str:
    """Write a report only into the reports folder (path-traversal safe)."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9_.\-]", "_", filename)
    if not safe_name.endswith(".md"):
        safe_name += ".md"

    target = (REPORTS_DIR / safe_name).resolve()
    # The file must live *directly* inside the reports folder (defeats ".." tricks
    # and any symlink whose parent is not exactly REPORTS_DIR).
    if target.parent != REPORTS_DIR.resolve():
        raise ValueError("Security: cannot write outside the reports folder.")
    target.write_text(content, encoding="utf-8")
    return str(target)


# -----------------------------------------------------------------------------
# 4) Key masking
# -----------------------------------------------------------------------------
def mask_key(key: str) -> str:
    """Show only the start/end of a key."""
    if not key:
        return "—"
    if len(key) <= 8:
        return "***"
    return key[:4] + "…" + key[-4:]
