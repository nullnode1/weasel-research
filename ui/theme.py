# =============================================================================
# ui/theme.py - Monochrome theme
# Simple black / white / gray palette. All UI styles are defined here.
# =============================================================================

from rich.theme import Theme

MONO_THEME = Theme({
    # Base
    "title":        "bold bright_white",
    "accent":       "bold white",
    "muted":        "grey62",
    "dim":          "grey39",
    "text":         "white",
    "ok":           "bold white",
    "warn":         "bold yellow",
    "err":          "bold red",

    # Components
    "panel.title":  "bold bright_white",
    "panel.border": "grey42",
    "table.head":   "bold bright_white",
    "table.row":    "white",
    "key.valid":    "bold white",
    "key.invalid":  "grey39",

    # Tool lines
    "tool.name":    "bold white",
    "tool.args":    "grey58",
    "tool.result":  "grey66",
    "token":        "bold bright_white",
})


BORDER = "grey42"
BORDER_THICK = "box.DOUBLE"


def bar(value: int, total: int, width: int = 20) -> str:
    """Build a text progress bar, e.g. [██████░░░░] 60%."""
    if total <= 0:
        return "[" + "░" * width + "]   0%"
    ratio = max(0.0, min(1.0, value / total))
    filled = int(width * ratio)
    return "[" + "█" * filled + "░" * (width - filled) + f"] {int(ratio*100):3d}%"
