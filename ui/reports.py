# =============================================================================
# ui/reports.py - The saved-reports browser (list, open-by-number, render)
# -----------------------------------------------------------------------------
# Extracted from main.py. Reports are rendered as Markdown (Panel(text) showed
# literal "#" and "**"), and the screen waits for Enter so the output is readable.
# =============================================================================

from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from rich.prompt import Prompt
from core.i18n import t
from core.security import REPORTS_DIR
from ui.console import console
from ui.theme import BORDER
from ui import screens


def show_reports(lang: str):
    """Saved reports (waits for Enter so you can actually see them)."""
    screens.clear()
    screens.banner(lang)
    files = sorted(REPORTS_DIR.glob("*.md"), reverse=True) if REPORTS_DIR.exists() else []
    if not files:
        console.print(f"[grey62]{t('reports.empty', lang)}[/grey62]")
        console.print(f"[grey39]{REPORTS_DIR}[/grey39]")
    else:
        table = Table(box=None)
        table.add_column("#", style="bright_white")
        table.add_column("file")
        table.add_column(t("reports.size", lang), justify="right", style="grey58")
        for i, f in enumerate(files, 1):
            table.add_row(str(i), f.name, f"{f.stat().st_size/1024:.1f} KB")
        console.print(Panel(table, title=" " + t("reports.title", lang) + " ", border_style=BORDER))
        console.print(f"[grey39]{REPORTS_DIR}[/grey39]")
        # Open one by number
        pick = Prompt.ask(f"[grey62]{t('reports.open', lang)}[/grey62]", default="").strip()
        if pick.isdigit() and 1 <= int(pick) <= len(files):
            try:
                # Render the Markdown instead of dumping the raw source: a report is
                # full of headings, bold text and tables, and Panel(text) printed them
                # as literal "#", "**" and "|" characters.
                console.print(Panel(Markdown(files[int(pick)-1].read_text(encoding="utf-8")),
                                    title=files[int(pick)-1].name, border_style=BORDER))
            except Exception as e:
                console.print(f"[yellow]{t('reports.open_failed', lang)}: {type(e).__name__}: {e}[/yellow]")
    Prompt.ask("", default="")
