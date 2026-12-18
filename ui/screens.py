# =============================================================================
# ui/screens.py - Screens (banner, menus, settings, pickers)
# Monochrome, aligned, iconised layout. All text via core.i18n.t().
# =============================================================================

from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.console import Group
from rich.markup import escape
from ui.console import console
from ui.theme import (BORDER, ACCENT, OK, WARN, ERR, MUTED, DIM,
                      banner_line_color)
from core.i18n import t
from core.config import get_effective_settings, get_key, list_provider_keys, get_provider
from core.prompts import AUTO_MODE


def clear():
    """Clear the screen."""
    console.clear()


def banner(lang: str = "en"):
    """Centred header: the gradient word mark, title/version, and tagline."""
    from ui.animations import logo_text

    title = t("app.title", lang)
    tagline = t("app.tagline", lang)
    version = t("app.version", lang)

    # Use the SAME logo builder as the boot animation so the word mark lines up on
    # every screen (one shared axis for the block glyphs).
    logo = logo_text()

    line = Text(justify="center")
    line.append("◆ ", style=f"bold {ACCENT}")
    line.append(title, style=f"bold {ACCENT}")
    line.append(f"   {version}", style=DIM)
    line.append("\n")
    line.append(tagline, style=MUTED)

    head = Group(logo, line)
    console.print(Align.center(head))
    console.print()


def _compact_number(value) -> str:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return str(value)
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 10_000:
        return f"{n / 1_000:.0f}k"
    return str(n)


def status_bar(config: dict, lang: str):
    """Top status bar with fixed-width icons and colour-coded key state."""
    s = get_effective_settings(config)
    needs = get_provider(s["provider_key"]).get("needs_key", True)
    has_key = bool(get_key(config, s["provider_key"])) or not needs
    has = "✔" if has_key else "✘"
    txt = Text()
    txt.append(" ◆ " + t("status.provider", lang) + " ", style=DIM)
    provider = get_provider(s["provider_key"])
    txt.append(provider.get("name", s["provider_key"]), style=f"bold {ACCENT}")
    txt.append("   ● " + t("status.model", lang) + " ", style=DIM)
    txt.append(s["model"], style="white")
    txt.append("   ● " + t("status.key", lang) + " ", style=DIM)
    txt.append(has, style=f"bold {OK}" if has_key else f"bold {ERR}")
    # A local model costs nothing, so advertise that instead of a key state.
    try:
        from core.llm import is_local
        local = is_local(s)
    except Exception:
        local = False
    if local:
        txt.append("   ● free/local", style=f"bold {OK}")
    txt.append("   ● " + t("status.budget", lang) + " ", style=DIM)
    txt.append(_compact_number(s.get("token_budget", 0)), style="white")
    txt.append("   ● " + t("status.lang", lang) + " ", style=DIM)
    txt.append(s["language"].upper(), style="white")
    console.print(Panel(Align.left(txt), border_style=BORDER))


def _badge(key: str, active: bool = True) -> Text:
    """A slim key marker like '❯ 1' — coloured number, no heavy fill."""
    color = ACCENT if active else DIM
    t2 = Text()
    t2.append("   ", style="")
    t2.append(f"{key}", style=f"bold {color}")
    t2.append("  ", style="")
    return t2


def _row(key: str, label: str, active: bool = True) -> Text:
    """One menu row: slim coloured key + label (bright for primary actions)."""
    row = _badge(key, active)
    row.append(label, style="white" if active else MUTED)
    return row


