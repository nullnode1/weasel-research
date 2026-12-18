# =============================================================================
# tools/browser/challenge.py - Human-verification / bot-wall detection
# -----------------------------------------------------------------------------
# Pure string heuristics used by browser_fetch/browser_search. Kept separate
# from the Playwright driver so the detection rules can be unit-tested without
# a browser and changed without touching the launch/wait loop.
# =============================================================================

# HTML signatures that indicate a human-verification / bot wall is present.
_CHALLENGE_SIGNS = (
    "just a moment",            # Cloudflare interstitial
    "checking your browser",    # Cloudflare
    "cf-challenge", "cf_chl_opt", "challenge-platform",  # Cloudflare markers
    "h-captcha", "hcaptcha", "hcaptcha.com",             # hCaptcha
    "g-recaptcha", "recaptcha", "grecaptcha",            # reCAPTCHA
    "cf-turnstile", "turnstile",                          # Cloudflare Turnstile
    "verify you are human", "are you a robot", "human verification",
    "ddos protection by", "please wait while we verify",
)

# Phrases a Cloudflare interstitial shows AFTER the human solved it but BEFORE the
# real site answers. Without this the solver looks "done" (lots of visible text, no
# challenge form) while the page is still the interstitial, so the reader grabs the
# interstitial and the reload below starts a FRESH challenge — an endless loop.
_CHALLENGE_PENDING_SIGNS = (
    "verification successful",
    "waiting for",                    # "Waiting for www.example.com to respond"
    "checking if the site connection is secure",
    "needs to review the security of your connection",
    "please stand by",
    "verifying you are human",
)


def detect_challenge(html: str, url: str = "") -> str:
    """Return a short challenge name if the page is a verification wall, else "".

    Pure string check (no network) so it is easy to unit-test.

    A challenge *marker* alone is not enough: after a Cloudflare/hCaptcha solve,
    leftover challenge scripts often stay in the DOM while the real page is
    already rendered underneath. But we must NOT use raw HTML size as the signal
    (Google/DDG challenge pages are huge). Instead, treat it as solved only when
    there is a LOT of real visible text — see _has_real_content().
    """
    low = (html or "").lower()

    label = ""
    if "hcaptcha" in low or "h-captcha" in low:
        label = "hCaptcha"
    elif "recaptcha" in low or "g-recaptcha" in low or "grecaptcha" in low:
        label = "reCAPTCHA"
    elif "turnstile" in low or "cf-turnstile" in low:
        label = "Cloudflare Turnstile"
    elif any(s in low for s in ("just a moment", "checking your browser",
                                "cf-challenge", "cf_chl_opt", "challenge-platform",
                                "unusual traffic", "our systems have detected")):
        label = "Cloudflare challenge"
    if not label and any(s in low for s in _CHALLENGE_SIGNS):
        label = "human verification"
    if not label:
        return ""

    # A challenge marker is present. If the page ALSO has a big body of real
    # readable text, the challenge was likely already solved — treat as clear.
    # EXCEPTION: while the interstitial is still mid-handshake ("verification
    # successful", "waiting for ... to respond") the text is the interstitial's
    # own, not the site's. Reporting it as solved made the caller read that text
    # and reload, which started a new challenge (the loop users saw).
    if challenge_pending(html):
        return label + " (still verifying)"
    if _has_real_content(html):
        return ""
    return label


def _has_real_content(html: str, min_chars: int = 1500) -> bool:
    """Heuristic: does the page have a substantial amount of real article text?

    Counts visible-ish text minus scripts/styles. Avoids being fooled by huge
    challenge pages that are mostly JS. Used together with detect_challenge.
    """
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html or "", "html.parser")
        for tag in soup(["script", "style", "noscript", "head"]):
            tag.decompose()
        text = soup.get_text(" ", strip=True)
        return len(text) >= min_chars
    except Exception:
        return False


def challenge_pending(html: str) -> bool:
    """True while Cloudflare/other interstitials are still mid-handshake.

    Pure string check (no network), so it is cheap to poll and easy to test.
    """
    low = (html or "").lower()
    return any(sign in low for sign in _CHALLENGE_PENDING_SIGNS)
