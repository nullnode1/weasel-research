# =============================================================================
# tools/browser_session.py - PERSISTENT, interactive browser session (human-in-loop)
# -----------------------------------------------------------------------------
# Unlike browser_fetch (opens+closes for one read), this keeps ONE visible browser
# window OPEN across multiple calls: open a page, solve a CAPTCHA once, read,
# CLICK links, read again, then close. The window stays open the whole time.
#
# Playwright's sync API must stay on one thread, so it runs in a background thread
# and commands are sent via a queue. Tools: open_session, session_read,
# session_click, close_session (registered in registry.py).
# Does NOT bypass challenges (the USER solves them; window is not closed early).
# Requires Playwright (optional). Output is prompt-injection guarded.
# =============================================================================

import queue
import threading

from core.security import is_safe_url, clean_untrusted, sanitize_text
from tools.browser import fetch as browser_fetch


class _BrowserWorker:
    """Owns the Playwright browser on a single background thread."""

    def __init__(self):
        self._cmd_q = queue.Queue()
        self._thread = None
        self._started = threading.Event()
        self._ready = False
        self._error = ""
        self._page = None
        self._browser = None
        self._context = None
        self._engine = "chromium"
        self._link_error = ""

    def start(self):
        # If a previous thread died, restart cleanly with fresh primitives.
        if self._thread and not self._thread.is_alive():
            self._started = threading.Event()
            self._cmd_q = queue.Queue()
            self._ready = False
            # Clear the stale error from the PREVIOUS (dead) run. Leaving it set
            # made a successful restart still report "browser did not start" and
            # left ready=False, so reopening after a manual window close always
            # failed with "no page" (the exact bug users hit).
            self._error = ""
            self._page = None
            self._context = None
            self._browser = None
            self._thread = None
        if self._thread and self._thread.is_alive():
            self._started.wait(timeout=30)
            return
        self._spawn()

    def _spawn(self) -> None:
        """Start a brand-new worker thread (fresh queue + start event)."""
        self._started = threading.Event()
        self._cmd_q = queue.Queue()
        self._ready = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._started.wait(timeout=30)

    def restart(self) -> None:
        """Force a fresh browser, joining the old worker thread first.

        Needed because ``reset()`` clears our references but the Playwright thread
        may take a moment to notice the window died (its poll interval is 0.5 s).
        Without joining it, ``start()`` sees a live thread and refuses to launch a
        new browser, so the session stayed "dead" until the process was restarted.
        """
        old = self._thread
        self._ready = False
        if old and old.is_alive():
            try:
                old.join(timeout=3)
            except Exception:
                pass
        if old and old.is_alive():
            # The old thread is stuck inside Playwright (e.g. a long navigation);
            # do not fight it — report instead of silently reusing a dead browser.
            self._error = "previous browser thread did not stop; cannot restart"
            return
        self._error = ""
        self._page = None
        self._context = None
        self._browser = None
        self._spawn()

    def alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive() and self._ready)

    def ready(self) -> bool:
        """True if a browser is up and a page exists (what tools actually need).

        ``alive()`` also requires the worker THREAD to be running, which is the
        right check for "should I reuse this?". Right after ``start()`` the flag
        can be observed from another thread before it is set, so callers that just
        launched the worker ask this instead.
        """
        return bool(self._ready and self._page is not None)

    def reset(self, reason: str = "") -> None:
        """Forget a dead browser so the next call starts a fresh, usable one.

        Called from the tool thread (never the Playwright thread). The old worker
        thread returns on its own — ``_loop`` checks ``_browser.is_connected()``
        and bails out when the user closes the window — so we only have to drop our
        references. Without this, a manually closed window left the singleton in a
        half-dead state where every later call hit TargetClosedError on a stale
        page and "close and reopen" could not recover.
        """
        self._ready = False
        self._page = None
        self._context = None
        self._browser = None
        self._link_error = ""
        if reason:
            self._error = reason

    def error(self) -> str:
        return self._error

    def submit(self, cmd: str, timeout: float = 300.0) -> dict:
        self.start()
        if not self._ready:
            err = self._error or "browser not ready"
            # A dead worker (window closed / launch error) must not poison every
            # later call: drop it so the NEXT call gets a clean start.
            if not self.alive():
                self.reset(err)
            return {"ok": False, "error": err}
        box = {"done": threading.Event(), "result": None}
        self._cmd_q.put((cmd, box))
        if not box["done"].wait(timeout=timeout):
            return {"ok": False, "error": "timed out (was the CAPTCHA solved?)"}
        result = box["result"] or {"ok": False, "error": "no result"}
        # The worker reports this when the user closed the window mid-session.
        if result.get("closed"):
            self.reset(result.get("error", ""))
        return result

    # -- the worker loop ---------------------------------------------------
    def _run(self):
        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            self._ready = False
            self._error = "playwright not installed (pip install playwright && playwright install chromium)"
            self._started.set()
            return
        try:
            from core.config import load_config
            self._engine = str(load_config().get("browser_engine", "chromium")).lower()
        except Exception:
            self._engine = "chromium"
        if self._engine not in browser_fetch.SUPPORTED_ENGINES:
            self._engine = "chromium"
        try:
            with sync_playwright() as p:
                self._browser = self._launch(p)
                self._context = self._browser.new_context(
                    user_agent=self._ua_for(self._engine), locale="en-US",
                    viewport={"width": 1280, "height": 900},
                    accept_downloads=False, ignore_https_errors=False)
                self._page = self._context.new_page()
                self._ready = True
                self._started.set()
                self._loop()
        except BaseException as e:
            import traceback
            self._ready = False
            tb = traceback.format_exc().strip().splitlines()
            self._error = f"{type(e).__name__}: {e} | {tb[-1] if tb else ''}"
            self._started.set()
        finally:
            # Always release any waiter, no matter what happened.
            self._started.set()

    def _launch(self, pw):
        if self._engine == "firefox":
            return pw.firefox.launch(headless=False,
                                     firefox_user_prefs=browser_fetch.SAFE_FIREFOX_PREFS)
        if self._engine == "webkit":
            return pw.webkit.launch(headless=False)
        return pw.chromium.launch(headless=False)

    @staticmethod
    def _ua_for(engine: str) -> str:
        if engine == "firefox":
            return "Mozilla/5.0 (X11; Linux x86_64; rv:122.0) Gecko/20100101 Firefox/122.0"
        if engine == "webkit":
            return ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                    "(KHTML, like Gecko) Version/17.0 Safari/605.1.15")
        return ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

    def _browser_gone(self) -> bool:
        """True if the browser process died — usually the user closed the window."""
        try:
            return self._browser is not None and not self._browser.is_connected()
        except Exception:
            return True

    def _closed_message(self) -> str:
        return ("Browser window was closed (by you or by the site). The session is "
                "gone — call open_browser_session(url) again to start a new one.")

    def _loop(self):
        while True:
            try:
                cmd, box = self._cmd_q.get(timeout=0.5)
            except queue.Empty:
                if self._browser_gone():
                    self._ready = False
                    return
                continue
            # The user may have closed the window while we were idle. Checking
            # BEFORE touching the page is what turns a raw TargetClosedError into a
            # readable message (and lets submit() reset the worker for a fresh open).
            if cmd != "close" and self._browser_gone():
                box["result"] = {"ok": False, "closed": True,
                                 "error": self._closed_message()}
                box["done"].set()
                self._ready = False
                return
            try:
                box["result"] = self._handle(cmd)
            except Exception as e:
                box["result"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
            finally:
                box["done"].set()
            if cmd == "close":
                self._ready = False
                return

    def _handle(self, cmd: str) -> dict:
        if cmd.startswith("nav:"):
            if self._page is None:
                return {"ok": False, "error": "no page"}
            url = cmd[len("nav:"):]
            try:
                self._page.goto(url, wait_until="domcontentloaded", timeout=45000)
            except Exception as e:
                return {"ok": False, "error": f"navigation failed: {type(e).__name__}"}
            # JS-rendered pages (product grids, SPA listings) fill their content
            # AFTER domcontentloaded, so an immediate read sees an empty shell and
            # returns zero usable links. Give the network a bounded moment, then
            # fall back regardless — never hang on a page that polls forever.
            self._settle()
            return self._read(with_links=True)
        if self._page is None:
            return {"ok": False, "error": "no page — call open_session first"}
        if cmd == "read":
            return self._read()
        if cmd == "close":
            try:
                self._browser.close()
            except Exception:
                pass
            return {"ok": True, "text": "Browser session closed."}
        if cmd.startswith("click:"):
            return self._click(cmd[len("click:"):])
        if cmd == "back":
            return self._back()
        if cmd == "tabs":
            return self._tabs()
        if cmd.startswith("closetab:"):
            return self._close_tab(cmd[len("closetab:"):])
        if cmd.startswith("switch:"):
            return self._switch_tab(cmd[len("switch:"):])
        return {"ok": False, "error": f"unknown command: {cmd}"}

    # -- actions -----------------------------------------------------------
    def _settle(self, wait_ms: int = 2500) -> None:
        """Give a JS-rendered page a bounded moment to finish filling itself.

        ``networkidle`` is unusable here: many sites (Akakce, ad-heavy news) poll
        forever and it never resolves. We wait a fixed, short time instead, and
        cap it so a slow page cannot stall the agent.
        """
        try:
            self._page.wait_for_timeout(wait_ms)
        except Exception:
            pass
        try:
            self._page.wait_for_load_state("load", timeout=8000)
        except Exception:
            pass

    def _read(self, max_chars: int = 4000, with_links: bool = False) -> dict:
        """Read the current page. If a challenge is showing, WAIT for the user.

        ``with_links`` is only enabled when the page is first opened: after that
        the agent already has the link menu, so re-sending 30-40 links on every
        read is pure token waste (a page read costs ~600 extra tokens per turn).
        """
        import time
        try:
            html = self._page.content() or ""
        except Exception:
            html = ""
        challenge = browser_fetch.detect_challenge(html, self._page.url)
        if challenge:
            print(f"\n[!] {challenge} detected — solve it in the OPEN browser window. "
                  f"Waiting up to 240s (you do NOT need to press Enter).")
            start = time.time()
            solved = False
            while time.time() - start < 240:
                time.sleep(2)
                try:
                    html = self._page.content() or ""
                except Exception:
                    html = ""
                # Still mid-handshake ("verification successful" / "waiting for
                # <host> to respond"): the human solved it and the site has not
                # answered yet. The interstitial's own text is not the page, so
                # keep waiting instead of returning it as content.
                if browser_fetch.challenge_pending(html):
                    continue
                if not browser_fetch.detect_challenge(html, self._page.url) \
                        or browser_fetch._has_real_content(html):
                    solved = True
                    break
            if not solved:
                return {"ok": False,
                        "error": f"{challenge} still showing after 240s; solve it and call read again"}
            try:
                self._page.wait_for_timeout(1000)
            except Exception:
                pass
        try:
            self._page.wait_for_load_state("load", timeout=10000)
        except Exception:
            pass
        from tools.common import html_to_text
        from tools.article_extract import extract_with_fallback
        title, text = extract_with_fallback(html, html_to_text)
        body = sanitize_text(text, max_chars)
        return {"ok": True, "title": title, "url": self._page.url, "text": body,
                "links": self._links() if with_links else []}

    # Anchors that are almost always site chrome, not content — ranked last.
    _CHROME_HINTS = (
        "giris", "giriş", "login", "uye ol", "üye ol", "kayit", "kayıt",
        "sepet", "cart", "hesabim", "hesabım", "iletisim", "iletişim",
        "hakkimizda", "hakkımızda", "gizlilik", "privacy", "cerez", "çerez",
        "kariyer", "reklam", "sss", "yardim", "yardım", "sitemap",
    )

    # URL fragments that usually mark a real content/product page (ranked FIRST).
    _CONTENT_URL_HINTS = (
        "en-ucuz", "/urun", "/product", "/item", "/p/", "/dp/", "/haber",
        "/news", "/article", "/yazi", "/konu", "/thread", "/topic", "/wiki",
    )

    def _links(self, limit: int = 40) -> list:
        """Return visible link texts+urls (so the agent can choose what to click).

        Ranked: product/article-looking URLs first, site chrome (login/cart/
        privacy/footer) last, so a 40-link budget is spent on links the agent can
        use instead of on the menu. Order among equal ranks is preserved.
        """
        try:
            items = self._page.eval_on_selector_all(
                "a[href]",
                # innerText of a product card is multi-line and includes badges
                # ("+139", "Alarm Kur"). Take the FIRST line only: that is the
                # product/article title, which is what the agent needs to choose.
                "els => els.slice(0,1500).map(e => ["
                "(e.innerText.trim().split('\\n')[0]||'').trim().slice(0,90), e.href, "
                "e.closest('nav,header,footer,aside') ? 1 : 0])")
        except Exception as e:
            # Never fail silently: a broken link read makes the agent click blind.
            self._link_error = f"{type(e).__name__}: {e}"
            return []
        scored, seen = [], set()
        for entry in items:
            # Defensive: normalise [text, href, chrome] or a nested [[...]].
            while isinstance(entry, (list, tuple)) and len(entry) == 1 \
                    and isinstance(entry[0], (list, tuple)):
                entry = entry[0]
            try:
                text, href, in_chrome = entry
            except Exception:
                continue
            if not href or not href.startswith("http") or href in seen:
                continue
            seen.add(href)
            low = (text or "").lower()
            # lower score = shown earlier
            score = 0
            if any(x in href for x in self._CONTENT_URL_HINTS):
                score -= 5                     # looks like a product/article page
            if in_chrome:
                score += 3
            if any(h in low for h in self._CHROME_HINTS):
                score += 3
            if len(text or "") < 3:
                score += 2                     # icon-only links
            if any(x in href for x in ("/etiket/", "/kategori/", "/category/",
                                       "/tag/", "/page/", "#")):
                score += 1                     # index pages are less useful
            scored.append((score, len(scored), f"- {text or '(link)'} -> {href}"))
        scored.sort(key=lambda t: (t[0], t[1]))
        return [line for _, _, line in scored[:limit]]

    def _resolve_link(self, text: str) -> str:
        """Find the href of the anchor whose visible text matches ``text``.

        Matching is exact (case-insensitive) first, then "anchor text starts with
        or contains the target" but only when that is unambiguous — a vague guess
        would navigate to the wrong page, which is worse than a failed click.
        Returns "" when there is no confident match (or the target is already a URL).
        """
        text = (text or "").strip()
        if not text or text.startswith(("http://", "https://", "/")):
            return ""
        try:
            cands = self._page.eval_on_selector_all(
                "a[href]",
                "els => els.slice(0,1500).map(e => ["
                "(e.innerText.trim().split('\\n')[0]||'').trim(), e.href])")
        except Exception:
            return ""
        low = text.lower()
        exact, partial = [], []
        for row in cands:
            while isinstance(row, (list, tuple)) and len(row) == 1 \
                    and isinstance(row[0], (list, tuple)):
                row = row[0]
            try:
                label, href = row
            except Exception:
                continue
            if not href or not href.startswith("http"):
                continue
            lab = (label or "").strip().lower()
            if lab == low:
                exact.append(href)
            elif low in lab and len(lab) <= len(low) + 25:
                partial.append(href)
        if len(set(exact)) == 1:
            return exact[0]
        if not exact and len(set(partial)) == 1:
            return partial[0]
        return ""

    def _click(self, arg: str) -> dict:
        """Click by link text, CSS selector, or URL substring; then read again.

        Token guard: if the click did NOT change the URL, re-sending the whole
        page text is wasted tokens (the agent already has it) AND hides the
        failure. Return a short, explicit "no navigation" message instead so the
        agent retries with a real URL instead of believing it succeeded.
        """
        arg = arg.strip()
        url_before = self._page.url
        clicked = False
        note = ""
        # 0) If the target is a LINK TEXT, resolve its href first. Clicking by text
        # often fails when the anchor is covered by a badge/overlay (Akakce's sort
        # bar, card overlays), and a failed click costs the agent a whole retry
        # round. Navigating to the resolved href is deterministic and cheaper.
        href = self._resolve_link(arg)
        if href:
            try:
                self._page.goto(href, wait_until="domcontentloaded", timeout=30000)
                clicked = True
                note = f"followed link: {arg} -> {href}"
            except Exception:
                clicked = False
        # 1) try text / selector
        if not clicked:
            try:
                loc = self._page.get_by_text(arg, exact=False)
                if loc.count() > 0:
                    el = loc.first
                    try:
                        el.scroll_into_view_if_needed(timeout=3000)
                    except Exception:
                        pass
                    try:
                        el.click(timeout=8000)
                    except Exception:
                        # Covered by an overlay / sticky bar: force the click.
                        el.click(timeout=5000, force=True)
                    clicked = True
                    note = f"clicked text: {arg}"
            except Exception:
                pass
        # 1b) buttons ("Devamını gör", "Tümünü göster"): find by role and force click.
        if not clicked:
            try:
                btn = self._page.get_by_role("button", name=arg, exact=False)
                if btn.count() > 0:
                    btn.first.scroll_into_view_if_needed(timeout=3000)
                    btn.first.click(timeout=5000, force=True)
                    clicked = True
                    note = f"clicked button: {arg}"
            except Exception:
                pass
        if not clicked:
            try:
                self._page.click(arg, timeout=8000)
                clicked = True
                note = f"clicked selector: {arg}"
            except Exception:
                pass
        if not clicked:
            try:
                self._page.goto(arg, wait_until="domcontentloaded", timeout=30000)
                clicked = True
                note = f"navigated to: {arg}"
            except Exception as e:
                return {"ok": False, "error": f"could not click/link '{arg}': {type(e).__name__}"}
        try:
            self._page.wait_for_load_state("domcontentloaded", timeout=15000)
        except Exception:
            pass
        # `domcontentloaded` fires before a JS app (Discourse, SPA forums, React
        # stores) has rendered its content, so reading straight away returned an
        # empty shell — that is the "page opened but the text was empty" case.
        # Same bounded settle as the nav path: fixed wait, never networkidle.
        self._settle()
        # URL change is the ONLY reliable signal: an in-page anchor click can
        # change the HTML size a lot while the reader already has this content.
        # Exception: an explicit navigation to the SAME url is still a real reload
        # (the agent may be re-applying a filter/sort), so only guard plain clicks.
        if self._page.url == url_before and not note.startswith(("navigated", "followed")):
            extra = ""
            if note.startswith("clicked text") or note.startswith("clicked selector"):
                extra = (" The element was clicked but it is not a navigation link "
                         "(in-page anchor / button).")
            return {"ok": False, "url": self._page.url, "no_navigation": True,
                    "error": (f"'{arg}' did NOT navigate — still on {url_before}."
                              f"{extra} Use session_click with the full link URL "
                              "from the link list, or pick another link.")}

        res = self._read()
        res["note"] = note
        return res

    # -- tab management ----------------------------------------------------
    def _sync_page(self) -> None:
        """Keep ``self._page`` on the last (most recently opened) live tab."""
        try:
            pages = [p for p in self._context.pages if not p.is_closed()]
        except Exception:
            return
        if pages:
            self._page = pages[-1]

    def _tabs(self) -> dict:
        """List every open tab with its index, title and URL."""
        try:
            pages = list(self._context.pages)
        except Exception as e:
            return {"ok": False, "error": f"could not list tabs: {type(e).__name__}"}
        if not pages:
            return {"ok": False, "error": "no tabs open"}
        rows = []
        for i, p in enumerate(pages):
            try:
                title = (p.title() or "")[:70]
            except Exception:
                title = ""
            state = "closed" if p.is_closed() else p.url
            marker = " *" if p is self._page else ""
            rows.append(f"{i}{marker} [{state}] {title}")
        return {"ok": True, "text": "Open tabs:\n" + "\n".join(rows),
                "url": self._page.url if self._page else "", "title": "",
                "tab_count": len(pages)}

    def _tabs_after(self, note: str) -> dict:
        """Return the tab list after a tab operation (compact, no page text)."""
        res = self._tabs()
        if res.get("ok"):
            res["text"] = note + "\n" + res["text"]
        return res

    def _back(self) -> dict:
        """Go back one step in the current tab, then read.

        Cheaper than re-opening the listing: the browser serves it from its own
        history/cache, and the read returns no link list (the agent already has it
        from the first visit). `_settle()` is required here for the same reason as
        after a click — `domcontentloaded` fires before a SPA re-renders the list,
        and a single empty read makes the agent stop trusting back navigation.
        """
        try:
            if not self._page.go_back(wait_until="domcontentloaded", timeout=20000):
                return {"ok": False, "error": "no previous page in this tab",
                        "url": self._page.url}
        except Exception as e:
            return {"ok": False, "error": f"back failed: {type(e).__name__}"}
        self._settle()
        res = self._read()
        res["note"] = "went back"
        return res

    def _close_tab(self, arg: str) -> dict:
        """Close one tab by index; '' / 'extra' closes every tab but the active one."""
        arg = arg.strip().lower()
        try:
            pages = list(self._context.pages)
        except Exception as e:
            return {"ok": False, "error": f"could not list tabs: {type(e).__name__}"}
        if not pages:
            return {"ok": False, "error": "no tabs open"}
        closed = 0
        if arg in ("", "extra", "others", "all", "-1"):
            keep = self._page
            if arg == "all":
                keep = pages[0]          # 'all' still keeps one tab alive
            for p in pages:
                if p is keep:
                    continue
                try:
                    p.close()
                    closed += 1
                except Exception:
                    pass
            self._sync_page()
            return self._tabs_after(f"closed {closed} extra tab(s)")
        try:
            idx = int(arg)
        except Exception:
            return {"ok": False, "error": f"tab index must be a number, got '{arg}'"}
        if idx < 0 or idx >= len(pages):
            return {"ok": False, "error": f"no tab #{idx} (0..{len(pages) - 1})"}
        try:
            pages[idx].close()
        except Exception as e:
            return {"ok": False, "error": f"could not close tab #{idx}: {type(e).__name__}"}
        self._sync_page()
        if not self._page or self._page.is_closed():
            return {"ok": False, "error": "all tabs closed — open a URL to continue"}
        return self._tabs_after(f"closed tab #{idx}")

    def _switch_tab(self, arg: str) -> dict:
        """Activate a tab by index and read it."""
        try:
            pages = list(self._context.pages)
        except Exception as e:
            return {"ok": False, "error": f"could not list tabs: {type(e).__name__}"}
        try:
            idx = int(arg.strip())
        except Exception:
            return {"ok": False, "error": f"tab index must be a number, got '{arg}'"}
        if idx < 0 or idx >= len(pages):
            return {"ok": False, "error": f"no tab #{idx} (0..{len(pages) - 1})"}
        page = pages[idx]
        try:
            page.bring_to_front()
        except Exception:
            pass
        self._page = page
        res = self._read()
        res["note"] = f"switched to tab #{idx}"
        return res


# Module-level singleton so all tools share ONE open browser.
_WORKER = _BrowserWorker()


def _worker() -> _BrowserWorker:
    return _WORKER


# Shown when a read/click/back/tabs call finds no live session. It must lead back
# to a working path: the user closing the window by hand is the most common cause,
# and open_browser_session() now recovers from it (the dead worker is reset first).
CLOSED_HINT = ("No live browser session — the window was closed (by you or by the "
               "site). Call open_browser_session(url) to start a new one.")


# =============================================================================
# Tools: open_session, session_read, session_click, close_session
# =============================================================================

OPEN_SCHEMA = {
    "type": "function",
    "function": {
        "name": "open_browser_session",
        "description": (
            "Open a PERSISTENT visible browser and load a URL. The window stays OPEN "
            "between calls so you can open -> read -> click -> read -> close. Use for "
            "multi-step browsing (e.g. open a forum, click the newest thread, read it). "
            "If a CAPTCHA shows, the USER solves it in the window. Requires Playwright."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to open"},
            },
            "required": ["url"],
        },
    },
}

