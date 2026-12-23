"""Opt-in Community layout with disposable local directories and real account/index stores."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import account_admin, cli
from app.core.config import Settings
from app.main import create_app
from app.services.account_state import AccountError, AccountStore
from app.services.knowledge_spaces import Capability, Dialect, SpaceError
from app.services.workspace_settings import bootstrap_settings
from tests.storage_confirmation import confirmed_storage
from tests.test_local_account import ORIGIN, login_data, post, setup_data, status
from tests.test_mcp_http import auth
from tests.test_public_space_composition import backend as backend
from tests.test_v160_mcp_http import LINKS, MARKDOWN, READ, WIKI, check_link_tools, tool_calls
from tests.test_v160_storage import damage_chunks_page, damage_legacy_schema
from tests.test_workspace_settings import change, import_config, view

LAYOUT = "VAULTBRIDGE_DATA_LAYOUT"
DB = "semantic-index.sqlite3"
KEYS = ("test-current-secret", "test-previous-secret")
NOTE = b"# Orchard\nApple trees need winter pruning.\n"
REST = "/api/v1/notes/read?path=Orchard.md"


def config(tmp_path, *, origin=ORIGIN, explicit=True, dialects=tuple(Dialect)):
    vault, data = tmp_path / "vault", tmp_path / "data"
    vault.mkdir()
    (vault / "Orchard.md").write_bytes(NOTE)
    for folder in ("index", "state", "continuity", "operator"):
        (data / folder).mkdir(parents=True)
    env = {
        LAYOUT: "split", "VAULT_PATH": str(vault), "SEMANTIC_DATA_PATH": str(data),
        "APP_STATE_PATH": str(data / "state"), "APP_STATE_GUARD_PATH": str(data / "continuity"),
        "STORAGE_IDENTITY_FILE": str(data / "operator" / "storage.json"), "ACCOUNT_HTTPS_ORIGIN": origin,
        "API_KEY": KEYS[0], "API_KEY_PREVIOUS": KEYS[1], "MCP_HTTP_ENABLED": "true",
        "MCP_HTTP_ALLOWED_HOSTS": origin.split("://")[1], "MCP_HTTP_ALLOWED_ORIGINS": origin,
        "MCP_WRITE_ENABLED": "false", "DASHBOARD_QUICK_CAPTURE_ENABLED": "false",
        "SEMANTIC_MODEL": "e6-test", "SEMANTIC_WATCH_ENABLED": "false", "RATE_LIMIT_ENABLED": "false",
    }
    if explicit:
        space = dict(space_id="default", root=str(vault), semantic_data_path=str(data / "index"),
                     read="allow", write="deny", indexing="enabled", dialects=dialects,
                     capabilities=[c for c in Capability if c != Capability.UPDATE_NOTE_SECTION])
        env["KNOWLEDGE_SPACES_JSON"] = json.dumps({"version": 1, "spaces": [space]})
    return env


def configure(env, monkeypatch, *, consent=True):
    for name in (*Settings.ENVIRONMENT_VARIABLES, "V160_STORAGE_IDENTITY_JSON"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    if consent:
        confirmed_storage(Path(env["STORAGE_IDENTITY_FILE"]), Path(env["VAULT_PATH"]),
                          Path(env["SEMANTIC_DATA_PATH"]) / "index")
    return AccountStore(Settings.from_env())


def connect():
    return TestClient(create_app(), base_url=ORIGIN)


def setup(store, mode):
    proof = store.issue_proof(mode, baseline="v1.6.0" if mode == "upgrade" else None)
    with connect() as client:
        assert status(client) == {"phase": "setup"}
        assert post(client, "setup", setup_data(proof)).status_code == 200
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        assert import_config(client)["active"] is None
        change(client, "activate")
        return client.cookies


def ready(client):
    client.app.state.space_runtime.scheduler.wait(timeout=15)
    assert client.get("/health/ready").status_code == 200
    assert client.get(REST).status_code == client.post("/mcp").status_code == 401
    for key in KEYS:
        assert client.get(REST, headers=auth(key)).json()["content"].encode() == NOTE


def test_split_requires_consistent_opt_in(tmp_path):
    env = config(tmp_path)
    data = tmp_path / "data"
    legacy = env.copy()
    del legacy[LAYOUT]
    del legacy["KNOWLEDGE_SPACES_JSON"]
    old = Settings.from_env(legacy)
    assert old.semantic_data_path == data
    with pytest.raises(AccountError, match="state_unavailable"):
        AccountStore(old).issue_proof("fresh")
    separate = Settings.from_env(legacy | {
        "APP_STATE_PATH": str(tmp_path / "state"), "APP_STATE_GUARD_PATH": str(tmp_path / "continuity"),
        "STORAGE_IDENTITY_FILE": str(tmp_path / "operator" / "storage.json"),
    })
    assert separate.semantic_data_path == data and separate.app_state_path == tmp_path / "state"
    assert Settings.from_env(env).semantic_data_path == data / "index"
    assert env["SEMANTIC_DATA_PATH"] == str(data)
    for invalid in (
        {LAYOUT: ""}, {LAYOUT: "other"}, {"V160_STORAGE_IDENTITY_JSON": ""}, {"V160_STORAGE_IDENTITY_JSON": "{}"},
        {"SEMANTIC_DATA_PATH": "relative"}, {"SEMANTIC_DATA_PATH": str(data / "index")},
        {"APP_STATE_PATH": str(data / "index")}, {"APP_STATE_GUARD_PATH": str(data / "state")},
        {"ACCOUNT_HTTPS_ORIGIN": "http://example.test"}, {"STORAGE_IDENTITY_FILE": ""},
        {"VAULT_PATH": str(data / "index")},
    ):
        with pytest.raises(SpaceError, match="invalid_configuration"):
            Settings.from_env(env | invalid)


def test_conflicting_definitions_refused_before_initialization_and_import(tmp_path, monkeypatch):
    env = config(tmp_path)
    data = tmp_path / "data"
    store = configure(env, monkeypatch, consent=False)
    space = json.loads(env["KNOWLEDGE_SPACES_JSON"])["spaces"][0]
    for spaces in ([space, dict(space, space_id="other")], [dict(space, root=str(tmp_path / "other"))],
                   [dict(space, semantic_data_path=str(data))]):
        monkeypatch.setenv("KNOWLEDGE_SPACES_JSON", json.dumps({"version": 1, "spaces": spaces}))
        with pytest.raises(SpaceError, match="invalid_configuration"):
            Settings.from_env()
        assert account_admin.main(["initialize", "upgrade", "--previous", "v1.6.0"]) == 2
    assert not store.database.exists()
    # Initialize with the valid configuration, then start with the stale pre-split path.
    store.issue_proof("upgrade", baseline="v1.6.0")
    with pytest.raises(SpaceError, match="invalid_configuration"):
        bootstrap_settings()
    assert not (data / "index" / DB).exists()


def test_fresh_implicit_rebuild_is_separate_from_account(tmp_path, monkeypatch, backend):
    store = configure(config(tmp_path, explicit=False), monkeypatch)
    assert not list((tmp_path / "data" / "index").iterdir())
    cookies = setup(store, "fresh")
    with connect() as client:
        client.cookies.update(cookies)
        ready(client)
        assert view(client)["active"]["number"] == 1
    assert backend.calls and vectors(tmp_path / "data" / "index" / DB)
    state = store.database.read_bytes(), store.guard.read_bytes()
    backend.calls.clear()
    assert cli.main(["index", "rebuild"]) == 0
    assert backend.calls and (store.database.read_bytes(), store.guard.read_bytes()) == state
    assert not (tmp_path / "data" / DB).exists()
    assert (tmp_path / "data" / "index" / DB).is_file()
    assert {path for _, path in backend.instances} == {tmp_path / "data" / "index" / "models"}


def vectors(path):
    assert not list(path.parent.glob(path.name + "-*"))
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        sql = "SELECT path,chunk_index,embedding,dimensions FROM chunks ORDER BY path,chunk_index"
        rows = db.execute(sql).fetchall()
        assert len(rows) == 1 and rows[0][2] and rows[0][3] == 2
        return rows


def seed(tmp_path, backend):
    vault, data = tmp_path / "vault", tmp_path / "data"
    original = Settings(vault_path=vault, semantic_data_path=data, semantic_model="e6-test",
                        storage_identity_file=confirmed_storage(tmp_path / "seed.json", vault, data))
    with TestClient(create_app(settings=original)) as client:
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 200
    assert backend.calls
    backend.calls.clear()
    old = data / DB
    rows = vectors(old)
    stopped = old.read_bytes()
    # Only this stopped, checked standalone fixture has no sidecars.
    with (data / "index" / DB).open("xb") as target:
        target.write(stopped)
    return rows, stopped


@pytest.mark.parametrize("damage", [
    "DROP TABLE chunks", "DROP INDEX idx_chunks_path", "page", "signature", "-wal", "-shm", "-journal",
])
def test_split_refuses_invalid_index_before_watcher_or_sync(tmp_path, monkeypatch, backend, damage):
    env = config(tmp_path)
    env["SEMANTIC_WATCH_ENABLED"] = "true"
    _, stopped = seed(tmp_path, backend)
    path = tmp_path / "data" / "index" / DB
    if damage.startswith("DROP"):
        damage_legacy_schema(path, damage)
    elif damage == "page":
        damage_chunks_page(path)
    elif damage == "signature":
        env["SEMANTIC_CHUNK_CHARS"] = "400"
    else:
        path.with_name(DB + damage).write_bytes(b"unfinished")

    before = {p: p.read_bytes() for p in path.parent.iterdir()}
    configure(env, monkeypatch).issue_proof("upgrade", baseline="v1.6.0")
    monkeypatch.setattr("app.services.shared_filesystem_watcher.SharedFilesystemWatcher.start",
                        lambda *a, **kw: pytest.fail("watcher started"))
    monkeypatch.setattr("app.services.semantic_scheduler.SharedSemanticScheduler.start",
                        lambda *a, **kw: pytest.fail("sync submitted"))
    with connect() as client:
        assert client.app.state.space_runtime is None
        assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503
    assert not backend.calls
    assert {p: p.read_bytes() for p in path.parent.iterdir() if p.is_file()} == before
    assert (tmp_path / "data" / DB).read_bytes() == stopped


@pytest.mark.parametrize("dialects", [[MARKDOWN], [WIKI], [WIKI, MARKDOWN], []])
def test_split_upgrade_link_tools_respect_dialects(tmp_path, monkeypatch, backend, dialects):
    env = config(tmp_path, dialects=dialects)
    (tmp_path / "vault" / "Source.md").write_bytes(b"# Source\n[[Orchard]] and [trees](Orchard.md)\n")
    setup(configure(env, monkeypatch), "upgrade")
    check_link_tools(create_app(), dialects, base_url=ORIGIN)


def test_fresh_markdown_only_inventory_before_activation(tmp_path, monkeypatch, backend):
    configure(config(tmp_path, dialects=[MARKDOWN]), monkeypatch).issue_proof("fresh")
    with connect() as client:
        ready(client)
        for invoke in tool_calls(client, READ[:4] + ["read_notes"] + READ[4:]):
            invoke("note_links", {"path": "Orchard.md"}, "capability_unavailable")


@pytest.mark.parametrize("relationships", [False, True])
def test_fresh_wikilink_tools_require_relationships_before_activation(tmp_path, monkeypatch, backend, relationships):
    env = config(tmp_path, dialects=[WIKI])
    document = json.loads(env["KNOWLEDGE_SPACES_JSON"])
    document["spaces"][0]["capabilities"] = ["list_notes", "read_note"] + (["relationships"] if relationships else [])
    env["KNOWLEDGE_SPACES_JSON"] = json.dumps(document)
    (tmp_path / "vault" / "Source.md").write_bytes(b"[[Orchard]]\n")
    configure(env, monkeypatch).issue_proof("fresh")
    with connect() as client:
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        expected = READ[:4] + ["read_notes"] + READ[4:] + (LINKS if relationships else [])
        for invoke in tool_calls(client, expected):
            if relationships:
                assert invoke("note_links", {"path": "Source.md"})["links"][0]["resolved_path"] == "Orchard.md"
                assert invoke("note_backlinks", {"path": "Orchard.md"})["backlinks"][0]["source_path"] == "Source.md"
            else:
                invoke("note_links", {"path": "Source.md"}, "capability_unavailable")
                invoke("note_backlinks", {"path": "Orchard.md"}, "capability_unavailable")


def test_prepared_upgrade_retains_policy_and_vectors(tmp_path, monkeypatch, backend):
    env = config(tmp_path)
    rows, stopped = seed(tmp_path, backend)
    store = configure(env, monkeypatch)
    cookies = setup(store, "upgrade")
    for restart in range(2):
        if restart:
            monkeypatch.setenv("KNOWLEDGE_SPACES_JSON", "obsolete after activation")
            monkeypatch.setenv("MCP_WRITE_ENABLED", "true")
        with connect() as client:
            client.cookies.update(cookies)
            ready(client)
            active = view(client)["active"]
            assert active["number"] == 1 and active["spaces"][0]["write"] == "deny"
            assert active["spaces"][0]["semantic_data_path"] == str(tmp_path / "data" / "index")
            for key in KEYS:
                payload = {"path": "Orchard.md", "content": "blocked"}
                assert client.post("/notes/append", json=payload, headers=auth(key)).status_code == 403
            for invoke in tool_calls(client, READ + LINKS):
                invoke("read_notes", {"paths": ["Orchard.md"]}, error="unsupported_capability")
        assert not backend.calls
        assert vectors(tmp_path / "data" / "index" / DB) == rows
        assert (tmp_path / "data" / DB).read_bytes() == stopped
        assert (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE
    monkeypatch.setenv(LAYOUT, "invalid")
    with pytest.raises(SpaceError, match="invalid_configuration"):
        bootstrap_settings()
    monkeypatch.setenv(LAYOUT, "split")
    monkeypatch.setenv("V160_STORAGE_IDENTITY_JSON", "")
    with connect() as client:
        assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503


def test_missing_consent_cannot_import(tmp_path, monkeypatch, backend):
    store = configure(config(tmp_path), monkeypatch, consent=False)
    proof = store.issue_proof("upgrade", baseline="v1.6.0")
    with connect() as client:
        assert post(client, "setup", setup_data(proof)).status_code == 200
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        current = view(client)
        assert current["operator_mounts"] == []
        assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503
        error = change(client, "import", {"baseline": "v1.6.0", "mounts": current["preview"]["mounts"],
                                          "preview_token": current["preview_token"]}, status_code=422)
        assert error["detail"] == "invalid_storage_binding"
        after = view(client)
        assert after["saved"] is None and after["active"] is None
    assert not backend.calls
    assert all(not list((tmp_path / "data" / name).iterdir()) for name in ("index", "operator"))


@pytest.mark.parametrize(("name", "replace"), [
    ("vault", True), ("data/index", True), ("data", True), ("data/state", True),
    ("data/continuity", True), ("data/index", False), ("data", False), ("data/operator", False),
])
def test_unavailable_storage_stays_closed(tmp_path, monkeypatch, backend, name, replace):
    store = configure(config(tmp_path), monkeypatch)
    setup(store, "upgrade")
    with connect() as client:
        ready(client)
    root = tmp_path / name
    root.rename(tmp_path / "detached")
    if replace:
        root.mkdir()
    with connect() as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503
    if replace:
        assert not list(root.iterdir())
    else:
        assert not root.exists()
