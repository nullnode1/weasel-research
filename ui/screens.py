# =============================================================================
# ui/screens.py - Screens (banner, menus, settings, pickers)
# Terminal screens. UI labels come from core.i18n.t().
# =============================================================================

from rich.columns import Columns
from rich.constrain import Constrain
from rich.control import Control
from rich.padding import Padding
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.console import Group
from ui.animations import accent_line, print_transition
from ui.console import console
from ui.theme import (ACCENT, OK, WARN, ERR, MUTED, DIM,
                      UI_PRIMARY, UI_SECONDARY, UI_FRAME, UI_INK, CONTENT_WIDTH, CHAT_CARD_WIDTH)
from core.i18n import t
from core.config import get_effective_settings, get_key, list_provider_keys, get_provider
from core.prompts import AUTO_MODE


SETTINGS_WIDTH = 78


def clear():
    """Clear the screen."""
    console.clear()


def banner(lang: str = "en"):
    """Compact application header for the research screen."""
    width = min(console.width, CONTENT_WIDTH)
    heading = Text("◆ " + t("app.title", lang), style=f"bold {UI_PRIMARY}", justify="center")
    heading.append("  " + t("app.version", lang), style=MUTED)
    console.print(centered(Group(heading, accent_line(width, 1.0)), width))
    console.print()


def centered(renderable, width: int = CONTENT_WIDTH):
    """Keep a panel or block within a centred reading column."""
    return Align.center(Constrain(renderable, width), pad=False)


