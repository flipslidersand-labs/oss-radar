"""github.com/trending スクレイパー — 全言語トレンドページ"""

import sys
from datetime import UTC, datetime

import httpx
from bs4 import BeautifulSoup

from models import Repo

_BASE = "https://github.com/trending"


def _parse_stars(text: str) -> int:
    text = text.strip().replace(",", "").lower()
    if text.endswith("k"):
        try:
            return int(float(text[:-1]) * 1000)
        except ValueError:
            return 0
    try:
        return int(text)
    except ValueError:
        return 0


def collect(since: str = "daily") -> list[Repo]:
    """
    since: "daily" | "weekly" | "monthly"
    """
    url = _BASE
    now = datetime.now(UTC).isoformat()

    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        r = client.get(url, params={"since": since}, headers={"Accept": "text/html"})
        r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    repos: list[Repo] = []

    for article in soup.select("article.Box-row"):
        name_tag = article.select_one("h2 a")
        if not name_tag:
            continue
        href = name_tag.get("href")
        if not isinstance(href, str):
            continue
        full_name = href.lstrip("/")
        if "/" not in full_name:
            continue

        desc_tag = article.select_one("p")
        description = desc_tag.get_text(strip=True) if desc_tag else ""

        lang_tag = article.select_one('[itemprop="programmingLanguage"]')
        language = lang_tag.get_text(strip=True) if lang_tag else None

        stars_tag = article.select_one('a[href$="/stargazers"]')
        stars = _parse_stars(stars_tag.get_text()) if stars_tag else 0

        repos.append(
            Repo(
                full_name=full_name,
                description=description,
                stars=stars,
                lang=language,
                topics=[],
                license=None,
                source="gh_trending",
                fetched_at=now,
            )
        )

    if not repos:
        print(
            f"[gh_trending] WARNING: 0 repos scraped (since={since}) — HTML 構造変更の可能性",
            file=sys.stderr,
        )

    return repos
