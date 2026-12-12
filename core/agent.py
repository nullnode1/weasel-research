# =============================================================================
# core/agent.py - Research agent loop
# -----------------------------------------------------------------------------
# Loop: give question -> model may call tools -> run them -> model answers.
# Robust: never returns empty; if the model yields an empty final message we
# force a synthesis from the data already gathered. Token-friendly.
# =============================================================================

import json
from core.llm import call_model
from core.prompts import build_prompt
from core.security import sanitize_text
from core.i18n import t
from tools.registry import execute


MAX_TOOL_RESULT_CHARS = 3000   # cap each tool result (token saving)


def _result_cap(settings: dict) -> int:
    """Per-tool-result cap that accounts for local vs hosted models.

    A hosted call pays for every token, so the cap stays tight. On a LOCAL model
    the cost is zero and the machine has the context, but a small window still
    matters, so we allow a bit more (4000) without going wild.
    """
    try:
        from core.llm import is_local
        return 4000 if is_local(settings) else MAX_TOOL_RESULT_CHARS
    except Exception:
        return MAX_TOOL_RESULT_CHARS

# Per-mode tool-round ceilings (DEFAULTS, all editable in Settings). Light modes
# stop early so a simple question does not crawl; research modes get a HIGH ceiling
# and the TOKEN BUDGET is the real, cost-aware stop (checked every round, with an
# 80% nudge). The user can override any of these via settings["round_limits"].
MODE_ROUND_LIMITS = {
    "simple": 5,      # fast lane: a few tool calls, then answer
    "chat": 15,       # a conversation can chain many follow-ups
    "normal": 8,
    "site": 15,
    "compare": 12,
    "deep": 40,
    "person": 30,
}


def _round_limit(settings: dict, mode_key: str) -> int:
    """Effective tool-round limit for this run.

    Precedence: a per-mode value in ``settings["round_limits"]`` (the user's own
    Settings entries) > the mode default in ``MODE_ROUND_LIMITS`` > the legacy
    ``max_tool_rounds``. The old ``min(max_tool_rounds, mode_cap)`` meant a stale
    saved ``max_tool_rounds`` (e.g. 10) silently capped deep research at 10 no
    matter what the mode wanted — that bug is why this precedence exists.
    """
    mode = MODE_ROUND_LIMITS.get(mode_key)
    user = (settings.get("round_limits") or {})
    try:
        if mode_key in user and user[mode_key]:
            return max(1, int(user[mode_key]))
    except (TypeError, ValueError):
        pass
    if mode is not None:
        return max(1, mode)
    try:
        return max(1, int(settings.get("max_tool_rounds", 30) or 30))
    except (TypeError, ValueError):
        return 30


def _safe_args(raw, ui=None, name: str = "") -> dict:
    """Parse tool-call arguments safely (dict or JSON string).

    On a parse failure, return {} but surface the reason to the UI so a broken
    tool call is visible instead of silently running with empty arguments.
    """
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception as e:
        if ui:
            ui.warn(f"invalid arguments for {name or 'tool'} ({type(e).__name__}); using empty args")
        return {}


def _run_tool_calls(tool_calls: list, messages: list, ui=None, cap: int = None) -> None:
    """Execute all tool calls in one assistant turn and append results."""
    cap = cap or MAX_TOOL_RESULT_CHARS
    for tc in tool_calls:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        args = _safe_args(fn.get("arguments", "{}"), ui=ui, name=name)
        if ui:
            ui.tool_call(name, args)
        result = sanitize_text(execute(name, args), cap)
        if ui:
            ui.tool_result(result)
        messages.append({
            "role": "tool",
            "tool_call_id": tc.get("id", ""),
            "content": result,
        })


def run_agent(settings: dict, mode_key: str, question: str, ui=None,
              auto: bool = False) -> str:
    """Run the agent. Returns the final answer (never empty).

    ``auto=True`` means the caller offered the user no mode choice, so the prompt
    gets the autopilot block telling the model that choosing the research depth is
    its own job. All other behaviour (budget, rounds, trimming) is unchanged.
    """
    lang = settings.get("language", "en")
    system_prompt = build_prompt(mode_key, lang, auto=auto)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    return run_tool_loop(
        settings, messages, system_prompt, mode_key,
        round_limit=_round_limit(settings, mode_key),
        ui=ui,
        cap=_result_cap(settings),
        show_done=True,
        exhausted_prompt=("You have finished research. Write the final answer now in the "
                          "required format. Do not call any tools. If some data is missing, "
                          "say what was checked."),
        no_answer="(no answer / cevap yok)",
    )


