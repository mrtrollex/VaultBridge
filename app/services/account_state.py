"""Durable local administrator and session state. The browser never creates a store."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path

from app.core.storage_identity import (
    file_birth_identity,
    linux_storage_locations,
    ordinary_directory,
    ordinary_file,
)

HASH_VERSION = 1
HASH_ROUNDS = 600_000
PROOF_LIFETIME = 10 * 60
SESSION_LIMIT = 64
SESSION_LIFETIMES = {False: (30 * 60, 12 * 60 * 60), True: (7 * 86400, 30 * 86400)}
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}", re.ASCII)
USERNAME_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", re.ASCII)
SCHEMA = {
    "installation": """CREATE TABLE installation (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        mode TEXT NOT NULL CHECK (mode IN ('fresh', 'upgrade')),
        epoch TEXT NOT NULL,
        proof BLOB,
        proof_until INTEGER,
        CHECK ((proof IS NULL) = (proof_until IS NULL))
    ) STRICT""",
    "administrator": """CREATE TABLE administrator (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        username TEXT NOT NULL,
        version INTEGER NOT NULL CHECK (version = 1),
        salt BLOB NOT NULL CHECK (length(salt) = 16),
        verifier BLOB NOT NULL CHECK (length(verifier) = 32)
    ) STRICT""",
    "session": """CREATE TABLE session (
        digest BLOB PRIMARY KEY CHECK (length(digest) = 32),
        seen INTEGER NOT NULL,
        idle INTEGER NOT NULL CHECK (idle IN (1800, 604800)),
        expires INTEGER NOT NULL
    ) STRICT""",
}
SCHEMA_VERSION = 1
MANAGED_SCHEMA = """CREATE TABLE managed_configuration (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        document TEXT NOT NULL CHECK (length(document) <= 524288)
    ) STRICT"""
STATE_SCHEMA_VERSION = 2


class AccountError(Exception):
    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code, self.status = code, status


def unavailable():
    return AccountError("state_unavailable", 503)


def authenticated_required():
    return AccountError("authentication_required", 401)


def password_bytes(password, *, new=False):
    if type(password) is str and len(password) <= 256:
        try:
            value = password.encode("utf-8")
        except UnicodeError:
            pass
        else:
            if (15 if new else 1) <= len(password) <= 256 and len(value) <= 1024:
                return value
    raise AccountError("invalid_password", 422)


def valid_username(username):
    if type(username) is not str or USERNAME_PATTERN.fullmatch(username) is None:
        raise AccountError("invalid_username", 422)
    return username


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password, salt, HASH_ROUNDS)


def _verifier(password):
    salt = secrets.token_bytes(16)
    return HASH_VERSION, salt, _hash(password, salt)


def _matches(password, account):
    # Both unknown and known users pay the same bounded work.
    salt = bytes(16) if account is None else account["salt"]
    candidate = _hash(password, salt)
    return account is not None and hmac.compare_digest(candidate, account["verifier"])


def _digest(token):
    return hashlib.sha256(token.encode("ascii")).digest()


def _replace_guard(source, destination):
    if os.name == "nt":
        from ctypes import WinDLL, WinError, c_wchar_p

        # MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH.
        if not WinDLL("kernel32", use_last_error=True).MoveFileExW(
            c_wchar_p(str(source)), c_wchar_p(str(destination)), 0x9,
        ):
            raise WinError()
        return
    os.replace(source, destination)
    descriptor = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class AccountStore:
    def __init__(self, settings, *, clock=time.time, workspace_paths=True):
        self.clock = clock
        self.directory = settings.app_state_path
        self.guard_directory = settings.app_state_guard_path
        definitions = settings._knowledge_space_definitions or ()
        roots = []
        if workspace_paths:
            if not settings._managed:
                roots.extend((settings.vault_path, settings.semantic_data_path))
            roots.extend(path for item in definitions for path in (item.root_binding, item.semantic_data_binding))
        if os.environ.get("HF_HOME"):
            roots.append(Path(os.environ["HF_HOME"]).expanduser())
        self.protected = tuple(dict.fromkeys(path.absolute() for path in roots))

    @property
    def database(self):
        return self.directory / "application.sqlite3"

    @property
    def guard(self):
        return self.guard_directory / "account-continuity.json"

    def _directories(self):
        ours = (self.directory, self.guard_directory)
        for path in ours:
            if path is None or not path.is_absolute() or ".." in path.parts or path == path.parent:
                raise unavailable()
            ordinary_directory(path)
        # Compare filesystem-relative locations as well as native ancestor
        # identities. Bind mounts can hide both a common prefix and ancestors.
        protected = tuple(path.resolve() for path in self.protected)
        paths = {path for path in (*ours, *protected) if path.exists()}
        locations = linux_storage_locations(paths) if sys.platform == "linux" else {}
        if sys.platform == "linux" and any(path not in locations for path in ours):
            raise unavailable()
        for left, right in ((ours[0], ours[1]), *((path, root) for path in ours for root in protected)):
            for outer, inner in ((left, right), (right, left)):
                if inner.is_relative_to(outer):
                    raise unavailable()
                if outer in locations and inner in locations:
                    outer_device, outer_path = locations[outer]
                    inner_device, inner_path = locations[inner]
                    if outer_device == inner_device and inner_path.is_relative_to(outer_path):
                        raise unavailable()
                if (outer in paths and inner in paths
                        and any(outer.samefile(parent) for parent in (inner, *inner.parents))):
                    raise unavailable()
        return tuple(path.stat() for path in ours)

    def _checked_database(self):
        identity = file_birth_identity(self.database, ordinary_file(self.database))
        for suffix in ("-journal", "-wal", "-shm"):
            try:
                ordinary_file(self.database.with_name(self.database.name + suffix))
            except FileNotFoundError:
                continue
            if suffix != "-journal":
                raise unavailable()
        return identity

    def _guard_value(self):
        ordinary_file(self.guard)
        with self.guard.open("rb") as stream:
            raw = stream.read(513)
        if len(raw) > 512:
            raise unavailable()
        return json.loads(raw)

    def _rotate(self, db, identity):
        # The guard is outside database backups. Write it before committing SQLite:
        # interruption can close access on a mismatch, but cannot replay old authority.
        epoch = secrets.token_urlsafe(32)
        db.execute("UPDATE installation SET epoch = ? WHERE id = 1", (epoch,))
        self._write_guard([identity, epoch, self._configuration_seal(db)])

    def _write_guard(self, value):
        with tempfile.NamedTemporaryFile(dir=self.guard_directory, delete=False) as stream:
            pending = Path(stream.name)
            try:
                stream.write(json.dumps(value).encode("ascii"))
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                pending.unlink(missing_ok=True)
                raise
        try:
            _replace_guard(pending, self.guard)
        finally:
            pending.unlink(missing_ok=True)

    def _commit_transition(self, db, identity, old_seal, *, upgrade_id=None, claim_id=None):
        old_epoch = db.execute("SELECT epoch FROM installation WHERE id=1").fetchone()[0]
        epoch = secrets.token_urlsafe(32)
        db.execute("UPDATE installation SET epoch=? WHERE id=1", (epoch,))
        before = [identity, old_epoch, old_seal]
        after = [identity, epoch, self._configuration_seal(db)]
        # A stopped process can leave either SQLite generation on disk. A
        # later transaction seals the generation SQLite actually committed.
        if claim_id is not None:
            self._write_guard(["upgrade-claim-transition", claim_id, identity, old_seal, old_epoch, epoch])
        elif upgrade_id is not None:
            # Bind the unclaimed proof to the host action until claim commits.
            after = ["upgrade-proof-ready", upgrade_id, identity, old_seal, epoch]
            self._write_guard(["upgrade-proof-transition", upgrade_id, identity, old_seal, old_epoch, epoch])
        else:
            self._write_guard(["configuration-transition", before, after])
        db.commit()
        # Resolve under a new SQLite write transaction. Another request may
        # already have committed a newer revision after the lock was released.
        db.execute("BEGIN IMMEDIATE")
        observed_epoch = db.execute("SELECT epoch FROM installation WHERE id=1").fetchone()[0]
        if observed_epoch == epoch:
            self._write_guard(after)
        elif upgrade_id is not None:
            raise unavailable()

    @staticmethod
    def _configuration_seal(db):
        if db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION:
            return None
        row = db.execute("SELECT document FROM managed_configuration WHERE id = 1").fetchone()
        if row is not None:
            return hashlib.sha256(row[0].encode("utf-8")).hexdigest()
        return None

    def _upgrade_guard(self, db, guard, installation, identity, seal, upgrade_id):
        """Only a committed claim can be finalized by a normal account request."""
        kind = guard[0]
        ready = kind == "upgrade-proof-ready"
        if len(guard) != (5 if ready else 6) or installation["mode"] != "upgrade" or seal is None:
            raise unavailable()
        _, action, previous_identity, previous_seal, *epochs = guard
        if (type(action) is not str or not re.fullmatch(r"\.upgrade-[0-9a-f]{32}", action)
                or (upgrade_id is not None and upgrade_id != action)
                or previous_identity != identity or previous_seal != seal
                or any(type(e) is not str or not TOKEN_PATTERN.fullmatch(e) for e in epochs)
                or (not ready and epochs[0] == epochs[1]) or installation["epoch"] not in epochs):
            raise unavailable()
        claimed = self._account(db) is not None
        if kind == "upgrade-claim-transition" and installation["epoch"] == epochs[1]:
            if not claimed or installation["proof"] is not None:
                raise unavailable()
            return None, True
        # Never republish a pre-commit proof. Only the original stopped host
        # action may replace it, even when SQLite rolled the claim back.
        if (not ready and upgrade_id is None) or claimed or installation["proof"] is None:
            raise unavailable()
        return action, False

    @contextmanager
    def _transaction(self, *, initialize=None, recovery=False, check_bindings=None, upgrade_id=None, setup=False):
        pending_id = None
        try:
            directories = self._directories()
            if initialize is not None:
                if os.path.lexists(self.guard):
                    raise AccountError("already_initialized", 409)
                for suffix in ("-journal", "-wal", "-shm"):
                    if os.path.lexists(str(self.database) + suffix):
                        raise unavailable()
                try:
                    descriptor = os.open(self.database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    raise AccountError("already_initialized", 409) from None
                os.close(descriptor)
            identity = self._checked_database()
            uri = self.database.as_uri() + "?mode=rw"
            with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                if (self._checked_database() != identity or any(
                    not os.path.samestat(old, new) for old, new in zip(directories, self._directories(), strict=True)
                )):
                    raise unavailable()
                if initialize is not None:
                    for command in SCHEMA.values():
                        db.execute(command)
                    db.execute(MANAGED_SCHEMA)
                    db.execute(f"PRAGMA user_version={STATE_SCHEMA_VERSION}")
                    db.execute("INSERT INTO installation (id, mode, epoch) VALUES (1, ?, '')", (initialize,))
                else:
                    schema = dict(db.execute("SELECT name, sql FROM sqlite_schema WHERE sql IS NOT NULL"))
                    version = db.execute("PRAGMA user_version").fetchone()[0]
                    expected_schema = {**SCHEMA, "managed_configuration": MANAGED_SCHEMA}
                    if ((version, schema) not in ((SCHEMA_VERSION, SCHEMA), (STATE_SCHEMA_VERSION, expected_schema))
                            or db.execute("PRAGMA journal_mode").fetchone()[0] != "delete"):
                        raise unavailable()
                    installation = db.execute("SELECT * FROM installation WHERE id = 1").fetchone()
                    if installation is None:
                        raise unavailable()
                    if recovery and [row[0] for row in db.execute("PRAGMA quick_check")] != ["ok"]:
                        raise unavailable()
                    seal = self._configuration_seal(db)
                    try:
                        guard = self._guard_value()
                    except (OSError, ValueError, AccountError, RuntimeError):
                        if recovery:
                            raise AccountError("configuration_continuity_unavailable", 503) from None
                        raise unavailable() from None
                    expected = [identity, installation["epoch"], seal]
                    seal_claim = False
                    if type(guard) is list and guard and guard[0] in (
                        "upgrade-proof-transition", "upgrade-proof-ready", "upgrade-claim-transition",
                    ):
                        pending_id, seal_claim = self._upgrade_guard(
                            db, guard, installation, identity, seal, upgrade_id,
                        )
                        guard = expected
                    elif upgrade_id is not None and guard != expected:
                        raise unavailable()
                    transition = type(guard) is list and len(guard) == 3 and guard[0] == "configuration-transition"
                    if transition:
                        if expected not in guard[1:]:
                            raise unavailable()
                        guard = expected
                    if recovery:
                        if (type(guard) is not list or len(guard) not in (2, 3)
                                or type(guard[0]) is not list or guard[0][:1] != identity[:1]
                                or len(guard[0]) != len(identity)
                                or any(type(old) is not type(new) for old, new in zip(guard[0], identity, strict=True))
                                or type(guard[1]) is not str or TOKEN_PATTERN.fullmatch(guard[1]) is None
                                or (guard[2] if len(guard) == 3 else None) != seal):
                            raise AccountError("configuration_continuity_unavailable", 503)
                    elif guard != expected and (
                        seal is not None or guard != [identity, installation["epoch"]]
                    ):
                        raise unavailable()
                    if check_bindings is not None:
                        check_bindings(db)
                    if transition or seal_claim:
                        self._write_guard(expected)
                    if version == SCHEMA_VERSION:
                        db.execute(MANAGED_SCHEMA)
                        db.execute(f"PRAGMA user_version={STATE_SCHEMA_VERSION}")
                yield db, identity
                if setup:
                    if pending_id is None:
                        self._rotate(db, identity)
                    elif self._account(db) is None:
                        self._commit_transition(db, identity, seal, upgrade_id=pending_id)
                    else:
                        self._commit_transition(db, identity, seal, claim_id=pending_id)
                db.commit()
        except (OSError, sqlite3.Error, ValueError, RuntimeError):
            raise unavailable() from None

    @staticmethod
    def _account(db):
        return db.execute("SELECT * FROM administrator WHERE id = 1").fetchone()

    def _new_proof(self, db):
        if self._account(db) is not None:
            raise AccountError("already_claimed", 409)
        proof = secrets.token_urlsafe(32)
        db.execute("UPDATE installation SET proof = ?, proof_until = ? WHERE id = 1",
                   (_digest(proof), int(self.clock()) + PROOF_LIFETIME))
        return proof

    def issue_proof(self, initialize=None, *, baseline=None):
        with self._transaction(initialize=initialize, setup=True) as (db, _):
            proof = self._new_proof(db)
            if initialize == "upgrade" and baseline is not None:
                db.execute("INSERT INTO managed_configuration VALUES (1, ?)", (json.dumps({"baseline": baseline}),))
            return proof

    def issue_upgrade_proof(self, upgrade_id, database_identity):
        """Stopped host action only. Never initialize or recover a claimed account."""
        with self._transaction(upgrade_id=upgrade_id) as (db, identity):
            seal = self._configuration_seal(db)
            if (not upgrade_id or identity != database_identity or seal is None
                    or db.execute("SELECT mode FROM installation WHERE id=1").fetchone()[0] != "upgrade"):
                raise unavailable()
            proof = self._new_proof(db)
            self._commit_transition(db, identity, seal, upgrade_id=upgrade_id)
            return proof

    def _require_proof(self, db, proof):
        if self._account(db) is not None:
            raise AccountError("already_claimed", 409)
        stored, expires = db.execute("SELECT proof, proof_until FROM installation WHERE id = 1").fetchone()
        now = int(self.clock())
        if (stored is None or not now < expires <= now + PROOF_LIFETIME
                or not hmac.compare_digest(stored, _digest(proof))):
            raise AccountError("invalid_setup_proof", 403)

    def claim(self, proof, username, password):
        with self._transaction() as (db, _):
            self._require_proof(db, proof)
        verifier = _verifier(password)
        with self._transaction(setup=True) as (db, _):
            self._require_proof(db, proof)
            db.execute("INSERT INTO administrator VALUES (1, ?, ?, ?, ?)", (username, *verifier))
            db.execute("UPDATE installation SET proof = NULL, proof_until = NULL WHERE id = 1")

    def _session(self, db, digest, now):
        if digest is None:
            return None
        return db.execute("SELECT * FROM session WHERE digest = ? AND seen <= ? AND ? < expires AND ? < seen + idle",
                          (digest, now, now, now)).fetchone()

    @staticmethod
    def _login_challenge(db):
        epoch = db.execute("SELECT epoch FROM installation WHERE id = 1").fetchone()[0]
        return hashlib.sha256(("login:" + epoch).encode("ascii")).hexdigest()

    def login(self, username, password, remember, prior, challenge):
        with self._transaction() as (db, _):
            if self._login_challenge(db) != challenge:
                raise AccountError("stale_request", 409)
            account = self._account(db)
        if not _matches(password, account) or username != account["username"]:
            raise AccountError("invalid_credentials", 401)
        token = secrets.token_urlsafe(32)
        idle, lifetime = SESSION_LIFETIMES[remember]
        with self._transaction() as (db, identity):
            now = int(self.clock())
            if (self._login_challenge(db) != challenge or account != self._account(db)
                    or self._session(db, prior, now) is not None):
                raise AccountError("stale_request", 409)
            db.execute("DELETE FROM session WHERE ? >= expires OR ? >= seen + idle", (now, now))
            if db.execute("SELECT count(*) FROM session").fetchone()[0] >= SESSION_LIMIT:
                raise AccountError("session_limit", 429)
            db.execute("INSERT INTO session VALUES (?, ?, ?, ?)", (_digest(token), now, idle, now + lifetime))
            self._rotate(db, identity)
        return token, lifetime if remember else None

    def status(self, digest):
        with self._transaction() as (db, _):
            account = self._account(db)
            if account is None:
                return {"phase": "setup"}
            now = int(self.clock())
            session = self._session(db, digest, now)
            if session is None:
                return {"phase": "login", "csrf": self._login_challenge(db)}
            db.execute("UPDATE session SET seen = ? WHERE digest = ?", (now, digest))
            return {"phase": "account", "username": account["username"],
                    "expires_in": min(session["expires"] - now, session["idle"])}

    def logout(self, digest):
        with self._transaction() as (db, identity):
            if self._session(db, digest, int(self.clock())) is None:
                raise authenticated_required()
            db.execute("DELETE FROM session WHERE digest = ?", (digest,))
            self._rotate(db, identity)

    def require_session(self, digest):
        """Check session authority without extending the idle deadline."""
        with self._transaction() as (db, _):
            if self._session(db, digest, int(self.clock())) is None:
                raise authenticated_required()

    def _replace_password(self, db, identity, verifier, username):
        db.execute("UPDATE administrator SET username = ?, version = ?, salt = ?, verifier = ? WHERE id = 1",
                   (username, *verifier))
        db.execute("DELETE FROM session")
        self._rotate(db, identity)

    def change_password(self, digest, current, new):
        with self._transaction() as (db, _):
            if self._session(db, digest, int(self.clock())) is None:
                raise authenticated_required()
            account = self._account(db)
        if not _matches(current, account):
            raise AccountError("invalid_credentials", 401)
        verifier = _verifier(new)
        with self._transaction() as (db, identity):
            if self._session(db, digest, int(self.clock())) is None or self._account(db) != account:
                raise authenticated_required()
            self._replace_password(db, identity, verifier, account["username"])

    def recover(self, password, username=None):
        verifier = _verifier(password)
        with self._transaction(recovery=True) as (db, identity):
            account = self._account(db)
            if account is None:
                raise AccountError("not_claimed", 409)
            self._replace_password(db, identity, verifier, username or account["username"])
