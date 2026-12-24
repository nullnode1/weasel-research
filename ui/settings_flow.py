# =============================================================================
# ui/settings_flow.py - The interactive Settings screen (+ local model picker)
# -----------------------------------------------------------------------------
# Extracted from main.py. Every change is saved immediately. The local-model path
# asks the running server for its models instead of making the user type a name
# from memory (see core.llm.local_server_status / suggest_local_models).
#
# Structure: the screen is data-driven. ``_menu_rows`` builds the numbered list
# (one row per setting), and ``_HANDLERS`` maps
# a menu key to the small ``_edit_*`` function that changes exactly one setting.
# Adding a setting is therefore: one row + one handler + one i18n key — no growing
# ``elif`` chain.
# =============================================================================

from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.text import Text
from core.config import get_effective_settings, get_provider, save_config, set_key
from core.i18n import t
from core.security import mask_key
from ui.console import console
from ui.theme import UI_PRIMARY, UI_SECONDARY, UI_FRAME, MUTED
from ui import screens


# Per-mode round limits are edited in this fixed order (fast, chat, research).
_ROUND_LIMIT_MODES = ("simple", "chat", "deep")


# -----------------------------------------------------------------------------
# Small formatting / input helpers
# -----------------------------------------------------------------------------
def _ask_setting(label: str, **kwargs) -> str:
    margin = max(0, (console.width - screens.SETTINGS_WIDTH) // 2)
    prompt = Text(" " * margin + "❯ " + label, style=UI_SECONDARY)
    return Prompt.ask(prompt, console=console, **kwargs)


def _ask_int(prompt: str, default: int) -> int:
    """Prompt for an int, silently keeping ``default`` on bad input."""
    try:
        return int(_ask_setting(prompt, default=str(default)))
    except Exception:
        return default


def _ask_float(prompt: str, default: float) -> float:
    """Prompt for a float, silently keeping ``default`` on bad input."""
    try:
        return float(_ask_setting(prompt, default=str(default)))
    except Exception:
        return default


# -----------------------------------------------------------------------------
# Labels that may be missing from a language (plain-text fallback, see AGENTS.md)
# -----------------------------------------------------------------------------
def _label_with_fallback(key: str, lang: str, tr: str, en: str) -> str:
    """Localised label if the key exists, otherwise a plain TR/EN word.

    Several Settings lines were added after the 50 language files were filled, so
    their keys can be absent. Following the UI convention, we fall back to a plain
    word (Turkish for ``tr``, English otherwise) instead of showing the raw key.
    """
    v = t(key, lang)
    if v != key:
        return v
    return tr if lang == "tr" else en


def _round_limits_label_name(lang: str) -> str:
    """Localised 'round limits' label; plain fallback when a language lacks the key."""
    return _label_with_fallback("settings.round_limits", lang,
                                "tur limitleri", "round limits")


def _round_limits_label(s: dict) -> str:
    """Compact per-mode round limits for the menu: ``5, 15, 40`` (simple, chat, deep)."""
    from core.agent import _round_limit
    return ", ".join(str(_round_limit(s, mode)) for mode in _ROUND_LIMIT_MODES)


# -----------------------------------------------------------------------------
# Individual setting editors (one setting each; keep them tiny)
# -----------------------------------------------------------------------------
def _edit_provider(config: dict, s: dict, lang: str) -> None:
    provider = screens.provider_table(config, lang)
    if provider != s["provider_key"]:
        config["provider"] = provider
        config["model"] = get_provider(provider).get("model", "")
        config["base_url"] = ""


def _edit_key(config: dict, s: dict, lang: str) -> None:
    key = _ask_setting(t("settings.enter_key", lang), password=True)
    set_key(config, config["provider"], key)


def _edit_base_url(config: dict, s: dict, lang: str) -> None:
    config["base_url"] = _ask_setting(t("settings.enter_base_url", lang),
                                      default=s["base_url"])


def _edit_language(config: dict, s: dict, lang: str) -> None:
    config["language"] = screens.language_table(lang)


def _edit_temperature(config: dict, s: dict, lang: str) -> None:
    val = _ask_float(t("settings.enter_temperature", lang), s["temperature"])
    config["temperature"] = max(0.0, min(val, 1.0))


def _edit_max_tokens(config: dict, s: dict, lang: str) -> None:
    config["max_tokens"] = max(1, _ask_int(t("settings.enter_max_tokens", lang),
                                           s["max_tokens"]))


def _edit_budget(config: dict, s: dict, lang: str) -> None:
    config["token_budget"] = max(1, _ask_int(t("settings.enter_budget", lang),
                                             s["token_budget"]))


def _edit_browser_engine(config: dict, s: dict, lang: str) -> None:
    """browser_fetch engine (only affects the optional browser tool)."""
    cur = config.get("browser_engine", "chromium")
    config["browser_engine"] = _ask_setting(
        t("settings.enter_browser_engine", lang),
        choices=["chromium", "firefox", "webkit"], default=cur)


def _edit_round_limits(config: dict, s: dict, lang: str) -> None:
    """Edit the per-mode tool-round limits (fast/chat/research).

    Stored in config["round_limits"][mode]; core.agent._round_limit reads that
    dict FIRST, so these are the values the loop actually uses — the legacy
    max_tool_rounds no longer caps them. The token budget is still the real stop.
    """
    from core.agent import MODE_ROUND_LIMITS, _round_limit
    console.print()
    hint = ("Her mod için tur limiti (0 = varsayılan · boş/Enter = mevcut)"
            if lang == "tr" else
            "Round limit per mode (0 = default · empty/Enter = keep current)")
    console.print(screens.centered(Text(hint, style=MUTED), screens.SETTINGS_WIDTH))
    limits = dict(config.get("round_limits") or {})
    for mode in _ROUND_LIMIT_MODES:
        cur = _round_limit(s, mode)
        default = MODE_ROUND_LIMITS[mode]
        raw = _ask_setting(f"{t('mode.' + mode, lang)} ({default} / {cur})",
                           default=str(cur)).strip()
        try:
            val = int(raw) if raw else cur
        except Exception:
            val = cur
        if val <= 0 or val == default:
            limits.pop(mode, None)          # 0 or equals default -> store nothing
        else:
            limits[mode] = max(1, val)
    config["round_limits"] = limits


# -----------------------------------------------------------------------------
# Model picker (the one editor that needs a sub-screen)
# -----------------------------------------------------------------------------
def _pick_model(config: dict, s: dict, lang: str) -> None:
    """Model picker that also discovers models on a local server.

    Free local models (Ollama / LM Studio / vLLM) make research effectively
    unlimited, so when the active provider is local we list what the server
    actually has instead of asking the user to type a name from memory.
    """
    from core.llm import is_local, local_server_status, suggest_local_models

    if not is_local(s):
        config["model"] = _ask_setting(t("settings.enter_model", lang), default=s["model"])
        return

    ok, models, hint = local_server_status(s["base_url"])
    console.print()
    if ok:
        ans = _pick_local_model(models, s["model"], lang)
    else:
        suggestions = " · ".join(suggest_local_models()[:5])
        message = Text(f"{hint}\n\n{t('settings.common_models', lang)}: {suggestions}")
        console.print(screens.centered(Panel(message, border_style=UI_FRAME),
                                       screens.SETTINGS_WIDTH))
        ans = _ask_setting(t("settings.enter_model", lang), default="").strip()

    if not ans:
        return
    if ok and ans.isdigit() and 1 <= int(ans) <= len(models):
        ans = models[int(ans) - 1]
    config["model"] = ans


def _pick_local_model(models: list, current: str, lang: str) -> str:
    """Show the local model list and read a number, a name or an empty line."""
    tbl = Table.grid(padding=(0, 1), expand=True)
    tbl.add_column(style=f"bold {UI_PRIMARY}", width=3, justify="right")
    tbl.add_column(overflow="fold")
    for i, m in enumerate(models, 1):
        tbl.add_row(str(i), Text(("▸ " if m == current else "  ") + m,
                                 style=UI_SECONDARY if m == current else "white"))
    title = f"{t('settings.model', lang)} · {t('status.local', lang)}"
    hint = Text(t("settings.local_model_hint", lang), style=MUTED, justify="center")
    body = Group(Panel(tbl, border_style=UI_FRAME), hint)
    return screens.read_page(screens.section_title(title, lang), body,
                             f"{t('settings.enter_model', lang)}: ", width=screens.SETTINGS_WIDTH)


# -----------------------------------------------------------------------------
# Screen
# -----------------------------------------------------------------------------
def _menu_rows(config: dict, s: dict, lang: str) -> list:
    """The numbered settings list as key, label and value."""
    masked = mask_key(s["api_key"]) if s["api_key"] else "—"
    provider = get_provider(config["provider"])
    return [
        ("1", t("settings.provider", lang), provider.get("name", config["provider"])),
        ("2", t("settings.api_key", lang), masked),
        ("3", t("settings.model", lang), s["model"]),
        ("4", t("settings.base_url", lang), s["base_url"]),
        ("5", t("settings.language", lang), s["language"].upper()),
        ("6", t("settings.temperature", lang), s["temperature"]),
        ("7", t("settings.max_tokens", lang), s["max_tokens"]),
        ("8", t("settings.token_budget", lang), s["token_budget"]),
        ("9", t("settings.browser_engine", lang), config.get("browser_engine", "chromium")),
        ("10", _round_limits_label_name(lang), _round_limits_label(s)),
    ]


# menu key -> editor. A dispatch table instead of a long if/elif chain keeps the
# list of editable settings and the code that edits them in one obvious place.
# Defined after every editor so each name is resolved top-to-bottom.
_HANDLERS = {
    "1": _edit_provider,
    "2": _edit_key,
    "3": _pick_model,
    "4": _edit_base_url,
    "5": _edit_language,
    "6": _edit_temperature,
    "7": _edit_max_tokens,
    "8": _edit_budget,
    "9": _edit_browser_engine,
    "10": _edit_round_limits,
}


def _render_menu(config: dict, s: dict, lang: str, *, animate: bool) -> str:
    """Draw the settings panel and read its shortcut."""
    table = Table.grid(padding=(0, 1), expand=True)
    table.add_column(style=f"bold {UI_PRIMARY}", width=3, justify="right")
    table.add_column(style=MUTED, ratio=2)
    table.add_column(ratio=3, overflow="fold")
    for key, label, value in _menu_rows(config, s, lang):
        table.add_row(key, Text(label), Text(str(value)))
    table.add_row()
    table.add_row("0", Text(t("settings.back", lang), style=UI_SECONDARY))
    title = screens.section_title(t("settings.title", lang).capitalize(), lang)
    panel = Panel(table, width=screens.SETTINGS_WIDTH, border_style=UI_FRAME)
    return screens.read_page(title, panel,
                             f"{t('menu.choice', lang)} (0): ", width=screens.SETTINGS_WIDTH,
                             animate=animate) or "0"


def settings_menu(config: dict) -> dict:
    """Settings menu. Every change is saved immediately."""
    animate = True
    while True:
        lang = config.get("language", "en")
        s = get_effective_settings(config)

        ch = _render_menu(config, s, lang, animate=animate)
        animate = False

        if ch == "0":
            break
        handler = _HANDLERS.get(ch)
        if handler is None:
            continue                      # unknown key: redraw
        try:
            handler(config, s, lang)
            save_config(config)
        except OSError as error:
            console.print(Text(str(error), style="yellow"))
            Prompt.ask(t("common.press_enter", lang), default="")
    return config
