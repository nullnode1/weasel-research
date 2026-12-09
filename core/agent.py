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

# Per-mode tool-round ceilings. Light modes stop early so a simple question does
# not turn into a 4-5 minute, multi-site crawl. Deep/person modes need room.
MODE_ROUND_LIMITS = {
    "simple": 3,      # fast lane: 1-3 tool calls, then answer
    # Chat is a conversation, not a one-shot run: a user may chain many follow-ups
    # (open a page, read it, click, go back, check another site). 6 rounds cut that
    # short mid-task, so the ceiling is high and the token budget — not the round
    # counter — is what actually stops a long session.
    "chat": 20,
    "normal": 4,
    "site": 6,
    "compare": 6,
    "deep": 12,
    "person": 10,
}


def _round_limit(settings: dict, mode_key: str) -> int:
    """Effective tool-round limit for this run.

    The user-configured ``max_tool_rounds`` is treated as a *ceiling*; light
    modes (normal/chat) get their own smaller default so trivial questions
    finish quickly. A user who raises the ceiling still wins (min of both).
    """
    configured = int(settings.get("max_tool_rounds", 10) or 10)
    mode_cap = MODE_ROUND_LIMITS.get(mode_key, configured)
    return max(1, min(configured, mode_cap))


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

    total_tokens = 0
    budget = settings["token_budget"]
    round_limit = _round_limit(settings, mode_key)

    # --- Main loop ----------------------------------------------------------
    for round_no in range(1, round_limit + 1):
        # HARD budget guard. Checked BEFORE every round: once the budget is spent
        # we stop calling tools and synthesize immediately, so a 7-round browsing
        # session cannot quietly burn 3x the configured budget. The old check was
        # `total_tokens > budget` and it still let 262k tokens through on an 80k
        # budget, because each round's own cost was added afterwards.
        if total_tokens >= budget:
            if ui:
                ui.warn(t("agent.budget_exceeded", lang) +
                        f" ({total_tokens}/{budget}) — stopping research, writing the answer now.")
            break

        # On the last allowed round, tell the model to stop researching and
        # synthesize, so a light "normal" question cannot drag on indefinitely.
        if round_no == round_limit:
            messages.append({"role": "user", "content":
                             "This is your FINAL round. Do not call any more tools. "
                             "Write the final answer now using the evidence already gathered."})

        # Near the budget: warn the model as well, so it prefers to answer.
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
            return f"ERROR: {e}"

        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)
            # Tell the user the moment the budget is crossed, not on the next round.
            if total_tokens >= budget and round_no < round_limit:
                ui.warn(t("agent.budget_exceeded", lang) +
                        f" ({total_tokens}/{budget}) — no further tool rounds.")

        # No tool calls => this is the answer. But guard against empty text.
        if not tool_calls:
            if (text and text.strip()) or total_tokens > budget:
                if ui:
                    ui.done(text)
                return text
            # Empty answer with no tools: ask the model to synthesize now.
            messages.append({"role": "user", "content":
                             "Now write the final answer using what you have. Do not call tools."})
            try:
                text, _, tokens = call_model(settings, messages, system_prompt, mode_key)
                total_tokens += tokens
            except Exception as e:
                # Report the reason instead of hiding it.
                if ui:
                    ui.error(f"synthesis failed: {e}")
                text = text or ""
            if ui:
                ui.update_tokens(total_tokens, budget)
                ui.done(text)
            return text or "(no answer / cevap yok)"

        # Has tool calls: record assistant turn, run tools.
        messages.append({"role": "assistant", "content": text or "", "tool_calls": tool_calls})
        _run_tool_calls(tool_calls, messages, ui, cap=_result_cap(settings))

        messages = _trim_history(messages, ui, lang)

    # --- Loop exhausted: force a synthesis (no more tools) ------------------
    if ui:
        ui.status(t("agent.finalizing", lang) + "…")
    messages.append({"role": "user", "content":
                     "You have finished research. Write the final answer now in the required format. "
                     "Do not call any tools. If some data is missing, say what was checked."})
    try:
        text, _, tokens = call_model(settings, messages, system_prompt, mode_key)
        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)
            ui.done(text)
        return text or "(no answer / cevap yok)"
    except Exception as e:
        if ui:
            ui.error(str(e))
        return f"ERROR: {e}"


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
