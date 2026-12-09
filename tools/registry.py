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
)
# Browser tools live in their own package (they share one Playwright worker and
# are the only group big enough to warrant a folder).
from tools.browser import fetch as browser_fetch
from tools.browser import search as browser_search
from tools.browser import session as browser_session


# browser_session exposes FOUR tools from one module; wrap each as its own
# "module-like" object with .SCHEMA and .run so the registry treats them alike.
class _SessionTool:
    def __init__(self, schema, run_fn):
        self.SCHEMA = schema
        self._run = run_fn

    def run(self, args):
        return self._run(args or {})


_open_tool = _SessionTool(browser_session.OPEN_SCHEMA, browser_session.run_open)
_read_tool = _SessionTool(browser_session.READ_SCHEMA, browser_session.run_read)
_click_tool = _SessionTool(browser_session.CLICK_SCHEMA, browser_session.run_click)
_close_tool = _SessionTool(browser_session.CLOSE_SCHEMA, browser_session.run_close)
_back_tool = _SessionTool(browser_session.BACK_SCHEMA, browser_session.run_back)
_tabs_tool = _SessionTool(browser_session.TABS_SCHEMA, browser_session.run_tabs)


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
    "open_browser_session": _open_tool,
    "session_read": _read_tool,
    "session_click": _click_tool,
    "close_browser_session": _close_tool,
    "session_back": _back_tool,
    "session_tabs": _tabs_tool,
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
    # "simple": fast lane. Read-only HTTP tools only — NO browser session tools,
    # which is the whole point of the mode (no window opens, no CAPTCHA waits).
    "simple": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "search_site", "site_url", "list_sites", "smart_search",
        "multi_identity", "save_report",
    },
    "chat": {
        "web_search", "wikipedia", "read_page", "extract_links",
        "multi_identity", "account_correlate", "forum_profile", "forum_info",
        "username_variants", "browser_fetch", "cms_info", "identity_pivot",
        "browser_search", "smart_search", "site_url", "save_report",
        "open_browser_session", "session_read", "session_click", "session_back",
        "session_tabs", "close_browser_session",
    },
    "normal": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "browser_search", "smart_search", "site_url", "save_report",
    },
    "site": {
        "search_site", "list_sites", "read_page", "extract_links", "web_search",
        "browser_fetch", "cms_info", "browser_search", "smart_search", "site_url",
        "save_report",
        "open_browser_session", "session_read", "session_click", "session_back",
        "session_tabs", "close_browser_session",
    },
    "compare": {
        "web_search", "read_page", "wikipedia", "extract_links", "archive_lookup",
        "browser_search", "smart_search", "site_url", "save_report",
    },
    "deep": {
        "web_search", "wikipedia", "read_page", "extract_links", "archive_lookup",
        "search_site", "list_sites", "snapshot_page", "topic_hunt", "file_search",
        "forum_info", "forum_profile", "browser_fetch", "cms_info",
        "identity_pivot", "browser_search", "smart_search", "site_url", "save_report",
        "open_browser_session", "session_read", "session_click", "session_back",
        "session_tabs", "close_browser_session",
    },
    "person": {
        "web_search", "read_page", "extract_links", "archive_lookup",
        "multi_identity", "account_correlate", "user_posts", "forum_search",
        "forum_profile", "forum_info", "username_variants", "compare_profiles",
        "topic_hunt", "browser_fetch", "cms_info", "identity_pivot", "browser_search",
        "smart_search", "site_url", "save_report",
        "open_browser_session", "session_read", "session_click", "session_back",
        "session_tabs", "close_browser_session",
    },
}


def get_schemas_for_mode(mode: str = None) -> list:
    """Tool schemas limited to what ``mode`` needs (all tools if unknown)."""
    allowed = _MODE_TOOLS.get(mode)
    if not allowed:
        return get_schemas()
    return [m.SCHEMA for name, m in _MODULES.items() if name in allowed]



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

