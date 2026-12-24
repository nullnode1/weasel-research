# Chapter 11 — FAQ

> **Weasel Research documentation** · [Documentation index](README.md)


Frequently asked questions, in plain words.

---

**Q: Is Weasel Research free?**
The software is free and open source (GPL-3.0). Hosted providers may charge for
usage. Local inference with Ollama or LM Studio does not incur a hosted API
charge; web tools still need a connection.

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
The vault at `~/.deep_research/user.json` stores keys in plaintext with
restrictive permissions where supported. Provider calls use the configured
endpoint; remote requests require HTTPS and do not follow redirects. Keep the
vault private.

---

**Q: Where are my reports saved?**
In the `raporlar/` folder inside the project, as Markdown files. Open them from
the menu (main menu → `5`) or with any text editor. If a filename is already in
use, the app saves the new report with a numbered suffix.

---

**Q: Does chat save reports automatically?**
Chat is kept in memory during the session and is not saved automatically.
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
The agent may check an archived copy or other public sources. In a
browser-enabled mode with Playwright installed, it can open a visible browser.
If a CAPTCHA appears, the user solves it. Quick answer and `--mini` do not
open a browser.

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

- **`1` Quick answer** — the `simple` mode. Ten tools, **no browser**, and a
  default five-round ceiling. Reports are saved on request.
- **`2` Start research** — the `deep` mode in autopilot. A broader tool set, and
  every answer is saved as a report in `raporlar/`.
- **`3` Chat** — the `chat` mode. Broad tool set, a 15-round ceiling, keeps
  context across turns, saves only when you ask.

The round ceiling and token budget both limit research. The final round is
reserved for answering. Adjust these ceilings in **Settings → `10`**.

See [Chapter 3 — Modes](03-modes.md) for all eight modes, including `--mini`.

---

**Q: Does the agent know today's date?**
The app supplies the system's current local date for each question. A date is
context for checking time-sensitive claims; it does not confirm that a
scheduled event happened.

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
