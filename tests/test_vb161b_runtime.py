"""Qualification of default ownership, mount admission and stopped-service migration."""

import errno
import io
import os
import shutil
import subprocess
import tempfile
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from app.cli import run_index_rebuild, run_status
from app.core.config import Settings
from app.main import create_app
from app.repositories.semantic import SemanticRepository
from app.services.knowledge_spaces import SpaceError, SpaceId
from tests.storage_confirmation import confirmed_storage
from tests.test_policy_read_adapters import AUTH
from tests.test_public_space_composition import backend, policy, settings  # noqa: F401


def implicit(root, data, receipt, **options):
    return Settings(vault_path=root, semantic_data_path=data, storage_identity_file=receipt,
                    api_key="slice-a-test-key", semantic_model="e6-test", rate_limit_enabled=False, **options)


def test_implicit_production_hygiene_uses_runtime_operations(tmp_path, backend):  # noqa: F811
    vault, index = tmp_path / "vault", tmp_path / "index"
    vault.mkdir()
    index.mkdir()
    (vault / "Note.md").write_text("# Note\n", encoding="utf-8")
    configured = implicit(vault, index, confirmed_storage(tmp_path / "storage.json", vault, index))
    with TestClient(create_app(settings=configured)) as client:
        path = "/api/v1/knowledge/hygiene/scan"
        assert client.post(path, json={}).status_code == 401
        response = client.post(path, headers=AUTH, json={"groups": ["frontmatter"]})
        assert response.status_code == 200, response.json()
        result = response.json()
        assert {"findings", "scan", "candidates", "derived_index", "findings_truncated"} == result.keys()
        assert result["scan"]["inspected_notes"] == 1
        assert client.post(path, headers=AUTH, json={"finding_limit": 0}).json() == {"detail": "invalid_request"}


def test_inaccessible_preferred_cache_falls_back_to_verified_secondary(settings, backend, monkeypatch):  # noqa: F811
    settings = policy(policy(settings, sid="default", indexing="enabled"), indexing="enabled")
    preferred = settings.semantic_data_path / "models"
    preferred.mkdir()
    lstat = type(preferred).lstat
    denied = []

    def deny_preferred(path, *args, **kwargs):
        if path == preferred:
            denied.append(path)
            raise PermissionError(errno.EACCES, "synthetic cache metadata denial")
        return lstat(path, *args, **kwargs)

    monkeypatch.setattr(type(preferred), "lstat", deny_preferred)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        app.state.space_runtime.scheduler.wait(timeout=15)
        assert denied
        assert client.get("/health/ready").json() == {"ready": True}
        response = client.get("/notes/read", headers=AUTH, params={"space": "research", "path": "same.md"})
        assert response.status_code == 200
        assert backend.instances == [(settings.semantic_model, settings.vault_path.parent / "research-data" / "models")]


@pytest.mark.parametrize("stage", ["prepare", "write_probe"])
def test_unwritable_preferred_cache_falls_back_to_verified_secondary(settings, backend, monkeypatch, stage):  # noqa: F811
    settings = policy(policy(settings, sid="default", indexing="enabled"), indexing="enabled")
    preferred = settings.semantic_data_path / "models"
    secondary = settings.vault_path.parent / "research-data" / "models"
    denied = []

    def deny_preferred(path):
        if path == preferred:
            denied.append(path)
            raise PermissionError(errno.EACCES, "synthetic cache write denial")

    if stage == "prepare":
        mkdir = type(preferred).mkdir

        def guarded_mkdir(path, *args, **kwargs):
            deny_preferred(path)
            return mkdir(path, *args, **kwargs)

        monkeypatch.setattr(type(preferred), "mkdir", guarded_mkdir)
    else:
        preferred.mkdir()
        assert preferred.is_dir()
        temporary_file = tempfile.TemporaryFile

        def guarded_temporary_file(*args, **kwargs):
            deny_preferred(kwargs.get("dir"))
            return temporary_file(*args, **kwargs)

        monkeypatch.setattr(tempfile, "TemporaryFile", guarded_temporary_file)

    with TestClient(create_app(settings=settings)) as client:
        runtime = client.app.state.space_runtime
        runtime.scheduler.wait(timeout=15)
        assert backend.instances == [(settings.semantic_model, secondary)]
        assert client.get("/health/ready").json() == {"ready": True}
        assert backend.calls
        runtime.resource.validate_embedding_backend()
        assert denied == [preferred]


