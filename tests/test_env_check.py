"""oss_radar.env_check.insecure_embed_url_warning() のユニットテスト"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from oss_radar.env_check import insecure_embed_url_warning


@pytest.mark.parametrize(
    "url",
    [
        "http://your-embed-svc:9092/embed/batch",
        "http://192.168.1.10:9092/embed/batch",
    ],
)
def test_warns_on_remote_http_with_key(url):
    assert insecure_embed_url_warning(url, "secret") is not None


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:9092/embed/batch",
        "http://127.0.0.1:9092/embed/batch",
        "http://[::1]:9092/embed/batch",
        "https://embed.example.com/embed/batch",
    ],
)
def test_no_warning_for_local_or_https(url):
    assert insecure_embed_url_warning(url, "secret") is None


def test_no_warning_without_api_key():
    assert insecure_embed_url_warning("http://your-embed-svc:9092/embed/batch", "") is None


# --- QDRANT_URL (リモート http に API キーを平文送信する設定) ---


@pytest.mark.parametrize(
    "url",
    [
        "http://qdrant.example.com:6333",
        "http://192.168.1.10:6333",
    ],
)
def test_qdrant_warns_on_remote_http_with_key(url):
    from oss_radar.env_check import insecure_qdrant_url_warning

    warn = insecure_qdrant_url_warning(url, "secret")
    assert warn is not None
    assert "QDRANT_URL" in warn and "QDRANT_API_KEY" in warn


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:6333",
        "http://127.0.0.1:6333",
        "http://[::1]:6333",
        "https://qdrant.example.com",
    ],
)
def test_qdrant_no_warning_on_local_or_https(url):
    from oss_radar.env_check import insecure_qdrant_url_warning

    assert insecure_qdrant_url_warning(url, "secret") is None


def test_qdrant_no_warning_without_api_key():
    from oss_radar.env_check import insecure_qdrant_url_warning

    assert insecure_qdrant_url_warning("http://qdrant.example.com:6333", "") is None
