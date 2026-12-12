# =============================================================================
# tools/forum_engines/registry.py - Forum engine registry + auto-detection
# -----------------------------------------------------------------------------
# The agent does not need to know which forum software a site runs. This module:
#   1) probes the site's home page,
#   2) matches the HTML against each engine's SIGNATURES,
#   3) falls back to trying each engine's profile() in turn if detection fails.
#
# To support a NEW forum engine: add its adapter to ENGINES below. That is the
# only registration step. See docs/09-developer-guide.md ("Add a forum engine").
# =============================================================================

from tools.common import safe_get
from tools.forum_engines.base import BROWSER_HEADERS
from tools.forum_engines.discourse import DiscourseEngine
from tools.forum_engines.xenforo import XenForoEngine
from tools.forum_engines.vbulletin import VBulletinEngine
from tools.forum_engines.mybb import MyBBEngine
from tools.forum_engines.phpbb import PhpBBEngine
from tools.forum_engines.flarum import FlarumEngine


# Order matters: JSON-API engines first (cheapest + most reliable), then HTML
# engines. Add your own engine class here to enable it everywhere.
ENGINES = [
    DiscourseEngine(),
    FlarumEngine(),
    XenForoEngine(),
    VBulletinEngine(),
    MyBBEngine(),
    PhpBBEngine(),
]


def engine_names() -> list:
    return [e.NAME for e in ENGINES]


def detect_engine(domain: str) -> str:
    """Probe the site home page and return the detected engine NAME (or "")."""
    # The base URL is the same for every engine; reuse one adapter's helper.
    base_url = ENGINES[0].base(domain) if ENGINES else f"https://{domain.strip('/')}"
    resp = safe_get(base_url, headers=BROWSER_HEADERS)
    if resp is None or resp.status_code != 200:
        return ""
    html = resp.text or ""
    for engine in ENGINES:
        try:
            if engine.detect(html):
                return engine.NAME
        except Exception:
            continue
    return ""


def get_engine(name: str):
    """Return an engine adapter by (case-insensitive) name, or None."""
    if not name:
        return None
    low = name.lower()
    for e in ENGINES:
        if e.NAME.lower() == low:
            return e
    return None


def read_profile(domain: str, username: str) -> dict:
    """Read a forum profile, auto-detecting the engine (with fallbacks).

    Strategy:
      - If detection says engine X, try X first.
      - Then try every other engine in turn (cheap for JSON engines, capped for
        HTML engines) until one returns ok.
    Returns the first successful engine result, or a combined failure note.
    """
    detected = detect_engine(domain)
    ordered = []
    if detected:
        det = get_engine(detected)
        if det:
            ordered.append(det)
    for e in ENGINES:
        if e not in ordered:
            ordered.append(e)

    tried = []
    for engine in ordered:
        try:
            res = engine.profile(domain, username)
        except Exception as ex:                     # never crash the tool
            res = {"ok": False, "engine": engine.NAME,
                   "note": f"{type(ex).__name__}: {ex}"}
        if res.get("ok"):
            res["detected"] = detected or engine.NAME
            return res
        tried.append(f"{engine.NAME}: {res.get('note', 'no data')}")

    return {"ok": False, "engine": detected or "unknown",
            "note": "; ".join(tried), "tried": tried}
