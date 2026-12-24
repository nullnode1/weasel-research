# =============================================================================
# tools/registry.py - Tool registry
# -----------------------------------------------------------------------------
# Collects all tool modules in one place. Each module exposes a SCHEMA (dict)
# and a run(args) function. Tool names are in English.
# =============================================================================

import traceback

from tools import (
    web_search,
    page_reader,
    site_search,
    site_url,
    page_snapshot,
    user_posts,
    multi_identity,
    forum_search,
    wikipedia,
    file_search,
    torrent_search,
    site_list,
    extract_links,
    username_variants,
    discourse_profile,
    topic_hunt,
    compare_profiles,
    archive_lookup,
    account_correlate,
    forum_info,
    search_cascade,
    cms_info,
    identity_pivot,
    save_report,
    sitemap,
)
# Browser tools live in their own package. There are TWO of them: browser_fetch
# (open a protected page in a real visible browser, let the USER solve any
# challenge, return the text) and browser_search (run a query in that browser).
# The old multi-step "persistent session" set (open/read/click/back/tabs/close)
# was removed: it kept a window open across calls and, because it had six tools
# and many steps, the model over-used it, reopened the same URL and guessed ids —
# burning tokens for worse answers. browser_fetch is one self-contained call per
# page, which is simpler and far harder for the model to misuse.
from tools.browser import fetch as browser_fetch
from tools.browser import search as browser_search


# name -> module
#
# NOTE on `forum_profile`: the module is still tools/discourse_profile.py (it
# predates multi-engine support), but the tool is exposed under the neutral name
# because it auto-detects the forum software. An earlier name, `discourse_profile`,
# made the model assume it only covered Discourse, so on XenForo/phpBB sites it
# hand-built profile URLs instead of calling this tool. `discourse_profile` stays
# as an alias: old prompts, notes and muscle memory keep working, and `execute()`
# resolves both names.
_MODULES = {
    "web_search": web_search,
    "read_page": page_reader,
    "search_site": site_search,
    "site_url": site_url,
    "snapshot_page": page_snapshot,
    "user_posts": user_posts,
    "multi_identity": multi_identity,
    "forum_search": forum_search,
    "wikipedia": wikipedia,
    "file_search": file_search,
    "torrent_search": torrent_search,
    "list_sites": site_list,
    "extract_links": extract_links,
    "username_variants": username_variants,
    "forum_profile": discourse_profile,
    "topic_hunt": topic_hunt,
    "compare_profiles": compare_profiles,
    "archive_lookup": archive_lookup,
    "account_correlate": account_correlate,
    "forum_info": forum_info,
    "browser_fetch": browser_fetch,
    "browser_search": browser_search,
    "smart_search": search_cascade,
    "cms_info": cms_info,
    "identity_pivot": identity_pivot,
    "save_report": save_report,
    "sitemap": sitemap,
}

# Deprecated tool names -> the module that now serves them. Kept so a stale prompt
# or an older saved transcript still works; they are NOT advertised to the model.
_ALIASES = {
    "discourse_profile": "forum_profile",
}


def get_schemas() -> list:
    """All tool schemas for the LLM."""
    return [m.SCHEMA for m in _MODULES.values()]


# Tool subsets per mode. Sending only the relevant tools on each request cuts the
# tool-schema token cost a lot — important for users on small/low-cost API budgets.
# A mode not listed here (or None) gets ALL tools.
_MODE_TOOLS = {
    # "mini": compact mode for small/local models (6 tools, standalone short
    # prompt). Deliberately no browser/site-specific/people tools.
    "mini": {
        "web_search", "wikipedia", "read_page", "extract_links",
        "site_url", "save_report",
    },
    # "simple": fast lane. Read-only HTTP tools only — NO browser tools,
    # which is the whole point of the mode (no window opens, no CAPTCHA waits).
    "simple": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "search_site", "site_url", "list_sites",
        "multi_identity", "save_report",
    },
    "chat": {
        "web_search", "wikipedia", "read_page", "extract_links",
        "multi_identity", "account_correlate", "forum_profile", "forum_info",
        "username_variants", "browser_fetch", "cms_info", "identity_pivot",
        "browser_search", "smart_search", "site_url", "list_sites", "sitemap",
        "save_report",
    },
    "normal": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "browser_fetch", "browser_search", "smart_search", "site_url", "list_sites",
        "sitemap", "save_report",
    },
    "site": {
        "search_site", "list_sites", "read_page", "extract_links", "web_search",
        "browser_fetch", "cms_info", "browser_search", "smart_search", "site_url",
        "sitemap", "save_report",
    },
    "compare": {
        "web_search", "read_page", "wikipedia", "extract_links", "archive_lookup",
        "browser_fetch", "browser_search", "smart_search", "site_url", "list_sites",
        "sitemap", "save_report",
    },
    "deep": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "search_site", "list_sites", "snapshot_page", "topic_hunt", "file_search",
        "torrent_search", "forum_search", "forum_info", "forum_profile", "compare_profiles",
        "browser_fetch", "cms_info",
        "identity_pivot", "browser_search", "smart_search", "site_url", "sitemap",
        "save_report",
    },
    "person": {
        "web_search", "read_page", "extract_links", "archive_lookup",
        "multi_identity", "account_correlate", "user_posts", "forum_search",
        "forum_profile", "forum_info", "username_variants", "compare_profiles",
        "topic_hunt", "browser_fetch", "cms_info", "identity_pivot", "browser_search",
        "smart_search", "site_url", "list_sites", "sitemap", "save_report",
    },
}


def get_schemas_for_mode(mode: str = None) -> list:
    """Tool schemas limited to what ``mode`` needs (all tools if unknown)."""
    allowed = _MODE_TOOLS.get(mode)
    if not allowed:
        return get_schemas()
    return [m.SCHEMA for name, m in _MODULES.items() if name in allowed]


def tool_available(name: str, mode: str) -> bool:
    """Whether the mode allows this call, including compatible old names."""
    allowed = _MODE_TOOLS.get(mode)
    return not allowed or _ALIASES.get(name, name) in allowed


def execute(name: str, args: dict) -> str:
    """Run a tool by name. Never crashes the agent.

    On failure, return the exception type and the failing source line so the
    reason is visible (still a short, LLM-friendly string).
    """
    module = _MODULES.get(name) or _MODULES.get(_ALIASES.get(name, ""))
    if module is None:
        return f"Unknown tool: {name} (available: {', '.join(_MODULES)})"
    try:
        return module.run(args or {})
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)
        where = f" at {tb[-1].filename.split('/')[-1]}:{tb[-1].lineno}" if tb else ""
        return f"TOOL ERROR ({name}) {type(e).__name__}{where}: {e}"


def list_tool_names() -> list:
    """List tool names."""
    return list(_MODULES.keys())