READ_SCHEMA = {
    "type": "function",
    "function": {
        "name": "session_read",
        "description": (
            "Read the current page in the OPEN browser session (keeps it open). Waits "
            "for the user to solve a CAPTCHA if one is showing. Returns title, main "
            "text, current URL, and a list of clickable links."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "max_chars": {"type": "integer", "description": "Max chars of text (default 4000)"},
            },
        },
    },
}

CLICK_SCHEMA = {
    "type": "function",
    "function": {
        "name": "session_click",
        "description": (
            "In the OPEN browser session, click a link (by its text or CSS selector) "
            "or navigate to a URL, then read the resulting page. Keeps the same window."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "target": {"type": "string",
                           "description": "Link text, CSS selector, or URL to click/open"},
                "max_chars": {"type": "integer", "description": "Max chars (default 4000)"},
            },
            "required": ["target"],
        },
    },
}

CLOSE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "close_browser_session",
        "description": "Close the persistent browser session when done.",
        "parameters": {"type": "object", "properties": {}},
    },
}


BACK_SCHEMA = {
    "type": "function",
    "function": {
        "name": "session_back",
        "description": (
            "Go BACK one page in the current tab, then read it. PREFER THIS over "
            "session_click on the listing URL: back navigation is served from the "
            "browser's own history, so it costs far fewer tokens (no re-download, "
            "no repeated link list). Use it to bounce between a listing and its "
            "items: open item -> read -> session_back -> open next item."
        ),
        "parameters": {"type": "object", "properties": {}},
    },
}

