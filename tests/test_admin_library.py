"""Private browser operations use the existing administrator boundary."""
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


def test_named_read_only_and_scope(tmp_path, backend):  # noqa: F811
    named = policy(named_settings.__wrapped__(tmp_path), write="deny")
    for folder in ("state", "guard"):
        (tmp_path / folder).mkdir()
    named = named.model_copy(update={
        "account_https_origin": ORIGIN, "app_state_path": tmp_path / "state",
        "app_state_guard_path": tmp_path / "guard", "dashboard_quick_capture_enabled": True,
    })
    store = AccountStore(named)
    claim(store, store.issue_proof("upgrade"))
    with client_for(named) as client:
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
        assert post(client, "capture", data, csrf).status_code == 404
        now[0] += SESSION_LIFETIMES[False][0]
        assert post(client, "capture", data, csrf).status_code == 401
        assert post(client, "list", {"spaces": ["default"]}, csrf).status_code == 401
        assert not (settings.vault_path / "Inbox").exists()

