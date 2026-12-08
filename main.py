# =============================================================================
# main.py - Weasel Research entry point
# All UI text comes from core.i18n.t() in the selected language.
# =============================================================================

from core.config import (
    load_config, save_config, set_key, get_effective_settings, get_provider,
)
from core.security import mask_key, REPORTS_DIR
from core.i18n import t
from ui.console import console
from ui.theme import BORDER
from ui import screens
from ui import animations
from ui.widgets import AgentUI
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table


# -----------------------------------------------------------------------------
# Help
# -----------------------------------------------------------------------------
def show_help(lang: str):
    """Help screen."""
    screens.clear()
    screens.banner(lang)
    tools = ("search:    web_search · search_site · list_sites · wikipedia · file_search\n"
             "reading:   read_page · snapshot_page · archive_lookup · extract_links\n"
             "people:    multi_identity · user_posts · forum_search · discourse_profile\n"
             "            username_variants · compare_profiles · topic_hunt · torrent_search")
    body = (
        f"[bright_white]{t('help.modes', lang)}[/bright_white]\n"
        f"  {t('mode.chat', lang)}\n  {t('mode.normal', lang)}\n  {t('mode.site', lang)}\n"
        f"  {t('mode.compare', lang)}\n  {t('mode.deep', lang)}\n  {t('mode.person', lang)}\n\n"
        f"[bright_white]{t('help.tools', lang)}[/bright_white]\n  {tools}\n\n"
        f"[bright_white]{t('help.security', lang)}[/bright_white]\n  {t('help.security_body', lang)}\n\n"
        f"[bright_white]{t('help.tip', lang)}[/bright_white]\n  {t('help.tip_body', lang)}\n"
    )
    console.print(Panel(body, title=" " + t("help.title", lang) + " ", border_style=BORDER))
    Prompt.ask("", default="")


# -----------------------------------------------------------------------------
# Reports
# -----------------------------------------------------------------------------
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
                console.print(Panel(files[int(pick)-1].read_text(encoding="utf-8"),
                                    title=files[int(pick)-1].name, border_style=BORDER))
            except Exception as e:
                console.print(f"[yellow]{t('reports.open_failed', lang)}: {type(e).__name__}: {e}[/yellow]")
    Prompt.ask("", default="")


# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------
def settings_menu(config: dict) -> dict:
    """Settings menu. Every change is saved immediately."""
    while True:
        lang = config.get("language", "en")
        screens.clear()
        screens.banner(lang)
        screens.status_bar(config, lang)
        s = get_effective_settings(config)
        masked = mask_key(s["api_key"]) if s["api_key"] else "—"

        table = Table(show_header=False, box=None)
        table.add_column("#", style="bold bright_white", width=3)
        table.add_column("item")
        table.add_row("1", f"{t('settings.provider', lang):<22}: {get_provider(config['provider'])['name']}")
        table.add_row("2", f"{t('settings.api_key', lang):<22}: {masked}")
        table.add_row("3", f"{t('settings.model', lang):<22}: {s['model']}")
        table.add_row("4", f"{t('settings.base_url', lang):<22}: {s['base_url']}")
        table.add_row("5", f"{t('settings.language', lang):<22}: {s['language'].upper()}")
        table.add_row("6", f"{t('settings.temperature', lang):<22}: {s['temperature']}")
        table.add_row("7", f"{t('settings.max_tokens', lang):<22}: {s['max_tokens']}")
        table.add_row("8", f"{t('settings.token_budget', lang):<22}: {s['token_budget']}")
        table.add_row("0", t("settings.back", lang))
        console.print(Panel(table, title=" " + t("settings.title", lang) + " ", border_style=BORDER))

        ch = Prompt.ask("[bold bright_white]›[/bold bright_white]", default="0").strip()

        if ch == "0":
            break
        elif ch == "1":
            config["provider"] = screens.provider_table(config, lang)
            config["model"] = get_provider(config["provider"])["model"]
            config["base_url"] = ""
            save_config(config)
        elif ch == "2":
            key = Prompt.ask(t("settings.enter_key", lang), password=True)
            config = set_key(config, config["provider"], key)
            save_config(config)
        elif ch == "3":
            config["model"] = Prompt.ask(t("settings.enter_model", lang), default=s["model"])
            save_config(config)
        elif ch == "4":
            config["base_url"] = Prompt.ask(t("settings.enter_base_url", lang), default=s["base_url"])
            save_config(config)
        elif ch == "5":
            config["language"] = screens.language_table(lang)
            save_config(config)
        elif ch == "6":
            try:
                config["temperature"] = float(Prompt.ask(t("settings.enter_temperature", lang), default=str(s["temperature"])))
            except Exception:
                pass
            save_config(config)
        elif ch == "7":
            try:
                config["max_tokens"] = int(Prompt.ask(t("settings.enter_max_tokens", lang), default=str(s["max_tokens"])))
            except Exception:
                pass
            save_config(config)
        elif ch == "8":
            try:
                config["token_budget"] = int(Prompt.ask(t("settings.enter_budget", lang), default=str(s["token_budget"])))
            except Exception:
                pass
            save_config(config)
    return config


