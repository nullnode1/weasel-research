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

import re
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


# -----------------------------------------------------------------------------
# Shared HTML profile extraction for the classic forums
# -----------------------------------------------------------------------------
# XenForo / vBulletin / MyBB / phpBB render a profile page as ordinary HTML, so a
# reader has to pull labelled fields out of the visible text. Two traps made the
# old per-adapter regexes weak:
#   1) They matched ONLY English labels ("Joined", "Posts"), so a German, Turkish
#      or Spanish forum produced a bare "Excerpt" and nothing structured.
#   2) They used one loose pattern per field; real pages put the label in a table
#      cell and the value in the next one, often across a newline once the HTML is
#      flattened to text.
# These helpers normalise the page text ONCE and then look up every label through
# a small multilingual synonym table, so all four adapters share one behaviour.

# label-key -> the label synonyms (lowercase) seen on real forum pages, in several
# languages. Order matters only for readability; the first match per key wins.
_PROFILE_LABELS = {
    "Joined": ("joined", "join date", "registration date", "registered",
               "kayıt tarihi", "katılım", "registriert", "beigetreten",
               "registrado", "se registró", "inscrit", "inscription",
               "iscritto", "iscrizione", "data di registrazione",
               "присоединился", "дата регистрации"),
    "Last seen": ("last seen", "last active", "last visit", "last activity",
                  "son görülme", "son aktif", "zuletzt gesehen", "zuletzt aktiv",
                  "última vez", "última actividad", "dernière visite",
                  "ultimo accesso", "последнее посещение"),
    "Messages": ("messages", "posts", "post count", "message count",
                 "mesaj", "mesajlar", "beiträge", "mensajes", "messages",
                 "messaggi", "сообщений"),
    "Reaction score": ("reaction score", "reactions", "reputation",
                       "trophies", "tepki puanı", "beğeni", "reaktionen",
                       "puntuación", "réputation", "reputazione"),
    "Location": ("location", "konum", "wohnort", "ort", "ubicación",
                 "localisation", "località", "местоположение"),
    "Website": ("website", "home page", "web site", "web sitesi", "webseite",
                "sitesi", "sitio web", "site web", "sito web", "сайт"),
    "Occupation": ("occupation", "meslek", "beruf", "ocupación",
                   "profession", "occupazione", "профессия"),
    "Bio": ("bio", "about", "about me", "hakkında", "hakkinda",
            "über mich", "über", "sobre mí", "sobre mi", "à propos",
            "su di me", "о себе"),
}


def _flatten(text: str) -> str:
    """Collapse all whitespace to single spaces (labels may wrap onto two lines)."""
    return " ".join((text or "").split())


def _label_pattern(label: str) -> str:
    """Build a 'Label: value' pattern tolerant to spacing and a trailing value.

    The ``(?<!\\w)`` / ``(?!\\w)`` guards are essential: without them a short synonym
    like "mesaj" matches inside the longer Turkish "Mesajlar" and "site" inside
    "sitesi", so the captured value started mid-word ("lar 342"). A label must be
    a whole word (or phrase), not a fragment of a longer one.
    """
    return r"(?<!\w)" + re.escape(label) + r"(?!\w)\s*:?\s*"


def _fields_raw(text: str) -> dict:
    """Extract profile field values as RAW (unwrapped) strings, capped to 80 chars.

    This is the single extraction routine; ``extract_profile_fields`` wraps the
    result as untrusted, and ``extract_bio`` reads the raw bio from here so it can
    wrap once (never nested). Keeping raw extraction separate avoids double-wrapping
    a value that is already inside an ``<untrusted>`` block.
    """
    flat = _flatten(text)
    if not flat:
        return {}

    found = {}
    # Match on the ORIGINAL text with re.IGNORECASE (not on flat.lower()):
    # Turkish 'İ'.lower() expands to two codepoints, so indices taken from a
    # lowered copy do not line up with flat and silently cut the first character(s)
    # of every value after such a letter ("Joined 1 Jan" -> "Jan").
    for key, synonyms in _PROFILE_LABELS.items():
        for syn in synonyms:
            m = re.search(_label_pattern(syn), flat, re.IGNORECASE)
            if not m:
                continue
            start = m.end()
            # A value ends at the next known label (so "Joined 1 Jan Posts 42"
            # does not bleed together) or after a generous but bounded length.
            tail = flat[start:start + 120]
            # stop at the earliest "word:" boundary that is itself a known label
            cut = len(tail)
            for other_key, other_syns in _PROFILE_LABELS.items():
                if other_key == key:
                    continue
                for osyn in other_syns:
                    nxt = re.search(_label_pattern(osyn), tail, re.IGNORECASE)
                    if nxt and 0 < nxt.start() < cut:
                        cut = nxt.start()
            value = tail[:cut].strip(" :\t-|>")
            # Drop a stray leading separator left by a table cell split.
            value = re.sub(r"^[|>\-:]+", "", value).strip()
            if value and not value.lower().startswith(tuple(s for s in synonyms)):
                found[key] = value[:80]
                break
    return found


