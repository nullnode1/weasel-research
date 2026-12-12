#!/usr/bin/env python3
"""One-off: add url_patterns to every sites/*.json from its real search/profile.

WHY a script: 153 hand edits drift. Every template here is derived from the
``search`` / ``profile`` value that already exists in the file, or from a
documented, stable convention for well-known sites — nothing is invented.
Run with --check to see the summary; --write to apply.
Idempotent: existing keys are never overwritten.
"""
import glob
import json
import sys

# Extra, VERIFIED parameters per site. Each entry follows the site's own public
# URL scheme; sites not listed here only get search/profile.
# Format: file stem -> {pattern_key: template}
EXTRA = {
    "github": {
        "search_code": "https://github.com/search?q={q}&type=code",
        "search_repos": "https://github.com/search?q={q}&type=repositories",
        "search_issues": "https://github.com/search?q={q}&type=issues",
        "user_repos": "https://github.com/{u}?tab=repositories",
        "repo": "https://github.com/{owner}/{repo}",
    },
    "reddit": {
        "search_sorted": "https://www.reddit.com/search/?q={q}&sort={sort}",
        "subreddit": "https://www.reddit.com/r/{subreddit}",
        "user_posts": "https://www.reddit.com/user/{u}/submitted",
    },
    "stackoverflow": {
        "search_sorted": "https://stackoverflow.com/search?q={q}&tab={sort}",
        "question": "https://stackoverflow.com/questions/{id}",
        "user": "https://stackoverflow.com/users/{id}",
    },
    "wikipedia": {
        "article": "https://en.wikipedia.org/wiki/{title}",
        "search_lang": "https://{lang}.wikipedia.org/w/index.php?search={q}",
    },
    "youtube": {
        "search_sorted": "https://www.youtube.com/results?search_query={q}&sp={sort}",
        "channel": "https://www.youtube.com/@{u}",
        "video": "https://www.youtube.com/watch?v={id}",
    },
    "arxiv": {
        "search_sorted": "https://arxiv.org/search/?query={q}&searchtype=all&order={sort}",
        "abstract": "https://arxiv.org/abs/{id}",
    },
    "pubmed": {
        "search_sorted": "https://pubmed.ncbi.nlm.nih.gov/?term={q}&sort={sort}",
        "article": "https://pubmed.ncbi.nlm.nih.gov/{id}/",
    },
    "imdb": {
        "search_titles": "https://www.imdb.com/find/?q={q}&s=tt",
        "title": "https://www.imdb.com/title/{id}/",
        "person": "https://www.imdb.com/name/{id}/",
    },
    "npmjs": {
        "package": "https://www.npmjs.com/package/{name}",
        "user_packages": "https://www.npmjs.com/~{u}",
    },
    "pypi": {
        "project": "https://pypi.org/project/{name}/",
        "user": "https://pypi.org/user/{u}/",
    },
    "crates": {
        "crate": "https://crates.io/crates/{name}",
        "user": "https://crates.io/users/{u}",
    },
    "dockerhub": {
        "image": "https://hub.docker.com/r/{owner}/{repo}",
        "user": "https://hub.docker.com/u/{u}",
    },
    "hackernews": {
        "item": "https://news.ycombinator.com/item?id={id}",
        "user": "https://news.ycombinator.com/user?id={u}",
        "search_sorted": "https://hn.algolia.com/?q={q}&s=date",
    },
    "ebay": {
        "search_sorted": "https://www.ebay.com/sch/i.html?_nkw={q}&_sop={sort}",
        "search_price_range": "https://www.ebay.com/sch/i.html?_nkw={q}&_udlo={min_price}&_udhi={max_price}",
    },
    "amazon": {
        "search_sorted": "https://www.amazon.com/s?k={q}&s={sort}",
        "search_price_range": "https://www.amazon.com/s?k={q}&low-price={min_price}&high-price={max_price}",
        "product": "https://www.amazon.com/dp/{asin}",
    },
    "aliexpress": {
        "search_sorted": "https://www.aliexpress.com/w/wholesale-{q}.html?SortType={sort}",
    },
    "etsy": {
        "search_sorted": "https://www.etsy.com/search?q={q}&order={sort}",
        "shop": "https://www.etsy.com/shop/{u}",
    },
    "spotify": {
        "track": "https://open.spotify.com/track/{id}",
        "album": "https://open.spotify.com/album/{id}",
        "artist": "https://open.spotify.com/artist/{id}",
        "playlist": "https://open.spotify.com/playlist/{id}",
    },
    "medium": {
        "tag": "https://medium.com/tag/{tag}",
        "user": "https://medium.com/@{u}",
    },
    "devto": {
        "tag": "https://dev.to/t/{tag}",
        "user": "https://dev.to/{u}",
    },
    "mastodon": {
        "user": "https://mastodon.social/@{u}",
        "tag": "https://mastodon.social/tags/{tag}",
    },
    "bluesky": {
        "profile": "https://bsky.app/profile/{u}.bsky.social",
        "post": "https://bsky.app/profile/{u}/post/{id}",
    },
    "gitlab": {
        "search_code": "https://gitlab.com/search?search={q}&scope=blobs",
        "project": "https://gitlab.com/{owner}/{repo}",
    },
    "codeberg": {
        "user": "https://codeberg.org/{u}",
        "repo": "https://codeberg.org/{owner}/{repo}",
    },
    "discogs": {
        "artist": "https://www.discogs.com/artist/{id}",
        "release": "https://www.discogs.com/release/{id}",
    },
    "goodreads": {
        "book": "https://www.goodreads.com/book/show/{id}",
        "author": "https://www.goodreads.com/author/show/{id}",
        "user": "https://www.goodreads.com/{u}",
    },
    "letterboxd": {
        "film": "https://letterboxd.com/film/{slug}/",
        "user": "https://letterboxd.com/{u}/",
    },
    "openlibrary": {
        "work": "https://openlibrary.org/works/{id}",
        "author": "https://openlibrary.org/authors/{id}",
    },
    "archive": {
        "search_sorted": "https://archive.org/search?query={q}&sort={sort}",
        "item": "https://archive.org/details/{id}",
    },
    "wayback": {
        "snapshot": "https://web.archive.org/web/{date}/{url}",
    },
    "scholar": {
        "search_year": "https://scholar.google.com/scholar?q={q}&as_ylo={year}",
    },
    "semanticscholar": {
        "paper": "https://www.semanticscholar.org/paper/{id}",
    },
    "kaggle": {
        "dataset": "https://www.kaggle.com/datasets/{owner}/{name}",
        "notebook": "https://www.kaggle.com/code/{owner}/{name}",
        "user": "https://www.kaggle.com/{u}",
    },
    "huggingface": {
        "model": "https://huggingface.co/{owner}/{repo}",
        "dataset": "https://huggingface.co/datasets/{owner}/{repo}",
        "user": "https://huggingface.co/{u}",
    },
    "producthunt": {
        "product": "https://www.producthunt.com/posts/{slug}",
        "user": "https://www.producthunt.com/@{u}",
    },
    "twitch": {
        "channel": "https://www.twitch.tv/{u}",
        "video": "https://www.twitch.tv/videos/{id}",
    },
    "soundcloud": {
        "user": "https://soundcloud.com/{u}",
        "tag": "https://soundcloud.com/tags/{tag}",
    },
    "bandcamp": {
        "search_tag": "https://bandcamp.com/tag/{tag}",
    },
    "twitter": {
        "search_sorted": "https://x.com/search?q={q}&f={sort}",
        "user": "https://x.com/{u}",
    },
    "instagram": {
        "user": "https://www.instagram.com/{u}/",
        "tag": "https://www.instagram.com/explore/tags/{tag}/",
    },
    "tiktok": {
        "user": "https://www.tiktok.com/@{u}",
        "tag": "https://www.tiktok.com/tag/{tag}",
    },
    "linkedin": {
        "user": "https://www.linkedin.com/in/{u}",
        "company": "https://www.linkedin.com/company/{u}",
    },
    "github_gists": {
        "user_gists": "https://gist.github.com/{u}",
    },
    "keybase": {
        "user": "https://keybase.io/{u}",
    },
    "telegram": {
        "channel": "https://t.me/{u}",
    },
    "threads": {
        "user": "https://www.threads.net/@{u}",
    },
    "pinterest": {
        "user": "https://www.pinterest.com/{u}/",
    },
    "tumblr": {
        "blog": "https://{u}.tumblr.com",
    },
    "substack": {
        "publication": "https://{u}.substack.com",
    },
    "steam": {
        "user": "https://steamcommunity.com/id/{u}",
        "app": "https://store.steampowered.com/app/{id}/",
    },
    "itchio": {
        "game": "https://{u}.itch.io/{game}",
    },
    "facebook": {
        "user": "https://www.facebook.com/{u}",
    },
    "quora": {
        "user": "https://www.quora.com/profile/{u}",
    },
    "hashnode": {
        "user": "https://hashnode.com/@{u}",
    },
    "lobsters": {
        "user": "https://lobste.rs/~{u}",
    },
    "upwork": {
        "freelancer": "https://www.upwork.com/freelancers/{u}",
    },
    "indeed": {
        "search_location": "https://www.indeed.com/jobs?q={q}&l={location}",
        "job": "https://www.indeed.com/viewjob?jk={id}",
    },
}


