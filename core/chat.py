# =============================================================================
# core/chat.py - Stateful chat session (fully automatic)
# -----------------------------------------------------------------------------
# Keeps conversation history across turns so the agent remembers context.
# The model decides on its own which tools (if any) to use.
# =============================================================================

import json
from core.llm import call_model
from core.prompts import build_prompt
from core.security import sanitize_text
from core.i18n import t
from tools.registry import execute


MAX_TOOL_RESULT_CHARS = 6000
MAX_HISTORY_CHARS = 90_000     # trim old tool output when the transcript grows


class ChatSession:
    """Holds messages for an ongoing conversation."""

    def __init__(self, settings: dict, ui_factory=None):
        self.settings = settings
        self.lang = settings.get("language", "en")
        self.system_prompt = build_prompt("chat", self.lang)
        self.messages = [{"role": "system", "content": self.system_prompt}]
        self.total_tokens = 0
        self.budget = settings.get("token_budget", 80000)

    def _trim(self):
        """Shorten old tool results so the transcript stays bounded.

        Never drops messages (an assistant ``tool_calls`` turn must stay paired
        with its ``tool`` replies), only caps long tool content.
        """
        total = sum(len(str(m.get("content", ""))) for m in self.messages)
        if total < MAX_HISTORY_CHARS:
            return
        for i, m in enumerate(self.messages):
            if i < 2:
                continue
            if m.get("role") == "tool" and len(str(m.get("content", ""))) > 500:
                m["content"] = str(m["content"])[:500] + "…(trimmed)"

    def ask(self, text: str, ui=None) -> str:
        """Send a user message, run the automatic tool loop, return the reply."""
        self._trim()
        self.messages.append({"role": "user", "content": text})

        for _ in range(self.settings.get("max_tool_rounds", 10)):
            if ui:
                ui.status(f"{t('agent.thinking', self.lang)}…")
            try:
                reply, tool_calls, tokens = call_model(self.settings, self.messages, self.system_prompt)
            except Exception as e:
                return f"ERROR: {e}"
            self.total_tokens += tokens
            if ui:
                ui.update_tokens(self.total_tokens, self.budget)

            if not tool_calls:
                # Guard against empty replies
                if reply and reply.strip():
                    self.messages.append({"role": "assistant", "content": reply})
                    return reply
                self.messages.append({"role": "user", "content": "Answer the user now."})
                continue

            self.messages.append({"role": "assistant", "content": reply or "", "tool_calls": tool_calls})
            for tc in tool_calls:
                fn = tc.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments", "{}")) if fn.get("arguments") else {}
                    if not isinstance(args, dict):
                        args = {}
                except Exception as e:
                    if ui:
                        ui.warn(f"invalid arguments for {name or 'tool'} ({type(e).__name__}); using empty args")
                    args = {}
                if ui:
                    ui.tool_call(name, args)
                result = sanitize_text(execute(name, args), MAX_TOOL_RESULT_CHARS)
                if ui:
                    ui.tool_result(result)
                self.messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": result})

        # Loop exhausted: force an answer
        self.messages.append({"role": "user", "content": "Give the final answer now, no tools."})
        try:
            reply, _, tokens = call_model(self.settings, self.messages, self.system_prompt)
        except Exception as e:
            return f"ERROR: {e}"
        self.total_tokens += tokens
        self.messages.append({"role": "assistant", "content": reply})
        return reply or "(no answer)"

