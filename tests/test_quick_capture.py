"""VB-157 capture authorization and production scoped owner integration."""

import json
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.ui_session import CAPTURE_GRANT_SECONDS, UI_SESSION_COOKIE_NAME, create_ui_session_token
from app.main import create_app
from app.services.knowledge_spaces import Capability
from app.services.space_operations import SpaceOperations
from app.services.vault import AtomicCaptureError, VaultService
from app.ui import quick_capture as capture_route
from tests.test_named_dashboard import KEY, MARKER, session_client
from tests.test_public_space_composition import policy
from tests.test_public_space_composition import settings as named_settings

HEADERS = {**MARKER, "Origin": "https://testserver", "Sec-Fetch-Site": "same-origin"}
PATH = "/ui/capture"


@pytest.fixture
def settings(tmp_path):
    return named_settings.__wrapped__(tmp_path).model_copy(update={"dashboard_quick_capture_enabled": True})


def unlock(client, key=KEY, **options):
    return client.post("/ui/session", headers=HEADERS, json={"api_key": key, **options})


def capture(**changes):
    return {"space_id": "research", "title": "Portable title", "capture_id": str(uuid4()),
            "content": "Authored body", **changes}


def test_default_off_and_legacy(settings):
    assert not Settings().dashboard_quick_capture_enabled
    assert Settings.from_env({"DASHBOARD_QUICK_CAPTURE_ENABLED": "true"}).dashboard_quick_capture_enabled
    disabled = settings.model_copy(update={"dashboard_quick_capture_enabled": False})
    with session_client(disabled) as client:
        assert 'data-quick-capture="off"' in client.get("/ui/").text
        assert unlock(client, quick_capture=True).status_code == 403
        assert client.post(PATH, headers=HEADERS, json=capture()).status_code == 404
    legacy = Settings(**settings.model_dump())
    with TestClient(create_app(settings=legacy), base_url="https://testserver") as client:
        client.cookies.set(UI_SESSION_COOKIE_NAME, create_ui_session_token(settings, capture=True))
        assert client.post(PATH, headers=HEADERS, json=capture()).status_code == 404
        assert client.get("/ui/session", headers=MARKER).status_code == 401
    with TestClient(create_app(settings=settings)) as client:
        assert client.post(PATH, headers=MARKER, json=capture()).status_code == 404


def test_grant_expiry_preserves_reads_and_rotation_revokes_both(settings, monkeypatch):
    now = int(time.time())
    settings = settings.model_copy(update={"previous_api_key": SecretStr("previous-key")})
    with session_client(settings) as client:
        assert 'data-quick-capture="on"' in client.get("/ui/").text
        assert unlock(client, "previous-key").status_code == 200
        assert unlock(client, "previous-key", quick_capture=True).status_code == 401
        assert client.post(PATH, headers=HEADERS, json=capture()).json() == {"detail": "capture_grant_required"}
        assert client.post("/ui/session", headers=MARKER,
                           json={"api_key": KEY, "quick_capture": True}).status_code == 403
        duplicate = json.dumps({"api_key": KEY})[:-1] + ',"quick_capture":false,"quick_capture":true}'
        assert client.post("/ui/session", headers={**HEADERS, "Content-Type": "application/json"},
                           content=duplicate).status_code == 422
        response = unlock(client, quick_capture=True)
        cookie = response.headers["set-cookie"]
        assert response.json() == {"authenticated": True}
        assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=strict", "Path=/", "Max-Age=604800"))
        assert "Domain=" not in cookie and KEY not in cookie
        token = create_ui_session_token(settings, now=now, capture=True)
        client.cookies.clear()
        client.cookies.set(UI_SESSION_COOKIE_NAME, token)
        monkeypatch.setattr("app.core.ui_session.time.time", lambda: now + CAPTURE_GRANT_SECONDS - 1)
        assert client.post(PATH, headers=HEADERS, json=capture()).status_code == 200
        monkeypatch.setattr("app.core.ui_session.time.time", lambda: now + CAPTURE_GRANT_SECONDS)
        response = client.post(PATH, headers=HEADERS, json=capture())
        assert response.json() == {"detail": "capture_grant_required"}
        assert response.status_code == 403 and "set-cookie" not in response.headers
        assert client.get("/api/v1/notes/list", headers=MARKER).status_code == 200
        restored = client.get("/ui/session", headers=MARKER)
        assert restored.json() == {"authenticated": True} and "set-cookie" not in restored.headers
        client.app.state.settings = settings.model_copy(update={"api_key": SecretStr("rotated-key")})
        assert client.post(PATH, headers=HEADERS, json=capture()).status_code == 401
        assert client.get("/ui/session", headers=MARKER).status_code == 401


def test_capture_grant_expires_during_body_parsing(settings, monkeypatch):
    issued = int(time.time())
    expires = issued + CAPTURE_GRANT_SECONDS
    now = expires - 1
    parse = capture_route.strict_json

    def parse_at_expiry(raw):
        nonlocal now
        data = parse(raw)
        now = expires
        return data

    dispatched = []
    scoped_capture = SpaceOperations.scoped_capture

    def record_dispatch(self, scope, data):
        dispatched.append(scope)
        return scoped_capture(self, scope, data)

    monkeypatch.setattr("app.core.ui_session.time.time", lambda: now)
    monkeypatch.setattr(capture_route, "strict_json", parse_at_expiry)
    monkeypatch.setattr(SpaceOperations, "scoped_capture", record_dispatch)
    with session_client(settings) as client:
        token = create_ui_session_token(settings, now=issued, capture=True)
        client.cookies.set(UI_SESSION_COOKIE_NAME, token)
        response = client.post(PATH, headers=HEADERS, json=capture())
        assert now == expires
        assert not dispatched
        assert response.status_code == 403
        assert response.json() == {"detail": "capture_grant_required"}
        assert response.headers["cache-control"] == "no-store" and "set-cookie" not in response.headers
        assert client.get("/ui/session", headers=MARKER).status_code == 200


