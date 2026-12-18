# =============================================================================
# ui/settings_flow.py - The interactive Settings screen (+ local model picker)
# -----------------------------------------------------------------------------
# Extracted from main.py. Every change is saved immediately. The local-model path
# asks the running server for its models instead of making the user type a name
# from memory (see core.llm.local_server_status / suggest_local_models).
#
# Structure: the screen is data-driven. ``_menu_rows`` builds the numbered list
# (one ``_row()`` per setting, all sharing one label width), and ``_HANDLERS`` maps
# a menu key to the small ``_edit_*`` function that changes exactly one setting.
# Adding a setting is therefore: one row + one handler + one i18n key — no growing
# ``elif`` chain.
# =============================================================================

from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from core.config import get_effective_settings, get_provider, save_config, set_key
from core.i18n import t
from core.security import mask_key
from ui.console import console
from ui.theme import BORDER, ACCENT
from ui import screens


# All setting labels are padded to this width so the ':' values line up in a column.
_LABEL_W = 22

# Per-mode round limits are edited in this fixed order (fast, chat, research).
_ROUND_LIMIT_MODES = ("simple", "chat", "deep")


# -----------------------------------------------------------------------------
# Small formatting / input helpers
# -----------------------------------------------------------------------------
def _row(label: str, value) -> str:
    """One aligned ``label : value`` line (single place that pads the label)."""
    return f"{label:<{_LABEL_W}}: {value}"


def _ask_int(prompt: str, default: int) -> int:
    """Prompt for an int, silently keeping ``default`` on bad input."""
    try:
        return int(Prompt.ask(prompt, default=str(default)))
    except Exception:
        return default


def _ask_float(prompt: str, default: float) -> float:
    """Prompt for a float, silently keeping ``default`` on bad input."""
    try:
        return float(Prompt.ask(prompt, default=str(default)))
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
    config["provider"] = screens.provider_table(config, lang)
    config["model"] = get_provider(config["provider"]).get("model", "")
    config["base_url"] = ""


def _edit_key(config: dict, s: dict, lang: str) -> None:
    key = Prompt.ask(t("settings.enter_key", lang), password=True)
    set_key(config, config["provider"], key)


def _edit_base_url(config: dict, s: dict, lang: str) -> None:
    config["base_url"] = Prompt.ask(t("settings.enter_base_url", lang),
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
    config["browser_engine"] = Prompt.ask(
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
    if lang == "tr":
        console.print("[grey39]her mod icin tur limiti "
                      "(0 = varsayilan · bos/Enter = mevcut)[/grey39]")
    else:
        console.print("[grey39]round limit per mode "
                      "(0 = default · empty/Enter = keep current)[/grey39]")
    limits = dict(config.get("round_limits") or {})
    for mode in _ROUND_LIMIT_MODES:
        cur = _round_limit(s, mode)
        default = MODE_ROUND_LIMITS[mode]
        raw = Prompt.ask(f"  {mode}  ({default} / {cur})", default=str(cur)).strip()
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
        config["model"] = Prompt.ask(t("settings.enter_model", lang), default=s["model"])
        return

    ok, models, hint = local_server_status(s["base_url"])
    console.print()
    if ok:
        _show_local_models(models, s["model"], lang)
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


def _show_local_models(models: list, current: str, lang: str) -> None:
    """Print the models a local server exposes, marking the current one."""
    tbl = Table(show_header=True, box=None)
    tbl.add_column("#", style=f"bold {ACCENT}", width=3)
    tbl.add_column("model on your machine", style="white")
    for i, m in enumerate(models, 1):
        mark = "  ← current" if m == current else ""
        tbl.add_row(str(i), m + mark)
    console.print(Panel(tbl, title=" " + t("settings.model", lang) + " (local) ",
                        border_style=BORDER))


# -----------------------------------------------------------------------------
# Screen
# -----------------------------------------------------------------------------
def _menu_rows(config: dict, s: dict, lang: str) -> list:
    """The numbered settings list as ``(key, text)`` pairs (back row included)."""
    masked = mask_key(s["api_key"]) if s["api_key"] else "—"
    provider = get_provider(config["provider"])
    return [
        ("1", _row(t("settings.provider", lang),
                   provider.get("name", config["provider"]))),
        ("2", _row(t("settings.api_key", lang), masked)),
        ("3", _row(t("settings.model", lang), s["model"])),
        ("4", _row(t("settings.base_url", lang), s["base_url"])),
        ("5", _row(t("settings.language", lang), s["language"].upper())),
        ("6", _row(t("settings.temperature", lang), s["temperature"])),
        ("7", _row(t("settings.max_tokens", lang), s["max_tokens"])),
        ("8", _row(t("settings.token_budget", lang), s["token_budget"])),
        ("9", _row(t("settings.browser_engine", lang),
                   config.get("browser_engine", "chromium"))),
        ("10", _row(_round_limits_label_name(lang), _round_limits_label(s))),
        ("0", t("settings.back", lang)),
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


def _render_menu(config: dict, s: dict, lang: str) -> None:
    """Draw the settings panel."""
    table = Table(show_header=False, box=None)
    table.add_column("#", style=f"bold {ACCENT}", width=4)
    table.add_column("item")
    for key, text in _menu_rows(config, s, lang):
        table.add_row(key, text)
    console.print(Panel(table, title=" " + t("settings.title", lang) + " ",
                        border_style=BORDER))


def settings_menu(config: dict) -> dict:
    """Settings menu. Every change is saved immediately."""
    while True:
        lang = config.get("language", "en")
        screens.clear()
        screens.banner(lang)
        screens.status_bar(config, lang)
        s = get_effective_settings(config)

        _render_menu(config, s, lang)
        ch = Prompt.ask(f"[bold {ACCENT}]›[/]", default="0").strip()

        if ch == "0":
            break
        handler = _HANDLERS.get(ch)
        if handler is None:
            continue                      # unknown key: redraw
        handler(config, s, lang)
        save_config(config)
    return config
