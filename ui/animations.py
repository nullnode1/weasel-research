# =============================================================================
# ui/animations.py - CLI animations (centered cinematic boot + helpers)
# -----------------------------------------------------------------------------
# Built only on rich, no extra dependency. Kept SHORT on purpose (a tool that
# spends two seconds animating is an annoyance), and TTY-gated
# so piped/scripted use and tests skip it instantly.
#
# The boot shows loading progress and a short word-mark reveal on the alternate
# screen, then gives the terminal back to the menu.
# The live agent panel (ui/widgets.py) carries the motion during a run.
# =============================================================================

import sys
import time

from rich import box
from rich.align import Align
from rich.live import Live
from rich.padding import Padding
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.cells import cell_len

from ui.console import console
from ui.theme import MUTED, UI_PRIMARY, UI_SECONDARY, UI_FRAME, _lerp_hex

LOGO_ROWS = [
    "  ██╗    ██╗███████╗ █████╗ ███████╗███████╗██╗     ",
    "  ██║    ██║██╔════╝██╔══██╗██╔════╝██╔════╝██║     ",
    "  ██║ █╗ ██║█████╗  ███████║███████╗█████╗  ██║     ",
    "  ██║███╗██║██╔══╝  ██╔══██║╚════██║██╔══╝  ██║     ",
    "  ╚███╔███╔╝███████╗██║  ██║███████║███████╗███████╗",
]
# The art had a common 2-space left margin; keeping it in the block width made
# the visual word-mark sit slightly right of the true centre (and the narrower
# top rows read as left-biased). Normalise it away once so the glyph bounding
# box itself is what Align.center centres.
_MIN_LOGO_LEAD = min(len(r) - len(r.lstrip(" ")) for r in LOGO_ROWS)
if _MIN_LOGO_LEAD:
    LOGO_ROWS = [r[_MIN_LOGO_LEAD:] for r in LOGO_ROWS]
# Measure in TERMINAL CELLS, not len(): block-drawing glyphs are single-width but a
# naive len/justify mismatch is what made rows drift. Rows are padded to a common
# width and centred by hand so every line shares one axis.
_LOGO_W = max(cell_len(r) for r in LOGO_ROWS)
_LOGO_H = len(LOGO_ROWS)


def _interactive() -> bool:
    """Only animate on a real TTY; stay instant when output is piped/redirected."""
    try:
        return bool(sys.stdout.isatty())
    except Exception:
        return False


is_interactive = _interactive


def print_transition(output, frame, *, animate: bool = True) -> None:
    """Print a short entrance in place, or just its final frame in a pipe."""
    if not animate or not output.is_terminal or output.is_dumb_terminal:
        output.print(frame(1.0))
        return

    frames = 6
    with Live(frame(0.0), console=output, auto_refresh=False,
              redirect_stdout=False, redirect_stderr=False) as live:
        for step in range(1, frames + 1):
            time.sleep(0.018)
            live.update(frame(step / frames), refresh=True)


def accent_line(width: int, progress: float) -> Text:
    """Lavender-to-mint line that draws across the view without moving it."""
    lit = round(width * progress)
    line = Text(no_wrap=True)
    for index in range(lit):
        color = _lerp_hex(UI_PRIMARY, UI_SECONDARY, index / max(1, width - 1))
        line.append("━", style=color)
    line.append("─" * (width - lit), style=UI_FRAME)
    return line


def _too_narrow() -> bool:
    """True when the terminal cannot fit the word-mark; caller falls back to plain."""
    try:
        return console.width < _LOGO_W + 4
    except Exception:
        return True


