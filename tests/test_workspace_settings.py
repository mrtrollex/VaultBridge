import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app
from app.services import workspace_settings
from app.services.account_state import AccountError, AccountStore, _digest
from tests.storage_confirmation import confirmed_storage
from tests.test_local_account import MARKER, ORIGIN, PASSWORD, ROOT, claim, post, sign_in, status
from tests.test_public_space_composition import backend  # noqa: F401

BEARER = {"Authorization": "Bearer external-current"}


@pytest.fixture
def installation(tmp_path):
    for name in ("vault", "index", "state", "guard", "other", "other-index"):
        (tmp_path / name).mkdir()
    (tmp_path / "vault" / "Note.md").write_bytes(b"# Original\n")
    (tmp_path / "other" / "Other.md").write_bytes(b"# Other\n")
    return Settings(
        vault_path=tmp_path / "vault", semantic_data_path=tmp_path / "index",
        app_state_path=tmp_path / "state", app_state_guard_path=tmp_path / "guard",
        account_https_origin=ORIGIN, semantic_model="e6-test", rate_limit_enabled=False,
        storage_identity_file=confirmed_storage(
            tmp_path / "operator.json", *(tmp_path / name for name in ("vault", "index", "other", "other-index")),
        ),
    )


def provision_account(settings, mode):
    store = AccountStore(settings)
    claim(store, store.issue_proof(mode))
    return store, sign_in(store)


def browser(settings, token):
    client = TestClient(create_app(settings=settings), base_url=ORIGIN)
    client.cookies.set("__Host-vaultbridge-admin", token)
    return client


def view(client, baseline="v1.6.0"):
    csrf = status(client)["csrf"]
    response = client.get(
        ROOT + "configuration", params={"baseline": baseline},
        headers={**MARKER, "X-VaultBridge-Account-CSRF": csrf},
    )
    assert response.status_code == 200, response.json()
    return response.json()


def change(client, action, changes=None, *, status_code=200):
    state = view(client)
    response = post(client, action, {"serial": state["serial"], **(changes or {})}, status(client)["csrf"])
    assert response.status_code == status_code, response.json()
    return response.json()


def import_config(client, baseline="v1.6.0"):
    preview = view(client, baseline)
    return change(client, "import", {
        "mounts": preview["preview"]["mounts"], "preview_token": preview["preview_token"], "baseline": baseline,
    })


def settings_edit(settings, **updates):
    return {**{field: settings[field] for field in ("spaces", "features", "hosts", "origins", "mounts")}, **updates}


def test_live_preferences_only_touch_display_and_capture(installation, monkeypatch, backend):  # noqa: F811
    _, token = provision_account(installation, "fresh")
    preferences = {"labels": {"default": "Fieldwork"}, "capture": False}
    with browser(installation, token) as client:
        import_config(client)
        change(client, "preferences", preferences, status_code=409)
        change(client, "activate")
    with browser(installation, token) as client:
        before = view(client)
        csrf = status(client)["csrf"]
        runtime = client.app.state.space_runtime
        data = {**preferences, "serial": before["serial"]}
        assert post(client, "preferences", data).status_code == 401
        headers = {**MARKER, "Origin": "https://other.example.test", "X-VaultBridge-Account-CSRF": csrf}
        assert client.post(ROOT + "preferences", headers=headers, json=data).status_code == 403
        manager = workspace_settings.WorkspaceSettings(installation)
        with pytest.raises(AccountError, match="configuration_changed"):
            manager.execute("preferences", data, _digest(token), generation=before["active"]["number"] - 1)
        with monkeypatch.context() as patch:
            patch.setattr(client.app.state, "space_runtime", None)
            patch.setattr(client.app.state, "space_operations", None)
            change(client, "preferences", preferences, status_code=503)
        for invalid in (
            {"capture": 1}, {"labels": {}}, {"labels": {"other": "Fieldwork"}},
            {"labels": {"default": "x" * 129}}, {"labels": {"default": 1}}, {"write": "allow"},
            {"labels": {"default": "\u010d" * 65}}, {"labels": {"default": "bad\nname"}},
        ):
            change(client, "preferences", {**preferences, **invalid}, status_code=422)
        assert view(client) == before
        expected = json.loads(json.dumps(before))
        expected["serial"] += 1
        expected["active"]["spaces"][0]["label"] = "Fieldwork"
        expected["active"]["features"]["dashboard_quick_capture_enabled"] = False
        assert change(client, "preferences", preferences) == expected
        assert client.app.state.space_runtime is runtime
        assert client.get("/health/ready").status_code == 200
        assert post(client, "preferences", {**preferences, "serial": before["serial"]}, csrf).status_code == 409
        discovery = post(client, "spaces", {}, csrf).json()
        assert discovery["spaces"][0]["label"] == "Fieldwork"
        assert not discovery["capture"] and not discovery["capture_access"]
        note = {"space_id": "default", "title": "Trial", "content": "Trial", "capture_id": str(uuid4())}
        assert post(client, "capture", note, csrf).status_code == 404
        assert not list((installation.vault_path / "Inbox").rglob("*.md"))
        change(client, "preferences", {"labels": {"default": None}, "capture": True})
        assert "label" not in post(client, "spaces", {}, csrf).json()["spaces"][0]
        assert post(client, "capture", note, csrf).status_code == 200
        assert client.app.state.space_runtime is runtime
        features = {**before["active"]["features"], "automatic_indexing": False}
        change(client, "save", settings_edit(before["active"], features=features))
        for queued in (False, True):
            pending = change(client, "activate") if queued else view(client)
            change(client, "preferences", preferences, status_code=409)
            assert view(client) == pending


