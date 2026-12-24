# Chapter 9 — Developer Guide

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter shows how to **extend** Weasel Research. Everything here is
optional; the app works without it. We go from the easiest changes to the most
involved.

---

## Before you start

- You should have read [Chapter 8 — Architecture](08-architecture.md).
- Run the tests to confirm a clean baseline:

  ```bash
  python3 -m unittest discover -s tests -v
  ```

---

## 1. Add a tool (Python)

A tool is a Python file with a `SCHEMA` (what the model sees) and a `run(args)`
function (what runs).

### Step 1 — create the file

Create `tools/hello.py`:

```python
# tools/hello.py - a tiny example tool
from core.security import sanitize_text
from tools.common import safe_get, last_error

SCHEMA = {
    "type": "function",
    "function": {
        "name": "hello",
        "description": "Return a greeting for a name (example tool).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Who to greet"},
            },
            "required": ["name"],
        },
    },
}


def run(args: dict) -> str:
    name = str(args.get("name", "")).strip()
    if not name:
        return "Name is empty."
    return f"Hello, {name}!"
```

### Step 2 — register it

Open `tools/registry.py` and add two lines:

```python
from tools import (
    ...,
    hello,            # 1) import it
)

_MODULES = {
    ...,
    "hello": hello,   # 2) map a name to it
}
```

### Step 3 — test it

```python
python3 -c "from tools.registry import execute; print(execute('hello', {'name': 'World'}))"
```

You should see `Hello, World!`. The next time the agent runs, it can call `hello`.

### Rules for good tools

- **Always return a string.** That string is what the model sees.
- **Never crash.** Wrap risky work in `try/except` and return a short reason.
- **Say why on failure.** Use `last_error()` (or a per-call `diag={}` dict in
  threads) from `common.py` so the reason (timeout, HTTP 403, ...) is visible.
- **Use `safe_get()`** for HTTP (SSRF protection, manual safe redirects, retries).
  Better still, the helpers `fetch_text()` / `fetch_json()` and `arg()` cut the
  boilerplate.
