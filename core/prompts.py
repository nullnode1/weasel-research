# =============================================================================
# core/prompts.py - Modular system prompts (English only, token-efficient)
# -----------------------------------------------------------------------------
# Prompt files live in prompts/: base.md + <mode>.md (normal, site, compare,
# deep, person). Edit/add prompt files without touching code.
# All prompts are English; a short answer-language instruction is appended.
# =============================================================================

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
STRATEGIES_DIR = PROMPTS_DIR / "research_strategies"

MODES = ["simple", "mini", "normal", "site", "compare", "deep", "person", "chat"]

# Mode used by the "Start research" entry point. There is no picker any more: the
# agent decides on its own how much research a question needs ("who is X?" -> one
# search; "compare A and B and dig through forums" -> a plan with many rounds). We
# give it the DEEP profile, not "normal": normal has a low 8-round ceiling and its
# prompt says "at most 2-3 tool calls", which is right for a quick question but
# silently prevents a real research task. The autopilot block below restores the
# cheap path for trivial questions, so the model still knows when to stop early.
AUTO_MODE = "deep"

# Appended when a run is fully automatic (no user-chosen mode). Without it the model
# tends to over-research ("maybe one more source") because nothing tells it that the
# depth decision is its own.
AUTO_HINT = """
DEPTH IS YOUR DECISION (automatic mode, no mode was chosen for you).
Decide FIRST how much research is needed, then follow through:
- Trivial or well-known fact, or a question answerable from knowledge -> answer now,
  no tools (or ONE web_search if the fact must be current).
- A single verifiable fact (price, date, "who is X?") -> one web_search, at most one
  read_page, then answer.
- A survey / comparison / person / site-specific question -> plan sub-questions and
  use several tools (search + read_page + site/forum tools), then synthesize.
The round allowance is a CEILING, not a target: stop the moment you can answer.
Most questions are done in 1-3 rounds; using more only costs tokens and time.
Never ask the user which depth or tool to use — choose it yourself and act.
"""

# Which research strategies (files in prompts/research_strategies/) each mode
# gets appended to its prompt. Add/edit a file + a line here to change behaviour
# without touching tool code. Keys are strategy file stems.
MODE_STRATEGIES = {
    # "simple" is the fast lane: no browser, no long strategies. One short strategy
    # is enough — the point is to answer quickly, not to run a full investigation.
    "simple": ["search_ladder", "visible_only"],
    "chat": ["pivot", "search_ladder", "browse_list", "visible_only",
             "blocked_fallback", "evidence"],
    "normal": ["search_ladder", "visible_only", "blocked_fallback"],
    "site": ["search_ladder", "browse_list", "visible_only",
             "blocked_fallback", "evidence"],
    "compare": ["search_ladder", "visible_only", "evidence"],
    "deep": ["search_ladder", "cross_source", "browse_list", "visible_only",
             "blocked_fallback", "evidence"],
    "person": ["pivot", "search_ladder", "cross_source", "browse_list",
               "visible_only", "blocked_fallback", "evidence"],
}

# Sites whose JSON declares ``url_patterns`` get a short "known URL layouts"
# block appended, so the agent builds the right URL (e.g. Akakce's
# /cep-telefonu.html/139593,1150-50000tl) instead of guessing and clicking around.
SITE_HELP_HINT = """
KNOWN SITE URL LAYOUTS (a few high-value sites — do NOT guess others)
Use these exact templates instead of guessing. Fill {placeholders} and open the URL
with browser_fetch (or read_page if the site is not protected); do not click filters
by hand.
For ANY other site, call site_url(site) to see its declared layouts, then
site_url(site, pattern, values) to build the URL. Never invent a URL shape.
{sites}
"""

# Sites whose layouts are printed in the prompt. Keeping this list SHORT is the
# whole point: 153 sites x ~3 templates would add ~21k tokens before the question
# (see AGENTS.md §3). Everything else is served on demand by tools/site_url.py.
# Add a site here only if the agent needs it on almost every task.
PROMPT_SITE_LIMIT = 6

_cache = {}


def _read(name: str) -> str:
    """Read a prompt file (cached). Empty string if missing."""
    if name in _cache:
        return _cache[name]
    try:
        text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()
    except Exception:
        text = ""
    _cache[name] = text
    return text