def test_live_preferences_preserve_recovery_and_read_only_access(installation, backend):  # noqa: F811
    store, token = provision_account(installation, "fresh")
    with browser(installation, token) as client:
        import_config(client)
        key = change(client, "provision", {"current": PASSWORD})["machine_key"]
        change(client, "activate")
    with browser(installation, token) as client:
        active = view(client)["active"]
        read_only = {**active["spaces"][0], "write": "deny"}
        features = {**active["features"], "dashboard_quick_capture_enabled": False}
        change(client, "save", settings_edit(active, spaces=[read_only], features=features))
        change(client, "activate")
    with browser(installation, token) as client:
        with store._transaction() as (db, _):
            expected = workspace_settings._state(db)
        assert expected.previous is not None and expected.active.verifier
        change(client, "preferences", {"labels": {"default": "Archive"}, "capture": True})
        expected.serial += 1
        expected.active.features["dashboard_quick_capture_enabled"] = True
        expected.active.spaces[0]["label"] = "Archive"
        with store._transaction() as (db, _):
            assert workspace_settings._state(db) == expected
        csrf = status(client)["csrf"]
        assert post(client, "spaces", {}, csrf).json()["capture_access"] == {"default": "read_only"}
        note = {"space_id": "default", "title": "Trial", "content": "Trial", "capture_id": str(uuid4())}
        assert post(client, "capture", note, csrf).status_code == 403
        assert not list((installation.vault_path / "Inbox").rglob("*.md"))
    with browser(installation, token) as client:
        assert client.get("/notes/list", headers={"Authorization": f"Bearer {key}"}).status_code == 200
        assert change(client, "recover_configuration")["saved"]["spaces"] == active["spaces"]


def test_migration_queues_separate_revision_and_rejects_replaced_storage(installation, tmp_path, backend):  # noqa: F811
    installation = installation.model_copy(update={"api_key": SecretStr("external-current")})
    _store, token = provision_account(installation, "upgrade")
    with browser(installation, token) as client:
        preview = view(client)["preview"]
        assert preview["features"]["mcp_write_enabled"] is False
        assert preview["features"]["semantic_watch_enabled"] is False
        original = installation.vault_path / "Note.md"
        imported = import_config(client)
        assert imported["active"] is None
        assert original.read_bytes() == b"# Original\n"
        assert change(client, "import", {
            "mounts": preview["mounts"], "preview_token": "old", "baseline": "v1.6.0",
        }, status_code=409)["detail"] == "already_imported"
        change(client, "activate")
    with browser(installation, token) as client:
        assert view(client)["active"]["spaces"] == imported["saved"]["spaces"]
        assert client.get("/notes/list", headers=BEARER).status_code == 200
        state = view(client)
        item = {**state["active"]["spaces"][0], "label": "Personal"}
        change(client, "save", settings_edit(state["active"], spaces=[item]))
        change(client, "activate")

    original_root = tmp_path / "original"
    installation.vault_path.rename(original_root)
    installation.vault_path.mkdir()
    with browser(installation, token) as client:
        snapshot = view(client)
        assert snapshot["error"] in {"invalid_storage_binding", "storage_identity_changed"}
        assert snapshot["active"]["number"] == imported["saved"]["number"]
        assert snapshot["validation"]["default"] == "unavailable"
        change(client, "preferences", {"labels": {"default": "Other"}, "capture": True}, status_code=409)
        assert view(client) == snapshot
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 503
    installation.vault_path.rmdir()
    original_root.rename(installation.vault_path)
    assert original.read_bytes() == b"# Original\n"


