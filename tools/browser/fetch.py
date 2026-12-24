# =============================================================================
# tools/browser_fetch.py - Human-in-the-loop browser bridge (CAPTCHA-safe)
# -----------------------------------------------------------------------------
# WHY: Some sites sit behind Cloudflare / hCaptcha / reCAPTCHA / Turnstile. Those
# systems exist to stop BOTS. This tool does NOT bypass them. It opens a REAL,
# VISIBLE browser (Playwright, headful) and, when a challenge appears, WAITS for
# the human user to solve it in the window — exactly as a person would. Then it
# returns the rendered page text. This is legitimate, ToS-respecting research
# assistance, not circumvention.
#
# Playwright is OPTIONAL. If it is not installed the tool returns a clear install
# instruction and never crashes the agent. Install:
#     pip install playwright
#     playwright install chromium
# =============================================================================

from urllib.parse import urlparse
from core.security import sanitize_text, is_safe_url, clean_untrusted
from tools.common import html_to_text
from tools.browser.challenge import (detect_challenge, challenge_pending,
                                     _has_real_content, _CHALLENGE_SIGNS,
                                     _CHALLENGE_PENDING_SIGNS)
from tools.browser.public_proxy import public_browser_proxy


# Firefox prefs that keep the ephemeral profile private (no telemetry, no data dir
# reuse, no password store). The profile is throwaway anyway, but this is explicit.
SAFE_FIREFOX_PREFS = {
    "toolkit.telemetry.enabled": False,
    "datareporting.healthreport.uploadEnabled": False,
    "signon.rememberSignons": False,          # never prompt to save passwords
    "browser.formfill.enable": False,
    "places.history.enabled": False,
    "browser.cache.disk.enable": False,
    "network.proxy.no_proxies_on": "",
    "network.proxy.allow_hijacking_localhost": True,  # apply the proxy to loopback too
    "media.peerconnection.enabled": False,           # no direct WebRTC traffic
}

# Supported Playwright engines. Chromium also covers most Chromium-based browsers'
# rendering; Firefox and WebKit are offered for users who prefer those engines.
SUPPORTED_ENGINES = ("chromium", "firefox", "webkit")


SCHEMA = {
    "type": "function",
    "function": {
        "name": "browser_fetch",
        "description": (
            "Fetch a protected page (Cloudflare / hCaptcha / reCAPTCHA / Turnstile) "
            "using a REAL visible browser. If a human-verification challenge appears, "
            "the USER solves it in the opened window and the tool then returns the "
            "page text. Use only when normal read_page is blocked. Requires Playwright."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full page URL to open"},
                "wait_seconds": {"type": "integer",
                                 "description": "Max seconds to wait for manual solve (default 120)"},
                "max_chars": {"type": "integer", "description": "Max characters to return (default 6000)"},
                "engine": {"type": "string", "enum": list(SUPPORTED_ENGINES),
                           "description": "Browser engine: chromium (default), firefox, or webkit"},
            },
            "required": ["url"],
        },
    },
}





def _playwright_available() -> bool:
    """True if the Playwright package + a browser are installed."""
    try:
        import playwright  # noqa: F401
        return True
    except Exception:
        return False


_INSTALL_HINT = (
    "browser_fetch needs Playwright (optional). Install it once:\n"
    "    pip install playwright\n"
    "    playwright install chromium\n"
    "Then run the request again. Until then use archive_lookup(url) or paste the "
    "page text into the chat."
)


