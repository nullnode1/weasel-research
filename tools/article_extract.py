# =============================================================================
# tools/article_extract.py - Extract the MAIN readable content from a page
# -----------------------------------------------------------------------------
# The agent only needs the article, not the menus / sidebars / cookie banners /
# "related posts" clutter. Feeding raw page text to the model wastes tokens AND
# pushes the real content past the char limit (so it gets cut off before the
# important part). This module keeps only the main content.
#
# No extra dependency: uses BeautifulSoup (already required). Readability-style:
#   1) strip script/style/nav/footer/aside/form/iframe/ads/cookie banners,
#   2) prefer <article>/<main>, else score blocks by real-text density
#      (text vs. link density) and keep the densest paragraph container,
#   3) return (title, clean_text).
# =============================================================================

import re

from bs4 import BeautifulSoup


# Tags that never contain the article body.
_DROP_TAGS = (
    "script", "style", "noscript", "template", "svg", "canvas",
    "nav", "footer", "aside", "header", "form", "button", "input",
    "select", "textarea", "iframe", "dialog", "figure", "figcaption",
    "menu", "time",
)

# Attribute hints that mark boilerplate blocks (matched against class/id lower).
# NOTE: "comment"/"comments" are deliberately NOT here. Comment bodies are real
# readable content on forums, Q&A sites and blogs, and that is often exactly what
# research needs. Treating every `class="comment"` as boilerplate erased the
# discussion on Hacker News / Reddit / Discourse / XenForo pages; only the author
# and timestamp survived. Comment *widgets* (a "leave a reply" form, a login nag)
# are caught by DISQUS_HINTS + the short/empty rule in _remove_boilerplate().
_BOILERPLATE_HINTS = (
    "cookie", "consent", "banner", "advert", "ads-", "ad-slot", "sponsor",
    "promo", "newsletter", "subscribe", "signup", "share", "social",
    "sidebar", "side-bar", "related", "recommend", "popular", "trending",
    "footer", "navbar", "menu", "breadcrumb",
    "modal", "popup", "overlay", "paywall", "toolbar",
)

# Comment *furniture* rather than comment *content*: the "post a reply" form,
# the CMS's empty-comments notice, the "comments powered by ..." badge. If a node
# matches these, it holds no discussion text.
_COMMENT_FURNITURE_HINTS = (
    "comment-form", "commentform", "respond", "reply-form", "leave-a-reply",
    "comment-list-header", "no-comments", "comments-closed", "disqus",
)

# A "comment" container whose only text is a heading + a call to action carries no
# discussion. Real replies are a sentence or more; this stays low so a short but
# genuine reply is never dropped. The <textarea>/<form> check below is the strong
# signal — a reply box always has one, a thread never does.
_COMMENT_MIN_TEXT = 40

_WS = re.compile(r"[ \t\u00a0]+")


def _looks_like_boilerplate(tag) -> bool:
    """True if the block is almost certainly not article content."""
    ident = " ".join(
        filter(None, [" ".join(tag.get("class", []) or []), tag.get("id", "")])
    ).lower()
    return any(h in ident for h in _BOILERPLATE_HINTS)


def _is_comment_furniture(tag) -> bool:
    """True for the comment widget (reply form, empty-state text), not a thread."""
    ident = " ".join(
        filter(None, [" ".join(tag.get("class", []) or []), tag.get("id", "")])
    ).lower()
    if any(h in ident for h in _COMMENT_FURNITURE_HINTS):
        return True
    if "comment" not in ident:
        return False
    # Strongest signal: a container with an input control is the "post a reply"
    # widget. A thread of replies never contains a textarea/form.
    if tag.find(["textarea", "input", "form"]):
        return True
    # Otherwise: a "comments" box with almost no text is a heading + button.
    return _text_len(tag) < _COMMENT_MIN_TEXT


def _text_len(el) -> int:
    return len(el.get_text(" ", strip=True))


