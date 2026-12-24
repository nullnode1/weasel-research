# =============================================================================
# core/agent.py - Research agent loop
# -----------------------------------------------------------------------------
# Loop: give question -> model may call tools -> run them -> model answers.
# Robust: never returns empty; if the model yields an empty final message we
# force a synthesis from the data already gathered. Token-friendly.
# =============================================================================

import json

from core.date_load import load_date
from core.llm import call_model
from core.prompts import build_prompt
from core.security import sanitize_tool_result
from core.i18n import t
from core.history import model_history, trim_history as _trim_history
from tools.registry import execute, tool_available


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
    "mini": 4,        # compact mode for small local models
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


def _search_key(name: str, args: dict):
    if name not in ("web_search", "search_site"):
        return None
    query = " ".join(str(args.get("query") or args.get("sorgu") or "").lower().split())
    if not query:
        return None
    scope = (args.get("engine") or "auto") if name == "web_search" else (
        args.get("site") or args.get("alan_adi") or ""
    )
    return name, str(scope).strip().lower(), query


def _run_tool_calls(tool_calls: list, messages: list, mode_key: str, *,
                    ui=None, cap: int, searches: set = None) -> None:
    """Dispatch allowed calls and keep a response paired with every requested call."""
    for tc in tool_calls:
        fn = tc.get("function", {})
        name = fn.get("name", "")
        args = _safe_args(fn.get("arguments", "{}"), ui=ui, name=name)
        search = _search_key(name, args) if searches is not None else None
        if not tool_available(name, mode_key):
            result = f"Tool unavailable in this mode: {name}. Use the tools offered in this request."
        elif search is not None and search in searches:
            result = "This search already ran for this question. Use its earlier results or change the query or source."
        else:
            if search is not None:
                searches.add(search)
            if ui:
                ui.tool_call(name, args)
            result = sanitize_tool_result(execute(name, args), cap)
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
    cap = int(cap or MAX_TOOL_RESULT_CHARS)
    searches = set() if mode_key == "simple" else None

    # Refresh the date per question, including chats left open overnight.
    system_prompt = f"{system_prompt}\n\nCurrent local date: {load_date()}."
    if messages and messages[0].get("role") == "system":
        messages[0] = {**messages[0], "content": system_prompt}

    def _finish(answer: str) -> str:
        if tokens_out is not None:
            tokens_out["total"] = total_tokens
        return answer

    def _answer(text: str) -> str:
        answer = text if text and text.strip() else no_answer
        if append_answer:
            messages.append({"role": "assistant", "content": answer})
        if ui and show_done:
            ui.done(answer)
        return _finish(answer)

    def _warn_budget() -> None:
        if ui:
            ui.warn(t("agent.budget_exceeded", lang) +
                    f" ({total_tokens}/{budget}) — no further tool rounds.")

    if total_tokens >= budget:
        _warn_budget()

    # Reserve the last model round for a text-only answer.
    for round_no in range(1, round_limit):
        if total_tokens >= budget:
            break

        request = model_history(messages)
        if total_tokens > budget * 0.8:
            request = [*request, {"role": "user", "content":
                                  "TOKEN BUDGET ALMOST SPENT. Do not start new browsing; "
                                  "answer with what you already have."}]

        if ui:
            ui.status(f"{t('agent.thinking', lang)}… ({round_no}/{round_limit})")

        try:
            text, tool_calls, tokens = call_model(settings, request, system_prompt, mode_key)
        except Exception as e:
            if ui:
                ui.error(str(e))
            return _finish(f"ERROR: {e}")

        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)
        if total_tokens >= budget:
            _warn_budget()

        if not tool_calls and ((text and text.strip()) or total_tokens >= budget):
            return _answer(text)
        if not tool_calls or total_tokens >= budget:
            break

        # Has tool calls: record the assistant turn, run the tools, then trim.
        messages.append({"role": "assistant", "content": text or "", "tool_calls": tool_calls})
        _run_tool_calls(tool_calls, messages, mode_key, ui=ui, cap=cap, searches=searches)
        # Trim IN PLACE: assigning a new list would leave a persistent caller's
        # reference (ChatSession.self.messages) pointing at the old, untrimmed one.
        messages[:] = _trim_history(messages, ui, lang)

    # Synthesize once, without tools, after a limit or an empty reply.
    if ui:
        ui.status(t("agent.finalizing", lang) + "…")
    instruction = exhausted_prompt or "You have finished. Write the final answer now. Do not call any tools."
    nudge = {"role": "user", "content": instruction +
             " State which key claims the sources support and what you could not verify."}
    request = [*model_history(messages), nudge]
    try:
        text, _, tokens = call_model(settings, request, system_prompt, mode_key, allow_tools=False)
        total_tokens += tokens
        if ui:
            ui.update_tokens(total_tokens, budget)
        return _answer(text)
    except Exception as e:
        if ui:
            ui.error(str(e))
        return _finish(f"ERROR: {e}")
