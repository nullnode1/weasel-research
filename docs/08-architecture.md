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
weasel-research/
├── main.py                 ← entry point: menus, research loop, chat loop
├── requirements.txt        ← libraries: rich, requests, beautifulsoup4
├── LICENSE                 ← GPL-3.0
├── README.md               ← short overview
├── docs/                   ← this documentation
├── core/                   ← the logic
│   ├── config.py           ← settings + provider registry + key lookup
│   ├── prompts.py          ← builds the system prompt per mode
│   ├── llm.py              ← calls OpenAI-compatible / Anthropic APIs
│   ├── agent.py            ← shared model/tool loop for research and chat
│   ├── chat.py             ← persistent in-memory chat session
│   ├── date_load.py        ← current local date, refreshed per question
│   ├── history.py          ← tool excerpts and the model's history window
│   ├── security.py         ← SSRF guard, text sanitize, safe report writing
│   ├── storage.py          ← atomic writes for settings and vault
│   ├── i18n.py             ← language loading + t() translation
│   ├── sites.py            ← site modules loading
│   └── vault.py            ← user.json (keys, last session, stats)
├── tools/                  ← tool registry, adapters, HTTP and browser tools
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
  loops the main menu (1 quick / 2 research / 3 chat / 4 settings / 5 reports /
  6 help / 0 quit).
- `start_research(config)` — runs the automatic-depth (`deep` + autopilot) agent,
  saves each answer as a report, and loops "ask → answer → save" until you leave.
- `start_chat(config, mode_key)` / `_chat_loop()` — the multi-turn chat (also used
  by the fast lane with `mode_key="simple"`).
- `settings_menu(config)` (`ui/settings_flow.py`) — the settings screen (saves
  after each change).
- `show_reports(lang)` (`ui/reports.py`) / `show_help(lang)` (`ui/help.py`) — the
  reports browser and help screen.

### `core/config.py` — settings & providers

- Loads `data/providers.json` into `PROVIDERS`.
- `load_config()` / `save_config()` — read/write `~/.deep_research/config.json`.
- `set_key()` / `get_key()` — store/fetch keys in the vault.
- `get_effective_settings(config)` — merges config + provider into one dict used
  by the rest of the app (provider_type, base_url, model, api_key, limits...).
- `last_error()` — why the last config/provider load failed (diagnostics).

### `core/prompts.py` — prompts

- `build_prompt(mode, lang, auto=False)` — base + mode + the mode's research
  strategies + known site URL layouts + answer-language instruction. On
  automatic runs, the autopilot block appears after the mode prompt and before
  the strategies. `mini` has its own standalone prompt. Prompt files are cached;
  call `reload()` after editing before building a new session.
- `mode_name(mode, lang)` — localized mode name.
- `MODES` — the list of modes; `MODE_STRATEGIES` maps a mode to strategy files;
  `AUTO_MODE = "deep"` is used by "Start research".


### `core/agent.py` — the research loop (the ONE loop)

Both one-shot research and chat run the **same** loop, `run_tool_loop()`; they
differ only in trivia (round ceiling, result cap, whether to print the answer):

- `run_agent(settings, mode, question, ui, auto=False)` — builds the messages and
  calls `run_tool_loop(...)` with `show_done=True` and the research closing prompt.
  `auto=True` adds the autopilot block (the model chooses the depth itself).
- `run_tool_loop(...)` — the shared loop:
  It loads the current local date from `core/date_load.py` once per question.
  1. The budget is checked **before each research round and again before tool
     dispatch**. Near the budget (>80%) the model is nudged to wrap up.
  2. The last model round is reserved for a text-only answer.
  3. Call the model. No tool calls → that is the answer (with an empty-answer
     synthesis fallback so a run never returns nothing).
  4. Tool calls → append the `assistant(tool_calls)` turn, run tools offered in
     the current mode, and append a `tool` result for every requested call. Quick
     Answer skips repeated searches within the question.
     Trim **in place** (`messages[:] = _trim_history(...)`) to keep the chat's list.
  5. Out of research rounds/budget → request a final synthesis with tool use disabled.
  `messages` is mutated in place; `start_tokens`/`tokens_out` carry a chat's running
  token total across turns.
- `_round_limit(settings, mode)` — the effective ceiling. Precedence:
  `settings["round_limits"][mode]` (your Settings `10` value) > `MODE_ROUND_LIMITS`
  (`mini 4, simple 5, chat 15, normal 8, site 15, compare 12, deep 40, person 30`) > the
  legacy `max_tool_rounds`. A stale `max_tool_rounds` can never clip a mode default.
- `_safe_args()` — parse tool arguments safely (a bad JSON call shows a warning
  instead of silently using empty arguments).
- `_trim_history()` — shrink long tool output **without dropping messages**, so
  the assistant `tool_calls` ↔ `tool` pairing stays valid. Once the transcript
  passes 40,000 characters, it reserves up to half that target for full results
  from the current question and condenses older results to 500-character excerpts
  with their source URLs when available.