def main_menu(lang: str, notice: str = "") -> str:
    """Main menu: grouped rows with coloured key badges + a dim hint line."""
    from rich.rule import Rule

    if notice:
        console.print(f"[bold {WARN}]! {escape(str(notice))}[/]")
    table = Table(show_header=False, box=None, expand=True, pad_edge=False)
    table.add_column("row")
    # Fast lane first (most common entry), then the deeper research option, then
    # chat. Settings/reports/help are secondary, quit last — the reading order that
    # matters most for a first-time user.
    table.add_row(_row("1", t("menu.quick", lang)))
    table.add_row(_row("2", t("menu.start", lang)))
    table.add_row(_row("3", t("menu.chat", lang)))
    table.add_row(Rule(style=DIM))
    table.add_row(_row("4", t("menu.settings", lang), active=False))
    table.add_row(_row("5", t("menu.reports", lang), active=False))
    table.add_row(_row("6", t("menu.help", lang), active=False))
    table.add_row(Rule(style=DIM))
    table.add_row(_row("0", t("menu.quit", lang), active=False))

    console.print(Panel(table, title=" ◆ " + t("menu.title", lang) + " ",
                        border_style=BORDER, padding=(0, 1)))
    hint = t("menu.hint", lang)
    if hint == "menu.hint":
        hint = "number + Enter"
    console.print(f"[{DIM}]  {hint}[/]")
    return console.input(f"[bold {ACCENT}]› [/]").strip()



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
    table.add_column("#", style=f"bold {ACCENT}", width=3)
    table.add_column("provider", style="white")
    table.add_column("model", style="grey58")
    table.add_column("key", justify="center")
    current = config.get("provider", "")
    for i, k in enumerate(keys, 1):
        p = get_provider(k)
        if not p.get("needs_key", True):
            has = Text("·", style=DIM)
        elif get_key(config, k):
            has = Text("✔", style=f"bold {OK}")
        else:
            has = Text("✘", style=f"bold {ERR}")
        mark = "▸ " if k == current else "  "
        name = Text(mark + p.get("name", k),
                    style=f"bold {ACCENT}" if k == current else "white")
        table.add_row(str(i), name, p.get("model", ""), has)
    console.print(Panel(table, title=" " + t("provider.title", lang) + " ", border_style=BORDER))
    ch = console.input(f"[bold {ACCENT}]› [/]").strip()
    if not ch:
        return config.get("provider", "deepinfra")
    try:
        idx = int(ch)
        if 1 <= idx <= len(keys):
            return keys[idx - 1]
    except Exception:
        pass
    return config.get("provider", "deepinfra")


def language_table(lang: str) -> str:
    """Pick a language. Returns the code."""
    from core.i18n import available_languages
    langs = available_languages()
    table = Table(show_header=True, box=None, expand=False)
    table.add_column("#", style=f"bold {ACCENT}", width=4)
    table.add_column("code", style="grey58", width=6)
    table.add_column("language", style="white")
    for i, (code, native, english) in enumerate(langs, 1):
        mark = "▸ " if code == lang else "  "
        table.add_row(str(i), Text(mark + code,
                                  style=f"bold {ACCENT}" if code == lang else "grey58"),
                      f"{native}  ({english})")
    console.print(Panel(table, title=" " + t("settings.language", lang) + " ", border_style=BORDER))
    console.print(f"[grey39]{len(langs)} languages · add/edit files in languages/[/grey39]")
    ch = console.input(f"[bold {ACCENT}]› [/]").strip()
    if not ch:
        return lang
    try:
        idx = int(ch)
        if 1 <= idx <= len(langs):
            return langs[idx - 1][0]
    except Exception:
        pass
    if any(ch == c for c, _, _ in langs):
        return ch
    return lang


def session_status(session, lang: str = "en"):
    """Render the current chat session summary (/status command)."""
    s = session.settings
    provider = get_provider(s.get("provider_key", "")).get("name", s.get("provider_key", "?"))
    budget = s.get("token_budget", 0) or 0
    used = getattr(session, "total_tokens", 0)
    txt = Text()
    txt.append(" ◆ " + t("chat.session", lang) + " ", style=DIM)
    txt.append(f"{getattr(session, 'mode', 'chat')}", style=f"bold {ACCENT}")
    txt.append("   ● " + t("status.provider", lang) + " ", style=DIM)
    txt.append(str(provider), style="white")
    txt.append("   ● " + t("status.model", lang) + " ", style=DIM)
    txt.append(str(s.get("model", "?")), style="white")
    txt.append("   ● " + t("chat.tokens", lang) + " ", style=DIM)
    txt.append(f"{used}/{budget}", style="white")
    txt.append("   ● " + t("chat.messages", lang) + " ", style=DIM)
    txt.append(str(len(getattr(session, "messages", []) or [])), style="white")
    console.print(Panel(Align.left(txt), border_style=BORDER))


def session_footer(session, lang: str = "en"):
    """One dim line under each reply: token use and active mode."""
    budget = session.settings.get("token_budget", 0) or 0
    used = getattr(session, "total_tokens", 0)
    mode = getattr(session, "mode", "chat")
    console.print(f"[{DIM}]  {t('chat.tokens', lang)} {used}/{budget} · {escape(str(mode))}[/]")