def _screen_center(renderable, lines: int):
    """Place a renderable in the middle of the terminal (horizontal + vertical).

    ``lines`` is the block's line count; the top padding is recomputed from the
    live console height, so the boot sequence stays centered on any terminal.
    The renderable is wrapped in Align.center too: a fixed-width Panel inside
    Padding alone stayed left-aligned instead of centered.
    """
    try:
        height = console.height
    except Exception:
        height = 24
    top = max(0, (height - max(1, lines)) // 2)
    return Padding(Align.center(renderable), (top, 0, 0, 0))


def _place(full_row: str, shown: str, width: int = _LOGO_W) -> str:
    """Place a possibly-truncated row on the shared axis of ``full_row``.

    The left offset comes from the FULL row's width (so it never moves), and the
    visible ``shown`` piece grows to the right of that offset — i.e. the wipe draws
    left-to-right WITHOUT the row sliding. The right side is padded so the total is
    ``width`` cells, keeping every line the same length.
    """
    pad = max(0, width - cell_len(full_row))
    left = pad // 2
    prefix = " " * left
    visible = shown if shown else ""
    tail = max(0, width - cell_len(prefix + visible))
    return prefix + visible + " " * tail


def _logo_color(row_i: int, col_i: int) -> str:
    """Blend the interface accents across the word-mark."""
    u = col_i / max(1, _LOGO_W - 1)
    v = row_i / max(1, _LOGO_H - 1)
    return _lerp_hex(UI_PRIMARY, UI_SECONDARY, 0.78 * v + 0.22 * u)


def logo_text(reveal_cols: int = None, reveal_rows: int = None) -> Text:
    """Build the gradient word-mark; optional wipe makes it 'draw' in.

    ``reveal_rows`` shows the first N rows (top-down), ``reveal_cols`` the first N
    columns of every shown row (left-right). Combining both gives a diagonal wipe.
    Every row is placed on ONE shared axis (`_place`) so the block glyphs line up —
    a previous version relied on Text(justify) and the wide glyph rows drifted.
    Each glyph cell gets its own gradient colour, so the neon sweeps diagonally
    instead of colouring a whole row flat.
    """
    rows = _LOGO_H if reveal_rows is None else max(0, min(reveal_rows, _LOGO_H))
    logo = Text(no_wrap=True)
    for i in range(rows):
        full = LOGO_ROWS[i]
        shown = full if reveal_cols is None else full[:max(0, reveal_cols)]
        placed = _place(full, shown)
        for j, ch in enumerate(placed):
            if ch == " ":
                logo.append(ch)
            else:
                logo.append(ch, style=f"bold {_logo_color(i, j)}")
        logo.append("\n")
    return logo


def _scan_line(pos: int, width: int = None) -> Text:
    """A short sweep beneath the revealed word-mark."""
    width = width or _LOGO_W
    return accent_line(width, max(0, min(pos, width)) / width)


def _reveal_logo(live: Live) -> None:
    """Draw the word-mark within the boot animation's existing live view."""
    frames = 12
    block_lines = _LOGO_H + 2
    for step in range(1, frames + 1):
        cols = step * _LOGO_W // frames
        rows = step * _LOGO_H // frames + 1
        live.update(_screen_center(logo_text(cols, rows), block_lines), refresh=True)
        time.sleep(0.016)

    logo = logo_text()
    for pos in range(6, _LOGO_W + 6, 6):
        group = Table.grid(padding=0)
        group.add_column(justify="center")
        group.add_row(logo)
        group.add_row(_scan_line(pos))
        live.update(_screen_center(group, block_lines), refresh=True)
        time.sleep(0.02)


class _BootScreen:
    """Continuous loading progress with one status message at a time."""

    def __init__(self, steps: list, lang: str, duration: float = 0.65):
        self.steps = steps
        self.lang = lang
        self.duration = duration
        self.started = time.monotonic()

    def done(self) -> bool:
        return time.monotonic() - self.started >= self.duration

    def __rich_console__(self, console, options):
        from core.i18n import t
        elapsed = time.monotonic() - self.started
        ratio = min(1.0, elapsed / max(0.01, self.duration))
        idx = min(len(self.steps) - 1, int(ratio * len(self.steps)))
        finished = ratio >= 1.0
        current = self.steps[idx]

        title = Text(" ◈ " + t("app.title", self.lang) + " ",
                     style=f"bold {UI_PRIMARY}")
        inner = Table.grid(padding=(0, 1))
        inner.add_column(justify="center")

        line = Text(justify="center")
        line.append("◆ " if finished else "◇ ", style=UI_SECONDARY)
        line.append(current, style=f"bold {UI_SECONDARY}" if finished else MUTED)
        inner.add_row(line)

        width = max(1, min(44, options.max_width - 14))
        bar_line = Text(justify="center")
        bar_line.append_text(accent_line(width, ratio))
        bar_line.append(f"  {int(ratio * 100):3d}%", style=MUTED)
        inner.add_row(bar_line)

        tag = t("app.tagline", self.lang)
        if tag and tag != "app.tagline":
            inner.add_row(Text(tag, style=MUTED, justify="center"))

        panel = Panel(Align.center(inner), title=title, border_style=UI_FRAME,
                      box=box.ROUNDED, padding=(0, 2),
                      width=min(68, options.max_width))
        yield panel


def boot_sequence(draw_logo: bool = True, lang: str = "en") -> None:
    """Animate in an alternate screen so boot frames stay out of scrollback."""
    if not console.is_terminal or console.is_dumb_terminal:
        return

    from core.i18n import t
    try:
        from tools.registry import list_tool_names
        n_tools = len(list_tool_names())
    except Exception:
        n_tools = "many"

    steps = [
        t("boot.security", lang),
        t("boot.providers", lang),
        t("boot.tools", lang, n=n_tools),
        t("boot.languages", lang),
        t("boot.ready", lang),
    ]
    screen = _BootScreen(steps, lang)
    boot_lines = 6
    with Live(_screen_center(screen, boot_lines), console=console, screen=True,
              auto_refresh=False) as live:
        while not screen.done():
            time.sleep(0.03)
            live.update(_screen_center(screen, boot_lines), refresh=True)
        if draw_logo and not _too_narrow():
            _reveal_logo(live)


def reveal(lines: list, delay: float = 0.02) -> None:
    """Print already-styled lines one by one for a quick fade-in effect.

    Console-only and best-effort; when not a TTY it prints them all at once.
    """
    if not _interactive():
        for ln in lines:
            console.print(ln)
        return
    for ln in lines:
        console.print(ln)
        time.sleep(delay)
