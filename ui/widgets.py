# =============================================================================
# ui/widgets.py - Live agent panel (accent-coloured, lively)
# -----------------------------------------------------------------------------
# The panel is the thing the user stares at while the agent works, so it carries
# most of the animation: the spinner frames change per render, the token bar shifts
# green -> amber -> red as the budget fills, and tool names are tinted by their
# family (search/read/browser/people/forum/platform). Everything stays a plain
# rich renderable (no threads beyond Live's own), so it cannot destabilise a run.
# =============================================================================

import json
import math
import time
from typing import Union
from rich import box
from rich.align import Align
from rich.console import Group
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.live import Live
from rich.markup import escape
from rich.text import Text
from ui.console import console
from ui.theme import (BORDER, ACCENT, OK, WARN, ERR, MUTED, DIM,
                      TOOL_COLORS, UI_PRIMARY, UI_FRAME, CHAT_CARD_WIDTH,
                      token_color, bar, _lerp_hex)
from core.i18n import t


# Tool name -> colour family. Unknown tools fall back to the accent hue.
_TOOL_FAMILY = {
    "web_search": "search", "smart_search": "search", "search_site": "search",
    "site_url": "search", "list_sites": "search", "wikipedia": "search",
    "archive_lookup": "search", "file_search": "search", "torrent_search": "search",
    "sitemap": "search",
    "read_page": "read", "snapshot_page": "read", "extract_links": "read",
    "browser_fetch": "browser", "browser_search": "browser",
    "multi_identity": "people", "account_correlate": "people",
    "identity_pivot": "people", "user_posts": "people",
    "username_variants": "people", "compare_profiles": "people",
    "forum_profile": "forum", "forum_info": "forum", "forum_search": "forum",
    "topic_hunt": "forum", "cms_info": "platform", "save_report": "platform",
}

def _tool_color(name: str) -> str:
    return TOOL_COLORS.get(_TOOL_FAMILY.get(name, ""), ACCENT)


class _ThinkingSweep:
    """Breathing comet + phase label (evaluated on every Live frame).

    The bright segment changes width as it travels (2..6 cells) and its tail
    always trails BEHIND the direction of travel: moving right the head is on
    the right, moving left the head is on the left. This avoids the old constant
    block that looked identical in both directions.
    """

    def __init__(self, phase: str, width: int = 16, accent: str = ACCENT):
        self.phase = phase
        self.width = width
        self.accent = accent

    def __rich_console__(self, console, options):
        now = time.time()
        cycle = (now * 0.85) % 2.0
        forward = cycle <= 1.0
        progress = cycle if forward else 2.0 - cycle
        max_seg = max(2, min(6, self.width - 2))
        seg = 2 + int(round((max_seg - 2) *
                            (0.5 + 0.5 * math.sin(now * 4.2))))
        seg = max(2, min(seg, max_seg))
        pos = int(round(progress * max(0, self.width - seg)))

        line = Text()
        line.append("  ")
        for i in range(self.width):
            if pos <= i < pos + seg:
                k = (i - pos) / max(1, seg - 1)
                head = k if forward else (1.0 - k)   # head leads, tail trails
                shade = _lerp_hex("#8a8a8a", self.accent, head)
                line.append("━", style=f"bold {shade}" if head > 0.55 else shade)
            else:
                line.append("─", style=DIM)
        line.append("  " + self.phase + "  ", style=f"bold {self.accent}")
        yield line


def _format_arg(key: str, value) -> str:
    """Compact, readable tool-argument preview (URLs get room, dicts stay JSON)."""
    if isinstance(value, (dict, list, tuple)):
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    else:
        text = str(value)
    limit = 80 if (key in ("url", "target") or text.startswith("http")) else 28
    return f"{key}={text[:limit]}"