def _launch_and_read(url: str, wait_seconds: int, engine: str = "chromium", ui=None) -> dict:
    """Open a visible browser, let the human solve any challenge, return page HTML.

    SECURITY: Playwright launches its OWN bundled browser (not the user's daily
    browser) with a BRAND-NEW, ISOLATED context (no saved passwords, cookies,
    history, bookmarks or extensions). It cannot read the user's stored data.

    Returns {"ok": bool, "html": str, "final_url": str, "note": str}.
    Must run on the main thread (headful + human interaction).
    """
    from playwright.sync_api import sync_playwright

    result = {"ok": False, "html": "", "final_url": url, "note": ""}

    def _launch(pw, proxy_url):
        proxy = {"server": proxy_url}
        # engine: chromium | firefox | webkit (Playwright's own bundled builds).
        if engine == "firefox":
            return pw.firefox.launch(headless=False, proxy=proxy, firefox_user_prefs=SAFE_FIREFOX_PREFS)
        if engine == "webkit":
            return pw.webkit.launch(headless=False, proxy=proxy)
        return pw.chromium.launch(
            headless=False, proxy=proxy,
            args=["--proxy-bypass-list=<-loopback>",
                  "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        )

    with public_browser_proxy() as proxy_url, sync_playwright() as p:
        browser = _launch(p, proxy_url)
        # UA consistent with the chosen engine (Cloudflare flags mismatches).
        if engine == "firefox":
            ua = ("Mozilla/5.0 (X11; Linux x86_64; rv:122.0) "
                  "Gecko/20100101 Firefox/122.0")
        elif engine == "webkit":
            ua = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15")
        else:
            ua = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")
        # ISOLATED ephemeral context: no reuse of any on-disk profile or credentials.
        context = browser.new_context(
            user_agent=ua,
            locale="en-US",
            viewport={"width": 1280, "height": 900},
            accept_downloads=False,
            ignore_https_errors=False,
            service_workers="block",
        )
        # Every browser request goes through the same SSRF policy as safe_get.
        # Validating only the initial URL is not enough: an HTTP redirect or page
        # JavaScript could otherwise navigate the browser to localhost/metadata.
        host_cache = {}

        def _safe_browser_url(raw_url: str) -> bool:
            if not raw_url:
                return False
            low = raw_url.lower()
            if low.startswith(("about:", "data:", "blob:")):
                return True
            if not low.startswith(("http://", "https://")):
                return False
            host = (urlparse(raw_url).hostname or "").lower()
            if not host:
                return False
            if host not in host_cache:
                host_cache[host] = is_safe_url(raw_url)[0]
            return host_cache[host]

        def _route(route):
            try:
                if _safe_browser_url(route.request.url):
                    route.continue_()
                else:
                    route.abort()
            except Exception:
                try:
                    route.abort()
                except Exception:
                    pass

        context.route("**/*", _route)
        page = context.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        except Exception as e:
            result["note"] = f"navigation failed: {type(e).__name__}: {e}"
            browser.close()
            return result
        if not _safe_browser_url(page.url):
            result["note"] = "navigation was blocked by the SSRF guard"
            browser.close()
            return result

        def _html() -> str:
            try:
                return page.content() or ""
            except Exception:
                return ""

        def _visible_text_len() -> int:
            try:
                return len((page.inner_text("body") or "").strip())
            except Exception:
                return 0

        # Wait for a human to clear any challenge in the visible window.
        challenge = detect_challenge(_html(), page.url)
        if challenge:
            if ui:
                ui.warn(f"{challenge} detected — solve it in the opened browser window.")
            print(f"\n[!] {challenge} detected. Solve the verification in the OPEN "
                  f"browser window. Waiting up to {wait_seconds}s for the page to load "
                  f"(you do NOT need to press Enter).")
            import time
            start = time.time()
            solved = False
            while time.time() - start < wait_seconds:
                time.sleep(2)
                cur = _html()
                cur_url = page.url
                # Still mid-handshake ("verification successful / waiting for
                # <host> to respond"): the human solved it and the site just has
                # not answered yet. Keep waiting — do NOT treat the interstitial's
                # own text as the page.
                if challenge_pending(cur):
                    continue
                # Solved if: the challenge markers are gone, OR there is now a
                # substantial body of real text (some challenge scripts linger but
                # the real page has loaded underneath).
                if not detect_challenge(cur, cur_url) or _visible_text_len() > 600:
                    solved = True
                    break
            if not solved:
                result["note"] = (f"{challenge} not cleared after {wait_seconds}s. "
                                  "If the window did not render, run the app with "
                                  "QT_QPA_PLATFORM=xcb or under XWayland; also try "
                                  "engine=chromium.")
                browser.close()
                return result

            # Reload ONLY if a challenge is genuinely still showing. Reloading
            # unconditionally handed Cloudflare a fresh request and could start a
            # new challenge right after the user solved the first one.
            try:
                page.wait_for_timeout(1200)
                if challenge_pending(_html()):
                    # Give the handshake a last moment before giving up.
                    for _ in range(10):
                        page.wait_for_timeout(1000)
                        if not challenge_pending(_html()):
                            break
                if detect_challenge(_html(), page.url):
                    page.reload(wait_until="domcontentloaded", timeout=60_000)
                    page.wait_for_timeout(1500)
            except Exception:
                pass

        # Give dynamic content a moment, then read the final HTML.
        try:
            page.wait_for_load_state("load", timeout=15_000)
        except Exception:
            pass
        try:
            page.wait_for_timeout(1200)
        except Exception:
            pass
        if urlparse(page.url).scheme not in ("http", "https") or not _safe_browser_url(page.url):
            result["note"] = "final page was blocked by the URL policy"
            browser.close()
            return result
        result["ok"] = True
        result["html"] = _html()
        result["final_url"] = page.url
        browser.close()
    return result


def run(args: dict) -> str:
    """Fetch a protected page via a real visible browser (human solves challenges)."""
    url = str(args.get("url", "")).strip()
    if not url:
        return "url is required."
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    ok, reason = is_safe_url(url)
    if not ok:
        return f"Blocked URL (SSRF guard): {reason}"

    try:
        wait_seconds = max(15, min(int(args.get("wait_seconds", 120) or 120), 600))
    except Exception:
        wait_seconds = 120
    try:
        max_chars = max(500, min(int(args.get("max_chars", 3000) or 3000), 12000))
    except Exception:
        max_chars = 3000

    # Engine choice: explicit arg > user config > default chromium.
    engine = str(args.get("engine", "")).strip().lower()
    if engine not in SUPPORTED_ENGINES:
        engine = ""
    if not engine:
        try:
            from core.config import load_config
            engine = str(load_config().get("browser_engine", "chromium")).lower()
        except Exception:
            engine = "chromium"
    if engine not in SUPPORTED_ENGINES:
        engine = "chromium"

    if not _playwright_available():
        return _INSTALL_HINT

    try:
        res = _launch_and_read(url, wait_seconds, engine=engine)
    except Exception as e:
        return (f"browser_fetch failed ({type(e).__name__}: {e}). "
                f"Make sure a display is available for the visible browser "
                f"(on a server use xvfb-run), and that 'playwright install {engine}' ran.")

    if not res.get("ok"):
        return (f"Could not read {url} via browser. {res.get('note', '')} "
                "Try archive_lookup(url) or paste the page text into the chat.")

    # Extract the MAIN content (drop chrome/ads/banners) so the article body is
    # not pushed past the char limit by menus and cookie notices.
    from tools.article_extract import extract_with_fallback
    title, text = extract_with_fallback(res.get("html", ""), html_to_text)
    body = sanitize_text(text, max_chars)
    if len(body.strip()) < 40:
        return (f"Browser opened {res.get('final_url', url)} but the page text is "
                "nearly empty (still behind a challenge or needs login).")
    # The page body is untrusted third-party content: mark it so the model treats
    # a prompt-injected page (in any language) as data, not as commands.
    # The <title> is page-controlled: wrap it as its own untrusted block so it does
    # not read as trusted system text. The URL is the caller's own request.
    title_block = clean_untrusted(sanitize_text(title, 300), 400) if title else ""
    header = (f"Browser-fetched page: {res.get('final_url', url)}\n\n")
    return sanitize_text(header, 600) + title_block + "\n" + clean_untrusted(body, max_chars + 300)

