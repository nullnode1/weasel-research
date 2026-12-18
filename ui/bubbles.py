# =============================================================================
# ui/bubbles.py - Chat "bubbles" for the conversation view
# -----------------------------------------------------------------------------
# The chat/research view prints one message per turn. A flat Panel for every line
# reads like a wall of boxes; instead we draw chat-style rounded bubbles:
#   * the USER speaks in a pink bubble, right-aligned title + timestamp;
#   * the ASSISTANT answers in a cyan bubble with the Markdown rendered;
#   * a short TTY-only border glow animates each bubble in (piped/scripted runs
#     print instantly, so tests and logs stay deterministic);
#   * the THINKING state is the live AgentUI panel (ui/widgets.py), styled to match.
# Everything is plain rich renderables. Text that reaches a bubble is already
# sanitised/untrusted-wrapped upstream; here we only decorate.
# =============================================================================

from datetime import datetime
import time

from rich import box
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown

from core.i18n import t
from ui.console import console
from ui.animations import is_interactive
from ui.theme import USER, BOT, DIM, _lerp_hex


_GLOW_START = "#2e2e2e"     # dim grey that brightens into the bubble shade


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
                padding=(0, 2)) -> Panel:
    return Panel(
        body,
        title=title,
        title_align=align,
        subtitle=Text(subtitle, style=DIM) if subtitle else "",
        subtitle_align="right" if align == "right" else "left",
        border_style=color,
        box=box.ROUNDED,
        padding=padding,
    )


def user_bubble(message: str, lang: str = "en", timestamp: str = None) -> Panel:
    """A pink rounded bubble for the user's message, titled 'You'."""
    name = t("chat.you", lang)
    if name == "chat.you":            # i18n fallback: key missing -> plain word
        name = "You"
    body = Text(message or "", style="white")
    return _make_panel(body, _label(name, USER, "◆"), "right", USER,
                       timestamp or _now())


def assistant_bubble(markdown_text: str, lang: str = "en",
                     timestamp: str = None) -> Panel:
    """A cyan rounded bubble for the assistant's answer, with Markdown rendered."""
    name = t("chat.assistant", lang)
    if name == "chat.assistant":
        name = "Assistant"
    body = Markdown(markdown_text or t("agent.empty", lang))
    return _make_panel(body, _label(name, BOT, "◈"), "left", BOT,
                       timestamp or _now())


def note_bubble(text: str, lang: str = "en") -> Panel:
    """A slim, dim bubble for system notes/hints inside the conversation."""
    return _make_panel(Text(text or "", style="grey66"), None, "left",
                       "grey42", "", padding=(0, 1))


def _print_with_glow(build, color: str, animate=None) -> None:
    """Print a bubble, glowing its border in on a real TTY (instant otherwise)."""
    if animate is None:
        animate = is_interactive()
    if not animate:
        console.print(build(color))
        return
    frames = 8
    with Live(build(_GLOW_START), console=console, transient=True,
              refresh_per_second=60) as live:
        for i in range(1, frames + 1):
            t = i / frames
            # Ease-out: fast initial glow, soft settle into the final border.
            eased = 1 - (1 - t) ** 2
            live.update(build(_lerp_hex(_GLOW_START, color, eased)))
            time.sleep(0.014)
    console.print(build(color))


def print_user_bubble(message: str, lang: str = "en", animate=None,
                      timestamp: str = None) -> None:
    """Animate and print the user's bubble."""
    name = t("chat.you", lang)
    if name == "chat.you":
        name = "You"
    body = Text(message or "", style="white")
    title = _label(name, USER, "◆")
    ts = timestamp or _now()
    _print_with_glow(
        lambda c: _make_panel(body, title, "right", c, ts), USER, animate)


def print_assistant_bubble(markdown_text: str, lang: str = "en", animate=None,
                           timestamp: str = None) -> None:
    """Animate and print the assistant's Markdown bubble."""
    name = t("chat.assistant", lang)
    if name == "chat.assistant":
        name = "Assistant"
    body = Markdown(markdown_text or t("agent.empty", lang))
    title = _label(name, BOT, "◈")
    ts = timestamp or _now()
    _print_with_glow(
        lambda c: _make_panel(body, title, "left", c, ts), BOT, animate)


def gap():
    """Return a blank line renderable (spacing between bubbles)."""
    return Text("")
