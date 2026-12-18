# =============================================================================
# ui/theme.py - Monochrome (black & white) terminal theme
# -----------------------------------------------------------------------------
# A clean grayscale look for dark terminals: pure white primary accent, soft
# greys for secondary elements, and a silver banner gradient (white -> grey ->
# white). The dashboard and chat share a small accent palette alongside the
# grayscale base theme.
# =============================================================================

from rich.theme import Theme


# --- Monochrome palette -------------------------------------------------------
# Brightness ladder: ACCENT/VIOLET are near-white, PINK/PURPLE mid-light greys,
# ORANGE/GOLD softer greys. This keeps panels readable on a black terminal while
# remaining strictly black/white/grey.
CYAN     = "#ffffff"   # PRIMARY accent (titles, prompt, border)
CYAN_SOFT = "#ededed"  # assistant bubble / secondary text
TEAL     = "#d6d6d6"
PINK     = "#bdbdbd"   # secondary accent / subtle highlights
PINK_SOFT = "#c9c9c9"
VIOLET   = "#f2f2f2"   # banner top
PURPLE   = "#dddddd"
ORANGE   = "#9a9a9a"   # banner bottom / quiet accent
GOLD     = "#e8e8e8"

ACCENT   = CYAN
ACCENT_2 = PINK
ACCENT_3 = VIOLET

OK       = "#e6e6e6"
WARN     = "#bdbdbd"
ERR      = "#ffffff"
MUTED    = "grey58"
DIM      = "grey35"

# Shared by the dashboard and conversation. Keep colour in the chrome so message
# text is readable against the terminal's own background.
UI_PRIMARY   = "#c4b5fd"   # lavender: dashboard and assistant
UI_SECONDARY = "#7ddfc5"   # mint: input and user
UI_FRAME     = "#727c9c"   # slate: secondary borders and unlit animation cells
UI_INK       = "#182033"   # dark text on filled key badges
CONTENT_WIDTH = 104
CHAT_CARD_WIDTH = 92

# Chat bubble shades: user is a softer silver, assistant is bright white so the
# transcript still reads as two distinct speakers without using colour.
USER     = "#cfcfcf"
BOT      = "#ffffff"

# Silver banner gradient (top -> bottom): bright white -> silver -> white.
BANNER_STOPS = ("#ffffff", "#c4c4c4", "#f4f4f4", "#8f8f8f", "#ffffff")


THEME = Theme({
    # Base
    "title":        f"bold {CYAN}",
    "accent":       f"bold {CYAN}",
    "muted":        MUTED,
    "dim":          DIM,
    "text":         "white",
    "ok":           f"bold {OK}",
    "warn":         f"bold {WARN}",
    "err":          f"bold {ERR}",

    # Components
    "panel.title":  f"bold {CYAN}",
    "panel.border": CYAN,
    "table.head":   f"bold {CYAN}",
    "table.row":    "white",
    "key.valid":    f"bold {OK}",
    "key.invalid":  DIM,
    "rule.line":    f"dim {CYAN}",

    # Menu
    "menu.key":     f"bold {PINK}",
    "menu.item":    "white",
    "menu.hint":    DIM,

    # Tool lines
    "tool.name":    f"bold {CYAN}",
    "tool.args":    "grey58",
    "tool.result":  "grey66",
    "token":        f"bold {CYAN}",
})

# Kept for older imports (ui.console applied MONO_THEME before).
MONO_THEME = THEME

# Panel border style: white frames, rounded box.
BORDER = CYAN
BORDER_THICK = "box.ROUNDED"

# Tool-category chip shades (used by widgets to tint tool names by family) —
# a grayscale brightness ladder so a run is still scannable in monochrome.
TOOL_COLORS = {
    "search":  "#ffffff",   # web_search, smart_search, search_site
    "read":    "#dedede",   # read_page, snapshot_page, extract_links
    "browser": "#c2c2c2",   # browser_fetch, browser_search
    "people":  "#d4d4d4",   # multi_identity, account_correlate ...
    "forum":   "#ededed",   # forum_profile, forum_info, forum_search
    "platform": "#aaaaaa",  # cms_info, save_report
}


def _lerp_hex(a: str, b: str, t: float) -> str:
    """Linear blend between two #rrggbb colours (t in 0..1) -> #rrggbb."""
    def _rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    t = max(0.0, min(1.0, t))
    return "#{:02x}{:02x}{:02x}".format(
        round(ra + (rb - ra) * t),
        round(ga + (gb - ga) * t),
        round(ba + (bb - ba) * t),
    )


def banner_line_color(index: int, total: int) -> str:
    """Colour for banner row ``index`` of ``total``, sweeping through the stops.

    Gives the word mark a vertical gradient without per-character cost.
    """
    if total <= 1:
        return ACCENT
    stops = BANNER_STOPS
    pos = (index / (total - 1)) * (len(stops) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(stops) - 1)
    return _lerp_hex(stops[lo], stops[hi], pos - lo)


def token_color(ratio: float) -> str:
    """Monochrome brightness ladder as the budget fills (ratio 0..1)."""
    if ratio < 0.6:
        return OK
    if ratio < 0.85:
        return WARN
    return ERR


def bar(value: int, total: int, width: int = 20, colors: bool = True) -> str:
    """Build a text progress bar, e.g. [██████░░░░] 60%.

    When ``colors`` is True the filled cells are wrapped in the budget colour so a
    caller can drop it straight into a rich Text/panel. Callers that need a plain
    string (tests, non-rich output) pass ``colors=False``.
    """
    if total <= 0:
        return "[" + "░" * width + "]   0%"
    ratio = max(0.0, min(1.0, value / total))
    filled = int(width * ratio)
    core = "█" * filled + "░" * (width - filled)
    if colors:
        core = f"[{token_color(ratio)}]{core}[/]"
    return "[" + core + f"] {int(ratio*100):3d}%"