@pytest.mark.parametrize("phase", ["registration", "after_registration", "native_start", "armed"])
def test_watcher_storage_loss_during_registration_or_arming_is_isolated(settings, backend, monkeypatch, phase):  # noqa: F811
    from app.services import shared_filesystem_watcher as watcher

    settings = policy(policy(settings, sid="default", indexing="enabled"), indexing="enabled").model_copy(
        update={"semantic_watch_enabled": True},
    )
    research = settings.vault_path.parent / "research"
    data = research.with_name("research-data")
    retired = []
    schedule = watcher.Observer.schedule
    ready = watcher.wait_native_watch_ready

    def lose_storage():
        data.rename(data.with_name("research-data-lost"))

    def schedule_with_loss(observer, handler, path, **kwargs):
        watch = schedule(observer, handler, path, **kwargs)
        if path == str(research):
            producer = next(p for p in observer.emitters if p.watch is watch)
            retired.append(producer)
            if phase == "registration":
                lose_storage()
                raise FileNotFoundError(errno.ENOENT, "synthetic registration race")
            if phase == "after_registration":
                lose_storage()
            if phase == "native_start":
                start_native = producer.on_thread_start

                def start_with_loss():
                    start_native()
                    lose_storage()
                    raise FileNotFoundError(errno.ENOENT, "synthetic partial native start")

                producer.on_thread_start = start_with_loss
        return watch

    def ready_with_loss(observer, watch, active):
        ready(observer, watch, active)
        if phase == "armed" and watch.path == str(research):
            lose_storage()

    monkeypatch.setattr(watcher.Observer, "schedule", schedule_with_loss)
    monkeypatch.setattr(watcher, "wait_native_watch_ready", ready_with_loss)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        runtime = app.state.space_runtime
        scheduler = runtime.scheduler
        with scheduler._condition:
            assert scheduler._condition.wait_for(lambda: (
                scheduler._owners[SpaceId("default")].coverage_restored
                == scheduler._owners[SpaceId("default")].coverage_revision
            ), timeout=15)
        scheduler.wait(timeout=15)
        assert client.get("/health/ready").json() == {"ready": True}
        assert client.get("/notes/read", headers=AUTH, params={"path": "same.md"}).status_code == 200
        response = client.get("/notes/read", headers=AUTH, params={"space": "research", "path": "same.md"})
        assert response.status_code == 503
        assert list(runtime.watcher._bindings) == [SpaceId("default")]
        active_watch, = [watch for watch, binding in runtime.watcher._watches if binding.space_id == SpaceId("default")]
        assert watcher.native_watch_alive(runtime.watcher._observer, active_watch)
        assert len(retired) == 1 and not retired[0].is_alive()
        reader = getattr(retired[0], "_inotify", None)
        if reader is not None:
            assert not reader.is_alive() and reader._inotify._resources_closed
        assert getattr(retired[0], "_whandle", None) is None
        native_read = getattr(retired[0], "_native_read", None)
        if native_read is not None:
            assert not native_read.pending and native_read.event is None and not native_read.cleanup_pending
        with pytest.raises(SpaceError, match="unavailable_space"):
            runtime.operations._owners(runtime.registry._binding(SpaceId("research")))
    assert runtime._state == "stopped"


