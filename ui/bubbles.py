# =============================================================================
# ui/bubbles.py - Chat "bubbles" for the conversation view
# -----------------------------------------------------------------------------
# Both speakers share the same centred column. Short messages get a brief
# border glow; long replies are printed directly into scrollback.
# =============================================================================

from datetime import datetime

from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown

from core.i18n import t
from ui.animations import print_transition
from ui.console import console
from ui.theme import (CHAT_CARD_WIDTH, DIM, MUTED,
                      UI_PRIMARY, UI_SECONDARY, UI_FRAME, _lerp_hex)


def _now() -> str:
    return datetime.now().strftime("%H:%M")


def _label(name: str, color: str, icon: str = "●") -> Text:
    """A small bubble title: an icon + the speaker name in its own colour."""
    lbl = Text()
    lbl.append(f" {icon} ", style=f"bold {color}")
    lbl.append(name, style=f"bold {color}")
    lbl.append(" ")
    return lbl


def _make_panel(body, title, align: str, color: str, subtitle: str = "",
                padding=(0, 2), width=CHAT_CARD_WIDTH) -> Panel:
    return Panel(
        body,
        title=title,
        title_align=align,
        subtitle=Text(subtitle, style=MUTED) if subtitle else "",
        subtitle_align=align,
        border_style=color,
        box=box.ROUNDED,
        padding=padding,
        width=width,
    )


def user_bubble(message: str, lang: str = "en", timestamp: str = None) -> Panel:
    """A mint bubble for the user's message."""
    name = t("chat.you", lang)
    if name == "chat.you":            # i18n fallback: key missing -> plain word
        name = "You"
    body = Text(message or "", style="white")
    return _make_panel(body, _label(name, UI_SECONDARY, "◆"), "center", UI_SECONDARY,
                       timestamp or _now())


def assistant_bubble(markdown_text: str, lang: str = "en",
                     timestamp: str = None) -> Panel:
    """A lavender bubble for the assistant's Markdown reply."""
    name = t("chat.assistant", lang)
    if name == "chat.assistant":
        name = "Assistant"
    body = Markdown(markdown_text or t("agent.empty", lang))
    return _make_panel(body, _label(name, UI_PRIMARY, "◈"), "center", UI_PRIMARY,
                       timestamp or _now())


def note_bubble(text: str, lang: str = "en") -> Panel:
    """A slim, dim bubble for system notes/hints inside the conversation."""
    return _make_panel(Text(text or "", style=MUTED), None, "left", DIM,
                       padding=(0, 1), width=None)


def _print_bubble(panel: Panel, animate: bool) -> None:
    bubble = Align.center(panel, pad=False)
    accent = panel.border_style

    if animate and console.is_terminal and not console.is_dumb_terminal:
        # Live would crop a tall reply to the terminal height while glowing.
        # Put those replies directly into scrollback instead.
        animate = len(console.render_lines(bubble, pad=False)) <= min(12, console.height - 2)

    def frame(progress: float):
        panel.border_style = _lerp_hex(UI_FRAME, accent, progress)
        return bubble

    print_transition(console, frame, animate=animate)


def print_user_bubble(message: str, lang: str = "en", animate=None,
                      timestamp: str = None) -> None:
    """Animate and print the user's bubble."""
    _print_bubble(user_bubble(message, lang, timestamp), animate is not False)


def print_assistant_bubble(markdown_text: str, lang: str = "en", animate=None,
                           timestamp: str = None) -> None:
    """Animate and print the assistant's Markdown bubble."""
    _print_bubble(assistant_bubble(markdown_text, lang, timestamp), animate is not False)


def gap():
    """Return a blank line renderable (spacing between bubbles)."""
    return Text("")
