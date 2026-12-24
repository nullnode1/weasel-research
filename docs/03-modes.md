# Chapter 3 — Modes

> **Weasel Research documentation** · [Documentation index](README.md)


A **mode** tells the agent **how** to answer. Different questions need different
strategies: a quick fact, a deep report, a comparison, a person search, etc.

There are **8 modes**. Three have main-menu entry points, `mini` is selected
with `--mini`, and the other four can be selected programmatically.

| Main menu | Mode used | What changes |
|---|---|---|
| `1` Quick answer | `simple` | Small tool set, **no browser**, default round ceiling 5 |
| `2` Start research | `deep` + autopilot | Broader tool set, automatic depth, default round ceiling 40 |
| `3` Chat | `chat` | Broad tool set, multi-turn, 15-round ceiling |

> **Round limits are per-mode ceilings, not targets.** One round is one model
> request; a round may contain several tool calls. The final round is reserved
> for an answer without tools, and a greeting can end in round 1. The token
> budget can stop research earlier. Set the Quick answer, Chat, and Start
> research ceilings in **Settings → `10` (round limits)**.

Each mode is powered by a **prompt file** in the `prompts/` folder
(see [Chapter 7](07-sites-languages-prompts.md)). The prompt is the set of
instructions the agent follows, and each mode also gets a subset of the tools
(see `tools/registry.py` → `_MODE_TOOLS`).

---

## Quick overview

| Mode | One-line purpose | Good for | Tools | Round ceiling |
|------|------------------|----------|-------|---------------|
| `mini` | Compact mode for small/local models (`--mini`) | 4k-8k context local models | 6 | 4 |
| `simple` | Fast answer, no browser window | Quick facts, definitions | 10 (no browser) | 5 |
| `chat` | Free, multi-turn conversation | Back-and-forth, follow-ups | 18 | 15 |
| `normal` | A sourced answer to a question | Everyday questions | 12 | 8 |
| `site` | Deep search inside one website | "Search only on this site" | 12 | 15 |
| `compare` | Side-by-side table + verdict | "A vs B" decisions | 12 | 12 |
| `deep` | Long, multi-step sourced report | Complex topics | 23 | 40 |
| `person` | Find a username across sites | People / username research | 22 | 30 |

The tool counts are the number of tool *schemas* each mode exposes to the model
(see `tools/registry.py → _MODE_TOOLS`); fewer tools = fewer tokens and fewer
wrong choices on small/local models.

---

## `mini` — Compact Chat

Run `python3 main.py --mini` to start a compact conversation directly. It uses
[`prompts/mini.md`](../prompts/mini.md), six tools, and a default four-round
ceiling. It is useful with smaller local models and does not open a browser.
The `mini` round limit can be set under `round_limits` in `config.json`.

---

## `simple` — Quick Answer (no browser)

- **What:** The fast lane. One or two lookups, then a direct answer.
- **Behaviour:** Uses HTTP and other lightweight tools; it never opens a
  browser. Identical search queries for the same source are skipped within
  one question.
- **Budget:** Configurable round ceiling (5 by default, including the final
  answer round) and the session token budget. A greeting needs no tool calls.
- **Saved?** No — it is a chat, so the conversation stays and nothing is written
  unless you ask the agent to save a report.
- **Prompt file:** `prompts/simple.md`

**Example question:** "What is the HTTP status code for 'too many requests'?"

---

## `chat` — General Chat (automatic)

- **What:** A continuous conversation. The model receives recent turns and,
  when space allows, excerpts from older turns; the app keeps the local
  transcript separately.
- **Behaviour:** It decides on its own whether to answer from memory or to use
  tools. You do not pick tools.
- **Budget:** a 15-round ceiling, but the **token budget** is the real stop —
  near 80% the agent is told to wrap up. The round limit is a ceiling, not a target.
- **Saved?** Only when you ask ("bunu kaydet"). The agent calls `save_report`.
- **How to leave:** type `exit` or `/exit`.
- **Prompt file:** `prompts/chat.md`

---

## `normal` — Normal Request Research

