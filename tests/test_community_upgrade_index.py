"""Stopped index transfer, offline model verification and interrupted publication."""

import json
import os
import shutil
import socket
import sqlite3
import struct
import sys
from contextlib import closing
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from app import community_upgrade as upgrade
from app.core.config import Settings
from app.repositories.semantic_binding import BINDING_KEYS
from app.services import semantic_resources
from app.services.semantic_search import DEFAULT_MODEL, FastEmbedder, build_index_signature
from tests.test_community_dashboard import DB, KEYS, NOTE, REST, connect, vectors
from tests.test_community_upgrade import action, commit
from tests.test_community_upgrade import community as community
from tests.test_mcp_http import auth
from tests.test_public_space_composition import backend as backend
from tests.test_semantic_search_service import artifact_fingerprint
from tests.test_v160_storage import stopped_index


@pytest.fixture
def disabled(community):
    profile = json.loads(community["KNOWLEDGE_SPACES_JSON"])
    profile["spaces"][0]["indexing"] = "disabled"
    return community | {"KNOWLEDGE_SPACES_JSON": json.dumps(profile)}


def refuse_before_setup(env, tmp_path, monkeypatch):
    data = tmp_path / "data"

    def snapshot():
        return {p: (p.stat().st_mode, p.read_bytes() if p.is_file() else None) for p in data.rglob("*")}

    def premature(*args, **kwargs):
        pytest.fail("publication or proof issuance before validating the copy")

    before = snapshot()
    with monkeypatch.context() as patch:
        patch.setattr(upgrade, "_publish", premature)
        patch.setattr(upgrade.AccountStore, "issue_proof", premature)
        patch.setattr(upgrade.AccountStore, "issue_upgrade_proof", premature)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(env, **action())
    assert snapshot() == before
    assert (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE


def add_second_vector(source, dimensions, embedding):
    signature = stopped_index(source)[2]
    with closing(sqlite3.connect(source)) as db, db:
        db.execute("""INSERT INTO chunks (path,chunk_index,heading,content,embedding,dimensions)
                      SELECT path,1,heading,content,?,? FROM chunks""", (embedding, dimensions))
        first, second = db.execute("SELECT dimensions,embedding FROM chunks ORDER BY id")
        assert first == (2, struct.pack("<ff", 1, 0)) and second == (dimensions, embedding)
    # A valid SQLite file and unchanged signature do not establish vector compatibility.
    assert stopped_index(source)[2] == signature
    return [first, second]


@pytest.mark.parametrize(("dimensions", "embedding"), [
    (3, struct.pack("<ff", 1, 0)),
    (3, struct.pack("<fff", 1, 0, 0)),
    (2, struct.pack("<f", 1)),
    (2, struct.pack("<fff", 1, 0, 0)),
    (2, "12345678"),
    (2, struct.pack("<ff", 0, 0)),
    (2, struct.pack("<ff", float("nan"), 0)),
    (2, struct.pack("<ff", float("inf"), 0)),
    (2, struct.pack("<ff", 0, float("-inf"))),
    (2, struct.pack("<ff", 0, -0.0)),
], ids=["dimension", "different-model", "short", "oversized", "text",
        "zero", "nan", "inf", "negative-inf", "signed-zero"])
def test_invalid_second_vector(community, disabled, tmp_path, monkeypatch, backend, dimensions, embedding):
    add_second_vector(tmp_path / "data" / DB, dimensions, embedding)
    for env in (community, disabled):
        refuse_before_setup(env, tmp_path, monkeypatch)
    assert not backend.calls


@pytest.mark.parametrize("enabled", [True, False])
def test_valid_vectors_with_zero_components(community, disabled, tmp_path, monkeypatch, backend, enabled):
    data = tmp_path / "data"
    rows = add_second_vector(data / DB, 2, struct.pack("<ff", 0, -1))
    original, schema, signature, _ = stopped_index(data / DB)
    _, handoff = commit(community if enabled else disabled, action(), monkeypatch)
    assert handoff.proof and not backend.calls
    target = data / "index" / DB
    assert stopped_index(target)[1:3] == (schema, signature)
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("SELECT dimensions,embedding FROM chunks ORDER BY id").fetchall() == rows
    assert (data / DB).read_bytes() == original and (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE


@pytest.mark.parametrize("deny", ["prepare", "publish", None])
def test_probe_only_copied_cache(community, tmp_path, monkeypatch, deny):
    data = tmp_path / "data"
    source = data / "models"
    temporary = semantic_resources.tempfile.TemporaryFile
    probes = []

    def probe(*args, **kwargs):
        if kwargs.get("dir") and Path(kwargs["dir"]).name == "models":
            directory = Path(kwargs["dir"])
            assert directory != source and not directory.samefile(source)
            assert (directory / "fixture").read_bytes() == (source / "fixture").read_bytes()
            probes.append(directory)
            if deny == phase:
                raise PermissionError
        return temporary(*args, **kwargs)

    monkeypatch.setattr(semantic_resources.tempfile, "TemporaryFile", probe)
    phase = "prepare"
    if deny == phase:
        refuse_before_setup(community, tmp_path, monkeypatch)
    else:
        ticket = upgrade.prepare_upgrade(community, **action())
        staged = data / ticket.stage / "index" / "models"
        assert probes == [staged]
        phase = "publish"
        if deny == phase:
            with pytest.raises(upgrade.UpgradeError):
                upgrade.complete_upgrade(community, ticket)
            assert all(not (data / name).exists() for name in ticket.children)
            assert [p.name for p in staged.iterdir()] == ["fixture"]
            phase = "retry"
        assert upgrade.complete_upgrade(community, ticket).proof
        assert [p.name for p in (data / "index" / "models").iterdir()] == ["fixture"]
    assert probes and probes[0].relative_to(data).parts[0].startswith(".upgrade-")
    assert [p.name for p in source.iterdir()] == ["fixture"]


@pytest.mark.parametrize("replace", [False, True])
def test_resume_after_index_move_checks_original_transfer(community, tmp_path, monkeypatch, replace):
    data = tmp_path / "data"
    original = (data / DB).read_bytes()
    record = json.dumps(asdict(upgrade.prepare_upgrade(community, **action())))
    publish = upgrade._publish

    def interrupt(source, target):
        publish(source, target)
        assert target == data / "index"
        raise InterruptedError

    with monkeypatch.context() as patch:
        patch.setattr(upgrade, "_publish", interrupt)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community, upgrade.PendingUpgrade(**json.loads(record)))
    ticket = upgrade.PendingUpgrade(**json.loads(record))
    target = data / "index" / DB
    stage = data / ticket.stage
    assert not (stage / "index").exists() and upgrade._stopped(target) == ticket.transfer
    if replace:
        moved = tmp_path / "moved.sqlite3"
        target.rename(moved)
        shutil.copyfile(moved, target)
        with closing(sqlite3.connect(target)) as db, db:
            db.execute("DELETE FROM chunks")
        replacement, schema, signature, _ = stopped_index(target)
        assert (schema, signature) == stopped_index(moved)[1:3]
        assert replacement != moved.read_bytes()
        monkeypatch.setattr(upgrade.AccountStore, "issue_upgrade_proof",
                            lambda *args: pytest.fail("proof issued for a substituted transfer"))
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community, ticket)
        assert all((stage / name).is_dir() and not (data / name).exists()
                   for name in ("operator", "continuity", "state"))
        assert target.read_bytes() == replacement and vectors(moved) == vectors(data / DB)
    else:
        assert upgrade.complete_upgrade(community, ticket).proof
        # A running installation can update the index before a lost proof is renewed.
        with closing(sqlite3.connect(target)) as db, db:
            db.execute("INSERT INTO meta VALUES ('last_sync_test', 'updated')")
        assert upgrade._stopped(target) != ticket.transfer
        assert upgrade.complete_upgrade(community, ticket).proof
    assert (data / DB).read_bytes() == original


