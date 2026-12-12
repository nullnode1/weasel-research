# =============================================================================
# ui/theme.py - "Vice City" neon theme
# -----------------------------------------------------------------------------
# 80s Miami neon over a dark terminal: hot pink accent, cyan borders, and a
# sunset banner gradient (violet -> pink -> orange). Text stays white so the
# neon frames it instead of fighting it for readability — full neon everywhere is
# what makes a TUI unusable. Colour is used for: the banner gradient, panel
# borders/titles, the token bar (neon green -> amber -> red) and tool-family chips.
#
# All colour values live here so the look can be retuned in one place. Styles are
# registered on the rich Theme; raw hex is used only where rich needs a per-cell
# colour (gradients, the token bar).
# =============================================================================

from rich.theme import Theme


# --- Vice City neon palette ---------------------------------------------------
# "Miami sunset" — the blue of dusk, the pink of neon signs, a violet horizon and
# an orange sun. Cyan is the PRIMARY accent (it carries titles/borders/prompt) so
# the whole UI does not drown in pink; pink, violet and orange are accents used for
# contrast (user bubble, banner gradient, tool chips). Retune the whole look here.
CYAN     = "#22e0ff"   # neon cyan — PRIMARY accent (titles, prompt, border)
CYAN_SOFT = "#7fe9ff"  # lighter cyan — assistant bubble
TEAL     = "#2ef0c8"   # neon teal — assistant accent / ok-ish
PINK     = "#ff4fd8"   # neon pink — secondary accent (user bubble, highlights)
PINK_SOFT = "#ff8fe6"  # lighter pink — user bubble border/name
VIOLET   = "#9b5cff"   # neon violet — banner top / headings
PURPLE   = "#c77dff"   # light violet
ORANGE   = "#ffa94d"   # sunset orange — banner bottom / warnings-ish accent
GOLD     = "#ffd23f"   # golden yellow

ACCENT   = CYAN        # primary accent used everywhere a single hue is needed
ACCENT_2 = PINK
ACCENT_3 = VIOLET

OK       = "#39ff88"   # neon green
WARN     = "#ffcf4d"   # neon amber
ERR      = "#ff4d7d"   # neon red/pink
MUTED    = "grey62"
DIM      = "grey39"

# Chat bubble colours: the user speaks in pink, the assistant answers in cyan so a
# conversation is scannable at a glance even through a long transcript.
USER     = PINK_SOFT   # user bubble border + name
BOT      = CYAN_SOFT   # assistant bubble border + name

# Banner gradient stops (top -> bottom): a full sunset sweep — violet, cyan, pink,
# orange — so the word mark reads like neon over a dusk sky.
BANNER_STOPS = (VIOLET, CYAN, PINK, ORANGE, PINK)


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

# Panel border style: neon cyan frames, rounded box.
BORDER = CYAN
BORDER_THICK = "box.ROUNDED"

# Tool-category chip colours (used by widgets to tint tool names by family) —
# all neon so a run looks scannable against the dark background.
TOOL_COLORS = {
    "search":  "#22e0ff",   # web_search, smart_search, search_site
    "read":    "#3df5d0",   # read_page, snapshot_page, extract_links
    "browser": "#ff2fb3",   # browser_fetch, browser_search
    "people":  "#ff8fd6",   # multi_identity, account_correlate ...
    "forum":   "#39ff88",   # forum_profile, forum_info, forum_search
    "platform": "#ffd23f",  # cms_info, save_report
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
    """Green -> amber -> red as the budget fills (ratio 0..1)."""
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