TABS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "session_tabs",
        "description": (
            "Manage the tabs of the OPEN browser session. action=list shows every open "
            "tab (index, URL, title; '*' marks the active tab). action=switch activates "
            "a tab by index and reads it. action=close closes a tab by index, or closes "
            "extra tabs: use 'extra' to keep only the active tab (cleans up leftover "
            "tabs), 'all' to keep just the first."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "switch", "close"],
                           "description": "What to do (default: list)"},
                "index": {"type": "integer",
                          "description": "Tab index for switch/close (omit for 'extra'/'all' close)"},
                "mode": {"type": "string", "enum": ["index", "extra", "all"],
                         "description": "For close: 'index' (default), 'extra' (keep active), 'all'"},
            },
        },
    },
}


def _site_hint(url: str) -> str:
    """One line telling the agent where it is in the site's hierarchy.

    Without this the agent burned several rounds rediscovering that a topic page
    can only get back to the listing via the home page (crawlable link lists on
    SPA forums are per-page). Cheap: 1 line, derived from the URL only.
    """
    if not url:
        return ""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        parts = [p for p in (parsed.path or "").split("/") if p]
    except Exception:
        return ""
    if not parts:
        return "This is the site root — its link list is the way in."
    # A detail page (e.g. /t/<slug>/<id>, /wiki/<page>, /p/<id>) usually offers no
    # sideways navigation; the listing is reached by going BACK, not by clicking
    # the listing again. Naming only session_back is deliberate: when the hint also
    # offered "open the site root" the model re-navigated instead (3 cheap back
    # steps turned into 3 full page loads + repeated link lists).
    if len(parts) >= 2:
        return ("You are on a DETAIL page. To open another item, call session_back "
                "to return to the listing — this page does not link to its "
                "siblings, and re-opening the listing costs far more tokens.")
    return ""


