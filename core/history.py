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
#   * keep recent evidence readable and condense older tool results,
#   * retain the source URL and an excerpt within the untrusted boundary.
# =============================================================================

import json
import re

from core.i18n import t
from core.security import clean_untrusted, sanitize_tool_result

MAX_HISTORY_CHARS = 40_000   # trim once the transcript grows past this
TOOL_TRIM_CHARS = 500
_WORD = re.compile(r"[^\W_]{3,}")
_RESULT_START = re.compile(r"(?m)(?=^- [^\n]+\n[ \t]*URL: https?://)")
_URL_LINE = re.compile(r"URL:\s+(https?://\S+)$")


def _compact_result(content: str, terms: set, limit: int) -> str:
    """Keep one actual excerpt and its URL. Search hits each have their own block."""
    passages = []
    for block in _RESULT_START.split(content):
        source = ""
        lines = []
        for line in block.splitlines():
            line = line.strip()
            url = _URL_LINE.fullmatch(line)
            if url:
                source = source or url[1]
            elif line not in ("", "<untrusted>", "</untrusted>") and not line.startswith(
                "[UNTRUSTED WEB CONTENT — "
            ):
                lines.append(line)
        for line in lines:
            for passage in re.split(r"(?<=[.!?])\s+", line):
                score = len(terms.intersection(_WORD.findall(passage.lower())))
                passages.append((score, source, passage))

    if not passages:
        return sanitize_tool_result(content, limit, marker="\n...(trimmed)")
    _, source, excerpt = max(passages, key=lambda match: (match[0], bool(match[1])))
    source_line = f"URL: {source}\n" if source else ""
    header = "[Earlier tool result; trimmed]\n<untrusted>\n"
    footer = "\n</untrusted>"
    room = limit - len(header) - len(footer)
    if len(source_line) > room:
        return sanitize_tool_result(content, limit, marker="\n...(trimmed)")
    room -= len(source_line)

    # Page extractors may return an entire paragraph on one line.
    if len(excerpt) > room:
        first_match = next((m.start() for m in _WORD.finditer(excerpt.lower()) if m[0] in terms), 0)
        start = min(max(0, first_match - room // 3), len(excerpt) - room)
        excerpt = excerpt[start:start + room]
    body = clean_untrusted(source_line + excerpt, wrap=False)
    return sanitize_tool_result(header + body + footer, limit, marker="\n...(trimmed)")


def trim_history(messages: list, ui=None, lang: str = "en",
                 max_chars: int = MAX_HISTORY_CHARS,
                 keep_chars: int = TOOL_TRIM_CHARS) -> list:
    """Shrink old tool results when the context grows too large (token saving).

    Keeps the log consistent — an assistant turn that carries ``tool_calls`` must
    always be followed by a ``tool`` reply for each call. We therefore trim
    content *in place* (never drop messages) so the OpenAI message schema stays
    valid. Reserve up to half the history target for full tool results from the
    current turn. Older results keep a short source excerpt.
    """
    total = sum(len(str(m.get("content", ""))) for m in messages)
    if total < max_chars:
        return messages
    if ui:
        ui.warn(t("agent.compressing", lang))

    user_turn = next((i for i in range(len(messages) - 1, -1, -1)
                      if messages[i].get("role") == "user"), -1)
    question = str(messages[user_turn].get("content", "")) if user_turn >= 0 else ""
    terms = set(_WORD.findall(question.lower()))
    recent_room = max_chars // 2
    trimmed = list(messages)
    for i in range(len(messages) - 1, -1, -1):
        message = messages[i]
        if message.get("role") != "tool":
            continue
        content = str(message.get("content", ""))
        if i > user_turn >= 0 and len(content) <= recent_room:
            recent_room -= len(content)
        elif len(content) > keep_chars:
            trimmed[i] = {**message, "content": _compact_result(content, terms, keep_chars)}
    return trimmed


def model_history(messages: list, max_chars: int = MAX_HISTORY_CHARS) -> list:
    """Project a bounded history of past turns without changing the session transcript."""
    sizes = [len(json.dumps(message, ensure_ascii=False)) for message in messages]
    if sum(sizes) <= max_chars:
        return messages

    user_turns = [i for i, message in enumerate(messages) if message.get("role") == "user"]
    if not user_turns:
        return messages

    # Keep the system instructions and the active question intact. Discard
    # past turns only as groups, so no tool response loses its call.
    first_user, start = user_turns[0], user_turns[-1]
    prefix = messages[:first_user]
    room = max_chars - sum(sizes[:first_user]) - sum(sizes[start:])
    for earlier in reversed(user_turns[:-1]):
        turn_size = sum(sizes[earlier:start])
        if turn_size > room:
            break
        start = earlier
        room -= turn_size

    older = [message for message in messages[first_user:start]
             if message.get("role") in ("user", "assistant") and not message.get("tool_calls")]
    excerpt = "\n".join(
        f"{message['role']}: {str(message.get('content', ''))[:160]}" for message in older[-4:]
    )
    if excerpt and room >= 500:
        summary = {"role": "user", "content": "Earlier conversation excerpts (context only):\n"
                   + clean_untrusted(excerpt, min(room // 2 - 180, 700))}
        if len(json.dumps(summary, ensure_ascii=False)) <= room:
            prefix = [*prefix, summary]
    return [*prefix, *messages[start:]]
