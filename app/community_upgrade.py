"""Stopped-service Community upgrade. Called only by a trusted local operator action.

The host owns the original settings, confirmed mount selection and the one-shot
action record. Neither normal container startup nor an HTTP request calls prepare.
"""

from __future__ import annotations

import ctypes
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.core.storage_identity import (
    StorageUnavailableError,
    confirm_directory,
    directory_writable,
    linux_storage_locations,
    load_confirmations,
    ordinary_directory,
    ordinary_file,
    upgrade_confirmations,
    verify_directory,
)
from app.repositories.semantic import SemanticRepository
from app.repositories.semantic_binding import ExpectedIndexBinding, validate_binding
from app.services.account_state import AccountError, AccountStore
from app.services.knowledge_spaces import Capability, SpaceError
from app.services.persisted_space_reads import _PersistedEmbeddingResource
from app.services.semantic_resources import _prepare_model_cache
from app.services.semantic_search import EmbeddingCompatibilityEvidence, build_index_signature, is_usable_indexed_vector
from app.services.workspace_settings import V160_APPROVAL, V160_MOUNTS, WorkspaceSettings, _legacy_settings

_DATABASE = "semantic-index.sqlite3"
_STAGE_NAME = re.compile(r"\.upgrade-[0-9a-f]{32}")
# Publish the account last. No partial layout can serve with a new administrator.
_CHILDREN = ("index", "operator", "continuity", "state")
_CONFLICTS = {V160_APPROVAL, "VAULTBRIDGE_DATA_LAYOUT", "APP_STATE_PATH", "APP_STATE_GUARD_PATH",
              "STORAGE_IDENTITY_FILE"}


class UpgradeError(Exception):
    """Static operator guidance. Do not forward exceptions from settings, SQLite or storage."""


@contextmanager
def _operation(message):
    try:
        yield
    except (OSError, ValueError, RuntimeError, sqlite3.Error, AccountError, SpaceError):
        raise UpgradeError(message) from None


def _present(path):
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def inspect_mounts():
    """Private preview for comparison with independent dataset records. No writes or approval."""
    with _operation("Check both original mounts and their persistent identities."):
        vault, data = V160_MOUNTS
        entries = [confirm_directory(root, mounted=True) for root in V160_MOUNTS]
        # Use the same strict persistent Linux identity format, never the machine recovery mode.
        upgrade_confirmations(json.dumps({"version": 1, "directories": entries}), V160_MOUNTS)
        if sys.platform == "linux":
            locations = linux_storage_locations(V160_MOUNTS)
            if set(locations) != set(V160_MOUNTS):
                raise StorageUnavailableError
            left, right = locations[vault], locations[data]
            if left[0] == right[0] and (left[1].is_relative_to(right[1]) or right[1].is_relative_to(left[1])):
                raise StorageUnavailableError
        if not directory_writable(data):
            raise StorageUnavailableError
        return {"directories": entries, "vault_writable": directory_writable(vault),
                "new_index": str(data / "index")}


def _verify(approved):
    if inspect_mounts() != approved:
        raise UpgradeError("Storage changed. Stop and verify the original datasets and access modes.")


def _environment(previous, origin, peer, data):
    vault, original = V160_MOUNTS
    with _operation("Check the original default workspace, keys, HTTPS address and exact proxy peer."):
        address = ipaddress.ip_address(peer)
        if str(address) != peer or address.is_unspecified or address.is_multicast or "%" in peer:
            raise ValueError
        if (_CONFLICTS.intersection(previous) or previous.get("VAULT_PATH") != str(vault)
                or previous.get("SEMANTIC_DATA_PATH") != str(original)
                or previous.get("HF_HOME") != str(original / "huggingface")
                or previous.get("ACCOUNT_HTTPS_ORIGIN", origin) != origin
                or previous.get("FORWARDED_ALLOW_IPS") not in (None, "", peer)):
            raise ValueError
        legacy = Settings.from_env(previous)
        spaces = legacy._knowledge_space_definitions
        if (not legacy.api_key.get_secret_value().strip() or not spaces or len(spaces) != 1
                or spaces[0].root_binding != vault or spaces[0].semantic_data_binding != original
                or Capability.UPDATE_NOTE_SECTION in spaces[0].policy.capabilities):
            raise ValueError
        # The strict version-1 parser above must accept the original before rewriting one field.
        document = json.loads(legacy.knowledge_spaces_json)
        document["spaces"][0]["semantic_data_path"] = str(data / "index")
        env = dict(previous, VAULTBRIDGE_DATA_LAYOUT="split", SEMANTIC_DATA_PATH=str(data),
                   APP_STATE_PATH=str(data / "state"), APP_STATE_GUARD_PATH=str(data / "continuity"),
                   STORAGE_IDENTITY_FILE=str(data / "operator" / "storage.json"),
                   KNOWLEDGE_SPACES_JSON=json.dumps(document, ensure_ascii=False, separators=(",", ":")),
                   ACCOUNT_HTTPS_ORIGIN=origin, FORWARDED_ALLOW_IPS=peer)
        return env, Settings.from_env(env)


