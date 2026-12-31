"""環境変数の安全性チェック(起動時警告用)"""

from urllib.parse import urlparse

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _insecure_http_warning(url: str, api_key: str, name: str, key_name: str) -> str | None:
    """api_key を http:// 経由でローカル以外へ送る設定なら警告文を返す。問題なければ None。"""
    if not api_key:
        return None
    parsed = urlparse(url)
    if parsed.scheme != "http" or parsed.hostname in _LOCAL_HOSTS:
        return None
    return (
        f"{name} ({url}) が http:// のため {key_name} が平文で送信されます。"
        "https:// の利用を推奨します(社内ネットワークでも盗聴リスクあり)"
    )


def insecure_embed_url_warning(embed_url: str, api_key: str) -> str | None:
    """EMBED_API_KEY を http:// 経由でローカル以外へ送る設定なら警告文を返す。問題なければ None。"""
    return _insecure_http_warning(embed_url, api_key, "EMBED_URL", "EMBED_API_KEY")


def insecure_qdrant_url_warning(qdrant_url: str, api_key: str) -> str | None:
    """QDRANT_API_KEY を http:// 経由でローカル以外へ送る設定なら警告文を返す。問題なければ None。"""
    return _insecure_http_warning(qdrant_url, api_key, "QDRANT_URL", "QDRANT_API_KEY")
