"""JS/TS エコシステム トレンド — GitHub Search API (JavaScript/TypeScript)

bestofjs.org は公開 REST API を持たないため GitHub Search API で代替。
stars:>500 の JS/TS リポジトリを週次更新順で取得する。
"""

import sys
import time
from datetime import UTC, datetime, timedelta

import httpx

from models import Repo

_BASE = "https://api.github.com/search/repositories"


def _fetch_lang(lang: str, headers: dict, since: str, per_lang: int, now: str) -> list[Repo]:
    """言語別に取得する。429 のみ Retry-After 秒待って 1 回再試行し、それ以外の失敗は空リスト。

    github_search._get_page は 429 を待たずスキップし 5xx を指数バックオフで再試行する。
    こちらは検索 API の 1 分窓に当たりやすい JS/TS の 2 リクエストを落とさないよう、意図的に 429 を待つ。
    """
    params = {
        "q": f"language:{lang} pushed:>{since} stars:>500",
        "sort": "stars",
        "order": "desc",
        "per_page": per_lang,
    }
    for attempt in range(2):
        prefix = "retry " if attempt else ""
        try:
            r = httpx.get(_BASE, params=params, headers=headers, timeout=30.0)
            r.raise_for_status()
            break
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code == 429 and attempt == 0:
                retry_after = int(e.response.headers.get("Retry-After", 60))
                print(f"  [bestofjs] {lang}: 429 rate-limited, retry in {retry_after}s")
                time.sleep(retry_after)
                continue
            label = f"{prefix}failed — HTTP {code}" if attempt else f"HTTP {code}"
            print(f"  [bestofjs] {lang}: {label}", file=sys.stderr)
            raise
        except httpx.RequestError as e:
            print(f"  [bestofjs] {lang}: {prefix}request error — {e}", file=sys.stderr)
            raise
    else:
        # 2 回とも break/return せずに抜けることはないが、型チェッカに r の確定を伝えるための保険
        raise RuntimeError("bestofjs: retries exhausted")

    repos = []
    for item in r.json().get("items", []):
        if not item.get("full_name"):
            continue
        repos.append(
            Repo(
                full_name=item["full_name"],
                description=item.get("description") or "",
                stars=item.get("stargazers_count", 0),
                lang=item.get("language"),
                topics=item.get("topics") or [],
                license=(item.get("license") or {}).get("spdx_id"),
                source="bestofjs",
                fetched_at=now,
            )
        )
    return repos


def collect(token: str = "", days_back: int = 7, per_lang: int = 50) -> list[Repo]:
    since = (datetime.now(UTC) - timedelta(days=days_back)).strftime("%Y-%m-%d")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    now = datetime.now(UTC).isoformat()

    repos: list[Repo] = []
    for lang in ("JavaScript", "TypeScript"):
        repos.extend(_fetch_lang(lang, headers, since, per_lang, now))
    return repos