def _read_strategy(name: str) -> str:
    """Read a research-strategy file from prompts/research_strategies/ (cached)."""
    key = f"#strategy:{name}"
    if key in _cache:
        return _cache[key]
    try:
        text = (STRATEGIES_DIR / f"{name}.md").read_text(encoding="utf-8").strip()
    except Exception:
        text = ""
    _cache[key] = text
    return text


def available_strategies() -> list:
    """List strategy file stems found on disk."""
    try:
        return sorted(p.stem for p in STRATEGIES_DIR.glob("*.md"))
    except Exception:
        return []


def _lang_instruction(lang: str) -> str:
    """Short 'answer in <language>' instruction. Empty for English."""
    if not lang or lang == "en":
        return ""
    from core.i18n import meta
    name = meta(lang).get("agents") or meta(lang).get("name") or lang
    return (f"\n\nANSWER LANGUAGE: Write the final answer in {name} ({lang}). "
            f"Keep code, URLs and proper nouns unchanged.")


def _site_help() -> str:
    """Build the 'KNOWN SITE URL LAYOUTS' block from sites/*.json.

    Only sites that declare ``url_patterns`` contribute, and only the FIRST few
    (``PROMPT_SITE_LIMIT``) are printed. Every other site is reachable through
    ``tools/site_url.py`` at runtime — printing all of them here would cost
    ~21k tokens before the question, which small local models cannot afford.
    Shopping sites come first because their filter paths (Akakce-style) are the
    ones a model cannot guess at all.
    """
    from core.sites import list_sites
    candidates = [s for s in list_sites() if s.get("url_patterns")]
    # Deterministic order, in three tiers:
    #   0. Turkish price-comparison shops — their filter paths live in the PATH
    #      (/cep-telefonu.html/139593,1150-50000tl), which a model cannot guess.
    #   1. other shopping sites
    #   2. everything else, by name
    # Turkish shops win because AGENTS.md §7 lists them as the working end-to-end
    # case, and dropping them from the prompt silently broke that feature once.
    def rank(s):
        tags = set(s.get("tags") or [])
        if "tr" in tags and tags & {"shopping", "price_compare"}:
            return 0
        if tags & {"shopping", "price_compare"}:
            return 1
        return 2

    candidates.sort(key=lambda s: (rank(s), s.get("name") or ""))
    lines = []
    for s in candidates[:PROMPT_SITE_LIMIT]:
        patterns = s.get("url_patterns") or {}
        name = s.get("name", "")
        lines.append(f"- {name} ({s.get('domain', '')}):")
        for key in ("category_filters_sorted", "category_with_filters",
                    "category_sorted", "category", "search", "product"):
            tpl = patterns.get(key)
            if tpl:
                lines.append(f"    {key}: {tpl}")
        for label, url in (s.get("examples") or {}).items():
            lines.append(f"    e.g. {label}: {url}")
        for warn in (s.get("warnings") or [])[:2]:
            lines.append(f"    ! {warn}")
    if not lines:
        return ""
    return SITE_HELP_HINT.replace("{sites}", "\n".join(lines)).strip()


def build_prompt(mode: str, lang: str = "en", auto: bool = False) -> str:
    """Build the system prompt for a mode and language.

    base + mode prompt + the mode's research strategies (prompts/research_strategies/)
    + known site URL layouts + a short answer-language instruction.

    ``auto=True`` appends the autopilot block (the agent is running without a
    user-chosen mode, so it must decide the research depth itself).
    """
    key = mode if mode in MODES else "normal"
    if key == "mini":
        # Compact standalone prompt for small/local models: no base + strategies +
        # site-layout bundle (that fixed cost is what overflows a 4k-8k window).
        return _read("mini").strip() + _lang_instruction(lang)
    base = _read("base")
    body = _read(key)
    parts = [(base + "\n\n" + body).strip()]

    if auto:
        parts.append(AUTO_HINT.strip())

    for strat in MODE_STRATEGIES.get(key, []):
        text = _read_strategy(strat)
        if text:
            parts.append(text)
    site_help = _site_help()
    if site_help:
        parts.append(site_help)
    prompt = "\n\n".join(p for p in parts if p)
    return prompt + _lang_instruction(lang)


def mode_name(mode: str, lang: str = "en") -> str:
    """Display name of a mode via i18n."""
    from core.i18n import t
    return t("mode." + mode, lang)


def available_modes() -> list:
    """List available mode keys."""
    return list(MODES)


def reload():
    """Clear the prompt cache (for dev)."""
    _cache.clear()
