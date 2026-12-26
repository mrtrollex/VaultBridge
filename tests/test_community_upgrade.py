"""Disposable host action fixture for the Community catalog integration contract."""

import json
import sqlite3
import sys
from contextlib import closing
from dataclasses import asdict, replace

import pytest
from fastapi.testclient import TestClient

from app import community_upgrade as upgrade
from app.core import storage_identity
from app.core.config import Settings
from app.main import create_app
from app.services import account_state
from app.services.account_state import AccountError, AccountStore
from tests.storage_confirmation import confirmed_settings
from tests.test_community_dashboard import DB, KEYS, NOTE, REST, connect, ready, vectors
from tests.test_community_package import shipped_environment
from tests.test_local_account import MARKER, ORIGIN, POST, ROOT, claim, login_data, post, setup_data, status
from tests.test_mcp_http import auth
from tests.test_public_space_composition import backend as backend
from tests.test_v160_mcp_http import LINKS, READ, tool_calls
from tests.test_workspace_settings import change, import_config, view


def install(env, monkeypatch):
    for name in (*Settings.ENVIRONMENT_VARIABLES, "HF_HOME", "FORWARDED_ALLOW_IPS", "V160_STORAGE_IDENTITY_JSON"):
        if name in env:
            monkeypatch.setenv(name, env[name])
        else:
            monkeypatch.delenv(name, raising=False)


@pytest.fixture
def community(tmp_path, monkeypatch, backend):
    vault, data = tmp_path / "vault", tmp_path / "data"
    vault.mkdir()
    data.mkdir()
    (vault / "Orchard.md").write_bytes(NOTE)
    env = shipped_environment(monkeypatch)
    profile = json.loads(env["KNOWLEDGE_SPACES_JSON"])
    profile["spaces"][0].update(root=str(vault), semantic_data_path=str(data))
    env.update(VAULT_PATH=str(vault), SEMANTIC_DATA_PATH=str(data), HF_HOME=str(data / "huggingface"),
               KNOWLEDGE_SPACES_JSON=json.dumps(profile), SEMANTIC_MODEL="e6-test",
               API_KEY=KEYS[0], API_KEY_PREVIOUS=KEYS[1], MAX_NOTE_BYTES="65000")
    install(env, monkeypatch)
    # Seed the compatible default schema through production indexing with deterministic embeddings.
    seed = confirmed_settings(Settings.from_env(env), tmp_path / "seed.json")
    with TestClient(create_app(settings=seed), base_url=ORIGIN) as client:
        ready(client)
    assert backend.calls
    backend.calls.clear()
    vectors(data / DB)
    (data / "models").mkdir(exist_ok=True)
    (data / "models" / "fixture").write_bytes(b"synthetic model cache")

    def mounted(path, *, mount_root):
        info = storage_identity.ordinary_directory(path)
        if path == vault:
            return 1, ["linux-zfs", "0123456789abcdef", info.st_ino, 1, 0]
        return int(path.is_relative_to(data)) * 2, ["linux-filesystem", "a" * 32, 0, info.st_ino, 1, 0]

    monkeypatch.setattr(storage_identity, "_identity", mounted)
    monkeypatch.setattr(storage_identity, "DEFAULT_SECRET", tmp_path / "deployment-secret")
    monkeypatch.setattr(upgrade, "V160_MOUNTS", (vault, data))
    return env


def action(*, origin=ORIGIN):
    # The protected Edit App action binds the previewed mount identities to explicit consent.
    return dict(history="stopped-never-initialized", selection="upgrade-v1.6.0-to-split",
                approved_mounts=upgrade.inspect_mounts(), origin=origin, peer="192.0.2.8")


