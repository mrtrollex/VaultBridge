import os
import shutil
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier, Event, Lock

import pytest
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.core.config import Settings
from app.main import create_app
from app.services import account_state
from app.services.account_state import (
    PROOF_LIFETIME,
    SESSION_LIFETIMES,
    AccountError,
    AccountStore,
    _digest,
)
from app.ui.account import _session_csrf
from tests.storage_confirmation import confirmed_settings
from tests.test_public_space_composition import backend  # noqa: F401

ORIGIN = "https://vaultbridge.example.test"
ROOT = "/ui/account/api/"
MARKER = {"X-VaultBridge-Account-Request": "1"}
POST = {"Origin": ORIGIN, **MARKER}
PASSWORD = "disposable example passphrase"
NEW = "changed disposable passphrase"
USER = "administrator"


@pytest.fixture
def settings(tmp_path):
    for name in ("vault", "index", "state", "guard"):
        (tmp_path / name).mkdir()
    (tmp_path / "vault" / "Example.md").write_text("# Example", encoding="utf-8")
    return confirmed_settings(Settings(
        vault_path=tmp_path / "vault", semantic_data_path=tmp_path / "index",
        app_state_path=tmp_path / "state", app_state_guard_path=tmp_path / "guard",
        account_https_origin=ORIGIN, api_key="fixture-machine-current", previous_api_key="fixture-machine-prior",
        rate_limit_enabled=False, mcp_http_enabled=True, mcp_http_allowed_hosts=("vaultbridge.example.test",),
        semantic_model="e6-test",
    ), tmp_path / "storage.json")


def setup_data(proof):
    return {"proof": proof, "username": USER, "password": PASSWORD}


def login_data(**overrides):
    return {"username": USER, "password": PASSWORD, "remember": False, **overrides}


def client_for(settings):
    return TestClient(create_app(settings=settings), base_url=ORIGIN)


def status(client):
    response = client.get(ROOT + "status", headers=MARKER)
    assert response.headers["cache-control"] == "no-store"
    return response.json()


def post(client, action, data, csrf=None):
    headers = POST if csrf is None else {**POST, "X-VaultBridge-Account-CSRF": csrf}
    return client.post(ROOT + action, json=data, headers=headers)


def claim(store, proof):
    store.claim(proof, USER, PASSWORD.encode())


def sign_in(store, *, remember=False):
    return store.login(USER, PASSWORD.encode(), remember, None, store.status(None)["csrf"])[0]


@pytest.mark.parametrize("mode", ["fresh", "upgrade"])
def test_explicit_initialization_and_claim_exactly_once(settings, mode):
    store = AccountStore(settings)
    client = client_for(settings)
    assert status(client) == {"detail": "state_unavailable"}
    assert not store.database.exists()
    with pytest.raises(AccountError, match="state_unavailable"):
        store.issue_proof()
    proof = store.issue_proof(mode)
    assert status(client) == {"phase": "setup"}
    old_proof, proof = proof, store.issue_proof()
    assert post(client, "setup", setup_data(old_proof)).status_code == 403
    assert post(client, "setup", setup_data(proof)).status_code == 200
    assert post(client, "setup", setup_data(proof)).status_code == 409
    with pytest.raises(AccountError, match="already_claimed"):
        store.issue_proof()
    with pytest.raises(AccountError, match="already_initialized"):
        store.issue_proof(mode)
    with sqlite3.connect(store.database) as db:
        assert db.execute("SELECT mode, proof, proof_until FROM installation").fetchone() == (mode, None, None)
        assert db.execute("SELECT count(*) FROM administrator").fetchone() == (1,)


