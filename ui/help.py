# =============================================================================
# ui/help.py - The help screen (menu map, modes, tool categories, safety rules)
# -----------------------------------------------------------------------------
# Extracted from main.py so the entry point stays orchestration, not layout. All
# strings come from core.i18n.t(); see the tool category list below — it must name
# every tool the agent can call (tests/test_core.py checks that).
# =============================================================================

from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from core.i18n import t
from ui.console import console
from ui.theme import UI_PRIMARY, UI_FRAME, MUTED
from ui import screens


def show_help(lang: str):
    """Help screen: menu map, modes, tools, CLI flags, chat commands, safety."""
    menu = (f"  1  {t('menu.quick', lang)}     {t('help.h_quick', lang)}\n"
            f"  2  {t('menu.start', lang)}     {t('help.h_start', lang)}\n"
            f"  3  {t('menu.chat', lang)}     {t('help.h_chat', lang)}\n"
            f"  4  {t('menu.settings', lang)}       {t('help.h_settings', lang)}\n"
            f"  5  {t('menu.reports', lang)}  {t('help.h_reports', lang)}\n"
            f"  6  {t('menu.help', lang)}         {t('help.h_help', lang)}")

    tools = ("  search     web_search · smart_search · search_site · site_url\n"
             "             list_sites · wikipedia · archive_lookup · sitemap\n"
             "             file_search · torrent_search\n"
             "  reading    read_page · snapshot_page · extract_links\n"
             "  people     multi_identity · account_correlate · identity_pivot\n"
             "             user_posts · username_variants · compare_profiles\n"
             "  forums     forum_profile · forum_info · forum_search · topic_hunt\n"
             "  browser    browser_fetch · browser_search\n"
             "  platform   cms_info · save_report")

    grid = Table.grid(padding=(0, 2))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)

    left = Text()
    left.append(t("help.menu", lang) + "\n", style=f"bold {UI_PRIMARY}")
    left.append(menu + "\n\n", style="white")
    left.append(t("help.modes", lang) + "\n", style=f"bold {UI_PRIMARY}")
    left.append(f"  {t('mode.simple', lang)}  ← 1\n", style="white")
    left.append(f"  {t('mode.mini', lang)}  ← --mini\n", style="white")
    left.append(f"  {t('mode.chat', lang)}  ← 3\n", style="white")
    left.append(f"  {t('mode.normal', lang)} · {t('mode.site', lang)}\n", style=MUTED)
    left.append(f"  {t('mode.compare', lang)} · {t('mode.deep', lang)} · "
                f"{t('mode.person', lang)}\n\n", style=MUTED)
    left.append(t("help.cli", lang) + "\n", style=f"bold {UI_PRIMARY}")
    left.append(f"  {t('help.cli_body', lang)}\n\n", style=MUTED)
    left.append(t("help.commands", lang) + "\n", style=f"bold {UI_PRIMARY}")
    left.append(f"  {t('help.commands_body', lang)}\n", style=MUTED)

    right = Text()
    right.append(t("help.tools", lang) + "\n", style=f"bold {UI_PRIMARY}")
    right.append(tools + "\n\n", style="white")
    right.append(t("help.security", lang) + "\n", style=f"bold {UI_PRIMARY}")
    right.append(f"  {t('help.security_body', lang)}\n\n", style=MUTED)
    right.append(t("help.tip", lang) + "\n", style=f"bold {UI_PRIMARY}")
    right.append(f"  {t('help.tip_body', lang)}\n", style=MUTED)
    right.append(f"  {t('help.tip_report', lang)}\n", style=MUTED)

    grid.add_row(left, right)
    body = grid if console.width >= 78 else Text.assemble(left, "\n", right)
    title = screens.section_title(t("help.title", lang).capitalize(), lang)
    screens.read_page(title, Panel(body, border_style=UI_FRAME),
                      t("common.press_enter", lang) + " ")


def chat_help(lang: str = "en"):
    """Compact command palette shown by /help inside the chat loop."""
    body = Text()
    body.append(t("chat.cmd_help_title", lang) + "\n", style=f"bold {UI_PRIMARY}")
    body.append(t("chat.cmd_help_body", lang) + "\n", style="white")
    console.print(screens.centered(Panel(body, border_style=UI_FRAME)))
