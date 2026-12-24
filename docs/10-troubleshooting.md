# Chapter 10 — Troubleshooting

> **Weasel Research documentation** · [Documentation index](README.md)


Something not working? Find your problem below. Each entry says what you see and
how to fix it.

---

## The app will not start

### `python3: command not found`
Python is not installed or not on your PATH.
- Install Python 3.9+ (see [Chapter 1](01-installation.md)).
- On Windows try `python` instead of `python3`.

### `ModuleNotFoundError: No module named 'rich'` (or `requests`, `bs4`)
The libraries are not installed. Run:
```bash
python3 -m pip install -r requirements.txt
```
If you use a virtual environment, make sure it is **activated** first.

### `No such file or directory: main.py`
You are not in the project folder. `cd` into it first (where `main.py` lives).

---

## I cannot add or use an API key

### Status bar shows `key ✘`
- Go to Settings → `2` (api key) and paste the key for the **current** provider.
- Make sure the provider you selected matches the key (an OpenAI key does not
  work for Anthropic).

### "No API key for this provider"
The provider needs a key but none is set. Add one, or choose a **local** provider
(Ollama / LM Studio) which needs no key.

### My key was accepted but requests fail with `401` / `403`
The key is wrong, expired, or lacks permission. Create a new key on the provider's
website.

---

## The answer is an error like `API error 404` or "model not found"

The **model name** does not exist on the current provider.
- Settings → `3` (model) → type a model the provider actually supports.
- Names are **case-sensitive** and must match exactly.
- When you switch provider, the model resets to that provider's default; if you
  typed a custom model earlier, set it again for the new provider.

### `Invalid provider base_url` or `API error 301/302/307/308`

Set the final base URL under **Settings → `4`**. Remote model endpoints must
use HTTPS; HTTP is allowed for loopback servers such as `http://localhost:11434/v1`.
The app does not follow provider redirects. Check the provider's current API path.

---

## A tool says "Page failed..." / "timeout" / "HTTP 403"

These messages now tell you **why**. Common reasons:

| Message | Meaning / fix |
|---------|---------------|
| `timeout after 10s` | The site was slow. Try again, or read a different source. |
| `connection error: ...` | No internet, or DNS failed. Check your connection. |
| `HTTP 403` | The site refused access. Try an archived copy or, in a browser-enabled mode, the visible browser when appropriate. |
| `HTTP 404` | The page does not exist (wrong URL). |
| `blocked (SSRF): ...` | The destination is restricted or cannot be resolved to public addresses. Check the URL and DNS. |

> The agent is designed to **keep going**: if one page fails, it tries other
> sources. The reason is shown so you know what happened.

---

## `search_site` returns no relevant results

- Use the **site name** exactly as in `sites/` (e.g. "GitHub"), or use the
  **domain** (e.g. `github.com`).
- An uncatalogued domain is allowed. If the search returns nothing, try a
  different query for that domain or open a known result URL directly. Missing
  search hits do not mean the site has no matching pages.

---

## The optional browser does not open or finish loading

- Install Playwright and the selected browser engine as described in
  [Installation](01-installation.md#optional-install-the-visible-browser).
- Use a desktop session. The tool uses a temporary browser context and permits
  verified public HTTP(S) destinations through its proxy.
- If the visible browser displays a CAPTCHA, solve it there. Quick answer and
  `--mini` do not launch the browser.

---

## The interface text is in the wrong language

Settings → `5` (language). Pick your language (50 available). If some words stay
English, that language file is missing those keys — they fall back to English by
design. You can add translations (see [Chapter 7](07-sites-languages-prompts.md)).

---

## "config.json is invalid JSON" or "vault file is corrupted JSON"

One of your data files got damaged (e.g. edited by hand incorrectly).
- The app falls back to **defaults** so it still runs.
- Back up the file, then restore a valid copy or correct the JSON. A vault that
  cannot be read is not overwritten automatically.
- Files live in `~/.deep_research/` (`config.json`, `user.json`).

---

## Token budget exceeded / answers get shorter

When cumulative usage reaches the **token budget**, the app stops running tools
and can still request a final answer. To allow longer research:
- Settings → `8` (token budget): increase it.
- Settings → `10` (round limits): increase the relevant ceiling if research is
  hitting the round limit before the budget. Settings → `7` controls per-reply
  length, not research rounds.
- Be aware that larger values cost more with paid providers.

---

## I lost context in a long chat

Long chats shorten old tool output and can omit complete older turns from the
model's request. The local transcript still exists, but the model may not see
its full contents. Restate the relevant detail or source URL in the new question.
If the model uses the wrong current date, check the computer's clock and time zone.

---

## Nothing is saved in `raporlar/`

- **Start research** (menu `2`) saves its answer automatically. In chat,
  ask the agent to save a report.
- The `raporlar/` folder is created automatically on the first save.
- An existing filename is kept; look for the numbered filename shown by the app.

---

## How to see a clearer reason for any failure

The app records failure reasons. From a Python prompt inside the project folder:

```bash
python3
```
```python
from tools.common import safe_get, last_error
safe_get("https://example.com")
print(last_error())            # None if ok, or the reason
```

For config/vault:

```python
from core import config, vault
config.load_config(); print(config.last_error())
vault.last_session(); print(vault.last_error())
```

---

## Running the tests to check your installation

```bash
python3 -m unittest discover -s tests -v
```

Network and browser behaviour is tested with mocks and fixtures. The suite does
not certify live provider access, browser compatibility, or site availability.

---

---

[← Previous: 09 Developer Guide](09-developer-guide.md) · [Documentation index](README.md) · [Next: FAQ →](11-faq.md)