def test_capture_guard_zero_owner_work_and_no_bearer_fallback(settings, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("rejected request reached capture owner")

    monkeypatch.setattr(SpaceOperations, "scoped_capture", forbidden)
    with session_client(settings) as client:
        assert unlock(client, quick_capture=True).status_code == 200
        for headers in (
            {}, MARKER, {**HEADERS, "Origin": "null"}, {**HEADERS, "Origin": "https://testserver:444"},
            {**HEADERS, "Sec-Fetch-Site": "same-site"}, [*HEADERS.items(), ("Origin", HEADERS["Origin"])],
            [*HEADERS.items(), *MARKER.items()],
        ):
            response = client.post(PATH, headers=headers, content="private invalid body")
            assert response.status_code == 403 and response.json() == {"detail": "invalid_ui_request"}
            assert response.headers["cache-control"] == "no-store" and "set-cookie" not in response.headers
        bearer = {**HEADERS, "Authorization": "Bearer " + KEY}
        assert client.post(PATH, headers=bearer, json=capture()).status_code == 401
        assert client.post(PATH, headers=HEADERS, data={"capture": "form"}).status_code == 415
        assert client.get(PATH).status_code == client.options(PATH).status_code == 405
        assert client.post(PATH + "/", follow_redirects=False).status_code == 404
        for endpoint in ("/api/v1/notes", "/notes", "/api/v1/notes/append", "/notes/append",
                         "/api/v1/knowledge/hygiene/scan"):
            assert client.post(endpoint, headers=HEADERS, json={}).status_code == 401
        client.cookies.clear()
        assert client.post(PATH, headers=bearer, json=capture()).status_code == 401


@pytest.mark.parametrize("changes,code", [({"write": "deny"}, "scope_not_allowed"),
    ({"read": "deny", "write": "deny"}, "scope_not_allowed"),
    ({"capabilities": [Capability.READ_NOTE]}, "capability_unavailable")])
def test_capture_scope_policy_precedes_owner(settings, monkeypatch, changes, code):
    def forbidden(*args):
        pytest.fail("unauthorized space reached its owners")

    monkeypatch.setattr(SpaceOperations, "_owners", forbidden)
    with session_client(policy(settings, **changes)) as client:
        assert unlock(client, quick_capture=True).status_code == 200
        response = client.post(PATH, headers=HEADERS, json=capture())
        assert response.json() == {"detail": code}
        missing = client.post(PATH, headers=HEADERS, json=capture(space_id="missing"))
        assert missing.json() == {"detail": "scope_not_allowed"}


def test_capture_writes_one_portable_note_and_never_replaces(settings, tmp_path):
    with session_client(settings) as client:
        assert unlock(client, quick_capture=True).status_code == 200
        cases = (
            ({}, "Authored body"),
            ({"content": "", "source": "https://example.test/one"}, "https://example.test/one"),
            ({"source": "https://example.test/two", "tags": ["one", "two"]}, "Authored body"),
        )
        for fields, body in cases:
            data = capture(**fields)
            response = client.post(PATH, headers=HEADERS, json=data)
            path = f'Inbox/Captures/{data["capture_id"]}.md'
            assert response.status_code == 200
            assert response.json() == {"space_id": "research", "capture_id": data["capture_id"],
                                       "path": path, "index_state": "index_unavailable"}
            assert response.headers["cache-control"] == "no-store" and "set-cookie" not in response.headers
            target = tmp_path / "research" / path
            note = target.read_text(encoding="utf-8")
            assert note.endswith("\n" + body)
            assert all(key in note for key in
                       ("Portable title", "capture_space_id", "capture_provenance_version", "captured_at"))
            if "source" in fields:
                assert fields["source"] in note.split("---")[1]
            data["title"] = "Different bytes"
            assert client.post(PATH, headers=HEADERS, json=data).json() == {"detail": "conflict"}
            assert target.read_text(encoding="utf-8") == note
        assert len(list((tmp_path / "research" / "Inbox" / "Captures").glob("*.md"))) == 3
        assert not (tmp_path / "default" / "Inbox").exists()


def test_invalid_and_unknown_saves_are_distinct(settings, monkeypatch):
    calls = []

    def uncertain(self, **request):
        calls.append(request)
        raise AtomicCaptureError("commit_unknown")

    monkeypatch.setattr(VaultService, "create_capture_if_absent", uncertain)
    with session_client(settings) as client:
        assert unlock(client, quick_capture=True).status_code == 200
        for changes in ({"title": " "}, {"content": " "}, {"source": "javascript:example"}, {"state": "draft"},
                        {"space_id": ["default", "research"]}, {"capture_id": "../other"}):
            assert client.post(PATH, headers=HEADERS, json=capture(**changes)).status_code == 422
        json_headers = {**HEADERS, "Content-Type": "application/json"}
        duplicate = json.dumps(capture())[:-1] + ',"space_id":"default"}'
        assert client.post(PATH, headers=json_headers, content=duplicate).status_code == 422
        assert client.post(PATH, headers=json_headers, content=b"x" * (512 * 1024 + 1)).status_code == 413
        assert not calls
        result = client.post(PATH, headers=HEADERS, json=capture())
        assert result.status_code == 503 and result.json() == {"detail": "commit_unknown"}
        assert len(calls) == 1
