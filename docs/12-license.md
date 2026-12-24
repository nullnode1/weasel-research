# Chapter 12 — License & Contributing

> **Weasel Research documentation** · [Documentation index](README.md)


## License

Weasel Research is released under the **GNU General Public License v3.0**
(GPL-3.0).

What this means in plain words:

- **You can** use it for any purpose, study it, change it, and share it.
- **You must**, if you share it or a modified version, keep it under the same
  license and make the source code available.
- **You cannot** make a modified version proprietary (closed source).
- **There is no warranty.** The software is provided "as is".

The full legal text is the [`LICENSE`](../LICENSE) file in the project root. The
official text is available at <https://www.gnu.org/licenses/gpl-3.0.html>.

> If you prefer, a short summary for understanding only (not legal advice) is at
> <https://www.gnu.org/licenses/gpl-3.0.html#preamble>.

---

## Copyright notice

If you add the standard notice to new source files, use this pattern:

```text
Weasel Research
Copyright (C) 2026 nullnode1

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
```

---

## Contributing

Contributions are welcome. A simple workflow:

1. **Read** [Chapter 8 — Architecture](08-architecture.md) and
   [Chapter 9 — Developer Guide](09-developer-guide.md).
2. **Create a branch** for your change:
   ```bash
   git checkout -b my-feature
   ```
3. **Make the change.** Keep one tool = one job; never let a tool crash the
   agent; never hard-code secrets or absolute paths.
4. **Run the tests:**
   ```bash
   python3 -m unittest discover -s tests -v
   ```
5. **Add a test** if you added or changed core logic.
6. **Commit** with a clear message and open a
   [pull request on GitHub](https://github.com/nullnode1/weasel-research/pulls)
   (or push your branch).

### What makes a good contribution

- **Clarity** over cleverness. Code should be easy to read.
- **No regressions.** Run the tests before committing.
- **Explainable failures.** If something can fail, return *why*.
- **Data over code** where possible (add a site/language/prompt file instead of
  writing Python).

---

## Project facts (for the README)

- **Modes:** 8 (`mini`, `simple`, `chat`, `normal`, `site`, `compare`, `deep`, `person`)
- **Tools:** 27
- **Sites:** 153
- **Languages:** 50
- **Prompts:** 9 (`base.md` + 8 modes) plus 7 research strategies in `prompts/research_strategies/`
- **Providers:** 24
- **Tests:** Network-free `unittest` suite; run it to get the current count.
- **License:** GPL-3.0

---

## Credits

- **DeepSeek** — [github.com/deepseek-ai](https://github.com/deepseek-ai) — for the
  open models used during development and evaluation.
- **Contributors** of Weasel Research — see the repository's commit history.

---

Thank you for using Weasel Research. Go back to the
[documentation index](README.md).

---

[← Previous: 11 Faq](11-faq.md) · [Documentation index](README.md)
