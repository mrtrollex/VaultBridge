"""VB-033 section boundaries, optimistic replacement and public MCP transport contract."""

import errno
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services import vault
from app.services.knowledge_spaces import Capability, QualifiedPath, SpaceError, SpaceId, WriteScope
from app.services.scoped_budget import CancellationToken
from app.services.space_operations import SpaceOperations
from app.services.vault import (
    NoteConflictError,
    NoteNotFoundError,
    SectionWriteError,
    VaultService,
    VaultValidationError,
)
from tests.test_mcp_http import RecordingIndexer
from tests.test_public_space_composition import frame, http, policy, stdio
from tests.test_public_space_composition import settings as settings


def digest(value):
    return hashlib.sha256(value).hexdigest()


def edit(source, replacement="New", **options):
    return dict(path="same.md", heading="Target", heading_level=1, replacement_markdown=replacement,
                expected_content_sha256=digest(source)) | options


@pytest.fixture
def note(tmp_path):
    return VaultService(vault_root=tmp_path, max_note_bytes=2048), tmp_path / "same.md"


@pytest.mark.parametrize(("original", "replacement", "expected"), [
    (b"# Target\nold\n# Other\nstay\n", "a\nb", b"# Target\na\nb\n# Other\nstay\n"),
    (b"# Target\nold", "new\n\n", b"# Target\nnew"),
    (b"# Target\n", "new", b"# Target\nnew\n"),
    (b"# Target\nold\n", "old\n", b"# Target\nold\n"),
    (
        "\ufeff---\r\nkey: |\r\n  # Target\r\n...\nPréface\n# Target ###\r\nold\r\n## Child\nKeep æ\n"
        "# Other\n~~~md\n# Target\n~~~\n## Target\nStay".encode(),
        "Nový\r\n- item\n~~~md\n# Target\n~~~",
        "\ufeff---\r\nkey: |\r\n  # Target\r\n...\nPréface\n# Target ###\r\nNový\r\n- item\r\n"
        "~~~md\r\n# Target\r\n~~~\r\n## Child\nKeep æ\n# Other\n~~~md\n# Target\n~~~\n## Target\nStay".encode(),
    ),
])
def test_exact_bytes_and_noop_identity(note, original, replacement, expected):
    service, path = note
    path.write_bytes(original)
    identity = path.stat()
    result = service.update_note_section(**edit(original, replacement))
    assert result.path == "same.md"
    assert result.status == ("unchanged" if expected == original else "updated")
    assert result.content_sha256 == digest(expected)
    assert path.read_bytes() == expected
    if expected == original:
        assert path.stat().st_ino == identity.st_ino
        assert path.stat().st_mtime_ns == identity.st_mtime_ns
    else:
        assert path.stat().st_ino != identity.st_ino
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize(("source", "replacement"), [
    (b"# Target\nold\n# Target\nother\n", "new"),
    (b"# target\nold\n", "new"),
    (b"# Other\n~~~\n# Target\n~~~\n", "new"),
    (b"# Other\n- item\nlazy continuation\n  # Target\n  old\n", "new"),
    (b"---\nkey: value\n# Target\nold\n", "new"),
    (b"# Target", "new"),
    (b"# Target\nold\r\n", "new"),
    (b"# Target\nold\r", "new"),
    (b"# Target\n\xff\n", "new"),
    (b"# Target\nold\nTitle\n=====\n", "new"),
    (b"<!--\n# Target\nold\n-->\n", "new"),
    (b"%%\n# Target\nold\n%%\n", "new"),
    (b"<pre>\n# Target\nold\n</pre>\n", "new"),
    (b"# Target\nold\n", "   "),
    (b"# Target\nold\n", "## New child"),
    (b"# Target\nold\n", "> ## New quoted heading"),
    (b"# Target\nold\n", "New heading\n---"),
    (b"# Target\nold\n", "~~~\n# old"),
    (b"# Target\nold\n", "~~~text\nbody\n~~~\u00a0"),
    (b"# Target\nold\n", " <!-- unclosed"),
    (b"# Target\nold\n", "foo\rbar"),
    (b"# Target\nold\n", "a" * 2048),
])
def test_refuses_unsupported_mutations(note, source, replacement):
    service, path = note
    path.write_bytes(source)
    with pytest.raises(SectionWriteError, match="validation_error"):
        service.update_note_section(**edit(source, replacement))
    assert path.read_bytes() == source
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("marker", [b"-", b"+", b"*", b"1.", b"1)"])
def test_empty_list_item_cannot_supply_a_section_target(note, marker):
    service, path = note
    source = marker + b"\n" + b" " * (len(marker) + 1) + b"# Target\nold\n"
    path.write_bytes(source)
    with pytest.raises(SectionWriteError, match="validation_error"):
        service.update_note_section(**edit(source))
    assert path.read_bytes() == source
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("marker", ["-", "+", "*", "1.", "1)"])
def test_replacement_cannot_nest_a_preserved_heading_under_an_empty_list_item(note, marker):
    service, path = note
    child = b" " * (len(marker) + 1) + b"## Child\npreserved\n"
    source = b"# Target\nold\n" + child
    path.write_bytes(source)
    with pytest.raises(SectionWriteError, match="validation_error"):
        service.update_note_section(**edit(source, marker))
    assert path.read_bytes() == source
    assert list(path.parent.iterdir()) == [path]


