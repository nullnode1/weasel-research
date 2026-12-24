# =============================================================================
# core/llm.py - LLM calls
# "openai" -> OpenAI-compatible (most providers) | "anthropic" -> Claude
# Every call returns (text, tool_calls, tokens).
#
# Local servers (Ollama / LM Studio / vLLM / llama.cpp) speak the same
# OpenAI-compatible protocol but differ in a few practical ways, all handled here:
#   * no API key (sending an empty "Bearer " can be rejected)
#   * no "usage" block -> tokens are estimated
#   * large models are slow -> longer timeout
#   * they often ignore/limit "tools", so a tool-less retry is offered
# =============================================================================

import ipaddress
import json
from urllib.parse import urlsplit

import requests


# Providers that run on the user's own machine (free, unlimited tokens).
LOCAL_PROVIDERS = ("ollama", "lmstudio", "custom_local")
LOCAL_TIMEOUT = 600        # 10 min: a 32B model on CPU needs patience
LOCAL_NUM_CTX = 16000      # context window hint for Ollama


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def is_local(settings: dict) -> bool:
    """True if the active provider is a local server (no key, no cost)."""
    key = (settings.get("provider_key") or "").lower()
    try:
        host = urlsplit(settings.get("base_url") or "").hostname or ""
    except ValueError:
        host = ""
    return key in LOCAL_PROVIDERS or _is_loopback(host)


def estimate_tokens(text: str) -> int:
    """Approximate token count (4 chars = 1 token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


def _estimate_messages_tokens(messages: list) -> int:
    """Rough token count for a whole message list (used when usage is missing)."""
    total = 0
    for m in messages or []:
        total += estimate_tokens(str(m.get("content", "")))
        for tc in (m.get("tool_calls") or []):
            total += estimate_tokens(json.dumps(tc))
    return total


def _tool_schemas(mode: str = None) -> list:
    """Get tool schemas from the registry, limited to the mode's needs."""
    from tools.registry import get_schemas_for_mode
    return get_schemas_for_mode(mode)


def _validate_base_url(url: str) -> str:
    """Return a safe base URL, or "" when it is unusable.

    Only a real loopback endpoint can use HTTP. Provider URLs must identify a
    server and cannot include credentials, a query, or a fragment.
    """
    url = (url or "").strip().rstrip("/")
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return ""
    if (not host or any(char.isspace() for char in host) or port == 0
            or parsed.username is not None or parsed.query or parsed.fragment):
        return ""
    if parsed.scheme == "https" or (parsed.scheme == "http" and _is_loopback(host)):
        return url
    return ""


