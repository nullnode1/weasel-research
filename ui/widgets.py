# =============================================================================
# ui/widgets.py - Live agent panel (accent-coloured, lively)
# -----------------------------------------------------------------------------
# The panel is the thing the user stares at while the agent works, so it carries
# most of the animation: the spinner frames change per render, the token bar shifts
# green -> amber -> red as the budget fills, and tool names are tinted by their
# family (search/read/browser/people/forum/platform). Everything stays a plain
# rich renderable (no threads beyond Live's own), so it cannot destabilise a run.
# =============================================================================

import time
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from ui.console import console
from ui.theme import (BORDER, ACCENT, OK, WARN, ERR, MUTED, DIM,
                      TOOL_COLORS, token_color, bar)
from core.i18n import t


# Tool name -> colour family. Unknown tools fall back to the accent hue.
_TOOL_FAMILY = {
    "web_search": "search", "smart_search": "search", "search_site": "search",
    "site_url": "search", "list_sites": "search", "wikipedia": "search",
    "archive_lookup": "search", "file_search": "search", "torrent_search": "search",
    "read_page": "read", "snapshot_page": "read", "extract_links": "read",
    "browser_fetch": "browser", "browser_search": "browser",
    "multi_identity": "people", "account_correlate": "people",
    "identity_pivot": "people", "user_posts": "people",
    "username_variants": "people", "compare_profiles": "people",
    "forum_profile": "forum", "forum_info": "forum", "forum_search": "forum",
    "topic_hunt": "forum", "cms_info": "platform", "save_report": "platform",
}

# Spinner frame sets cycled by phase so the motion changes with what is happening.
_SPINNERS = ("dots", "dots2", "line", "arc", "bouncingBar", "dots12")


def _tool_color(name: str) -> str:
    return TOOL_COLORS.get(_TOOL_FAMILY.get(name, ""), ACCENT)


class AgentUI:
    """Live status panel while the agent runs."""

    def __init__(self, mode_name: str = "", language: str = "en"):
        self.mode_name = mode_name
        self.language = language
        self.tokens = 0
        self.budget = 0
        self.phase = t("agent.starting", language)
        self.logs = []
        self.tool_count = 0
        self.started = time.time()
        self.last_render_error = None
        self._spin_i = 0
        self._glow_until = 0.0     # token bar briefly brightens after an update
        self._live = Live(self._render(), console=console, refresh_per_second=20)

    def _render(self) -> Panel:
        elapsed = int(time.time() - self.started)
        # Cycle the spinner frame set so the motion feels alive; the phase text
        # carries the accent hue.
        self._spin_i = (self._spin_i + 1) % len(_SPINNERS)
        sp = Spinner(_SPINNERS[self._spin_i],
                     text=Text(f" {self.phase}  ", style=f"bold {ACCENT}"))
        head = Table(show_header=False, box=None, pad_edge=False)
        head.add_column("a")
        head.add_column("b", justify="right")
        head.add_row(sp, Text(f"{elapsed}s · {self.tool_count} tools ", style=DIM))

        # Event log (each line is already a rich-markup string).
        log = Table(show_header=False, box=None, pad_edge=False)
        log.add_column("log", style="white")
        for line in self.logs[-8:]:
            log.add_row(line)

        # Token bar, coloured green -> amber -> red as the budget fills. For a short
        # moment after the budget is refreshed the bar is drawn bold (a "pulse"),
        # which makes tokens visibly tick up instead of silently changing.
        ratio = (self.tokens / self.budget) if self.budget else 0.0
        base = token_color(ratio)
        glowing = time.time() < self._glow_until
        style = f"bold {base}" if glowing else base
        token_line = Text()
        token_line.append(f" {t('agent.tokens', self.language)} ", style=DIM)
        token_line.append(bar(self.tokens, self.budget or 1, 24, colors=False), style=style)
        token_line.append(f"  {self.tokens}", style=f"bold {base}" if glowing else base)
        if self.budget:
            token_line.append(f"/{self.budget}", style=DIM)

        title = Text(" ◈ deep research ", style=f"bold {ACCENT}")
        if self.mode_name:
            title.append(f"· {self.mode_name} ", style=MUTED)
        return Panel(Group(head, log, token_line), title=title, border_style=BORDER)

    def _refresh(self):
        try:
            self._live.update(self._render())
        except Exception as e:
            # Never let a render glitch crash the run; keep the reason visible.
            self.last_render_error = f"{type(e).__name__}: {e}"

    def start(self):
        self._live.start()
        self._refresh()

    def stop(self):
        try:
            self._live.stop()
        except Exception as e:
            # Surface (do not swallow) a failure to tear down the live panel.
            console.print(f"[yellow]live panel stop failed: {type(e).__name__}: {e}[/yellow]")

    def status(self, msg: str):
        self.phase = msg
        # A new phase may swap the spinner set too, so the motion visibly changes.
        self._spin_i = (self._spin_i + 1) % len(_SPINNERS)
        self._refresh()

    def warn(self, msg: str):
        self.logs.append(f"[bold {WARN}]! {msg}[/]")
        self._refresh()

    def error(self, msg: str):
        self.logs.append(f"[bold {ERR}]✗ {msg}[/]")
        self._refresh()

    def update_tokens(self, tokens: int, budget: int):
        self.tokens, self.budget = tokens, budget
        self._glow_until = time.time() + 0.6     # pulse the bar on a token jump
        self._refresh()

    def tool_call(self, name: str, args: dict):
        self.tool_count += 1
        # URLs need room to stay readable: a 28-char cap turns every target into
        # a meaningless prefix like "https://www.akakce.com/cep-t" and makes a
        # working click look broken. Keep short values short, give URLs 80 chars.
        parts = []
        for k, v in args.items():
            s = str(v)
            limit = 80 if (k in ("url", "target") or s.startswith("http")) else 28
            parts.append(f"{k}={s[:limit]}")
        color = _tool_color(name)
        self.logs.append(f"[bold {color}]▸ {name}[/] [grey58]({', '.join(parts)})[/]")
        self._refresh()

    def tool_result(self, result: str):
        # The first line is usually "URL: https://…" or an error message; 72
        # chars cut the domain path off, so allow a bit more when it is a URL.
        line = str(result).strip().splitlines()[0] if result else ""
        limit = 110 if line.startswith("URL:") else 72
        first = line[:limit]
        low = first.lower()
        if "error" in low or "blocked" in low or "failed" in low:
            level = ERR
        elif first.startswith("URL:"):
            level = OK
        else:
            level = "grey66"
        self.logs.append(f"[{level}]  ↳ {first}[/]")
        self._refresh()

    def done(self, text: str):
        """Stop the panel and print the final answer as an assistant bubble."""
        self.stop()
        console.print()
        from ui import bubbles
        console.print(bubbles.assistant_bubble(text or t("agent.empty", self.language),
                                               self.language))