@pytest.mark.parametrize("cache_state", ["empty", "incomplete", "complete", pytest.param(
    "read-only", marks=pytest.mark.skipif(sys.platform != "linux" or os.geteuid() == 0,
                                         reason="requires an unprivileged Linux application user"),
)])
def test_enabled_transfer_uses_only_existing_artifacts(community, tmp_path, monkeypatch, cache_state):
    from fastembed import TextEmbedding

    data = tmp_path / "data"
    cache = data / "models"
    (cache / "fixture").unlink()
    community["SEMANTIC_MODEL"] = DEFAULT_MODEL
    settings = Settings.from_env(community)
    model = cache / DEFAULT_MODEL.split("/")[-1]
    if cache_state != "empty":
        fingerprint = artifact_fingerprint(model)
        if cache_state == "incomplete":
            (model / "tokenizer.json").unlink()
        signature = build_index_signature(
            model_name=DEFAULT_MODEL, chunk_chars=settings.semantic_chunk_chars,
            chunk_overlap=settings.semantic_chunk_overlap, embedding_fingerprint=fingerprint,
        )
        with closing(sqlite3.connect(data / DB)) as db, db:
            db.execute("UPDATE meta SET value=? WHERE key='index_signature'", (signature,))
            dimensions = next(m["dim"] for m in TextEmbedding.list_supported_models() if m["model"] == DEFAULT_MODEL)
            vector = struct.pack("<f", 1) + bytes((dimensions - 1) * 4)
            db.execute("UPDATE chunks SET dimensions=?, embedding=?", (dimensions, vector))

    def snapshot(root):
        return {p.relative_to(root): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}

    attempts = []

    def network(*args, **kwargs):
        attempts.append("network")
        raise AssertionError("migration must be offline")

    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.setattr(semantic_resources, "FastEmbedder", FastEmbedder)
    monkeypatch.setattr(socket, "getaddrinfo", network)
    monkeypatch.setattr(socket.socket, "connect", network)
    monkeypatch.setattr(socket.socket, "connect_ex", network)
    monkeypatch.setattr("fastembed.common.model_management.model_info", network)
    before = snapshot(cache)
    original = (data / DB).read_bytes()
    try:
        if cache_state == "complete":
            ticket = upgrade.prepare_upgrade(community, **action())
            assert upgrade.complete_upgrade(community, ticket).proof
            assert snapshot(data / "index" / "models") == before
        elif cache_state == "read-only":
            cache.chmod(0o555)
            temporary = semantic_resources.tempfile.TemporaryFile
            denied = []

            def observe(*args, **kwargs):
                directory = Path(kwargs["dir"])
                try:
                    return temporary(*args, **kwargs)
                except PermissionError:
                    assert directory.relative_to(data).parts[1:] == ("index", "models")
                    assert directory.stat().st_mode & 0o777 == 0o555
                    assert snapshot(directory) == before
                    denied.append(directory)
                    raise

            monkeypatch.setattr(semantic_resources.tempfile, "TemporaryFile", observe)
            refuse_before_setup(community, tmp_path, monkeypatch)
            assert len(denied) == 1 and not denied[0].exists()
            assert cache.stat().st_mode & 0o777 == 0o555
        else:
            with pytest.raises(upgrade.UpgradeError):
                upgrade.prepare_upgrade(community, **action())
            assert not (data / "index").exists() and not list(data.glob(".upgrade-*"))
    finally:
        # Backend error translation must not hide an attempted connection.
        assert not attempts
    assert snapshot(cache) == before and (data / DB).read_bytes() == original