def call_openai(settings: dict, messages: list, mode: str = None, *,
                allow_tools: bool = True) -> tuple:
    """Call an OpenAI-compatible model (remote or local).

    Local servers differ from hosted APIs: no key is needed, ``usage`` may be
    absent, and a big local model can take minutes per round. All three are
    handled here so the same code path serves both.
    """
    local = is_local(settings)
    base = _validate_base_url(settings.get("base_url", ""))
    if not base:
        raise RuntimeError(
            f"Invalid provider base_url: {settings.get('base_url')!r}. "
            "Use HTTPS for remote providers or HTTP for a loopback server (Settings).")
    url = f"{base}/chat/completions"
    body = {
        "model": settings["model"],
        "messages": messages,
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "tools": _tool_schemas(mode),
        "tool_choice": "auto" if allow_tools else "none",
    }
    if local:
        # Ollama honours these in the OpenAI-compatible endpoint; other local
        # servers ignore unknown keys, so it is safe to always send them.
        body["num_ctx"] = LOCAL_NUM_CTX
    headers = {"Content-Type": "application/json"}
    if settings["api_key"]:
        headers["Authorization"] = f"Bearer {settings['api_key']}"

    timeout = LOCAL_TIMEOUT if local else 120
    try:
        resp = requests.post(url, headers=headers, json=body, timeout=timeout, allow_redirects=False)
    except requests.exceptions.ConnectionError:
        if local:
            raise RuntimeError(
                f"Local model server not reachable at {settings['base_url']}. "
                "Start it first (ollama serve / LM Studio server) and check the "
                "base_url in Settings.")
        raise

    if resp.status_code != 200:
        detail = resp.text[:300]
        # Some small local models reject the tool schema; retry once without tools
        # so the user still gets an answer (it just cannot call tools that round).
        if local and "tool" in detail.lower():
            body.pop("tools", None)
            body.pop("tool_choice", None)
            resp = requests.post(url, headers=headers, json=body, timeout=timeout, allow_redirects=False)
            detail = resp.text[:300]
        if resp.status_code != 200:
            raise RuntimeError(f"API error {resp.status_code}: {detail}")

    data = resp.json()
    msg = data["choices"][0]["message"]
    text = msg.get("content") or ""
    tool_calls = msg.get("tool_calls") or []
    usage = data.get("usage") or {}
    tokens = usage.get("total_tokens")
    if not tokens:
        # Local servers often omit usage: estimate BOTH directions so the budget
        # guard still means something when running on a free local model.
        tokens = (_estimate_messages_tokens(messages) + estimate_tokens(text)
                  + len(tool_calls) * 20)
    return text, tool_calls, tokens


def convert_tools_for_anthropic(mode: str = None) -> list:
    """Convert tool schemas for Claude (limited to the mode's needs)."""
    out = []
    for t in _tool_schemas(mode):
        fn = t["function"]
        out.append({"name": fn["name"], "description": fn["description"], "input_schema": fn["parameters"]})
    return out


def _anthropic_blocks(content) -> list:
    """Normalise an OpenAI content value to Anthropic content blocks."""
    if isinstance(content, list):
        return list(content)
    if content is None:
        return []
    text = str(content)
    if not text:
        return []
    return [{"type": "text", "text": text}]


def _append_anthropic(out: list, role: str, blocks: list) -> None:
    """Append a message, merging consecutive same-role turns.

    Anthropic requires roles to alternate and all tool_result blocks for one
    assistant turn to live in a SINGLE following user message. The old converter
    emitted one user message per tool result (and one per internal nudge), which
    the API rejects with a role-alternation error.
    """
    if not blocks:
        return
    if out and out[-1]["role"] == role:
        prev = out[-1]["content"]
        out[-1]["content"] = _anthropic_blocks(prev) + blocks
        return
    if len(blocks) == 1 and blocks[0].get("type") == "text":
        out.append({"role": role, "content": blocks[0]["text"]})
    else:
        out.append({"role": role, "content": blocks})


def convert_messages_for_anthropic(messages: list) -> list:
    """Convert OpenAI-style messages to Claude style (alternating, merged tools)."""
    out = []
    for m in messages:
        role = m.get("role")
        if role == "system":
            continue
        if role == "user":
            _append_anthropic(out, "user", _anthropic_blocks(m.get("content", "")))
        elif role == "assistant":
            blocks = []
            if m.get("content"):
                blocks.append({"type": "text", "text": str(m["content"])})
            for tc in m.get("tool_calls", []) or []:
                fn = tc.get("function", {})
                try:
                    args = json.loads(fn.get("arguments", "{}"))
                except Exception:
                    args = {}
                blocks.append({"type": "tool_use", "id": tc.get("id"),
                               "name": fn.get("name"), "input": args})
            _append_anthropic(out, "assistant", blocks)
        elif role == "tool":
            _append_anthropic(out, "user", [{
                "type": "tool_result", "tool_use_id": m.get("tool_call_id"),
                "content": m.get("content", "")}])
    return out


