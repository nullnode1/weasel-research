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

---

## A tool says "Page failed..." / "timeout" / "HTTP 403"

These messages now tell you **why**. Common reasons:

| Message | Meaning / fix |
|---------|---------------|
| `timeout after 10s` | The site was slow. Try again, or read a different source. |
| `connection error: ...` | No internet, or DNS failed. Check your connection. |
| `HTTP 403` | The site blocks bots. Try `archive_lookup` on the URL instead. |
| `HTTP 404` | The page does not exist (wrong URL). |
| `blocked (SSRF): ...` | The URL points to localhost/private network and is refused for safety. |

> The agent is designed to **keep going**: if one page fails, it tries other
> sources. The reason is shown so you know what happened.

---

## A site is not found by `search_site`

- Use the **site name** exactly as in `sites/` (e.g. "GitHub"), or use the
  **domain** (e.g. `github.com`).
- If it still is not found, the site may not have a module. You can add one
  (see [Chapter 7](07-sites-languages-prompts.md)) or just use the domain.

---

## The interface text is in the wrong language

Settings → `5` (language). Pick your language (50 available). If some words stay
English, that language file is missing those keys — they fall back to English by
design. You can add translations (see [Chapter 7](07-sites-languages-prompts.md)).

---

## "config.json is invalid JSON" or "vault file is corrupted JSON"

One of your data files got damaged (e.g. edited by hand incorrectly).
- The app falls back to **defaults** so it still runs.
- To fix: edit the file to valid JSON, or delete it and re-enter your settings.
- Files live in `~/.deep_research/` (`config.json`, `user.json`).

---

## Token budget exceeded / answers get shorter

The app warns when the **token budget** for a run is exceeded and moves toward
finishing. To allow longer research:
- Settings → `8` (token budget): increase it.
- Settings → `7` (max tokens): increase the per-reply length.
- Be aware that larger values cost more with paid providers.

---

## I lost context in a long chat

Very long chats are trimmed to stay within limits. The conversation keeps going,
but the **oldest tool output** is shortened first (the app never deletes the
assistant/tool pairing). For a fresh start, leave chat and start a new session.

---

## Nothing is saved in `raporlar/`

- Research answers are saved as reports; **chat is not** saved as reports.
- Make sure you ran a **Research** (menu `1`), not Chat (menu `2`).
- The `raporlar/` folder is created automatically on the first save.

---

## How to see a clearer reason for any failure

The app records failure reasons. From a Python prompt inside the project folder:

```python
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

If all tests pass, the core library code is working. Network tools are not
tested here (they need internet), so a failure there is about connectivity or a
site blocking you, not about your install.

---

---

[← Previous: 09 Developer Guide](09-developer-guide.md) · [Documentation index](README.md) · [Next: FAQ →](11-faq.md)
