<div align="center">

<img src="Logo.png" alt="Weasel Research" width="180">

# Weasel Research

**A modular, multi-provider research agent for the terminal.**

Search the web, inspect sources, investigate public profiles, and produce structured, source-aware research — all from a clean, multilingual CLI.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue?style=flat-square&logo=gnu&logoColor=white)](LICENSE)
[![CLI](https://img.shields.io/badge/Interface-Terminal%20CLI-1f2328?style=flat-square&logo=gnubash&logoColor=white)](docs/02-getting-started.md)
[![UI](https://img.shields.io/badge/UI-Rich-6e40c9?style=flat-square&logo=python&logoColor=white)](docs/08-architecture.md)
[![Reports](https://img.shields.io/badge/Reports-Markdown-083fa1?style=flat-square&logo=markdown&logoColor=white)](docs/06-settings.md)
[![Data](https://img.shields.io/badge/Data--driven-JSON-555555?style=flat-square&logo=json&logoColor=white)](docs/07-sites-languages-prompts.md)

[![Tools](https://img.shields.io/badge/Tools-27-2ea043?style=flat-square&logo=githubactions&logoColor=white)](docs/04-tools.md)
[![Site modules](https://img.shields.io/badge/Site%20modules-153-0969da?style=flat-square&logo=googlechrome&logoColor=white)](docs/07-sites-languages-prompts.md)
[![Languages](https://img.shields.io/badge/Languages-50-bf8700?style=flat-square&logo=googletranslate&logoColor=white)](docs/07-sites-languages-prompts.md)
[![Providers](https://img.shields.io/badge/Providers-24-cf222e?style=flat-square&logo=probot&logoColor=white)](docs/05-providers.md)
[![Modes](https://img.shields.io/badge/Modes-8-8250df?style=flat-square&logo=target&logoColor=white)](docs/03-modes.md)

![Linux](https://img.shields.io/badge/Linux-supported-1f2328?style=flat-square&logo=linux&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-supported-1f2328?style=flat-square&logo=apple&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-supported-1f2328?style=flat-square&logo=windowsterminal&logoColor=white)
![Local models](https://img.shields.io/badge/Local%20models-Ollama%20%7C%20LM%20Studio-555555?style=flat-square&logo=ollama&logoColor=white)
![Sources](https://img.shields.io/badge/Output-Source--aware-2ea043?style=flat-square&logo=readthedocs&logoColor=white)

<img src="https://skillicons.dev/icons?i=python,bash,linux,apple,windows,git,md,json&theme=dark" alt="Tech stack">

[GitHub](https://github.com/nullnode1/weasel-research) · [Documentation](docs/README.md) · [Installation](docs/01-installation.md) · [Getting started](docs/02-getting-started.md) · [Developer guide](docs/09-developer-guide.md) · [Agent notes](AGENTS.md)

</div>

---

## <img src="https://api.iconify.design/octicon/info-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Overview

Weasel Research is a Python-based research assistant that runs in your terminal. Give it a question and it can search the web, read pages, query configured sites, consult selected public data sources, and assemble an answer using the AI provider you configure.

The project is **modular and data-driven**. Providers, site definitions, interface languages, and mode-specific prompts are maintained in separate files, so many customizations do not require changes to the application code.

> [!IMPORTANT]
> Weasel Research is a research aid, not an identity-verification service or a substitute for source evaluation. Public-profile matching is probabilistic, and search results may be incomplete or inaccurate. Review important findings against their original sources.

## <img src="https://api.iconify.design/octicon/star-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Highlights

| Area | Capabilities |
|---|---|
| Research modes | Eight modes: `mini`, `simple`, `chat`, `normal`, `site`, `compare`, `deep`, and `person` |
| Research tools | 27 tools for web search, page reading, site search, URL building, public-profile research, interactive browser, archives, and more |
| Site catalogue | 153 JSON-based site modules, including forums, news, code, education, shopping, and research sources |
| Interface languages | 50 language files, with English fallback for missing strings |
| AI providers | 24 configurable providers, including hosted APIs and local model servers |
| Prompt system | Shared research instructions, a compact standalone prompt for `mini`, and the current local date for each question |
| Reports | Markdown reports saved under unique filenames so earlier reports are kept |
| Terminal UI | Centered dashboard, matching chat bubbles, and animated model and tool activity |
| Extensibility | Add site definitions, languages, providers, and prompts without redesigning the core |

## <img src="https://api.iconify.design/octicon/workflow-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Research modes

| Mode | Purpose |
|---|---|
| ![mini](https://img.shields.io/badge/-mini-1f2328?style=flat-square&logo=lightning&logoColor=white) | Compact mode for small/local models (`--mini`): 6 tools and a standalone prompt. |
| ![simple](https://img.shields.io/badge/-simple-cf222e?style=flat-square&logo=lightning&logoColor=white) | Quick answers with a configurable round limit, no browser, and duplicate search suppression within each question. Menu entry **1**. |
| ![chat](https://img.shields.io/badge/-chat-0969da?style=flat-square&logo=googlechat&logoColor=white) | Multi-turn conversation with automatic tool selection. Reports are saved on request. |
| ![normal](https://img.shields.io/badge/-normal-2ea043?style=flat-square&logo=target&logoColor=white) | Answer a question with relevant research and sources. |
| ![site](https://img.shields.io/badge/-site-bf8700?style=flat-square&logo=googlechrome&logoColor=white) | Focus research on a particular site or domain. |
| ![compare](https://img.shields.io/badge/-compare-8250df?style=flat-square&logo=gitcompare&logoColor=white) | Compare subjects and present the findings side by side. |
| ![deep](https://img.shields.io/badge/-deep-cf222e?style=flat-square&logo=databricks&logoColor=white) | Perform a broader, multi-step research task and produce a structured report. |
| ![person](https://img.shields.io/badge/-person-1f2328?style=flat-square&logo=gravatar&logoColor=white) | Explore publicly available usernames, profiles, posts, and related topics. Results are leads, not proof of identity. |

See [Modes](docs/03-modes.md) for detailed behaviour and usage guidance.

## <img src="https://api.iconify.design/octicon/rocket-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Quick start

### Requirements

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white) ![Internet](https://img.shields.io/badge/Internet-required%20for%20hosted%20providers-555555?style=flat-square&logo=wifi&logoColor=white) ![API key](https://img.shields.io/badge/API%20key-or%20local%20server-bf8700?style=flat-square&logo=keepassxc&logoColor=white)

- Python 3.9 or newer
- Internet access for web-based research and hosted AI providers
- An API key for the hosted provider you choose, or a running local model server

### ![Step 1](https://img.shields.io/badge/STEP-1-1f2328?style=flat-square) Get the project

Clone the repository:

```bash
git clone https://github.com/nullnode1/weasel-research.git
cd weasel-research
```

Or open the [GitHub repository](https://github.com/nullnode1/weasel-research), choose **Code → Download ZIP**, and extract the archive. Open a terminal in the extracted folder containing `main.py`.

### ![Step 2](https://img.shields.io/badge/STEP-2-1f2328?style=flat-square) Create an isolated environment (recommended)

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

### ![Step 3](https://img.shields.io/badge/STEP-3-1f2328?style=flat-square) Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

### ![Step 4](https://img.shields.io/badge/STEP-4-1f2328?style=flat-square) Launch

```bash
python3 main.py
```

Open **Settings** in the application to select a provider, model, language, and API key. Then pick an entry from the main menu: **Quick answer** for a fast reply, **Start research** for a saved, source-aware report, or **Chat** for a multi-turn conversation. There is no mode picker — the agent decides how much research a question needs.

> [!TIP]
> New to terminals or Python? Follow the complete [Installation guide](docs/01-installation.md), then continue with [Getting Started](docs/02-getting-started.md).

## <img src="https://api.iconify.design/octicon/tools-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Tools

The agent exposes 27 tools through a central registry.

| Tool | Category | Description |
|---|---|---|
| `web_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Search multiple engines and rank results together, prioritizing exact phrase matches |
| `read_page` | ![Read](https://img.shields.io/badge/-Read-2ea043?style=flat-square&logo=readthedocs&logoColor=white) | Retrieve and extract readable page text |
| `search_site` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Search a configured site module or domain |
| `site_url` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Build the correct URL from a site's declared URL templates (or list them) |
| `smart_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Search ladder: web search, then a real browser as a fallback (reports what it tried) |
| `snapshot_page` | ![Archive](https://img.shields.io/badge/-Archive-bf8700?style=flat-square&logo=internetarchive&logoColor=white) | Save a cleaned text snapshot of a page |
| `list_sites` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Browse available site modules |
| `user_posts` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Retrieve publicly available posts from supported platforms |
| `multi_identity` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Check usernames across configured platforms, separating verified API results from unverified HTTP responses |
| `account_correlate` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Find side accounts beyond the exact username and rank them by a 0-100 similarity percentage |
| `forum_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Search configured forums for usernames or topics |
| `wikipedia` | ![Data](https://img.shields.io/badge/-Data-cf222e?style=flat-square&logo=wikipedia&logoColor=white) | Retrieve a Wikipedia summary |
| `file_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Search for files through supported online sources |
| `torrent_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Retrieve torrent listing metadata only; it does not download files |
| `extract_links` | ![Read](https://img.shields.io/badge/-Read-2ea043?style=flat-square&logo=readthedocs&logoColor=white) | Extract links and email addresses from a page |
| `username_variants` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Generate possible username variants from supplied terms |
| `forum_profile` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Read a user profile on supported forum software — Discourse, Flarum, XenForo, vBulletin, MyBB, phpBB (engine auto-detected) |
| `forum_info` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Detect which forum software (Discourse/Flarum/XenForo/vBulletin/MyBB/phpBB) a site runs |
| `browser_fetch` | ![Read](https://img.shields.io/badge/-Read-2ea043?style=flat-square&logo=readthedocs&logoColor=white) | Open a real visible browser for CAPTCHA-protected pages; the user solves the challenge (optional Playwright) |
| `browser_search` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Run a search in a visible browser on Google, Bing, or DuckDuckGo (optional Playwright) |
| `cms_info` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Detect a site's CMS/platform (WordPress, Drupal, Ghost, Wix, Wikimedia, Joomla, Shopify, ...) and its content API |
| `identity_pivot` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Derive new search keys from a clue (project, email, URL, handle) and search them |
| `topic_hunt` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Look for other pages containing a matching title or quotation |
| `compare_profiles` | ![Profile](https://img.shields.io/badge/-Profile-8250df?style=flat-square&logo=gravatar&logoColor=white) | Compare public profile text and links for overlap |
| `archive_lookup` | ![Archive](https://img.shields.io/badge/-Archive-bf8700?style=flat-square&logo=internetarchive&logoColor=white) | Look up an archived page through the Wayback Machine |
| `save_report` | ![Utility](https://img.shields.io/badge/-Utility-555555?style=flat-square&logo=toolbox&logoColor=white) | Save the conversation as a Markdown report; the agent decides when you ask |
| `sitemap` | ![Search](https://img.shields.io/badge/-Search-0969da?style=flat-square&logo=googlechrome&logoColor=white) | Discover page URLs from `robots.txt`, sitemaps, and sitemap indexes |

See the [Tools reference](docs/04-tools.md) for limitations and implementation details.

## <img src="https://api.iconify.design/octicon/cpu-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Providers and models

The provider registry currently contains 24 entries. It includes hosted services such as OpenAI, Anthropic, DeepSeek, Google Gemini, Groq, OpenRouter, and DeepInfra, as well as local or self-hosted options such as Ollama, LM Studio, and compatible endpoints.

[![OpenAI](https://img.shields.io/badge/OpenAI-hosted-1f2328?style=flat-square&logo=openai&logoColor=white)](docs/05-providers.md)
[![Anthropic](https://img.shields.io/badge/Anthropic-hosted-d97757?style=flat-square&logo=anthropic&logoColor=white)](docs/05-providers.md)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-hosted-4285f4?style=flat-square&logo=googlegemini&logoColor=white)](docs/05-providers.md)
[![DeepSeek](https://img.shields.io/badge/DeepSeek-hosted-4d6bfe?style=flat-square&logo=deepseek&logoColor=white)](docs/05-providers.md)
[![OpenRouter](https://img.shields.io/badge/OpenRouter-hosted-6467f2?style=flat-square&logo=openrouter&logoColor=white)](docs/05-providers.md)
[![Groq](https://img.shields.io/badge/Groq-hosted-f55036?style=flat-square&logoColor=white)](docs/05-providers.md)
[![DeepInfra](https://img.shields.io/badge/DeepInfra-hosted-555555?style=flat-square&logoColor=white)](docs/05-providers.md)
[![Ollama](https://img.shields.io/badge/Ollama-local-1f2328?style=flat-square&logo=ollama&logoColor=white)](docs/05-providers.md)
[![LM Studio](https://img.shields.io/badge/LM%20Studio-local-6e40c9?style=flat-square&logoColor=white)](docs/05-providers.md)

- Provider definitions live in `data/providers.json`.
- The active model and connection settings are managed through the application settings.
- Use HTTPS for remote endpoints and configure the final base URL; provider requests do not follow redirects.
- Hosted providers may charge for API usage; pricing and availability are controlled by each provider.
- Local inference requires the relevant model server to be installed and running.

See [Providers & Models](docs/05-providers.md) for setup details.

## <img src="https://api.iconify.design/octicon/gear-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Configuration and data

| Location | Purpose |
|---|---|
| `data/providers.json` | Provider definitions and default model information |
| `~/.deep_research/config.json` | User configuration: provider, model, base URL, temperature, token budget, language, browser engine, and per-mode round limits |
| `~/.deep_research/user.json` | Stored API keys, integrity fingerprints, and remembered session data |
| `languages/` | Interface translation files |
| `sites/` | JSON site and platform definitions |
| `prompts/` | Shared and mode-specific model instructions |
| `raporlar/` | Markdown research reports created by the application |

The application atomically replaces settings and vault files under the home directory. The vault stores API keys in plaintext with restrictive file permissions where the operating system supports them. Fingerprints help detect accidental file corruption.

For details, see [Settings & Data Files](docs/06-settings.md).

## <img src="https://api.iconify.design/octicon/file-directory-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Project structure

```text
weasel-research/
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

## <img src="https://api.iconify.design/octicon/beaker-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Development

Run the test suite from the project root:

```bash
python3 -m unittest discover -s tests -v
```

The suite is **network-free**: Playwright, search engines, and DNS are
mocked, so tests never touch the internet. Real runs still depend on connectivity,
provider availability, rate limits, and the policies of external websites.

Quick sanity checks used by contributors:

```bash
python3 -m compileall -q core tools ui main.py   # silent = no syntax errors
python3 -m unittest discover -s tests            # layout + logic
python3 -c "import main"                          # import-time errors
```

For extension points and contribution workflow, see the [Developer Guide](docs/09-developer-guide.md) and [License & Contributing](docs/12-license.md).

## <img src="https://api.iconify.design/octicon/shield-check-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Security and responsible use

Weasel Research includes safeguards such as:

- **Web requests** — tools reject local, private, and unresolved destinations
  and revalidate redirects. The direct HTTP client still resolves the address
  separately from the safety check.
- **Browser HTTP(S)** — Playwright uses an ephemeral HTTP(S) proxy that connects
  to verified public IPs, and service workers are disabled. This proxy does not
  provide OS-level network isolation.
- **Prompt-injection defence** — the agent treats tool output as data. Tools
  such as page reading and file search mark third-party text with
  `<untrusted>` blocks. Check original sources before relying on important claims.
- **Report storage** — reports are created under `raporlar/` without overwriting
  existing files.
- **Provider connections** — remote APIs require HTTPS. Requests send the
  conversation and relevant tool results to the configured model endpoint.

These controls reduce risk but do not make every external source or operation
risk-free.

![Responsible use](https://img.shields.io/badge/Use-responsibly-2ea043?style=flat-square&logo=shield&logoColor=white) ![Secrets](https://img.shields.io/badge/Never%20commit-API%20keys-cf222e?style=flat-square&logo=keepassxc&logoColor=white) ![Public data](https://img.shields.io/badge/Public%20data-only-0969da?style=flat-square&logo=opendatasoft&logoColor=white)

- Respect website terms, robots policies, rate limits, and applicable laws.
- Use public information only where you have a legitimate reason to access it.
- Do not treat username matches or profile similarity scores as definitive identity evidence.
- Verify important claims with the original source and independent references.
- Never share your API-key vault or commit secrets to version control.

## <img src="https://api.iconify.design/octicon/book-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> Documentation

The documentation is organised as a step-by-step handbook, from first installation to development.

| Chapter | Topic |
|---|---|
| ![01](https://img.shields.io/badge/01-1f2328?style=flat-square) [Installation](docs/01-installation.md) | Python, dependencies, virtual environments, and first launch |
| ![02](https://img.shields.io/badge/02-1f2328?style=flat-square) [Getting Started](docs/02-getting-started.md) | First run, settings, API keys, and first research task |
| ![03](https://img.shields.io/badge/03-1f2328?style=flat-square) [Modes](docs/03-modes.md) | How the eight operating modes differ |
| ![04](https://img.shields.io/badge/04-1f2328?style=flat-square) [Tools](docs/04-tools.md) | Reference for all 27 tools |
| ![05](https://img.shields.io/badge/05-1f2328?style=flat-square) [Providers & Models](docs/05-providers.md) | Hosted and local model providers |
| ![06](https://img.shields.io/badge/06-1f2328?style=flat-square) [Settings & Data Files](docs/06-settings.md) | Configuration, vault, reports, and language |
| ![07](https://img.shields.io/badge/07-1f2328?style=flat-square) [Sites, Languages & Prompts](docs/07-sites-languages-prompts.md) | Data-driven customisation |
| ![08](https://img.shields.io/badge/08-1f2328?style=flat-square) [Architecture](docs/08-architecture.md) | Internal modules and request flow |
| ![09](https://img.shields.io/badge/09-1f2328?style=flat-square) [Developer Guide](docs/09-developer-guide.md) | Adding tools, providers, sites, languages, and modes |
| ![10](https://img.shields.io/badge/10-1f2328?style=flat-square) [Troubleshooting](docs/10-troubleshooting.md) | Common errors and diagnostics |
| ![11](https://img.shields.io/badge/11-1f2328?style=flat-square) [FAQ](docs/11-faq.md) | Frequently asked questions |
| ![12](https://img.shields.io/badge/12-1f2328?style=flat-square) [License & Contributing](docs/12-license.md) | License information and contribution workflow |

## <img src="https://api.iconify.design/octicon/law-16.svg?color=%238b949e" width="22" height="22" align="absmiddle"> License

[![GPL v3](https://img.shields.io/badge/GNU-GPL%20v3.0-blue?style=flat-square&logo=gnu&logoColor=white)](LICENSE)

Weasel Research is distributed under the **GNU General Public License v3.0**. See [`LICENSE`](LICENSE) for the complete license text.

---

<div align="center">

<img src="https://skillicons.dev/icons?i=python,bash,md,git&theme=dark" alt="">

**Weasel Research** · Modular by design. Research with sources.

</div>
