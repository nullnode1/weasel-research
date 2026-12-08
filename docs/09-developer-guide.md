# Chapter 9 — Developer Guide

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter shows how to **extend** Weasel Research. Everything here is
optional; the app works without it. We go from the easiest changes to the most
involved.

---

## Before you start

- You should have read [Chapter 8 — Architecture](08-architecture.md).
- Run the tests to confirm a clean baseline:

  ```bash
  python3 -m unittest discover -s tests -v
  ```

---

## 1. Add a tool (Python)

A tool is a Python file with a `SCHEMA` (what the model sees) and a `run(args)`
function (what runs).

### Step 1 — create the file

Create `tools/hello.py`:

```python
# tools/hello.py - a tiny example tool
from core.security import sanitize_text
from tools.common import safe_get, last_error

SCHEMA = {
    "type": "function",
    "function": {
        "name": "hello",
        "description": "Return a greeting for a name (example tool).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Who to greet"},
            },
            "required": ["name"],
        },
    },
}


def run(args: dict) -> str:
    name = str(args.get("name", "")).strip()
    if not name:
        return "Name is empty."
    return f"Hello, {name}!"
```

### Step 2 — register it

Open `tools/registry.py` and add two lines:

```python
from tools import (
    ...,
    hello,            # 1) import it
)

_MODULES = {
    ...,
    "hello": hello,   # 2) map a name to it
}
```

### Step 3 — test it

```python
python3 -c "from tools.registry import execute; print(execute('hello', {'name': 'World'}))"
```

You should see `Hello, World!`. The next time the agent runs, it can call `hello`.

### Rules for good tools

- **Always return a string.** That string is what the model sees.
- **Never crash.** Wrap risky work in `try/except` and return a short reason.
- **Say why on failure.** Use `last_error()` from `common.py` so the reason
  (timeout, HTTP 403, ...) is visible.
- **Use `safe_get()`** for HTTP (it enforces SSRF protection and retries).
- **Keep it focused.** One tool = one job.
- **Cap output size.** Use `sanitize_text(..., max_len)` so you do not flood the
  model with tokens.

---

## 2. Add a site module (no code)

See [Chapter 7 — Sites](07-sites-languages-prompts.md). In short:

1. Create `sites/mysite.json`.
2. Fill `name`, `domain`, `search` (`{q}`), `profile` (`{u}`), and `tags`.
3. Done — `list_sites`, `search_site`, `multi_identity`, `forum_search` pick it up
   automatically.

---

## 3. Add a language (no code)

See [Chapter 7 — Languages](07-sites-languages-prompts.md). In short:

1. Copy `languages/en.json` to `languages/<code>.json`.
2. Translate the values; set `_meta` (native, name, agents, rtl).
3. Done — it appears in the language picker.

---

## 4. Add a provider (no code)

See [Chapter 5 — Providers](05-providers.md). In short:

1. Open `data/providers.json`.
2. Add an entry under `providers`:

```json
"my_provider": {
  "name": "My Provider",
  "base_url": "https://api.example.com/v1",
  "model": "my-model",
  "type": "openai",
  "key_name": "my_provider_api_key",
  "needs_key": true,
  "note": "Optional note"
}
```

3. Choose it in Settings → provider. It appears in the list automatically.

Use `"type": "openai"` for any OpenAI-compatible API, and `"type": "anthropic"`
only for Claude-style APIs.


---

## 5. Add a mode (small code + prompt file)

A mode = a prompt file + an entry in two lists.

1. Create `prompts/mymode.md` (English), e.g.:

   ```text
   TASK MODE: MY MODE
   Describe what the agent should do, step by step.
   OUTPUT FORMAT:
   ## Something
   ## Sources
   ```

2. Add `"mymode"` to `MODES` in `core/prompts.py`.
3. Add a display name for the mode to the language files under the key
   `"mode.mymode"` (e.g. in `languages/en.json`).

The mode now appears in the mode picker and uses your prompt.

---

## 6. Edit prompts

Prompts are plain Markdown in `prompts/`. Keep the `base.md` rules (especially
the prompt-injection defense) and the structure. Prompts are cached at runtime;
restart the app after editing, or call `core.prompts.reload()` in a script.

---

## 7. Writing tests

Tests use Python's built-in `unittest` (no extra library needed). They live in
`tests/`.

Run all tests:

```bash
python3 -m unittest discover -s tests -v
```

Run one file:

```bash
python3 -m unittest tests.test_core -v
```

### What is already covered

`tests/test_core.py` covers:

- `is_safe_url` (blocks localhost/private/bad schemes, allows public).
- `safe_write_report` (writes inside reports, sanitizes `..`).
- i18n fallback (missing key → key, unknown language → English).
- `get_site` (exact match, empty query).
- `_trim_history` (keeps tool_call pairing, truncates long tool content).
- `_safe_args` (dict, valid/invalid/non-dict JSON).
- `safe_get` diagnostics (SSRF block sets a reason).

To add a test, write a `unittest.TestCase` class with `test_...` methods in a
`test_*.py` file under `tests/`.

---

## 8. Code conventions

If you want to contribute code, follow the style already used:

- **Section headers** with `# ===` banner comments at the top of files.
- **Short docstrings** ("what" and "why").
- **English identifiers** for functions/variables.
- **Never let a tool crash the agent** — catch and return a reason.
- **Never hard-code secrets or absolute paths.** Use `Path.home()` for user data.
- **User data goes in `~/.deep_research/`**, project data stays in the repo.
- **Reports only in `raporlar/`** via `safe_write_report()`.

---

## 9. Diagnostics: `last_error()`

When something fails (HTTP, config, vault), the app records **why** so a generic
"error" never hides the cause. Key helpers:

- `tools.common.last_error()` — reason the last HTTP request failed
  (SSRF block, timeout, connection error, HTTP code).
- `tools.common.safe_get(..., diag={})` — per-call dict that receives
  `diag["error"]` (thread-safe; use this inside thread pools).
- `core.config.last_error()` / `core.vault.last_error()` — why a load failed
  (e.g. "config.json is invalid JSON at line 3").

Use these in your own tools/modules so failures stay explainable.

---

---

[← Previous: 08 Architecture](08-architecture.md) · [Documentation index](README.md) · [Next: Troubleshooting →](10-troubleshooting.md)
