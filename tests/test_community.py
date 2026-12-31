"""community.dedup() と Post.to_payload() のテスト"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from community import dedup
from models import Post


def _p(url, score, source="hn"):
    return Post(url=url, title="t", score=score, source=source, fetched_at="x")


def test_dedup_keeps_highest_score_per_url():
    out = dedup([_p("u", 1), _p("u", 9, "hatena"), _p("v", 2), _p("", 5)])
    assert {(p.url, p.score, p.source) for p in out} == {
        ("u", 9, "hatena"),
        ("v", 2, "hn"),
    }


def test_payload_has_search_compat_keys():
    d = _p("https://a", 7).to_payload()
    assert d["full_name"] == "t" and d["stars"] == 7 and d["description"] == "https://a"


# --- 起動時の平文送信警告 ---


def _patch_collectors(monkeypatch):
    from collectors import hatena, hn, zenn

    for mod in (hn, zenn, hatena):
        monkeypatch.setattr(mod, "collect", lambda: [])


def test_main_warns_on_insecure_embed_and_qdrant_urls(monkeypatch, capsys):
    import community

    _patch_collectors(monkeypatch)
    monkeypatch.setattr(community, "EMBED_URL", "http://embed.example.com/embed/batch")
    monkeypatch.setattr(community, "EMBED_API_KEY", "secret")
    monkeypatch.setattr(community, "QDRANT_URL", "http://qdrant.example.com:6333")
    monkeypatch.setattr(community, "QDRANT_API_KEY", "secret")

    community.main.callback(dry_run=True)

    err = capsys.readouterr().err
    assert "EMBED_URL" in err and "EMBED_API_KEY が平文" in err
    assert "QDRANT_URL" in err and "QDRANT_API_KEY が平文" in err


def test_main_no_warning_on_local_urls(monkeypatch, capsys):
    import community

    _patch_collectors(monkeypatch)
    monkeypatch.setattr(community, "EMBED_URL", "http://localhost:9092/embed/batch")
    monkeypatch.setattr(community, "EMBED_API_KEY", "secret")
    monkeypatch.setattr(community, "QDRANT_URL", "http://localhost:6333")
    monkeypatch.setattr(community, "QDRANT_API_KEY", "secret")

    community.main.callback(dry_run=True)

    assert capsys.readouterr().err == ""
