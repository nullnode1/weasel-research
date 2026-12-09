# =============================================================================
# tools/site_list.py - List available site modules from sites/
# =============================================================================

from core import sites


SCHEMA = {
    "type": "function",
    "function": {
        "name": "list_sites",
        "description": "List available site modules (found in sites/). Add your own JSON to extend.",
        "parameters": {
            "type": "object",
            "properties": {
                "tag": {"type": "string", "description": "Optional tag filter (e.g. 'forum')"},
            },
        },
    },
}


def run(args: dict) -> str:
    """List sites (optional tag filter)."""
    tag = str(args.get("tag", "")).strip().lower() or None
    items = sites.list_sites(tag)
    if not items:
        return "No site modules. Add JSON files under sites/."
    lines = [f"Site modules ({len(items)}):"]
    for s in items:
        tags = ",".join(s.get("tags", []))
        lines.append(f"- {s['name']}  {s['domain']}  (engine: {s.get('engine','site')})"
                     + (f"  [{tags}]" if tags else ""))
    lines.append("\nAdd your own in sites/<name>.json — {name, domain, search, profile}.")
    return "\n".join(lines)
