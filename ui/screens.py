# =============================================================================
# ui/screens.py - Screens (banner, menus, settings, pickers)
# Monochrome, aligned, iconised layout. All text via core.i18n.t().
# =============================================================================

from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from ui.console import console
from ui.theme import BORDER
from core.i18n import t
from core.config import get_effective_settings, get_key, list_provider_keys, get_provider
from core.prompts import AUTO_MODE


def clear():
    """Clear the screen."""
    console.clear()


def banner(lang: str = "en"):
    """Header with the Weasel Research logo."""
    title = t("app.title", lang)
    tagline = t("app.tagline", lang)
    version = t("app.version", lang)

    logo = Text()
    logo.append("  ██╗    ██╗███████╗ █████╗ ███████╗███████╗██╗     \n", style="bold bright_white")
    logo.append("  ██║    ██║██╔════╝██╔══██╗██╔════╝██╔════╝██║     \n", style="bold bright_white")
    logo.append("  ██║ █╗ ██║█████╗  ███████║███████╗█████╗  ██║     \n", style="bold bright_white")
    logo.append("  ██║███╗██║██╔══╝  ██╔══██║╚════██║██╔══╝  ██║     \n", style="bold bright_white")
    logo.append("  ╚███╔███╔╝███████╗██║  ██║███████║███████╗███████╗\n", style="bold bright_white")
    line = Text()
    line.append("  ◆ ", style="bold bright_white")
    line.append(title, style="bold bright_white")
    line.append(f"   {version}", style="grey39")
    line.append("\n  ", style="")
    line.append(tagline, style="grey62")
    console.print(logo)
    console.print(line)
    console.print()


def status_bar(config: dict, lang: str):
    """Top status bar with fixed-width icons."""
    s = get_effective_settings(config)
    needs = get_provider(s["provider_key"]).get("needs_key", True)
    has = "✔" if (get_key(config, s["provider_key"]) or not needs) else "✘"
    txt = Text()
    txt.append(" ◆ " + t("status.provider", lang) + " ", style="grey39")
    txt.append(get_provider(s["provider_key"])["name"], style="bold bright_white")
    txt.append("   ● " + t("status.model", lang) + " ", style="grey39")
    txt.append(s["model"], style="white")
    txt.append("   ● " + t("status.key", lang) + " ", style="grey39")
    txt.append(has, style="bold bright_white" if has == "✔" else "grey39")
    # A local model costs nothing, so advertise that instead of a key state.
    try:
        from core.llm import is_local
        local = is_local(s)
    except Exception:
        local = False
    if local:
        txt.append("   ● free/local", style="grey39")
    txt.append("   ● " + t("status.lang", lang) + " ", style="grey39")
    txt.append(s["language"].upper(), style="white")
    console.print(Panel(Align.left(txt), border_style=BORDER))


def main_menu(lang: str) -> str:
    """Main menu (no icons)."""
    table = Table(show_header=False, box=None, expand=False)
    table.add_column("no", style="bold bright_white", width=3)
    table.add_column("item", style="white")
    # The fast lane comes first: it is the most common way in, and the menu is read
    # top-down. "Start research" stays second because it is the deeper option.
    table.add_row("1", t("menu.quick", lang))
    table.add_row("2", t("menu.start", lang))
    table.add_row("3", t("menu.chat", lang))
    table.add_row("4", t("menu.settings", lang))
    table.add_row("5", t("menu.reports", lang))
    table.add_row("6", t("menu.help", lang))
    table.add_row("0", t("menu.quit", lang))
    console.print(Panel(table, title=" " + t("menu.title", lang) + " ", border_style=BORDER))
    return console.input("[bold bright_white]› [/bold bright_white]").strip()



def research_mode(lang: str = "en") -> str:
    """Mode used by "Start research": no picker, one automatic mode.

    The agent now decides by itself how much work a question deserves (how many
    searches, which tools, when to stop), so asking the user to choose a research
    *depth* before typing the question was a decision with no information behind
    it — most users do not know whether their question is "deep" or "normal".
    The explicit modes still exist as prompt/tool subsets in core/prompts.py; they
    are simply not offered here any more. (The old mode_table picker was removed
    with this change; nothing calls it.)
    """
    return AUTO_MODE


def provider_table(config: dict, lang: str) -> str:
    """Pick a provider."""
    keys = list_provider_keys()
    table = Table(show_header=True, box=None, expand=False)
    table.add_column("#", style="bold bright_white", width=3)
    table.add_column("provider", style="white")
    table.add_column("model", style="grey58")
    table.add_column("key", justify="center")
    for i, k in enumerate(keys, 1):
        p = get_provider(k)
        has = "·" if not p.get("needs_key", True) else ("✔" if get_key(config, k) else "✘")
        table.add_row(str(i), p["name"], p["model"], has)
    console.print(Panel(table, title=" " + t("provider.title", lang) + " ", border_style=BORDER))
    ch = console.input("[bold bright_white]› [/bold bright_white]").strip()
    if not ch:
        return config.get("provider", "deepinfra")
    try:
        return keys[int(ch) - 1]
    except Exception:
        return config.get("provider", "deepinfra")


def language_table(lang: str) -> str:
    """Pick a language. Returns the code."""
    from core.i18n import available_languages
    langs = available_languages()
    table = Table(show_header=True, box=None, expand=False)
    table.add_column("#", style="bold bright_white", width=4)
    table.add_column("code", style="grey58", width=6)
    table.add_column("language", style="white")
    for i, (code, native, english) in enumerate(langs, 1):
        table.add_row(str(i), code, f"{native}  ({english})")
    console.print(Panel(table, title=" " + t("settings.language", lang) + " ", border_style=BORDER))
    console.print(f"[grey39]{len(langs)} languages · add/edit files in languages/[/grey39]")
    ch = console.input("[bold bright_white]› [/bold bright_white]").strip()
    if not ch:
        return lang
    try:
        return langs[int(ch) - 1][0]
    except Exception:
        if any(ch == c for c, _, _ in langs):
            return ch
        return lang
