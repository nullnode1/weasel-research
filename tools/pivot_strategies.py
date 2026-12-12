# =============================================================================
# tools/pivot_strategies.py - Query generators for identity pivoting
# -----------------------------------------------------------------------------
# "Pivoting" = when you can't find a person by their name/username directly,
# derive NEW search keys from a clue (a project, a contributor page, a thread,
# an email, a personal site) and search those. Each strategy turns (kind, value,
# extra) into a list of concrete search queries.
#
# Kept separate + data-driven so adding a strategy is just one function/entry.
# The identity_pivot tool consumes these; nothing here does network I/O.
# =============================================================================

import re


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _handle_from_email(email: str) -> str:
    """local-part of an email, stripped of +tags and dots -> a likely handle."""
    local = _clean(email).split("@")[0].lower()
    local = re.sub(r"\+.*$", "", local)          # drop +tag
    return local


def _slugify(name: str) -> str:
    """'Ada Lovelace' -> 'adalovelace' (ascii-ish, no separators)."""
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    s = _clean(name).translate(tr).lower()
    return re.sub(r"[^a-z0-9]", "", s)


# --- strategies: kind -> function(value, extra) -> [query strings] -----------
def _q_person(value, extra):
    name = _clean(value)
    out = [f'"{name}"', f'"{name}" github', f'"{name}" linkedin',
           f'"{name}" forum', f'"{name}" site:github.com']
    h = _slugify(name)
    if len(h) >= 4:
        out += [f'"{h}"', f'github.com/{h}', f'"{h}" forum']
    if extra:
        out.append(f'"{name}" {_clean(extra)}')
    return out


def _q_username(value, extra):
    u = _clean(value).lstrip("@")
    out = [f'"{u}"', f'"{u}" github', f'"{u}" gitlab', f'"{u}" site:forum',
           f'"@{u}"', f'"{u}" email OR contact']
    if extra:
        out.append(f'"{u}" {_clean(extra)}')
    return out


def _q_project(value, extra):
    p = _clean(value)
    out = [f'"{p}" contributors', f'"{p}" github', f'"{p}" author',
           f'"{p}" developer', f'github.com "{p}"', f'"{p}" site:github.com']
    if extra:
        out.append(f'"{p}" {_clean(extra)}')
    return out


def _q_topic(value, extra):
    t = _clean(value)
    return [f'"{t}"', f'"{t}" forum', f'"{t}" reddit', f'"{t}" site:reddit.com',
            f'"{t}" site:github.com', (f'"{t}" {_clean(extra)}' if extra else f'"{t}" discussion')]


def _q_email(value, extra):
    e = _clean(value)
    h = _handle_from_email(e)
    out = [f'"{e}"']
    if h:
        out += [f'"{h}"', f'"{h}" github', f'"{h}" forum', f'"{h}" site:github.com']
    return out


def _q_url(value, extra):
    u = _clean(value)
    host = re.sub(r"^https?://", "", u).split("/")[0]
    slug = u.rstrip("/").split("/")[-1]
    out = [f'link:"{u}"', f'"{host}"', f'"{slug}"']
    if slug and slug.lower() not in ("summary", "activity", "profile"):
        out.append(f'"{slug}" site:github.com')
    return out


STRATEGIES = {
    "person": _q_person,
    "username": _q_username,
    "name": _q_person,
    "project": _q_project,
    "repo": _q_project,
    "topic": _q_topic,
    "title": _q_topic,
    "thread": _q_topic,
    "email": _q_email,
    "url": _q_url,
    "link": _q_url,
}


def kinds() -> list:
    return sorted(STRATEGIES)


def generate(kind: str, value: str, extra: str = "") -> list:
    """Return de-duplicated search queries for a clue (order preserved)."""
    fn = STRATEGIES.get((kind or "").strip().lower(), _q_person)
    seen, out = set(), []
    for q in fn(value, extra):
        q = _clean(q)
        if q and q not in seen:
            seen.add(q)
            out.append(q)
    return out