def _check_data_paths(paths):
    """Refuse nested mounts or bind aliases inside the operator-approved data tree."""
    if sys.platform == "linux":
        data = V160_MOUNTS[1]
        locations = linux_storage_locations([data, *paths])
        if data not in locations:
            raise StorageUnavailableError
        device, root = locations[data]
        for path in paths:
            if locations.get(path) != (device, root / path.relative_to(data)):
                raise StorageUnavailableError


def _stopped(path, *, optional=False):
    for suffix in ("-wal", "-shm", "-journal"):
        if _present(path.with_name(path.name + suffix)):
            raise UpgradeError("Keep the full SQLite set. Recover and close a verified offline copy before retrying.")
    if optional and not _present(path):
        return None
    info = ordinary_file(path)
    _check_data_paths([path])
    if not info.st_size:
        raise StorageUnavailableError
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _backup(source, target, *, optional):
    # Immutable is safe only after exclusive shutdown and refusal of *all* sidecars.
    before = _stopped(source, optional=optional)
    if before is None:
        return None
    target.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro&immutable=1", uri=True)) as old, \
            closing(sqlite3.connect(target.as_uri() + "?mode=rw", uri=True)) as new:
        old.execute("PRAGMA trusted_schema=OFF")
        new.execute("PRAGMA trusted_schema=OFF")
        if old.execute("PRAGMA integrity_check(1)").fetchall() != [("ok",)]:
            raise StorageUnavailableError
        old.backup(new)
    _stopped(target)
    if before != _stopped(source):
        raise StorageUnavailableError
    return before


def _check_cache(root):
    # Hugging Face snapshots use relative file links, sometimes through another blob link.
    ordinary_directory(root)
    for folder, directories, files in root.walk(on_error=_raise_io):
        _check_data_paths([folder, *(folder / name for name in directories + files)])
        for name in directories:
            ordinary_directory(folder / name)
        for name in files:
            path = folder / name
            if path.is_symlink():
                link = path.readlink()
                if (link.is_absolute() or not Path(os.path.normpath(folder / link)).is_relative_to(root)
                        or not path.resolve(strict=True).is_relative_to(root)):
                    raise StorageUnavailableError
                path = path.resolve(strict=True)
            ordinary_file(path)


def _raise_io(error):
    raise error


def _probe_cache(cache):
    with _operation("Check write access to the copied model cache as the application user."):
        if sys.platform == "linux" and os.geteuid() == 0:
            raise StorageUnavailableError
        # A guard makes the runtime probe require an existing, checked directory.
        _prepare_model_cache(cache, lambda: _check_cache(cache))


def _validate_index(settings, path):
    # Even for enabled indexes, composing the runtime can download or repair
    # a model. Inspect the stopped copy and existing artifacts read-only.
    with _operation("Cannot verify the index offline. Preserve it and check its schema, vault and cached model."):
        binding = ExpectedIndexBinding._for_default(settings.vault_path)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            validate_binding(lambda sql, args=(): db.execute(sql, args).fetchone(), binding,
                             allow_legacy=True, require_legacy_schema=True)
            if db.execute("PRAGMA integrity_check(1)").fetchall() != [("ok",)]:
                raise StorageUnavailableError
            with closing(_PersistedEmbeddingResource(settings)) as resource:
                evidence = resource.resolve_embedding_compatibility()
            if not isinstance(evidence, EmbeddingCompatibilityEvidence):
                raise StorageUnavailableError
            signature = build_index_signature(
                model_name=settings.semantic_model, chunk_chars=settings.semantic_chunk_chars,
                chunk_overlap=settings.semantic_chunk_overlap, embedding_fingerprint=evidence.embedding_fingerprint,
            )
            SemanticRepository._require_index_signature(db, signature)
            # SQLite can check BLOB lengths without materializing the vectors in Python.
            if db.execute("""
                SELECT 1 FROM chunks
                WHERE typeof(dimensions) != 'integer' OR dimensions != ?
                   OR typeof(embedding) != 'blob' OR length(embedding) != ?
                LIMIT 1
            """, (evidence.dimensions, evidence.dimensions * np.dtype(np.float32).itemsize)).fetchone():
                raise StorageUnavailableError
            # Stream only size-checked vectors from the same read transaction.
            for (embedding,) in db.execute("SELECT embedding FROM chunks"):
                if not is_usable_indexed_vector(np.frombuffer(embedding, dtype=np.float32)):
                    raise StorageUnavailableError


