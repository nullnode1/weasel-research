# Chapter 6 — Settings & Data Files

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter explains the **Settings** menu and **where the app stores data** on
your computer.

---

## The Settings menu

Main menu → `4` opens the centered Settings screen. Enter a row number to edit
it; `0` or Enter returns to the dashboard. Every change is **saved immediately**.
Leaving the provider picker blank or reselecting the current provider preserves
your model and base URL. Switching to a different provider uses its defaults.

| Key | Setting | What it means |
|-----|---------|---------------|
| `1` | provider | Which AI provider to use (see [Chapter 5](05-providers.md)) |
| `2` | api key | Your secret key for the current provider (hidden input) |
| `3` | model | The exact model name to use (local servers: a live picker) |
| `4` | base url | API address override (empty = provider default; remote endpoints require HTTPS) |
| `5` | language | Interface + answer language (50 languages) |
| `6` | temperature | 0.0–1.0. Lower = more focused, higher = more creative |
| `7` | max tokens | Max length of a single model reply |
| `8` | token budget | Total token budget per research run or chat session |
| `9` | browser engine | Which engine the optional browser uses: `chromium` / `firefox` / `webkit` |
| `10` | round limits | Per-mode model-round ceilings, shown as `fast, chat, research` (defaults `5, 15, 40`) |
| `0` | back | Return to the main menu |

> The Settings screen is **data-driven**: each setting is one aligned row and one
> small editor function, dispatched by a handler table (see
> [Chapter 9 — Developer Guide](09-developer-guide.md) to add one).

### What each setting does

- **temperature** (default `0.3`): controls sampling randomness. Lower settings
  generally make replies less varied; they do not verify factual accuracy.
- **max tokens** (default `3000`): the longest single answer the model may
  produce. Larger = longer answers, more cost.
- **token budget** (default `80000`): cumulative usage across a research run or
  chat session, including input on each request. After usage reaches the
  threshold, the app stops dispatching tools and can still request a final
  answer. That request and the round that crossed the threshold can take actual
  usage over the configured budget.
- **browser engine** (`chromium` by default): selects the default engine for
  `browser_fetch`. `browser_search` separately selects a search site (Google,
  Bing, or DuckDuckGo) and launches Chromium.
- **round limits** (`5, 15, 40`): ceilings for the model rounds in Quick answer
  (`simple`), Chat (`chat`), and Start research (`deep`). A round may request
  multiple tools; the last round is for the final answer. Enter `0` in the
  editor to restore a mode's default. Other defaults are `mini 4`, `normal 8`,
  `site 15`, `compare 12`, and `person 30`.

---

## Where data is stored

The app keeps two kinds of data:

1. **Project data** — inside the project folder (sites, languages, prompts,
   reports).
2. **Your personal data** — in your home directory, in a hidden folder
   `~/.deep_research/`.

`~` means your home folder. On Linux/macOS it is `/home/you` or `/Users/you`.
On Windows it is `C:\Users\you`. `.deep_research` is a hidden folder (the dot at
the start hides it).

### `~/.deep_research/config.json`

Stores your **settings**: provider, model, base_url, temperature, max_tokens,
token_budget, language, browser_engine, and `round_limits` (a per-mode dict such as
`{"simple": 5, "chat": 15, "deep": 40}`; omitted modes use their defaults). It is
created/updated automatically when you change settings in the menu — you normally
never edit it by hand.

On systems with POSIX permissions, the file is created with mode **600**.
Updates write a private temporary file before replacing the old one.

### `~/.deep_research/user.json` (the "vault")

Stores:

- **api_keys** — your API keys (needed to actually call the provider).
- **key_fingerprints** — a SHA-256 fingerprint of each key. It is an
  **integrity check** (detects a corrupted key file). It is **not** a
  tamper-proof seal: anyone who can write the file can also rewrite the
  fingerprint. The real protection is the `600` file permission.
- **last** — remembered last session: provider, model, language (so the app
  greets you with your setup).
- **stats** — simple usage counters.

The vault also uses atomic replacement and mode **600** on POSIX systems.
Treat it as sensitive: API keys are stored in plaintext.

> You almost never edit these files by hand. Use the Settings menu instead. If a
> file gets corrupted, reads use fallback values and record the reason.
> Vault updates leave an unreadable vault alone rather than replacing it with
> an empty one (see [Chapter 10](10-troubleshooting.md)).

---

## Project folders

| Folder/File | Contents |
|-------------|----------|
| `main.py` | The program entry point and menus |
| `core/` | Logic: config, prompts, LLM calls, agent, chat, security, i18n, sites, vault |
| `tools/` | One file per tool + `registry.py` + `common.py` |
| `ui/` | Terminal interface: console, theme, widgets, screens, animations |
| `prompts/` | Prompt files: `base.md` + one per mode |
| `data/` | `providers.json` (provider registry) |
| `languages/` | One JSON per language (50 files) |
| `sites/` | One JSON per site module (153 files) |
| `raporlar/` | Saved reports (`report_<mode>_<date>_<lang>.md`) |
| `tests/` | Unit tests |
| `requirements.txt` | The Python libraries needed |
| `LICENSE` | The GPL-3.0 license |

### `raporlar/` (reports)

Start research automatically saves each answer here as a Markdown file, for example:

```text
report_deep_20261223_143015_en.md
```

The name includes the mode, a timestamp, and the language. You can open reports
from the menu (`5` = Saved reports) or with any text editor. In-app reports are
rendered as Markdown, so headings and tables display properly.

Note: reports come from **Start research** (menu `2`, which saves automatically)
and from the agent's `save_report` tool when you ask for one in Quick answer /
Chat. `snapshot_page` also writes cleaned page text here. The folder is excluded
from version control.

### `raporlar/` is path-traversal safe

The report writer sanitizes filenames, refuses a symlinked report directory,
and creates a new file exclusively. If the requested name already exists,
the writer tries a numbered suffix instead of overwriting it.

---

## Language

Changing the language (`Settings → 5`):

- Changes the **interface** text (menus, labels).
- Changes the **answer language**: the agent is instructed to answer in the
  chosen language (code, URLs and proper nouns stay unchanged).

There are **50 languages**. Missing translations fall back to English.
See [Chapter 7](07-sites-languages-prompts.md) to add or edit a language.

---

---

[← Previous: 05 Providers](05-providers.md) · [Documentation index](README.md) · [Next: Sites, Languages & Prompts →](07-sites-languages-prompts.md)
