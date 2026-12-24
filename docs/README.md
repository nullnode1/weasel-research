<div align="center">

# Weasel Research Documentation

**User handbook · Reference · Developer guide**

A practical guide to installing, configuring, using, and extending Weasel Research.

[GitHub repository](https://github.com/nullnode1/weasel-research) · [Project overview](../README.md) · [Quick installation](01-installation.md) · [Developer guide](09-developer-guide.md)

</div>

---

## Welcome

Weasel Research is a modular research assistant that runs in a terminal. It can use an AI provider together with a collection of research tools to search the web, read pages, query configured sites, and organise findings into answers and Markdown reports.

This handbook is written for both first-time users and developers. It starts with the basics, then moves into the application's modes, tools, configuration files, architecture, and extension points.

## Choose your starting point

| If you want to… | Start here |
|---|---|
| Install and launch the application | [Chapter 1 — Installation](01-installation.md) |
| Configure a provider and run your first query | [Chapter 2 — Getting Started](02-getting-started.md) |
| Understand which research mode to use | [Chapter 3 — Modes](03-modes.md) |
| Learn what each research tool does | [Chapter 4 — Tools](04-tools.md) |
| Configure hosted or local AI models | [Chapter 5 — Providers & Models](05-providers.md) |
| Understand settings, stored data, and reports | [Chapter 6 — Settings & Data Files](06-settings.md) |
| Add or edit site definitions, languages, and prompts | [Chapter 7 — Sites, Languages & Prompts](07-sites-languages-prompts.md) |
| Understand the source code and request flow | [Chapter 8 — Architecture](08-architecture.md) |
| Extend the application | [Chapter 9 — Developer Guide](09-developer-guide.md) |
| Diagnose an error | [Chapter 10 — Troubleshooting](10-troubleshooting.md) |
| Find a quick answer | [Chapter 11 — FAQ](11-faq.md) |
| Review the license or contribute | [Chapter 12 — License & Contributing](12-license.md) |

## Complete chapter index

| # | Chapter | Coverage |
|---:|---|---|
| 01 | [Installation](01-installation.md) | Python, project files, dependencies, virtual environments, and launch |
| 02 | [Getting Started](02-getting-started.md) | First run, settings, API keys, quick answer, research, reports, and chat |
| 03 | [Modes](03-modes.md) | The eight modes and their intended use cases |
| 04 | [Tools](04-tools.md) | All 27 tools, including search ranking, the visible browser, and sitemap discovery |
| 05 | [Providers & Models](05-providers.md) | Hosted and local endpoints, API keys, and HTTPS requirements |
| 06 | [Settings & Data Files](06-settings.md) | Round and token limits, configuration, the vault, and report storage |
| 07 | [Sites, Languages & Prompts](07-sites-languages-prompts.md) | Site templates, translations, and prompt assembly |
| 08 | [Architecture](08-architecture.md) | Request lifecycle, conversation history, and network safeguards |
| 09 | [Developer Guide](09-developer-guide.md) | Adding tools, sites, languages, providers, and modes; testing |
| 10 | [Troubleshooting](10-troubleshooting.md) | Common setup, provider, network, and data errors |
| 11 | [FAQ](11-faq.md) | Common usage and capability questions |
| 12 | [License & Contributing](12-license.md) | GPL-3.0, copyright notices, and contribution workflow |

## Quick launch reference

From the project root — the directory containing `main.py` — run:

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

Use `python3 main.py --mini` for a compact chat with six tools and no browser.

For a clean installation, a Python virtual environment is recommended. The full walkthrough is in [Chapter 1](01-installation.md).

## Documentation conventions

- **Commands** are shown in fenced code blocks and should be run from the stated directory.
- **File paths** are written relative to the project root unless a home-directory path is shown (for example, `~/.deep_research/`).
- **Optional steps** are labelled as optional.
- **External services** may change their APIs, access rules, or pricing independently of this project.

> **Accuracy note:** This documentation describes the project as represented by the accompanying source tree. Provider availability, website behaviour, and third-party service policies can change over time.

---

[Back to the project README](../README.md) · [License](../LICENSE)