def _format(res: dict, max_chars: int = 4000) -> str:
    # A "no navigation" click is a deliberate short message, not a page dump.
    if res.get("no_navigation"):
        return f"NOTE: {res.get('error', 'click did not navigate')}"
    if not res.get("ok"):
        url = res.get("url")
        msg = f"Browser session error: {res.get('error', 'unknown')}"
        return f"{msg} (current URL: {url})" if url else msg
    # Tab listing / other text-only results.
    if not res.get("url") and res.get("text") and not res.get("title"):
        return clean_untrusted(res["text"], max_chars)
    out = [f"URL: {res.get('url', '')}", f"TITLE: {res.get('title', '')}"]
    hint = _site_hint(res.get("url", ""))
    if hint:
        out.append(f"NAV: {hint}")
    if res.get("note"):
        out.append(f"({res['note']})")
    out.append("")
    out.append(res.get("text", ""))
    links = res.get("links") or []
    if links:
        out.append("\nCLICKABLE LINKS:")
        out.extend(links[:30])
    return clean_untrusted("\n".join(out), max_chars + 1500)


def run_open(args: dict) -> str:
    url = str(args.get("url", "")).strip()
    if not url:
        return "url is required."
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    ok, reason = is_safe_url(url)
    if not ok:
        return f"Blocked URL (SSRF guard): {reason}"
    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT
    w = _worker()
    if not w.alive():
        # No usable session: (re)start one. restart() joins a dying worker thread
        # first, which is what makes "close the window by hand, then open again"
        # actually work instead of failing with TargetClosedError forever.
        w.restart()
    else:
        w.start()
    if not w.ready():
        err = w.error() or "browser did not start (unknown reason)"
        return (f"Could not start the browser session: {err}\n"
                "Tip: ensure Playwright browsers are installed "
                "(`playwright install chromium`) and a display is available.")
    try:
        nav = w.submit("nav:" + url, timeout=120)
    except Exception as e:
        return f"open failed: {type(e).__name__}: {e}"
    if not nav.get("ok"):
        return f"open failed: {nav.get('error', '')}"
    return _format(nav)


