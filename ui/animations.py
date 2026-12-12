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

from rich.align import Align
from rich.live import Live
from rich.progress_bar import ProgressBar
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text
from rich.cells import cell_len

from ui.console import console
from ui.theme import ACCENT, OK, MUTED, DIM, PINK, CYAN, VIOLET, banner_line_color

LOGO_ROWS = [
    "  ██╗    ██╗███████╗ █████╗ ███████╗███████╗██╗     ",
    "  ██║    ██║██╔════╝██╔══██╗██╔════╝██╔════╝██║     ",
    "  ██║ █╗ ██║█████╗  ███████║███████╗█████╗  ██║     ",
    "  ██║███╗██║██╔══╝  ██╔══██║╚════██║██╔══╝  ██║     ",
    "  ╚███╔███╔╝███████╗██║  ██║███████║███████╗███████╗",
]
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


def logo_text(reveal_cols: int = None, reveal_rows: int = None) -> Text:
    """Build the gradient word-mark; optional wipe makes it 'draw' in.

    ``reveal_rows`` shows the first N rows (top-down), ``reveal_cols`` the first N
    columns of every shown row (left-right). Combining both gives a diagonal wipe.
    Every row is placed on ONE shared axis (`_place`) so the block glyphs line up —
    a previous version relied on Text(justify) and the wide glyph rows drifted.
    """
    rows = _LOGO_H if reveal_rows is None else max(0, min(reveal_rows, _LOGO_H))
    logo = Text(no_wrap=True)
    for i in range(rows):
        full = LOGO_ROWS[i]
        shown = full if reveal_cols is None else full[:max(0, reveal_cols)]
        logo.append(_place(full, shown) + "\n",
                    style=f"bold {banner_line_color(i, _LOGO_H)}")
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
    from ui.theme import _lerp_hex
    for x in range(scanned):
        t = (x / max(1, scanned)) if scanned else 0.0
        bar.append("─", style=_lerp_hex(VIOLET, CYAN, t))
    # bright head
    bar.append("━" * min(head, width - scanned), style=f"bold {PINK}")
    # leading, not-yet-reached part
    bar.append("─" * max(0, width - scanned - head), style=f"dim {CYAN}")
    return bar


def logo_reveal(delay: float = 0.014) -> None:
    """Diagonal-wipe the word-mark in, centred, then a colour scan line + flash."""
    if not _interactive():
        return
    if _too_narrow():
        console.print(logo_text())
        return

    frames = max(_LOGO_W // 3, _LOGO_H)
    with Live(Align.center(logo_text(0, 0)), console=console, transient=True,
              refresh_per_second=60) as live:
        # Phase 1: diagonal wipe — rows and columns grow together.
        for k in range(frames + 1):
            cols = int((k / frames) * _LOGO_W)
            rows = int((k / frames) * _LOGO_H) + 1
            live.update(Align.center(logo_text(cols, rows)))
            time.sleep(delay)
        # Phase 2: full logo with a colour-shifting scan line sweeping beneath it.
        for pos in range(0, _LOGO_W + 6, 6):
            group = Table.grid(padding=0)
            group.add_column(justify="center")
            group.add_row(logo_text())
            group.add_row(_scan_line(pos))
            live.update(Align.center(group))
            time.sleep(0.028)
        # Phase 3: a quick "flash" — the mark brightens for a beat, then settles.
        for _ in range(2):
            flash = Text(no_wrap=True)
            for i in range(_LOGO_H):
                flash.append(_place(LOGO_ROWS[i], LOGO_ROWS[i]) + "\n",
                             style="bold white")
            live.update(Align.center(flash))
            time.sleep(0.06)
    # Final, steady logo stays on screen.
    console.print(Align.center(logo_text()))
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


def boot_sequence(draw_logo: bool = True, lang: str = "en") -> None:
    """Centered cinematic boot: loading steps, then the logo draws in as finale."""
    # Fast path first: no TTY -> skip entirely (no import, no sleeps).
    if not _interactive():
        return

    try:
        from tools.registry import list_tool_names
        n_tools = len(list_tool_names())
    except Exception:
        n_tools = "many"

    # 1) Compact, centered loading line + progress bar; steps tick green.
    steps = [
        "initializing security module",
        "loading provider registry",
        f"wiring tool registry ({n_tools} tools)",
        "loading languages & sites",
        "ready",
    ]
    total = len(steps)

    def _render(done: int, current: str) -> Table:
        inner = Table.grid(padding=(0, 1))
        inner.add_column(justify="center")
        if done < total:
            line = Text()
            line.append("◇ ", style=f"bold {PINK}")
            line.append(current, style=MUTED)
            inner.add_row(line)
        else:
            inner.add_row(Text("✔ ready", style=f"bold {OK}"))
        inner.add_row(ProgressBar(total=total, completed=done, width=34,
                                  complete_style=ACCENT, finished_style=OK,
                                  pulse_style=PINK))
        return Align.center(inner)

    with Live(_render(0, steps[0]), console=console, transient=True,
              refresh_per_second=24) as live:
        for i, s in enumerate(steps):
            live.update(_render(i, s))
            time.sleep(0.14)
        live.update(_render(total, ""))
        time.sleep(0.16)
    console.print()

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
