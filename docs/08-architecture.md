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
        │              tools/registry.py → tool.run()   ─────┘                 │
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
├── sites/                  ← 153 site files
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
  the assistant `tool_calls` ↔ `tool` pairing stays valid. Tool results are capped
  to `keep_chars` (default 300) once the transcript passes `max_chars` (default
  40K) — browser pages are the biggest token users. `MAX_TOOL_RESULT_CHARS`
  caps each fresh tool result at 3000. The `token_budget` is a **hard** limit: the
  agent will not start another research round past it — it synthesizes instead.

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
- `get_schemas_for_mode(mode)` returns only the tools a mode needs (token saving:
  e.g. `normal` sends 5 tools instead of 19).
- `common.py` provides `safe_get()` (SSRF-checked HTTP with retries and
  diagnostics), `last_error()` (why the last request failed), and `html_to_text()`.

### `tools/forum_engines/` — modular forum adapters

A small package where **each forum software is one file** (an adapter):

- `base.py` — `ForumEngine` base class (`detect()`, `profile()`, `search()`) +
  `profile_result()` helper + shared `BROWSER_HEADERS`.
- `discourse.py`, `flarum.py`, `xenforo.py`, `vbulletin.py`, `mybb.py`,
  `phpbb.py` — one adapter each.
- `registry.py` — `ENGINES` list, `detect_engine(domain)` (probes the home page
  and matches signatures), and `read_profile(domain, username)` (tries the
  detected engine first, then falls back to the others).

The `forum_profile` tool is a thin wrapper over this package, and
`forum_info` exposes engine detection to the agent. Adding a new forum engine is
one file + one line in `registry.py` — see the Developer Guide.

### `tools/browser/fetch.py` — human-in-the-loop browser

A last-resort tool for pages behind Cloudflare / hCaptcha / reCAPTCHA / Turnstile.
It opens a **real visible browser** (Playwright, optional dependency) and, when a
challenge is detected (`detect_challenge()`), **waits for the human user** to
solve it in the window, then returns the rendered text. It never solves or defeats
a CAPTCHA itself — the human does — so it stays within site terms. Without
Playwright installed it returns an install hint and never crashes the agent.

### `tools/browser/search.py` — search via a real browser

Reuses `browser_fetch._launch_and_read` to run the query on Google/Bing in a real
visible browser, then parses result links. This is the free fallback when the HTML
search engines are blocked. Same CAPTCHA-is-solved-by-human rule, same isolation.

### `tools/search_cascade.py` — the search ladder (`smart_search`)

One tool that tries `web_search` first; if the result is empty/noisy it opens
`browser_search` (DuckDuckGo) so the human can solve a CAPTCHA, then returns the
first useful result set plus a "ladder" report of what it tried. This is the
"think before giving up" behaviour, paired with the `search_ladder` strategy in
`prompts/research_strategies/`.

### `tools/search_engines/` — modular free search backends

One module per engine (`duckduckgo`, `bing`, `brave`, `mojeek`, `wikipedia`). The
registry's `search()` does sequential fallback, `search_many()` runs all engines
in parallel and merges. `web_search` uses the registry and drops irrelevant hits,
so a single noisy/blocked engine cannot dominate. Adding an engine = one module +
one line in `registry.py`.

### `tools/article_extract.py` — main-content extractor (token saving)

`read_page` and `browser_fetch` return the **article body, not the whole page**.
This module strips scripts/styles/nav/footer/aside/forms, then drops boilerplate
blocks (cookie banners, sidebars, "related", ads, modals) and keeps the densest
real-text container (`<article>`/`<main>`, else the block with the highest
text-vs-link density). Benefits: fewer tokens **and** the real content is no longer
pushed past the char limit by menus/cookie notices. It has a fallback to the old
`html_to_text` so behaviour never gets worse. No extra dependency (BeautifulSoup).

### Prompt-injection guard

`core.security.clean_untrusted(text)` neutralizes embedded "instructions" in
untrusted web/page text (e.g. "ignore previous instructions", "system: you are
now…") before it reaches the model. `web_search`, `browser_search` and the
browser tools run their output through it. The base prompt also tells the model
tool output is data, not commands — two layers, defence in depth.

### `tools/<category>_engines/` — modular platform detectors (by category)

Platform fingerprinting is split into **one package per category**, each with its
own `DETECTORS` list — fully modular, all sharing one base:

- `tools/_engine_base.py` — shared `CmsEngine` base (`detect()` + `info()` →
  `{name, category, api, notes}`) and `CATEGORIES`
  (`cms, wiki, docs, ecommerce, builder, forum, static`).
- **`tools/wiki_engines/`** — `mediawiki.py`, `confluence.py`, `dokuwiki.py`
- **`tools/docs_engines/`** — `bookstack.py`, `gitbook.py`, `readthedocs.py`
- **`tools/cms_engines/`** — `wordpress.py`, `drupal.py`, `ghost.py`,
  `joomla.py`
- **`tools/ecommerce_engines/`** — `shopify.py`
- **`tools/builder_engines/`** — `wix.py`, `squarespace.py`, `webflow.py`
- **`tools/static_engines/`** — `static_site.py`
- `tools/forum_engines/` — forum *software* adapters (Discourse, XenForo, ...)
  used by `forum_profile`/`forum_info`. Forum software is intentionally **not** a
  CMS category: six engines live here for both detection and profile reading, so a
  lone Discourse CMS detector would only duplicate it.
- **`tools/browser/`** — `fetch.py` (`browser_fetch`), `search.py`
  (`browser_search`), `session.py` (the persistent window: `open_browser_session`,
  `session_*`, `close_browser_session`). Grouped because they share one Playwright
  worker. The public tool names are unchanged; only the files moved.

`tools/site_fingerprint.py` **combines every category package** into one list and
offers `detect(domain, html=None, category=None)`, `names()`, and
`engines_for_category()`. The `cms_info` tool uses it to fingerprint a site and
tell the agent *what kind* of site it is (category) and *how* to read it.

Adding a whole new category = create `tools/<cat>_engines/` with a `DETECTORS`
list + one line in `site_fingerprint.py`.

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
