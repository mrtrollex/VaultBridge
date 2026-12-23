"""Supervised HTTP recovery on the two original mounts."""

import json
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app.core import storage_identity
from app.core.config import Settings
from app.main import create_app
from app.repositories.semantic_binding import BINDING_KEYS
from app.services import workspace_settings
from app.services.knowledge_spaces import Capability, Dialect
from tests.storage_confirmation import confirmed_storage
from tests.test_mcp_http import auth
from tests.test_public_space_composition import backend  # noqa: F401
from tests.test_workspace_settings import rpc

APPROVAL = "V160_STORAGE_IDENTITY_JSON"
READ = "/notes/read?path=Orchard.md"


@pytest.fixture
def upgrade(tmp_path, monkeypatch, backend):  # noqa: F811
    vault, data = tmp_path / "vault", tmp_path / "data"
    vault.mkdir()
    data.mkdir()
    (vault / "Orchard.md").write_bytes(b"# Orchard\nApple trees need winter pruning.\n")
    (vault / "Source.md").write_bytes(b"# Source\n[[Orchard]] and [trees](Orchard.md)\n")

    # Initialize a real, unbound default index using ordinary file approval.
    settings = Settings(vault_path=vault, semantic_data_path=data, semantic_model="e6-test",
                        api_key="test-current-secret", storage_identity_file=confirmed_storage(
                            tmp_path / "operator.json", vault, data,
                        ))
    assert not (data / "semantic-index.sqlite3").exists()
    with TestClient(create_app(settings=settings)) as client:
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 200
    assert backend.calls
    backend.calls.clear()

    # Substitute only the mount locations and native observations on non-container hosts.
    def mounted(path, *, mount_root):
        info = storage_identity.ordinary_directory(path)
        if path == data:
            return 2, ["linux-zfs", "0123456789abcdef", info.st_ino, 1, 0]
        return int(path == vault), ["linux-filesystem", "a" * 32, 0, info.st_ino, 1, 0]

    monkeypatch.setattr(storage_identity, "_identity", mounted)
    monkeypatch.setattr(storage_identity, "DEFAULT_SECRET", tmp_path / "deployment-secret")
    monkeypatch.setattr(workspace_settings, "V160_MOUNTS", (vault, data))
    for key in Settings.ENVIRONMENT_VARIABLES:
        monkeypatch.delenv(key, raising=False)
    receipts = [storage_identity.confirm_directory(path, mounted=True) for path in (vault, data)]
    proof = json.dumps({"version": 1, "directories": receipts}, separators=(",", ":"))
    settings.storage_identity_file.write_text(proof, encoding="utf-8")

    def start(*, dialects=tuple(Dialect), capabilities=tuple(Capability), write="allow",
              indexing="enabled", implicit=False, **env):
        row = dict(space_id="default", root=str(vault), semantic_data_path=str(data), read="allow",
                   write=write, indexing=indexing, dialects=dialects, capabilities=capabilities)
        values = {
            "VAULT_PATH": str(vault), "SEMANTIC_DATA_PATH": str(data), "SEMANTIC_MODEL": "e6-test",
            "API_KEY": "test-current-secret", "API_KEY_PREVIOUS": "test-previous-secret",
            "MCP_HTTP_ENABLED": "true", "MCP_HTTP_ALLOWED_HOSTS": "testserver",
            "MCP_HTTP_ALLOWED_ORIGINS": "http://testserver", "RATE_LIMIT_ENABLED": "false",
            APPROVAL: proof,
        }
        if not implicit:
            values["KNOWLEDGE_SPACES_JSON"] = json.dumps({"version": 1, "spaces": [row]})
        with monkeypatch.context() as environment:
            for name, value in (values | env).items():
                if value is None:
                    environment.delenv(name, raising=False)
                else:
                    environment.setenv(name, value)
            return create_app()

    start.proof = proof
    start.db = data / "semantic-index.sqlite3"
    return start