def test_fresh_provisions_verifier_and_requires_exact_rules(installation, backend):  # noqa: F811
    store, token = provision_account(installation, "fresh")
    with browser(installation, token) as client:
        result = import_config(client)
        assert all(result["saved"]["features"].values())
        secret = change(client, "provision", {"current": PASSWORD})["machine_key"]
        assert secret not in store.database.read_bytes().decode("latin-1")
        assert hashlib.sha256(secret.encode()).hexdigest().encode() in store.database.read_bytes()
        change(client, "activate")
    with browser(installation, token) as client:
        assert client.app.state.mcp_server is None
        assert client.get("/notes/list", headers={"Authorization": f"Bearer {secret}"}).status_code == 200
        assert client.post("/ui/session", json={"api_key": secret}).status_code != 200
        active = view(client)["active"]
        assert change(client, "save", settings_edit(active, hosts=["*"], origins=[ORIGIN]),
                      status_code=422)["detail"] == "exact_mcp_rules_required"
        change(client, "save", settings_edit(active, hosts=["vaultbridge.example.test"], origins=[ORIGIN]))
        change(client, "activate")
    with browser(installation, token) as client:
        assert client.get("/notes/list").status_code == 401
        assert client.app.state.mcp_server is not None
        assert client.post("/mcp").status_code == 401