def commit(env, form, monkeypatch):
    ticket = upgrade.prepare_upgrade(env, **form)
    # A host stores this record independently, before the first destination becomes visible.
    record = json.dumps(asdict(ticket))
    assert not any(key in record for key in KEYS)
    ticket = upgrade.PendingUpgrade(**json.loads(record))
    handoff = upgrade.complete_upgrade(env, ticket)
    assert handoff.wizard == form["origin"] + "/ui/account/?open=upgrade"
    assert handoff.proof.get_secret_value() not in repr(handoff) + record + repr(handoff.environment)
    install(handoff.environment, monkeypatch)
    return ticket, handoff


def test_community_upgrade(community, tmp_path, monkeypatch, backend):
    data = tmp_path / "data"
    original = (data / DB).read_bytes()
    rows = vectors(data / DB)
    with connect() as client:
        assert [client.get(path).status_code for path in (
            "/health/live", "/health/ready", "/ui/", "/ui/account/")] == [200, 503, 404, 404]
        assert client.get(REST, headers=auth(KEYS[0])).status_code == 503
    form = action()
    ticket, handoff = commit(community, form, monkeypatch)
    env, proof = handoff.environment, handoff.proof.get_secret_value()
    assert proof not in repr(ticket) + repr(env)
    assert env["FORWARDED_ALLOW_IPS"] == form["peer"]
    assert {k: env[k] for k in community if k != "KNOWLEDGE_SPACES_JSON"} == {
        k: v for k, v in community.items() if k != "KNOWLEDGE_SPACES_JSON"}
    profile = json.loads(community["KNOWLEDGE_SPACES_JSON"])
    profile["spaces"][0]["semantic_data_path"] = str(data / "index")
    assert json.loads(env["KNOWLEDGE_SPACES_JSON"]) == profile
    cache = data / "models" / "fixture"
    copied = data / "index" / "models" / "fixture"
    assert copied.read_bytes() == cache.read_bytes() and not copied.samefile(cache)
    with connect() as client:
        ready(client)
        assert client.get("http://vaultbridge.example.test/ui/account/").status_code == 403
        assert client.get("https://other.example.test/ui/account/").status_code == 403
        assert status(client) == {"phase": "setup"}
        assert client.get(ROOT + "configuration", headers=MARKER).status_code == 401
        assert client.post(ROOT + "setup", headers=POST | auth(KEYS[0]), json=setup_data(proof)).status_code == 403
        assert post(client, "setup", setup_data(KEYS[1])).status_code == 403
        assert post(client, "setup", setup_data(proof)).status_code == 200
        assert post(client, "setup", setup_data(proof)).status_code == 409
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        assert client.get(REST).status_code == 401
        before = view(client)
        assert before["baseline_fixed"] and before["baseline"] == "v1.6.0" and before["mode"] == "upgrade"
        assert before["validation"] == {"default": "available"}
        for key in ("capabilities", "dialects"):
            profile["spaces"][0][key].sort()
        assert before["preview"]["spaces"] == profile["spaces"]
        assert import_config(client)["active"] is None
        cookies = client.cookies
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    for restart in range(3):
        with connect() as client:
            client.cookies.update(cookies)
            ready(client)
            if not restart:
                assert not view(client)["queued"]
                assert change(client, "activate")["queued"]
            else:
                assert view(client)["active"]["number"] == 1
            for key in KEYS:
                payload = {"path": "Orchard.md", "content": "blocked"}
                assert client.post("/notes/append", json=payload, headers=auth(key)).status_code == 403
                denied = auth(key) | {"Origin": "https://other.example.test"}
                assert client.post("/mcp", headers=denied, json={}).status_code == 403
                other = auth(key) | {"Host": "other.example.test"}
                assert client.post("/mcp", headers=other, json={}).status_code == 421
            assert not backend.calls
            for invoke in tool_calls(client, READ + LINKS):
                related = invoke("related_notes", {"text": "winter pruning"})
                assert [item["path"] for item in related["results"]] == ["Orchard.md"]
                invoke("read_notes", {"paths": ["Orchard.md"]}, error="unsupported_capability")
        assert vectors(data / "index" / DB) == rows
        assert backend.calls == [("winter pruning",)] * 4  # Queries only. The note was never re-embedded.
        backend.calls.clear()
    assert (data / DB).read_bytes() == original and (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE
    # Roll back the *settings* and re-open the untouched source with the old binding.
    install(community, monkeypatch)
    rollback = confirmed_settings(Settings.from_env(community), tmp_path / "rollback.json")
    with TestClient(create_app(settings=rollback), base_url=ORIGIN) as client:
        ready(client)
    assert vectors(data / DB) == rows and not backend.calls


def test_trust_inputs_required(community, tmp_path):
    form = action()
    data = tmp_path / "data"
    contents = set(data.iterdir())
    for invalid in ({"history": None}, {"history": "initialized"},
                    {"selection": "fresh"}, {"selection": ""}, {"approved_mounts": None},
                    {"origin": "http://example.test"}, {"origin": ORIGIN + "/ui/"},
                    {"peer": ""}, {"peer": "*"}, {"peer": "192.0.2.0/24"}):
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(community, **(form | invalid))
    spaces = json.loads(community["KNOWLEDGE_SPACES_JSON"])["spaces"]
    for invalid in ({"STORAGE_IDENTITY_FILE": ""}, {"V160_STORAGE_IDENTITY_JSON": ""},
                    {"APP_STATE_PATH": str(data)}, {"VAULTBRIDGE_DATA_LAYOUT": "split"},
                    {"FORWARDED_ALLOW_IPS": "192.0.2.99"}, {"KNOWLEDGE_SPACES_JSON": "invalid"},
                    {"KNOWLEDGE_SPACES_JSON": json.dumps({"version": 1, "spaces": [
                        *spaces, dict(spaces[0], space_id="other")]})}):
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(community | invalid, **form)
    assert set(data.iterdir()) == contents


@pytest.mark.parametrize("field", ["hosts", "origins"])
@pytest.mark.parametrize("count", [32, 33])
def test_import_mcp_limits_before_publication(community, tmp_path, monkeypatch, field, count):
    name = "MCP_HTTP_ALLOWED_" + field.upper()
    prefix = "https://" if field == "origins" else ""
    rules = [community[name], *(f"{prefix}client-{i}.example.test" for i in range(1, count))]
    community[name] = ",".join(rules)
    original = community.copy()
    data = tmp_path / "data"
    contents = set(data.iterdir())
    if count == 33:
        with pytest.raises(upgrade.UpgradeError, match="32"):
            upgrade.prepare_upgrade(community, **action())
        assert set(data.iterdir()) == contents
    else:
        _, handoff = commit(community, action(), monkeypatch)
        assert handoff.environment[name] == original[name]
        with connect() as client:
            ready(client)
            assert post(client, "setup", setup_data(handoff.proof.get_secret_value())).status_code == 200
            assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
            assert view(client)["preview"][field] == rules
            assert import_config(client)["saved"][field] == rules
            assert change(client, "activate")["queued"]
            cookies = client.cookies
        with connect() as client:
            client.cookies.update(cookies)
            ready(client)
            assert view(client)["active"][field] == rules
    assert community == original


@pytest.mark.parametrize("damage", ["signature", "missing", "corrupt", "-wal", "-shm", "-journal", "linked", "target"])
def test_preserve_unsafe_index(community, tmp_path, damage, backend):
    data = tmp_path / "data"
    path = data / DB
    if damage == "signature":
        community["SEMANTIC_CHUNK_CHARS"] = "400"
    elif damage == "missing":
        path.unlink()
    elif damage == "corrupt":
        path.write_bytes(b"not an index")
    elif damage == "linked":
        (tmp_path / "alias").hardlink_to(path)
    elif damage == "target":
        (data / "index").mkdir()
    else:
        (data / (DB + damage)).write_bytes(b"unfinished")
    before = {p: p.read_bytes() if p.is_file() else None for p in data.iterdir()}
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **action())
    assert {p: p.read_bytes() if p.is_file() else None for p in data.iterdir()} == before
    assert not backend.calls