def run_read(args: dict) -> str:
    try:
        max_chars = max(500, min(int(args.get("max_chars", 4000) or 4000), 12000))
    except Exception:
        max_chars = 4000
    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT
    w = _worker()
    # Do NOT auto-start here: a read must never silently launch a fresh browser
    # (that returned "about:blank" after the user closed the window, which looked
    # like an empty page instead of "session is gone"). Only open_browser_session
    # starts a browser.
    if not w.alive():
        w.reset()
        return CLOSED_HINT
    res = w.submit("read")
    return _format(res, max_chars)


def run_click(args: dict) -> str:
    target = str(args.get("target", "")).strip()
    if not target:
        return "target is required."
    try:
        max_chars = max(500, min(int(args.get("max_chars", 4000) or 4000), 12000))
    except Exception:
        max_chars = 4000
    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT
    w = _worker()
    if not w.alive():
        w.reset()
        return CLOSED_HINT
    res = w.submit("click:" + target)
    return _format(res, max_chars)


def run_close(args: dict) -> str:
    w = _worker()
    if not w.alive():
        w.reset()
        return "No open browser session (nothing to close)."
    res = w.submit("close", timeout=30)
    return res.get("text", "Browser session closed.")


def run_back(args: dict) -> str:
    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT
    w = _worker()
    if not w.alive():
        w.reset()
        return CLOSED_HINT
    return _format(w.submit("back", timeout=120))


def run_tabs(args: dict) -> str:
    if not browser_fetch._playwright_available():
        return browser_fetch._INSTALL_HINT
    w = _worker()
    if not w.alive():
        w.reset()
        return CLOSED_HINT
    action = str(args.get("action", "list") or "list").strip().lower()
    if action == "switch":
        idx = args.get("index", 0)
        try:
            idx = int(idx)
        except Exception:
            return "index (integer) is required for switch."
        return _format(w.submit(f"switch:{idx}", timeout=120))
    if action == "close":
        mode = str(args.get("mode", "") or "").strip().lower()
        if mode in ("extra", "all"):
            return _format(w.submit(f"closetab:{mode}", timeout=60))
        if args.get("index") is None:
            return ("Provide index for close, or mode='extra' to keep only the active "
                    "tab / mode='all' to keep just the first.")
        try:
            idx = int(args.get("index"))
        except Exception:
            return "index must be an integer."
        return _format(w.submit(f"closetab:{idx}", timeout=60))
    return _format(w.submit("tabs", timeout=30))


# Generic `run` so this module is importable like the others (not registered as
# a single tool — the four tools above are wired individually in registry.py).
def run(args: dict) -> str:
    return ("Use open_browser_session / session_read / session_click / "
            "close_browser_session.")



