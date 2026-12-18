# =============================================================================
# tools/discourse_profile.py - Read a forum user profile (ANY forum software)
# -----------------------------------------------------------------------------
# This tool is a thin wrapper around tools/forum_engines/. The agent only gives a
# domain + username; the registry detects the forum software (Discourse, Flarum,
# XenForo, vBulletin, MyBB, phpBB, ...) and reads the profile with the right
# adapter. To add a new forum engine, see tools/forum_engines/registry.py.
#
# The tool is exposed as `forum_profile` (see SCHEMA). It used to be called
# `discourse_profile`, but the name made the model believe it only worked on
# Discourse — it tried raw URLs on other forums instead of calling the tool that
# already handled them. The old key is registered as an alias so existing prompts
# and habits keep working.
# =============================================================================

from urllib.parse import urlparse
from core.security import sanitize_text, clean_untrusted
from tools.forum_engines import registry


SCHEMA = {
    "type": "function",
    "function": {
        "name": "forum_profile",
        "description": (
            "Read a user's public profile on ANY forum software — Discourse, Flarum, "
            "XenForo, vBulletin, MyBB, phpBB. The engine is auto-detected from the "
            "site, so you do NOT need to know what the forum runs on. Give the domain "
            "and the username (or the numeric member id on classic forums). "
            "PREFER THIS over guessing profile URLs by hand."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "domain": {"type": "string",
                           "description": "Forum domain, e.g. forum.example.com"},
                "username": {"type": "string",
                             "description": "Username or numeric user id"},
            },
            "required": ["domain", "username"],
        },
    },
}


def run(args: dict) -> str:
    """Fetch a forum profile with engine auto-detection (bot-wall resilient)."""
    domain = str(args.get("domain", "")).strip()
    uname = str(args.get("username", "")).strip().lstrip("@")
    if not domain or not uname:
        return "domain and username are required."

    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    domain = domain.strip("/")

    result = registry.read_profile(domain, uname)

    if not result.get("ok"):
        tried = result.get("tried") or [result.get("note", "no data")]
        return sanitize_text(
            f"Forum profile lookup failed for {domain}/user/{uname}.\n"
            f"Detected engine: {result.get('engine', 'unknown')}.\n"
            "Attempts:\n  - " + "\n  - ".join(tried)
            + "\nThe forum may be behind a hard bot wall (Cloudflare) or require login. "
              "If you have the page content, paste it in and the agent can summarize it.",
            4000,
        )

    engine = result.get("engine", "unknown")
    title = result.get("title") or f"@{uname}"
    title_block = clean_untrusted(sanitize_text(title, 200), 300)
    out = [f"Forum profile on {domain}  (engine: {engine})", title_block]
    for label, value in (result.get("fields") or {}).items():
        if value not in (None, ""):
            out.append(f"- {label}: {value}")
    if result.get("url"):
        out.append(f"- Profile URL: {result['url']}")
    out.append("\nUse the name/bio text above as extra search keys for cross-site lookup.")
    return sanitize_text("\n".join(out), 4000)
