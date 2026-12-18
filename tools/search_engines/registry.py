# =============================================================================
# tools/search_engines/registry.py - Multi-engine search coordinator
# -----------------------------------------------------------------------------
# Runs several free backends and merges their results. Because free HTML engines
# are flaky (rate limits / blocks), we try them in order and stop once we have
# enough hits. Adding an engine = append an instance to ENGINES below.
#
# All returned text is UNTRUSTED — callers must clean it with
# core.security.clean_untrusted before handing it to the model.
# =============================================================================

from concurrent.futures import ThreadPoolExecutor
import time
from tools.search_engines.duckduckgo import DuckDuckGo
from tools.search_engines.bing import Bing
from tools.search_engines.brave import Brave
from tools.search_engines.mojeek import Mojeek
from tools.search_engines.wikipedia import WikipediaSearch


# Order matters: fastest/reliable first. "auto" mode tries these in sequence.
ENGINES = [
    DuckDuckGo(), Bing(), Brave(), Mojeek(), WikipediaSearch(),
]

_BY_NAME = {e.NAME: e for e in ENGINES}

# --- short-term circuit breaker ------------------------------------------------
# Free engines block an IP for minutes after a burst (DDG "anomaly" 202, Mojeek
# 403, Brave 429). Retrying a blocked engine on every single search just wastes
# 3-5 seconds per query and hammers the site. Remember a backend's failure for a
# while and skip it, so the next searches go straight to a working engine.
_COOLDOWN_SECONDS = 300          # how long to skip an engine after a hard block
_COOLDOWN = {}                   # engine name -> unix time until which it is skipped
_BLOCK_HINTS = ("403", "429", "anomaly")


def _blocked_now(name: str) -> bool:
    until = _COOLDOWN.get(name)
    return bool(until and until > time.time())


def _note_failure(engine) -> None:
    """Start/refresh a cooldown if the backend was hard-blocked (not just empty)."""
    err = (getattr(engine, "last_error", "") or "").lower()
    if any(h in err for h in _BLOCK_HINTS):
        _COOLDOWN[engine.NAME] = time.time() + _COOLDOWN_SECONDS
    elif err:
        # A parse/network failure: skip briefly so we don't retry instantly.
        _COOLDOWN[engine.NAME] = time.time() + 60


def _clear_cooldown(engine) -> None:
    _COOLDOWN.pop(engine.NAME, None)


def names() -> list:
    return [e.NAME for e in ENGINES]


def get(engine: str):
    return _BY_NAME.get((engine or "").strip().lower())


def _dedupe(results: list) -> list:
    """Drop duplicate URLs (keep first), preserving order."""
    seen, out = set(), []
    for r in results:
        u = (r.get("url") or "").strip()
        if not u or u in seen:
            continue
        seen.add(u)
        out.append(r)
    return out


def search(query: str, count: int = 5, engine: str = "auto") -> tuple:
    """Search ``query`` and return (results, engine_used).

    - engine="auto": try engines in order until one yields hits (best coverage
      without hammering a single engine).
    - engine=<name>: use only that backend (returns [] if it fails).
    Never raises; on failure the backend's ``last_error`` explains why.
    """
    query = (query or "").strip()
    if not query:
        return [], ""

    if engine and engine != "auto":
        single = get(engine)
        if single:
            try:
                res = _dedupe(single.search(query, count))[:count]
            except Exception as e:
                single.last_error = f"{type(e).__name__}: {e}"
                res = []
            # An explicit single-engine request ignores the cooldown (the user is
            # forcing it), but still records failures for later auto searches.
            _note_failure(single) if not res else _clear_cooldown(single)
            return res, single.NAME
        engine = "auto"

    # auto: sequential fallback (cheap; stops as soon as we have enough).
    # Engines that recently hard-blocked us are skipped (circuit breaker).
    for e in ENGINES:
        if _blocked_now(e.NAME):
            continue
        try:
            res = _dedupe(e.search(query, count))
        except Exception as ex:
            e.last_error = f"{type(ex).__name__}: {ex}"
            res = []
        if res:
            _clear_cooldown(e)
            return res[:count], e.NAME
        _note_failure(e)
    return [], ""


def search_many(query: str, count: int = 5, engines: list = None) -> list:
    """Run several engines in PARALLEL and merge (used for broad coverage).

    Returns a list of ``{"engine", "results", "error"}`` — one entry per backend,
    INCLUDING the ones that failed, so the caller can tell the user *why* it got
    nothing (HTTP 403 blocked, 429 rate-limited, parse failure ...) instead of a
    vague "no results".
    """
    explicit = engines is not None
    targets = [get(n) for n in (engines or names())]
    targets = [t for t in targets if t]

    def job(e):
        # The circuit breaker must apply to the parallel auto path too: web_search
        # uses search_many, so skipping only in sequential search() meant blocked
        # engines were retried on every single query. Explicit engine lists still
        # bypass the cooldown (the caller forced them).
        if not explicit and _blocked_now(e.NAME):
            return {"engine": e.NAME, "results": [],
                    "error": "skipped (cooldown)"}
        try:
            res = _dedupe(e.search(query, count))
            if res:
                _clear_cooldown(e)
            else:
                _note_failure(e)
            return {"engine": e.NAME, "results": res,
                    "error": "" if res else (getattr(e, "last_error", "") or "empty")}
        except Exception as ex:
            e.last_error = f"{type(ex).__name__}: {ex}"
            _note_failure(e)
            return {"engine": e.NAME, "results": [],
                    "error": f"{type(ex).__name__}: {ex}"}

    out = []
    with ThreadPoolExecutor(max_workers=len(targets) or 1) as pool:
        for block in pool.map(job, targets):
            out.append(block)
    return out
