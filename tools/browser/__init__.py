# =============================================================================
# tools/browser/ - Browser tools (the only category folder for shipped tools)
# -----------------------------------------------------------------------------
# Everything here opens or drives a REAL, VISIBLE browser:
#   fetch.py    browser_fetch      - one-shot read of a CAPTCHA-protected page
#   search.py   browser_search     - run a query in the real browser
#
# There used to be a persistent "session" set (open/read/click/back/tabs/close)
# that kept one window open across calls. It was removed: six tools plus many
# steps meant the model over-used it, reopened the same URL, guessed topic ids
# and burned tokens for worse answers. browser_fetch does one page per call with
# the USER solving any challenge, which is simpler and much harder to misuse.
#
# Playwright is OPTIONAL. Every entry point checks
# `fetch._playwright_available()` first and returns an install hint instead of
# crashing, so the rest of the app runs without it.
# =============================================================================
