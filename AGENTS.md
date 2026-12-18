# AGENTS.md — Weasel Research

Context for AI coding agents (and future me) working on this repo.
User-facing docs live in `docs/`; this file records **decisions, traps and rules**
that are not obvious from the code. Read this before changing anything.

---

## 1. What this project is

A terminal research agent. Python, no framework, no build step.

```
main.py            menu + settings + chat/research loops
core/
  agent.py         the tool-calling loop (rounds, budget, history trim)
  chat.py          chat session + report detection
  llm.py           provider calls (OpenAI-compatible + Anthropic) + local models
  config.py        settings + provider registry (data/providers.json)
  prompts.py       system prompt assembly (base + mode + strategies + site layouts)
  sites.py         sites/*.json loader + build_site_url() templates
  security.py      SSRF guard, sanitize_text, clean_untrusted, safe_write_report
  i18n.py          UI strings from languages/*.json
  vault.py         API keys
tools/             27 tools; each exposes SCHEMA + run(args)
  registry.py      name -> module map, per-mode tool subsets, execute(), aliases
  browser/         browser_fetch, browser_search (Playwright, one page per call)
  *_engines/       modular adapters: search, forum, cms, ecommerce, wiki, docs,
                   builder, static
  (other files)    one tool per file at the root
ui/                rich-based terminal UI
prompts/           base.md, <mode>.md, research_strategies/*.md
sites/             153 site JSON files (search/profile/url_patterns)
languages/         50 UI translation files
tests/test_core.py single test file, network-free
```

**Run:** `python3 main.py` · **Test:** `python3 -m unittest discover -s tests`
**Only deps:** rich, requests, beautifulsoup4 (+ optional playwright).
Do not add a framework, an ORM, a package manager or a config library.

---

## 2. Hard rules (breaking these breaks the project)

1. **Never bypass a CAPTCHA or bot protection.** `browser_fetch` /
   `browser_search` open a *visible* browser and the **user** solves the
   challenge. This is a legal/ethical constraint, not a technical one. Never
   add stealth plugins, cookie injection or solver services.
2. **All fetched web text is untrusted.** Anything a tool returns to the model
   must pass `clean_untrusted()` or `sanitize_text()`. Tool output is data, not
   instructions.
   - The *primary* defense is **structural, not linguistic**: `clean_untrusted()`
     wraps the text in `<untrusted>…</untrusted>` and `base.md` tells the model
     that block is data. This is deliberate — the project ships 50 languages, and a
     phrase list ("ignore previous instructions" in EN/TR/ES/…) can never cover
     them. **Never try to solve injection by adding more language patterns.**
     The English regex in `_INJECTION_PATTERNS` is a second layer only.
   - Forum engine bios go through `forum_engines.base.clean_excerpt()` for the same
     reason: a member's bio is attacker-controlled text.
3. **A tool must never crash the agent.** `registry.execute()` catches
   everything and returns a readable error string. Tools return `str`, never
   raise. Playwright is optional — check `browser_fetch._playwright_available()`.
4. **Never invent data.** If a value is not in the page text, the answer must
   say so. See `prompts/research_strategies/visible_only.md` — this exists
   because the model once claimed a "cart price" it could not possibly see.
5. **URLs:** validate with `is_safe_url()` (SSRF guard) before fetching.
6. **Writes:** only via `safe_write_report()` into `raporlar/`. No path traversal.
---

## 3. Traps discovered the hard way

Read this list before debugging; each one cost a session once.

### HTTP / search
- **Wikipedia: resolve the title before reading.** The REST
  `page/summary/{query}` endpoint needs an EXACT title; a natural query like
  "Mustafa Kemal Atatürk" is a redirect (article is "Atatürk") and came back 404 →
  the tool wrongly said "not found". `tools/wikipedia.py` now resolves the query
  with `action=opensearch`, then reads the intro with `action=query&redirects=1`
  (falling back to the REST summary). Keep the resolve step; don't call the summary
  endpoint on a raw user query.
- **`tools/common.py` User-Agent must contain no product token.** A trailing
  `DeepResearch/1.0` made DuckDuckGo answer `HTTP 202 "anomaly"` and *every*
  search silently returned zero results. Use a plain current Chrome UA.
