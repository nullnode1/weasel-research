# =============================================================================
# core/prompts.py - Modular system prompts (English only, token-efficient)
# -----------------------------------------------------------------------------
# Prompt files live in prompts/: base.md + <mode>.md (normal, site, compare,
# deep, person). Edit/add prompt files without touching code.
# All prompts are English; a short answer-language instruction is appended.
# =============================================================================

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

MODES = ["chat", "normal", "site", "compare", "deep", "person"]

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


def _lang_instruction(lang: str) -> str:
    """Short 'answer in <language>' instruction. Empty for English."""
    if not lang or lang == "en":
        return ""
    from core.i18n import meta
    name = meta(lang).get("agents") or meta(lang).get("name") or lang
    return (f"\n\nANSWER LANGUAGE: Write the final answer in {name} ({lang}). "
            f"Keep code, URLs and proper nouns unchanged.")


def build_prompt(mode: str, lang: str = "en") -> str:
    """Build the system prompt for a mode and language."""
    base = _read("base")
    body = _read(mode if mode in MODES else "normal")
    prompt = (base + "\n\n" + body).strip()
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
