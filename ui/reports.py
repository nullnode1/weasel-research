# =============================================================================
# ui/reports.py - The saved-reports browser (list, open-by-number, render)
# -----------------------------------------------------------------------------
# Extracted from main.py. Reports are rendered as Markdown (Panel(text) showed
# literal "#" and "**"), and the screen waits for Enter so the output is readable.
# =============================================================================

from datetime import datetime
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.text import Text
from core.i18n import t
from core.security import REPORTS_DIR
from ui.console import console
from ui.theme import UI_PRIMARY, UI_SECONDARY, UI_FRAME, MUTED, WARN
from ui import screens


def show_reports(lang: str):
    """Saved reports (waits for Enter so you can actually see them)."""
    files = sorted(REPORTS_DIR.glob("*.md"), reverse=True) if REPORTS_DIR.exists() else []
    title = t("reports.title", lang).capitalize()
    directory = Text(str(REPORTS_DIR), style=MUTED)
    if not files:
        body = Group(Text(t("reports.empty", lang)), directory)
        screens.read_page(screens.section_title(title, lang), Panel(body, border_style=UI_FRAME),
                          t("common.press_enter", lang) + " ")
        return

    table = Table(box=None, expand=True)
    table.add_column("#", style=UI_PRIMARY, width=3)
    table.add_column("file", overflow="fold")
    table.add_column(t("reports.modified", lang), style=MUTED)
    table.add_column(t("reports.size", lang), justify="right", style=MUTED)
    for i, f in enumerate(files, 1):
        try:
            st = f.stat()
            when = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
            size = f"{st.st_size / 1024:.1f} KB"
        except OSError:
            when, size = "?", "?"
        table.add_row(str(i), Text(f.name), when, size)

    count = t("reports.count", lang, n=len(files))
    body = Group(Panel(table, title=Text(count, style=UI_SECONDARY), border_style=UI_FRAME), directory)
    pick = screens.read_page(screens.section_title(title, lang), body, t("reports.open", lang) + ": ")
    if not pick:  # the prompt offers an empty line as the way back
        return
    if pick.isdigit() and 1 <= int(pick) <= len(files):
        file = files[int(pick) - 1]
        try:
            report = Panel(Markdown(file.read_text(encoding="utf-8")),
                           title=Text(file.name), border_style=UI_FRAME)
            console.print(screens.centered(report))
        except Exception as e:
            msg = Text(f"{t('reports.open_failed', lang)}: {type(e).__name__}: {e}", style=WARN)
            console.print(screens.centered(msg))
    Prompt.ask(Text(t("common.press_enter", lang), style=UI_SECONDARY), default="")
