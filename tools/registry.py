# =============================================================================
# tools/registry.py - Tool registry
# -----------------------------------------------------------------------------
# Collects all tool modules in one place. Each module exposes a SCHEMA (dict)
# and a run(args) function. Tool names are in English.
# =============================================================================

from tools import (
    web_search,
    page_reader,
    site_search,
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
)


# name -> module
_MODULES = {
    "web_search": web_search,
    "read_page": page_reader,
    "search_site": site_search,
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
    "discourse_profile": discourse_profile,
    "topic_hunt": topic_hunt,
    "compare_profiles": compare_profiles,
    "archive_lookup": archive_lookup,
}


def get_schemas() -> list:
    """All tool schemas for the LLM."""
    return [m.SCHEMA for m in _MODULES.values()]


def execute(name: str, args: dict) -> str:
    """Run a tool by name. Never crashes the agent."""
    module = _MODULES.get(name)
    if module is None:
        return f"Unknown tool: {name}"
    try:
        return module.run(args or {})
    except Exception as e:
        return f"TOOL ERROR ({name}): {e}"


def list_tool_names() -> list:
    """List tool names."""
    return list(_MODULES.keys())