def test_interrupted_preparation_blocks_more_copies(community, monkeypatch, tmp_path):
    data = tmp_path / "data"
    unrelated = data / ".upgrade-archive"
    unrelated.mkdir()
    (unrelated / "keep").write_bytes(b"unrelated")
    original = (data / DB).read_bytes()
    cache = data / "models" / "fixture"
    cache.write_bytes(b"synthetic cache" * 65536)
    form = action()
    copy = upgrade.shutil.copytree

    def interrupt(*args, **kwargs):
        copy(*args, **kwargs)
        raise InterruptedError

    with monkeypatch.context() as patch:
        patch.setattr(upgrade.shutil, "copytree", interrupt)
        # A stopped process cannot run the in-process scratch cleanup.
        patch.setattr(upgrade.shutil, "rmtree", lambda path: None)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(community, **form)
    stage, = set(data.glob(".upgrade-*")) - {unrelated}
    assert (stage / "index" / DB).stat().st_size
    assert (stage / "index" / "models" / "fixture").read_bytes() == cache.read_bytes()

    def snapshot():
        return {p: p.read_bytes() if p.is_file() else None for p in data.rglob("*")}

    before = snapshot()
    monkeypatch.setattr(upgrade, "_backup", lambda *a, **kw: pytest.fail("another database copy started"))
    for _ in range(3):
        with pytest.raises(upgrade.UpgradeError, match="ticket"):
            upgrade.prepare_upgrade(community, **form)
        assert snapshot() == before
    assert (unrelated / "keep").read_bytes() == b"unrelated"
    assert (data / DB).read_bytes() == original and (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE


def test_resume_publication_without_reinitializing(community, monkeypatch, tmp_path):
    form = action()
    ticket = upgrade.prepare_upgrade(community, **form)
    data = tmp_path / "data"
    publish = upgrade._publish

    def interrupt(source, target):
        publish(source, target)
        if target.name == "continuity":
            raise InterruptedError

    with monkeypatch.context() as patch:
        patch.setattr(upgrade, "_publish", interrupt)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community, ticket)
    assert not (data / "state").exists()
    guard = data / "continuity" / "account-continuity.json"
    assert guard.exists()
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **form)
    for drift in ({"MCP_WRITE_ENABLED": "true"}, {"API_KEY_PREVIOUS": ""}):
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community | drift, ticket)
    first = upgrade.complete_upgrade(community, ticket)
    store = AccountStore(Settings.from_env(first.environment))
    identity = store.database.stat().st_ino
    replacement = upgrade.complete_upgrade(community, ticket)
    assert identity == store.database.stat().st_ino
    install(replacement.environment, monkeypatch)
    with connect() as client:
        assert post(client, "setup", setup_data(first.proof.get_secret_value())).status_code == 403
        assert post(client, "setup", setup_data(replacement.proof.get_secret_value())).status_code == 200


