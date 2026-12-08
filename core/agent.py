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


MAX_TOOL_RESULT_CHARS = 6000   # cap each tool result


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


def _run_tool_calls(tool_calls: list, messages: list, ui=None) -> None:
    """Execute all tool calls in one assistant turn and append results."""
    for tc in tool_calls:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        args = _safe_args(fn.get("arguments", "{}"), ui=ui, name=name)
        if ui:
            ui.tool_call(name, args)
        result = sanitize_text(execute(name, args), MAX_TOOL_RESULT_CHARS)
        if ui:
            ui.tool_result(result)
        messages.append({
            "role": "tool",
            "tool_call_id": tc.get("id", ""),
            "content": result,
        })


def run_agent(settings: dict, mode_key: str, question: str, ui=None) -> str:
    """Run the agent. Returns the final answer (never empty)."""
    lang = settings.get("language", "en")
    system_prompt = build_prompt(mode_key, lang)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    total_tokens = 0
    budget = settings["token_budget"]

    # --- Main loop ----------------------------------------------------------
    for round_no in range(1, settings["max_tool_rounds"] + 1):
        if total_tokens > budget and ui:
            ui.warn(t("agent.budget_exceeded", lang))

        if ui:
            ui.status(f"{t('agent.thinking', lang)}… ({round_no})")

        try:
            text, tool_calls, tokens = call_model(settings, messages, system_prompt)
        except Exception as e:
            if ui:
                ui.error(str(e))
            return f"ERROR: {e}"

        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)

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
                text, _, tokens = call_model(settings, messages, system_prompt)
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
        _run_tool_calls(tool_calls, messages, ui)

        messages = _trim_history(messages, ui, lang)

    # --- Loop exhausted: force a synthesis (no more tools) ------------------
    if ui:
        ui.status(t("agent.finalizing", lang) + "…")
    messages.append({"role": "user", "content":
                     "You have finished research. Write the final answer now in the required format. "
                     "Do not call any tools. If some data is missing, say what was checked."})
    try:
        text, _, tokens = call_model(settings, messages, system_prompt)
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
                  max_chars: int = 120_000) -> list:
    """Shrink old tool results when the context grows too large.

    Keeps log: system/user/assistant(tool_calls)/tool  messages consistent —
    an assistant turn that carries ``tool_calls`` must always be followed by a
    ``tool`` reply for each call. We therefore trim content *in place* (never
    drop messages) so the OpenAI message schema stays valid.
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
        elif m.get("role") == "tool" and len(content) > 500:
            trimmed.append({**m, "content": content[:500] + "…(trimmed)"})
        else:
            trimmed.append(m)
    return trimmed
