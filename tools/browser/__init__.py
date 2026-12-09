# =============================================================================
# tools/browser/ - Browser tools (the only category folder for shipped tools)
# -----------------------------------------------------------------------------
# Everything here opens or drives a REAL, VISIBLE browser:
#   fetch.py    browser_fetch      - one-shot read of a CAPTCHA-protected page
#   search.py   browser_search     - run a query in the real browser
#   session.py  open_browser_session / session_read / session_click / session_back
#               / session_tabs / close_browser_session - one persistent window
#
# Playwright is OPTIONAL. Every entry point checks
# `fetch._playwright_available()` first and returns an install hint instead of
# crashing, so the rest of the app runs without it.
#
# These modules import each other by package path (tools.browser.fetch etc.), so
# keep the names as they are when moving code around. The public tool names the
# model sees are unchanged (browser_fetch, browser_search, open_browser_session,
# ...) — only the files moved.
# =============================================================================
