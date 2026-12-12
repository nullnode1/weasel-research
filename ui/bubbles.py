# =============================================================================
# ui/bubbles.py - Chat "bubbles" for the conversation view
# -----------------------------------------------------------------------------
# The chat/research view prints one message per turn. A flat Panel for every line
# reads like a wall of boxes; instead we draw chat-style bubbles:
#   * the USER speaks in a pink bubble, right-aligned-ish and named "You";
#   * the ASSISTANT answers in a cyan bubble with the Markdown rendered;
#   * the THINKING state is the live AgentUI panel (ui/widgets.py), styled to match.
# Everything is plain rich renderables, so it is safe on any terminal and easy to
# test. Text that reaches a bubble is already sanitised/untrusted-wrapped upstream;
# here we only decorate.
# =============================================================================

from rich.panel import Panel
from rich.text import Text
from rich.markdown import Markdown

from core.i18n import t
from ui.theme import USER, BOT


def _label(name: str, color: str) -> Text:
    """A small bubble title: a dot + the speaker name in its own colour."""
    lbl = Text()
    lbl.append(" ● ", style=f"bold {color}")
    lbl.append(name, style=f"bold {color}")
    return lbl


def user_bubble(message: str, lang: str = "en") -> Panel:
    """A pink bubble for the user's message, titled 'You'."""
    name = t("chat.you", lang)
    if name == "chat.you":            # i18n fallback: key missing -> plain word
        name = "You"
    body = Text(message or "", style="white")
    return Panel(
        body,
        title=_label(name, USER),
        title_align="right",
        border_style=USER,
        padding=(0, 1),
    )


def assistant_bubble(markdown_text: str, lang: str = "en") -> Panel:
    """A cyan bubble for the assistant's answer, with Markdown rendered."""
    name = t("chat.assistant", lang)
    if name == "chat.assistant":
        name = "Assistant"
    body = Markdown(markdown_text or t("agent.empty", lang))
    return Panel(
        body,
        title=_label(name, BOT),
        title_align="left",
        border_style=BOT,
        padding=(0, 1),
    )


def note_bubble(text: str, lang: str = "en") -> Panel:
    """A slim, dim bubble for system notes/hints inside the conversation."""
    return Panel(
        Text(text or "", style="grey66"),
        border_style="grey42",
        padding=(0, 1),
    )


def gap():
    """Return a blank line renderable (spacing between bubbles)."""
    return Text("")