def read_page(heading: Text, body, prompt: str, *, width: int = CONTENT_WIDTH,
              animate: bool = False) -> str:
    """Open a full screen with a centred block and input just below it."""
    clear()
    columns, rows = console.size
    width = min(columns, width)
    heading.justify = "center"

    def header(progress: float):
        return centered(Group(heading, accent_line(width, progress)), width)

    content = centered(body, width)
    if console.is_terminal and not console.is_dumb_terminal:
        # Move the cursor rather than printing padding into the scrollback.
        page_rows = len(console.render_lines(Group(header(1.0), content), pad=False))
        top = (rows - page_rows - 1) // 2  # reserve the input row
        if top > 0:
            console.control(Control.move(y=top))

    print_transition(console, header, animate=animate)
    console.print(content)
    line = Text(f"❯ {prompt}", style=f"bold {UI_SECONDARY}")
    line.pad_left(max(0, (columns - line.cell_len) // 2))
    return console.input(line).strip()


def section_title(label: str, lang: str) -> Text:
    heading = Text("◈ " + label, style=f"bold {UI_PRIMARY}")
    heading.append("  /  " + t("app.title", lang), style=MUTED)
    return heading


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


def _status_fields(s: dict, lang: str) -> list[tuple[str, Text]]:
    from core.llm import is_local

    provider = get_provider(s["provider_key"])
    provider_name = provider.get("name", s["provider_key"])
    if s["api_key"]:
        key_state = Text("✔ " + t("provider.key_yes", lang), style=f"bold {OK}")
    elif provider.get("needs_key", True):
        key_state = Text("✘ " + t("provider.key_no", lang), style=f"bold {ERR}")
    else:
        key_state = Text(t("common.none", lang), style=MUTED)
    if is_local(s):
        key_state.append(" · " + t("status.local", lang), style=OK)

    return [
        (t("status.provider", lang), Text(provider_name, style=f"bold {ACCENT}")),
        (t("status.model", lang), Text(s["model"], style="white")),
        (t("status.key", lang), key_state),
        (t("status.budget", lang), Text(_compact_number(s["token_budget"]), style="white")),
        (t("status.lang", lang), Text(s["language"].upper(), style="white")),
    ]


def status_bar(config: dict, lang: str):
    """Compact status strip for the research screen."""
    txt = Text()
    for index, (label, value) in enumerate(_status_fields(get_effective_settings(config), lang)):
        txt.append((" ◆ " if index == 0 else "   ● ") + label + " ", style=MUTED)
        txt.append_text(value)
    console.print(centered(Panel(txt, border_style=UI_FRAME)))


def _menu_shortcut(key: str, label: str) -> Text:
    row = Text()
    row.append(f"[{key}] ", style=f"bold {UI_PRIMARY}")
    row.append(label, style=MUTED)
    return row


def main_menu(config: dict, lang: str, notice: str = "") -> str:
    """Draw the dashboard and read a numbered shortcut."""
    width, height = console.size
    wide = width >= 76
    show_descriptions = width >= 52 and height >= 22

    actions = Table.grid(padding=(0, 1), expand=True)
    actions.add_column(width=3)
    actions.add_column(ratio=1)
    entries = (
        ("1", t("menu.quick", lang), t("help.h_quick", lang)),
        ("2", t("menu.start", lang), t("help.h_start", lang)),
        ("3", t("menu.chat", lang), t("help.h_chat", lang)),
    )
    for index, (key, label, description) in enumerate(entries):
        item = Text(label, style=f"bold {ACCENT}")
        if show_descriptions:
            if index:
                actions.add_row()
            item = Group(item, Text(description, style=MUTED))
        color = UI_SECONDARY if index == 0 else UI_PRIMARY
        actions.add_row(Text(f" {key} ", style=f"bold {UI_INK} on {color}"), item)
    menu = Panel(actions, title=Text("◆ " + t("menu.title", lang), style=f"bold {UI_PRIMARY}"),
                 title_align="left", border_style=UI_PRIMARY)

    details = Table.grid(padding=(0, 2), expand=True)
    details.add_column(style=MUTED)
    details.add_column(ratio=1, overflow="fold")
    for label, value in _status_fields(get_effective_settings(config), lang):
        details.add_row(Text(label), value)
    status = Panel(details, title=Text("◇ " + t("chat.session", lang), style=UI_SECONDARY),
                   title_align="left", border_style=UI_FRAME, padding=(1 if wide else 0, 1))

    if wide:
        body = Table.grid(padding=(0, 2), expand=True)
        body.add_column(ratio=3)
        body.add_column(ratio=2)
        body.add_row(menu, status)
    else:
        body = Group(menu, status)

    shortcuts = Columns([
        _menu_shortcut("4", t("menu.settings", lang)),
        _menu_shortcut("5", t("menu.reports", lang)),
        _menu_shortcut("6", t("menu.help", lang)),
        _menu_shortcut("0", t("menu.quit", lang)),
    ], padding=(0, 3))
    heading = Text("◆ " + t("app.title", lang), style=f"bold {UI_PRIMARY}")
    heading.append("  " + t("app.version", lang), style=MUTED)
    if wide:
        heading.append("  /  " + t("app.tagline", lang), style=MUTED)
    dashboard = [Text(), body, Align.center(shortcuts, pad=False), Rule(style=UI_FRAME)]
    if notice:
        dashboard.append(Text(f"! {notice}", style=f"bold {WARN}", justify="center"))
    dashboard.append(Text(t("menu.hint", lang), style=MUTED, justify="center"))
    return read_page(heading, Group(*dashboard), f"{t('menu.choice', lang)}: ",
                     animate=not notice)


def _print_header(title: Text, width: int, margin: int, *, animate: bool):
    def frame(progress: float):
        line = accent_line(width - margin * 2, progress)
        return Padding(Group(title, line), (0, margin))

    print_transition(console, frame, animate=animate)


def chat_header(settings: dict, title: str, lang: str, *, animate: bool = True):
    width = console.width
    margin = max(0, (width - CONTENT_WIDTH) // 2)
    heading = Text("◈ " + title, style=f"bold {UI_PRIMARY}")
    heading.append("  /  " + t("app.title", lang), style=MUTED)
    _print_header(heading, width, margin, animate=animate)

    fields = []
    for label, value in _status_fields(settings, lang):
        field = Text(label + " ", style=MUTED)
        field.append_text(value)
        fields.append(field)
    console.print(Padding(Group(
        Columns(fields, padding=(0, 2)),
        Text(t("chat.hint", lang), style=MUTED),
        Text(t("chat.commands_hint", lang), style=UI_FRAME),
        Text(),
    ), (0, margin)))


def chat_prompt(lang: str) -> Text:
    margin = max(0, (console.width - CONTENT_WIDTH) // 2)
    return Text(" " * margin + f"❯ {t('chat.you', lang)}: ", style=f"bold {UI_SECONDARY}")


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
    table.add_column("#", style=f"bold {UI_PRIMARY}", width=3)
    table.add_column(t("status.provider", lang), style="white")
    table.add_column(t("status.model", lang), style=MUTED)
    table.add_column(t("status.key", lang), justify="center")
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
                    style=f"bold {UI_SECONDARY}" if k == current else "white")
        table.add_row(str(i), name, p.get("model", ""), has)
    title = t("provider.title", lang)
    ch = read_page(section_title(title, lang), Panel(table, border_style=UI_FRAME),
                   f"{t('menu.choice', lang)}: ", width=SETTINGS_WIDTH)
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
    table.add_column("#", style=f"bold {UI_PRIMARY}", width=4)
    table.add_column(t("settings.pick_language", lang), style=MUTED)
    table.add_column(t("settings.language", lang), style="white")
    for i, (code, native, english) in enumerate(langs, 1):
        mark = "▸ " if code == lang else "  "
        table.add_row(str(i), Text(mark + code,
                                  style=f"bold {UI_SECONDARY}" if code == lang else MUTED),
                      f"{native}  ({english})")
    title = t("settings.language", lang)
    ch = read_page(section_title(title, lang), Panel(table, border_style=UI_FRAME),
                   f"{t('settings.pick_language', lang)}: ", width=SETTINGS_WIDTH)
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
    console.print(centered(Panel(txt, border_style=UI_FRAME)))


def session_footer(session, lang: str = "en"):
    """One dim line under each reply: token use and active mode."""
    budget = session.settings.get("token_budget", 0) or 0
    used = getattr(session, "total_tokens", 0)
    mode_key = getattr(session, "mode", "chat")
    mode = t("mode." + mode_key, lang)
    margin = max(0, (console.width - CHAT_CARD_WIDTH) // 2)
    footer = Text(" " * margin + "╰─ ", style=UI_FRAME)
    footer.append(f"{t('chat.tokens', lang)} {used}/{budget} · {mode}", style=MUTED)
    console.print(footer)
