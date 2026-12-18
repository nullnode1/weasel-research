# =============================================================================
# core/history.py - Shared conversation-history trimming
# -----------------------------------------------------------------------------
# Both the one-shot agent loop (core/agent.py) and the persistent chat session
# (core/chat.py) keep a growing message list. Trimming used to live in two
# places (agent._trim_history and ChatSession._trim) with slightly different
# constants; a fix had to be made twice. This module is the single place:
#
#   * never drop messages (an assistant tool_calls turn must stay paired with
#     every tool reply, or the provider rejects the history),
#   * only shorten long tool results,
#   * keep any <untrusted> block closed when a result is cut.
# =============================================================================

from core.i18n import t
from core.security import sanitize_tool_result

MAX_HISTORY_CHARS = 40_000   # trim once the transcript grows past this
TOOL_TRIM_CHARS = 300        # cap per-tool content during trimming


def trim_history(messages: list, ui=None, lang: str = "en",
                 max_chars: int = MAX_HISTORY_CHARS,
                 keep_chars: int = TOOL_TRIM_CHARS) -> list:
    """Shrink old tool results when the context grows too large (token saving).

    Keeps the log consistent — an assistant turn that carries ``tool_calls`` must
    always be followed by a ``tool`` reply for each call. We therefore trim
    content *in place* (never drop messages) so the OpenAI message schema stays
    valid. Tool results (which dominate token use, e.g. browser pages) are capped
    to ``keep_chars`` with the untrusted block kept closed.
    """
    total = sum(len(str(m.get("content", ""))) for m in messages)
    if total < max_chars:
        return messages
    if ui:
        ui.warn(t("agent.compressing", lang))

    # Keep the system + first user message intact, then shorten every long tool
    # result. The assistant(tool_calls) <-> tool pairing is preserved because we
    # never remove messages, only cap their content length.
    trimmed = []
    for i, m in enumerate(messages):
        content = str(m.get("content", ""))
        if i < 2 and m.get("role") in ("system", "user"):
            trimmed.append(m)
        elif m.get("role") == "tool" and len(content) > keep_chars:
            trimmed.append({**m, "content": sanitize_tool_result(
                content, keep_chars, marker="\n...(trimmed)")})
        else:
            trimmed.append(m)
    return trimmed
