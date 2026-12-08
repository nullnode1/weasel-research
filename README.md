<div align="center">

<img src="Logo.png" alt="Weasel Research" width="180">

# Weasel Research

**A modular, multi-provider research agent for the terminal.**

Search the web, inspect sources, investigate public profiles, and produce structured, source-aware research — all from a clean, multilingual CLI.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=flat-square)](LICENSE)
[![Tools](https://img.shields.io/badge/Tools-17-555555?style=flat-square)](docs/04-tools.md)
[![Site modules](https://img.shields.io/badge/Site%20modules-151-555555?style=flat-square)](docs/07-sites-languages-prompts.md)
[![Languages](https://img.shields.io/badge/Languages-50-555555?style=flat-square)](docs/07-sites-languages-prompts.md)
[![Providers](https://img.shields.io/badge/Providers-22-555555?style=flat-square)](docs/05-providers.md)

[Documentation](docs/README.md) · [Installation](docs/01-installation.md) · [Getting started](docs/02-getting-started.md) · [Developer guide](docs/09-developer-guide.md)

</div>

---

## Overview

Weasel Research is a Python-based research assistant that runs in your terminal. Give it a question and it can search the web, read pages, query configured sites, consult selected public data sources, and assemble an answer using the AI provider you configure.

The project is **modular and data-driven**. Providers, site definitions, interface languages, and mode-specific prompts are maintained in separate files, so many customizations do not require changes to the application code.

> **Important:** Weasel Research is a research aid, not an identity-verification service or a substitute for source evaluation. Public-profile matching is probabilistic, and search results may be incomplete or inaccurate. Review important findings against their original sources.

## Highlights

| Area | Capabilities |
|---|---|
| Research modes | Six modes: `chat`, `normal`, `site`, `compare`, `deep`, and `person` |
| Research tools | 17 tools for web search, page reading, site search, public-profile research, archives, and more |
| Site catalogue | 151 JSON-based site modules, including forums, news, code, education, shopping, and research sources |
| Interface languages | 50 language files, with English fallback for missing strings |
| AI providers | 22 configurable providers, including hosted APIs and local model servers |
| Prompt system | Shared base instructions plus a separate prompt file for each mode |
| Reports | Research results can be saved as Markdown files |
| Terminal UI | Rich-powered interface with status information and live research activity |
| Extensibility | Add site definitions, languages, providers, and prompts without redesigning the core |

## Research modes

| Mode | Purpose |
|---|---|
| `chat` | Multi-turn conversation with automatic tool selection. Chat sessions are not saved as research reports. |
| `normal` | Answer a question with relevant research and sources. |
| `site` | Focus research on a particular site or domain. |
| `compare` | Compare subjects and present the findings side by side. |
| `deep` | Perform a broader, multi-step research task and produce a structured report. |
| `person` | Explore publicly available usernames, profiles, posts, and related topics. Results are leads, not proof of identity. |

See [Modes](docs/03-modes.md) for detailed behaviour and usage guidance.

## Quick start

### Requirements

- Python 3.9 or newer
- Internet access for web-based research and hosted AI providers
- An API key for the hosted provider you choose, or a running local model server

### 1. Get the project

Clone the repository or download and extract its ZIP archive. Open a terminal in the project directory — the directory containing `main.py`.

```bash
git clone <repository-url>
cd weasel-research-main
```

Replace `<repository-url>` with the repository's actual clone URL.

### 2. Create an isolated environment (recommended)

```bash
python3 -m venv .venv
```

Activate it:

```bash
# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Launch

```bash
python3 main.py
```

Open **Settings** in the application to select a provider, model, language, and API key. Then choose **Research** and select a mode.

> New to terminals or Python? Follow the complete [Installation guide](docs/01-installation.md), then continue with [Getting Started](docs/02-getting-started.md).

## Tools

The agent exposes 17 tools through a central registry.

| Tool | Description |
|---|---|
| `web_search` | Search the web using multiple search sources and relevance filtering |
| `read_page` | Retrieve and extract readable page text |
| `search_site` | Search a configured site module or domain |
| `snapshot_page` | Save a cleaned text snapshot of a page |
| `list_sites` | Browse available site modules |
| `user_posts` | Retrieve publicly available posts from supported platforms |
| `multi_identity` | Check usernames across configured platforms, separating verified API results from unverified HTTP responses |
| `forum_search` | Search configured forums for usernames or topics |
| `wikipedia` | Retrieve a Wikipedia summary |
| `file_search` | Search for files through supported online sources |
| `torrent_search` | Retrieve torrent listing metadata only; it does not download files |
| `extract_links` | Extract links and email addresses from a page |
| `username_variants` | Generate possible username variants from supplied terms |
| `discourse_profile` | Read public Discourse profile data through its JSON endpoint |
| `topic_hunt` | Look for other pages containing a matching title or quotation |
| `compare_profiles` | Compare public profile text and links for overlap |
| `archive_lookup` | Look up an archived page through the Wayback Machine |

See the [Tools reference](docs/04-tools.md) for limitations and implementation details.

## Providers and models

The provider registry currently contains 22 entries. It includes hosted services such as OpenAI, Anthropic, DeepSeek, Google Gemini, Groq, OpenRouter, and DeepInfra, as well as local or self-hosted options such as Ollama, LM Studio, and compatible endpoints.

- Provider definitions live in `data/providers.json`.
- The active model and connection settings are managed through the application settings.
- Hosted providers may charge for API usage; pricing and availability are controlled by each provider.
- Local inference requires the relevant model server to be installed and running.

See [Providers & Models](docs/05-providers.md) for setup details.

## Configuration and data

| Location | Purpose |
|---|---|
| `data/providers.json` | Provider definitions and default model information |
| `~/.deep_research/config.json` | User configuration such as provider, model, language, and limits |
| `~/.deep_research/user.json` | Stored API keys, integrity fingerprints, and remembered session data |
| `languages/` | Interface translation files |
| `sites/` | JSON site and platform definitions |
| `prompts/` | Shared and mode-specific model instructions |
| `raporlar/` | Markdown research reports created by the application |

The application stores user configuration under the home directory. API-key files are written with restrictive permissions where the operating system supports them. SHA-256 fingerprints help detect accidental file corruption; they are **not** a tamper-proof security mechanism.

For details, see [Settings & Data Files](docs/06-settings.md).

## Project structure

```text
weasel-research-main/
├── main.py              # Application entry point
├── core/                # Configuration, agent, chat, LLM, security, and vault
├── tools/               # Research tools and tool registry
├── ui/                  # Terminal screens, widgets, theme, and animations
├── data/                # Provider registry
├── languages/           # Interface language files
├── sites/               # Site and platform definitions
├── prompts/             # Base prompt and mode-specific prompts
├── docs/                # User and developer documentation
├── tests/               # Unit tests
├── raporlar/            # Generated Markdown reports
├── requirements.txt     # Python dependencies
└── LICENSE              # GNU GPL v3.0
```

## Development

Run the test suite from the project root:

```bash
python3 -m unittest discover -s tests -v
```

The current tests cover local application logic. Network-dependent behaviour may still depend on connectivity, provider availability, rate limits, and the policies of external websites.

For extension points and contribution workflow, see the [Developer Guide](docs/09-developer-guide.md) and [License & Contributing](docs/12-license.md).

## Security and responsible use

Weasel Research includes safeguards such as HTTP/HTTPS-only URL handling, checks against localhost and private-network targets, download sanitization, and path-safe report writing. These controls reduce risk but do not make every external source or operation risk-free.

- Respect website terms, robots policies, rate limits, and applicable laws.
- Use public information only where you have a legitimate reason to access it.
- Do not treat username matches or profile similarity scores as definitive identity evidence.
- Verify important claims with the original source and independent references.
- Never share your API-key vault or commit secrets to version control.

## Documentation

The documentation is organised as a step-by-step handbook, from first installation to development.

| Chapter | Topic |
|---|---|
| [01 · Installation](docs/01-installation.md) | Python, dependencies, virtual environments, and first launch |
| [02 · Getting Started](docs/02-getting-started.md) | First run, settings, API keys, and first research task |
| [03 · Modes](docs/03-modes.md) | How the six operating modes differ |
| [04 · Tools](docs/04-tools.md) | Reference for all 17 tools |
| [05 · Providers & Models](docs/05-providers.md) | Hosted and local model providers |
| [06 · Settings & Data Files](docs/06-settings.md) | Configuration, vault, reports, and language |
| [07 · Sites, Languages & Prompts](docs/07-sites-languages-prompts.md) | Data-driven customisation |
| [08 · Architecture](docs/08-architecture.md) | Internal modules and request flow |
| [09 · Developer Guide](docs/09-developer-guide.md) | Adding tools, providers, sites, languages, and modes |
| [10 · Troubleshooting](docs/10-troubleshooting.md) | Common errors and diagnostics |
| [11 · FAQ](docs/11-faq.md) | Frequently asked questions |
| [12 · License & Contributing](docs/12-license.md) | License information and contribution workflow |

## License

Weasel Research is distributed under the **GNU General Public License v3.0**. See [`LICENSE`](LICENSE) for the complete license text.

---

<div align="center">

**Weasel Research** · Modular by design. Research with sources.

</div>