@pytest.mark.parametrize("phase", ["registration", "observer_start"])
def test_watcher_startup_failure_without_storage_loss_propagates(settings, backend, monkeypatch, phase):  # noqa: F811
    from app.services.shared_filesystem_watcher import Observer

    settings = policy(settings, sid="default", indexing="enabled").model_copy(update={"semantic_watch_enabled": True})
    failure = OSError(errno.EIO, "synthetic watcher fault with verified storage")

    def fail(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(Observer, "schedule" if phase == "registration" else "start", fail)
    app = create_app(settings=settings)
    with pytest.raises(OSError) as startup:
        with TestClient(app):
            pytest.fail("startup admitted requests after a watcher fault")
    assert startup.value is failure
    runtime = app.state.space_runtime
    assert runtime._state == "stopped"
    assert runtime.watcher._observer is None and not runtime.watcher._producers


def test_unconfirmed_implicit_storage_remains_inert(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    (root / "Placeholder.md").write_text("# Not the intended vault", encoding="utf-8")
    data = tmp_path / "index"
    app = create_app(settings=implicit(root, data, None))
    with TestClient(app) as client:
        assert client.get("/health/live").json() == {"ok": True}
        assert client.get("/health/ready").status_code == 503
        assert client.get("/health").json()["vault_exists"] is False
        read = client.get("/notes/read", headers=AUTH, params={"path": "Placeholder.md"})
        assert read.json() == {"detail": "space_unavailable"}
        assert client.post("/notes", headers=AUTH, json={"title": "Denied"}).status_code == 503
        assert app.state.space_runtime.scheduler is None
    assert not data.exists()
    assert sorted(p.name for p in root.iterdir()) == ["Placeholder.md"]


@pytest.mark.parametrize("missing", ["default", "research"])
@pytest.mark.parametrize("placeholder", [False, True])
def test_storage_loss_leaves_other_workspaces_usable(settings, backend, missing, placeholder):  # noqa: F811
    settings = policy(settings, sid="default", indexing="enabled")
    settings = policy(settings, sid="research", indexing="enabled")
    workspace = settings.vault_path.parent / missing
    workspace.rename(workspace.with_name(f"{missing}-original"))
    if placeholder:
        workspace.mkdir()
        (workspace / "same.md").write_text("Wrong vault", encoding="utf-8")
    app = create_app(settings=settings)
    with TestClient(app) as client:
        app.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == (503 if missing == "default" else 200)
        missing_read = client.get("/notes/read", headers=AUTH, params={"space": missing, "path": "same.md"})
        assert missing_read.status_code == 503
        healthy = "research" if missing == "default" else "default"
        usable = client.get("/notes/read", headers=AUTH, params={"space": healthy, "path": "same.md"})
        assert usable.json()["result"]["content"] == f"# {healthy}\nIndependent {healthy} notes"
    assert app.state.space_runtime._state == "stopped"
    assert not (workspace.with_name(f"{missing}-data") / "semantic-index.sqlite3").exists()


@contextmanager
def deny_directory_reads(path):
    if os.name == "nt":
        user = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"], text=True)
        sid = user.split(",")[-1].strip().strip('"')
        principal = f"*{sid}"
        subprocess.run(["icacls", path, "/deny", f"{principal}:(RD)"], check=True, capture_output=True)
        try:
            yield
        finally:
            subprocess.run(["icacls", path, "/remove:d", principal], check=True, capture_output=True)
    else:
        path.chmod(0)
        try:
            yield
        finally:
            path.chmod(0o700)


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="permission denial needs an unprivileged user")
def test_inaccessible_secondary_preserves_default_readiness(settings, backend):  # noqa: F811
    settings = policy(settings, sid="default", indexing="enabled")
    secondary = settings.vault_path.parent / "research"
    with deny_directory_reads(secondary):
        with pytest.raises(PermissionError):
            with os.scandir(secondary):
                pass
        app = create_app(settings=settings)
        with TestClient(app) as client:
            app.state.space_runtime.scheduler.wait(timeout=15)
            assert client.get("/health/ready").status_code == 200
            assert client.get("/notes/read", headers=AUTH, params={"path": "same.md"}).status_code == 200
            denied = client.get("/notes/read", headers=AUTH, params={"space": "research", "path": "same.md"})
            assert denied.status_code == 503


def test_storage_lost_between_composition_and_watcher_start_is_isolated(settings, backend):  # noqa: F811
    settings = policy(policy(settings, sid="default", indexing="enabled"), indexing="enabled").model_copy(
        update={"semantic_watch_enabled": True},
    )
    app = create_app(settings=settings)
    default_data = settings.semantic_data_path
    default_data.rename(default_data.with_name("not-mounted"))
    with TestClient(app) as client:
        runtime = app.state.space_runtime
        runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 503
        response = client.get("/notes/read", headers=AUTH, params={"space": "research", "path": "same.md"})
        assert response.status_code == 200
        assert (settings.vault_path.parent / "research-data/semantic-index.sqlite3").is_file()
        assert not default_data.exists()


def test_vault_change_while_waiting_for_write_lock_does_not_create_replacement(tmp_path, backend, monkeypatch):  # noqa: F811
    from app.services import vault

    root, data = tmp_path / "vault", tmp_path / "index"
    root.mkdir()
    data.mkdir()
    configured = implicit(root, data, confirmed_storage(tmp_path / "storage.json", root, data))
    original_lock = vault.coordinated_write

    @contextmanager
    def remove_root_at_lock(path):
        with original_lock(path):
            path.rename(path.with_name("moved-vault"))
            yield

    monkeypatch.setattr(vault, "coordinated_write", remove_root_at_lock)
    app = create_app(settings=configured)
    with TestClient(app) as client:
        app.state.space_runtime.scheduler.wait(timeout=15)
        response = client.post("/notes", headers=AUTH, json={"title": "Denied", "folder": "New/Folder"})
        assert response.status_code == 503
        assert not root.exists()
        assert not list(root.with_name("moved-vault").iterdir())


def test_implicit_warm_index_reuse_preservation_rebuild_and_rollback(tmp_path, backend):  # noqa: F811
    root, data = tmp_path / "vault", tmp_path / "index"
    root.mkdir()
    data.mkdir()
    note = root / "Source.md"
    markdown = b"# Managed Markdown\n\nOne unchanged source note."
    note.write_bytes(markdown)
    receipt = confirmed_storage(tmp_path / "storage.json", root, data)
    prior = implicit(root, data, receipt)
    app = create_app(settings=prior)
    with TestClient(app) as client:
        app.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 200
    assert backend.calls
    backend.calls.clear()

    warm = create_app(settings=prior)
    with TestClient(warm) as client:
        warm.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 200
        assert client.get("/health").json()["indexed_notes"] == 1
    assert backend.calls == []

    db = data / "semantic-index.sqlite3"
    original = db.read_bytes()
    incompatible = implicit(root, data, receipt, semantic_chunk_chars=400)
    candidate = create_app(settings=incompatible)
    with TestClient(candidate) as client:
        candidate.state.space_runtime.scheduler.wait(timeout=15)
        assert client.get("/health/ready").status_code == 503
        assert client.get("/notes/read", headers=AUTH, params={"path": "Source.md"}).status_code == 200
    assert run_index_rebuild(incompatible, output=io.StringIO(), error_output=io.StringIO()) == 1
    assert db.read_bytes() == original
    assert not any(db.with_name(f"{db.name}{suffix}").exists() for suffix in ("-wal", "-shm", "-journal"))

    backup = tmp_path / "stopped-index.sqlite3"
    shutil.copyfile(db, backup)
    assert backup.read_bytes() == original
    destination = tmp_path / "replacement-index"
    destination.mkdir()
    replacement = implicit(root, destination, confirmed_storage(tmp_path / "new-storage.json", root, destination),
                           semantic_chunk_chars=400)
    output = io.StringIO()
    assert run_index_rebuild(replacement, output=output, error_output=io.StringIO()) == 0
    assert "Status: ready" in output.getvalue()
    assert (destination / db.name).is_file() and db.read_bytes() == backup.read_bytes()
    assert note.read_bytes() == markdown

    # Stopped-service restoration uses the original binding and configuration.
    os.replace(backup, db)
    assert db.read_bytes() == original
    assert run_status(prior, output=io.StringIO()) == 0
    assert SemanticRepository(db).read_immutable_status().indexed_notes == 1
    assert note.read_bytes() == markdown