- **Treat fetched text as untrusted (rule #2).** Use `clean_untrusted()` for the
  structural `<untrusted>` boundary around page text, titles, forum bios, and
  search snippets. `sanitize_text()` only cleans and caps text; it does not mark
  where external data begins. See `web_search`, `read_page`, and `file_search`.
- **Validate user URLs** with `is_safe_url()` before fetching (the guard is
  fail-closed; never re-enable `allow_redirects=True`).
- **Keep it focused.** One tool = one job.
- **Cap output size.** Use `sanitize_text(..., max_len)` / `clean_untrusted(...)`
  so you do not flood the model with tokens.
- **Register the tool in the right mode sets.** Add it to `_MODULES` (and the
  relevant `_MODE_TOOLS` sets) in `tools/registry.py`, otherwise the agent cannot
  see it in that mode.

---

## 2. Add a site module (no code)

See [Chapter 7 — Sites](07-sites-languages-prompts.md). In short:

1. Create `sites/mysite.json`.
2. Fill `name`, `domain`, `search` (`{q}`), `profile` (`{u}`), and `tags`.
3. `list_sites` and `search_site` pick it up automatically. `forum_search` uses
   the `forum` tag; `multi_identity` uses the `platform` tag and `profile` field.

### 2a. Declare URL templates for a site with a tricky URL layout

Some sites encode their filters in the **path**, not a query string (e.g. Akakce:
`/cep-telefonu.html/139593,1150-50000tl` = phones, brand 139593, 1150–50000 TL).
Handing that to an LLM tends to produce half-guessed URLs, so declare templates in
the JSON and let the agent fill them:

```json
{
  "name": "Akakce",
  "domain": "akakce.com",
  "search": "https://www.akakce.com/arama/?q={q}",
  "tags": ["shopping", "price_compare", "tr"],
  "url_patterns": {
    "category_with_filters": "https://www.akakce.com/{category}.html/{brand_id},{min_price}-{max_price}tl",
    "category_filters_sorted": "https://www.akakce.com/{category}.html/{brand_id},{min_price}-{max_price}tl?sort={sort}",
    "search": "https://www.akakce.com/arama/?q={q}"
  },
  "examples": {"samsung_phones_under_50000": "https://www.akakce.com/cep-telefonu.html/139593,1150-50000tl"},
  "warnings": ["Cart/discount prices are NOT in the text layer."]
}
```

- `build_site_url("akakce", "category_with_filters", category="cep-telefonu",
  brand_id="139593", min_price="1150", max_price="50000")` → the concrete URL
  (an unfilled placeholder or unknown site returns `""`, never a broken URL).
- Every site that declares `url_patterns` is appended to the system prompt as a
  short **KNOWN SITE URL LAYOUTS** block (`core/prompts.py::_site_help`), so the
  agent builds the right URL instead of clicking filters by hand.
- `notes` and `warnings` are shown to the agent too — use them for facts it must
  not get wrong (e.g. "cards are rendered by JavaScript, read with the browser
  session"; "checkout price is invisible").

---

## 2b. Add a forum engine (one small file)

The agent reads forum profiles through **modular engine adapters** in
`tools/forum_engines/`. Each forum software is one file. The registry
auto-detects which software a site runs (`forum_info` tool) and reads the
profile with the matching adapter — so the agent never needs to hard-code a site.

Currently supported: **Discourse**, **Flarum**, **XenForo**, **vBulletin**,
**MyBB**, **phpBB**.

### To add a new forum engine

1. Create `tools/forum_engines/myengine.py`:

```python
from tools.common import safe_get, html_to_text
from tools.forum_engines.base import ForumEngine, profile_result, BROWSER_HEADERS

class MyEngine(ForumEngine):
    NAME = "MyEngine"
    SIGNATURES = ("myengine", "powered by myengine")   # substrings in the home HTML

    def profile(self, domain: str, username: str) -> dict:
        base = self.base(domain)
        url = f"{base}/user/{username}"
        resp = safe_get(url, headers=BROWSER_HEADERS)
        if resp is None or resp.status_code != 200:
            return profile_result(False, self.NAME, url=url, note="HTTP blocked")
        title, text = html_to_text(resp.text)
        return profile_result(True, self.NAME, title=title,
                              fields={"Excerpt": " ".join(text.split())[:1000]},
                              url=url)
```

2. Register it in `tools/forum_engines/registry.py`:

```python
from tools.forum_engines.myengine import MyEngine

ENGINES = [
    DiscourseEngine(),
    FlarumEngine(),
    XenForoEngine(),
    VBulletinEngine(),
    MyBBEngine(),
    PhpBBEngine(),
    MyEngine(),          # <-- add your adapter
]
```

3. Done. `forum_info` now recognises it, and `forum_profile` will use it
   (auto-detected, with fallbacks to the other engines).

> [!TIP]
> The adapter contract is tiny: set `NAME`, list `SIGNATURES`, and implement
> `profile(domain, username)` returning a `profile_result(...)` dict. Optional:
> override `search(domain, query)` if the forum has a searchable endpoint.

---

## 2c. Add a platform detector (modular by category)

`cms_info` fingerprints a site's platform and its *kind* (category). Detectors
are grouped **one package per category** under `tools/`, each with a `DETECTORS`
list, all sharing `tools/_engine_base.py`:

- `tools/wiki_engines/` (wiki), `tools/docs_engines/` (docs),
  `tools/cms_engines/` (cms), `tools/ecommerce_engines/` (ecommerce),
  `tools/builder_engines/` (builder), `tools/static_engines/` (static).

`tools/site_fingerprint.py` combines them all for `cms_info`.

### Add a platform to an existing category

1. Create the module, e.g. `tools/wiki_engines/xtools.py`:

```python
from tools._engine_base import CmsEngine

class XTools(CmsEngine):
    NAME = "XWiki"                                   # display name
    CATEGORY = "wiki"                                # must match the package
    SIGNATURES = ("xwiki", "/bin/view")              # lowercase substrings
    PATTERNS = (r'<meta[^>]+generator[^>]+xwiki',)   # optional regexes
    API = "REST: /rest/wikis/<w>/search?q=<q>"
    NOTES = "Enterprise wiki. REST search endpoint."
```

2. Add an instance to that package's `__init__.py`:

```python
from tools.wiki_engines.xtools import XTools
DETECTORS = [MediaWiki(), Confluence(), DokuWiki(), XTools()]
```

3. Done — `cms_info(domain, category="wiki")` now includes it.

### Add a whole new category (e.g. "forums2", "blogs")

1. Create `tools/<cat>_engines/__init__.py` that exposes `DETECTORS = [...]`.
2. Import it in `tools/site_fingerprint.py`:

```python
from tools.<cat>_engines import DETECTORS as CAT_DETECTORS
ALL_DETECTORS = (... + CAT_DETECTORS)
```

3. (Optional) add the category name to `CATEGORIES` in `tools/_engine_base.py`.

---

## 2d. Add a research strategy (no code — just a prompt file)

Research strategies are short Markdown "how to reason" guides in
`prompts/research_strategies/`. They are appended to a mode's system prompt by
`core/prompts.py` (`MODE_STRATEGIES`). This is how the agent gets smarter without
touching tool code.

To add one:

1. Create `prompts/research_strategies/mystrategy.md`, e.g.:

```text
STRATEGY: ASSUME NOTHING ABOUT DATES
If a page shows future dates or impossible times, flag it and do not trust
the ordering. Cross-check with archive_lookup before citing timestamps.
```

2. Add its stem to the modes that should use it in `core/prompts.py`:

```python
MODE_STRATEGIES = {
    "person": ["pivot", "cross_source", "blocked_fallback", "evidence", "mystrategy"],
    "deep":   [..., "mystrategy"],
}
```

3. Done — `build_prompt(mode)` now includes it. Reuse existing strategies
   (`pivot`, `cross_source`, `blocked_fallback`, `evidence`) as templates.

> [!TIP]
> Keep each strategy short and imperative. Too much text wastes tokens and dilutes
> focus — the project values small, focused files over big ones. Strategies are
> prepended on EVERY request of a mode, so a bloated strategy costs tokens on every
> turn. Aim for a few lines each; put detail in tool descriptions/docs instead.

---

## 2e. Add a search engine (one small file)

`web_search` is backed by `tools/search_engines/` — one module per free backend.
The registry runs them in parallel for `engine="auto"` and merges hits.

To add an engine:

1. Create `tools/search_engines/myengine.py`:

```python
from bs4 import BeautifulSoup
from tools.common import safe_get
from tools.search_engines.base import SearchEngine

class MyEngine(SearchEngine):
    NAME = "myengine"

    def search(self, query: str, count: int = 5) -> list:
        out = []
        try:
            resp = safe_get(f"https://example.org/search?q={query}")
            if resp is not None and resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                for a in soup.select("a.result")[:count]:
                    out.append(self.result(a.get_text(strip=True), a.get("href", "")))
        except Exception:
            pass            # NEVER raise — return [] on failure
        return out
```

2. Register it in `tools/search_engines/registry.py` `ENGINES` list:

```python
from tools.search_engines.myengine import MyEngine
ENGINES = [DuckDuckGo(), Bing(), MyEngine()]
```

3. Done. `web_search(engine="myengine")` works, and `auto` includes it.

> [!TIP]
> Free engines get bot-blocked. Detect the "blocked"/"anomaly"/CAPTCHA page and
> return `[]` (see DuckDuckGo `_blocked`), so the registry falls through to the
> next engine instead of returning garbage.

---

## 3. Add a language (no code)

See [Chapter 7 — Languages](07-sites-languages-prompts.md). In short:

1. Copy `languages/en.json` to `languages/<code>.json`.
2. Translate the values; set `_meta` (native, name, agents, rtl).
3. Done — it appears in the language picker.

---

## 4. Add a provider (no code)

See [Chapter 5 — Providers](05-providers.md). In short:

1. Open `data/providers.json`.
2. Add an entry under `providers`:

```json
"my_provider": {
  "name": "My Provider",
  "base_url": "https://api.example.com/v1",
  "model": "my-model",
  "type": "openai",
  "key_name": "my_provider_api_key",
  "needs_key": true,
  "note": "Optional note"
}
```

3. Choose it in Settings → provider. It appears in the list automatically.

Use `"type": "openai"` for any OpenAI-compatible API, and `"type": "anthropic"`
only for Claude-style APIs.


---

## 5. Add a mode (small code + prompt file)

A mode = a prompt file + an entry in two lists.

1. Create `prompts/mymode.md` (English), e.g.:

   ```text
   TASK MODE: MY MODE
   Describe what the agent should do, step by step.
   OUTPUT FORMAT:
   ## Something
   ## Sources
   ```

2. Add `"mymode"` to `MODES` in `core/prompts.py`.
3. Add the mode to the relevant sets in `registry._MODE_TOOLS` (`tools/registry.py`),
   otherwise no tool is visible to the agent in that mode.
4. Add a display name for the mode to the language files under the key
   `"mode.mymode"` (e.g. in `languages/en.json`).

The mode is now selectable programmatically (`ChatSession(settings, mode="mymode")`,
`run_agent(settings, mode_key="mymode", question="...")`) and uses your prompt. There is **no
mode picker in the main menu** — the menu exposes only `simple` (1), `deep` (2)
and `chat` (3); `mini` is also available through `--mini`.

---

## 5b. Add a Settings row (data-driven)

`ui/settings_flow.py` is data-driven, so a new setting is three small edits:

1. **Row**: add a `(key, label, value)` entry to `_menu_rows()`. The settings
   table aligns those columns and wraps values as needed.
2. **Editor**: write a tiny `_edit_<setting>(config, s, lang)` that changes one key
   of `config` (reuse `_ask_int` / `_ask_float` for numeric input).
3. **Dispatch**: map the menu key to your editor in the `_HANDLERS` table.

If you add a user-facing label, add an i18n key. Languages that lack the key fall
back to a plain TR/EN word via `_label_with_fallback()` (never the raw key). The
defaults live in `core/config.DEFAULTS`; `get_effective_settings()` passes them
through to the rest of the app.

---

## 6. Edit prompts

Prompts are plain Markdown in `prompts/`. Keep the `base.md` rules (especially
the prompt-injection defense) and the structure. Prompts are cached at runtime;
restart the app after editing, or call `core.prompts.reload()` in a script.

---

## 7. Writing tests

Tests use Python's built-in `unittest` (no extra library needed). They live in
`tests/`.

Run all tests:

```bash
python3 -m unittest discover -s tests -v
```

Run one file:

```bash
python3 -m unittest discover -s tests -p test_core.py -v
```

### What is already covered

`tests/test_core.py` covers, among other things:

- `is_safe_url` (blocks localhost/private/bad schemes and internal names; allows
  public — DNS is mocked so no real lookup happens).
- Report filename collisions and interrupted atomic settings-file writes.
- `clean_untrusted` / `sanitize_text` (control-char stripping, `<untrusted>` wrap,
  injection-phrase masking).
- Forum profile extraction: multilingual labels, no value bleed across labels,
  bio wrapped exactly once, and structured fields wrapped as untrusted.
- `_trim_history` and `model_history` (keep tool pairs intact, compact evidence,
  and limit older context in outgoing requests without deleting the transcript).
- `_safe_args` (dict, valid/invalid/non-dict JSON).
- `_round_limit` precedence (`round_limits[mode]` > mode default > legacy
  `max_tool_rounds`); a stale `max_tool_rounds: 10` no longer clips deep below 40.
- Chat session token accumulation, date refresh, and the shared tool loop.
- Search ranking across engines, destination filtering, and duplicate search
  suppression in Quick answer.
- Browser proxy configuration and numeric-address connections with mocked
  sockets, and non-redirecting provider requests.
- Centered menu and settings layouts, matching chat bubble widths, the model in
  the first thinking frame, and preservation of settings on a cancelled
  provider selection.
- `safe_get` diagnostics (SSRF block sets a reason).

To add a test, write a `unittest.TestCase` class with `test_...` methods in a
`test_*.py` file under `tests/`. **Tests must be network-free**: mock
`_playwright_available`, `search_many`, and `core.security.socket.getaddrinfo`
(never hit real DNS).

---

## 8. Code conventions

If you want to contribute code, follow the style already used:

- **Section headers** with `# ===` banner comments at the top of files.
- **Short docstrings** ("what" and "why").
- **English identifiers** for functions/variables.
- **Never let a tool crash the agent** — catch and return a reason.
- **Never hard-code secrets or absolute paths.** Use `Path.home()` for user data.
- **User data goes in `~/.deep_research/`**, project data stays in the repo.
- **Reports only in `raporlar/`** via `safe_write_report()`.

---

## 9. Diagnostics: `last_error()`

When something fails (HTTP, config, vault), the app records **why** so a generic
"error" never hides the cause. Key helpers:

- `tools.common.last_error()` — reason the last HTTP request failed
  (SSRF block, timeout, connection error, HTTP code).
- `tools.common.safe_get(..., diag={})` — per-call dict that receives
  `diag["error"]` (thread-safe; use this inside thread pools).
- `core.config.last_error()` / `core.vault.last_error()` — why a load failed
  (e.g. "config.json is invalid JSON at line 3").

Use these in your own tools/modules so failures stay explainable.

---

---

[← Previous: 08 Architecture](08-architecture.md) · [Documentation index](README.md) · [Next: Troubleshooting →](10-troubleshooting.md)
