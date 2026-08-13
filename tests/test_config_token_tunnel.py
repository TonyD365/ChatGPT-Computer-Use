import re

from app.security.token import FileTokenStore, TokenManager, generate_token
from app.services.tunnel_service import _URL_RE


def test_config_deep_merge_and_save(tmp_config):
    tmp_config.set("server.port", 9000)
    tmp_config.save()
    tmp_config.load()
    assert tmp_config.get("server.port") == 9000
    # unspecified defaults preserved
    assert tmp_config.get("security.allow_file_delete") is False


def test_first_run_detection(tmp_config):
    assert tmp_config.is_first_run() is True
    tmp_config.save()
    assert tmp_config.is_first_run() is False


def test_token_generation_unique():
    assert generate_token() != generate_token()
    assert len(generate_token()) > 20


def test_token_store_roundtrip(tmp_path):
    store = FileTokenStore(path=tmp_path / ".token")
    tm = TokenManager(store=store)
    assert tm.has_token() is False
    token = tm.ensure_token()
    assert tm.get_token() == token
    assert tm.verify(token) is True
    assert tm.verify("nope") is False
    new = tm.regenerate()
    assert new != token
    tm.clear()
    assert tm.has_token() is False


def test_public_url_detection():
    line = "2026-08-13 |  https://random-words-123.trycloudflare.com  | tunnel ready"
    match = _URL_RE.search(line)
    assert match
    assert match.group(0) == "https://random-words-123.trycloudflare.com"


def test_url_not_detected_in_plain_text():
    assert _URL_RE.search("no url here") is None