class AgentUI:
    """Live status panel while the agent runs."""

    def __init__(self, mode_name: str = "", language: str = "en", *,
                 chat: bool = False, model: str = ""):
        self.mode_name = mode_name
        self.language = language
        self.chat = chat
        self.model = model
        self.tokens = 0
        self.budget = 0
        self.phase = t("agent.starting", language)
        self.logs = []
        self.tool_count = 0
        self.started = time.time()
        self.last_render_error = None
        self._glow_until = 0.0     # token bar briefly brightens after an update
        self._live = Live(self._render(), console=console, refresh_per_second=20,
                          auto_refresh=console.is_terminal and not console.is_dumb_terminal)

    def _render(self) -> Union[Panel, Align]:
        accent = UI_PRIMARY if self.chat else ACCENT
        if self.chat:
            title = Text(f" ◈ {self.mode_name} ", style=f"bold {accent}")
            model_line = Text(t("status.model", self.language) + "  ", style=MUTED)
            model_line.append(self.model, style="white")
            head = Group(_ThinkingSweep(self.phase, width=10, accent=accent), model_line)
        else:
            title = Text(" ◈ research ", style=f"bold {accent}")
            if self.mode_name:
                title.append(f"· {self.mode_name} ", style=MUTED)
            elapsed = int(time.time() - self.started)
            elapsed_s = (f"{elapsed // 60}:{elapsed % 60:02d}"
                         if elapsed >= 60 else f"{elapsed}s")
            head = Table(show_header=False, box=None, pad_edge=False)
            head.add_column("a")
            head.add_column("b", justify="right")
            head.add_row(_ThinkingSweep(self.phase, accent=accent),
                         Text(f"{elapsed_s} · {self.tool_count} tools ", style=DIM))

        # Gently breathe the frame brightness so a long run still feels alive
        # even when no new log line arrives.
        pulse = 0.5 + 0.5 * math.sin(time.time() * 2.4)
        edge, shade = (accent, UI_FRAME) if self.chat else (BORDER, "#7a7a7a")
        border = _lerp_hex(edge, shade, 0.12 + 0.38 * pulse)
        body = head
        if not self.chat or self.logs:
            log = Table(show_header=False, box=None, pad_edge=False)
            log.add_column("log", style="white")
            for line in self.logs[-8:]:
                log.add_row(line)
            body = Group(head, Rule(style=DIM), log, self._token_line())

        panel = Panel(body, title=title, border_style=border, box=box.ROUNDED,
                      title_align="left" if self.chat else "center", padding=(0, 1),
                      width=CHAT_CARD_WIDTH if self.chat else None)
        return Align.center(panel, pad=False) if self.chat else panel

    def _token_line(self) -> Text:
        """Briefly brighten the token bar when the budget is updated."""
        ratio = (self.tokens / self.budget) if self.budget else 0.0
        base = token_color(ratio)
        style = f"bold {base}" if time.time() < self._glow_until else base
        line = Text(f" {t('agent.tokens', self.language)} ", style=DIM)
        line.append(bar(self.tokens, self.budget or 1, 28, colors=False), style=style)
        line.append(f"  {self.tokens}", style=style)
        if self.budget:
            line.append(f"/{self.budget}", style=DIM)
        return line

    def _refresh(self, *, refresh: bool = False):
        try:
            self._live.update(self._render(), refresh=refresh)
        except Exception as e:
            # Never let a render glitch crash the run; keep the reason visible.
            self.last_render_error = f"{type(e).__name__}: {e}"

    def start(self):
        self._live.start()
        self._refresh(refresh=True)

    def stop(self):
        try:
            # Keep warnings and tool activity in scrollback. A plain chat turn
            # only needs its temporary thinking indicator while it is working.
            if self.chat:
                self._live.transient = not self.logs
            self._live.stop()
        except Exception as e:
            # Surface (do not swallow) a failure to tear down the live panel.
            console.print(f"[yellow]live panel stop failed: {type(e).__name__}: {e}[/yellow]")

    def status(self, msg: str):
        self.phase = msg
        self._refresh()

    def warn(self, msg: str):
        self.logs.append(f"[bold {WARN}]! {escape(str(msg))}[/]")
        self._refresh()

    def error(self, msg: str):
        self.logs.append(f"[bold {ERR}]✗ {escape(str(msg))}[/]")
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
        parts = [_format_arg(k, v) for k, v in args.items()]
        color = _tool_color(name)
        self.logs.append(f"[bold {color}]▸ {escape(str(name))}[/] "
                         f"[grey58]({escape(', '.join(parts))})[/]")
        self._refresh()

    def tool_result(self, result: str):
        # The first line is usually "URL: https://…" or an error message; 72
        # chars cut the domain path off, so allow a bit more when it is a URL.
        lines = str(result).strip().splitlines()
        line = lines[0] if lines else ""
        if line.startswith("[UNTRUSTED WEB CONTENT — "):
            # The wrapper belongs in the model's tool result, not the UI preview.
            line = t("agent.web_content", self.language)
        limit = 110 if line.startswith("URL:") else 72
        first = line[:limit]
        low = first.lower()
        if "error" in low or "blocked" in low or "failed" in low:
            level = ERR
        elif first.startswith("URL:"):
            level = OK
        else:
            level = "grey66"
        self.logs.append(f"[{level}]  ↳ {escape(first)}[/]")
        self._refresh()

    def done(self, text: str):
        """Stop the panel and print the final answer as an assistant bubble."""
        self.stop()
        console.print()
        from ui import bubbles
        bubbles.print_assistant_bubble(
            text or t("agent.empty", self.language), self.language)