def call_anthropic(settings: dict, messages: list, system_prompt: str, mode: str = None, *,
                   allow_tools: bool = True) -> tuple:
    """Call Anthropic Claude."""
    base = _validate_base_url(settings.get("base_url", ""))
    if not base:
        raise RuntimeError(
            f"Invalid provider base_url: {settings.get('base_url')!r}. "
            "Use HTTPS for remote providers or HTTP for a loopback server (Settings).")
    url = f"{base}/messages"
    body = {
        "model": settings["model"],
        "system": system_prompt,
        "messages": convert_messages_for_anthropic(messages),
        "max_tokens": settings["max_tokens"],
        "temperature": settings["temperature"],
        "tools": convert_tools_for_anthropic(mode),
    }
    if not allow_tools:
        # Preserve the schemas for the tool calls already in the transcript.
        body["tool_choice"] = {"type": "none"}
    headers = {
        "Content-Type": "application/json",
        "x-api-key": settings["api_key"],
        "anthropic-version": "2023-06-01",
    }
    resp = requests.post(url, headers=headers, json=body, timeout=120, allow_redirects=False)
    if resp.status_code != 200:
        raise RuntimeError(f"API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    text_parts, tool_calls = [], []
    for block in data.get("content", []):
        if block.get("type") == "text":
            text_parts.append(block.get("text", ""))
        elif block.get("type") == "tool_use":
            tool_calls.append({
                "id": block.get("id"), "type": "function",
                "function": {"name": block.get("name"), "arguments": json.dumps(block.get("input", {}))},
            })
    text = "\n".join(text_parts)
    usage = data.get("usage") or {}
    tokens = (usage.get("input_tokens", 0) + usage.get("output_tokens", 0)) or estimate_tokens(text)
    return text, tool_calls, tokens


def call_model(settings: dict, messages: list, system_prompt: str, mode: str = None, *,
               allow_tools: bool = True) -> tuple:
    """Call the right provider based on settings (mode limits the tool set)."""
    if settings["provider_type"] == "anthropic":
        return call_anthropic(settings, messages, system_prompt, mode, allow_tools=allow_tools)
    return call_openai(settings, messages, mode, allow_tools=allow_tools)


# -----------------------------------------------------------------------------
# Local model discovery (free, unlimited research on your own machine)
# -----------------------------------------------------------------------------
def list_local_models(base_url: str, timeout: int = 5) -> list:
    """List model names a local OpenAI-compatible server exposes.

    Works with Ollama (``/v1/models``), LM Studio and vLLM. Returns ``[]`` when
    the server is not running — callers should show a "not reachable" hint rather
    than an error, since a local model is optional.
    """
    base = _validate_base_url((base_url or "").strip().rstrip("/"))
    if not base:
        return []
    try:
        resp = requests.get(f"{base}/models", timeout=timeout, allow_redirects=False)
        if resp.status_code != 200:
            return []
        data = resp.json()
    except Exception:
        return []
    out = []
    for item in (data.get("data") or []):
        name = item.get("id") or item.get("name")
        if name:
            out.append(name)
    return sorted(out)


def local_server_status(base_url: str) -> tuple:
    """Return (reachable, models, hint) for a local server URL."""
    models = list_local_models(base_url)
    if models:
        return True, models, ""
    hint = (f"No models found at {base_url}. Is your local server running? "
            "Ollama: `ollama serve` then `ollama pull qwen2.5:32b`. "
            "LM Studio: enable the local server in the app.")
    return False, [], hint


def suggest_local_models() -> list:
    """Well-known local models that work well for tool-calling research."""
    return [
        "qwen2.5:32b",        # strong tool use, 32B — best local pick
        "qwen2.5:14b",        # smaller, still good at tools
        "qwen2.5-coder:32b",  # code-leaning variant
        "llama3.3:70b",       # big, needs lots of RAM
        "llama3.1:8b",        # light fallback
        "mistral-nemo",       # 12B, decent tools
        "deepseek-r1:32b",    # reasoning-heavy, slower
    ]