def rpc(client, method, params=None, *, auth=BEARER):
    response = client.post("/mcp", headers={**auth, "Accept": "application/json, text/event-stream"},
                           json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert response.status_code == 200, response.text
    return response.json()


def inventory(client):
    return {tool["name"] for tool in rpc(client, "tools/list")["result"]["tools"]}


def test_ceiling_applies_to_discovery_dispatch_and_new_workspace(installation, tmp_path, backend):  # noqa: F811
    installation = installation.model_copy(update={
        "api_key": SecretStr("external-current"), "previous_api_key": SecretStr("external-previous"),
        "mcp_http_enabled": True,
        "mcp_write_enabled": True, "mcp_http_allowed_hosts": ("vaultbridge.example.test",),
        "mcp_http_allowed_origins": (ORIGIN,),
    })
    _store, token = provision_account(installation, "upgrade")
    with browser(installation, token) as client:
        import_config(client)
        change(client, "activate")
    with browser(installation, token) as client:
        assert {"create_note", "append_note", "read_note"} <= inventory(client)
        assert not {"update_note_section", "read_notes", "capture_note"} & inventory(client)
        assert rpc(client, "tools/call", {"name": "read_notes"})["result"]["isError"]
        assert client.get("/notes/list", headers={"Authorization": "Bearer external-previous"}).status_code == 200
        active = view(client)["active"]
        other = {**active["spaces"][0], "space_id": "other", "root": str(tmp_path / "other"),
                 "semantic_data_path": str(tmp_path / "other-index")}
        change(client, "save", settings_edit(
            active, spaces=[*active["spaces"], other],
            mounts=sorted([*active["mounts"], other["root"], other["semantic_data_path"]]),
        ))
        change(client, "permissions", {"current": PASSWORD, "decision": "dismiss", "grants": []})
        change(client, "activate")
    with browser(installation, token) as client:
        denied = rpc(client, "tools/call", {"name": "read_note", "arguments": {"space": "other", "path": "Other.md"}})
        assert denied["result"]["isError"]
        denied_rest = client.get("/notes/read", params={"space": "other", "path": "Other.md"}, headers=BEARER)
        assert denied_rest.status_code == 403
        assert "read_notes" not in inventory(client)
        change(client, "permissions", {
            "current": PASSWORD, "decision": "expand",
            "grants": [{"workspace": "other", "transport": "mcp", "operation": "read_note"}],
        })
        change(client, "activate")
    with browser(installation, token) as client:
        allowed = rpc(client, "tools/call", {"name": "read_note", "arguments": {"space": "other", "path": "Other.md"}})
        assert not allowed["result"].get("isError"), allowed
        assert "read_notes" not in inventory(client)
        assert view(client)["decisions"][-1]["grants"] == [
            {"workspace": "other", "transport": "mcp", "operation": "read_note"},
        ]


def test_restored_or_lost_store_does_not_restore_legacy_authority(installation, tmp_path, backend):  # noqa: F811
    installation = installation.model_copy(update={"api_key": SecretStr("external-current")})
    store, token = provision_account(installation, "upgrade")
    backup = tmp_path / "before.sqlite3"
    shutil.copyfile(store.database, backup)
    with browser(installation, token) as client:
        import_config(client)
        change(client, "activate")
    with browser(installation, token) as client:
        assert view(client)["active"] is not None
        shutil.copyfile(backup, store.database)
        assert client.get("/health/live").status_code == 200
        assert client.get("/notes/list", headers=BEARER).status_code == 503
    with pytest.raises(AccountError, match="configuration_continuity_unavailable"):
        store.recover(PASSWORD.encode())
    with browser(installation, token) as client:
        assert client.get("/notes/list", headers=BEARER).status_code == 503


def test_read_only_default_and_explicit_version_one_import(installation, monkeypatch, tmp_path):
    root = installation.vault_path
    if os.name == "nt":
        original = workspace_settings._writable
        monkeypatch.setattr(workspace_settings, "_writable", lambda path: path != root and original(path))
    else:
        root.chmod(0o555)
    _store, token = provision_account(installation, "fresh")
    with browser(installation, token) as client:
        candidate = view(client)["preview"]
        assert candidate["spaces"][0]["write"] == "deny"
        assert candidate["spaces"][0]["indexing"] == "enabled"
        assert "create_note" not in candidate["tools"]
    if os.name != "nt":
        root.chmod(0o755)

    unprovisioned = tmp_path / "unprovisioned"
    space = {"space_id": "default", "label": "Project", "root": str(root), "semantic_data_path": str(unprovisioned),
             "read": "allow", "write": "deny", "indexing": "disabled",
             "dialects": ["markdown_link"], "capabilities": ["read_note", "relationships"]}
    settings = Settings(
        **installation.model_dump(exclude={
            "app_state_path", "app_state_guard_path", "storage_identity_file", "semantic_data_path",
        }),
        app_state_path=tmp_path / "explicit-state", app_state_guard_path=tmp_path / "explicit-guard",
        storage_identity_file=installation.storage_identity_file,
        semantic_data_path=unprovisioned,
        knowledge_spaces_json=json.dumps({"version": 1, "spaces": [space]}),
    )
    settings.app_state_path.mkdir()
    settings.app_state_guard_path.mkdir()
    _store, token = provision_account(settings, "upgrade")
    with browser(settings, token) as client:
        assert import_config(client)["saved"]["spaces"] == [space]


def test_interrupted_import_recovers_sqlite_commit(installation, monkeypatch):
    store, token = provision_account(installation, "upgrade")
    with browser(installation, token) as client:
        preview = view(client)
        original = AccountStore._write_guard

        def interrupted(self, value):
            if isinstance(value[0], list) and value[-1] is not None:
                raise OSError("guard finalization interrupted")
            original(self, value)

        with monkeypatch.context() as patch:
            patch.setattr(AccountStore, "_write_guard", interrupted)
            change(client, "import", {
                "baseline": "v1.6.0", "mounts": preview["preview"]["mounts"], "preview_token": preview["preview_token"],
            }, status_code=503)
        recovered = view(client)
        assert recovered["saved"] is not None
        assert recovered["active"] is None
        with sqlite3.connect(store.database) as db:
            assert db.execute("PRAGMA user_version").fetchone()[0] == 2


def test_detach_retires_default_without_retargeting_and_recovery_keeps_retirement(
    installation, tmp_path, backend,  # noqa: F811
):
    installation = installation.model_copy(update={"api_key": SecretStr("external-current")})
    _store, token = provision_account(installation, "upgrade")
    with browser(installation, token) as client:
        imported = import_config(client)["saved"]
        change(client, "activate")
    with browser(installation, token) as client:
        default, = view(client)["active"]["spaces"]
        replacement = {**default, "space_id": "other", "root": str(tmp_path / "other"),
                       "semantic_data_path": str(tmp_path / "other-index")}
        mounts = sorted([replacement["root"], replacement["semantic_data_path"]])
        data = settings_edit(view(client)["active"], spaces=[{**replacement, "space_id": "default"}], mounts=mounts)
        assert change(client, "save", data, status_code=422)["detail"] == "workspace_binding_changed"
        change(client, "save", settings_edit(imported, spaces=[replacement], mounts=mounts))
        change(client, "activate")
    with browser(installation, token) as client:
        state = view(client)
        assert state["retired"] == ["default"]
        assert client.get("/health/ready").json() == {"ready": False}
        assert client.get("/notes/list", headers=BEARER).status_code == 403
        assert client.get("/health").json()["vault_exists"] is False
        assert change(client, "save", settings_edit(imported), status_code=422)["detail"] == "retired_workspace"
        recovered = change(client, "recover_configuration")
        assert recovered["saved"]["spaces"] == []
        assert "default" not in recovered["saved"]["permissions"]["rest"]
        assert not recovered["queued"]
    assert (installation.vault_path / "Note.md").read_bytes() == b"# Original\n"
    assert (tmp_path / "other" / "Other.md").read_bytes() == b"# Other\n"


def test_vb161c_state_migration_preserves_account_and_managed_env_is_ignored(
    installation, monkeypatch, backend,  # noqa: F811
):
    installation = installation.model_copy(update={"api_key": SecretStr("external-current")})
    store, token = provision_account(installation, "upgrade")
    with sqlite3.connect(store.database) as db:
        db.execute("DROP TABLE managed_configuration")
        db.execute("PRAGMA user_version=1")
    with browser(installation, token) as client:
        import_config(client)
        change(client, "activate")
    with browser(installation, token) as client:
        assert view(client)["active"] is not None
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        assert backend.calls
        backend.calls.clear()
    monkeypatch.setenv("APP_STATE_PATH", str(installation.app_state_path))
    monkeypatch.setenv("APP_STATE_GUARD_PATH", str(installation.app_state_guard_path))
    monkeypatch.setenv("STORAGE_IDENTITY_FILE", str(installation.storage_identity_file))
    monkeypatch.setenv("ACCOUNT_HTTPS_ORIGIN", ORIGIN)
    monkeypatch.setenv("API_KEY", "external-current")
    monkeypatch.setenv("KNOWLEDGE_SPACES_JSON", "obsolete malformed input")
    monkeypatch.setenv("SEMANTIC_CHUNK_CHARS", "obsolete malformed input")
    with browser(None, token) as client:
        assert client.get("/notes/list", headers=BEARER).status_code == 200
        assert view(client)["active"]["spaces"][0]["root"] == str(installation.vault_path)
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        assert not backend.calls
    with sqlite3.connect(store.database) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2


def test_rejects_attach_outside_receipts_overlaps_and_state(installation, tmp_path):
    _store, token = provision_account(installation, "upgrade")
    with browser(installation, token) as client:
        imported = import_config(client)["saved"]
        default, = imported["spaces"]
        unconfirmed = tmp_path / "unconfirmed"
        unconfirmed.mkdir()
        alias = tmp_path / "alias"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(unconfirmed)],
                           check=True, capture_output=True)
        else:
            alias.symlink_to(unconfirmed, target_is_directory=True)
        for root in (unconfirmed, installation.vault_path, installation.app_state_path, alias):
            extra = {**default, "space_id": "other", "root": str(root), "write": "deny",
                     "semantic_data_path": str(tmp_path / "other-index")}
            spaces = [default, extra]
            mounts = sorted({str(root), extra["semantic_data_path"], *imported["mounts"]})
            change(client, "save", settings_edit(imported, spaces=spaces, mounts=mounts), status_code=422)
        change(client, "discard")
        assert import_config(client)["saved"]["spaces"] == imported["spaces"]


