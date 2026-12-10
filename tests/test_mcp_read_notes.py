"""VB-160 production MCP paths and request-local bounds."""

import json
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from app.core.resource_cleanup import VaultResources
from app.main import create_app
from app.mcp_read_notes import MAX_RESULT_BYTES, execute_read_notes
from app.services.knowledge_spaces import SpaceError, SpacePolicyResolver
from app.services.scoped_budget import CancellationToken
from app.services.space_admission import ScopedOperationAdmission
from app.services.vault import VaultService
from tests.test_public_space_composition import (
    capture_frames,
    frame,
    http,
    policy,
)
from tests.test_public_space_composition import settings as settings

TRANSPORTS = ["stdio", "2026-07-28", "2025-11-25"]


def batch_frame(transport, paths, **scope):
    return frame("read_notes", {"paths": paths, **scope},
                 version="2026-07-28" if transport == "stdio" else transport)


def read_result(response):
    result = response["result"]
    assert not result.get("isError"), result
    structured = result["structuredContent"]
    assert json.loads(result["content"][0]["text"]) == structured
    return structured["space_id"], structured["result"]["notes"]


def assert_error(response, code):
    result = response["result"]
    assert result["isError"] and "structuredContent" not in result
    assert result["content"] == [{"type": "text", "text": f"{code}: Operation failed."}]


@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize("named", [False, True])
def test_order_partial_failures_and_scope(settings, transport, named):
    if not named:
        settings = policy(settings, "default", indexing="enabled")
    configured = type(settings)(**{**settings.model_dump(), "mcp_http_enabled": True, "max_note_bytes": 64,
        "storage_identity_file": settings.storage_identity_file,
        "knowledge_spaces_json": settings.knowledge_spaces_json if named else None})
    for folder in ("default", "research"):
        root = settings.vault_path.parent / folder
        (root / "Notes" / "Café.md").write_bytes('# café 🌍\r\n"quotes" \\ backslash'.encode())
        (root / "large.md").write_bytes(b"x" * 65)
    paths = ["Notes/Café.md", "missing.md", "same.md", "large.md"]
    scope = "research" if named else "default"
    direct = frame(arguments={"path": paths[0], "space": scope},
                   version="2026-07-28" if transport == "stdio" else transport)
    omitted, selected, all_missing, single = capture_frames(configured, transport, [
        batch_frame(transport, paths), batch_frame(transport, paths, space=scope),
        batch_frame(transport, ["missing.md", "large.md"]), direct,
    ])
    for response, sid in ((omitted, "default"), (selected, scope)):
        assert read_result(response) == (sid, [
            {"status": "ok", "path": paths[0], "content": '# café 🌍\n"quotes" \\ backslash'},
            {"status": "note_unavailable"},
            {"status": "ok", "path": "same.md", "content": f"# {sid}\nIndependent {sid} notes"},
            {"status": "size_limit"},
        ])
    assert read_result(all_missing) == ("default", [{"status": "note_unavailable"}, {"status": "size_limit"}])
    assert single["result"]["structuredContent"]["result"]["content"] == read_result(selected)[1][0]["content"]


@pytest.mark.parametrize("transport", TRANSPORTS)
def test_denials_and_duplicate_json_at_transport(settings, transport):
    configured = policy(settings, "default", read="deny", write="deny").model_copy(update={"mcp_http_enabled": True})
    valid = batch_frame(transport, ["same.md"])
    duplicate = valid.replace(b'"paths":', b'"paths":["untrusted.md"],"paths":')
    duplicate_name = valid.replace(b'"name": "read_notes"', b'"name": "read_notes", "name": "read_note"')
    tainted = [duplicate, duplicate_name, valid.replace(b'"same.md"', b'"bad\\ud800.md"'),
               valid.replace(b'"same.md"', b"1e400")]
    if transport == "stdio":
        tainted.append(valid.replace(b'"same.md"', b'"bad\xff.md"'))
    denied, unknown, good, *bad = capture_frames(configured, transport, [
        valid, batch_frame(transport, ["same.md"], space="unknown"),
        batch_frame(transport, ["same.md"], space="research"), *tainted,
    ])
    assert_error(denied, "scope_not_allowed")
    assert_error(unknown, "scope_not_allowed")
    assert read_result(good)[0] == "research"
    for rejected in bad:
        assert_error(rejected, "invalid_request")


