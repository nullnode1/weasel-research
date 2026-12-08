# 🔍 Weasel Research (v1)

> A modular, multi-provider, multi-language terminal research agent with a clean monochrome CLI.
> Modüler, çok sağlayıcılı, çok dilli terminal araştırma ajanı.

Everything is **data-driven & moddable**: add providers, sites, languages and prompts by
dropping JSON / Markdown files — no backend rewrite needed.

📚 **Full documentation (beginner-friendly, in English): [`docs/`](docs/README.md)**

---

## ✨ Features

- **6 modes**: `chat` (fully automatic, multi-turn), `normal`, `site`, `compare`, `deep`, `person`.
- **17 English tools** — `web_search`, `read_page`, `search_site`, `snapshot_page`, `list_sites`,
  `user_posts`, `multi_identity`, `forum_search`, `wikipedia`, `file_search`, `torrent_search`,
  `extract_links`, `username_variants`, `discourse_profile`, `topic_hunt`, `compare_profiles`,
  `archive_lookup`.
- **151 site modules** in `sites/` (search engines, news, code, education, forums, shopping,
  data, papers, media, platforms...). Sites + platforms are one system (tagged modules).
- **50 languages** in `languages/*.json` (UI text; agent answers in the chosen language).
- **Modular English prompts** in `prompts/` (`base.md` + one per mode).
- **Auto chat** — remembers context across turns; decides itself when to use tools.
- **Vault** — `~/.deep_research/user.json`: API keys with SHA-256 integrity fingerprints (detect
  accidental corruption), last session + preferences remembered on startup.
- **Default model**: `deepseek-ai/DeepSeek-V4.1-Flash-1017` (DeepInfra) — smart & cheap.
- **Lively CLI**: big WEASEL logo, animated boot, live panel (elapsed time, tool count, token bar).
- **Monochrome**, aligned layout with a clean "page" feel (screen clears between views).

---

## 🧭 Modes
| Mode | Does |
|------|------|
| `chat` | Automatic conversation, remembers context, uses tools only when useful |
| `normal` | Sourced answer to a question |
| `site` | Deep search within one site/domain |
| `compare` | Side-by-side table + verdict |
| `deep` | Multi-step sourced report |
| `person` | Find a username's accounts across forums & platforms (handles profile URLs) |

---

## 🛠️ Tools (`tools/`) — 17 tools
| Tool | Purpose |
|------|---------|
| `web_search` | Web search (DDG + Bing) with **relevance filtering** (drops unrelated hits) |
| `read_page` | Read a URL's text |
| `search_site` | Search within a site module or domain |
| `snapshot_page` | Save a clean text snapshot |
| `list_sites` | List site modules |
| `user_posts` | Bluesky / Reddit / Mastodon public posts |
| `multi_identity` | **Verify** a username (real APIs = verified; others = unverified) |
| `forum_search` | Search username/topic across forums |
| `wikipedia` | Wikipedia summary |
| `file_search` | Files via GitHub + Internet Archive + web |
| `torrent_search` | 1337x metadata |
| `extract_links` | Pull all links/emails from a page (profiling) |
| `username_variants` | Generate handle guesses from a real name |
| `discourse_profile` | Read a profile on a Discourse forum via JSON (works when HTML is 403) |
| **`topic_hunt`** | 🆕 Find **other sites/pages** that host the same title/quote (multi-site sweep) |
| **`compare_profiles`** | 🆕 Score name/bio/link overlap between two profiles → same person? |
| **`archive_lookup`** | 🆕 Read a page from the Wayback Machine (when live is 403/Cloudflare) |

Add a tool: `tools/<name>.py` with `SCHEMA` + `run(args)`, register in `tools/registry.py`.

> **Accuracy features:**
> - `web_search` filters out unrelated results (no more ClassDojo/Lidl noise).
> - `multi_identity` splits **VERIFIED** (real API) vs **UNVERIFIED** (HTTP only, placeholders).
> - `compare_profiles` uses keyword + link overlap to separate "same username, different people".
> - `topic_hunt` finds where a title/quote appears on other sites; `archive_lookup` rescues blocked pages.
> - **Person/topic search** uses multiple keys (username, real name, bio, thread title/phrases).




---

## 🗂️ Sites (`sites/`) — single source of truth
One JSON per site:
```json
{ "name": "Reddit", "domain": "reddit.com", "engine": "site",
  "search": "https://www.reddit.com/search/?q={q}",
  "profile": "https://www.reddit.com/user/{u}",
  "tags": ["forum", "platform"] }
```
- `search` uses `{q}` (query), `profile` uses `{u}` (username).
- `multi_identity` reads every site tagged `platform` (with a `profile`).
- `forum_search` reads sites tagged `forum` or `tr`.
- Drop a new JSON file → it works everywhere automatically.

---

## 🌍 Languages (`languages/`)
Flat JSON maps of UI strings + `_meta`. Missing keys fall back to English.

---

## 📝 Prompts (`prompts/`, English, modular)
`base.md` + `chat.md` + `normal.md` + `site.md` + `compare.md` + `deep.md` + `person.md`.
`build_prompt(mode, lang)` = base + mode (+ a one-line "answer in <language>" when lang≠en).

---

## 📁 Layout
```
Weasel/ (Arastirma/)
├── main.py
├── core/      config · prompts · llm · agent · chat · security · i18n · sites · vault
├── tools/     one file per tool + registry.py + common.py
├── ui/        console · theme · widgets · screens · animations
├── prompts/   base.md + <mode>.md
├── data/      providers.json
├── languages/ 50 files
├── sites/     151 files
├── docs/      full beginner-friendly documentation
├── tests/     unit tests (python3 -m unittest discover -s tests -v)
├── LICENSE    GPL-3.0
├── requirements.txt
└── raporlar/  reports (report_<mode>_<date>_<lang>.md)
```

---

## 🚀 Run
```bash
python3 -m pip install -r requirements.txt      # rich, requests, beautifulsoup4
python3 main.py
```

## ⚙️ Settings & Vault
- `~/.deep_research/config.json` (600): provider, model, language, limits
- `~/.deep_research/user.json` (600): API keys (+ SHA-256 integrity fingerprints), last session, stats

## 🔒 Security
- http/https only · localhost/private/DNS-rebinding blocked (SSRF)
- sanitized downloads · reports only in `raporlar/` (path-traversal safe)
- keys 600-protected; SHA-256 fingerprints detect accidental key-file corruption
  (they are an integrity check, not a tamper-proof boundary — file permission is the real guard)
- prompt-injection guidance in every prompt

## ℹ️ Notes
- Local providers (Ollama/LM Studio) need `base_url`, no key.
- `torrent_search` is metadata only; Cloudflare-blocked mirrors fall back to web search.
- Public data only; identity matches are **not** definitive.

## 📄 License
This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)**.
See [`LICENSE`](LICENSE) for the full text.
