# Chapter 3 — Modes

> **Weasel Research documentation** · [Documentation index](README.md)


A **mode** tells the agent **how** to answer. Different questions need different
strategies: a quick fact, a deep report, a comparison, a person search, etc.

There are **6 modes**. You choose one when you start research (main menu → `1`)
or you use Chat directly (main menu → `2`).

Each mode is powered by a **prompt file** in the `prompts/` folder
(see [Chapter 7](07-sites-languages-prompts.md)). The prompt is the set of
instructions the agent follows.

---

## Quick overview

| Mode | One-line purpose | Good for |
|------|------------------|----------|
| `chat` | Free, multi-turn conversation | Back-and-forth, follow-up questions |
| `normal` | A sourced answer to a question | Everyday questions |
| `site` | Deep search inside one website | "Search only on this site" |
| `compare` | Side-by-side table + verdict | "A vs B" decisions |
| `deep` | Long, multi-step sourced report | Complex topics |
| `person` | Find a username across sites | People / username research |

---

## `chat` — General Chat (automatic)

- **What:** A continuous conversation. You can send many messages; the agent
  **remembers** everything you said and keeps context.
- **Behaviour:** It decides on its own whether to answer from memory or to use
  tools (search, read a page, etc.). You do not pick tools.
- **Saved?** No. Chat is not saved as a report.
- **How to leave:** type `exit` or press Enter on an empty line.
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
  3. Runs `multi_identity` (verified APIs first).
  4. Runs `forum_search` with the username and separately with the real name.
  5. Runs `user_posts` on Bluesky / Reddit / Mastodon.
  6. Uses `compare_profiles` to decide if two profiles are the same person.
- **Output format:** tables of found accounts (with verified/unverified status),
  other sites, forum traces, cross-signals, and confidence + sources.
- **Important:** Public data only. Matches are **probabilistic** — it states
  confidence and evidence, and never treats an "unverified 200" as a real account.
- **Prompt file:** `prompts/person.md`

**Example question:** "Find the accounts of the username 'janedoe' on forums and platforms."

---

## How the mode is chosen in code

- Modes are listed in `core/prompts.py` (`MODES`).
- Your answer-language instruction is appended automatically when your language
  is not English (so answers come back in your language).
- Each mode's strategy text lives in `prompts/<mode>.md`.
- If a prompt file is missing, `normal` is used as a fallback.

---

## Summary

| I want to... | Use |
|--------------|-----|
| have a conversation | `chat` (menu 2) |
| get a quick sourced answer | `normal` |
| search one website deeply | `site` |
| compare options | `compare` |
| investigate a complex topic thoroughly | `deep` |
| find a person's accounts | `person` |

---

[← Previous: 02 Getting Started](02-getting-started.md) · [Documentation index](README.md) · [Next: Tools →](04-tools.md)