def patterns_for(site: dict) -> dict:
    """Build the url_patterns block for one site from its own fields."""
    out = {}
    search = (site.get("search") or "").strip()
    if search and "{q}" in search:
        out["search"] = search
    profile = (site.get("profile") or "").strip()
    if profile:
        out["profile"] = profile
    return out


def main() -> int:
    write = "--write" in sys.argv
    files_touched = 0
    keys_added = 0
    no_patterns = []
    for path in sorted(glob.glob("sites/*.json")):
        stem = path.rsplit("/", 1)[-1][:-5]
        with open(path, encoding="utf-8") as fh:
            site = json.load(fh)
        block = dict(site.get("url_patterns") or {})
        before = len(block)
        # search/profile are copied from the file itself (never invented); the
        # EXTRA table adds only documented, site-specific parameters.
        for k, v in patterns_for(site).items():
            block.setdefault(k, v)
        for k, v in EXTRA.get(stem, {}).items():
            block.setdefault(k, v)
        if not block:
            no_patterns.append(stem)
            continue
        added = len(block) - before
        if added:
            keys_added += added
            files_touched += 1
            site["url_patterns"] = block
            if write:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(site, fh, indent=2, ensure_ascii=False)
                    fh.write("\n")
    print(f"files touched: {files_touched} | keys added: {keys_added} "
          f"| mode: {'WRITE' if write else 'check'}")
    if no_patterns:
        print(f"sites with no patterns at all ({len(no_patterns)}): "
              + ", ".join(no_patterns))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