def test_claim_checks_expiry_and_concurrent_commit(settings, monkeypatch):
    now = [1000]
    store = AccountStore(settings, clock=lambda: now[0])
    proof = store.issue_proof("fresh")
    now[0] += PROOF_LIFETIME
    with pytest.raises(AccountError, match="invalid_setup_proof"):
        claim(store, proof)
    proof = store.issue_proof()
    original = account_state._verifier

    def expires_during_hash(password):
        now[0] += PROOF_LIFETIME
        return original(password)

    with monkeypatch.context() as patch:
        patch.setattr(account_state, "_verifier", expires_during_hash)
        with pytest.raises(AccountError, match="invalid_setup_proof"):
            claim(store, proof)
    proof = store.issue_proof()
    both_hashing = Barrier(2)

    def synchronized(password):
        both_hashing.wait(5)
        return original(password)

    def attempt():
        try:
            claim(store, proof)
        except AccountError as error:
            return error.code
        return "claimed"

    monkeypatch.setattr(account_state, "_verifier", synchronized)
    with ThreadPoolExecutor(2) as executor:
        assert sorted(executor.map(lambda _: attempt(), range(2))) == ["already_claimed", "claimed"]


@pytest.mark.parametrize("remember", [False, True])
def test_expiration_on_both_server_clocks(settings, remember):
    now = [1000]
    store = AccountStore(settings, clock=lambda: now[0])
    claim(store, store.issue_proof("fresh"))
    idle, absolute = SESSION_LIFETIMES[remember]
    unused = _digest(sign_in(store, remember=remember))
    active = _digest(sign_in(store, remember=remember))
    assert store.status(active)["expires_in"] == idle
    # Keep one session active through every idle interval.
    for offset in range(idle // 2, absolute, idle // 2):
        now[0] = 1000 + offset
        assert store.status(active)["expires_in"] == min(idle, absolute - offset)
    assert store.status(unused)["phase"] == "login"
    now[0] = 1000 + absolute
    assert store.status(active)["phase"] == "login"


def test_restart_logout_change_recovery_and_digest_only(settings):
    store = AccountStore(settings)
    claim(store, store.issue_proof("upgrade"))
    client = client_for(settings)
    first = status(client)["csrf"]
    assert post(client, "login", login_data(password="wrong"), first).status_code == 401
    assert post(client, "login", login_data(username="another"), first).status_code == 401
    response = post(client, "login", login_data(remember=True), first)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie and "Path=/" in cookie
    assert "Domain=" not in cookie and "Max-Age=2592000" in cookie
    name, token = cookie.split(";", 1)[0].split("=", 1)
    assert name == "__Host-vaultbridge-admin"
    with sqlite3.connect(store.database) as db:
        assert db.execute("SELECT digest FROM session").fetchall() == [(_digest(token),)]
    assert token.encode() not in store.database.read_bytes()
    assert PASSWORD.encode() not in store.database.read_bytes()
    restarted = client_for(settings)
    restarted.cookies.set(name, token, domain="vaultbridge.example.test", path="/")
    csrf = status(restarted)["csrf"]
    assert status(restarted)["username"] == USER
    assert post(restarted, "logout", {}, "0" * 64).status_code == 401
    assert post(restarted, "password", {"current": "wrong", "password": NEW}, csrf).status_code == 401
    other = _digest(sign_in(store))
    assert post(restarted, "password", {"current": PASSWORD, "password": NEW}, csrf).status_code == 200
    assert status(restarted)["phase"] == store.status(other)["phase"] == "login"
    response = post(restarted, "login", login_data(password=NEW), status(restarted)["csrf"])
    assert response.status_code == 200 and "Max-Age=" not in response.headers["set-cookie"]
    new_csrf = status(restarted)["csrf"]
    assert post(restarted, "logout", {}, csrf).status_code == 401
    logged_out = post(restarted, "logout", {}, new_csrf)
    assert logged_out.status_code == 200 and "set-cookie" not in logged_out.headers
    assert status(restarted)["phase"] == "login"
    assert post(restarted, "login", login_data(password=NEW), status(restarted)["csrf"]).status_code == 200
    store.recover(PASSWORD.encode(), "recovered")
    assert status(restarted)["phase"] == "login"
    assert post(restarted, "login", login_data(username="recovered"), status(restarted)["csrf"]).status_code == 200


@pytest.mark.parametrize("replace", [False, True])
def test_restore_refuses_old_authority_and_requires_local_recovery(settings, tmp_path, replace):
    store = AccountStore(settings)
    claim(store, store.issue_proof("upgrade"))
    digest = _digest(sign_in(store, remember=True))
    backup = tmp_path / "backup.sqlite3"
    shutil.copyfile(store.database, backup)
    if replace:
        # Even a byte-identical copy cannot reuse the original file's continuity record.
        backup.replace(store.database)
    else:
        store.logout(digest)
        shutil.copyfile(backup, store.database)
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(digest)
    store.recover(NEW.encode())
    assert store.status(digest)["phase"] == "login"


@pytest.mark.parametrize("journal_mode", ["delete", "wal"])
def test_stopped_restore_preserves_sqlite_file_set_and_revokes_sessions(settings, tmp_path, journal_mode):
    store = AccountStore(settings)
    claim(store, store.issue_proof("upgrade"))
    saved_session = _digest(sign_in(store, remember=True))
    backup = tmp_path / "verified.sqlite3"
    shutil.copyfile(store.database, backup)
    with closing(sqlite3.connect(backup.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
        assert db.execute("PRAGMA journal_mode").fetchone() == ("delete",)
        assert db.execute("SELECT digest FROM session").fetchall() == [(saved_session,)]

    live_session = _digest(sign_in(store, remember=True))
    continuity = store.guard.read_bytes()
    # Leave real SQLite sidecars behind by exiting without closing the writer.
    # Spill an uncommitted DELETE-mode transaction and commit a WAL transaction.
    writer = """
import os
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1])
mode = sys.argv[2]
assert db.execute(f"PRAGMA journal_mode={mode}").fetchone() == (mode,)
db.execute("PRAGMA cache_size=1")
db.execute("PRAGMA wal_autocheckpoint=0")
db.execute("BEGIN IMMEDIATE")
db.execute("UPDATE administrator SET username = 'interrupted'")
db.execute("CREATE TABLE fixture (value BLOB)")
db.executemany("INSERT INTO fixture VALUES (zeroblob(8192))", [()] * 12)
if mode == "wal":
    db.commit()
os._exit(0)
"""
    subprocess.run([sys.executable, "-c", writer, str(store.database), journal_mode], timeout=15, check=True)
    live_paths = [store.database.with_name(store.database.name + suffix) for suffix in ("", "-journal", "-wal", "-shm")]
    existing = {path: path.read_bytes() for path in live_paths if path.exists()}
    if journal_mode == "delete":
        assert set(existing) == {live_paths[0], live_paths[1]}
        assert existing[live_paths[1]].startswith(bytes.fromhex("d9d505f920a163d7"))
    else:
        assert set(existing) == {live_paths[0], live_paths[2], live_paths[3]}

    preserved = tmp_path / "preserved"
    preserved.mkdir()
    for path in existing:
        path.replace(preserved / path.name)
    assert {path.name: data for path, data in existing.items()} == {
        path.name: path.read_bytes() for path in preserved.iterdir()
    }
    assert not any(path.exists() for path in live_paths)
    shutil.copyfile(backup, store.database)
    assert store.guard.read_bytes() == continuity
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(saved_session)
    store.recover(NEW.encode())
    assert store.guard.read_bytes() != continuity
    for digest in (saved_session, live_session):
        assert store.status(digest)["phase"] == "login"
    challenge = store.status(None)["csrf"]
    with pytest.raises(AccountError, match="invalid_credentials"):
        store.login(USER, PASSWORD.encode(), False, None, challenge)
    token, _ = store.login(USER, NEW.encode(), False, None, challenge)
    assert store.status(_digest(token))["phase"] == "account"


def test_missing_corrupt_or_overlapping_state_fails_closed(settings):
    store = AccountStore(settings)
    claim(store, store.issue_proof("fresh"))
    continuity = store.guard.read_bytes()
    store.guard.unlink()
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(None)
    with pytest.raises(AccountError, match="configuration_continuity_unavailable"):
        store.recover(NEW.encode())
    store.guard.write_bytes(continuity)
    store.recover(NEW.encode())
    store.database.write_bytes(b"invalid sqlite")
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(None)
    store.database.unlink()
    with pytest.raises(AccountError, match="already_initialized"):
        store.issue_proof("fresh")
    unsafe = AccountStore(settings.model_copy(update={"app_state_path": settings.vault_path}))
    with pytest.raises(AccountError, match="state_unavailable"):
        unsafe.issue_proof("fresh")


def test_state_files_reject_hard_links_and_guard_commit_failure(settings, tmp_path, monkeypatch):
    store = AccountStore(settings)
    proof = store.issue_proof("fresh")
    link = tmp_path / "linked-state"
    os.link(store.database, link)
    with pytest.raises(AccountError, match="state_unavailable"):
        claim(store, proof)
    link.unlink()
    claim(store, proof)
    digest = _digest(sign_in(store))
    replace = account_state._replace_guard

    def interrupted(source, destination):
        replace(source, destination)
        raise OSError("test interruption after the guard advanced")

    with monkeypatch.context() as patch:
        patch.setattr(account_state, "_replace_guard", interrupted)
        with pytest.raises(AccountError, match="state_unavailable"):
            store.logout(digest)
    with pytest.raises(AccountError, match="state_unavailable"):
        store.status(digest)
    store.recover(NEW.encode())
    assert store.status(digest)["phase"] == "login"


def test_only_trusted_transport_can_supply_https_scheme(settings):
    app = ProxyHeadersMiddleware(create_app(settings=settings), trusted_hosts=["127.0.0.1"])
    url = ORIGIN.replace("https:", "http:")
    headers = {**MARKER, "X-Forwarded-Proto": "https"}
    for peer, expected in (("192.0.2.1", 403), ("127.0.0.1", 503)):
        client = TestClient(app, base_url=url, client=(peer, 45000))
        assert client.get(ROOT + "status", headers=headers).status_code == expected


def test_cookie_does_not_authorize_legacy_browser_session_or_setup(settings):
    store = AccountStore(settings)
    claim(store, store.issue_proof("fresh"))
    client = client_for(settings)
    response = post(client, "login", login_data(), status(client)["csrf"])
    assert response.status_code == 200
    assert client.get("/ui/session").status_code == 401
    assert post(client, "setup", setup_data("x" * 43)).status_code == 409


def test_https_route_csrf_and_machine_auth_are_independent(settings, backend):  # noqa: F811
    store = AccountStore(settings)
    proof = store.issue_proof("upgrade")
    client = client_for(settings)
    path = ROOT + "status"
    for host in ("http://vaultbridge.example.test", "https://other.example.test", ORIGIN + ":444"):
        response = client.get(host + path, headers={**MARKER, "X-Forwarded-Proto": "https"})
        assert response.status_code == 403
    assert client.get(path, headers={**MARKER, "Origin": ORIGIN + ":444"}).status_code == 403
    assert client.get(path, headers={**MARKER, "Sec-Fetch-Site": "same-site"}).status_code == 403
    assert client.get(path + "/", headers=MARKER).status_code == 404
    assert client.get(ROOT + "login", headers=MARKER).status_code == 405
    assert client.get(path, headers={"Authorization": "Bearer fixture-machine-current"}).status_code == 403
    assert client.post(ROOT + "setup", json=setup_data(proof), headers=MARKER).status_code == 403
    assert client.post(ROOT + "setup", json=setup_data(proof),
                       headers={**POST, "Authorization": "Bearer fixture-machine-current"}).status_code == 403
    assert client.post(ROOT + "setup", json={"proof": "x" * 4200}, headers=POST).status_code == 413
    assert client.post(ROOT + "setup", content=[b"x" * 4000, b"x" * 100],
                       headers={**POST, "Content-Type": "application/json"}).status_code == 413
    assert client.post(ROOT + "setup", content=b'{"proof": "x", "proof": "y"}',
                       headers={**POST, "Content-Type": "application/json"}).status_code == 422
    assert client.post("/ui/session", json={"api_key": "fixture-machine-current"}).status_code == 200
    assert post(client, "setup", setup_data("x" * 43)).status_code == 403
    assert post(client, "setup", setup_data(proof)).status_code == 200
    assert post(client, "login", login_data(), status(client)["csrf"]).status_code == 200
    with client:
        assert client.get("/notes/list").status_code == 401
        assert client.post("/mcp").status_code == 401
        for secret in ("fixture-machine-current", "fixture-machine-prior"):
            headers = {"Authorization": f"Bearer {secret}"}
            assert client.get("/notes/list", headers=headers).status_code == 200
            assert client.post("/mcp", headers=headers).status_code != 401
        assert client.get("/notes/list", headers={"X-VaultBridge-UI-Request": "1"}).status_code == 200


def test_independent_throttling_and_bounded_concurrent_hashing(settings, monkeypatch):
    store = AccountStore(settings)
    proof = store.issue_proof("fresh")
    client = client_for(settings)
    for _ in range(6):
        assert post(client, "setup", setup_data("x" * 43)).status_code == 403
    assert post(client, "setup", setup_data(proof)).status_code == 429
    claim(store, proof)
    csrf = status(client)["csrf"]
    hashing, release = Barrier(3), Event()
    calls, lock = [], Lock()

    def hold_hash(password, salt):
        with lock:
            calls.append(1)
        if len(calls) <= 2:
            hashing.wait(5)
            assert release.wait(5)
        return bytes(32)

    def attempt():
        return post(client, "login", login_data(password="incorrect"), csrf).status_code

    monkeypatch.setattr(account_state, "_hash", hold_hash)
    with ThreadPoolExecutor(2) as executor:
        first = [executor.submit(attempt) for _ in range(2)]
        try:
            hashing.wait(5)
            assert attempt() == 429
            assert len(calls) == 2
        finally:
            release.set()
        assert [future.result() for future in first] == [401, 401]
    assert [attempt() for _ in range(9)] == [401] * 9
    assert attempt() == 429


def test_password_change_allowance_requires_a_live_session_and_csrf(settings, monkeypatch):
    now = [1000]
    store = AccountStore(settings, clock=lambda: now[0])
    claim(store, store.issue_proof("upgrade"))
    expired = sign_in(store)
    now[0] += 1
    active = sign_in(store)
    now[0] += SESSION_LIFETIMES[False][0] - 1
    monkeypatch.setattr("app.ui.account.AccountStore", lambda _: store)
    client = client_for(settings)
    expired_client = TestClient(client.app, base_url=ORIGIN)
    expired_client.cookies.set("__Host-vaultbridge-admin", expired, domain="vaultbridge.example.test", path="/")
    unknown_client = TestClient(client.app, base_url=ORIGIN)
    unknown = "x" * 43
    unknown_client.cookies.set("__Host-vaultbridge-admin", unknown, domain="vaultbridge.example.test", path="/")
    admin = TestClient(client.app, base_url=ORIGIN)
    admin.cookies.set("__Host-vaultbridge-admin", active, domain="vaultbridge.example.test", path="/")
    payload = {"current": "incorrect password", "password": NEW}

    for browser, csrf in (
        (client, None),
        (unknown_client, _session_csrf(unknown)),
        (expired_client, _session_csrf(expired)),
        (admin, "0" * 64),
    ):
        for _ in range(7):
            rejected = post(browser, "password", payload, csrf)
            assert rejected.status_code == 401
            assert rejected.json() == {"detail": "authentication_required"}

    csrf = _session_csrf(active)
    for _ in range(6):
        response = post(admin, "password", payload, csrf)
        assert response.status_code == 401
        assert response.json() == {"detail": "invalid_credentials"}
    response = post(admin, "password", payload, csrf)
    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0


def test_delayed_login_cannot_reopen_session_after_logout(settings, monkeypatch):
    store = AccountStore(settings)
    claim(store, store.issue_proof("fresh"))
    client = client_for(settings)
    challenge = status(client)["csrf"]
    entered, release = Event(), Event()
    original = account_state._matches

    def wait(password, account):
        entered.set()
        assert release.wait(5)
        return original(password, account)

    monkeypatch.setattr(account_state, "_matches", wait)
    with ThreadPoolExecutor(1) as executor:
        pending = executor.submit(post, client, "login", login_data(), challenge)
        try:
            assert entered.wait(5)
            monkeypatch.setattr(account_state, "_matches", original)
            new_token = _digest(sign_in(store))
            store.logout(new_token)
        finally:
            release.set()
        response = pending.result()
    assert response.status_code == 409 and "set-cookie" not in response.headers
