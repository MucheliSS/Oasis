"""Tests for Pechu AI browser WebSocket origin checks."""

from app.websocket_security import origin_is_allowed


def test_allows_exact_configured_https_origin():
    assert origin_is_allowed(
        "https://pechu.vercel.app",
        ["https://pechu.vercel.app"],
    )


def test_rejects_subdomain_and_path_confusion():
    allowed = ["https://pechu.vercel.app"]
    assert not origin_is_allowed("https://evil.pechu.vercel.app", allowed)
    assert not origin_is_allowed("https://pechu.vercel.app.evil.example", allowed)
    assert not origin_is_allowed("https://pechu.vercel.app/path", allowed)


def test_rejects_missing_and_insecure_origin_in_production():
    allowed = ["https://pechu.vercel.app"]
    assert not origin_is_allowed(None, allowed)
    assert not origin_is_allowed("http://pechu.vercel.app", allowed)


def test_allows_local_vite_origin_only_in_debug():
    assert origin_is_allowed("http://localhost:5173", [], debug=True)
    assert not origin_is_allowed("http://localhost:5173", [], debug=False)
