# =============================================================================
# ui/animations.py - CLI animations (centered cinematic boot + helpers)
# -----------------------------------------------------------------------------
# Built only on rich, no extra dependency. Kept SHORT on purpose (a tool that
# spends two seconds animating is an annoyance), and TTY-gated (`_interactive`)
# so piped/scripted use and tests skip it instantly.
#
# The boot is a small cinematic on a real terminal:
#   1. the word-mark draws in TOP-DOWN and LEFT-RIGHT at once (a diagonal wipe),
#      centred in the terminal;
#   2. a thin neon "scan line" sweeps under it;
#   3. the tagline fades in, then a compact status line + progress bar report the
#      modules loading;
#   4. the finished, steady logo stays.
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
from ui.theme import (ACCENT, OK, MUTED, DIM, PINK, CYAN, VIOLET, BORDER,
                      BANNER_STOPS, _lerp_hex)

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


# Public alias used by main.py (keeps the private name for existing tests).
is_interactive = _interactive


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
    """2D sunset gradient: vertical sweep with a gentle horizontal drift."""
    u = col_i / max(1, _LOGO_W - 1)
    v = row_i / max(1, _LOGO_H - 1)
    pos = (0.78 * v + 0.22 * u) * (len(BANNER_STOPS) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(BANNER_STOPS) - 1)
    return _lerp_hex(BANNER_STOPS[lo], BANNER_STOPS[hi], pos - lo)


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
    """A neon bar whose bright head at ``pos`` sweeps left-to-right, colour-shifting.

    The trailing cells fade from violet to cyan, the head is hot pink and the not-
    yet-reached part is a faint cyan — a little "light saber" crossing the logo.
    """
    width = width or _LOGO_W
    pos = max(0, min(pos, width))
    bar = Text(no_wrap=True)
    head = 8
    # already-scanned (right behind the head) fades violet -> cyan
    scanned = max(0, pos - head)
    for x in range(scanned):
        t = (x / max(1, scanned)) if scanned else 0.0
        bar.append("─", style=_lerp_hex(VIOLET, CYAN, t))
    # bright head with a soft glow trailing behind it
    head_len = min(head, width - scanned)
    for x in range(head_len):
        t = x / max(1, head_len - 1)
        bar.append("━", style=f"bold {_lerp_hex(PINK, '#ffffff', 0.35 * (1 - t))}")
    # leading, not-yet-reached part
    bar.append("─" * max(0, width - scanned - head), style=f"dim {CYAN}")
    return bar


