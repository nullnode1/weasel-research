# Chapter 1 — Installation

> **Weasel Research documentation** · [Documentation index](README.md)


This chapter explains how to get Weasel Research running on your computer.
We assume you have **nothing installed yet**. If you already use Python,
you can jump to [step 3](#step-3--install-the-libraries).

---

## Step 1 — What is a terminal?

A **terminal** is a window where you type text commands and press Enter.
Other names you may see: "console", "command line", "shell", "command prompt".

- **Windows:** open **PowerShell** (press the Start button, type "PowerShell").
- **macOS:** open **Terminal** (press Command+Space, type "Terminal").
- **Linux:** open **Terminal** (usually Ctrl+Alt+T).

In this guide, a line inside a grey box like the one below is a **command**.
Copy it, paste it into the terminal, and press Enter.

```bash
echo Hello
```

---

## Step 2 — Install Python

Weasel Research is written in **Python**. You need **Python 3.9 or newer**.

### Check if Python is already installed

Run this command:

```bash
python3 --version
```

If you see something like `Python 3.11.4`, you already have it — go to Step 3.

If the command is not found, install Python:

- **Windows:** go to <https://www.python.org/downloads/> and run the installer.
  **Important:** on the first installer screen, tick **"Add Python to PATH"**.
- **macOS:** run `brew install python` (if you have Homebrew), or download from
  <https://www.python.org/downloads/>.
- **Linux (Debian/Ubuntu):** `sudo apt install python3 python3-pip`
- **Linux (Fedora):** `sudo dnf install python3 python3-pip`

After installing, run `python3 --version` again to confirm it works.

> On Windows, the command may be `python` instead of `python3`. If `python3`
> does not work, try `python`.

---

## Step 3 — Get the project files

You need the Weasel Research folder on your computer. If you received it as a
folder already, skip to Step 4.

Otherwise, **clone** it (download a copy) from Git. "Cloning" means copying a
whole project folder from a server:

```bash
git clone <your-repository-url>
cd Arastirma
```

If you do not have `git`, either install it (`sudo apt install git` on Linux,
<https://git-scm.com/downloads> for others) or simply download the project as a
ZIP file and unzip it.

---

## Step 4 — Open a terminal inside the project folder

The project folder contains a file called `main.py`. You must run commands
**from inside this folder**.

```bash
cd path/to/Arastirma
```

`cd` means "change directory" (move into a folder). To check you are in the
right place, list the files:

```bash
ls          # macOS / Linux
dir         # Windows PowerShell
```

You should see `main.py`, `core/`, `tools/`, `ui/`, `README.md`, etc.

---

## Step 5 — Install the libraries

Weasel Research uses three external libraries. They are listed in
`requirements.txt`:

| Library | What it is used for |
|---------|---------------------|
| `rich` | Draw the colourful/clean terminal interface |
| `requests` | Make HTTP requests (download web pages) |
| `beautifulsoup4` | Read and clean HTML (turn web pages into text) |

Install them all at once:

```bash
python3 -m pip install -r requirements.txt
```

> If you get a permission error, add `--user`:
> `python3 -m pip install --user -r requirements.txt`
> On some Linux systems you may need a virtual environment (see below).

### (Optional) Using a virtual environment

A **virtual environment** is a private box for this project's libraries, so they
do not mix with other projects. This is the safest way and is recommended:

```bash
python3 -m venv .venv          # create the box (folder .venv)
source .venv/bin/activate      # enter the box  (Windows: .venv\Scripts\activate)
python3 -m pip install -r requirements.txt
```

When you are done, type `deactivate` to leave the box.

---

## Step 6 — Start the app

```bash
python3 main.py
```

In an interactive terminal, a short animated splash gives way to the centered
dashboard. If the dashboard appears, **installation worked**. Redirected output
skips the animation.

If something went wrong, see [Chapter 10 — Troubleshooting](10-troubleshooting.md).

---

## Summary

1. Check/instal Python 3.9+ → `python3 --version`
2. Get the project folder and `cd` into it.
3. Install libraries → `python3 -m pip install -r requirements.txt`
4. Start the app → `python3 main.py`

Now go to [Chapter 2 — Getting Started](02-getting-started.md).

---

[Documentation index](README.md) · [Next: Getting Started →](02-getting-started.md)
