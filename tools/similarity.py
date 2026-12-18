# =============================================================================
# tools/similarity.py - Content/identity similarity scoring
# -----------------------------------------------------------------------------
# Shared helpers to estimate how strongly a discovered account/profile matches
# the target person. Produces a 0-100 percentage from several lightweight
# signals: exact username, display-name overlap, bio/description keyword
# overlap, and shared outbound links. Heuristic only — never proof of identity.
# Kept dependency-free (string math only) so it is easy to unit-test.
# =============================================================================

import re
from difflib import SequenceMatcher


# Words too generic to be a useful identity signal.
_STOP = set("""
the and for with your you from this that have has are was were http https com www
profile user account home about contact blog page site not but all can will say
said their them they its our out one two new more most like follow followers
following bio name login sign github gitlab twitter facebook instagram youtube
developer engineer software student manager designer writer founder ceo cto
""".split())


def _words(text: str) -> set:
    """Lowercase word tokens (>=3 chars, stop-words removed)."""
    if not text:
        return set()
    raw = re.findall(r"[a-z0-9][a-z0-9._-]{2,}", str(text).lower())
    return {w for w in raw if w not in _STOP and len(w) >= 3}


def _norm_name(text: str) -> str:
    """Normalize a display name for comparison (lower, single spaces)."""
    return re.sub(r"\s+", " ", str(text or "").lower()).strip()


def name_similarity(name_a: str, name_b: str) -> float:
    """0..1 similarity between two display names (edit-distance based)."""
    a, b = _norm_name(name_a), _norm_name(name_b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # token-set overlap first (handles word order / middle names)
    wa, wb = _words(a), _words(b)
    token = (len(wa & wb) / len(wa | wb)) if (wa | wb) else 0.0
    seq = SequenceMatcher(None, a, b).ratio()
    return round(max(token, seq), 3)


def keyword_overlap(terms_a, terms_b) -> float:
    """Jaccard overlap of two term collections -> 0..1."""
    a = {t for t in (_words(terms_a) if isinstance(terms_a, str) else (terms_a or [])) if t}
    b = {t for t in (_words(terms_b) if isinstance(terms_b, str) else (terms_b or [])) if t}
    if not a or not b:
        return 0.0
    return round(len(a & b) / len(a | b), 3)


def shared_terms(terms_a, terms_b, limit: int = 15) -> list:
    """Meaningful terms present in both collections (for the evidence line)."""
    a = _words(terms_a) if isinstance(terms_a, str) else set(terms_a or [])
    b = _words(terms_b) if isinstance(terms_b, str) else set(terms_b or [])
    common = sorted({w for w in (a & b) if len(w) >= 4})
    return common[:limit]


def score_match(username: str = "", target_username: str = "",
                display_name: str = "", target_name: str = "",
                bio: str = "", target_terms=None,
                shared_links: int = 0) -> dict:
    """Combine signals into a weighted 0-100 match percentage.

    Weights (sum = 100):
      - username exact/fuzzy match .......... 35
      - display-name similarity ............. 30
      - bio / keyword overlap ............... 25
      - shared outbound links ............... 10

    Returns a dict: {score:int, percent:int, parts:{...}, shared:[...]}
    where ``percent`` equals ``score`` (kept for readability at call sites).
    """
    parts = {}

    # 1) username
    u1 = str(username or "").lower().lstrip("@")
    u2 = str(target_username or "").lower().lstrip("@")
    if u1 and u2:
        if u1 == u2:
            parts["username"] = 1.0
        else:
            parts["username"] = round(SequenceMatcher(None, u1, u2).ratio(), 3)
    else:
        parts["username"] = 0.0

    # 2) display name
    parts["name"] = name_similarity(display_name, target_name)

    # 3) bio / keyword overlap
    parts["keywords"] = keyword_overlap(bio, target_terms)

    # 4) shared links (cap at 3)
    parts["links"] = min(1.0, max(0, int(shared_links)) / 3.0)

    score = round(
        parts["username"] * 35 +
        parts["name"] * 30 +
        parts["keywords"] * 25 +
        parts["links"] * 10
    )
    score = max(0, min(100, score))

    return {
        "score": score,
        "percent": score,
        "parts": {k: round(v, 3) for k, v in parts.items()},
        "shared": shared_terms(bio, target_terms),
    }


def verdict(percent: int) -> str:
    """Human-readable band for a match percentage."""
    if percent >= 75:
        return "STRONG"
    if percent >= 50:
        return "LIKELY"
    if percent >= 30:
        return "POSSIBLE"
    return "WEAK"
