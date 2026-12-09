# =============================================================================
# tools/username_variants.py - Generate username/handle variants from a name or handle
# Helps person research: a real name yields many possible handles to try.
# =============================================================================

import re


SCHEMA = {
    "type": "function",
    "function": {
        "name": "username_variants",
        "description": "Generate likely username variants from a person's name or handle (for cross-site search).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "A real name or existing username, e.g. 'John Doe' or 'johndoe'"},
            },
            "required": ["name"],
        },
    },
}


def run(args: dict) -> str:
    """Generate handle variants."""
    raw = str(args.get("name", "")).strip()
    if not raw:
        return "Name is empty."

    # Normalize: lowercase, strip diacritics-ish
    base = raw.lower().strip()
    parts = re.split(r"[\s._\-]+", base)
    parts = [p for p in parts if p]
    if not parts:
        return "Name is empty."

    variants = set()
    joined = "".join(parts)
    variants.add(joined)
    variants.add("_".join(parts))
    variants.add(".".join(parts))
    variants.add("-".join(parts))
    if len(parts) >= 2:
        first, last = parts[0], parts[-1]
        variants.add(first + last)
        variants.add(first[0] + last)                 # jdoe
        variants.add(first + last[0])                # johnd
        variants.add(first[0] + "." + last)          # j.doe
        variants.add(last + first)                   # doejohn
        variants.add(first)
        variants.add(last)
        variants.add(first + "_" + last)

    # Drop too-short and dedupe
    variants = sorted({v for v in variants if len(v) >= 3})

    lines = [f"Username variants for '{raw}' ({len(variants)}):"]
    for v in variants:
        lines.append(f"- {v}")
    lines.append("\nTry these with multi_identity / search_site / user_posts.")
    return "\n".join(lines)