def test_concurrent_commit_cannot_overwrite_newer_continuity_seal(installation, monkeypatch):
    _store, token = provision_account(installation, "upgrade")
    client = browser(installation, token)
    state = import_config(client)
    revision = state["saved"]
    first, = revision["spaces"]
    manager = workspace_settings.WorkspaceSettings(installation)
    committed = Event()
    release = Event()
    original_connect = sqlite3.connect

    class PausedConnection(sqlite3.Connection):
        def commit(self):
            super().commit()
            if not committed.is_set() and current_thread().name.startswith("configuration-first"):
                committed.set()
                assert release.wait(10)

    def connect(*args, **kwargs):
        return original_connect(*args, **kwargs, factory=PausedConnection)

    def save(serial, label):
        data = {"serial": serial, **settings_edit(revision, spaces=[{**first, "label": label}])}
        return manager.execute("save", data, _digest(token))

    monkeypatch.setattr(sqlite3, "connect", connect)
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="configuration-first") as executor:
        older = executor.submit(save, state["serial"], "Earlier")
        try:
            assert committed.wait(10)
            newer = save(state["serial"] + 1, "Later")
        finally:
            release.set()
        older.result(timeout=10)
    current = view(client)
    assert current["saved"] == newer["saved"]
    assert current["saved"]["spaces"][0]["label"] == "Later"