@pytest.mark.parametrize("boundary", ["guard", "commit"])
def test_resume_interrupted_proof(community, monkeypatch, tmp_path, boundary):
    ticket = upgrade.prepare_upgrade(community, **action())
    record = json.dumps(asdict(ticket))
    data = tmp_path / "data"
    stage = data / ticket.stage
    env, settings = upgrade._environment(community, ticket.origin, ticket.peer, data)
    store = AccountStore(settings)
    initial = stage / "state" / store.database.name
    identity = initial.stat().st_ino

    def epoch(path):
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            return db.execute("SELECT epoch FROM installation").fetchone()[0]

    previous = epoch(initial)
    replace_guard = account_state._replace_guard
    connect_db = sqlite3.connect
    digest = account_state._digest
    issued = []

    def capture(token):
        issued.append(token)
        return digest(token)

    def interrupt(source, destination):
        replace_guard(source, destination)
        assert destination == store.guard and not stage.exists()
        if boundary == "guard":
            raise InterruptedError

    class InterruptedConnection(sqlite3.Connection):
        def commit(self):
            super().commit()
            raise InterruptedError

    def open_db(path, *args, **kwargs):
        if str(path).startswith(store.database.as_uri() + "?"):
            kwargs["factory"] = InterruptedConnection
        return connect_db(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(account_state, "_digest", capture)
        patch.setattr(account_state, "_replace_guard", interrupt)
        patch.setattr(sqlite3, "connect", open_db)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community, ticket)
    assert not stage.exists() and store.guard.exists()
    assert (epoch(store.database) == previous) == (boundary == "guard")
    lost, = issued
    assert lost not in record + repr(env) + store.guard.read_text(encoding="ascii")
    with pytest.raises(AccountError, match="state_unavailable"):
        AccountStore(settings).issue_proof()
    with pytest.raises(AccountError, match="state_unavailable"):
        claim(AccountStore(settings), lost)
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, replace(ticket, stage=".upgrade-" + "0" * 32))
    ticket = upgrade.PendingUpgrade(**json.loads(record))
    first = upgrade.complete_upgrade(community, ticket)
    final = upgrade.complete_upgrade(community, ticket)
    store = AccountStore(Settings.from_env(final.environment))
    assert store.database.stat().st_ino == identity
    for stale in (lost, first.proof.get_secret_value()):
        with pytest.raises(AccountError, match="invalid_setup_proof"):
            claim(store, stale)
    expired = AccountStore(settings, clock=lambda: store.clock() + account_state.PROOF_LIFETIME)
    with pytest.raises(AccountError, match="invalid_setup_proof"):
        claim(expired, final.proof.get_secret_value())
    claim(store, final.proof.get_secret_value())
    with pytest.raises(AccountError, match="already_claimed"):
        claim(store, final.proof.get_secret_value())
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)


