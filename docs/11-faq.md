# Chapter 11 — FAQ

> **Weasel Research documentation** · [Documentation index](README.md)


Frequently asked questions, in plain words.

---

**Q: Is Weasel Research free?**
The **software** is free and open source (GPL-3.0). The **AI provider** may
charge for usage. You can also use a **local** provider (Ollama / LM Studio)
which is free and offline.

---

**Q: Does it work offline?**
The interface, settings, and local models work offline. Web search, reading
pages, and any internet-based provider need a connection. With a local model you
get offline answers, but web tools still need the internet.

---

**Q: Which provider should I pick?**
- Want cheap + smart: **DeepInfra / DeepSeek** (the default).
- Want best quality: **OpenAI** or **Anthropic**.
- Want free + offline: **Ollama** or **LM Studio**.

---

**Q: Is my API key safe?**
Keys are stored in `~/.deep_research/user.json`, readable only by your user
(permission `600`). They are sent only to the provider you chose. Never share
that file.

---

**Q: Where are my reports saved?**
In the `raporlar/` folder inside the project, as Markdown files. Open them from
the menu (main menu → `5`) or with any text editor.

---

**Q: Why does chat not save reports?**
Chat is meant for free conversation and is deliberately not saved as reports.
Use **Research** (menu `2`) when you want a saved, sourced answer — or say "save
this as a report" and the agent saves it via its `save_report` tool.

---

**Q: How many languages are supported?**
50 for the interface and answers. Missing words fall back to English. You can add
or edit languages in `languages/`.

---

**Q: How many sites do the tools know?**
153 site modules in `sites/`, covering search, news, code, education, forums,
shopping, data, papers and media. Add your own as a JSON file.

---

**Q: What is the difference between "verified" and "unverified"?**
"Verified" means a real API confirmed an account exists. "Unverified" means only
an HTTP 200 was received, which may be a placeholder page — so it is **not**
treated as proof.

---

**Q: Can it find a person?**
It can gather **public** information (public profiles, public posts, public
links) and estimate whether accounts belong to the same person. It never
claims certainty; matches are probabilistic, and you should confirm by eye.

---

**Q: Does it download files or torrents?**
No. `torrent_search` reads **metadata only** (titles, seed counts). It does not
download anything.

---

**Q: What happens when the web page is blocked (Cloudflare/403)?**
The agent may use `archive_lookup` (Wayback Machine) to read an older copy. If
that fails, it moves on to other sources and tells you what it could not read.

---

**Q: Can I use my own model?**
Yes. Add a provider in `data/providers.json` with its `base_url` and `model`
(OpenAI-compatible), or use `openai_custom` / `custom_local`.

---

**Q: How do I change the answer style?**
Set the mode (each mode has a strategy) and edit the matching prompt file in
`prompts/`. Lower `temperature` makes answers more focused.

---

**Q: What is the difference between Quick answer, Start research, and Chat?**
The main menu offers three ways in:

- **`1` Quick answer** — the `simple` mode. Eleven tools, **no browser**, a
  5-round ceiling. Fastest, and nothing is saved unless you ask.
- **`2` Start research** — the `deep` mode in autopilot. The full tool set, and
  every answer is saved as a report in `raporlar/`.
- **`3` Chat** — the `chat` mode. Broad tool set, a 15-round ceiling, keeps
  context across turns, saves only when you ask.

In every case the **token budget** is the real stop, not the round ceiling, and
you can adjust the round ceilings in **Settings → `10`**.

See [Chapter 3 — Modes](03-modes.md) for the full list of seven modes.

---

**Q: Something failed — where is the reason?**
Every failure carries a **reason** now (e.g. "timeout", "HTTP 403", "invalid
JSON"). See [Chapter 10 — Troubleshooting](10-troubleshooting.md) and the
`last_error()` helpers.

---

**Q: Is there a graphical interface?**
No. It is a **terminal** app, but it draws a clean, live panel (spinner, timer,
tool log, token bar) so it feels lively.

---

**Q: How do I contribute?**
See [Chapter 12 — License & Contributing](12-license.md) and
[Chapter 9 — Developer Guide](09-developer-guide.md).

---

---

[← Previous: 10 Troubleshooting](10-troubleshooting.md) · [Documentation index](README.md) · [Next: License & Contributing →](12-license.md)
