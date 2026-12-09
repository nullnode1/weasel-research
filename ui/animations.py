# =============================================================================
# ui/animations.py - CLI animations
# Boot sequence (monochrome). Kept intentionally small.
# =============================================================================

import time
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from ui.console import console


def boot_sequence() -> None:
    """Short boot animation. Steps are transient; the final 'ready' stays."""
    try:
        from tools.registry import list_tool_names
        n_tools = len(list_tool_names())
    except Exception:
        n_tools = "many"

    steps = [
        "initializing security module",
        "loading provider registry",
        f"wiring tool registry ({n_tools} tools)",
        "loading languages & sites",
        "ready",
    ]
    for i, s in enumerate(steps):
        last = (i == len(steps) - 1)
        with Live(Spinner("dots", text=f"  {s}", style="grey62"),
                  console=console, transient=not last, refresh_per_second=12) as live:
            time.sleep(0.16)
            if last:
                live.update(Text(f"  ✓ {s}", style="bold bright_white"))
                time.sleep(0.2)