def _import_settings(settings):
    # Resolve the startup permissions and validate the same revision the wizard will import.
    try:
        return _legacy_settings(WorkspaceSettings(settings), "v1.6.0", validate_import=True)
    except ValidationError as error:
        if any(e["loc"] in (("hosts",), ("origins",)) and e["type"] == "too_long"
               for e in error.errors(include_input=False)):
            raise UpgradeError("Review MCP Hosts and Origins. Each list supports at most 32 entries.") from None
        raise UpgradeError("Check the original workspace configuration before importing it.") from None


def _validate(settings, source, *, staged=False):
    enabled = settings._knowledge_space_definitions[0].policy.indexing == "enabled"
    path = settings.semantic_data_path / _DATABASE
    transfer = _stopped(path, optional=not enabled)
    if (transfer is None) != (source is None):
        raise StorageUnavailableError
    cache = settings.semantic_data_path / "models"
    if _present(cache):
        if enabled and staged:
            _probe_cache(cache)
        else:
            _check_cache(cache)
    elif transfer is not None:
        raise UpgradeError("Keep the existing index. Its cached model is required for offline verification.")
    # _import_settings already verified the workspace and its storage receipts.
    if transfer is not None:
        _validate_index(settings, path)
        if _stopped(path) != transfer:
            raise StorageUnavailableError
    return transfer


def _sync(directory):
    if sys.platform == "linux":
        fd = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _publish(source, target):
    if sys.platform == "linux":
        # rename() may silently replace an existing empty directory. Require RENAME_NOREPLACE.
        rename = getattr(ctypes.CDLL(None), "renameat2", None)
        if rename is None or rename(-100, os.fsencode(source), -100, os.fsencode(target), 1):
            raise StorageUnavailableError
    elif os.name == "nt":
        source.rename(target)  # Windows already refuses an existing destination.
    else:
        raise StorageUnavailableError
    _sync(target.parent)
    _sync(source.parent)


@dataclass(frozen=True, repr=False)
class PendingUpgrade:
    """Retain privately outside the two mounts *before* publication. Contains no keys or setup proof."""

    stage: str
    approved: dict
    children: dict
    source: list | None
    profile: str
    origin: str
    peer: str
    account_identity: list
    transfer: list | None


@dataclass(frozen=True)
class PrivateHandoff:
    environment: dict = field(repr=False)
    wizard: str = field(repr=False)
    proof: SecretStr = field(repr=False)


def _profile(env):
    # Reject configuration drift between approval and publication, including removal of a prior key.
    values = {key: env[key] for key in Settings.ENVIRONMENT_VARIABLES if key in env}
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def _discard_stage(stage):
    try:
        shutil.rmtree(stage)
    except PermissionError:
        if sys.platform != "linux":
            raise
        # copytree preserves read-only directories. Only make this failed private
        # copy removable, without following snapshot links or touching the source.
        cache = stage / "index" / "models"
        ordinary_directory(cache)
        for folder, _, _, fd in os.fwalk(cache, onerror=_raise_io):
            _check_data_paths([Path(folder)])
            os.fchmod(fd, 0o700)
        shutil.rmtree(stage)