@pytest.mark.parametrize("arguments,code", [
    ({}, "invalid_request"),
    ({"paths": []}, "invalid_request"),
    ({"paths": ["same.md"] * 9}, "invalid_request"),
    ({"paths": ["same.md", "same.md"]}, "invalid_request"),
    ({"paths": ["same.md", None]}, "invalid_request"),
    ({"paths": ["same.md", "é" * 511 + ".md"]}, "invalid_request"),
    ({"paths": ["same.md", "Notes/../same.md"]}, "invalid_request"),
    ({"paths": ["same.md", "Notes//same.md"]}, "invalid_request"),
    ({"paths": ["same.md", "C:same.md"]}, "invalid_request"),
    ({"paths": ["same.md", "/same.md"]}, "invalid_request"),
    ({"paths": ["same.md", "Notes\\same.md"]}, "invalid_request"),
    ({"paths": ["same.md", "bad\x7f.md"]}, "invalid_request"),
    ({"paths": ["same.md"], "extra": False}, "invalid_request"),
    ({"paths": ["same.md"], "space": None}, "invalid_scope"),
    ({"paths": ["same.md"], "space": "*"}, "invalid_scope"),
    ({"paths": ["same.md"], "spaces": ["default"]}, "invalid_scope"),
    ({"paths": ["same.md"], "scope": {"space": "default"}}, "invalid_scope"),
    ({"paths": ["same.md"], "space": "default", "space_id": "research"}, "invalid_scope"),
])
def test_invalid_arguments_do_no_policy_or_owner_work(settings, monkeypatch, arguments, code):
    def forbidden(*args, **kwargs):
        pytest.fail("invalid batch entered policy, admission or the note owner")

    configured = settings.model_copy(update={"mcp_http_enabled": True})
    with TestClient(create_app(settings=configured)) as client:
        monkeypatch.setattr(SpacePolicyResolver, "authorize_read", forbidden)
        monkeypatch.setattr(ScopedOperationAdmission, "operation", forbidden)
        monkeypatch.setattr(VaultService, "root_binding_identity", forbidden)
        monkeypatch.setattr(VaultService, "read_note", forbidden)
        assert_error(http(client, frame("read_notes", arguments)).json(), code)


@pytest.mark.parametrize("space,code", [
    ("unknown", "scope_not_allowed"), ("default", "scope_not_allowed"), ("research", "capability_unavailable"),
])
def test_policy_denial_does_no_owner_or_admission_work(settings, monkeypatch, space, code):
    def forbidden(*args, **kwargs):
        pytest.fail("policy denial entered admission or the note owner")

    configured = policy(policy(settings, "default", read="deny", write="deny"), capabilities=["list_notes"])
    with TestClient(create_app(settings=configured.model_copy(update={"mcp_http_enabled": True}))) as client:
        monkeypatch.setattr(ScopedOperationAdmission, "operation", forbidden)
        monkeypatch.setattr(VaultService, "root_binding_identity", forbidden)
        monkeypatch.setattr(VaultService, "read_note", forbidden)
        assert_error(http(client, batch_frame("2026-07-28", ["same.md"], space=space)).json(), code)


def test_eight_paths_and_exact_utf8_bound(settings):
    eight = ["same.md", *[f"absent-{index}.md" for index in range(6)],
             "/".join(["é" * 100] * 5 + ["é" * 8 + ".md"])]
    # The missing path exercises input byte validation without requiring
    # filesystem support for its full length.
    assert len(eight[-1].encode()) == 1024
    response, = capture_frames(settings, "stdio", [batch_frame("stdio", eight)])
    _, rows = read_result(response)
    assert rows[0]["status"] == "ok"
    assert rows[1:] == [{"status": "note_unavailable"}] * 7


def compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode()