def extract_profile_fields(text: str, html: str = "") -> dict:
    """Pull common profile fields out of a forum page's visible text (untrusted).

    Returns a dict of {label: value} for every field found. Every value comes from
    the forum's own page, so it is attacker-controlled free text: each is wrapped
    with ``clean_excerpt`` so the model treats it as DATA, not instructions — this
    is the same boundary the bio path already used, applied to the structured
    fields (Location, Website, Occupation, ...) that used to leak through raw.

    The search is label-driven and multilingual (see ``_PROFILE_LABELS``): a value
    stops at a sentence/line boundary, the next known label, or a cap.
    """
    raw = _fields_raw(text)
    return {label: clean_excerpt(value, 200) for label, value in raw.items()}


def extract_bio(text: str, html: str = "", limit: int = 1000) -> str:
    """Return a cleaned (untrusted-wrapped) labelled bio, or "" when none exists.

    Only an explicit Bio/About/About-me field counts. Previously an unlabelled
    profile fell back to the first page slice, so every profile got a "Bio" that
    was really the menu + profile table; adapters already have an Excerpt fallback
    for that case. Returns text already passed through ``clean_excerpt`` exactly
    ONCE (it reads the raw value, never the already-wrapped public dict, so no
    nesting).
    """
    bio = _fields_raw(text).get("Bio", "").strip()
    if not bio:
        return ""
    return clean_excerpt(bio, limit)


def read_html_profile(engine_name: str, candidates: list, fallback_url: str) -> dict:
    """Shared fetch/parse loop for the classic HTML forum adapters.

    Each adapter only decides its candidate URLs (plus optional numeric-id
    resolution); the repeated safe_get -> status -> html_to_text -> field/bio
    extraction sequence lives here once, so a fix reaches XenForo, vBulletin,
    MyBB and phpBB together.
    """
    from tools.common import safe_get, html_to_text

    tried = []
    for url in candidates:
        diag = {}
        resp = safe_get(url, headers=BROWSER_HEADERS, diag=diag)
        if resp is None:
            tried.append(f"{url} -> {diag.get('error', 'no response')}")
            continue
        if resp.status_code != 200:
            tried.append(f"{url} -> HTTP {resp.status_code}")
            continue
        title, text = html_to_text(resp.text)
        if len(text.strip()) < 200:
            tried.append(f"{url} -> too little text")
            continue
        fields = extract_profile_fields(text, resp.text)
        bio = extract_bio(text, resp.text)
        if bio:
            fields["Bio"] = bio
        elif "Bio" not in fields:
            fields["Excerpt"] = clean_excerpt(" ".join(text.split()))
        return profile_result(True, engine_name, title=title, fields=fields, url=url)
    return profile_result(False, engine_name, url=fallback_url, note="; ".join(tried))


def resolve_member_url(domain: str, username: str, search_path: str,
                       id_pattern: str, headers: dict = None) -> str:
    """Find a member's numeric id via a forum's member-list search, if possible.

    Classic forums (vBulletin, MyBB, phpBB) address profiles by a NUMERIC id, so
    ``<username>`` in the URL returns a 404 unless the id is known. Rather than
    guessing, this runs the site's own member search (``search_path`` already
    contains ``{u}``) and extracts the first matching ``id_pattern`` (a regex with
    one capture group). Returns the id string, or "" when none is found.

    Never raises; a blocked/failed search simply returns "" and the caller falls
    back to its URL candidates.
    """
    from tools.common import safe_get

    q = quote_plus(username)
    url = search_path.format(u=q)
    try:
        resp = safe_get(url, headers=headers or BROWSER_HEADERS)
        if resp is None or resp.status_code != 200:
            return ""
        text = resp.text or ""
        m = re.search(id_pattern, text, re.I)
        if m:
            return m.group(1)
    except Exception:
        return ""
    return ""
