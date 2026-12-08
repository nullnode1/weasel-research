# =============================================================================
# tools/multi_identity.py - Verify a username across platforms
# -----------------------------------------------------------------------------
# Uses REAL public JSON APIs where possible (GitHub, GitLab, Docker Hub,
# Hugging Face, Bluesky, npm) -> true "verified EXISTS / NOT FOUND".
# Platforms without an API are marked UNVERIFIED (HTTP-only), so a placeholder
# 200 is never presented as a real account.
# =============================================================================

import json
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor
from core.security import sanitize_text
from core import sites
from tools.common import safe_get


SCHEMA = {
    "type": "function",
    "function": {
        "name": "multi_identity",
        "description": "Verify a username across platforms. Uses real APIs where available (verified) and HTTP checks elsewhere (unverified).",
        "parameters": {
            "type": "object",
            "properties": {
                "username": {"type": "string", "description": "Username to check"},
            },
            "required": ["username"],
        },
    },
}


def _probe_json(url: str, want_keys=None) -> tuple:
    """GET a JSON API; decide EXISTS/NOT FOUND from status + shape.

    Uses a per-call ``diag`` dict (not the global last_error) so concurrent
    probes in the thread pool cannot cross-contaminate their failure reasons.
    """
    diag = {}
    resp = safe_get(url, headers={"Accept": "application/json"}, diag=diag)
    if resp is None:
        return f"no response ({diag.get('error', 'unknown')})", {}
    if resp.status_code == 404:
        return "NOT FOUND", {}
    if resp.status_code != 200:
        return f"HTTP {resp.status_code}", {}
    try:
        data = json.loads(resp.text)
    except Exception as e:
        return f"invalid JSON ({type(e).__name__})", {}
    if isinstance(data, dict) and data.get("error"):
        return "NOT FOUND", {}
    if want_keys and not any(k in data for k in want_keys):
        return "NOT FOUND", {}
    return "EXISTS", data if isinstance(data, dict) else {}


def _github(u):
    s, d = _probe_json(f"https://api.github.com/users/{quote_plus(u)}", ("login",))
    det = f"name={d.get('name')!r}, repos={d.get('public_repos')}, followers={d.get('followers')}" if s == "EXISTS" else ""
    return "GitHub", s, det, f"https://github.com/{u}"


def _gitlab(u):
    resp = safe_get(f"https://gitlab.com/api/v4/users?username={quote_plus(u)}",
                    headers={"Accept": "application/json"})
    if resp is None:
        return "GitLab", "no response", "", f"https://gitlab.com/{u}"
    try:
        arr = json.loads(resp.text)
    except Exception:
        return "GitLab", "UNVERIFIED", "", f"https://gitlab.com/{u}"
    if isinstance(arr, list) and arr:
        return "GitLab", "EXISTS", f"name={arr[0].get('name')!r}", f"https://gitlab.com/{u}"
    return "GitLab", "NOT FOUND", "", f"https://gitlab.com/{u}"


def _dockerhub(u):
    s, d = _probe_json(f"https://hub.docker.com/v2/users/{quote_plus(u)}/", ("username",))
    det = f"name={d.get('full_name')!r}" if s == "EXISTS" else ""
    return "Docker Hub", s, det, f"https://hub.docker.com/u/{u}"


def _huggingface(u):
    s, d = _probe_json(f"https://huggingface.co/api/users/{quote_plus(u)}/overview",
                       ("user", "name", "fullname"))
    det = f"fullname={d.get('fullname')!r}" if s == "EXISTS" else ""
    return "Hugging Face", s, det, f"https://huggingface.co/{u}"


def _bluesky(u):
    handle = u if "." in u else f"{u}.bsky.social"
    s, d = _probe_json(f"https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={quote_plus(handle)}",
                       ("did", "handle"))
    det = f"handle={d.get('handle')!r}, followers={d.get('followersCount')}" if s == "EXISTS" else ""
    return "Bluesky", s, det, f"https://bsky.app/profile/{handle}"


def _npm(u):
    s, d = _probe_json(f"https://registry.npmjs.org/-/user/org.couchdb.user:{quote_plus(u)}",
                       ("name", "username"))
    det = f"name={d.get('name')!r}" if s == "EXISTS" else ""
    return "npm", s, det, f"https://www.npmjs.com/~{u}"


VERIFIERS = {
    "GitHub": _github, "GitLab": _gitlab, "Docker Hub": _dockerhub,
    "Hugging Face": _huggingface, "Bluesky": _bluesky, "npm": _npm,
}


def _http_check(name, template, uname):
    """HTTP-only check -> UNVERIFIED (a 200 is not proof)."""
    url = template.replace("{u}", uname)
    diag = {}
    resp = safe_get(url, diag=diag)
    if resp is None:
        return name, f"no response ({diag.get('error', 'unknown')})", "", url
    if resp.status_code == 404:
        return name, "NOT FOUND", "", url
    if resp.status_code == 200:
        return name, "UNVERIFIED", "HTTP 200 (may be placeholder)", url
    return name, f"HTTP {resp.status_code}", "", url


def run(args: dict) -> str:
    """Verify a username across platforms."""
    uname = str(args.get("username", "")).strip().lstrip("@")
    if not uname:
        return "Username is empty."

    results = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        for name, status, detail, url in pool.map(lambda fn: fn(uname), VERIFIERS.values()):
            results[name] = (status, detail, url)

    templates = {s["name"]: s["profile"] for s in sites.list_sites()
                 if "platform" in [t.lower() for t in s.get("tags", [])] and s.get("profile")}
    extra = [(n, tp) for n, tp in templates.items() if n not in VERIFIERS]
    with ThreadPoolExecutor(max_workers=10) as pool:
        for name, status, detail, url in pool.map(lambda it: _http_check(it[0], it[1], uname), extra):
            results[name] = (status, detail, url)

    verified, unverified, notfound = [], [], []
    for name, (status, detail, url) in sorted(results.items()):
        line = f"- {name}: {status}" + (f"  [{detail}]" if detail else "") + f"  ({url})"
        (verified if status == "EXISTS" else notfound if status == "NOT FOUND" else unverified).append(line)

    out = [f"Username '{uname}' — VERIFIED (real API):"] + (verified or ["  (none)"])
    out += ["\nUNVERIFIED (HTTP only — open manually to confirm):"] + (unverified or ["  (none)"])
    out += ["\nNOT FOUND:"] + (notfound or ["  (none)"])
    out += ["\nRULE: Only VERIFIED is confirmed. Never treat UNVERIFIED 200s as real "
            "accounts — they are often placeholders or bot walls."]
    return sanitize_text("\n".join(out), 6000)
