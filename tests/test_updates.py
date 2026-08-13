import httpx
import pytest

from app.services import update_service as us
from app.services.update_service import UpdateService, is_update


def test_is_update_tag_differs():
    # A Latest release whose tag differs from the running version -> update.
    assert is_update("v1.0.1", "1.0.0") is True
    assert is_update("v2.0.0", "1.0.0") is True
    # 'v' prefix is ignored; same version -> no update.
    assert is_update("v1.0.0", "1.0.0") is False
    assert is_update("1.0.0", "1.0.0") is False
    # Even a rollback/re-tag counts as "different Latest" -> offer it.
    assert is_update("v0.9.0", "1.0.0") is True
    # No release tag at all -> nothing to offer.
    assert is_update("", "1.0.0") is False


def _mock_transport(payload, status=200):
    def handler(request):
        return httpx.Response(status, json=payload)

    return httpx.MockTransport(handler)


def test_check_detects_newer(monkeypatch, tmp_config):
    payload = {
        "tag_name": "v9.9.9",
        "html_url": "https://example.com/releases/v9.9.9",
        "body": "Shiny new release",
        "assets": [
            {"name": "ChatGPT-Computer-Use-macOS-Universal.zip",
             "browser_download_url": "https://example.com/mac.zip"},
            {"name": "ChatGPT-Computer-Use-Windows-x64.zip",
             "browser_download_url": "https://example.com/win64.zip"},
        ],
    }
    transport = _mock_transport(payload)
    orig_get = httpx.get

    def fake_get(url, **kwargs):
        kwargs.pop("follow_redirects", None)
        with httpx.Client(transport=transport) as c:
            return c.get(url, **kwargs)

    monkeypatch.setattr(httpx, "get", fake_get)
    monkeypatch.setattr(us, "_platform_asset_hint", lambda: "macos")
    svc = UpdateService(tmp_config, repo="owner/repo")
    info = svc.check()
    assert info.available is True
    assert info.latest_version == "v9.9.9"
    assert info.notes == "Shiny new release"
    assert info.asset_url == "https://example.com/mac.zip"


def test_check_up_to_date(monkeypatch, tmp_config):
    from app.version import APP_VERSION

    payload = {"tag_name": f"v{APP_VERSION}", "assets": []}
    transport = _mock_transport(payload)

    def fake_get(url, **kwargs):
        kwargs.pop("follow_redirects", None)
        with httpx.Client(transport=transport) as c:
            return c.get(url, **kwargs)

    monkeypatch.setattr(httpx, "get", fake_get)
    svc = UpdateService(tmp_config, repo="owner/repo")
    info = svc.check()
    assert info.available is False


def test_check_no_releases(monkeypatch, tmp_config):
    transport = _mock_transport({}, status=404)

    def fake_get(url, **kwargs):
        kwargs.pop("follow_redirects", None)
        with httpx.Client(transport=transport) as c:
            return c.get(url, **kwargs)

    monkeypatch.setattr(httpx, "get", fake_get)
    svc = UpdateService(tmp_config, repo="owner/repo")
    info = svc.check()
    assert info.available is False
    assert info.error