@pytest.mark.parametrize("boundary", ["guard", "commit", "renewed"])
def test_resume_interrupted_administrator_claim(community, tmp_path, monkeypatch, backend, boundary):
    data = tmp_path / "data"
    original = (data / DB).read_bytes()
    rows = vectors(data / DB)
    ticket, handoff = commit(community, action(), monkeypatch)
    store = AccountStore(Settings.from_env(handoff.environment))
    proof = handoff.proof.get_secret_value()
    receipt = (data / "operator" / "storage.json").read_bytes()
    if boundary == "renewed":
        proof = store.issue_proof()
    before = store.database.read_bytes()
    replace_guard = account_state._replace_guard
    connect_db = sqlite3.connect
    interrupted = []

    def interrupt(source, destination):
        replace_guard(source, destination)
        assert destination == store.guard
        interrupted.append(boundary)
        raise InterruptedError

    class InterruptedConnection(sqlite3.Connection):
        def commit(self):
            super().commit()
            if self.total_changes:
                interrupted.append("commit")
                raise InterruptedError

    def open_db(path, *args, **kwargs):
        if str(path).startswith(store.database.as_uri() + "?"):
            kwargs["factory"] = InterruptedConnection
        return connect_db(path, *args, **kwargs)

    with connect() as client:
        ready(client)
        assert status(client) == {"phase": "setup"}
        with monkeypatch.context() as patch:
            if boundary != "commit":
                patch.setattr(account_state, "_replace_guard", interrupt)
            else:
                patch.setattr(sqlite3, "connect", open_db)
            assert post(client, "setup", setup_data(proof)).status_code == 503
    assert interrupted == [boundary]
    assert proof not in store.guard.read_text(encoding="ascii")
    with closing(sqlite3.connect(store.database.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert db.execute("SELECT count(*) FROM administrator").fetchone() == (int(boundary == "commit"),)
        assert db.execute("SELECT proof IS NULL FROM installation").fetchone() == (int(boundary == "commit"),)
        assert json.loads(db.execute("SELECT document FROM managed_configuration").fetchone()[0]) == {
            "baseline": "v1.6.0",
        }

    if boundary != "commit":
        pending = store.guard.read_bytes()
        with connect() as client:
            assert status(client) == {"detail": "state_unavailable"}
            assert client.get("/health/live").status_code == 200
            assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503
            assert post(client, "setup", setup_data(proof)).status_code == 503
        with pytest.raises(AccountError, match="state_unavailable"):
            store.issue_proof()
        with pytest.raises(upgrade.UpgradeError):
            upgrade.complete_upgrade(community, replace(ticket, stage=".upgrade-" + "0" * 32))
        assert store.guard.read_bytes() == pending
        if boundary == "guard":
            # Neither changed bindings nor the wrong SQLite generation can authorize a retry.
            guard = store._guard_value()
            for field, value in ((2, []), (3, "f" * 64), (4, "A" * 43), (5, guard[4])):
                damaged = guard.copy()
                damaged[field] = value
                store._write_guard(damaged)
                with pytest.raises(upgrade.UpgradeError):
                    upgrade.complete_upgrade(community, ticket)
                assert store._guard_value() == damaged
            store._write_guard(guard)
        record = json.dumps(asdict(ticket))
        resumed = upgrade.complete_upgrade(community, upgrade.PendingUpgrade(**json.loads(record)))
        assert resumed.environment == handoff.environment
        with connect() as client:
            assert status(client) == {"phase": "setup"}
            assert post(client, "setup", setup_data(proof)).status_code == 403
            assert post(client, "setup", setup_data(resumed.proof.get_secret_value())).status_code == 200

    with connect() as client:
        ready(client)
        assert status(client)["phase"] == "login"
        assert post(client, "setup", setup_data(proof)).status_code == 409
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        assert view(client)["baseline_fixed"] and view(client)["baseline"] == "v1.6.0"
        assert import_config(client)["saved"]["number"] == 1
        assert change(client, "activate")["queued"]
    with connect() as client:
        ready(client)
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        assert view(client)["active"]["number"] == 1
    assert store._checked_database() == ticket.account_identity
    assert (data / "operator" / "storage.json").read_bytes() == receipt
    assert (data / DB).read_bytes() == original and vectors(data / "index" / DB) == rows
    assert (tmp_path / "vault" / "Orchard.md").read_bytes() == NOTE and not backend.calls
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    # Restoring the pre-claim SQLite generation in place must not restore setup authority.
    store.database.write_bytes(before)
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(None)
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)


@pytest.mark.parametrize("damage", ["epoch", "guard", "different_store"])
def test_retry_refuses_unrelated_continuity(community, monkeypatch, tmp_path, damage):
    ticket, handoff = commit(community, action(), monkeypatch)
    settings = Settings.from_env(handoff.environment)
    store = AccountStore(settings)
    if damage == "epoch":
        with closing(sqlite3.connect(store.database)) as db, db:
            db.execute("UPDATE installation SET epoch = ?", ("A" * 43,))
    elif damage == "guard":
        guard = store._guard_value()
        guard[1] = "B" * 43
        store._write_guard(guard)
    else:
        store.database.rename(tmp_path / "original.sqlite3")
        store.guard.rename(tmp_path / "original.json")
        AccountStore(settings).issue_proof("upgrade", baseline="v1.6.0")
    original = store.database.read_bytes(), store.guard.read_bytes()
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    assert (store.database.read_bytes(), store.guard.read_bytes()) == original


@pytest.mark.parametrize("lost", ["vault", "data", "data/index", "data/state/application.sqlite3",
                                  "data/continuity/account-continuity.json", "data/operator/storage.json"])
def test_restart_does_not_replace_lost_storage(community, tmp_path, monkeypatch, lost):
    form = action()
    ticket, _ = commit(community, form, monkeypatch)
    path = tmp_path / lost
    path.rename(tmp_path / "original")
    if not path.suffix:
        path.mkdir()
    with connect() as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == client.get(REST, headers=auth(KEYS[0])).status_code == 503
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **form)
    assert not list(path.iterdir()) if not path.suffix else not path.exists()


