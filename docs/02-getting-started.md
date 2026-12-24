# Chapter 2 — Getting Started

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter walks you through your **first session** from start to finish.
We assume you finished [Chapter 1](01-installation.md).

---

## Step 1 — Start the app

```bash
python3 main.py
```

An interactive terminal shows a short **boot animation**, then a centered
dashboard with mint and lavender accents. The main actions and the session
panel sit side by side in a wide terminal and stack in a narrow one. Settings,
saved reports, help, and quit are listed below.

The session panel shows your provider, model, key status, token budget, and
language. `✔` means a key is stored for the current provider; `✘` means you
still need to add one. Key presence does not verify that the provider accepts it.

---

## Step 2 — Add an API key

An **API key** authenticates the app to a provider that requires one. Local
servers can run without a key.

1. In the main menu, type `4` and press Enter → opens **Settings**.
2. Type `1` to choose a **provider** (or keep the default).
3. Type `2` to enter your **API key**. Paste the key and press Enter.
   The key is hidden while you type.
4. Press `0` to go back.

Where do I get a key?
- Each provider's website gives you a key. See [Chapter 5 — Providers](05-providers.md).
- If you use a **local** provider (Ollama or LM Studio), you may not need a key.

> The key is saved in a private file (`~/.deep_research/user.json`) that only
> your user account can read. See [Chapter 6](06-settings.md).

---

## Step 3 — Run your first research

The main menu has three ways in:

```text
  1    Quick answer      ← fast: no browser window opens
  2    Start research    ← full research, saves a report
  3    Chat (automatic)  ← multi-turn conversation
```

1. Type `1` for a **quick answer** (recommended for a first try). It uses a small
   tool set and never opens a browser window.
2. Type your question, for example:

   ```text
   What is quantum computing?
   ```

3. Press Enter. Your message appears in a centered mint bubble. A live card
   shows the active model and the current phase. When tools run, the card adds
   recent tool activity and token usage.
4. The reply appears in a centered lavender bubble of the same width. Markdown
   headings, lists, and tables are rendered, and the session token count is
   shown underneath. It is a running total including input, not just the latest
   reply. Tool activity stays visible after a tool-assisted reply.
5. Type another question, or type `exit` to return to the menu.
6. In **Quick answer** and **Chat**, slash commands help without calling the
   model: `/help` shows commands, `/status` shows the active model and token
   usage, `/clear` redraws the screen without forgetting the conversation, and
   `/exit` leaves the chat.

> There is **no mode picker**: the agent decides how deep to research. "Start
> research" (`2`) saves each answer as a Markdown report; "Quick answer" (`1`) and
> "Chat" (`3`) keep the conversation and save only when you ask
> ("save this as a report"). See [Chapter 3 — Modes](03-modes.md).

---

## Step 4 — Read and save

- In **Start research** (`2`) the answer is automatically saved as a **report**
  file in the `raporlar/` folder, and the path is printed under the answer.
- In **Quick answer** (`1`) and **Chat** (`3`) nothing is written unless you ask
  for it — say *"save this as a report"* and the agent saves it.
- In **Start research**, press Enter after an answer to return to the question
  prompt. Leave the question blank to go back to the menu. In chat, keep typing
  at the prompt or use `/exit` to return.

To read saved reports later: main menu → `5` (Saved reports).
When a filename already exists, a numbered suffix preserves the earlier file.

> **CLI shortcuts:** `python3 main.py --mini` starts the compact mode for small
> local models, `--lang tr` overrides the UI language for one run, and
> `--version` prints the version.

---

## The main menu

| Key | Option | What it does |
|-----|--------|--------------|
| `1` | Quick answer | Small tool set, no browser window, 5 model rounds by default |
| `2` | Start research | Full research run; the answer is saved as a Markdown report |
| `3` | Chat | Multi-turn conversation; remembers context, saves only when you ask |
| `4` | Settings | Provider, key, model, language, limits |
| `5` | Saved reports | List and open saved reports |
| `6` | Help | Menu map, all eight modes, all 27 tools, security tips |
| `0` | Quit | Exit the app |

Use `0` or Enter to leave Settings. In the provider/language pickers and saved
reports, an empty selection goes back. In Quick answer and Chat, use `/exit`.

---

## Quick answer vs Research vs Chat

All three ask the agent a question; they differ in **budget** and **saving**.

- **Quick answer** (menu `1`) → the `simple` mode. Ten tools, **no browser**,
  and a configurable round ceiling (default 5). It keeps conversation context and
  nothing is written to disk unless you ask. Best for a first try and for
  questions that one search can settle.
- **Start research** (menu `2`) → the `deep` mode in autopilot. A broader tool set,
  the agent decides how deep to go, and **each answer is saved as a report** under
  `raporlar/`. Best when you want evidence you can re-read later.
- **Chat** (menu `3`) → the `chat` mode. A broad tool set and a default 15-round
  ceiling. Long chats may send only excerpts from older turns to the model.
  Ask "save this as a report" when you want a file.

The round ceiling counts model requests, including the final answer round.
See [Settings](06-settings.md#what-each-setting-does) to change it or the token
budget.

There is **no mode picker** any more. The remaining modes (`normal`, `site`,
`compare`, `person`) are still available to the agent and are described in
[Chapter 3 — Modes](03-modes.md).

---

## Summary

1. `python3 main.py`
2. Settings (`4`) → provider → key → back
3. Quick answer (`1`) for a fast try, Start research (`2`) for a saved report.

---

[← Previous: 01 Installation](01-installation.md) · [Documentation index](README.md) · [Next: Modes →](03-modes.md)