# -----------------------------------------------------------------------------
# Research (loops: ask -> answer -> ask again; empty line returns to menu)
# -----------------------------------------------------------------------------
def start_research(config: dict):
    """Research flow that stays in this screen until the user leaves."""
    from core.agent import run_agent
    from core.prompts import mode_name
    from core.security import safe_write_report
    import time

    lang = config.get("language", "en")
    s = get_effective_settings(config)
    prov = get_provider(s["provider_key"])
    if prov.get("needs_key", True) and not s["api_key"]:
        screens.clear()
        screens.banner(lang)
        console.print(f"[yellow]{t('research.no_key', lang)}[/yellow]")
        Prompt.ask("", default="")
        return

    # Choose the mode once for this session
    screens.clear()
    screens.banner(lang)
    screens.status_bar(config, lang)
    mode_key = screens.mode_table(config, lang)

    # If the user picked "chat", go straight into the chat loop
    if mode_key == "chat":
        _chat_loop(config, s)
        return

    hint = t("common.back_hint", lang) if t("common.back_hint", lang) != "common.back_hint" else "empty line = back"
    while True:
        screens.clear()
        screens.banner(lang)
        screens.status_bar(config, lang)
        console.print(f"[grey62]{mode_name(mode_key, lang)} · {hint}[/grey62]")
        console.print(f"[grey62]{t('research.question', lang)}:[/grey62]")
        question = console.input("[bold bright_white]› [/bold bright_white]").strip()
        if not question or question.lower() in ("exit", "q", ":q"):
            return

        ui = AgentUI(mode_name(mode_key, lang), language=lang)
        console.print()
        ui.start()
        answer = run_agent(s, mode_key, question, ui)
        ui.stop()

        try:
            stamp = time.strftime("%Y%m%d_%H%M%S")
            path = safe_write_report(
                f"report_{mode_key}_{stamp}_{lang}",
                f"# Report\n\n**Question:** {question}\n\n**Mode:** {mode_key}\n\n**Language:** {lang}\n\n---\n\n{answer}",
            )
            console.print(f"\n[grey58]{t('research.saved', lang)}: {path}[/grey58]")
        except Exception as e:
            console.print(f"[yellow]{t('research.save_failed', lang)}: {e}[/yellow]")

        Prompt.ask(f"[grey39]{t('common.press_enter', lang)}[/grey39]", default="")


# -----------------------------------------------------------------------------
# Chat (automatic, multi-turn, remembers context). NOT saved as reports.
# -----------------------------------------------------------------------------
def start_chat(config: dict):
    """Enter the automatic chat loop."""
    lang = config.get("language", "en")
    s = get_effective_settings(config)
    prov = get_provider(s["provider_key"])
    if prov.get("needs_key", True) and not s["api_key"]:
        screens.clear()
        screens.banner(lang)
        console.print(f"[yellow]{t('research.no_key', lang)}[/yellow]")
        Prompt.ask("", default="")
        return
    _chat_loop(config, s)


def _chat_loop(config: dict, s: dict):
    """Multi-turn chat: one persistent session, context kept across messages."""
    from core.chat import ChatSession
    from rich.panel import Panel as _Panel
    from rich.markdown import Markdown as _MD

    lang = config.get("language", "en")
    session = ChatSession(s)          # created ONCE -> context persists
    hint = t("chat.hint", lang)

    while True:
        screens.clear()
        screens.banner(lang)
        screens.status_bar(config, lang)
        console.print(f"[grey62]• {t('mode.chat', lang)} ({hint})[/grey62]")
        msg = console.input("[bold bright_white]› [/bold bright_white]").strip()
        if msg.lower() in ("exit", "quit", "q", ":q", ""):
            return

        ui = AgentUI(t("mode.chat", lang), language=lang)
        console.print()
        ui.start()
        reply = session.ask(msg, ui)
        ui.stop()
        console.print()
        console.print(_Panel(_MD(reply or t("agent.empty", lang)),
                            title=" ◈ " + t("agent.result", lang) + " ",
                            border_style=BORDER))
        Prompt.ask("[grey39]↳ Enter[/grey39]", default="")


# -----------------------------------------------------------------------------
# Main loop
# -----------------------------------------------------------------------------
def main():
    """Run the app."""
    from core import vault
    config = load_config()

    # Restore the remembered session. Provider and language are safe to restore
    # as-is; the model is only restored when it still matches the provider we
    # are about to use (otherwise an old model from another provider would be
    # forced onto the current one and cause 404 "model not found" errors).
    last = vault.last_session()
    if last.get("provider"):
        config["provider"] = last["provider"]
    if last.get("language"):
        config["language"] = last["language"]
    if last.get("model") and last.get("provider") == config.get("provider"):
        config["model"] = last["model"]

    lang = config.get("language", "en")
    screens.clear()
    screens.banner(lang)
    animations.boot_sequence()

    while True:
        lang = config.get("language", "en")
        screens.clear()
        screens.banner(lang)
        screens.status_bar(config, lang)
        choice = screens.main_menu(lang)

        if choice == "1":
            start_research(config)
        elif choice == "2":
            start_chat(config)
        elif choice == "3":
            config = settings_menu(config)
        elif choice == "4":
            show_reports(lang)
        elif choice == "5":
            show_help(lang)
        elif choice == "0":
            vault.remember_session(provider=config.get("provider"),
                                   model=config.get("model"),
                                   language=config.get("language"))
            screens.clear()
            console.print(f"[grey62]{t('common.bye', lang)}.[/grey62]")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        console.print("\n[grey62]cancelled.[/grey62]")

