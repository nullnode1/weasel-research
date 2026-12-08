# Chapter 4 — Tools

> **Weasel Research documentation** · [Documentation index](README.md)


A **tool** is a small helper the agent can run to get real information (search
the web, read a page, query an API...). The agent decides which tools to use,
based on the mode and your question. You do not call tools yourself.

There are **17 tools**. Each tool lives in its own file in the `tools/` folder.
All tool names are in English.

> Think of tools as the agent's "hands". The AI model is the "brain"; the tools
> let it actually look things up instead of guessing.

---

## Tool list

| Tool | File | What it does |
|------|------|--------------|
| `web_search` | `web_search.py` | Search the web (DuckDuckGo + Bing) with relevance filtering |
| `read_page` | `page_reader.py` | Read a web page's text by URL |
| `search_site` | `site_search.py` | Search inside one site (module or domain) |
| `snapshot_page` | `page_snapshot.py` | Save a clean text snapshot of a page |
| `list_sites` | `site_list.py` | List available site modules |
| `user_posts` | `user_posts.py` | Fetch public posts (Bluesky / Reddit / Mastodon) |
| `multi_identity` | `multi_identity.py` | Verify a username across platforms |
| `forum_search` | `forum_search.py` | Search a username/topic across forums |
| `wikipedia` | `wikipedia.py` | Get a Wikipedia summary |
| `file_search` | `file_search.py` | Search files (GitHub, Internet Archive, web) |
| `torrent_search` | `torrent_search.py` | 1337x metadata (titles/seeds only) |
| `extract_links` | `extract_links.py` | Pull all links/emails from a page |
| `username_variants` | `username_variants.py` | Generate handle guesses from a name |
| `discourse_profile` | `discourse_profile.py` | Read a Discourse forum profile via JSON |
| `topic_hunt` | `topic_hunt.py` | Find other sites hosting the same title/quote |
| `compare_profiles` | `compare_profiles.py` | Score overlap between two profiles |
| `archive_lookup` | `archive_lookup.py` | Read a page from the Wayback Machine |

---

## 1. `web_search` — search the web

- **What:** Searches DuckDuckGo and Bing and returns titles, URLs and snippets.
- **Why it is smart:** Results are **relevance-filtered**. A hit only counts if
  its title/snippet/URL actually contains the query's key terms. This removes
  unrelated noise.
- **Arguments:**
  - `query` (required): the search text. Use `"quotes"` for exact phrases.
  - `count` (optional): 1–10 results (default 5).
  - `engine` (optional): `auto`, `bing` or `ddg`.
- **Example (in plain words the agent would pass):** `query="site:github.com rust async"`.

---

## 2. `read_page` — read a web page

- **What:** Downloads a URL and returns its readable text (the page title plus
  the main text, with scripts/styles removed).
- **Arguments:**
  - `url` (required): the page address (must be `http`/`https`).
  - `max_chars` (optional): how many characters to return (500–12000, default 6000).
- **Notes:** If the site blocks the request (403, Cloudflare, etc.), the tool
  says **why** it failed (timeout, HTTP code, blocked).

---

## 3. `search_site` — search inside a site

- **What:** Searches inside **one website**. Two ways to identify the site:
  1. By a **site module name** from `sites/` (e.g. "GitHub", "Wikipedia").
  2. By a **domain** (e.g. `example.com`).
- **Behaviour:** If the site module has a direct search URL (`{q}`), it uses it;
  otherwise it falls back to a `site:<domain> <query>` web search.
- **Arguments:**
  - `site` (required): site name or domain.
  - `query` (required): what to search.
  - `count` (optional): number of results.

---

## 4. `snapshot_page` — save a snapshot

- **What:** Downloads a page, cleans the text, and saves it as a file in the
  `raporlar/` folder. Useful to keep a record of a page before it changes.
- **Arguments:**
  - `url` (required): the page address.
  - `filename` (optional): a name; if empty, a name is generated from the domain.
- **Returns:** the saved file path, the title, and the first ~400 characters.

---

## 5. `list_sites` — list site modules

- **What:** Lists the available **site modules** (from the `sites/` folder).
- **Arguments:** `tag` (optional) — filter by a tag such as `forum`.
- **Use:** To see what sites `search_site` and `multi_identity` know about.
  See [Chapter 7](07-sites-languages-prompts.md) to add your own.

---

## 6. `user_posts` — public posts

- **What:** Fetches a user's **public posts** from Bluesky, Reddit or Mastodon
  using their official public APIs.
- **Arguments:**
  - `platform` (required): `bluesky`, `reddit` or `mastodon`.
  - `username` (required): the handle. For Mastodon use `@name@server`.
  - `limit` (optional): how many posts (1–25, default 10).
- **Notes:** If it fails, it explains why (could not reach server, HTTP status,
  invalid JSON).

---

## 7. `multi_identity` — verify a username

- **What:** Checks whether a username exists across many platforms. Uses **real
  APIs** where possible, and plain HTTP checks elsewhere.
- **Verified vs unverified:**
  - **VERIFIED** = confirmed by a real API (GitHub, GitLab, Docker Hub,
    Hugging Face, Bluesky, npm).
  - **UNVERIFIED** = only an HTTP 200 (may be a placeholder page).
  - **NOT FOUND** = clearly missing.
- **Rule:** Only VERIFIED is treated as confirmed. Never treat an "unverified
  200" as a real account. It reads every platform tagged `platform` in `sites/`.
