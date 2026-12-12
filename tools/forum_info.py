# =============================================================================
# tools/forum_info.py - Detect which forum software a site runs
# -----------------------------------------------------------------------------
# Lets the agent (or user) ask "what forum engine does this site use?" before
# deciding how to read it. Uses tools/forum_engines/registry.detect_engine.
# =============================================================================

from urllib.parse import urlparse
from tools.forum_engines import registry


SCHEMA = {
    "type": "function",
    "function": {
        "name": "forum_info",
        "description": (
            "Detect which forum software a site runs (Discourse, Flarum, XenForo, "
            "vBulletin, MyBB, phpBB, ...). Useful before reading a profile or "
            "searching. Give the domain or a full URL."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Forum domain or URL, e.g. forum.example.com"},
            },
            "required": ["domain"],
        },
    },
}


def run(args: dict) -> str:
    """Return the detected forum engine for a domain."""
    domain = str(args.get("domain", "")).strip()
    if not domain:
        return "domain is required."
    if "://" in domain:
        domain = urlparse(domain).hostname or domain
    domain = domain.strip("/")

    detected = registry.detect_engine(domain)
    supported = ", ".join(registry.engine_names())
    if detected:
        return (f"Detected forum engine: {detected}  ({domain})\n"
                f"Supported engines: {supported}\n"
                "You can use forum_profile to read a user profile here.")
    return (f"Could not detect the forum engine for {domain} "
            "(site may block bots, be offline, or use an unsupported engine).\n"
            f"Supported engines: {supported}. forum_profile will still try each one.")