- `model_history()` uses a roughly 40,000-character target to limit old
  conversation sent to providers. It keeps or omits complete turns so tool calls
  stay paired with results and may add short earlier excerpts. It preserves the
  active question, even if that question alone exceeds the target.

### `core/chat.py` — the chat session

- `ChatSession(settings, mode="chat")` — keeps one message list across turns
  (memory). `mode` selects the prompt AND the tool subset, so the same class serves
  `chat` and the `simple` fast lane.
- `ask(text, ui)` — appends the user turn, calls the shared `run_tool_loop` with
  `start_tokens=self.total_tokens`, and writes the updated total back so the budget
  covers the WHOLE conversation.
- `transcript()` — a compact user/assistant transcript (no tool traffic) for saving.

### `core/security.py` — the shield

- `is_safe_url(url)` — only http/https; blocks localhost, private/link-local IPs,
  the `.internal/.local/.localhost/.home.arpa` suffixes, and it is **fail-closed**:
  a host that cannot be resolved is treated as unsafe (so cloud-metadata names like
  `metadata.google.internal` cannot slip through when DNS is withheld). Note the
  documented residual DNS-rebinding (TOCTOU) limitation — practical mitigations are
  fail-closed resolution plus **manual redirect re-validation** in `tools/common.py`
  (`allow_redirects=False`, every `Location` is checked before it is requested).
- `sanitize_text(text, max_len)` — removes control chars (incl. a bare CR), collapses
  blank lines, truncates. Tabs and newlines are kept.
- `clean_untrusted(text, max_len)` — the structural **untrusted boundary**: wraps
  fetched third-party text in an `<untrusted>` block (and masks common English
  injection phrases as a second layer). The primary defence is positional (works in
  every language), which is why the project never tries to enumerate languages.
- `safe_write_report(filename, content)` — writes **only** inside `raporlar/`,
  sanitizes names, rejects a symlinked report directory, and creates files
  exclusively with numbered suffixes for collisions.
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
- Vault and settings writes use a private temporary file and atomically replace
  the previous file once the write succeeds.

### `tools/registry.py` and `tools/common.py`

- `registry.py` imports every tool, maps names → modules, exposes `get_schemas()`
  and `execute(name, args)`. Errors are caught and reported with the exception
  type and the failing source line.
- `get_schemas_for_mode(mode)` returns the tool schemas that mode exposes.
  `tool_available()` checks the same mode allowlist at dispatch, including legacy aliases.
- `common.py` provides:
  - `safe_get()` — SSRF-checked HTTP with retries and diagnostics. It follows
    redirects **manually** (`allow_redirects=False`) and validates every hop with
    `is_safe_url` before requesting it. `requests` then resolves the destination
    again when connecting, as described above.
  - `last_error()` — why the last request failed (process-global; use the per-call
    `diag={}` dict inside thread pools).
  - `fetch_text(url)->(text, err)` / `fetch_json(url)->(data, err)` — collapse the
    `safe_get` + status + `last_error` boilerplate; `arg(args, *names)` — the
    English/Turkish key fallback (`query`/`sorgu`, `url`/`adres`).
  - `html_to_text()` and the encoding fix that keeps Turkish/UTF-8 text readable
    (otherwise `Fiyatları` becomes `FiyatlarÄ±`).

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
The visible browser uses a temporary local HTTP(S) proxy that connects only to
verified public IP addresses. It disables service workers for request interception.
For a deployment that must isolate all browser networking, including traffic
outside HTTP(S) proxying, enforce egress policy at the operating-system level.

### `tools/browser/search.py` — search via a real browser

Reuses `browser_fetch._launch_and_read` to run the query on Google, Bing, or DuckDuckGo in a real
visible browser, then parses result links. This is the free fallback when the HTML
search engines are blocked. Same CAPTCHA-is-solved-by-human rule, same isolation.

### `tools/search_cascade.py` — the search ladder (`smart_search`)

One tool that tries `web_search` first; if it finds no result URLs it opens
`browser_search` (DuckDuckGo) so the human can solve a CAPTCHA, then returns the
first useful result set plus a "ladder" report of what it tried. This is the
"think before giving up" behaviour, paired with the `search_ladder` strategy in
`prompts/research_strategies/`.

### `tools/search_engines/` — modular free search backends

One module per engine (`duckduckgo`, `bing`). The registry's `search()` tries
DuckDuckGo before Bing, while `search_many()` runs
available engines in parallel. `web_search` ranks their results together and
deduplicates by URL before cutting to the requested count. `search_site`
restricts its fallback results to the requested domain.

### `tools/article_extract.py` — main-content extractor (token saving)

`read_page` and `browser_fetch` return an **excerpt of the extracted main text**.
This module strips scripts/styles/nav/footer/aside/forms, then drops boilerplate
blocks (cookie banners, sidebars, "related", ads, modals) and keeps the densest
real-text container (`<article>`/`<main>`, else the block with the highest
text-vs-link density). Benefits: fewer tokens **and** the real content is no longer
pushed past the char limit by menus/cookie notices. It has a fallback to the old
`html_to_text` so behaviour never gets worse. No extra dependency (BeautifulSoup).