def test_canonical_paths_missing_and_symlink(note):
    service, path = note
    initial = b"# Target\nold\n"
    path.write_bytes(initial)
    for rejected in ("./same.md", "../same.md", "SAME.md", "same.md:alternate", str(path)):
        with pytest.raises(VaultValidationError):
            service.update_note_section(**edit(initial, path=rejected))
    with pytest.raises(NoteNotFoundError):
        service.update_note_section(**edit(initial, path="missing.md"))
    link = path.with_name("alias")
    actual_dir = path.with_name("actual")
    actual_dir.mkdir()
    (actual_dir / "same.md").write_bytes(initial)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(actual_dir)], check=True, capture_output=True)
    else:
        link.symlink_to(actual_dir, target_is_directory=True)
    with pytest.raises(VaultValidationError):
        service.update_note_section(**edit(initial, path="alias/same.md"))
    with pytest.raises(VaultValidationError):
        service.read_note("alias/same.md", include_content_sha256=True)
    assert path.read_bytes() == initial
    assert (actual_dir / "same.md").read_bytes() == initial


def test_competing_cooperative_writes_have_one_winner(note):
    service, path = note
    initial = b"# Target\nold\n"
    path.write_bytes(initial)
    start = Barrier(2)

    def run(replacement):
        start.wait(timeout=10)
        try:
            return service.update_note_section(**edit(initial, replacement)).status
        except NoteConflictError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(run, ("One", "Two"))) == ["conflict", "updated"]
    assert path.read_bytes() in {b"# Target\nOne\n", b"# Target\nTwo\n"}
    with pytest.raises(NoteConflictError):
        service.update_note_section(**edit(initial))


def test_stale_revision_is_refused_before_parsing_live_markdown(note):
    service, path = note
    invalid = b"# Target\n\xff\n"
    path.write_bytes(invalid)
    with pytest.raises(NoteConflictError):
        service.update_note_section(**edit(b"# Target\nold\n"))
    assert path.read_bytes() == invalid


def observe_dispatch(monkeypatch, before=None, after=None):
    calls = []
    module, name = (vault, "replace_windows_staged_file") if os.name == "nt" else (os, "replace")
    original = getattr(module, name)

    def dispatch(*args, **kwargs):
        calls.append(True)
        if before is not None:
            before()
        original(*args, **kwargs)
        if after is not None:
            after()

    monkeypatch.setattr(module, name, dispatch)
    return calls


def fail_dispatch():
    raise OSError(errno.EIO, "probe")