def run_tool_loop(settings: dict, messages: list, system_prompt: str, mode_key: str,
                  *, round_limit: int, ui=None, cap: int = MAX_TOOL_RESULT_CHARS,
                  show_done: bool = True, exhausted_prompt: str = "",
                  no_answer: str = "(no answer)", start_tokens: int = 0,
                  tokens_out: dict = None, append_answer: bool = False) -> str:
    """The ONE tool-calling loop shared by one-shot research and chat.

    ``run_agent`` (archive a single question) and ``ChatSession.ask`` (keep an
    ongoing conversation) used to carry near-identical copies of this loop — budget
    guard, final-round nudge, near-budget warning, tool execution, history trim.
    Two copies meant a fix had to be made twice (and could drift: the chat copy
    once diverged on the round limit). This is the single core: budget/round
    policy and tool dispatch live here, and the two callers only differ in trivia
    (round ceiling, tool-result cap, whether to print the answer, the closing
    prompt text).

    ``messages`` is mutated IN PLACE (turns are appended) so a persistent chat
    keeps its history. ``start_tokens`` seeds the running token count from a prior
    turn (a chat session accumulates across messages); when ``tokens_out`` is given
    the final count is written into it so the caller can keep the total. The return
    value is the final answer text (never empty).
    """
    lang = settings.get("language", "en")
    total_tokens = int(start_tokens or 0)
    budget = settings["token_budget"]
    # The per-call cap can be a callable in the future; keep ints simple here.
    cap = int(cap or MAX_TOOL_RESULT_CHARS)

    def _finish(answer: str) -> str:
        if tokens_out is not None:
            tokens_out["total"] = total_tokens
        return answer

    for round_no in range(1, round_limit + 1):
        # HARD budget guard, checked BEFORE every round: once the budget is spent
        # we stop calling tools and synthesize immediately. A 7-round browsing
        # session must not quietly burn 3x the configured budget.
        if total_tokens >= budget:
            if ui:
                ui.warn(t("agent.budget_exceeded", lang) +
                        f" ({total_tokens}/{budget}) — stopping research, writing the answer now.")
            break

        # On the last allowed round, tell the model to stop and synthesize.
        if round_no == round_limit:
            messages.append({"role": "user", "content":
                             "This is your FINAL round. Do not call any more tools. "
                             "Write the final answer now using the evidence already gathered."})
        # Near the budget: warn the model too, so it prefers to answer.
        elif total_tokens > budget * 0.8:
            messages.append({"role": "user", "content":
                             "TOKEN BUDGET ALMOST SPENT. Do not start new browsing; "
                             "answer with what you already have."})

        if ui:
            ui.status(f"{t('agent.thinking', lang)}… ({round_no}/{round_limit})")

        try:
            text, tool_calls, tokens = call_model(settings, messages, system_prompt, mode_key)
        except Exception as e:
            if ui:
                ui.error(str(e))
            return _finish(f"ERROR: {e}")

        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)
            if total_tokens >= budget and round_no < round_limit:
                ui.warn(t("agent.budget_exceeded", lang) +
                        f" ({total_tokens}/{budget}) — no further tool rounds.")

        # No tool calls => this is the answer, but guard against empty text.
        if not tool_calls:
            if (text and text.strip()) or total_tokens > budget:
                if append_answer:
                    messages.append({"role": "assistant", "content": text})
                if ui and show_done:
                    ui.done(text)
                return _finish(text)
            # Empty answer with no tools: ask the model to synthesize now.
            messages.append({"role": "user", "content":
                             "Now write the final answer using what you have. Do not call tools."})
            try:
                text, _, tokens = call_model(settings, messages, system_prompt, mode_key)
                total_tokens += tokens
            except Exception as e:
                if ui:
                    ui.error(f"synthesis failed: {e}")
                text = text or ""
            if append_answer:
                messages.append({"role": "assistant", "content": text})
            if ui:
                ui.update_tokens(total_tokens, budget)
                if show_done:
                    ui.done(text)
            return _finish(text or no_answer)

        # Has tool calls: record the assistant turn, run the tools, then trim.
        messages.append({"role": "assistant", "content": text or "", "tool_calls": tool_calls})
        _run_tool_calls(tool_calls, messages, ui, cap=cap)
        # Trim IN PLACE: assigning a new list would leave a persistent caller's
        # reference (ChatSession.self.messages) pointing at the old, untrimmed one.
        messages[:] = _trim_history(messages, ui, lang)

    # Loop exhausted (rounds or budget): force a final synthesis, no tools.
    if ui:
        ui.status(t("agent.finalizing", lang) + "…")
    messages.append({"role": "user", "content": exhausted_prompt or
                     "You have finished. Write the final answer now. Do not call any tools."})
    try:
        text, _, tokens = call_model(settings, messages, system_prompt, mode_key)
        total_tokens += tokens
        if append_answer:
            messages.append({"role": "assistant", "content": text})
        if ui:
            ui.update_tokens(total_tokens, budget)
            if show_done:
                ui.done(text)
        return _finish(text or no_answer)
    except Exception as e:
        if ui:
            ui.error(str(e))
        return _finish(f"ERROR: {e}")


def _trim_history(messages: list, ui=None, lang: str = "en",
                  max_chars: int = 40_000, keep_chars: int = 300) -> list:
    """Shrink old tool results when the context grows too large (token saving).

    Keeps the log consistent — an assistant turn that carries ``tool_calls`` must
    always be followed by a ``tool`` reply for each call. We therefore trim
    content *in place* (never drop messages) so the OpenAI message schema stays
    valid. Tool results (which dominate token use, e.g. browser pages) are capped
    to ``keep_chars``.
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
            trimmed.append({**m, "content": content[:keep_chars] + "…(trimmed)"})
        else:
            trimmed.append(m)
    return trimmed