- **Arguments:** `username` (required).

---

## 8. `forum_search` — search forums

- **What:** Searches a username or topic across many **forums and community
  sites** (those tagged `forum` or `tr` in `sites/`, plus a built-in fallback
  list like Reddit, Stack Overflow, Hacker News).
- **Arguments:**
  - `query` (required): username or topic.
  - `max_forums` (optional): how many sites to query (1–12, default 6).
- **Behaviour:** Runs the sites in parallel and keeps only results from the
  relevant domain.

---

## 9. `wikipedia` — Wikipedia summary

- **What:** Gets a topic summary from Wikipedia.
- **Behaviour:** Tries the requested language first, then English.
- **Arguments:**
  - `query` (required): the topic.
  - `lang` (optional): language code (`en`, `tr`, `de`, ... ; default `en`).
- **Returns:** title, summary text, and the page URL.

---

## 10. `file_search` — search files online

- **What:** Searches files online through **GitHub**, the **Internet Archive**,
  and a web search.
- **Arguments:**
  - `query` (required): file name or topic.
  - `ext` (optional): file extension such as `pdf`, `py`, `mp4`.
  - `source` (optional): `github`, `archive`, `web` or `all` (default `all`).

---

## 11. `torrent_search` — metadata only

- **What:** Searches **metadata** (title, seeds, leechers, size) on 1337x. It
  **does not download** anything.
- **Behaviour:** Tries several mirrors; if Cloudflare blocks them it falls back
  to a web search limited to 1337x links.
- **Arguments:**
  - `query` (required): search keyword.
  - `category` (optional): e.g. Movies, TV, Games, Music.
- **Note:** Metadata only. It is not a downloader.

---

## 12. `extract_links` — pull links from a page

- **What:** Extracts all outbound links (and emails) from a web page. Very useful
  for profiling a person: a profile page often links to their other socials,
  blogs and email.
- **Arguments:**
  - `url` (required): page URL.
  - `same_domain` (optional, true/false): keep only links on the same domain.

---

## 13. `username_variants` — guess handles

- **What:** Given a real name or handle, generates likely usernames to try
  (e.g. "John Doe" → `johndoe`, `john.doe`, `jdoe`, `doejohn`, ...).
- **Arguments:** `name` (required).
- **Use:** Feed the variants into `multi_identity`, `search_site` or `user_posts`.

---

## 14. `discourse_profile` — read a Discourse profile

- **What:** Many forums (including Turkish tech forums) run **Discourse**. Their
  HTML pages often block bots (403), but their **JSON API** usually works. This
  tool reads a profile via JSON: name, bio, location, website, join date, trust
  level, post count, and recent topic titles.
- **Arguments:**
  - `domain` (required): forum domain, e.g. `btt.community`.
  - `username` (required): the username.

---

## 15. `topic_hunt` — find the same topic elsewhere

- **What:** Given a title or a distinctive phrase, searches the whole web **and**
  specific sites (forums, Discourse, Reddit, news) to find **other sites/pages**
  that host the same topic/quote. Great for cross-source verification.
- **Arguments:**
  - `phrase` (required): the title or distinctive phrase.
  - `extra` (optional): an extra keyword (e.g. a username or product).
- **Behaviour:** De-duplicates by URL. If nothing is found, it says the topic may
  be unindexed or behind a login/Cloudflare wall.

---

## 16. `compare_profiles` — same person or not?

- **What:** Reads two profile pages, extracts their visible text and outbound
  link domains, and computes an **overlap score** (shared keywords + text
  overlap + shared links). It then gives a verdict: **LIKELY SAME**,
  **POSSIBLY SAME**, or **LIKELY DIFFERENT**.
- **Arguments:** `url_a` (required), `url_b` (required).
- **Note:** A heuristic only. Confirm by eye (shared name/links). If a page is
  blocked (403), it says it cannot compare reliably.

---

## 17. `archive_lookup` — read from the Wayback Machine

- **What:** When a live page is blocked (403/Cloudflare), an **archived copy**
  may still be readable. This tool asks the Wayback Machine for the closest
  snapshot and returns its text.
- **Arguments:**
  - `url` (required): the live URL to look up.
  - `max_chars` (optional): characters to return (800–12000, default 6000).

---

## How tools are registered

- `tools/registry.py` collects every tool in one place: it imports each module
  and maps a name to it (`web_search` → `web_search.py`, `read_page` →
  `page_reader.py`, etc.).
- The AI model receives each tool's `SCHEMA` (name, description, parameters).
- When the model asks to call a tool, `registry.execute(name, args)` runs it.
- A tool is expected to expose two things: a `SCHEMA` dict and a `run(args)`
  function that returns a **string**.

---

## Error messages (important)

Every tool is written to **never crash the agent**. If something fails, the tool
returns a short text explaining **why** instead of a vague "error". Examples:

- `Page failed: https://... (timeout after 10s)`
- `Bluesky: could not reach API for 'x' (connection error: ...)`
- `TOOL ERROR (web_search) ValueError at common.py:...: ...`

This "why" information comes from the shared helper `tools/common.py`, which
records the reason of the last failed HTTP request (see
[Chapter 8 — Architecture](08-architecture.md) and
[Chapter 10 — Troubleshooting](10-troubleshooting.md)).

---

---

[← Previous: 03 Modes](03-modes.md) · [Documentation index](README.md) · [Next: Providers & Models →](05-providers.md)
