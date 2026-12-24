# Chapter 5 — Providers & Models

> **Weasel Research documentation** · [Documentation index](README.md)


Weasel Research does not bundle an AI model. It talks to an **AI
provider**, either a hosted API or a local model server. A provider gives you access to one or more
**models**.

- **Provider** = the company or server you connect to (OpenAI, Anthropic, ...).
- **Model** = the specific "brain" you use (e.g. `gpt-4o-mini`, `deepseek-chat`).
- **API key** = your secret password for that provider.

All providers are defined in one file: [`data/providers.json`](../data/providers.json).
You can edit it to add your own (see [Chapter 9](09-developer-guide.md)).

---

## Two kinds of providers

1. **"openai" type** — OpenAI-compatible APIs. Almost all providers use this
   format (even non-OpenAI ones like Groq, DeepSeek, Mistral...). The app sends a
   request to `<base_url>/chat/completions`.
2. **"anthropic" type** — Claude, which uses a slightly different API format.

The app handles both automatically.

---

## Built-in providers

| Key | Name | Default model | Needs key? |
|-----|------|---------------|------------|
| `deepinfra` | DeepInfra | `deepseek-ai/DeepSeek-V4.1-Flash-1017` | yes |
| `openai` | OpenAI | `gpt-4o-mini` | yes |
| `openai_custom` | OpenAI Custom | `gpt-4o-mini` | yes |
| `groq` | Groq | `llama-3.3-70b-versatile` | yes |
| `grok` | xAI Grok | `grok-2-latest` | yes |
| `claude` | Anthropic Claude | `claude-3-5-sonnet-latest` | yes |
| `gemini` | Google Gemini | `gemini-2.0-flash` | yes |
| `deepseek` | DeepSeek | `deepseek-chat` | yes |
| `mistral` | Mistral AI | `mistral-large-latest` | yes |
| `together` | Together AI | `meta-llama/Llama-3.3-70B-Instruct-Turbo` | yes |
| `fireworks` | Fireworks AI | `accounts/fireworks/models/llama-v3p3-70b-instruct` | yes |
| `openrouter` | OpenRouter | `openai/gpt-4o-mini` | yes |
| `perplexity` | Perplexity | `sonar` | yes |
| `cerebras` | Cerebras | `llama-3.3-70b` | yes |
| `sambanova` | SambaNova | `Meta-Llama-3.3-70B-Instruct` | yes |
| `hyperbolic` | Hyperbolic | `meta-llama/Meta-Llama-3.1-70B-Instruct` | yes |
| `novita` | Novita AI | `meta-llama/llama-3.1-70b-instruct` | yes |
| `github` | GitHub Models | `gpt-4o-mini` | yes |
| `azure` | Azure OpenAI | `gpt-4o-mini` | yes |
| `ollama` | Ollama (local) | `llama3.1` | **no** |
| `ollama_qwen` | Ollama · Qwen2.5 32B (local) | `qwen2.5:32b` | **no** |
| `ollama_qwen14` | Ollama · Qwen2.5 14B (local) | `qwen2.5:14b` | **no** |
| `lmstudio` | LM Studio (local) | `local-model` | **no** |
| `custom_local` | Custom Local (vLLM/TGI) | `model-name` | **no** |

> The application defaults to **DeepInfra** with **DeepSeek V4.1 Flash**. Model
> availability and prices depend on the provider.

---

## How to choose a provider

1. Main menu → `4` (Settings) → `1` (provider).
2. Pick a number from the list. The app shows each provider's name, model, and
   whether you already have a key (`✔` yes, `✘` no, `·` not needed).
3. Press Enter on an empty line to keep the current one.

Switching providers resets the model and clears the base URL override so the new
provider's defaults apply. Reselecting the current provider preserves both settings.

---

## Local providers

Inference on your own computer does not require a hosted API key or incur
hosted token charges. Web tools still send requests to external sites and
search engines. The application's round and token limits also apply to local sessions.