def stopped_index(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        schema = db.execute("SELECT * FROM sqlite_master ORDER BY type, name").fetchall()
        meta = dict(db.execute("SELECT key,value FROM meta"))
        assert meta["index_signature"] and not set(meta).intersection(BINDING_KEYS)
    return path.read_bytes(), schema, meta["index_signature"], sorted(path.parent.iterdir())


def refused(app):
    assert app.state.space_runtime is None
    packet = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
              "params": {"name": "read_note", "arguments": {"path": "Orchard.md"}}}
    with TestClient(app) as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 503
        assert client.get("/ui/").status_code == 404
        for headers in (auth(), auth("test-previous-secret")):
            mcp = client.post("/mcp", headers={**headers, "Accept": "application/json, text/event-stream"}, json=packet)
            for response in (client.get(READ, headers=headers), mcp):
                assert response.status_code == 503
                assert response.json() == {"detail": "state_unavailable"}


def damage_legacy_schema(path, ddl):
    signature = stopped_index(path)[2]
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
        db.execute(ddl)
        db.commit()
    before = stopped_index(path)
    assert before[0][18:20] == b"\x01\x01" and before[2] == signature
    assert not list(path.parent.glob(path.name + "-*"))
    return before


@pytest.mark.parametrize("ddl", ["DROP TABLE chunks", "DROP INDEX idx_chunks_path"])
def test_incomplete_legacy_schema_refused_before_journal_change_or_sync(upgrade, ddl, monkeypatch):
    path = upgrade.db
    before = damage_legacy_schema(path, ddl)
    monkeypatch.setattr("app.services.semantic_scheduler.SharedSemanticScheduler.start",
                        lambda *a, **kw: pytest.fail("sync submitted"))
    refused(upgrade())
    assert stopped_index(path) == before


def damage_chunks_page(path):
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
        page = db.execute("SELECT rootpage FROM sqlite_master WHERE name='chunks'").fetchone()[0]
        offset = (page - 1) * db.execute("PRAGMA page_size").fetchone()[0]

    intact, schema, signature, files = stopped_index(path)
    # This small table fits on a single nonempty leaf. Corrupt only its
    # fragmented-byte count so schema and metadata queries still succeed.
    damaged = bytearray(intact)
    assert damaged[offset] == 0x0D and int.from_bytes(damaged[offset + 3:offset + 5], "big") > 0
    damaged[offset + 7] ^= 1
    path.write_bytes(damaged)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("SELECT * FROM sqlite_master ORDER BY type, name").fetchall() == schema
        meta = dict(db.execute("SELECT key,value FROM meta"))
        assert meta["index_signature"] == signature and meta["index_state"] == "ready"
        assert db.execute("PRAGMA integrity_check(1)").fetchone()[0] != "ok"
    assert damaged[18:20] == b"\x01\x01" and not list(path.parent.glob(path.name + "-*"))
    return damaged, files


def test_corrupt_chunks_page_refused_before_journal_change_or_sync(upgrade, monkeypatch):
    path = upgrade.db
    damaged, files = damage_chunks_page(path)
    monkeypatch.setattr("app.services.semantic_scheduler.SharedSemanticScheduler.start",
                        lambda *a, **kw: pytest.fail("sync submitted"))
    refused(upgrade())
    assert path.read_bytes() == damaged and sorted(path.parent.iterdir()) == files


def test_missing_incompatible_or_unfinished_upgrade_never_rebuilds(upgrade):
    db = upgrade.db
    before = db.read_bytes()
    refused(upgrade(SEMANTIC_CHUNK_CHARS="400"))
    assert db.read_bytes() == before
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = db.with_name(db.name + suffix)
        sidecar.write_bytes(b"unfinished")
        refused(upgrade())
        assert sidecar.read_bytes() == b"unfinished" and db.read_bytes() == before
        sidecar.unlink()
    db.rename(db.with_suffix(".backup"))
    refused(upgrade())
    assert not list(db.parent.glob(db.name + "*"))