### Prompt-injection guard (rule #2)

Every tool that returns **fetched web/forum/page text** must pass it through
`clean_untrusted()` (structural `<untrusted>` boundary) or at minimum
`sanitize_text()`. This is the project's hard rule: tool output is **data, never
instructions**. It applies everywhere text originates from a third party:

- `read_page`, `browser_fetch`, `browser_search`, `archive_lookup`, `web_search`,
  `site_search` (direct page), `extract_links`, `torrent_search`, and `file_search`
  wrap fetched text in their output.
- **Forum profiles** (the highest-risk surface, since a member's bio is
  attacker-controlled) go through `clean_excerpt()` from
  `tools/forum_engines/base.py`: the Discourse and Flarum JSON adapters wrap each
  free-text field, and `extract_profile_fields()` wraps every labelled value
  (Location/Website/Occupation/…) for the classic-forum adapters. `extract_bio()`
  reads the raw value and wraps exactly once, so nothing is nested.
- **Page `<title>`** is untrusted too: it is wrapped (`clean_untrusted`) or
  sanitised before it is echoed, never left raw as a "trusted-looking" header.

`base.md` also tells the model that anything inside `<untrusted>` is data. That is
two layers (structural + prompt), defence in depth, and it is language-independent.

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
- **`tools/browser/`** — `fetch.py` (`browser_fetch`: one-shot read of a
  CAPTCHA-protected page) and `search.py` (`browser_search`: run a query in the
  real browser). Playwright is optional and shared.

`tools/site_fingerprint.py` **combines every category package** into one list and
offers `detect(domain, html=None, category=None)`, `names()`, and
`engines_for_category()`. The `cms_info` tool uses it to fingerprint a site and
tell the agent *what kind* of site it is (category) and *how* to read it.

Adding a whole new category = create `tools/<cat>_engines/` with a `DETECTORS`
list + one line in `site_fingerprint.py`.

### `ui/` — the terminal interface

- `console.py` — one shared Rich `Console`.
- `theme.py` — grayscale base styles, mint/lavender accents, shared content
  widths, gradient helpers, and the `bar()` progress-bar helper.
- `widgets.py` — `AgentUI`: the animated status card. Chat shows the configured
  model from the first frame and keeps recent tool activity and token usage
  visible when a turn uses tools. Tool previews are presentation only; the
  model receives the sanitized result up to its per-tool cap.
- `bubbles.py` — equal-width, centered conversation panels. The user message is
  mint; the assistant reply is lavender and renders Markdown. Short panels
  animate in a terminal; long replies go straight to scrollback.
- `screens.py` — the responsive dashboard, chat header, status displays, and
  provider/language pickers. Shared page layout measures the content before
  centering it, so a long list can still scroll.
- `settings_flow.py` — the Settings screen (data-driven rows + a handler table).
- `help.py` / `reports.py` — the help screen and the saved-reports browser.
- `animations.py` — the boot splash uses the alternate screen so it leaves no
  frames in the menu's scrollback. Piped output skips the animations.

---

## The request loop in detail

```text
messages      = [system prompt with current local date, user question]
limit         = _round_limit(settings, mode)    # settings[round_limits] > default
total_tokens  = start_tokens                    # a chat carries its running total
for round_no in 1..(limit - 1):
    if total_tokens >= token_budget:
        break
    if total_tokens > 0.8*budget: nudge("budget almost spent, answer now")

    text, tool_calls, tokens = call_model(model_history(messages) + optional nudge)
    total_tokens += tokens
    if no tool_calls and text:
        return text
    if no tool_calls or total_tokens >= token_budget:
        break
    messages.append(assistant text + tool_calls)
    for call in tool_calls:
        messages.append(tool result = execute allowed call or report it unavailable)
    messages[:] = _trim_history(messages)        # in place; keeps tool pairing
# out of rounds/budget:
return call_model(model_history(messages) + final-answer instruction, allow_tools=False)
```

Two properties matter: the model can research as long as it needs up to the
ceiling, and it never returns empty — if the loop runs out, the app forces a
synthesis. The round ceiling is a **ceiling, not a target** (a greeting ends in
round 1), and the **token budget** is the cost-aware stop.

---


### `core/llm.py` — talking to the AI

- `call_model(settings, messages, system_prompt, mode=None)` — chooses OpenAI or
  Anthropic based on `provider_type`; `mode` limits the tool schemas sent.
- `call_openai()` / `call_anthropic()` — send the request, parse the reply and
  tool calls, return `(text, tool_calls, tokens)`.
- `estimate_tokens()` — rough token count (4 chars ≈ 1 token) when the provider
  does not report usage.

---

[← Previous: 07 Sites Languages Prompts](07-sites-languages-prompts.md) · [Documentation index](README.md) · [Next: Developer Guide →](09-developer-guide.md)