@pytest.mark.parametrize("event", ["external", "cancel", "stage_failure", "stage_identity_changed"])
def test_precommit_checks_leave_original_or_external_edit_intact(note, monkeypatch, event):
    service, path = note
    initial = b"# Target\nold\n## Child\noriginal\n"
    changed = initial.replace(b"original", b"external")
    path.write_bytes(initial)
    cancellation = CancellationToken()
    dispatched = observe_dispatch(monkeypatch)
    fsync, stat = os.fsync, os.stat
    syncs = []
    stat_calls = []

    def stage_sync(fd):
        fsync(fd)
        syncs.append(True)
        if event == "external":
            path.write_bytes(changed)
        elif event == "cancel":
            cancellation.cancel()
        elif event == "stage_failure":
            raise OSError(errno.ENOSPC, "probe")

    def stage_stat(entry, *args, **kwargs):
        actual = stat(entry, *args, **kwargs)
        if (event == "stage_identity_changed" and ".vaultbridge-" in str(entry) and not stat_calls):
            stat_calls.append(True)
            return stat(path)
        return actual

    monkeypatch.setattr(os, "fsync", stage_sync)
    monkeypatch.setattr(os, "stat", stage_stat)
    expected_error = {"external": NoteConflictError, "cancel": SpaceError, "stage_failure": SectionWriteError,
                      "stage_identity_changed": SectionWriteError}[event]
    with pytest.raises(expected_error) as error:
        service.update_note_section(**edit(initial), cancel=cancellation)
    if event.startswith("stage"):
        assert error.value.category == "write_unavailable"
    assert syncs == [True] and not dispatched
    assert path.read_bytes() == (changed if event == "external" else initial)
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("after", [False, True])
def test_dispatch_error_is_unknown_without_retry(note, monkeypatch, after):
    service, path = note
    initial = b"# Target\nold\n"
    path.write_bytes(initial)
    calls = (observe_dispatch(monkeypatch, after=fail_dispatch) if after
             else observe_dispatch(monkeypatch, before=fail_dispatch))
    with pytest.raises(SectionWriteError, match="commit_unknown"):
        service.update_note_section(**edit(initial))
    assert calls == [True]
    assert path.read_bytes() == (b"# Target\nNew\n" if after else initial)
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("transport", ["stdio", "2026-07-28", "2025-11-25"])
@pytest.mark.parametrize("named", [False, True])
def test_public_transports_read_same_bytes_and_edit_exact_space(settings, transport, named):
    selected = settings.vault_path.parent / "research" / "same.md"
    default = settings.vault_path / "same.md"
    original = b"# Target\r\nold\r\n"
    plain_lf = original.replace(b"\r\n", b"\n")
    default.write_bytes(plain_lf if named else original)
    (settings.vault_path / "lf.md").write_bytes(plain_lf)
    selected.write_bytes(original)
    if not named:
        settings = policy(settings, "default", indexing="enabled")
    configured = Settings(**(settings.model_dump() | {"mcp_write_enabled": True, "mcp_http_enabled": True,
        "storage_identity_file": settings.storage_identity_file,
        "knowledge_spaces_json": settings.knowledge_spaces_json if named else None}))
    scope = {"space": "research"} if named else {}
    version = "2026-07-28" if transport == "stdio" else transport
    calls = [
        frame("read_note", {"path": "same.md", **scope}, version=version),
        frame("read_note", {"path": "same.md", "include_content_sha256": False, **scope}, version=version),
        frame("read_note", {"path": "same.md", "include_content_sha256": True, **scope}, version=version),
        frame("read_note", {"path": "lf.md", "include_content_sha256": True}, version=version),
        frame("update_note_section", edit(original) | scope, version=version),
        frame("update_note_section", edit(original) | scope, version=version),
    ]
    if named:
        calls.append(frame("update_note_section", edit(plain_lf, "Default change"), version=version))
    if transport == "stdio":
        results = stdio(configured, calls)
    else:
        owners = {} if named else {"semantic_indexer": RecordingIndexer()}
        with TestClient(create_app(settings=configured, **owners)) as client:
            results = [http(client, call, version=version).json() for call in calls]
    default_read, explicit_false, revision, revision_lf, updated = (
        value["result"]["structuredContent"] for value in results[:5]
    )
    if named:
        assert revision["space_id"] == updated["space_id"] == "research"
        default_read, explicit_false, revision, updated = (
            value["result"] for value in (default_read, explicit_false, revision, updated)
        )
    assert default_read == explicit_false
    assert set(default_read) == {"path", "content", "mime_type", "resource_uri"}
    assert default_read["content"] == revision["content"] == revision_lf["content"] == plain_lf.decode()
    assert revision["content_sha256"] == digest(original)
    assert revision_lf["content_sha256"] == digest(plain_lf) != revision["content_sha256"]
    output = b"# Target\r\nNew\r\n"
    assert updated == dict(path="same.md", status="updated", content_sha256=digest(output))
    assert results[5]["result"]["isError"]
    assert results[5]["result"]["content"][0]["text"].startswith("note_conflict:")
    assert digest(output) not in json.dumps(results[5])
    assert (selected if named else default).read_bytes() == output
    if named:
        assert results[6]["result"]["structuredContent"]["status"] == "updated"
        assert default.read_bytes() == b"# Target\nDefault change\n"
    else:
        assert selected.read_bytes() == original


@pytest.mark.parametrize("restriction", ["read", "write", "read_note", "update_note_section"])
def test_denial_precedes_vault_access(settings, monkeypatch, restriction):
    grant = ({"read": "deny", "write": "deny"} if restriction == "read" else {"write": "deny"}
             if restriction == "write" else
             {"capabilities": [cap.value for cap in Capability if cap.value != restriction]})
    restricted = policy(settings, **grant).model_copy(update={"mcp_write_enabled": True, "mcp_http_enabled": True})

    def forbidden(*args, **kwargs):
        pytest.fail("section update reached filesystem owner")

    with TestClient(create_app(settings=restricted)) as client:
        monkeypatch.setattr(SpaceOperations, "_owners", forbidden)
        response = http(client, frame("update_note_section", edit(b"source") | {"space": "research"})).json()
    assert response["result"]["isError"]
    assert response["result"]["content"][0]["text"].startswith(
        "scope_not_allowed:" if restriction in {"read", "write"} else "capability_unavailable:"
    )


