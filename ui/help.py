# =============================================================================
# ui/help.py - The help screen (menu map, modes, tool categories, safety rules)
# -----------------------------------------------------------------------------
# Extracted from main.py so the entry point stays orchestration, not layout. All
# strings come from core.i18n.t(); see the tool category list below — it must name
# every tool the agent can call (tests/test_core.py checks that).
# =============================================================================

from rich.panel import Panel
from rich.prompt import Prompt
from core.i18n import t
from ui.console import console
from ui.theme import BORDER
from ui import screens


def show_help(lang: str):
    """Help screen: menu map, modes, tool categories, safety rules."""
    screens.clear()
    screens.banner(lang)

    menu = (f"  1  {t('menu.quick', lang)}     {t('help.h_quick', lang)}\n"
            f"  2  {t('menu.start', lang)}     {t('help.h_start', lang)}\n"
            f"  3  {t('menu.chat', lang)}     {t('help.h_chat', lang)}\n"
            f"  4  {t('menu.settings', lang)}       {t('help.h_settings', lang)}\n"
            f"  5  {t('menu.reports', lang)}  {t('help.h_reports', lang)}\n"
            f"  6  {t('menu.help', lang)}         {t('help.h_help', lang)}")

    tools = ("  search     web_search · smart_search · search_site · site_url\n"
             "             list_sites · wikipedia · archive_lookup\n"
             "             file_search · torrent_search\n"
             "  reading    read_page · snapshot_page · extract_links\n"
             "  people     multi_identity · account_correlate · identity_pivot\n"
             "             user_posts · username_variants · compare_profiles\n"
             "  forums     forum_profile · forum_info · forum_search · topic_hunt\n"
             "  browser    browser_fetch · browser_search\n"
             "  platform   cms_info · save_report")

    body = (
        f"[bright_white]{t('help.menu', lang)}[/bright_white]\n{menu}\n\n"
        f"[bright_white]{t('help.modes', lang)}[/bright_white]\n"
        f"  {t('mode.simple', lang)}  ← 1\n"
        f"  {t('mode.chat', lang)}  ← 3\n"
        f"  {t('mode.normal', lang)} · {t('mode.site', lang)}\n"
        f"  {t('mode.compare', lang)} · {t('mode.deep', lang)} · {t('mode.person', lang)}\n\n"
        f"[bright_white]{t('help.tools', lang)}[/bright_white]\n{tools}\n\n"
        f"[bright_white]{t('help.security', lang)}[/bright_white]\n"
        f"  {t('help.security_body', lang)}\n\n"
        f"[bright_white]{t('help.tip', lang)}[/bright_white]\n"
        f"  {t('help.tip_body', lang)}\n"
        f"  {t('help.tip_report', lang)}"
    )
    console.print(Panel(body, title=" " + t("help.title", lang) + " ", border_style=BORDER))
    Prompt.ask("", default="")