@pytest.mark.parametrize("implicit", [False, True])
def test_reuse_closed_default_and_restore_only_machine_access(upgrade, backend, implicit, caplog):  # noqa: F811
    def embeddings():
        with closing(sqlite3.connect(upgrade.db.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            return db.execute("SELECT id, path, embedding FROM chunks ORDER BY id").fetchall()

    before = embeddings()
    assert before
    with TestClient(upgrade(implicit=implicit)) as client:
        client.app.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 200
        assert client.get(READ).status_code == 401
        assert client.post("/mcp").status_code == 401
        for headers in (auth(), auth("test-previous-secret")):
            assert client.get("/ui/", headers=headers).status_code == 404
            response = client.get(READ, headers=headers)
            assert response.status_code == 200 and "winter pruning" in response.json()["content"]
        settings = client.app.state.settings
        assert upgrade.proof not in repr(settings) + settings.model_dump_json()
        assert "linux-filesystem" not in repr(settings) + settings.model_dump_json()
    assert not backend.calls and embeddings() == before
    assert all(value not in caplog.text for value in (upgrade.proof, "test-current-secret", "test-previous-secret"))


def test_receipt_must_be_unique_bounded_and_exact(upgrade, caplog):
    raw = upgrade.proof
    document = json.loads(raw)
    vault, data = document["directories"]

    def entries(*rows):
        return json.dumps({"version": 1, "directories": rows})

    malformed = [
        "", "invalid", "{}", "[" * 2000, raw + " " * 16384, raw.replace('"version":1', '"version":true'),
        raw.replace('"version":1', '"version":1,"version":1'),
        raw.replace('"type":', '"type":"mounted","type":'), raw.replace("linux-filesystem", "linux-mount"),
        raw.replace('"mounted"', '"local"'), json.dumps(document | {"extra": 1}),
        entries(vault), entries(data), entries(vault, vault), entries(vault, data, data | {"path": data["path"] + "2"}),
        entries(vault | {"extra": 1}, data), entries(vault, data | {"path": data["path"] + "/"}),
        entries(vault, data | {"identity": data["identity"][:-1] + [False]}),
        entries(vault, data | {"identity": data["identity"][:-1] + [1]}),
    ]
    for bad in malformed:
        refused(upgrade(V160_STORAGE_IDENTITY_JSON=bad))
    assert "0123456789abcdef" not in caplog.text


def test_absent_selector_preserves_unconfirmed_and_file_approved_http(upgrade, tmp_path):
    with TestClient(upgrade(V160_STORAGE_IDENTITY_JSON=None)) as client:
        assert client.get("/health/ready").status_code == 503
        assert client.get(READ, headers=auth()).status_code == 503
    settings = {"V160_STORAGE_IDENTITY_JSON": None, "STORAGE_IDENTITY_FILE": str(tmp_path / "operator.json")}
    with TestClient(upgrade(**settings)) as client:
        assert client.get(READ, headers=auth()).status_code == 200
        tools = rpc(client, "tools/list", auth=auth())["result"]["tools"]
        assert "read_notes" in {tool["name"] for tool in tools}


def test_conflicting_authority_or_unsupported_layout_never_falls_back(upgrade, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("tried normal bootstrap with conflicting upgrade input")

    monkeypatch.setattr("app.main.bootstrap_settings", forbidden)
    for key in ("APP_STATE_PATH", "APP_STATE_GUARD_PATH", "ACCOUNT_HTTPS_ORIGIN", "STORAGE_IDENTITY_FILE"):
        refused(upgrade(**{key: ""}))
    refused(upgrade(STORAGE_IDENTITY_FILE=str(tmp_path / "operator.json")))
    refused(upgrade(APP_STATE_PATH=str(tmp_path / "state"), APP_STATE_GUARD_PATH=str(tmp_path / "guard"),
                    ACCOUNT_HTTPS_ORIGIN="https://example.test"))
    refused(upgrade(API_KEY=""))
    refused(upgrade(VAULT_PATH=str(tmp_path)))
    refused(upgrade(SEMANTIC_DATA_PATH=str(tmp_path)))
    row = dict(space_id="other", root=str(tmp_path / "vault"), semantic_data_path=str(tmp_path / "data"),
               read="allow", write="allow", indexing="enabled", dialects=[], capabilities=[])
    for rows in ([row], [row | {"space_id": "default"}, row], [row | {"space_id": "default", "root": str(tmp_path)}]):
        refused(upgrade(KNOWLEDGE_SPACES_JSON=json.dumps({"version": 1, "spaces": rows})))
    storage_identity.DEFAULT_SECRET.write_text(upgrade.proof, encoding="utf-8")
    refused(upgrade())


@pytest.mark.parametrize("mount", ["vault", "data"])
def test_disabled_index_still_checks_both_mounts_on_start_and_during_reads(upgrade, tmp_path, mount):
    db = upgrade.db.read_bytes()
    path = tmp_path / mount
    with TestClient(upgrade(indexing="disabled")) as client:
        assert client.get(READ, headers=auth()).status_code == 200
        assert client.get("/health/ready").status_code == 503
        path.rename(tmp_path / "original")
        path.mkdir()
        result = client.get(READ, headers=auth())
        assert result.status_code == 503 and "winter pruning" not in result.text
    refused(upgrade(indexing="disabled"))
    original = tmp_path / "original" / upgrade.db.name if mount == "data" else upgrade.db
    assert original.read_bytes() == db


def test_rest_writes_and_disabled_http_keep_separate_permissions(upgrade):
    with TestClient(upgrade(MCP_HTTP_ENABLED="false", MCP_WRITE_ENABLED="true")) as client:
        assert client.post("/mcp", headers=auth()).status_code == 404
        assert client.post("/notes", headers=auth(), json={"title": "New", "content": "first"}).status_code == 200
        response = client.post("/notes/append", headers=auth("test-previous-secret"),
                               json={"path": "Inbox/New.md", "content": "second"})
        assert response.status_code == 200
        assert "second" in client.get("/notes/read?path=Inbox/New.md", headers=auth()).json()["content"]


@pytest.mark.parametrize("readonly", [True, False])
def test_write_restrictions_apply_to_both_transports(upgrade, monkeypatch, readonly):
    if readonly:
        monkeypatch.setattr(workspace_settings, "directory_writable", lambda _: False)
    with TestClient(upgrade(write="allow" if readonly else "deny", MCP_WRITE_ENABLED="true")) as client:
        tools = rpc(client, "tools/list", auth=auth())["result"]["tools"]
        assert {"create_note", "append_note"}.isdisjoint(tool["name"] for tool in tools)
        for tool, route, payload in (
            ("create_note", "/notes", {"title": "New", "content": "denied"}),
            ("append_note", "/notes/append", {"path": "Orchard.md", "content": "denied"}),
        ):
            result = rpc(client, "tools/call", {"name": tool, "arguments": payload}, auth=auth())["result"]
            assert result["isError"] and "unsupported_capability" in result["content"][0]["text"]
            assert client.post(route, json=payload, headers=auth()).status_code == (409 if readonly else 403)
        assert "denied" not in client.get(READ, headers=auth()).text


def test_identity_cli_compact_is_opt_in(upgrade, capsys):
    args = [arg for path in workspace_settings.V160_MOUNTS for arg in ("--mounted", str(path))]
    assert storage_identity.main(args) == 0
    assert capsys.readouterr().out == json.dumps(json.loads(upgrade.proof), indent=2) + "\n"
    assert storage_identity.main([*args, "--compact"]) == 0
    assert capsys.readouterr().out == upgrade.proof + "\n"
