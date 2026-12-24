"""Read the local calendar date for time-sensitive research questions."""

from datetime import date


def load_date() -> str:
    """Return today's local date as YYYY-MM-DD, without caching it."""
    return date.today().isoformat()
