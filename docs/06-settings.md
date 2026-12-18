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
| `4` | base url | API address override (empty = provider default) |
| `5` | language | Interface + answer language (50 languages) |
| `6` | temperature | 0.0–1.0. Lower = more focused, higher = more creative |
| `7` | max tokens | Max length of a single model reply |
| `8` | token budget | Total token budget per research run or chat session |
| `9` | browser engine | Which engine the optional browser uses: `chromium` / `firefox` / `webkit` |
| `10` | round limits | Per-mode tool-round ceilings, shown as `fast, chat, research` (e.g. `5, 15, 40`) |
| `0` | back | Return to the main menu |

> The Settings screen is **data-driven**: each setting is one aligned row and one
> small editor function, dispatched by a handler table (see
> [Chapter 9 — Developer Guide](09-developer-guide.md) to add one).

### What each setting does

- **temperature** (default `0.3`): controls randomness. `0.0` = very
  deterministic and factual; `1.0` = more varied. For research, keep it low.
- **max tokens** (default `3000`): the longest single answer the model may
  produce. Larger = longer answers, more cost.
- **token budget** (default `80000`): across a whole research run (all tool
  rounds), the app tracks token usage. When the budget is exceeded, it warns and
  moves toward finishing so cost stays controlled. This is the **real** stop for a
  long run — see the round limits below.
- **browser engine** (`chromium` by default): only affects the optional Playwright
  browser tools (`browser_fetch`, `browser_search`). Most effects work with
  `chromium`; Firefox/WebKit are offered for users who prefer them.
- **round limits** (`round limits : 5, 15, 40`): the tool-round **ceiling** for the
  fast lane (`simple`), chat (`chat`) and research (`deep`). A greeting still ends
  in round 1 — the number is "how many rounds at most", not a required plan. The
  values you set here win over the defaults (`simple 5, chat 15, deep 40`,
  `normal 8, site 15, compare 12, person 30`). Because the token budget stops a run
  anyway, a high ceiling cannot blow your bill. Editing a value equal to the
  default stores nothing, so upgrading keeps your custom values intact.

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

File permission is set to **600** (only your user can read/write it).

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

File permission is also **600**.

> You almost never edit these files by hand. Use the Settings menu instead. If a
> file gets corrupted, the app falls back to defaults and records the reason
> (see [Chapter 10](10-troubleshooting.md)).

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

Every research answer is saved here as a Markdown file, for example:

```text
report_normal_20251208_143015_en.md
```

The name includes the mode, a timestamp, and the language. You can open reports
from the menu (`5` = Saved reports) or with any text editor. In-app reports are
rendered as Markdown, so headings and tables display properly.

Note: reports come from **Start research** (menu `2`, which saves automatically)
and from the agent's `save_report` tool when you ask for one in Quick answer /
Chat. Reports always go through `safe_write_report()`, so a filename can never
escape the `raporlar/` folder.

### `raporlar/` is path-traversal safe

Reports can **only** be written directly inside `raporlar/`. The app sanitizes
the filename and verifies the final path is exactly inside that folder. This
prevents tricks like `../../etc/passwd`.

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