def test_changed_mount_before_consent_and_destination_collision(community, tmp_path):
    form = action()
    data = tmp_path / "data"
    vault = tmp_path / "vault"
    vault.rename(tmp_path / "original")
    vault.mkdir()
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **form)
    assert not list(vault.iterdir())
    vault.rmdir()
    (tmp_path / "original").rename(vault)
    ticket = upgrade.prepare_upgrade(community, **form)
    (data / "index").mkdir()
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    assert not list((data / "index").iterdir()) and not (data / "state").exists()


def test_lost_state_never_reinitialized_after_all_children_are_gone(community, tmp_path, monkeypatch):
    ticket, _ = commit(community, action(), monkeypatch)
    data = tmp_path / "data"
    for child in ("index", "state", "operator", "continuity"):
        (data / child).rename(tmp_path / child)
    remaining = set(data.iterdir())
    with connect() as client:
        assert status(client) == {"detail": "state_unavailable"}
        assert client.get("/health/ready").status_code == 503
    with pytest.raises(upgrade.UpgradeError):
        upgrade.complete_upgrade(community, ticket)
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **(action() | {"history": "initialized"}))
    assert set(data.iterdir()) == remaining


def test_cache_alias_and_changed_approval(community, tmp_path, monkeypatch):
    form = action()
    data = tmp_path / "data"
    (data / "models" / "alias").hardlink_to(tmp_path / "vault" / "Orchard.md")
    with pytest.raises(upgrade.UpgradeError):
        upgrade.prepare_upgrade(community, **form)
    (data / "models" / "alias").unlink()
    if sys.platform == "linux":
        link = data / "models" / "snapshot"
        link.symlink_to("../../vault/Orchard.md")
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(community, **form)
        link.unlink()
        link.symlink_to("fixture")
    with monkeypatch.context() as patch:
        patch.setattr(upgrade, "directory_writable", lambda path: path == data)
        with pytest.raises(upgrade.UpgradeError):
            upgrade.prepare_upgrade(community, **form)
    assert not (data / "index").exists()
    assert not list(data.glob(".upgrade-*"))
    commit(community, form, monkeypatch)
    if sys.platform == "linux":
        copied = data / "index" / "models" / "snapshot"
        assert copied.resolve() == copied.parent / "fixture"
        assert not copied.samefile(data / "models" / "fixture")


def test_legacy_write_grants_and_disabled_mcp_stay_separate(community, monkeypatch):
    definition = json.loads(community["KNOWLEDGE_SPACES_JSON"])
    definition["spaces"][0]["write"] = "allow"
    community.update(KNOWLEDGE_SPACES_JSON=json.dumps(definition), MCP_HTTP_ENABLED="false")
    _, handoff = commit(community, action(), monkeypatch)
    with connect() as client:
        assert post(client, "setup", setup_data(handoff.proof.get_secret_value())).status_code == 200
        assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
        import_config(client)
        change(client, "activate")
    with connect() as client:
        for key in KEYS:
            payload = {"path": "Orchard.md", "content": "permitted"}
            assert client.post("/notes/append", json=payload, headers=auth(key)).status_code == 200
            denied = {"title": "Blocked", "content": "x"}
            response = client.post("/notes", json=denied, headers=auth(key))
            assert response.status_code == 409 and response.json() == {"detail": "capability_unavailable"}
            assert client.post("/mcp", headers=auth(key)).status_code == 404