- **Ollama:** install Ollama (<https://ollama.com>), then pull a model:
  ```
  ollama serve
  ollama pull qwen2.5:32b      # best local pick: strong tool calling
  ```
  Select `ollama_qwen` (32B) or `ollama_qwen14` (14B, lighter) — both use
  `http://localhost:11434/v1`. The plain `ollama` provider lets you type any model.
- **LM Studio:** load a model and start its local server (port 1234 by default).
  Select the `lmstudio` provider.
- **vLLM / TGI:** any OpenAI-compatible local server on port 8000 by default;
  select `custom_local`.

### How local is handled differently

`core/llm.py` detects a local endpoint by the configured provider key
(`ollama`, `lmstudio`, or `custom_local`) or by a loopback hostname or IP address.

| Hosted API | Local server |
|---|---|
| Most hosted providers require a key | The built-in local options do not require one |
| Uses provider usage counters when present | OpenAI-compatible requests estimate tokens if usage is missing |
| 120 s timeout | 600 s timeout (a 32B model needs patience) |
| Tools depend on provider and model support | A reported tool-related error triggers one retry without tools on the local OpenAI-compatible path |

### Picking a local model

Settings → `3` (model) **discovers** what your server actually has:

```
╭── model (local) ───────────────────────────╮
│ 1  qwen2.5:32b        ← current            │
│ 2  qwen2.5:14b                             │
│ 3  llama3.1:8b                             │
╰────────────────────────────────────────────╯
number = pick · text = type a name · empty = keep
```

If the server is not running you get a hint instead of an error, plus a short
list of known-good models:

| Model | Size | Notes |
|---|---|---|
| `qwen2.5:32b` | 32B | Best local tool use — recommended |
| `qwen2.5:14b` | 14B | Good tools, ~12 GB RAM |
| `qwen2.5-coder:32b` | 32B | Code-leaning |
| `llama3.3:70b` | 70B | Needs a lot of RAM |
| `llama3.1:8b` | 8B | Light fallback |
| `mistral-nemo` | 12B | Decent tools |
| `deepseek-r1:32b` | 32B | Reasoning-heavy, slower |

---

## Changing the model

Each provider has a default model, but you can use any model that provider
supports:

- Main menu → `4` (Settings) → `3` (model) → type the exact model name.

Model names must be **exact**. If you type a model the provider does not have,
you will get an API error such as `model not found`. Model names are
case-sensitive.

---

## API keys — where to get them

Each provider's website has a dashboard where you create an API key. The app
stores keys in the vault (`~/.deep_research/user.json`) under internal names such
as `deepinfra_api_key`, `openai_api_key`, `claude_api_key`, and so on.

You do not need to know those file names — just paste the key in
**Settings → 2 (api key)**. The app saves it in the right place.

> Security: keys are stored in a file only your user can read (permissions
> `600`). The app also keeps a SHA-256 fingerprint of each key, but that is only
> to detect accidental corruption — the real protection is the file permission.

---

## Base URL (for advanced users)

A **base URL** is the web address of the provider's API. Each provider already
has one in `data/providers.json`. You can override it in
**Settings → 4 (base url)** — useful for:

- a proxy,
- a custom OpenAI-compatible server,
- Azure (where the URL includes your resource/deployment name).

Leave it empty to use the provider's default. Remote endpoints must use HTTPS;
HTTP is permitted only for loopback servers. The app does not follow API
redirects, so configure the final base URL.

---

## How the request is made (for the curious)

In `core/llm.py`:

- `call_openai()` sends `POST <base_url>/chat/completions` with the model, the
  messages, the temperature, `max_tokens`, and the list of tool schemas. It adds
  an `Authorization: Bearer <key>` header if you have a key.
- `call_anthropic()` sends `POST <base_url>/messages` in Claude's format, with an
  `x-api-key` header.
- Both return `(text, tool_calls, tokens)`.

The configured endpoint receives the system prompt, the request's conversation
context, and relevant tool results. The final synthesis request disables tool
use. An HTTP error is reported with its status code and a short response body.

---

---

[← Previous: 04 Tools](04-tools.md) · [Documentation index](README.md) · [Next: Settings & Data Files →](06-settings.md)
