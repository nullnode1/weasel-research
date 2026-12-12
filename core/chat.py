# =============================================================================
# core/chat.py - Stateful chat session (fully automatic)
# -----------------------------------------------------------------------------
# Keeps conversation history across turns so the agent remembers context.
# The model decides on its own which tools (if any) to use.
# =============================================================================

from core.prompts import build_prompt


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
        """Send a user message, run the automatic tool loop, return the reply.

        The tool loop itself lives in ``core.agent.run_tool_loop`` (shared with
        one-shot research). Here we only keep the multi-turn concerns: append the
        user turn, seed the running token count from the session total, and write
        the updated total back so the budget covers the WHOLE conversation.
        """
        from core.agent import _round_limit, run_tool_loop

        self._trim()
        self.messages.append({"role": "user", "content": text})

        tokens_out = {}
        reply = run_tool_loop(
            self.settings, self.messages, self.system_prompt, self.mode,
            round_limit=_round_limit(self.settings, self.mode),
            ui=ui,
            cap=MAX_TOOL_RESULT_CHARS,
            show_done=False,          # main.py renders the reply in its own panel
            exhausted_prompt="Give the final answer now, no tools.",
            no_answer="(no answer)",
            start_tokens=self.total_tokens,
            tokens_out=tokens_out,
            append_answer=True,       # keep the assistant turn in the transcript
        )
        self.total_tokens = tokens_out.get("total", self.total_tokens)
        return reply

