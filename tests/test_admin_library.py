"""Private browser operations use the existing administrator boundary."""
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import uuid4

import pytest

from app.services.account_state import SESSION_LIFETIMES, AccountStore
from tests.test_local_account import (
    ORIGIN,
    POST,
    ROOT,
    claim,
    client_for,
    login_data,
    post,
    settings,  # noqa: F401
    status,
)
from tests.test_public_space_composition import (
    backend,  # noqa: F401
    policy,
)
from tests.test_public_space_composition import settings as named_settings


@pytest.fixture
def library(settings):  # noqa: F811
    settings = settings.model_copy(update={"dashboard_quick_capture_enabled": True})
    store = AccountStore(settings)
    claim(store, store.issue_proof("fresh"))
    with client_for(settings) as client:
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        yield client, status(client)["csrf"]


def test_browser_authority(library, settings):  # noqa: F811
    client, csrf = library
    assert client.get("/ui/").headers["cache-control"] == "no-store"
    assert client.get("/notes/list").status_code == 401
    assert client.post("/mcp").status_code == 401
    assert post(client, "spaces", {}, csrf).json()["spaces"][0]["space_id"] == "default"
    for extra in ({"Origin": "https://other.invalid"}, {"Authorization": "Bearer example"},
                  {"Sec-Fetch-Site": "cross-site"}, {"Host": "other.invalid"}):
        response = client.post(ROOT + "spaces", json={}, headers={
            **POST, "X-VaultBridge-Account-CSRF": csrf, **extra})
        assert response.status_code == 403
        assert response.headers["cache-control"] == "no-store"
    scope = {"spaces": ["default"]}
    assert post(client, "list", scope).status_code == 401
    assert post(client, "list", {"spaces": ["other"]}, csrf).status_code == 403
    assert post(client, "read", {"space": "default", "path": "../Example.md"}, csrf).status_code >= 400
    for action, data in [
        ("list", scope), ("literal", {**scope, "query": "Example"}),
        ("query", {**scope, "literal_text": "Example"}), ("index", scope),
        *((action, {"space": "default", "path": "Example.md"}) for action in ("links", "backlinks", "read")),
        ("hygiene", {"space": "default", "groups": ["relationships"]}),
    ]:
        response = post(client, action, data, csrf)
        assert response.status_code == 200, (action, response.json().get("detail"))
        assert response.headers["cache-control"] == "no-store"
    data = {"space_id": "default", "title": "Sample", "capture_id": str(uuid4()), "content": "Sample"}
    assert post(client, "capture", data).status_code == 401
    assert post(client, "capture", {**data, "space_id": "other"}, csrf).status_code == 403
    assert post(client, "capture", {**data, "content": ""}, csrf).status_code == 422
    response = post(client, "capture", data, csrf)
    assert response.status_code == 200, response.json().get("detail")
    assert (settings.vault_path / response.json()["path"]).is_file()
    assert post(client, "logout", {}, csrf).status_code == 200
    assert post(client, "read", {"space": "default", "path": "Example.md"}, csrf).status_code == 401
    assert post(client, "capture", {**data, "capture_id": str(uuid4())}, csrf).status_code == 401


def named_client(tmp_path, **research):
    named = policy(named_settings.__wrapped__(tmp_path), **research)
    for folder in ("state", "guard"):
        (tmp_path / folder).mkdir()
    named = named.model_copy(update={
        "account_https_origin": ORIGIN, "app_state_path": tmp_path / "state",
        "app_state_guard_path": tmp_path / "guard", "dashboard_quick_capture_enabled": True,
    })
    store = AccountStore(named)
    claim(store, store.issue_proof("upgrade"))
    return client_for(named)


@pytest.mark.parametrize("research, access", [
    ({"write": "deny"}, {"research": "read_only"}),
    ({"capabilities": ["read_note", "list_notes"]}, {"research": "unsupported"}),
    ({"read": "deny", "write": "deny"}, {}),
])
def test_capture_discovery_only_for_readable_spaces(tmp_path, backend, research, access):  # noqa: F811
    with named_client(tmp_path, **research) as client:
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        discovery = post(client, "spaces", {}, status(client)["csrf"]).json()
        assert discovery["capture"] is True
        assert discovery["capture_access"] == {"default": "allowed", **access}
        assert {space["space_id"] for space in discovery["spaces"]} == {"default", *access}