def _link_density(el, total: int) -> float:
    """Fraction of the block's text that lives inside <a> tags (0..1)."""
    if total <= 0:
        return 1.0
    link_text = sum(_text_len(a) for a in el.find_all("a"))
    return min(1.0, link_text / total)


def _clean_text(text: str) -> str:
    text = _WS.sub(" ", text or "")
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def _candidate_blocks(soup):
    """Yield candidate content containers, best guess first."""
    seen = set()
    # 1) Semantic containers
    for sel in ("article", "main", "[role=main]", "#content", "#mw-content-text",
                "#main", "div.post", "div.article", "div.entry-content",
                "div#bodyContent", "div.mw-parser-output"):
        for el in soup.select(sel):
            if id(el) not in seen:
                seen.add(id(el))
                yield el
    # 2) Comment threads. On a forum / Q&A / HN-style page the discussion is the
    #    content, and it may sit outside <article>, so it must be a candidate.
    for sel in (".commtext", ".comment-body", ".comment-content",
                "[class*='comment']", "#comments", "[id*='comments']"):
        try:
            for el in soup.select(sel):
                if id(el) not in seen and _text_len(el) >= _COMMENT_MIN_TEXT:
                    seen.add(id(el))
                    yield el
        except Exception:
            continue
    # 3) Every container that holds paragraphs
    for el in soup.find_all(["div", "section", "td"]):
        if id(el) in seen:
            continue
        if el.find(["p", "h1", "h2", "h3"]):
            seen.add(id(el))
            yield el


def _remove_boilerplate(soup):
    """Remove clearly-non-article blocks, but never nuke real content.

    We only decompose nodes that are boilerplate-y AND not enormous, so a top
    wrapper like <div id="content"> (which contains the article) is never deleted
    just because one child is a sidebar.

    Comment threads are KEPT (see _BOILERPLATE_HINTS): on a forum or Q&A page the
    discussion IS the answer. Only the comment widget around them is dropped.
    """
    for tag in soup.find_all(True):
        if not tag.attrs:
            continue
        if _text_len(tag) > 4000:          # too big to be pure boilerplate
            continue
        if _looks_like_boilerplate(tag) or _is_comment_furniture(tag):
            tag.decompose()


def extract(html: str) -> tuple:
    """Return (title, main_text) for a page's HTML.

    Strips boilerplate and picks the densest real-text block so the model gets
    the ARTICLE, not the chrome. Falls back to the whole cleaned body.
    """
    soup = BeautifulSoup(html or "", "html.parser")

    title = ""
    if soup.title and soup.title.get_text(strip=True):
        title = soup.title.get_text(" ", strip=True)

    # 1) Drop tags that never hold article text.
    for tag in soup(list(_DROP_TAGS)):
        tag.decompose()
    # 2) Drop obvious boilerplate blocks (cookied banners, sidebars, ads...).
    _remove_boilerplate(soup)

    # 3) Pick the best real-content container.
    best, best_score = None, 0.0
    for el in _candidate_blocks(soup):
        total = _text_len(el)
        if total < 140:                       # too small to be the article
            continue
        density = _link_density(el, total)
        if density > 0.6:                     # mostly links -> nav/list
            continue
        score = total * (1.0 - density)
        if score > best_score:
            best, best_score = el, score

    body = best.get_text("\n", strip=True) if best is not None else soup.get_text("\n", strip=True)
    text = _clean_text(body)

    # If extraction somehow produced little, fall back to the whole document.
    if len(text) < 200:
        text = _clean_text(soup.get_text("\n", strip=True))

    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else ""
    return title, text


def extract_with_fallback(html: str, plain_to_text):
    """Extract main content; if that fails, use a provided html_to_text(html).

    ``plain_to_text`` is the legacy ``html_to_text`` callable returning
    (title, text) — used as a safety net so behaviour never gets worse.
    """
    try:
        title, text = extract(html)
        if text and len(text.strip()) >= 120:
            return title, text
    except Exception:
        pass
    return plain_to_text(html)
