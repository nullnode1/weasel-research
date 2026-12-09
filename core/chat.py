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


MAX_TOOL_RESULT_CHARS = 3000      # cap each tool result (token saving)
MAX_HISTORY_CHARS = 40_000        # trim old tool output when the transcript grows
TOOL_TRIM_CHARS = 300             # cap per-tool content during trimming


class ChatSession:
    """Holds messages for an ongoing conversation.

    ``mode`` selects the prompt and the tool subset, so the same class serves both
    the full "chat" mode and the fast "simple" lane. Without it the fast lane would
    silently get every tool (including the browser), which is what the mode exists
    to avoid.
    """

    def __init__(self, settings: dict, ui_factory=None, mode: str = "chat"):
        self.settings = settings
        self.mode = mode
        self.lang = settings.get("language", "en")
        self.system_prompt = build_prompt(mode, self.lang)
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
            if m.get("role") == "tool" and len(str(m.get("content", ""))) > TOOL_TRIM_CHARS:
                m["content"] = str(m["content"])[:TOOL_TRIM_CHARS] + "…(trimmed)"

    def transcript(self) -> str:
        """Plain-text conversation history (user + assistant turns only).

        Tool traffic is skipped so the transcript is compact and readable — used
        when the user asks to save a report of the conversation so far.
        """
        lines = []
        for m in self.messages:
            role = m.get("role")
            if role == "user":
                lines.append(f"User: {m.get('content', '').strip()}")
            elif role == "assistant" and not m.get("tool_calls"):
                content = str(m.get("content", "")).strip()
                if content:
                    lines.append(f"Assistant: {content}")
        return "\n\n".join(lines)


    def ask(self, text: str, ui=None) -> str:
        """Send a user message, run the automatic tool loop, return the reply."""
        self._trim()
        self.messages.append({"role": "user", "content": text})

        # Light modes stop early so casual questions do not over-research. The mode
        # name also decides the round ceiling (simple=3, chat=6).
        from core.agent import _round_limit
        round_limit = _round_limit(self.settings, self.mode)

        for round_no in range(1, round_limit + 1):
            # Budget guard FIRST (same rule as core/agent.py): the round counter is
            # only a ceiling. With chat at 20 rounds, the token budget is what keeps
            # a long session from quietly burning 3-4x the configured amount.
            if self.total_tokens >= self.budget:
                if ui:
                    ui.warn(t("agent.budget_exceeded", self.lang) +
                            f" ({self.total_tokens}/{self.budget}) — answering now.")
                break

            if round_no == round_limit:
                self.messages.append({"role": "user", "content":
                                      "This is your FINAL round. Do not call any more tools. "
                                      "Reply now using what you already have."})
            elif self.total_tokens > self.budget * 0.8:
                # Near the budget: tell the model to wrap up instead of starting a
                # long crawl it will not be allowed to finish.
                self.messages.append({"role": "user", "content":
                                      "TOKEN BUDGET ALMOST SPENT. Do not start new browsing; "
                                      "answer with what you already have."})
            if ui:
                ui.status(f"{t('agent.thinking', self.lang)}… ({round_no}/{round_limit})")
            try:
                reply, tool_calls, tokens = call_model(self.settings, self.messages,
                                                       self.system_prompt, self.mode)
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
            reply, _, tokens = call_model(self.settings, self.messages,
                                          self.system_prompt, self.mode)
        except Exception as e:
            return f"ERROR: {e}"
        self.total_tokens += tokens
        self.messages.append({"role": "assistant", "content": reply})
        return reply or "(no answer)"