def at_limit():
    # An escaped newline adds one more byte than a plain ASCII character in the
    # double representation. Use it to match either parity of the target size.
    row = {"status": "ok", "path": "budget.md", "content": 'é🌍"\\'}
    structured = {"space_id": "default", "result": {"notes": [row]}}

    def size():
        return len(compact({"content": [{"type": "text", "text": compact(structured).decode()}],
                            "structuredContent": structured, "isError": False, "resultType": "complete"}))

    if (MAX_RESULT_BYTES - size()) % 2:
        row["content"] += "\n"
    row["content"] += "x" * ((MAX_RESULT_BYTES - size()) // 2)
    assert size() == MAX_RESULT_BYTES
    return row["content"]


@pytest.mark.parametrize("transport", TRANSPORTS)
def test_serialized_budget_exact_and_one_byte_over(settings, transport):
    configured = settings.model_copy(update={"mcp_http_enabled": True})
    content = at_limit()
    (settings.vault_path / "budget.md").write_bytes(content.encode())
    # A newline consumes five bytes across the two representations.
    (settings.vault_path / "overxx.md").write_bytes((content[:-2] + "\n").encode())
    ok, overflow = capture_frames(configured, transport, [
        batch_frame(transport, ["budget.md"]), batch_frame(transport, ["overxx.md", "same.md"]),
    ])
    assert read_result(ok)[1][0]["content"] == content
    assert len(compact({"isError": False, "resultType": "complete", **ok["result"]})) == MAX_RESULT_BYTES
    assert len(json.dumps(ok["result"], ensure_ascii=False, separators=(",", ":")).encode()) <= MAX_RESULT_BYTES
    assert_error(overflow, "size_limit")


def test_source_and_aggregate_overflow_stop_before_more_reads(settings, monkeypatch):
    configured = settings.model_copy(update={"mcp_http_enabled": True, "max_note_bytes": 16 * MAX_RESULT_BYTES})
    root = settings.vault_path
    (root / "source.md").write_bytes(b"x" * (MAX_RESULT_BYTES + 1))
    (root / "okfirst.md").write_bytes(b"a" * 32_000)
    (root / "budget.md").write_bytes(at_limit().encode())
    calls = []
    original = VaultService.read_note

    def record(self, path, **kwargs):
        calls.append(path)
        return original(self, path, **kwargs)

    monkeypatch.setattr(VaultService, "read_note", record)
    with TestClient(create_app(settings=configured)) as client:
        real_stream = VaultResources.stream

        @contextmanager
        def metadata_only(self, *args, **kwargs):
            with real_stream(self, *args, **kwargs) as stream:
                # The oversized file may be opened for fstat only.
                monkeypatch.setattr(stream, "read", lambda *args: pytest.fail("oversized source was loaded"))
                yield stream

        with monkeypatch.context() as patch:
            patch.setattr(VaultResources, "stream", metadata_only)
            assert_error(http(client, batch_frame("2026-07-28", ["source.md", "same.md"])).json(), "size_limit")
        assert calls == ["source.md"]
        calls.clear()
        assert_error(http(client, batch_frame("2026-07-28", ["okfirst.md", "budget.md", "same.md"])).json(),
                     "size_limit")
        assert calls == ["okfirst.md", "budget.md"]


def test_unavailable_discards_prior_rows_and_stops(settings, monkeypatch):
    configured = settings.model_copy(update={"mcp_http_enabled": True})
    (settings.vault_path / "bad.md").write_bytes(b"\xff")
    calls = []
    original = VaultService.read_note

    def record(self, path, **kwargs):
        calls.append(path)
        return original(self, path, **kwargs)

    monkeypatch.setattr(VaultService, "read_note", record)
    with TestClient(create_app(settings=configured)) as client:
        assert_error(http(client, batch_frame("2026-07-28", ["same.md", "bad.md", "later.md"])).json(),
                     "space_unavailable")
    assert calls == ["same.md", "bad.md"]


def test_cancellation_prevents_next_read(settings, monkeypatch):
    token = CancellationToken()
    calls = []
    original = VaultService.read_note

    def read(self, path, **kwargs):
        calls.append(path)
        result = original(self, path, **kwargs)
        token.cancel()
        return result

    monkeypatch.setattr(VaultService, "read_note", read)
    app = create_app(settings=settings.model_copy(update={"mcp_http_enabled": True}))
    with TestClient(app), pytest.raises(SpaceError) as error:
        execute_read_notes(app.state.mcp_server._vaultbridge_operations, {"paths": ["same.md", "later.md"]},
                           cancel=token)
    assert error.value.category == "operation_cancelled"
    assert calls == ["same.md"]


def test_symlink_alias_and_escape_are_unavailable(settings):
    root = settings.vault_path
    try:
        (root / "alias.md").symlink_to(root / "same.md")
        (root / "escape.md").symlink_to(root.parent / "research" / "same.md")
    except OSError as exc:
        pytest.skip(f"symlink creation unavailable: {type(exc).__name__}")
    response, = capture_frames(settings, "stdio", [batch_frame("stdio", ["alias.md", "escape.md", "same.md"])])
    assert read_result(response) == ("default", [
        {"status": "note_unavailable"}, {"status": "note_unavailable"},
        {"status": "ok", "path": "same.md", "content": "# default\nIndependent default notes"},
    ])


@pytest.mark.parametrize("transport", ["stdio", "2026-07-28"])
def test_symlink_loop_does_not_abort_batch(settings, transport):
    root = settings.vault_path
    try:
        (root / "loop.md").symlink_to("peer.md")
        (root / "peer.md").symlink_to("loop.md")
    except OSError as exc:
        pytest.skip(f"symlink creation unavailable: {type(exc).__name__}")
    configured = settings.model_copy(update={"mcp_http_enabled": True})
    response, = capture_frames(configured, transport, [batch_frame(transport, ["loop.md", "same.md"])])
    assert read_result(response) == ("default", [
        {"status": "note_unavailable"},
        {"status": "ok", "path": "same.md", "content": "# default\nIndependent default notes"},
    ])


@pytest.mark.parametrize("reason,status", [
    ("Symlink loop from 'private-path'", "note_unavailable"),
    ("unrelated resolver failure", "internal_error"),
])
def test_resolution_runtime_errors_are_classified_narrowly(settings, monkeypatch, reason, status):
    resolve = VaultService.resolve_path

    def resolve_path(self, path):
        if path == "loop.md":
            raise RuntimeError(reason)
        return resolve(self, path)

    configured = settings.model_copy(update={"mcp_http_enabled": True})
    with TestClient(create_app(settings=configured)) as client:
        monkeypatch.setattr(VaultService, "resolve_path", resolve_path)
        response = http(client, batch_frame("2026-07-28", ["loop.md", "same.md"])).json()
        if status == "internal_error":
            assert_error(response, status)
        else:
            assert read_result(response)[1] == [
                {"status": status},
                {"status": "ok", "path": "same.md", "content": "# default\nIndependent default notes"},
            ]
