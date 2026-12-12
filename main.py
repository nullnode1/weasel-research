# =============================================================================
# main.py - Weasel Research entry point
# All UI text comes from core.i18n.t() in the selected language.
# =============================================================================

from core.config import load_config, get_effective_settings, get_provider
from core.i18n import t
from ui.console import console
from ui.theme import BORDER, ACCENT
from ui import screens
from ui import animations
from ui.help import show_help
from ui.reports import show_reports
from ui.settings_flow import settings_menu
from ui.widgets import AgentUI
from rich.prompt import Prompt


# -----------------------------------------------------------------------------
# Help
# -----------------------------------------------------------------------------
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
        question = console.input(f"[bold {ACCENT}]› [/]").strip()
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
    from ui import bubbles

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
            msg = console.input(f"[bold {ACCENT}]› [/]").strip()
        except (EOFError, KeyboardInterrupt):
            return
        if msg.lower() in ("exit", "quit", "q", ":q"):
            return
        if not msg:
            continue

        # Echo the user's turn as a bubble so the transcript reads like a chat.
        console.print(bubbles.user_bubble(msg, lang))

        # No report keyword check here: the agent decides via the save_report
        # tool (see the note above start_chat()). Every message goes to the model.
        ui = AgentUI(title, language=lang)
        ui.start()
        reply = session.ask(msg, ui)
        ui.stop()
        console.print()
        console.print(bubbles.assistant_bubble(reply or t("agent.empty", lang), lang))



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
    # On a real TTY the boot sequence draws the animated word-mark itself, so we
    # only pre-draw the static banner when output is piped (boot is a no-op then).
    if not animations.is_interactive():
        screens.banner(lang)
    animations.boot_sequence(lang=lang)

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