- **What:** A clear, sourced answer to one question.
- **Behaviour:** It usually runs `web_search`, then reads the top results, then
  answers. It does not use tools for trivial questions.
- **Output format:** **Summary**, then **Details**, then **Sources**.
- **Prompt file:** `prompts/normal.md`

**Example question:** "Who won the 2024 Nobel Prize in Physics?"

---

## `site` — Deep Site Search

- **What:** Search **deeply inside one specific website**.
- **Behaviour:** Uses `search_site` (a site module from `sites/`, or a domain),
  reads the top pages, and may follow internal links.
- **Output format:** **Findings**, **Quotes**, **Sources**.
- **Tip:** If it adds outside information, the agent must say so explicitly.
- **Prompt file:** `prompts/site.md`

**Example question:** "Search on reddit.com for opinions about the Framework laptop."

---

## `compare` — Comparison

- **What:** Fairly compare **2 or more things** (products, technologies,
  people, ideas...).
- **Behaviour:** Researches each item, finds common criteria (price,
  performance, features, pros/cons), and shows a **markdown table**.
- **Output format:** A table plus a **Verdict** (which is better in which case).
- **Prompt file:** `prompts/compare.md`

**Example question:** "Compare PostgreSQL vs MySQL for a small web app."

---

## `deep` — Deep Research

- **What:** A **comprehensive, multi-step** research report on a complex topic.
- **Behaviour:**
  1. Splits the topic into 3–5 sub-questions.
  2. Gathers evidence for each (web search + reading pages).
  3. If sources disagree, shows both sides and picks the more reliable one.
- **Output format:**
  ```
  # Title
  ## Executive Summary
  ## Key Findings
  ## Detailed Analysis
  ## Contradictions & Uncertainties
  ## Conclusion
  ## Sources
  ```
- **Rule:** Uses at least 3 different sources. No making things up.
- **Prompt file:** `prompts/deep.md`

**Example question:** "Write a deep report on the state of solid-state batteries in 2025."

---

## `person` — Person / Username / Topic Research

- **What:** Research a **person** or **topic/thread** and find where it appears
  across the web.
- **Behaviour (does not stop early):**
  1. Extracts identity clues from a profile or topic URL (username, display
     name, bio, links, email).
  2. Searches with **many keys**: the username, the real name (in quotes), bio
     keywords, distinctive phrases.
  3. Runs `account_correlate` with the username **and** any name/bio clues — it
     surfaces **side accounts** and ranks each by a **0-100 similarity %**.
  4. Runs `multi_identity` (verified APIs first).
  5. Runs `forum_search` with the username and separately with the real name.
  6. Runs `user_posts` on Bluesky / Reddit / Mastodon.
  7. Uses `compare_profiles` to decide if two profiles are the same person.
- **Output format:** tables of found accounts (with **similarity %** and
  verified/unverified status), other sites, forum traces, cross-signals, and
  confidence + sources.
- **Important:** Public data only. Matches are **probabilistic** — it states
  confidence and evidence, and never treats an "unverified 200" as a real account.
  A high similarity % is a **lead**, not proof of identity.
- **Prompt file:** `prompts/person.md`

**Example question:** "Compare the public profiles for the example username `testuser`."

---

## How the mode is chosen in code

- Modes are listed in `core/prompts.py` (`MODES`).
- Your answer-language instruction is appended automatically when your language
  is not English (so answers come back in your language).
- Each mode's strategy text lives in `prompts/<mode>.md`.
- An unknown mode name falls back to the `normal` prompt. A missing prompt file
  contributes no text.

---

## Summary

| I want to... | Use |
|--------------|-----|
| have a conversation | `chat` (menu 3) |
| get a quick sourced answer | `simple` (menu 1) |
| search one website deeply | `site` |
| compare options | `compare` |
| investigate a complex topic thoroughly | `deep` |
| find a person's accounts | `person` |

---

[← Previous: 02 Getting Started](02-getting-started.md) · [Documentation index](README.md) · [Next: Tools →](04-tools.md)
