# oss-radar

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)
![License](https://img.shields.io/github/license/flipslidersand-labs/oss-radar)

Release type: `service`

---

## Status / 現状

- Updated: 2026-12-27 / 更新日: 2026-12-27
- Stage: collects trending repositories from four sources and offers semantic search through a CLI and an MCP server. The last change on `main` was on 2026-12-12, and its CI passed with 180 tests. / 段階: 4 つの収集元から流行のリポジトリを集め、CLI と MCP サーバーで意味検索できる。`main` の最後の変更は 2026-12-12 で、その CI はテスト 180 件が通った。
- Next: run CI on and review the fixes for lost license data (#173, PR #179) and hidden fetch failures (#174, PR #181). / 次にやること: ライセンス情報が消える不具合(#173、PR #179)と、取得の失敗が見えない不具合(#174、PR #181)の直しの CI を動かし、レビューする。

## Analysis / 分析

- [Analysis](docs/analysis.md) (Japanese): guidelines for changes, assessment, and improvements / 改修の指針・観点別の評価・改善点
- [Metrics](docs/metrics.csv): weekly commits, pull requests, and issues / 週ごとのコミット・PR・Issue など

## English

GitHub trending collector & semantic search — collects OSS trends from multiple sources and stores them in Qdrant for semantic search.

### Features

- **Collect** (4 sources): GitHub Search API / github.com/trending scrape / JS-TS focused (bestofjs) / ossinsight.io
- **Ingest**: MINIPC e5 embedding → upsert into Qdrant `github-trending` collection (deduplication)
- **Search**: Natural language query + lang/license/stars-min filters for semantic search
- **Stats**: after each run, per-source counts and timings are recorded as a snapshot in the `oss-radar-stats` collection (used by the health check)

### Directory Structure

```
oss-radar/
├── collectors/
│   ├── github_search.py   # GitHub Search API (all languages)
│   ├── gh_trending.py     # github.com/trending scrape
│   ├── bestofjs.py        # JS/TS focused (GitHub Search alternative)
│   └── ossinsight.py      # ossinsight.io trends
├── oss_radar/
│   ├── query.py           # SearchClient — embed + Qdrant shared helper
│   ├── stats.py           # Snapshot of per-source counts → oss-radar-stats
│   └── env_check.py       # Startup warnings for insecure settings
├── scripts/
│   ├── deploy.sh          # Auto-deploy to host (git pull + pip sync)
│   ├── oss-radar-health.sh # Weekly health check (Qdrant count / embed / Discord)
│   └── logrotate-oss-radar.conf
├── tests/                 # pytest unit tests (`make test`)
├── errors/                # Notes on past errors and pitfalls
├── ingest.py              # embed + Qdrant upsert
├── search.py              # Semantic search CLI
├── mcp_server.py          # MCP server (search_trending tool for Claude Code)
├── main.py                # Collect + dedup + ingest orchestration
├── community.py           # HN / Zenn / Hatena collection → community-posts
├── models.py              # Repo / Post dataclasses
├── Makefile               # setup / collect / dry-run / search / test / lint
├── requirements.txt
├── requirements-dev.txt   # ruff / pyright / pytest
└── ruff.toml              # lint config
```

### Setup

```bash
git clone https://github.com/flipslidersand-labs/oss-radar.git
cd oss-radar
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Edit .env and set each value
```

### Environment Variables (.env)

| Variable | Description | Example |
|---|---|---|
| `GITHUB_TOKEN` | GitHub PAT (rate limit relief for Search API) | `ghp_xxxx` |
| `QDRANT_URL` | Qdrant connection URL | `http://localhost:6333` |
| `QDRANT_API_KEY` | Qdrant API key (optional; set when Qdrant runs with API-key auth) | `xxxx` |
| `EMBED_URL` | embedding-svc endpoint | `http://your-embed-svc:9092/embed/batch` |
| `EMBED_API_KEY` | embedding-svc API key (use an `https://` `EMBED_URL` for non-local hosts — over `http://` the key is sent in plaintext; a startup warning is shown) | `xxxx` |
| `EMBED_COLLECTION` | embedding-svc model routing | `sessions` |
| `COLLECTION` | Qdrant collection name | `github-trending` |

### Usage

```bash
# Collect all sources + Qdrant ingest
set -a && source .env && set +a
.venv/bin/python main.py

# dry-run (display results without writing to Qdrant)
.venv/bin/python main.py --dry-run

# Skip ossinsight
.venv/bin/python main.py --skip-ossinsight

# Tests / lint (see `make help` for all targets)
make test
make lint
```

### Community posts (HN / Zenn / Hatena Bookmark)

Collected into a separate collection (`community-posts`, override with `COMMUNITY_COLLECTION`) so repo search is not mixed with articles.

```bash
set -a && source .env && set +a
.venv/bin/python community.py --dry-run   # fetch and print only
.venv/bin/python community.py             # upsert into community-posts

# search the community collection
COLLECTION=community-posts .venv/bin/python search.py "LLM"
```

### Search

```bash
set -a && source .env && set +a

# Semantic search
.venv/bin/python search.py "stream processing OSS for reference"

# With filters
.venv/bin/python search.py "easy to embed library" --lang Rust --limit 5
.venv/bin/python search.py "ML pipeline" --license MIT --stars-min 500

# Source / date filters
.venv/bin/python search.py "stream processing" --source ossinsight
.venv/bin/python search.py "Go framework" --since 2026-08-20
```

### MCP Server (Claude Code Integration)

Start `mcp_server.py` to use the `search_trending` tool directly from Claude Code.

Example `.claude/settings.json` registration:

```json
{
  "mcpServers": {
    "oss-radar": {
      "command": "python",
      "args": ["/path/to/oss-radar/mcp_server.py"],
      "env": {
        "QDRANT_URL": "http://localhost:6333",
        "EMBED_URL": "http://your-embed-svc:9092/embed/batch",
        "EMBED_API_KEY": "xxxx",
        "EMBED_COLLECTION": "sessions",
        "COLLECTION": "github-trending"
      }
    }
  }
}
```

### Cron (Auto-collect & Auto-deploy)

| cron | Schedule | Content |
|---|---|---|
| Collect | Daily 07:00 JST (22:00 UTC) | Run `main.py` → log: `/var/log/oss-radar.log` |
| Community | Daily 07:30 JST (22:30 UTC) | Run `community.py` → log: `/var/log/oss-radar-community.log` (per-source counts) |
| Deploy | Every hour at :00 | `scripts/deploy.sh` (git pull + pip sync) → log: `/var/log/oss-radar-deploy.log` |

### Operations

#### logrotate Setup

Place rotation config for `/var/log/oss-radar.log` and `/var/log/oss-radar-deploy.log`:

```bash
sudo cp scripts/logrotate-oss-radar.conf /etc/logrotate.d/oss-radar
```

Config: weekly / rotate 4 / compress / missingok / notifempty

Verify:

```bash
sudo logrotate -d /etc/logrotate.d/oss-radar
```

#### Weekly Health Check Setup

Set the following in `~/.config/oss-radar/env`:

```bash
QDRANT_URL=http://localhost:6333
EMBED_API_URL=http://your-embed-svc:9092
COLLECTION=github-trending
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxxx/yyyy
```

Add to crontab (`crontab -e`):

```cron
0 8 * * 0 bash ~/oss-radar/scripts/oss-radar-health.sh >> /var/log/oss-radar-health.log 2>&1
```

Checks:

- embed service (`EMBED_API_URL/health`) connectivity
- Qdrant `github-trending` collection `points_count` vs previous run
- Discord warning if no new ingests

### Notes

- `bestofjs.org` has no public REST API, so GitHub Search API (JS/TS) is used as an alternative
- embedding-svc requires `X-API-Key` header + `collection`/`mode` fields
- CI requires the repository/organization variable `GATE_RUNNER` (e.g. `ubuntu-latest`). Workflows reference it without a default; if it is unset, jobs cannot be scheduled

---

## 日本語

GitHub trending collector & semantic search — 複数ソースから OSS トレンドを収集し、Qdrant に蓄積してセマンティック検索するツール。

### 主な機能

- **収集** (4ソース): GitHub Search API / github.com/trending scrape / JS-TS特化 / ossinsight.io
- **ingest**: e5 embedding → Qdrant `github-trending` コレクションへ upsert (重複排除)
- **検索**: 自然言語クエリ + lang/license/stars-min フィルタによるセマンティック検索
- **統計**: 実行ごとにソース別の件数・所要時間を `oss-radar-stats` コレクションへ snapshot として記録(ヘルスチェックで使用)

### ディレクトリ構成

```
oss-radar/
├── collectors/
│   ├── github_search.py   # GitHub Search API (全言語)
│   ├── gh_trending.py     # github.com/trending スクレイプ
│   ├── bestofjs.py        # JS/TS 特化 (GitHub Search 代替)
│   └── ossinsight.py      # ossinsight.io トレンド
├── oss_radar/
│   ├── query.py           # SearchClient — embed + Qdrant 共通ヘルパー
│   ├── stats.py           # ソース別件数の snapshot → oss-radar-stats
│   └── env_check.py       # 危険な設定の起動時警告
├── scripts/
│   ├── deploy.sh          # ホスト自動デプロイ (git pull + pip sync)
│   ├── oss-radar-health.sh # 週次ヘルスチェック (Qdrant 件数 / embed / Discord)
│   └── logrotate-oss-radar.conf
├── tests/                 # pytest ユニットテスト (`make test`)
├── errors/                # 過去のエラー・ハマりどころの記録
├── ingest.py              # embed + Qdrant upsert
├── search.py              # セマンティック検索 CLI
├── mcp_server.py          # MCP サーバー (Claude Code から search_trending ツールを呼ぶ)
├── main.py                # 収集 + dedup + ingest オーケストレーション
├── community.py           # HN / Zenn / はてブ収集 → community-posts
├── models.py              # Repo / Post データクラス
├── Makefile               # setup / collect / dry-run / search / test / lint
├── requirements.txt
├── requirements-dev.txt   # ruff / pyright / pytest
└── ruff.toml              # lint 設定
```

### セットアップ

```bash
git clone https://github.com/flipslidersand-labs/oss-radar.git
cd oss-radar
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# .env を編集して各値を設定
```

### 環境変数 (.env)

| 変数 | 説明 | 例 |
|---|---|---|
| `GITHUB_TOKEN` | GitHub PAT (Search API レート制限緩和) | `ghp_xxxx` |
| `QDRANT_URL` | Qdrant 接続先 | `http://localhost:6333` |
| `QDRANT_API_KEY` | Qdrant API キー(任意。Qdrant で API キー認証を有効にしている場合に設定) | `xxxx` |
| `EMBED_URL` | embedding-svc エンドポイント | `http://your-embed-svc:9092/embed/batch` |
| `EMBED_API_KEY` | embedding-svc API キー(localhost 以外は `https://` の `EMBED_URL` を推奨。`http://` だとキーが平文で流れ社内ネットワークでも盗聴リスクあり。起動時に警告を出す) | `xxxx` |
| `EMBED_COLLECTION` | embedding-svc モデルルーティング用 | `sessions` |
| `COLLECTION` | Qdrant コレクション名 | `github-trending` |

### 実行方法

```bash
# 全ソース収集 + Qdrant ingest
set -a && source .env && set +a
.venv/bin/python main.py

# dry-run (Qdrant に書かず結果表示)
.venv/bin/python main.py --dry-run

# ossinsight スキップ
.venv/bin/python main.py --skip-ossinsight

# テスト / lint (ターゲット一覧は `make help`)
make test
make lint
```

### コミュニティ記事 (HN / Zenn / はてなブックマーク)

repo 検索に記事が混ざらないよう、別コレクション `community-posts` に入れる（`COMMUNITY_COLLECTION` で変更可）。

```bash
set -a && source .env && set +a
.venv/bin/python community.py --dry-run   # 取得して表示するだけ
.venv/bin/python community.py             # community-posts に upsert

# コミュニティコレクションを検索
COLLECTION=community-posts .venv/bin/python search.py "LLM"
```

### 検索

```bash
set -a && source .env && set +a

# セマンティック検索
.venv/bin/python search.py "設計参考になるストリーム処理OSS"

# フィルタ付き
.venv/bin/python search.py "組み込みやすいライブラリ" --lang Rust --limit 5
.venv/bin/python search.py "MLパイプライン" --license MIT --stars-min 500

# 収集元・期間フィルタ
.venv/bin/python search.py "stream processing" --source ossinsight
.venv/bin/python search.py "Go framework" --since 2026-08-20
```

### MCP サーバー (Claude Code 連携)

`mcp_server.py` を起動すると、Claude Code から `search_trending` ツールで直接検索できる。

`.claude/settings.json` への登録例:

```json
{
  "mcpServers": {
    "oss-radar": {
      "command": "python",
      "args": ["/path/to/oss-radar/mcp_server.py"],
      "env": {
        "QDRANT_URL": "http://localhost:6333",
        "EMBED_URL": "http://your-embed-svc:9092/embed/batch",
        "EMBED_API_KEY": "xxxx",
        "EMBED_COLLECTION": "sessions",
        "COLLECTION": "github-trending"
      }
    }
  }
}
```

### MINIPC cron (自動収集・自動デプロイ)

| cron | スケジュール | 内容 |
|---|---|---|
| 収集 | 毎日 07:00 JST (22:00 UTC) | `main.py` 実行 → ログ: `/var/log/oss-radar.log` |
| コミュニティ | 毎日 07:30 JST (22:30 UTC) | `community.py` 実行 → ログ: `/var/log/oss-radar-community.log`(ソース別件数) |
| デプロイ | 毎時 0 分 | `scripts/deploy.sh` (git pull + pip sync) → ログ: `/var/log/oss-radar-deploy.log` |

### 運用手順

#### logrotate デプロイ

`/var/log/oss-radar.log` および `/var/log/oss-radar-deploy.log` のローテーション設定を配置:

```bash
sudo cp scripts/logrotate-oss-radar.conf /etc/logrotate.d/oss-radar
```

設定内容: weekly / rotate 4 / compress / missingok / notifempty

動作確認:

```bash
sudo logrotate -d /etc/logrotate.d/oss-radar
```

#### 週次ヘルスチェック登録方法

`~/.config/oss-radar/env` に以下を設定:

```bash
QDRANT_URL=http://localhost:6333
EMBED_API_URL=http://your-embed-svc:9092
COLLECTION=github-trending
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxxx/yyyy
```

crontab に追加 (`crontab -e`):

```cron
0 8 * * 0 bash ~/oss-radar/scripts/oss-radar-health.sh >> /var/log/oss-radar-health.log 2>&1
```

チェック内容:

- embed サービス (`EMBED_API_URL/health`) の疎通確認
- Qdrant `github-trending` コレクションの `points_count` を前回実行時と比較
- 0 件以上増加していない場合は Discord に警告通知

### 注意事項

- `bestofjs.org` は公開 REST API を持たないため、GitHub Search API (JS/TS) で代替
- embedding-svc は `X-API-Key` ヘッダー + `collection`/`mode` フィールド必須
- CI にはリポジトリ/組織変数 `GATE_RUNNER`(例: `ubuntu-latest`)の設定が必須。workflow は既定値なしで参照するため、未設定だとジョブが割り当てられない
