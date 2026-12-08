# =============================================================================
# ui/widgets.py - Live agent panel (monochrome, lively)
# =============================================================================

import time
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from rich.markdown import Markdown
from ui.console import console
from ui.theme import BORDER, bar
from core.i18n import t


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
        self._live = Live(self._render(), console=console, refresh_per_second=10)

    def _render(self) -> Panel:
        elapsed = int(time.time() - self.started)
        # Spinner + phase + elapsed time
        sp = Spinner("dots", text=Text(f" {self.phase}  ", style="grey62"))
        head = Table(show_header=False, box=None, pad_edge=False)
        head.add_column("a")
        head.add_column("b", justify="right")
        head.add_row(sp, Text(f"{elapsed}s · {self.tool_count} tools ", style="grey39"))

        # Event log
        log = Table(show_header=False, box=None, pad_edge=False)
        log.add_column("log", style="white")
        for line in self.logs[-8:]:
            log.add_row(line)

        # Token bar
        token_line = Text()
        token_line.append(f" {t('agent.tokens', self.language)} ", style="grey39")
        token_line.append(bar(self.tokens, self.budget or 1, 24), style="bright_white")
        token_line.append(f"  {self.tokens}", style="bold bright_white")
        if self.budget:
            token_line.append(f"/{self.budget}", style="grey39")

        title = " ◈ deep research " + (f"· {self.mode_name} " if self.mode_name else "")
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
        self._refresh()

    def warn(self, msg: str):
        self.logs.append(f"[yellow]! {msg}[/yellow]")
        self._refresh()

    def error(self, msg: str):
        self.logs.append(f"[red]x {msg}[/red]")
        self._refresh()

    def update_tokens(self, tokens: int, budget: int):
        self.tokens, self.budget = tokens, budget
        self._refresh()

    def tool_call(self, name: str, args: dict):
        self.tool_count += 1
        a = ", ".join(f"{k}={str(v)[:28]}" for k, v in args.items())
        self.logs.append(f"[bold bright_white]▸ {name}[/bold bright_white] [grey58]({a})[/grey58]")
        self._refresh()

    def tool_result(self, result: str):
        first = str(result).strip().splitlines()[0][:72] if result else ""
        self.logs.append(f"[grey66]  ↳ {first}[/grey66]")
        self._refresh()

    def done(self, text: str):
        """Stop the panel and print the result as Markdown."""
        self.stop()
        console.print()
        console.print(Panel(Markdown(text or t("agent.empty", self.language)),
                            title=" ◈ " + t("agent.result", self.language) + " ",
                            border_style=BORDER))