def logo_reveal(delay: float = 0.014) -> None:
    """Diagonal-wipe the word-mark in, screen-centered, then scan line + flash."""
    if not _interactive():
        return
    if _too_narrow():
        console.print(_screen_center(logo_text(), _LOGO_H + 1))
        return

    frames = max(_LOGO_W // 3, _LOGO_H)
    block_lines = _LOGO_H + 2
    with Live(_screen_center(Align.center(logo_text(0, 0)), block_lines),
              console=console, transient=True, refresh_per_second=60) as live:
        # Phase 1: diagonal wipe — rows and columns grow together.
        for k in range(frames + 1):
            cols = int((k / frames) * _LOGO_W)
            rows = int((k / frames) * _LOGO_H) + 1
            live.update(_screen_center(Align.center(logo_text(cols, rows)),
                                       block_lines))
            time.sleep(delay)
        # Phase 2: full logo with a bright scan line sweeping beneath it.
        for pos in range(0, _LOGO_W + 6, 6):
            group = Table.grid(padding=0)
            group.add_column(justify="center")
            group.add_row(logo_text())
            group.add_row(_scan_line(pos))
            live.update(_screen_center(Align.center(group), block_lines))
            time.sleep(0.028)
        # Phase 3: a quick "flash" — the mark brightens for a beat, then settles.
        for _ in range(2):
            flash = Text(no_wrap=True)
            for i in range(_LOGO_H):
                flash.append(_place(LOGO_ROWS[i], LOGO_ROWS[i]) + "\n",
                             style="bold white")
            live.update(_screen_center(Align.center(flash), block_lines))
            time.sleep(0.06)
    # Final, steady logo stays on screen (vertically centered too).
    console.print(_screen_center(Align.center(logo_text()), block_lines))
    console.print()


def _tagline_under_logo(lang: str, width: int = 44) -> Table:
    """The finished header: centred gradient logo + tagline rule under it."""
    from core.i18n import t
    tag = t("app.tagline", lang) if _safe_t(t, lang) else ""
    tbl = Table.grid(padding=0)
    tbl.add_column(justify="center")
    tbl.add_row(logo_text())
    if tag:
        rule = Text()
        rule.append("  ~  ", style=CYAN)
        rule.append(tag, style=MUTED)
        rule.append("  ~  ", style=CYAN)
        tbl.add_row(rule)
    return tbl


def _safe_t(t, lang):
    try:
        return bool(t("app.tagline", lang))
    except Exception:
        return False


class _BootScreen:
    """Smooth, continuous boot progress panel (no discrete step jumps).

    Rendered through a Rich Live loop: progress is a function of elapsed time,
    the leading edge is a bright diamond, and the fill has a subtle silver
    gradient. Only one quiet status line is shown at a time.
    """

    def __init__(self, steps: list, lang: str, duration: float = 1.05):
        self.steps = steps
        self.lang = lang
        self.duration = duration
        self.started = time.time()

    def done(self) -> bool:
        return time.time() - self.started >= self.duration

    def __rich_console__(self, console, options):
        from core.i18n import t
        elapsed = time.time() - self.started
        ratio = min(1.0, elapsed / max(0.01, self.duration))
        idx = min(len(self.steps) - 1, int(ratio * len(self.steps)))
        finished = ratio >= 1.0
        current = self.steps[idx] if not finished else "ready"

        title = Text(" ◈ " + t("app.title", self.lang) + " ",
                     style=f"bold {ACCENT}")
        inner = Table.grid(padding=(0, 1))
        inner.add_column(justify="center")

        line = Text(justify="center")
        line.append("◆ " if finished else "◇ ",
                    style=f"bold {OK if finished else ACCENT}")
        line.append(current, style=f"bold {OK}" if finished else MUTED)
        inner.add_row(line)

        width = 44
        filled = int(width * ratio)
        bar = Text()
        for i in range(width):
            if i < filled:
                shade = _lerp_hex("#8f8f8f", "#ffffff",
                                  i / max(1, filled - 1))
                bar.append("━", style=shade)
            elif i == filled and not finished:
                bar.append("◆", style=f"bold {ACCENT}")
            else:
                bar.append("─", style=DIM)
        bar_line = Text(justify="center")
        bar_line.append_text(bar)
        bar_line.append(f"  {int(ratio * 100):3d}%", style=DIM)
        inner.add_row(bar_line)

        tag = t("app.tagline", self.lang)
        if tag and tag != "app.tagline":
            inner.add_row(Text(tag, style=DIM, justify="center"))

        max_w = getattr(options, "max_width", 66) or 66
        panel = Panel(Align.center(inner), title=title, border_style=BORDER,
                      box=box.ROUNDED, padding=(0, 2),
                      width=max(20, min(68, max_w)))
        yield panel


def boot_sequence(draw_logo: bool = True, lang: str = "en") -> None:
    """Centered cinematic boot: smooth progress panel, then the logo reveal."""
    # Fast path first: no TTY -> skip entirely (no import, no sleeps).
    if not _interactive():
        return

    try:
        from tools.registry import list_tool_names
        n_tools = len(list_tool_names())
    except Exception:
        n_tools = "many"

    steps = [
        "initializing security module",
        "loading provider registry",
        f"wiring tool registry ({n_tools} tools)",
        "loading languages & sites",
        "ready",
    ]
    screen = _BootScreen(steps, lang)
    boot_lines = 6
    with Live(_screen_center(screen, boot_lines), console=console,
              transient=True, refresh_per_second=30) as live:
        while not screen.done():
            live.update(_screen_center(screen, boot_lines))
            time.sleep(0.03)
        live.update(_screen_center(screen, boot_lines))
        time.sleep(0.14)

    # 2) FINALE: the word-mark draws itself (diagonal wipe -> scan line -> flash),
    #    then settles, with the tagline fading in beneath it.
    if draw_logo:
        logo_reveal()
        tag = ""
        try:
            from core.i18n import t as _t
            v = _t("app.tagline", lang)
            tag = "" if v == "app.tagline" else v
        except Exception:
            tag = ""
        if tag:
            line = Text(justify="center")
            line.append("~  ", style=CYAN)
            line.append(tag, style=MUTED)
            line.append("  ~", style=CYAN)
            console.print(Align.center(line))
            console.print()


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