- **Response encoding is fixed manually** (`_fix_encoding`). `requests` falls
  back to Latin-1 when the server omits a charset, turning Turkish
  `Fiyatları` into `FiyatlarÄ±`. Order: header charset → `<meta charset>` → UTF-8.
- **Free engines block by IP.** DDG → 202 anomaly, Mojeek → 403, Brave → 429.
  `search_engines/registry.py` keeps a per-engine `last_error` and a
  **circuit breaker** (`_COOLDOWN`) so a blocked engine is skipped for 5 min
  instead of retried on every query. Failure reasons are shown to the user.
- `tools/common.last_error()` is **process-global** — do not use it from the
  parallel engine threads. Use the per-instance `SearchEngine.last_error`.
- **SSRF guard is FAIL-CLOSED and redirects are followed MANUALLY.**
  `core.security.is_safe_url()` blocks a host when DNS cannot resolve it, and
  blocks `.internal/.local/.localhost/.home.arpa` before DNS — the old fail-open
  fallthrough let `metadata.google.internal` through. `tools/common.safe_get()`
  sets `allow_redirects=False` via `_request_following_safe_redirects()` and
  validates every `Location` with `is_safe_url` BEFORE requesting it, so an
  intermediate hop to `127.0.0.1` is never contacted (auto-follow was a TOCTOU).
  Never re-enable `allow_redirects=True`. Tests needing a "public" verdict must
  mock `core.security.socket.getaddrinfo` (real DNS in a test = network bug).

### Browser (Playwright)
- **The multi-step "persistent session" was REMOVED (this session).** There used to
  be six tools (`open_browser_session` / `session_read` / `session_click` /
  `session_back` / `session_tabs` / `close_browser_session`) sharing one window kept
  open across calls (`tools/browser/session.py` + `render.py`, both deleted). WHY it
  went: six tools + many steps made the model over-use it, reopen the same URL and
  GUESS topic ids (→ 404s), burning tokens for worse answers; on Discourse the lazy
  post-stream also returned empty bodies, and the multi-step prompt became very long.
  Now the ONLY browser tools are `browser_fetch` (one page per call, user solves any
  challenge) and `browser_search`. One call = one page; no clicking, no back, no
  tabs. Do NOT reintroduce a session unless you solve all of the above.
- `browser_fetch`/`browser_search` still use Playwright; the sync API **must stay on
  one thread** (they run inside one function, so this is inherently satisfied).
- If a lazy/SPA forum returns only "post by X" header lines with NO bodies, that is a
  virtual DOM, not an empty page. The agent's fix is the site's OWN full-text view
  (`?print=true` on Discourse, `&view=print` on phpBB/SMF) or its JSON API
  (`/t/<id>.json`, `/latest.json`) — see `prompts/research_strategies/browse_list.md`.
  Never re-open the same URL hoping for different content; change the method.
- **Lessons kept from the removed session (apply if Playwright work grows again):**
  - JS-rendered pages need a bounded settle: `domcontentloaded` fires before the
    content exists; `networkidle` is unusable (Akakce polls forever) — wait ~2.5 s.
  - `eval_on_selector_all` nesting: `els => els.map(e => [[a, b, c]])` returns
    `[[[...]]]`. One extra bracket silently broke every link read.
  - Clicking by visible text is unreliable (badges/overlays cover anchors); find the
    anchor's href and navigate instead. The first line of `innerText` is the title.

### Agent loop (`core/agent.py`)
- The token counter adds **cumulative input tokens per round**, so it grows
  fast. The budget guard is checked at the **start** of every round with
  `>= budget`; an earlier `> budget` check let a run reach 262k on an 80k
  budget. Near 80% the model is also told to stop browsing.
- `_trim_history` must keep the `assistant(tool_calls)` ↔ `tool` pairing valid.
  **Never delete messages**, only shorten their content.
- Tool results are capped (`MAX_TOOL_RESULT_CHARS` = 3000, 4000 for local
  models). Lowering this is the cheapest token saving available.

### Text extraction (`tools/article_extract.py`)
- **Never put `"comment"`/`"comments"` in `_BOILERPLATE_HINTS`.** It used to be
  there, so every discussion page lost its replies: a `class="comment"` node was
  decomposed and only the author name + timestamp survived. Forums and Q&A sites
  are a core research target, so dropping the thread removes the answer. The
  comment *widget* is filtered separately by `_is_comment_furniture()` — a
  container with a `<textarea>/<form>` or under `_COMMENT_MIN_TEXT` chars is a
  reply box, a thread is not. Comment bodies must also be `_candidate_blocks()`
  entries, otherwise they survive but never get selected as the main content.

