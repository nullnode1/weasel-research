# Chapter 8 — Architecture

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter explains **how the code is organised** so you can read, understand
and modify it. You do not need this to use the app, but it helps if you want to
build on it.

---

## The big picture

```text
   main.py (menus)  →  core/agent.py or core/chat.py  →  core/llm.py  →  AI provider
        │                      │                             ▲                 │
        │                      │ tool calls                  │ answer+tools    │
        │                      ▼                             │                 │
        │              tools/registry.py → tool.run()  ─────┘                  │
        │                      │                                               │
        │                      ▼                                               │
        │              tools/common.py → HTTP ─────────▶ internet             │
        │                                                                      │
        ▼                                                                      ▼
   ui/widgets.py (live panel)  ◀────────────────────────────────── result
```

The **loop** is: the model thinks → asks for a tool → the app runs it → the
result goes back to the model → repeat, until the model writes a final answer.

---

## Folder map

```text
Arastirma/
├── main.py                 ← entry point: menus, research loop, chat loop
├── requirements.txt        ← libraries: rich, requests, beautifulsoup4
├── LICENSE                 ← GPL-3.0
├── README.md               ← short overview
├── docs/                   ← this documentation
├── core/                   ← the logic
│   ├── config.py           ← settings + provider registry + key lookup
│   ├── prompts.py          ← builds the system prompt per mode
│   ├── llm.py              ← calls OpenAI-compatible / Anthropic APIs
│   ├── agent.py            ← the research loop (single question)
│   ├── chat.py             ← the chat loop (multi-turn, remembers context)
│   ├── security.py         ← SSRF guard, text sanitize, safe report writing
│   ├── i18n.py             ← language loading + t() translation
│   ├── sites.py            ← site modules loading
│   └── vault.py            ← user.json (keys, last session, stats)
├── tools/                  ← one file per tool + registry + common
├── ui/                     ← terminal interface (console, theme, widgets, screens)
├── prompts/                ← base.md + one per mode
├── data/providers.json     ← provider registry
├── languages/              ← 50 language files
├── sites/                  ← 151 site files
├── tests/                  ← unit tests
└── raporlar/               ← saved reports (created at runtime)
```

---

## Module by module

### `main.py` — the entry point

- `main()` — loads config, restores last session, shows the boot animation, then
  loops the main menu.
- `start_research(config)` — chooses a mode, then loops "ask → answer → save
  report" until you leave.
- `start_chat(config)` / `_chat_loop()` — the multi-turn chat.
- `settings_menu(config)` — the settings screen (saves after each change).
- `show_reports(lang)` / `show_help(lang)` — reports list and help.

### `core/config.py` — settings & providers

- Loads `data/providers.json` into `PROVIDERS`.
- `load_config()` / `save_config()` — read/write `~/.deep_research/config.json`.
- `set_key()` / `get_key()` — store/fetch keys in the vault.
- `get_effective_settings(config)` — merges config + provider into one dict used
  by the rest of the app (provider_type, base_url, model, api_key, limits...).
- `last_error()` — why the last config/provider load failed (diagnostics).

### `core/prompts.py` — prompts

- `build_prompt(mode, lang)` — base + mode + "answer in <language>".
- `mode_name(mode, lang)` — localized mode name.
- `MODES` — the list of modes.


### `core/agent.py` — the research loop

- `run_agent(settings, mode, question, ui)` — the core loop:
  1. Build messages (system + user).
  2. Call the model.
  3. If it asks for tools, run them and append results, then repeat.
  4. If it gives an answer, show it.
  5. If the loop runs out of rounds, force a final answer.
- `_safe_args()` — parse tool arguments safely (a bad JSON call shows a warning
  instead of silently using empty arguments).
- `_trim_history()` — shrink long tool output **without dropping messages**, so
  the assistant `tool_calls` ↔ `tool` pairing stays valid.

### `core/chat.py` — the chat loop

- `ChatSession` — keeps one message list across turns (memory).
- `ask(text, ui)` — runs the automatic tool loop and returns the reply.
- `_trim()` — caps old tool output so the transcript stays bounded.

### `core/security.py` — the shield

- `is_safe_url(url)` — only http/https, blocks localhost/private IPs and DNS
  names that resolve to internal addresses (SSRF protection).
- `sanitize_text(text, max_len)` — removes control chars, collapses blank lines,
  truncates.
- `safe_write_report(filename, content)` — writes **only** inside `raporlar/`,
  sanitizing the name and verifying the parent folder (path-traversal safe).
- `mask_key(key)` — shows only the start/end of a key.

### `core/i18n.py` — languages

- Loads every `languages/*.json`.
- `t(key, lang, **fmt)` — get a translation; falls back to English, then to the
  key itself.
- `available_languages()` — list for the language picker.

### `core/sites.py` — site modules

- `load_sites()` — reads every `sites/*.json` (skips broken ones).
- `get_site(name_or_domain)` — find a site (exact match first, then substring).
- `list_sites(tag)` — list, optionally filtered by tag.

### `core/vault.py` — personal data

- `remember_key()` / `load_key()` / `forget_key()` — keys + fingerprints.
- `remember_session()` / `last_session()` — last provider/model/language.
- `bump_stat()` / `stats()` — counters.
- `last_error()` — why the last read/write failed (e.g. corrupted JSON).

### `tools/registry.py` and `tools/common.py`

- `registry.py` imports every tool, maps names → modules, exposes `get_schemas()`
  and `execute(name, args)`. Errors are caught and reported with the exception
  type and the failing source line.
- `common.py` provides `safe_get()` (SSRF-checked HTTP with retries and
  diagnostics), `last_error()` (why the last request failed), and `html_to_text()`.

### `ui/` — the terminal interface

- `console.py` — one shared `Console` with the monochrome theme.
- `theme.py` — colours + `bar()` progress-bar helper.
- `widgets.py` — `AgentUI`: the live status panel (spinner, time, tool count,
  token bar, log) and the final result panel.
- `screens.py` — banner/logo, status bar, main menu, mode/provider/language
  pickers.
- `animations.py` — the short boot animation.

---

## The request loop in detail

```text
messages = [system prompt, user question]
round = 0
while round < max_tool_rounds:
    text, tool_calls, tokens = call_model(messages)
    if no tool_calls:
        return text                      # final answer
    messages.append(assistant text + tool_calls)
    for call in tool_calls:
        result = execute(call.name, call.args)
        messages.append(tool result)
# out of rounds:
return call_model(messages + "write the final answer")
```

This design means the model can keep researching as long as it needs (up to a
limit), and it never returns an empty answer: if the model runs out of rounds,
the app forces a synthesis.

---


### `core/llm.py` — talking to the AI

- `call_model(settings, messages, system_prompt)` — chooses OpenAI or Anthropic
  based on `provider_type`.
- `call_openai()` / `call_anthropic()` — send the request, parse the reply and
  tool calls, return `(text, tool_calls, tokens)`.
- `estimate_tokens()` — rough token count (4 chars ≈ 1 token) when the provider
  does not report usage.

---

[← Previous: 07 Sites Languages Prompts](07-sites-languages-prompts.md) · [Documentation index](README.md) · [Next: Developer Guide →](09-developer-guide.md)