def test_draft_replacement_revokes_machine_grants(installation, tmp_path, backend):  # noqa: F811
    settings = installation.model_copy(update={
        "api_key": SecretStr("external-current"), "mcp_http_enabled": True, "mcp_write_enabled": True,
        "mcp_http_allowed_hosts": ("vaultbridge.example.test",), "mcp_http_allowed_origins": (ORIGIN,),
    })
    _, token = provision_account(settings, "upgrade")
    with browser(settings, token) as client:
        base = import_config(client)["saved"]
        default, = base["spaces"]
        draft = {**default, "space_id": "draft", "root": str(tmp_path / "other"),
                 "semantic_data_path": str(tmp_path / "other-index")}
        mounts = sorted([*base["mounts"], draft["root"], draft["semantic_data_path"]])
        change(client, "save", settings_edit(base, spaces=[default, draft], mounts=mounts))
        change(client, "permissions", {
            "current": PASSWORD, "decision": "expand", "grants": [
                {"workspace": "draft", "transport": "mcp", "operation": "capture_note"},
                {"workspace": "draft", "transport": "mcp", "operation": "read_note"},
                {"workspace": "draft", "transport": "rest", "operation": "read_note"},
            ],
        })
        renamed = {**draft, "label": "Renamed", "write": "deny"}
        result = change(client, "save", settings_edit(base, spaces=[default, renamed], mounts=mounts))
        assert result["saved"]["permissions"]["rest"]["draft"] == ["read_note"]
        change(client, "save", settings_edit(base))
        replacement = tmp_path / "replacement"
        replacement.mkdir()
        (replacement / "Other.md").write_text("different vault", encoding="utf-8")
        confirmed_storage(settings.storage_identity_file, settings.vault_path, settings.semantic_data_path,
                          replacement, tmp_path / "other-index")
        draft["root"] = str(replacement)
        mounts = sorted([*base["mounts"], draft["root"], draft["semantic_data_path"]])
        change(client, "save", settings_edit(base, spaces=[default, draft], mounts=mounts))
        change(client, "activate")
    with browser(settings, token) as client:
        assert "capture_note" not in inventory(client)
        response = client.get("/api/v1/knowledge/spaces", headers=BEARER)
        assert [space["space_id"] for space in response.json()["spaces"]] == ["default"]
        response = client.get("/notes/read", params={"space": "draft", "path": "Other.md"}, headers=BEARER)
        assert response.status_code == 403
        result = rpc(client, "tools/call", {"name": "read_note", "arguments": {"space": "draft", "path": "Other.md"}})
        assert result["result"]["isError"]


@pytest.mark.parametrize("record", ["missing", "unreadable"])
def test_account_recovery_cannot_reopen_preimport_authority(
    installation, tmp_path, record, monkeypatch, backend,  # noqa: F811
):
    settings = installation.model_copy(update={"api_key": SecretStr("external-current")})
    store, token = provision_account(settings, "upgrade")
    backup = tmp_path / "preimport.sqlite3"
    shutil.copyfile(store.database, backup)
    with browser(settings, token) as client:
        import_config(client)
        change(client, "activate")
    with browser(settings, token) as client:
        assert view(client)["active"] is not None
    shutil.copyfile(backup, store.database)
    if record == "missing":
        store.guard.unlink()
    else:
        open_file = type(store.guard).open

        def guarded_open(path, *args, **kwargs):
            if path == store.guard:
                raise PermissionError
            return open_file(path, *args, **kwargs)

        monkeypatch.setattr(type(store.guard), "open", guarded_open)
    with pytest.raises(AccountError, match="configuration_continuity_unavailable"):
        store.recover(PASSWORD.encode())
    with browser(settings, token) as client:
        assert client.get("/notes/list", headers=BEARER).status_code == 503