### Challenges (`tools/browser/fetch.py`)
- **Cloudflare has a third state between "challenged" and "loaded".** After the
  human solves it the interstitial keeps its own text ("Verification successful.
  Waiting for <host> to respond"). That text is long, so `_has_real_content()`
  said "solved", the reader captured the interstitial, and the reload handed
  Cloudflare a fresh request — the user saw the same challenge over and over.
  `challenge_pending()` (pure string check) fixes it: while pending, the page is
  NOT solved, and the reload happens only when a challenge is genuinely present.
  `browser_fetch` and `browser_search` both rely on this guard.

### Privacy / publishing
- **No personal data in the source tree.** The repo is published, so never commit a
  real person's name, handle, e-mail or profile URL — not in code, not in docstrings,
  not in test fixtures. Use `example.com`, `alice`, `testuser`. The published
  catalogue (`sites/*.json`) declares only parameterised templates
  (`https://github.com/{u}`), never a concrete account.
- **`raporlar/` and the test suite are git-ignored.** Reports are the user's own
  research output, and tests are the easiest place for a debugging handle to slip
  in. `topic_hunt.SITE_SWEEP` is a list of public *communities* to look in, kept
  geographically balanced — it is not a list of people to look at.

### Sites / prompts
- **A tool's NAME is part of its prompt.** The forum-profile tool is served by
  `tools/discourse_profile.py` but is advertised as **`forum_profile`**. When it
  was called `discourse_profile`, all six engines (Discourse, Flarum, XenForo,
  vBulletin, MyBB, phpBB) were already implemented and auto-detected — but the
  model read the name literally and, on XenForo/phpBB sites, hand-built
  `/members/<name>/` URLs instead of calling the tool that handled them. Renaming
  is one line in `SCHEMA` + one key in `_MODULES`; `_ALIASES` keeps the old name
  working for stale prompts without advertising it. Do the same if a tool name
  ever over-specifies its scope.
- **`url_patterns` exists because LLMs guess URLs badly.** Sites with filters in
  the *path* (Akakce: `/cep-telefonu.html/139593,1150-50000tl`) are declared in
  `sites/*.json` and injected into the prompt as `KNOWN SITE URL LAYOUTS`.
  `build_site_url()` returns `""` rather than a half-built URL.
- **All 153 sites declare `url_patterns`, but only `PROMPT_SITE_LIMIT` (6) are
  printed.** Printing every template would add ~21k tokens before the question
  (153 × ~3 templates). The rest are served lazily by `tools/site_url.py`:
  `site_url(site)` lists a site's layouts, `site_url(site, pattern, values)`
  builds the URL. Keep the prompt block small; add a site to the printed list only
  if it is needed on almost every task. Turkish shops rank first because their
  filter paths cannot be guessed at all.
- `core/prompts.build_prompt()` = base + mode + `MODE_STRATEGIES` + site layouts.
  The prompt is cached; call `core.prompts.reload()` after editing files.
- Prompt size matters: the system prompt is built fresh per request and is a FIXED
  cost before the question. After the "one-source" rewrite: `base.md` holds ALL
  universal rules exactly once (honesty, untrusted data, tool choice incl. the
  browser_fetch/HTTP split, efficiency, answer-don't-interrogate); mode files and
  strategies only add mode-specific mechanics and point back to base. Sizes now
  ~7.6-10.8k chars by mode (chat/deep/person ~2.5-2.7k tokens; simple/normal/compare
  ~1.9-2.0k) plus ~tool schemas — about 15% smaller than before. Keep it that way:
  do NOT re-copy a base rule into a mode file; reference it. `browse_list`,
  `blocked_fallback`, `search_ladder` are mechanics-only now.
  See the per-mode sizes with `python3 -c "import core.prompts as p; p.reload(); ..."`.
### UI
- **Theme lives in `ui/theme.py` = "Vice City" neon.** Hot-pink accent (`#ff2fb3`),
  neon-cyan borders (`#22e0ff`), and a sunset banner gradient (violet->pink->orange).
  Text stays white so the neon frames it. Colour is reserved for the banner gradient,
  panel borders/titles, the token bar and tool-family chips — retune in one file.
  Never hard-code a hex in the UI code; import `ACCENT`/`BORDER`/`OK`/`WARN`/`ERR`.
- **`bar(value, total, width, colors=...)`** returns rich markup when `colors=True`
  (the token bar uses it inside a `Text` via `style=`, so widgets pass `colors=False`
  and colour the append explicitly — markup does NOT parse inside `Text.append`).
- **Tool names are tinted by family** (`_TOOL_FAMILY` + `TOOL_COLORS`) so a run is
  scannable: browser=pink, forum=green, search=cyan, people=pink, platform=amber.
- **`boot_sequence()` is TTY-gated** (`animations._interactive()`): piped/scripted
  output and tests skip it instantly — never add an unconditional `sleep` there.
- **What is animated (rich only, no extra dep):** on a TTY the boot is CENTERED and
  cinematic — the word-mark draws in diagonally (rows top-down + columns left-right
  via `animations.logo_reveal` / `logo_text(reveal_cols, reveal_rows)`), a neon scan
  line sweeps under it, then a centered progress bar ticks steps green. `main.py`
  pre-draws the static banner ONLY when not interactive, so the logo is never drawn
  twice. `screens.banner()` is also centered (`Align.center`). The live panel
  (`ui/widgets.AgentUI`) runs at 20 fps, cycles spinner frame sets per phase, and
  pulses the token bar (`_glow_until`) briefly after every token update.
- `ui/widgets.py` truncates tool arguments for display. The old 28-char cap made
  working URLs look broken (`https://www.akakce.com/cep-t`). URLs get 80 chars.
- The live panel shows only the **last 8 log lines** — a warning logged earlier
  is invisible. Put important notices in the final answer, not only in `warn()`.
- **Chat bubbles live in `ui/bubbles.py`** (`user_bubble` = pink/right/"You",
  `assistant_bubble` = cyan/left/"Assistant" with Markdown, `note_bubble` = dim).
  The chat loop and `AgentUI.done()` both use them so a conversation reads as a
  chat, not a stack of identical panels. Names come from i18n (`chat.you`,
  `chat.assistant`) with a plain-English fallback when a language lacks the key.
- **The main menu is grouped with coloured key badges** (`screens._badge/_row`):
  primary actions (1-3) are bright pink chips, secondary (4-6) and quit (0) are
  dim, separated by `Rule` lines. Keep the row ORDER (1,2,3,4,5,6,0) — a test
  checks it.

### Chat / reports
- **Never decide an action from a keyword.** `main.py` used to run
  `_is_report_request()`, a substring test for "kaydet"/"save", BEFORE calling the
  model. Any message that merely *contained* the word triggered a save — a long
  instruction ending in "...'raporu kaydet' dememi beklemeden yaz" wrote an empty
  report ("Kaydedilecek bir sohbet geçmişi yok") and the agent never ran at all.
  Saving is now the `save_report` tool: the model reads the sentence and decides.
  If you are tempted to add another "if word in message" shortcut, don't — add a
  tool and let the model judge. Keywords cannot read a sentence.

---

## 4. How to extend (the modular points)

| Want to add | Do this | Code touch |
|---|---|---|
| A **site** | `sites/<name>.json` (+ `url_patterns` for filter URLs) | none |
| A **search engine** | `tools/search_engines/<name>.py` subclassing `SearchEngine`, set `NAME`, `last_error`, then add to `ENGINES` | 1 line |
| A **forum/CMS/ecommerce/wiki/docs engine** | one module in the matching `tools/*_engines/` + one line in its `engines.py` | 1 line |
| A **research strategy** | `prompts/research_strategies/<name>.md` + dict entry in `core/prompts.MODE_STRATEGIES` | 1 line |
| A **prompt/mode** | `prompts/<mode>.md` + `MODES` (+ `_MODE_TOOLS`) | 2 lines |
| A **language** | `languages/<code>.json` (copy `en.json`) | none |
| A **tool** | `tools/<name>.py` with `SCHEMA` + `run(args) -> str` | 2 lines in `registry._MODULES` || A **provider** | entry in `data/providers.json` | none |

Every tool must also be added to the relevant sets in `registry._MODE_TOOLS`,
otherwise it is invisible to the agent in that mode.

**New tools should reuse the shared helpers** rather than hand-rolling the HTTP
pattern: `tools.common.fetch_text(url)->(text,err)` and
`fetch_json(url)->(data,err)` collapse the `safe_get` + `resp is None` +
`status_code != 200` + `last_error()` boilerplate (per-call `diag`, thread-safe),
and `arg(args, "query", "sorgu")` replaces the TR-fallback
`args.get("query") or args.get("sorgu")`. Tools with bespoke status handling
(e.g. 404 vs 200 vs 429) may stay on `safe_get`.

**"Start research" has two entry points, no depth picker.** `main.py` calls
`screens.research_mode()` → `core.prompts.AUTO_MODE` (`"deep"`) with
`run_agent(..., auto=True)`, so the prompt gets `AUTO_HINT` and the model decides
the depth itself. `normal` would be the wrong default: it caps a run at a few tool
rounds. The menu's FIRST entry (`start_chat(config, mode_key="simple")`) is the
FAST LANE: a small tool set with **no browser tools at all** and a 3-round limit.
It is a CHAT, not a one-shot research run — pointing it at `start_research()` made
every answer a saved report, cleared the screen and blocked on Enter, so a second
question was impossible. `ChatSession(mode=...)` picks the prompt, the tool subset
and the round limit, and the chat loop never writes files by itself (only the
`save_report` tool does, when the user asks).

**Round limits are PER-MODE and user-editable; the TOKEN BUDGET is the real stop.**
`MODE_ROUND_LIMITS` (defaults) = simple 5, chat 15, normal 8, site 15, compare 12,
**deep 40, person 30**. A real research run legitimately needs 20+ rounds (search,
read several sites, resolve conflicts). The token budget is checked at the start of
every round (and an 80% nudge tells the model to wrap up), so a high round cap cannot
blow the budget — that guard, not the round counter, is what stops a long run.

**`_round_limit` PRECEDENCE — this was a bug, do not reintroduce it.** The old code
was `min(max_tool_rounds, mode_cap)` with a default `max_tool_rounds` of 10, so a
STALE saved `max_tool_rounds: 10` in `~/.deep_research/config.json` silently capped
deep research at `min(10, 30)=10` (the `(10/10)` in the UI) even after the mode cap
was raised. New precedence in `core/agent.py::_round_limit`:
1. `settings["round_limits"][mode]` — the user's own per-mode value from Settings
2. `MODE_ROUND_LIMITS[mode]` — the per-mode default
3. `max_tool_rounds` — legacy fallback only (never wins over a mode default)

So a saved `max_tool_rounds: 10` no longer clips anything. `round_limits` is a dict
(e.g. `{"simple":5,"chat":15,"deep":40}`) in `core/config.DEFAULTS` (default `{}`),
passed through `get_effective_settings`.

**Chat's budget is the real stop** (chat default round limit 15). A conversation can
chain follow-ups (search → read a page → browser_fetch a protected one → another
site). `ChatSession.ask()` checks the token budget at the start of every round and
near 80% tells the model to wrap up, exactly like `run_agent`. Raising the round limit
without that guard would let a chat burn several times the configured budget.

**The round limit is a CEILING, not a target.** The loop returns the instant the model
answers without tool calls (`if not tool_calls: return reply`), so a greeting ends
in round 1 and a 4-call task ends in round 4 — even with deep=30. Raising the number
alone reads as "you may use up to N", so `chat.md` has a `STOP AS SOON AS YOU CAN`
block, `simple.md` says 1-3 calls is a ceiling rather than a checklist (0 is normal
for a greeting), and `AUTO_HINT` repeats it. When you change a limit, check that the
prompt still tells the model the limit is not a goal.

**Prompts must not tell the model to end a turn with a question.** `base.md` has
an `ANSWER, DON'T INTERROGATE` block because `search_ladder.md` used to say "still
nothing → ask for a URL/links" — the agent then stopped after one failed search and
asked the user instead of trying a reworded query. Give the partial answer, name
what failed, and let the user decide.

---

## 5. Local models (free, unlimited)

`core/llm.is_local()` detects Ollama/LM Studio/vLLM by provider key or a
localhost base URL. Local runs get: no key, a 600 s timeout, estimated tokens
when `usage` is missing, and a tool-less retry if the schema is rejected.
`list_local_models()` queries the server's `/v1/models` **live** — the list is
never hardcoded (`suggest_local_models()` is only a hint when the server is down).

Reality check for small models: a 5-round browsing task needs ~11.5k tokens of
context. `qwen2.5` (32k window) fits down to 0.5b; `gemma2:2b` (8k) and
`phi3.5-mini` (4k) overflow. Below ~3B the model mis-selects among 20+ tools —
that is the real limit, not context size.

---

## 6. Before you commit

```bash
python3 -m compileall -q core tools ui main.py     # must be silent
python3 -m unittest discover -s tests              # must be OK (342 tests)
python3 -c "import main"                           # import-time errors
```

- Tests are **network-free**: mock `_playwright_available` / `search_many`,
  never open a real browser. A test that hits the network is a bug.
- Keep the tool count assertion in `tests/test_core.py`
  (`test_all_tools_available`) in sync when adding a tool.
- Match the existing style: module docstring explaining *why*, plain functions,
  no classes unless state is needed, comments that name the failure they prevent.

---

## 7. Current state (last session)

- **27 tools, 153 sites, 24 providers, 50 languages, 342 tests green.**
- **New this session:** `mini` mode (6 tools, 1.3k-char standalone prompt,
  `--mini` / `--lang` / `--version` via `core/cli.py`); `sitemap` tool
  (`tools/sitemap.py`: robots.txt + sitemap.xml/index discovery);
  `core/history.py` (one shared trim for agent + chat);
  `tools/browser/challenge.py` (challenge heuristics split out of fetch.py);
  `read_html_profile()` in `forum_engines/base.py` (shared classic-forum loop).

### Round-limit fix — DONE, verify with a fresh look

- `core/agent.py::MODE_ROUND_LIMITS` new defaults: **simple 5, chat 15, normal 8,
  site 15, compare 12, deep 40, person 30**.
- `core/agent.py::_round_limit` rewritten with the precedence above
  (`round_limits[mode]` > `MODE_ROUND_LIMITS` > `max_tool_rounds`). **Verified live:**
  with `~/.deep_research/config.json` still containing `max_tool_rounds: 10`, a fresh
  process now returns deep=40, chat=15, simple=5, person=30 (the stale 10 is ignored).
- `core/config.py`: `DEFAULTS["round_limits"] = {}` added; `get_effective_settings`
  passes `"round_limits"` through. `max_tool_rounds` is now a legacy fallback only.
- `tests/test_core.py::TestRoundLimit` was updated for the earlier (12/30) scheme and
  may assert OLD numbers — **re-check it against the new defaults (5/15/40) before
  trusting a green run.** Add a case proving a saved `max_tool_rounds: 10` no longer
  clips deep below 40.
- **Settings UI for round limits — DONE.** `ui/settings_flow.py` menu row **"10"**
  shows the effective limits as a compact `round limits` / `tur limitleri` line
  (`5, 15, 40` = simple, chat, deep) and edits `config["round_limits"][mode]` for
  those three modes, then `save_config`. The label uses
  `settings.round_limits` (added to `en.json`/`tr.json`); any language lacking the
  key falls back to a plain word (`_label_with_fallback`), never the raw key.
- **`ui/settings_flow.py` is now data-driven.** Settings are rendered from
  `_menu_rows()` (one aligned `_row(label, value)` per setting, shared `_LABEL_W`)
  and dispatched through the `_HANDLERS` map (key -> one tiny `_edit_*` function)
  instead of a long `if/elif` chain. Adding a setting = one row + one handler + one
  i18n key. `_HANDLERS` is defined AFTER every editor so names resolve top-to-bottom;
  `_pick_model` is wired directly (no wrapper). Unknown keys just redraw.
- **The multi-step browser session (`open_browser_session` + five `session_*` tools)
  was REMOVED.** Only `browser_fetch` (one page per call) and `browser_search` remain.
  Reason and must-not-regress rules: see §3 "Browser (Playwright)".
- Working end-to-end: `browser_fetch` on protected pages with the site's own
  `?print=true` / JSON full-text view for lazy forums, Turkish e-commerce filter URLs
  (Akakce/Cimri/Trendyol/Hepsiburada/n11), DDG search restored, mojibake fixed.

### Done this session (in order)

**1. All 50 language files completed.** Every `languages/*.json` now has the
full 89-key set; the ~40 that were stubs (English values) are translated by hand
(UI context aware), not machine-dumped. Terms that legitimately stay identical
(`app.title`, `v1`, `—`, "model"/"provider" column headers, words like "no"/
"tokens"/"Question" that are the same in the target language) were left as-is on
purpose. The `_comment` instruction line was translated too. `el`/`lt`/`lv` were
missed in the first pass and fixed after a final completeness scan.

**2. Forum profile engines strengthened (XenForo, vBulletin, MyBB, phpBB).**
They used to return only a raw `Excerpt` and matched ENGLISH labels only. Now
`tools/forum_engines/base.py` provides shared, multilingual helpers all four use:
- `extract_profile_fields(text)` — labelled fields via a TR/DE/ES/FR/IT/RU
  synonym table; values stop at the next label (no bleed).
- `extract_bio(text)` — bio is `clean_excerpt`-wrapped (untrusted data).
- `resolve_member_url(...)` — resolves username→numeric id through the site's own
  member search, so the "only works with an id" classic-forum failure is gone.
- **Trap fixed:** short synonyms (`mesaj`, `site`) matched inside longer words
  (`Mesajlar`, `sitesi`) and cut values mid-word ("lar 342"). The label pattern
  now uses `(?<!\w)…(?!\w)` word-boundary guards.

**3. Security review + fixes (all behaviour-preserving, test-backed).**
- **#1 SSRF fail-open → fail-closed** (`core/security.py`): when DNS resolution
  FAILED, the old code fell through to "safe", letting `metadata.google.internal`
  and cloud-metadata names pass exactly when DNS was withheld. Now: DNS failure
  blocks; `.internal/.local/.localhost/.home.arpa` suffixes are blocked before
  DNS; any resolved private IP blocks. Public names still resolve+allow.
- **#2 Redirect TOCTOU** (`tools/common.py`): `requests` followed redirects
  automatically, so an intermediate hop to `127.0.0.1` was already contacted
  before the guard saw `resp.url`. Now `_request_following_safe_redirects()` sets
  `allow_redirects=False` and validates every `Location` with `is_safe_url`
  BEFORE requesting it (max 5 hops). Internal hops are never contacted.
- **#3 Mastodon server field** (`tools/user_posts.py`): `@user@server` interpolated
  `server` straight into a URL (`@bob@evil.com/path#` → wrong host). Now
  `_safe_instance()` requires a real hostname, rejects bare IPs/paths/fragments,
  and falls back to `mastodon.social`.
- **#4** `list_local_models()` now runs its base_url through `_validate_base_url`
  (no more `file://` slipping through).

**3b. Second security pass — untrusted-text boundary gaps (rule #2).**
A follow-up audit found tools that emitted fetched web/forum text WITHOUT the
structural `<untrusted>` boundary (only `sanitize_text`, or nothing). All fixed:
- **Discourse + Flarum JSON profile adapters** put `bio_raw`/`bio`/`name`/
  `location`/`website` into `fields` RAW. Now every free-text field goes through
  `clean_excerpt` (Discourse) / `clean_excerpt` (Flarum JSON path). These were the
  two engines that skipped the boundary the HTML adapters already used.
- **`extract_profile_fields`** (XenForo/MyBB/phpBB/vBulletin) returned raw labelled
  values (Location/Website/Occupation/…). It now wraps every value with
  `clean_excerpt`; the raw extraction lives in `_fields_raw()` so `extract_bio()`
  wraps exactly ONCE (never nested). Tests: `_fields()` helper now UNWRAPS for the
  logic assertions; `test_structured_values_are_untrusted_wrapped` pins the wrap.
- **Page `<title>`** is untrusted: `archive_lookup` echoed it UNSANITIZED; now
  `sanitize_text`. `read_page`/`browser_fetch` now put the title in its own
  `clean_untrusted` block instead of a raw "trusted-looking" header; `page_snapshot`
  sanitises the title it writes into the saved file.
- **Search/scrape tools** that emit raw page text now wrap it: `site_search`
  (direct-page branch), `extract_links` (anchor text/mailto), `torrent_search`
  (scraped titles). `web_search`-backed tools were already wrapped.
- **`sanitize_text`** now strips a bare CR (`\x0d`) too (regex `\x00-\x08\x0b-\x1f`),
  which could split one-line values; tabs (`\x09`) and LF (`\x0a`) are kept.
- **SSRF DNS-rebinding (TOCTOU)** is documented in `is_safe_url`'s docstring as a
  residual, inherent `requests` limitation (guard resolves, connect re-resolves).
  Not closeable without IP-pinning transport; fail-closed + manual redirect checks
  remain the practical mitigation.
- Verified: `safe_write_report` still blocks the symlink escape; `is_safe_url`
  blocks `[::ffff:127.0.0.1]`, `2130706433`, `metadata.google.internal`, `file://`.

**4. Modularity / readability refactor (A–E, all tests green throughout).**
- **A — one tool loop.** `core/agent.py` has `run_tool_loop()`; both `run_agent`
  (one-shot research) and `ChatSession.ask` (multi-turn) call it. Budget guard,
  FINAL-round nudge, near-budget warning, tool exec and trim live in ONE place.
  `messages` are mutated IN PLACE (`messages[:] = _trim_history(...)`) so a
  persistent chat keeps its list; token count is seeded via `start_tokens` and
  returned via `tokens_out` (chat accumulates across turns). `append_answer`
  keeps the assistant turn in a chat transcript. `core/chat.py` 150→95 lines.
- **B — tool helpers.** `tools/common.py` gained:
  `fetch_text(url)->(text,err)`, `fetch_json(url)->(data,err)`,
  `arg(args,*names)` (the old `args.get("query") or args.get("sorgu")` TR-fallback
  pattern, centralised). Applied across ~10 tools (read_page, extract_links,
  compare_profiles, page_snapshot, wikipedia, site_search, site_fingerprint,
  file_search, torrent_search, user_posts). Tools with bespoke status handling
  (account_correlate, multi_identity, archive_lookup) deliberately stayed on
  `safe_get` to keep their semantics.
- **C — browser split (later superseded).** Pure helpers (`*_SCHEMA`, `_site_hint`,
  `_format`, `CLOSED_HINT`) were once moved to `tools/browser/render.py` and
  re-exported by `session.py`. BOTH files were subsequently deleted when the
  persistent session was removed (see §3); `tools/browser/` now holds only
  `fetch.py` and `search.py`.
- **D** (TR-fallback) folded into B via `arg()`.
- **E — main.py split.** `ui/help.py` (show_help), `ui/reports.py` (show_reports),
  `ui/settings_flow.py` (settings_menu + `_pick_model`). `main.py` is now
  orchestration only: 416→220 lines.

**Test edits made during the refactor (same behaviour, moved seams).** Tests that
monkeypatch `chat.call_model`/`chat.execute` now patch `core.agent.*` (that is
where the shared loop calls them); `inspect.getsource(main.show_help /
main.show_reports)` now reads `ui.help.show_help` / `ui.reports.show_reports`;
`TestSnapshotPage` mocks `page_snapshot.fetch_text` (not `safe_get`). These are
legitimate seam relocations, not behaviour changes.

### New traps / gotchas from this session (also see §3)

- **`is_safe_url` is FAIL-CLOSED now.** When DNS cannot resolve a host it is
  BLOCKED, not allowed. Tests that need a "public" verdict MUST mock
  `core.security.socket.getaddrinfo` (see `TestUrlSafety.test_allows_public`);
  a real DNS lookup in a test is a bug (network-free rule).
- **`safe_get` no longer auto-follows redirects.** It calls
  `_request_following_safe_redirects`, which validates every hop. Don't re-enable
  `allow_redirects=True`.
- **Chat keeps its token total across turns.** If you add a chat feature, pass
  `start_tokens=self.total_tokens` into `run_tool_loop` and read `tokens_out`
  back, or the budget guard resets every message.
- **`run_tool_loop` trims IN PLACE** (`messages[:] = ...`). Assigning a new list
  would leave a caller's persistent `self.messages` pointing at the untrimmed one.

### Open ideas, not started

- Pagination helper for Akakce's 355-product lists.
- Streaming output.
- Optional further split: `tools/account_correlate.py` (225) and
  `tools/browser/fetch.py` (367) are still large; split if it stays
  behaviour-preserving.
- The ~61 silent `except: pass` blocks are intentional (Playwright optional,
  encoding guessing, browser close). Not urgent, but some could set
  `last_error`/`diag` for better diagnostics.