@pytest.mark.parametrize("damage", [
    "unrelated", "binding", "signature", "fingerprint", "model-dimension", "no-model", "orphan-wal",
])
def test_disabled_refuses_incompatible_transfer(disabled, tmp_path, monkeypatch, backend, damage):
    data = tmp_path / "data"
    source = data / DB
    if damage in ("unrelated", "orphan-wal"):
        source.rename(tmp_path / DB)
    if damage == "orphan-wal":
        (data / (DB + "-wal")).write_bytes(b"unfinished")
    else:
        with closing(sqlite3.connect(source)) as db:
            if damage == "unrelated":
                db.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
            elif damage == "binding":
                db.executemany("INSERT INTO meta VALUES (?, ?)", zip(BINDING_KEYS, ("1", "default", "f" * 64)))
            elif damage == "signature":
                disabled["SEMANTIC_CHUNK_CHARS"] = "400"
            elif damage in ("fingerprint", "model-dimension"):
                resolve = upgrade._PersistedEmbeddingResource.resolve_embedding_compatibility
                changes = ({"embedding_fingerprint": "embedding-v1:" + "1" * 64}
                           if damage == "fingerprint" else {"dimensions": 3})
                monkeypatch.setattr(upgrade._PersistedEmbeddingResource, "resolve_embedding_compatibility",
                                    lambda self: replace(resolve(self), **changes))
            else:
                (data / "models").rename(tmp_path / "models")
            db.commit()
            assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]

    def snapshot():
        return {p: p.read_bytes() if p.is_file() else None for p in data.rglob("*")}

    before = snapshot()
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(disabled, **action())
    assert snapshot() == before and not backend.calls


def test_disabled_rechecks_staged_transfer_before_publication(disabled, tmp_path):
    data = tmp_path / "data"
    original = (data / DB).read_bytes()
    ticket = upgrade.prepare_upgrade(disabled, **action())
    with closing(sqlite3.connect(data / ticket.stage / "index" / DB)) as db:
        db.execute("DROP TABLE chunks")
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(disabled, ticket)
    assert not any((data / name).exists() for name in ticket.children)
    assert (data / DB).read_bytes() == original


@pytest.mark.parametrize(("existing", "cache"), [(True, True), (False, True), (False, False)])
def test_disabled_keeps_index_optional_and_inactive(disabled, tmp_path, monkeypatch, backend, existing, cache):
    data = tmp_path / "data"
    source, target = data / DB, data / "index" / DB
    if existing:
        original, schema, signature, _ = stopped_index(source)
        rows = vectors(source)
    else:
        source.rename(tmp_path / DB)
    if not cache:
        (data / "models").rename(tmp_path / "models")

    temporary = semantic_resources.tempfile.TemporaryFile

    def deny_cache(*args, **kwargs):
        if kwargs.get("dir") and Path(kwargs["dir"]).name == "models":
            pytest.fail("disabled indexing does not need a writable cache")
        return temporary(*args, **kwargs)

    monkeypatch.setattr(semantic_resources.tempfile, "TemporaryFile", deny_cache)
    _, handoff = commit(disabled, action(), monkeypatch)
    assert json.loads(handoff.environment["KNOWLEDGE_SPACES_JSON"])["spaces"][0]["indexing"] == "disabled"
    with connect() as client:
        runtime = client.app.state.space_runtime
        assert runtime.scheduler is runtime.resource is None
        assert client.get(REST, headers=auth(KEYS[0])).json()["content"].encode() == NOTE
    assert not backend.calls
    if existing:
        assert source.read_bytes() == original and vectors(target) == rows
        assert stopped_index(target)[1:3] == (schema, signature)
    else:
        assert not source.exists()
        assert {p.name for p in target.parent.iterdir()} == ({"models"} if cache else set())