def test_account_recovery_preserves_matching_managed_backup(installation, tmp_path, backend):  # noqa: F811
    settings = installation.model_copy(update={"api_key": SecretStr("external-current")})
    store, token = provision_account(settings, "upgrade")
    with browser(settings, token) as client:
        import_config(client)
        change(client, "activate")
    with browser(settings, token) as client:
        active = view(client)["active"]
    restored = tmp_path / "restored.sqlite3"
    shutil.copyfile(store.database, restored)
    restored.replace(store.database)
    store.recover(PASSWORD.encode())
    with browser(settings, sign_in(store)) as client:
        assert view(client)["active"] == active
        assert client.get("/notes/list", headers=BEARER).status_code == 200


def test_upgrade_retains_loopback_wildcard_transport(installation, backend):  # noqa: F811
    settings = installation.model_copy(update={"api_key": SecretStr("external-current"), "mcp_http_enabled": True})
    _, token = provision_account(settings, "upgrade")
    headers = {**BEARER, "Host": "localhost:8765", "Origin": "http://localhost:8765"}
    with browser(settings, token) as client:
        assert "read_note" in {tool["name"] for tool in rpc(client, "tools/list", auth=headers)["result"]["tools"]}
        import_config(client)
        change(client, "activate")
    with browser(settings, token) as client:
        assert "read_note" in {tool["name"] for tool in rpc(client, "tools/list", auth=headers)["result"]["tools"]}
        active = view(client)["active"]
        assert active["hosts"] == list(settings.mcp_http_allowed_hosts)
        assert active["inherited_http"]
        discovery = client.get("/api/v1/knowledge/spaces", headers=BEARER)
        assert discovery.status_code == 200 and "label" not in discovery.json()["spaces"][0]
        tools = rpc(client, "tools/list", auth=headers)["result"]["tools"]
        updated = change(client, "preferences", {"labels": {"default": "Personal"}, "capture": True})
        assert updated["active"]["inherited_http"] and updated["active"]["permissions"] == active["permissions"]
        assert client.get("/api/v1/knowledge/spaces", headers=BEARER).json() == discovery.json()
        assert rpc(client, "tools/list", auth=headers)["result"]["tools"] == tools
        active = updated["active"]
        change(client, "save", settings_edit(active, hosts=["foreign.example:*"], origins=active["origins"]),
               status_code=422)
        change(client, "save", settings_edit(active, features={**active["features"], "mcp_http_enabled": False}))
        change(client, "activate")
    with browser(settings, token) as client:
        active = view(client)["active"]
        change(client, "save", settings_edit(active, features={**active["features"], "mcp_http_enabled": True}))
        change(client, "activate")
    with browser(settings, token) as client:
        assert client.app.state.mcp_server is None


def test_bootstrap_validates_actual_bindings_under_synthetic_default(
    installation, tmp_path, monkeypatch, backend,  # noqa: F811
):
    synthetic = tmp_path / "synthetic-vault"
    state_path = synthetic / "state"
    state_path.mkdir(parents=True)
    host_load = Settings.from_env

    def load(values=None):
        result = host_load(values)
        if values is not None:
            return result.model_copy(update={"vault_path": synthetic})
        return result

    monkeypatch.setattr(Settings, "from_env", load)
    settings = installation.model_copy(update={"app_state_path": state_path, "api_key": SecretStr("external-current")})
    for name in ("app_state_path", "app_state_guard_path", "storage_identity_file", "account_https_origin",
                 "vault_path", "semantic_data_path", "semantic_model"):
        monkeypatch.setenv(name.upper(), str(getattr(settings, name)))
    monkeypatch.setenv("API_KEY", "external-current")
    _, token = provision_account(settings, "upgrade")
    with browser(None, token) as client:
        assert client.get("/notes/list", headers=BEARER).status_code == 200
        import_config(client)
        change(client, "activate")
    with browser(None, token) as client:
        assert view(client)["active"] is not None
    monkeypatch.setenv("KNOWLEDGE_SPACES_JSON", "obsolete malformed input")
    with browser(None, token) as client:
        assert view(client)["active"]["spaces"][0]["root"] == str(settings.vault_path)
        assert client.get("/notes/list", headers=BEARER).status_code == 200
