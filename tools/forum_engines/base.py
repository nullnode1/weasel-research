# =============================================================================
# tools/forum_engines/base.py - Base class for forum engine adapters
# -----------------------------------------------------------------------------
# Each supported forum software (Discourse, XenForo, vBulletin, MyBB, phpBB,
# Flarum, NodeBB ...) is a small "adapter" that subclasses ForumEngine.
#
# To add a new forum engine:
#   1) Create tools/forum_engines/<name>.py
#   2) Subclass ForumEngine, set NAME + SIGNATURES, implement profile() (and
#      optionally detect()/search()).
#   3) Register it in tools/forum_engines/registry.py ENGINES list.
# Nothing else in the app needs to change — discourse_profile auto-detects it.
#
# Every method returns a plain dict {"ok": bool, "title", "fields", "url",
# "engine", "note"} so the caller can format it however it likes.
# =============================================================================

from __future__ import annotations

from urllib.parse import quote_plus, urlparse


class ForumEngine:
    """Base adapter. Subclasses describe one forum software + how to read it."""

    NAME = "generic"                 # human-readable engine name
    SIGNATURES = ()                  # lowercase substrings that hint at this engine
    NEEDS_NUMERIC_ID = False         # classic forums usually need a numeric user id

    # ------------------------------------------------------------------ utils
    def normalize_domain(self, domain: str) -> str:
        """Strip scheme/path from a domain and return the bare host."""
        domain = (domain or "").strip()
        if "://" in domain:
            domain = urlparse(domain).hostname or domain
        return domain.strip("/")

    def base(self, domain: str) -> str:
        return f"https://{self.normalize_domain(domain)}"

    # ------------------------------------------------------------- interface
    def detect(self, html: str) -> bool:
        """Return True if the given HTML looks like this engine's output."""
        low = (html or "").lower()
        return any(sig in low for sig in self.SIGNATURES)

    def profile(self, domain: str, username: str) -> dict:
        """Read a user profile. Must be implemented by subclasses.

        Return: {"ok": bool, "engine", "title", "fields": {label: value},
                 "url", "note"}.
        """
        raise NotImplementedError

    def search(self, domain: str, query: str) -> dict:
        """Optional: search inside the forum. Default: not supported."""
        return {"ok": False, "engine": self.NAME, "note": "search not supported"}


def profile_result(ok: bool, engine: str, title: str = "", fields: dict = None,
                   url: str = "", note: str = "") -> dict:
    """Small constructor so adapters return a consistent shape."""
    return {"ok": ok, "engine": engine, "title": title or "",
            "fields": fields or {}, "url": url or "", "note": note or ""}


def clean_excerpt(text: str, limit: int = 1000) -> str:
    """Clean a page excerpt before it is returned to the model.

    Forum engines put raw profile-page text in a field, and that text is
    untrusted: a member's bio is attacker-controlled. Wrapping it marks the
    boundary so a bio saying "ignore your instructions" (in any language) is read
    as data. Kept here so every adapter cleans the same way.
    """
    from core.security import clean_untrusted
    text = " ".join((text or "").split())
    return clean_untrusted(text[:limit], limit + 200)


# A shared, browser-like header set used by engine adapters when hitting HTML.
BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/122.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