def prepare_upgrade(previous, *, selection, approved_mounts, origin, peer, history):
    """Single authorized action for a verified, stopped v1.6.0 installation that never had state."""
    if history != "stopped-never-initialized":
        raise UpgradeError("Verify installation history. Recover previously initialized state on the host.")
    if selection != "upgrade-v1.6.0-to-split":
        raise UpgradeError("Explicitly select the v1.6.0 upgrade and approve the new private index.")
    _, data = V160_MOUNTS
    final, _ = _environment(previous, origin, peer, data)
    _verify(approved_mounts)
    with _operation("Check the stopped index, its model cache and the approved storage. Keep the originals."):
        if any(_present(data / name) for name in _CHILDREN):
            raise UpgradeError("Existing upgrade or account storage. Resume the recorded action or recover state.")
        if any(_STAGE_NAME.fullmatch(entry.name) for entry in data.iterdir()):
            raise UpgradeError("Unfinished preparation. Resume with the original ticket or stop and verify the "
                               "preserved copies on the host before recovery.")
        stage = data / (".upgrade-" + secrets.token_hex(16))
        stage.mkdir(mode=0o700)
        owned = confirm_directory(stage, mounted=False)
        try:
            _, settings = _environment(previous, origin, peer, stage)
            for name in _CHILDREN:
                (stage / name).mkdir(mode=0o700)
            children = {name: confirm_directory(stage / name, mounted=False) for name in _CHILDREN}
            if any(row["identity"][0] not in ("linux-filesystem", "linux-zfs") for row in children.values()):
                raise StorageUnavailableError
            # Approval covers only the new child created here, never a pre-existing index.
            receipt = {"version": 1, "directories": [approved_mounts["directories"][0], children["index"]]}
            with settings.storage_identity_file.open("x", encoding="utf-8") as file:
                json.dump(receipt, file)
            settings = _import_settings(settings)
            disabled = settings._knowledge_space_definitions[0].policy.indexing == "disabled"
            source = _backup(data / _DATABASE, stage / "index" / _DATABASE, optional=disabled)
            cache = data / "models"
            if _present(cache):
                _check_cache(cache)
                shutil.copytree(cache, stage / "index" / "models", symlinks=True)
            transfer = _validate(settings, source, staged=True)
            receipt["directories"][1] = dict(children["index"], path=str(data / "index"))
            with settings.storage_identity_file.open("w", encoding="utf-8") as file:
                json.dump(receipt, file)
                file.flush()
                os.fsync(file.fileno())
            # No proof leaves staging. Only a verified, fully published store may issue one to the host.
            store = AccountStore(settings)
            store.issue_proof("upgrade", baseline="v1.6.0")
            account_identity = store._checked_database()
            for name in _CHILDREN:
                _sync(stage / name)
            _sync(stage)
            _sync(data)
            _verify(approved_mounts)
            if _stopped(data / _DATABASE, optional=disabled) != source:
                raise StorageUnavailableError
            return PendingUpgrade(stage.name, approved_mounts, children, source, _profile(final), origin, peer,
                                  account_identity, transfer)
        except BaseException:
            # Only this invocation's private scratch, never an existing destination.
            _verify(approved_mounts)
            verify_directory(stage, owned)
            _discard_stage(stage)
            raise


def _location(path, ticket, name):
    verify_directory(path, dict(ticket.children[name], path=str(path)))


def complete_upgrade(previous, ticket):
    """Publish or resume the same approved operation. Never initialize on a retry."""
    vault, data = V160_MOUNTS
    env, settings = _environment(previous, ticket.origin, ticket.peer, data)
    _verify(ticket.approved)
    if _profile(env) != ticket.profile or not _STAGE_NAME.fullmatch(ticket.stage):
        raise UpgradeError("Restore the reviewed upgrade configuration before resuming.")
    stage = data / ticket.stage
    with _operation("Stop the app. Verify storage, index and account continuity before resuming."):
        if _stopped(data / _DATABASE, optional=ticket.source is None) != ticket.source:
            raise StorageUnavailableError
        staged = _present(stage)
        if staged:
            ordinary_directory(stage)
        for name in _CHILDREN:
            pending = staged and _present(stage / name)
            current = (stage if pending else data) / name
            _location(current, ticket, name)
            if staged and name == "index":
                # On resume the index may have moved or lost cache access.
                # Validate it before publishing any further children.
                if _stopped(current / _DATABASE, optional=True) != ticket.transfer:
                    raise StorageUnavailableError
                if settings._knowledge_space_definitions[0].policy.indexing == "enabled":
                    _probe_cache(current / "models")
            if pending:
                _publish(current, data / name)
                _location(data / name, ticket, name)
                if name == "index" and _stopped(data / name / _DATABASE, optional=True) != ticket.transfer:
                    raise StorageUnavailableError
        _verify(ticket.approved)
        receipts = load_confirmations(settings.storage_identity_file, (vault, settings.semantic_data_path))
        if receipts != {vault: ticket.approved["directories"][0],
                        data / "index": dict(ticket.children["index"], path=str(data / "index"))}:
            raise StorageUnavailableError
        transfer = _validate(_import_settings(settings), ticket.source)
        if staged:
            if transfer != ticket.transfer:
                raise StorageUnavailableError
            # End publication only after validation. Later proof renewal must
            # tolerate legitimate updates by the running indexer.
            stage.rmdir()
            _sync(data)
        proof = AccountStore(settings).issue_upgrade_proof(ticket.stage, ticket.account_identity)
        return PrivateHandoff(env, ticket.origin + "/ui/account/?open=upgrade", SecretStr(proof))
