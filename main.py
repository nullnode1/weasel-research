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
             "  browser    browser_fetch · browser_search · open_browser_session\n"
             "             session_read · session_click · session_back\n"
             "             session_tabs · close_browser_session\n"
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


# -----------------------------------------------------------------------------
# Reports
# -----------------------------------------------------------------------------
def show_reports(lang: str):
    """Saved reports (waits for Enter so you can actually see them)."""
    from rich.markdown import Markdown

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


# -----------------------------------------------------------------------------
# Settings
# -----------------------------------------------------------------------------
def _pick_model(config: dict, s: dict, lang: str) -> None:
    """Model picker that also discovers models on a local server.

    Free local models (Ollama / LM Studio / vLLM) make research effectively
    unlimited, so when the active provider is local we list what the server
    actually has instead of asking the user to type a name from memory.
    """
    from core.llm import is_local, local_server_status, suggest_local_models

    if is_local(s):
        ok, models, hint = local_server_status(s["base_url"])
        console.print()
        if ok:
            tbl = Table(show_header=True, box=None)
            tbl.add_column("#", style="bold bright_white", width=3)
            tbl.add_column("model on your machine", style="white")
            for i, m in enumerate(models, 1):
                mark = "  ← current" if m == s["model"] else ""
                tbl.add_row(str(i), m + mark)
            console.print(Panel(tbl, title=" " + t("settings.model", lang) + " (local) ",
                                border_style=BORDER))
            console.print("[grey39]number = pick · text = type a name · empty = keep[/grey39]")
        else:
            console.print(f"[yellow]{hint}[/yellow]")
            console.print("[grey39]common choices: "
                          + " · ".join(suggest_local_models()[:5]) + "[/grey39]")
            console.print("[grey39]empty line = keep current[/grey39]")
        ans = Prompt.ask(t("settings.enter_model", lang), default="").strip()
        if not ans:
            return
        if ok and ans.isdigit() and 1 <= int(ans) <= len(models):
            ans = models[int(ans) - 1]
        config["model"] = ans
        return

    config["model"] = Prompt.ask(t("settings.enter_model", lang), default=s["model"])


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
        table.add_row("9", f"{t('settings.browser_engine', lang):<22}: {config.get('browser_engine', 'chromium')}")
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
            _pick_model(config, s, lang)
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
        elif ch == "9":
            # browser_fetch engine (only affects the optional browser tool).
            cur = config.get("browser_engine", "chromium")
            engine = Prompt.ask(t("settings.enter_browser_engine", lang),
                                choices=["chromium", "firefox", "webkit"], default=cur)
            config["browser_engine"] = engine
            save_config(config)
    return config


# -----------------------------------------------------------------------------
# Research (loops: ask -> answer -> ask again; empty line returns to menu)
# -----------------------------------------------------------------------------
def start_research(config: dict):
    """Research flow that stays in this screen until the user leaves.

    One-shot research: each question runs the automatic-depth agent and saves its
    answer as a report (that is the point of this screen). For a back-and-forth
    conversation use start_chat(), which keeps context and saves only on request.
    """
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

    # The agent decides how far to go (AUTO_HINT) — a user cannot meaningfully pick
    # "normal" vs "deep" before seeing the question. The fast lane lives in the menu
    # as its own chat entry, because it changes the TOOLS (no browser), not the depth.
    mode_key = screens.research_mode(lang)
    auto = True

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
        answer = run_agent(s, mode_key, question, ui, auto=auto)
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
# Chat (automatic, multi-turn, remembers context).
# Saving is the AGENT's decision: it calls the `save_report` tool when the user
# actually asks for a report. There is deliberately NO keyword check here — the
# old `_is_report_request()` matched the substring "kaydet"/"save" anywhere in the
# message, so an instruction ending in "...'raporu kaydet' dememi beklemeden yaz"
# saved an empty report and the agent never ran. Keywords cannot read a sentence;
# the model can.
# -----------------------------------------------------------------------------
def start_chat(config: dict, mode_key: str = "chat"):
    """Enter the automatic chat loop (``mode_key`` picks prompt + tool subset).

    "Chat" and the fast lane ("simple") use the SAME loop on purpose: a quick
    answer is still a conversation, so it must keep context between messages and
    must not treat every reply as a report. Only the tools and the round limit
    differ, and ChatSession takes care of that.
    """
    lang = config.get("language", "en")
    s = get_effective_settings(config)
    prov = get_provider(s["provider_key"])
    if prov.get("needs_key", True) and not s["api_key"]:
        screens.clear()
        screens.banner(lang)
        console.print(f"[yellow]{t('research.no_key', lang)}[/yellow]")
        Prompt.ask("", default="")
        return
    _chat_loop(config, s, mode_key)


def _chat_loop(config: dict, s: dict, mode_key: str = "chat"):
    """Multi-turn chat: one persistent session, context kept across messages.

    The transcript is shown once at the top; afterwards each exchange is printed
    inline (no screen clear), so typing a new question right after an answer is
    never swallowed by an "Enter" prompt and the screen never "resets".

    Nothing is saved automatically here: the agent calls `save_report` when the
    user asks for it. Auto-saving every reply buried the conversation in files.
    """
    from core.chat import ChatSession
    from rich.panel import Panel as _Panel
    from rich.markdown import Markdown as _MD

    lang = config.get("language", "en")
    session = ChatSession(s, mode=mode_key)   # created ONCE -> context persists
    title = t("mode." + mode_key, lang)
    hint = t("chat.hint", lang)

    # Header shown once.
    screens.clear()
    screens.banner(lang)
    screens.status_bar(config, lang)
    console.print(f"[grey62]• {title} ({hint})[/grey62]\n")

    while True:
        # No clear here: keep the previous turns visible.
        try:
            msg = console.input("[bold bright_white]› [/bold bright_white]").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if msg.lower() in ("exit", "quit", "q", ":q"):
            return
        if not msg:
            continue

        # No report keyword check here: the agent decides via the save_report
        # tool (see the note above start_chat()). Every message goes to the model.
        ui = AgentUI(title, language=lang)
        console.print()
        ui.start()
        reply = session.ask(msg, ui)
        ui.stop()
        console.print()
        console.print(_Panel(_MD(reply or t("agent.empty", lang)),
                            title=" ◈ " + t("agent.result", lang) + " ",
                            border_style=BORDER))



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
            start_chat(config, mode_key="simple")         # fast lane, no browser
        elif choice == "2":
            start_research(config)                        # automatic depth
        elif choice == "3":
            start_chat(config)
        elif choice == "4":
            config = settings_menu(config)
        elif choice == "5":
            show_reports(lang)
        elif choice == "6":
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

