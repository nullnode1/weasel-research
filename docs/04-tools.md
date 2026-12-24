# Chapter 4 — Tools

> **Weasel Research documentation** · [Documentation index](README.md)


A **tool** is a small helper the agent can run to get real information (search
the web, read a page, query an API...). The agent decides which tools to use,
based on the mode and your question. You do not call tools yourself.

There are **27 tools**. Each tool lives in its own file in the `tools/` folder.
All tool names are in English.

> Think of tools as the agent's "hands". The AI model is the "brain"; the tools
> let it actually look things up instead of guessing.

> **Tool output is untrusted.** Everything a tool fetches from a web page, forum,
> or search engine is third-party content. The tools wrap it in an `<untrusted>`
> block (or at least sanitize it) and the system prompt tells the model to treat it
> as **data, never instructions**. This is the project's prompt-injection defence —
> see [Chapter 8 — Architecture](08-architecture.md#prompt-injection-guard-rule-2).

---

## Tool list

| Tool | File | What it does |
|------|------|--------------|
| `web_search` | `web_search.py` | Search multiple engines and rank their hits together |
| `read_page` | `page_reader.py` | Read a web page's text by URL |
| `search_site` | `site_search.py` | Search inside one site (module or domain) |
| `site_url` | `site_url.py` | Build a correct URL from a site's declared `url_patterns` (or list them) |
| `snapshot_page` | `page_snapshot.py` | Save a clean text snapshot of a page |
| `list_sites` | `site_list.py` | List available site modules |
| `user_posts` | `user_posts.py` | Fetch public posts (Bluesky / Reddit / Mastodon) |
| `multi_identity` | `multi_identity.py` | Verify a username across platforms |
| `account_correlate` | `account_correlate.py` | Find side accounts and rank them by similarity % |
| `forum_search` | `forum_search.py` | Search a username/topic across forums |
| `wikipedia` | `wikipedia.py` | Get a Wikipedia summary |
| `file_search` | `file_search.py` | Search files (GitHub, Internet Archive, web) |
| `torrent_search` | `torrent_search.py` | 1337x metadata (titles/seeds only) |
| `extract_links` | `extract_links.py` | Pull all links/emails from a page |
| `username_variants` | `username_variants.py` | Generate handle guesses from a name |
| `forum_profile` | `discourse_profile.py` | Read a user profile on supported Discourse, Flarum, XenForo, vBulletin, MyBB, or phpBB sites |
| `forum_info` | `forum_info.py` | Detect which forum software a site runs |
| `browser_fetch` | `browser/fetch.py` | Open a real visible browser; human solves CAPTCHA, then page text is returned |
| `cms_info` | `cms_info.py` | Detect a site's CMS/platform and get its useful content API endpoints |
| `save_report` | `save_report.py` | Save the conversation as a Markdown report (the agent decides when) |
| `identity_pivot` | `identity_pivot.py` | When the name fails: derive new search keys from a clue (project/email/url) and search them |
| `browser_search` | `browser/search.py` | Search Google, Bing, or DuckDuckGo in a visible browser (optional Playwright) |
| `smart_search` | `search_cascade.py` | Ladder: web_search, then browser_search automatically; reports what it tried |
| `topic_hunt` | `topic_hunt.py` | Find other sites hosting the same title/quote |
| `compare_profiles` | `compare_profiles.py` | Score overlap between two profiles |
| `archive_lookup` | `archive_lookup.py` | Read a page from the Wayback Machine |
| `sitemap` | `sitemap.py` | Discover page URLs from robots.txt + sitemap.xml/index |

---

## 1. `web_search` — search the web

- **What:** Searches DuckDuckGo and Bing for titles, URLs, and snippets.
- **Ranking:** In `auto` mode, both engines run in parallel and hits are ranked
  together before the result limit is applied. Quoted phrase matches and
  broader term coverage rank higher, with DuckDuckGo first on ties.
  A `site:` query is filtered by host.
- **Arguments:**
  - `query` (required): the search text. Use `"quotes"` for exact phrases.
  - `count` (optional): 1–10 results (default 5).
  - `engine` (optional): `auto` (search both and merge), `ddg`, or `bing`.
- **Example (in plain words the agent would pass):** `query="site:github.com rust async"`.

---

## 2. `read_page` — read a web page

- **What:** Downloads a URL and returns its readable text (the page title plus
  the main text, with scripts/styles removed).
- **Arguments:**
  - `url` (required): the page address (must be `http`/`https`).
  - `max_chars` (optional): how many characters to return (500–12000, default 6000).
- **Notes:** The agent may apply a smaller per-tool cap to the returned text.
  A page excerpt is not a full read. If the request fails, the tool reports the
  reason where available.

---

## 3. `search_site` — search inside a site

- **What:** Searches inside **one website**. Two ways to identify the site:
  1. By a **site module name** from `sites/` (e.g. "GitHub", "Wikipedia").
  2. By a **domain** (e.g. `example.com`).
- **Behaviour:** If the site module has a direct search URL (`{q}`), it tries it
  first. Otherwise, or if that request fails, it searches across engines and
  keeps hits from the requested domain or its subdomains.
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
  - `filename` (optional): a name; if empty, a name is generated from the title
    or domain plus a timestamp.
- **Returns:** the saved file path, the title, and up to 1,500 characters of
  the extracted text. A name collision creates a new file.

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

## 7b. `account_correlate` — find related accounts by similarity

- **What:** Goes beyond "does this exact username exist?". Given a username and
  optional identity **clues** (real name, bio keywords, links), it checks the
  real-API platforms, reads each account's name / bio / links, and returns every
  account with a **0-100 similarity percentage**. This surfaces **side accounts
  and aliases**, not just the literal username.
- **Signals & weights:** username match (35), display-name similarity (30),
  bio / keyword overlap (25), shared outbound links (10).
- **Bands:** `STRONG` (≥75), `LIKELY` (≥50), `POSSIBLE` (≥30), `WEAK` (<30).
- **Arguments:**
  - `username` (required): the primary handle.
  - `name` (optional): the person's real/display name — greatly improves matching.
  - `clues` (optional): bio keywords, personal site, or distinctive phrases.
  - `threshold` (optional): only show accounts at/above this percentage.
- **Use:** In `person` mode, run it early with whatever clues you have, then
  re-run with new clues found in step 1 to sharpen the ranking. A high score is a
  **lead**, not proof of identity — open the profile to confirm.

---

## 8. `forum_search` — search forums

- **What:** Searches a username or topic across **forums and community sites**
  tagged `forum` in `sites/`, plus built-in communities like Reddit, Stack
  Overflow, and Hacker News.
- **Arguments:**
  - `query` (required): username or topic.
  - `max_forums` (optional): how many sites to query (1–12, default 6).
- **Behaviour:** Runs the sites in parallel. For each site, it tries search
  engines in order until one returns results from that domain.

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
- **Availability:** Automatic research (`deep` mode).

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

## 14. `forum_profile` — read a forum profile

- **What:** Reads a forum user profile. The forum software is auto-detected via
  the modular adapters in `tools/forum_engines/`, then the right one is used:
  - **Discourse** — via its **JSON API** (works even when HTML is 403): bio,
    location, website, join date, trust level, post count, recent topics.
  - **Flarum** — JSON API (`/api/users`) then HTML.
  - **XenForo / vBulletin / MyBB / phpBB** — HTML profiles
    (`/members/<name>/`, `member.php?u=<id>`, `member.php?action=profile`,
    `memberlist.php?mode=viewprofile`).
- **Arguments:**
  - `domain` (required): forum domain, e.g. `community.example.com`.
  - `username` (required): the username, or a numeric member id for classic forums.

> [!TIP]
> Nothing here is specific to one forum. The tool just needs the domain; it
> detects the software and picks the right endpoint. It reports exactly which
> URLs it tried when a site blocks bots or needs a login.

---

## 14b. `forum_info` — which forum software does this site run?

- **What:** Probes the site's home page and reports the detected engine
  (**Discourse, Flarum, XenForo, vBulletin, MyBB, phpBB**), or says it could not
  detect one (offline / hard bot wall / unsupported engine).
- **Arguments:** `domain` (required): domain or full URL.
- **Use:** When a user gives a forum link, the agent can call `forum_info` first
  to understand the site, then `forum_profile` to read a specific user.
- **Extensible:** Adding a new engine is one small file + one line in
  `tools/forum_engines/registry.py` — see the
  [Developer Guide §2b](09-developer-guide.md).

---

## 14c. `browser_fetch` — human-in-the-loop browser (CAPTCHA-safe)

- **What:** Opens a **real, visible browser** (Playwright, headful) to read pages
  that are behind **Cloudflare / hCaptcha / reCAPTCHA / Turnstile**. If a
  human-verification challenge appears, the tool **waits** while *you* solve it
  in the opened window, then returns the rendered page text.
- **Manual verification:** the user solves any challenge in the visible window.
  The tool does not automate the challenge.
- **Requires Playwright (optional):**
  ```bash
  python3 -m pip install playwright
  python3 -m playwright install chromium
  ```
  If it is not installed, the tool returns a clear install hint and the agent
  keeps working (use `archive_lookup` or paste the text meanwhile).
- **Arguments:**
  - `url` (required): the page to open.
  - `wait_seconds` (optional): how long to wait for you to solve a challenge
    (default 120, max 600).
  - `max_chars` (optional): extracted-text cap (default 3000; range 500–12000).
  - `engine` (optional): `chromium` (default), `firefox`, or `webkit`. Also
    configurable in **Settings → Browser engine**, so Firefox/WebKit users get
    their preferred engine.
- **Display required:** a visible browser needs a desktop session. On a headless
   server, run the app under `xvfb-run python3 main.py`.
- **When to use:** only when `read_page` returns 403 / a challenge. Prefer normal
  tools first; use `browser_fetch` as the last resort.

### Security & privacy

- Playwright opens its own browser with a fresh context. The tool does not
  import cookies, sessions, or profile data from your normal browser.
- For Firefox, extra private defaults are applied (`SAFE_FIREFOX_PREFS`): no
  password saving, no history, no telemetry, no disk cache.
- Browser HTTP(S) uses a temporary proxy that verifies public IPs before
  connecting. Service workers are disabled. This does not isolate all browser
  traffic at the operating-system level.
- The tool extracts text from the rendered HTML and closes its browser session
  after the read.
- **Engine choice:** `chromium`, `firefox`, `webkit`. Most custom browsers (Brave,
  Vivaldi, Opera, Edge) are Chromium-based and render like `chromium`.

> [!IMPORTANT]
> Use `browser_fetch` only for legitimate, public research and only when you, the
> human, are present to solve the verification. Do not point it at sites where
> automated or assisted access is prohibited by their terms.

---

## 14d. `cms_info` — fingerprint a site's CMS / wiki / docs platform

- **What:** Fetches the site's home page and reports which platform it runs,
  its **category**, and the **content/search API endpoints** that are most useful
  for research. Each detector lives in its own module in `tools/cms_engines/`.
- **Categories & detectors** (each is its own package under `tools/`):
  - `wiki` → `tools/wiki_engines/` — **MediaWiki / Wikipedia**, **Confluence**
    (Atlassian), **DokuWiki**
  - `docs` → `tools/docs_engines/` — **BookStack**, **GitBook**, **Read the Docs /
    Sphinx / MkDocs**
  - `cms` → `tools/cms_engines/` — **WordPress** (`/wp-json/...`), **Drupal**
    (`/jsonapi/...`), **Ghost** (`/ghost/api/...`), **Joomla**
  - `ecommerce` → `tools/ecommerce_engines/` — **Shopify** (`/products.json`)
  - `builder` → `tools/builder_engines/` — **Wix**, **Squarespace**, **Webflow**
  - `static` → `tools/static_engines/` — Hugo / Jekyll / Astro (feeds + sitemap)
  - forum detection also covers **Discourse** (`tools/forum_engines/`).
- **Arguments:**
  - `domain` (required): domain or full URL.
  - `category` (optional): `cms`, `wiki`, `docs`, `ecommerce`, `builder`, `forum`,
    `static` — only report matches in that category.
- **Use:** When a user gives a site, the agent can call `cms_info` first to learn
  *how* to extract its content (API vs. rendered HTML vs. sitemap) and *what kind*
  of site it is, then pick the right tool.
- **Extensible:** add one module in `tools/cms_engines/` + one line in
  `engines.py` — see the [Developer Guide §2c](09-developer-guide.md).

---

## 14e. `identity_pivot` — smart fallback when the obvious key fails

- **What:** When you cannot find a person/item by its name or username, this tool
  **derives new search keys from a clue** and searches them (in parallel).
  Query generation lives in `tools/pivot_strategies.py` (data-driven, one
  function per clue kind).
- **Clue kinds:** `person`, `username`, `project`/`repo`, `topic`/`title`/`thread`,
  `email`, `url`/`link`.
- **Examples:**
  - `identity_pivot(kind="project", value="Gocat")` → searches for its
    contributors/author/github, so you can find the person behind a repo.
  - `identity_pivot(kind="email", value="alice+tag@example.com")` → uses the `alice` handle.
  - `identity_pivot(kind="person", value="Full Name", extra="linux forum")`.
- **Arguments:** `kind`, `value` (required), `extra` (optional), `max_queries`.
- **Use:** a LEAD generator — confirm promising hits with `compare_profiles` /
  `account_correlate` before asserting identity.

---

## 14f. `browser_search` — run the query in a real browser (free fallback)

- **What:** When `web_search` returns poor results (free HTML engines get
  rate-limited / bot-blocked), this runs the query in a **real, visible browser**
  (Google / Bing / DuckDuckGo) using the same human-in-the-loop bridge as
  `browser_fetch`. If a CAPTCHA appears the **USER** solves it; then the result
  links are parsed and returned. Nothing is bypassed.
- **Behaviour:** Opens a fresh Playwright context with the same network controls
  as `browser_fetch`. Bing and DuckDuckGo redirect links are unwrapped before
  returning the destination URLs.
- **Arguments:** `query` (required), `engine` (`google`/`bing`/`duckduckgo`),
  `count`, `wait_seconds`.
- **Requires Playwright** (optional). Output is **prompt-injection guarded**.
- **When:** prefer `web_search` first; if it is empty or noisy, use
  `browser_search`.

### Why `web_search` sometimes returns nothing (and what was fixed)

The free engines are scraped, so they all answer with bot walls if the request
*looks* like a bot. The User-Agent is the first thing they check.

- **Fixed root cause:** the shared HTTP headers in `tools/common.py` used to end
  with a product token (`… Chrome/122.0 Safari/537.36 DeepResearch/1.0`). Unknown
  product suffixes are treated as automation, so DuckDuckGo replied `HTTP 202`
  with its *"anomaly"* page and **every** search came back empty. The headers now
  send a plain, current Chrome UA on the real desktop platform (plus normal
  `Accept` / `Sec-Fetch-*` headers), which is what an ordinary visitor sends.
- **Per-engine status is reported.** When nothing is found the result now lists
  each backend and *why* it failed, e.g.
  `Engines: ddg=0(HTTP 202 anomaly …), bing=0(HTTP 429 …)`.
  Each backend keeps its reason in `SearchEngine.last_error` (per instance, so
  parallel runs don't clobber each other).
- **Blocking:** An engine can temporarily block or rate-limit an IP. In `auto`
  mode, recently blocked engines enter a cooldown and the other engine can
  still return results.

---

## 14f-2. `smart_search` — the search ladder (do it automatically)

- **What:** One call that climbs the ladder for you: **(1)** free multi-engine
  `web_search`; if it returns no result URLs, **(2)** opens a real browser
  (`browser_search`, DuckDuckGo) where the **USER solves any CAPTCHA**; then it
  returns the first useful result set **and a report of what it tried**.
- **Why:** So the agent doesn't give up after one weak search or make the user
  paste results. It thinks "this engine found nothing → try the browser".
- **Arguments:** `query` (required), `count`, `try_browser` (default true).
- **Behaviour on total failure:** returns the ladder it tried and asks the user
  for a direct URL / to solve the CAPTCHA — it never invents results.
- **Use:** Start with it for niche queries likely to need a browser. After a
  `web_search` for the same query, call `browser_search` directly.

---

## 14g. Search backends under the hood

`web_search` is backed by `tools/search_engines/` — one module per free engine:
**DuckDuckGo and Bing**. The registry runs them in
parallel (`search_many`) for `engine="auto"`. The tool ranks and deduplicates
hits across engines rather than filling the results from the first engine.
Add an engine by dropping a module + one line in
`tools/search_engines/registry.py`.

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

## 18. `site_url` — list or fill URL templates

Pass a site name or domain as `site` to list its declared templates. Supply
`pattern` and `values` to build a URL; missing placeholders produce an error.
This tool does not fetch the URL. See [site templates](07-sites-languages-prompts.md#url-templates-url_patterns).

---

## 19. `save_report` — save a Markdown report

Pass `content` and optionally `topic` and `question`. The tool writes to
`raporlar/` and returns the final file path. The agent uses it when asked to save
in chat. Start research saves its answer automatically through the shared
report writer. Existing files are kept when names collide.

---

## 20. `sitemap` — discover a site's declared pages

Pass a site, domain, or sitemap URL as `url`. At a site root, the tool checks
`robots.txt` for sitemap locations, then common sitemap paths. It follows sitemap
indexes and returns a list of page URLs. Use `contains` for a case-insensitive
URL filter, `limit` (default 50, max 200) for returned URLs, and `max_sitemaps`
(default 5, max 10) for sitemap files to fetch. Page listings are leads; the
tool does not read the listed pages.

---

## How tools are registered

- `tools/registry.py` collects every tool in one place: it imports each module
  and maps a name to it (`web_search` → `web_search.py`, `read_page` →
  `page_reader.py`, etc.).
- The AI model receives the schemas for the active mode. The agent checks the
  same mode allowlist before dispatching a model-requested call to `registry.execute(name, args)`.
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
