# =============================================================================
# core/llm.py - LLM calls
# "openai" -> OpenAI-compatible (most providers) | "anthropic" -> Claude
# Every call returns (text, tool_calls, tokens).
# =============================================================================

import json
import requests


def estimate_tokens(text: str) -> int:
    """Approximate token count (4 chars = 1 token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


def _tool_schemas() -> list:
    """Get tool schemas from the registry."""
    from tools.registry import get_schemas
    return get_schemas()


def call_openai(settings: dict, messages: list) -> tuple:
    """Call an OpenAI-compatible model."""
    url = f"{settings['base_url']}/chat/completions"
    body = {
        "model": settings["model"],
        "messages": messages,
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "tools": _tool_schemas(),
        "tool_choice": "auto",
    }
    headers = {"Content-Type": "application/json"}
    if settings["api_key"]:
        headers["Authorization"] = f"Bearer {settings['api_key']}"

    resp = requests.post(url, headers=headers, json=body, timeout=120)
    if resp.status_code != 200:
        raise RuntimeError(f"API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    msg = data["choices"][0]["message"]
    text = msg.get("content") or ""
    tool_calls = msg.get("tool_calls") or []
    usage = data.get("usage") or {}
    tokens = usage.get("total_tokens") or (estimate_tokens(text) + 100)
    return text, tool_calls, tokens


def convert_tools_for_anthropic() -> list:
    """Convert tool schemas for Claude."""
    out = []
    for t in _tool_schemas():
        fn = t["function"]
        out.append({"name": fn["name"], "description": fn["description"], "input_schema": fn["parameters"]})
    return out


def convert_messages_for_anthropic(messages: list) -> list:
    """Convert OpenAI-style messages to Claude style."""
    out = []
    for m in messages:
        role = m.get("role")
        if role == "system":
            continue
        if role == "user":
            out.append({"role": "user", "content": m.get("content", "")})
        elif role == "assistant":
            content = []
            if m.get("content"):
                content.append({"type": "text", "text": m["content"]})
            for tc in m.get("tool_calls", []) or []:
                fn = tc.get("function", {})
                try:
                    args = json.loads(fn.get("arguments", "{}"))
                except Exception:
                    args = {}
                content.append({"type": "tool_use", "id": tc.get("id"),
                                "name": fn.get("name"), "input": args})
            out.append({"role": "assistant", "content": content or m.get("content", "")})
        elif role == "tool":
            out.append({"role": "user", "content": [{
                "type": "tool_result", "tool_use_id": m.get("tool_call_id"),
                "content": m.get("content", "")}]})
    return out


def call_anthropic(settings: dict, messages: list, system_prompt: str) -> tuple:
    """Call Anthropic Claude."""
    url = f"{settings['base_url']}/messages"
    body = {
        "model": settings["model"],
        "system": system_prompt,
        "messages": convert_messages_for_anthropic(messages),
        "max_tokens": settings["max_tokens"],
        "temperature": settings["temperature"],
        "tools": convert_tools_for_anthropic(),
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": settings["api_key"],
        "anthropic-version": "2023-06-01",
    }
    resp = requests.post(url, headers=headers, json=body, timeout=120)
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


def call_model(settings: dict, messages: list, system_prompt: str) -> tuple:
    """Call the right provider based on settings."""
    if settings["provider_type"] == "anthropic":
        return call_anthropic(settings, messages, system_prompt)
    return call_openai(settings, messages)