def test_named_read_only_and_scope(tmp_path, backend):  # noqa: F811
    with named_client(tmp_path, write="deny") as client:
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        csrf = status(client)["csrf"]
        for space in ("research", "default"):
            result = post(client, "read", {"space": space, "path": "same.md"}, csrf)
            assert space in result.json()["result"]["content"]
        data = {"space_id": "research", "title": "Sample", "capture_id": str(uuid4()), "content": "Sample"}
        response = post(client, "capture", data, csrf)
        assert response.status_code == 403
        assert not (tmp_path / "research/Inbox").exists()
        assert post(client, "capture", {**data, "space_id": "default"}, csrf).status_code == 200
        assert post(client, "query", {"literal_text": "Sample"}, csrf).status_code == 422
        semantic = {"spaces": ["research"], "text": "test", "min_score": 2}
        assert post(client, "related", semantic, csrf).status_code == 422


def test_expired_admin_and_disabled_capture(settings, monkeypatch):  # noqa: F811
    now = [1000]
    store = AccountStore(settings, clock=lambda: now[0])
    claim(store, store.issue_proof("fresh"))
    monkeypatch.setattr("app.ui.account.AccountStore", lambda _: store)
    with client_for(settings) as client:
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        csrf = status(client)["csrf"]
        data = {"space_id": "default", "title": "Sample", "capture_id": str(uuid4()), "content": "Sample"}
        assert post(client, "spaces", {}, csrf).json()["capture_access"] == {}
        assert post(client, "capture", data, csrf).status_code == 404
        now[0] += SESSION_LIFETIMES[False][0]
        assert post(client, "capture", data, csrf).status_code == 401
        assert post(client, "list", {"spaces": ["default"]}, csrf).status_code == 401
        assert not (settings.vault_path / "Inbox").exists()



def test_shell_asset_boundary_and_retired_credentials(settings, backend):  # noqa: F811
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.ui.account import _ASSETS

    store = AccountStore(settings)
    claim(store, store.issue_proof("upgrade"))
    with TestClient(create_app(settings=settings), base_url=ORIGIN, root_path="/prefix") as client:
        client.cookies.set("vaultbridge_ui_session", "v2-capture.obsolete")
        assert client.get("/prefix/ui").url.path == "/prefix/ui/"
        for path in ["/ui/", *_ASSETS]:
            for method in ("GET", "HEAD"):
                response = client.request(method, "/prefix" + path)
                assert response.status_code == 200 and "set-cookie" not in response.headers
                assert response.headers["cache-control"] == "no-store"
                assert response.headers["x-content-type-options"] == "nosniff"
                assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
                assert b"fixture-machine" not in response.content
                assert b"vaultbridge_ui_session" not in response.content
        for path in ("session", "capture", "assets/app.js", "assets/named-app.js", "account/app.css", "unknown"):
            for method in ("POST", "GET", "DELETE"):
                response = client.request(method, "/prefix/ui/" + path, json={"api_key": "fixture-machine-current"})
                assert response.status_code == 404 and "set-cookie" not in response.headers
        assert client.get("/prefix/notes/list", headers={"X-VaultBridge-UI-Request": "1"}).status_code == 401
        assert "set-cookie" not in client.get("/prefix/health/live").headers
        assert client.post("/prefix" + ROOT + "spaces", headers=POST, json={}).status_code == 401


def test_capture_retry_and_malformed_payload_preserve_bytes(library, settings):  # noqa: F811
    client, csrf = library
    data = {"space_id": "default", "title": "Sample", "capture_id": str(uuid4()), "source": "https://example.test/"}
    with patch("app.ui.quick_capture.datetime") as clock:
        clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
        response = post(client, "capture", data, csrf)
        assert response.status_code == 200
        note = settings.vault_path / response.json()["path"]
        original = note.read_bytes()
        assert b"https://example.test/" in original and b"2026-01-01T00:00:00Z" in original
        replay = post(client, "capture", data, csrf)
        assert replay.status_code == 200 and replay.json()["path"] == response.json()["path"]
        assert note.read_bytes() == original
        assert post(client, "capture", {**data, "title": "Different"}, csrf).status_code == 409
        assert note.read_bytes() == original
        clock.now.return_value = datetime(2026, 1, 1, 0, 0, 1, tzinfo=UTC)
        assert post(client, "capture", data, csrf).status_code == 409
        assert note.read_bytes() == original
    for extra in ({"source": "file:///private"}, {"path": "../other.md"}, {"title": ""}):
        assert post(client, "capture", data | extra, csrf).status_code == 422
    assert note.read_bytes() == original
    assert list(note.parent.glob("*.md")) == [note]