@pytest.mark.parametrize(("extra", "code"), [
    ({"spaces": ["research"]}, "invalid_scope"),
    ({"space_id": "research"}, "invalid_scope"),
    ({"space": "missing"}, "scope_not_allowed"),
    ({"heading_level": True}, "validation_error"),
    ({"expected_content_sha256": "A" * 64}, "validation_error"),
    ({"other": "field"}, "validation_error"),
])
def test_invalid_raw_update_cannot_reach_the_owner(settings, monkeypatch, extra, code):
    configured = settings.model_copy(update={"mcp_write_enabled": True, "mcp_http_enabled": True})

    def forbidden(*args, **kwargs):
        pytest.fail("invalid update reached filesystem owner")

    with TestClient(create_app(settings=configured)) as client:
        monkeypatch.setattr(SpaceOperations, "_owners", forbidden)
        result = http(client, frame("update_note_section", edit(b"source") | extra)).json()["result"]
        assert result["isError"] and result["content"][0]["text"].startswith(code + ":")


@pytest.mark.parametrize("transport", ["stdio", "2026-07-28"])
def test_default_update_rejects_duplicate_revision_field(settings, transport):
    configured = settings.model_copy(update={"mcp_write_enabled": True, "mcp_http_enabled": True})
    path = settings.vault_path / "same.md"
    original = b"# Target\nold\n"
    path.write_bytes(original)
    body = frame("update_note_section", edit(original))
    body = body.replace(b'"expected_content_sha256":', b'"expected_content_sha256":"bad","expected_content_sha256":')
    if transport == "stdio":
        response, = stdio(configured, [body])
    else:
        with TestClient(create_app(settings=configured)) as client:
            response = http(client, body).json()
    assert response["result"]["isError"]
    assert response["result"]["content"][0]["text"].startswith("invalid_request:")
    assert path.read_bytes() == original


def test_legacy_enqueue_failure_cannot_erase_confirmed_result(settings):
    class FailingIndexer(RecordingIndexer):
        def enqueue(self, path):
            super().enqueue(path)
            raise RuntimeError("index unavailable")

    indexer = FailingIndexer()
    configured = Settings(**(settings.model_dump() | {"knowledge_spaces_json": None,
                                                       "mcp_write_enabled": True, "mcp_http_enabled": True}))
    path = settings.vault_path / "same.md"
    original = b"# Target\nold\n"
    path.write_bytes(original)
    with TestClient(create_app(settings=configured, semantic_indexer=indexer)) as client:
        result = http(client, frame("update_note_section", edit(original))).json()["result"]
    assert not result.get("isError")
    assert result["structuredContent"]["status"] == "updated"
    assert indexer.paths == ["same.md"]
    assert path.read_bytes() == b"# Target\nNew\n"


def test_only_confirmed_changed_commit_enqueues_exact_binding(settings, monkeypatch):
    authority = settings.vault_path.parent / "research" / "same.md"
    original = b"# Target\nold\n"
    authority.write_bytes(original)
    app = create_app(settings=settings)
    runtime = app.state.space_runtime
    selected = WriteScope(SpaceId("research"))
    hits = []

    def fail_enqueue(binding, path, *, legacy):
        hits.append((QualifiedPath(binding.space_id, path), legacy))
        return False

    monkeypatch.setattr("app.services._space_writes.enqueue", fail_enqueue)
    with TestClient(app):
        assert runtime.operations.update_note_section(selected, edit(original, "old")).result.status == "unchanged"
        assert not hits
        updated = runtime.operations.update_note_section(selected, edit(original)).result
        assert updated.status == "updated"
        assert authority.read_bytes() == b"# Target\nNew\n"
        with pytest.raises(NoteConflictError):
            runtime.operations.update_note_section(selected, edit(original))
        observe_dispatch(monkeypatch, after=fail_dispatch)
        with pytest.raises(SectionWriteError, match="commit_unknown"):
            runtime.operations.update_note_section(selected, edit(authority.read_bytes(), "Uncertain"))
    assert hits == [(QualifiedPath(SpaceId("research"), "same.md"), False)]
