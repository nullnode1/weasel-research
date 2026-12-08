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


def _safe_args(raw) -> dict:
    """Parse tool-call arguments safely (dict or JSON string)."""
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw) if raw else {}
    except Exception:
        return {}


def _run_tool_calls(tool_calls: list, messages: list, ui=None) -> None:
    """Execute all tool calls in one assistant turn and append results."""
    for tc in tool_calls:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        args = _safe_args(fn.get("arguments", "{}"))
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
            except Exception:
                pass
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


def _trim_history(messages: list, ui=None, lang: str = "en") -> list:
    """Trim old tool results when the context grows too large."""
    total = sum(len(str(m.get("content", ""))) for m in messages)
    if total < 120_000:
        return messages
    if ui:
        ui.warn(t("agent.compressing", lang))
    trimmed = []
    for i, m in enumerate(messages):
        if m.get("role") in ("system", "user") and i < 2:
            trimmed.append(m)
        elif m.get("role") == "tool" and len(str(m.get("content", ""))) > 500:
            trimmed.append({**m, "content": str(m["content"])[:500] + "…(trimmed)"})
        else:
            trimmed.append(m)
    return trimmed
