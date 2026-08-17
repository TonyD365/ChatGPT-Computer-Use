import pytest
from fastapi.testclient import TestClient

from app.server.server import create_app


@pytest.fixture
def client(ctx):
    ctx.config.set("security.require_token", True)
    ctx.config.save()
    token = ctx.tokens.ensure_token()
    app = create_app(ctx)
    c = TestClient(app)
    c._token = token
    return c


def auth(client):
    return {"Authorization": f"Bearer {client._token}"}


def test_status_requires_auth(client):
    r = client.get("/api/status")
    assert r.status_code == 401


def test_invalid_token(client):
    r = client.get("/api/status", headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401


def test_status_ok(client):
    r = client.get("/api/status", headers=auth(client))
    assert r.status_code == 200
    assert r.json()["success"] is True


def test_system_info(client):
    r = client.get("/api/system/info", headers=auth(client))
    assert r.status_code == 200
    body = r.json()
    assert body["app_version"] == "1.0.0"
    assert "architecture" in body


def test_file_write_read_cycle(client, allowed_dir):
    path = str(allowed_dir / "api.txt")
    w = client.post(
        "/api/files/write",
        headers=auth(client),
        json={"path": path, "content": "hi", "mode": "create"},
    )
    assert w.status_code == 200
    r = client.get("/api/files/read", headers=auth(client), params={"path": path})
    assert r.json()["content"] == "hi"


def test_path_not_allowed_error_shape(client):
    r = client.get(
        "/api/files/read", headers=auth(client), params={"path": "/etc/passwd"}
    )
    assert r.status_code == 403
    body = r.json()
    assert body["success"] is False
    assert body["error"]["code"] == "PATH_NOT_ALLOWED"


def test_processes_listed(client):
    r = client.get("/api/processes", headers=auth(client))
    assert r.status_code == 200
    assert r.json()["success"] is True
    assert isinstance(r.json()["processes"], list)


def test_process_control_denied(client):
    r = client.post(
        "/api/processes/stop", headers=auth(client), json={"pid": 999999}
    )
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "OPERATION_NOT_ALLOWED"


def test_remote_paused_blocks_non_local(client, ctx):
    ctx.remote_paused = True
    # TestClient reports 'testclient' as host which is not local -> blocked.
    r = client.get("/api/status", headers=auth(client))
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "REMOTE_PAUSED"


def test_no_exec_endpoint(client):
    r = client.post("/api/exec", headers=auth(client), json={"cmd": "ls"})
    assert r.status_code == 404


def test_openapi_advertises_server_and_bearer(client, ctx):
    # Simulate a live tunnel so the public URL is advertised to ChatGPT Actions.
    ctx.tunnel._public_url = "https://demo.trycloudflare.com"
    schema = client.get("/api/openapi.json").json()
    assert schema["servers"][0]["url"] == "https://demo.trycloudflare.com"
    assert "bearerAuth" in schema["components"]["securitySchemes"]
