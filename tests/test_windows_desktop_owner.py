"""Verify the tray owner's composition and failure fence without a live shell."""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from app.core.storage_identity import StorageUnavailableError, confirm_directory
from app.services.knowledge_spaces import Capability, SpaceError, SpaceId, WriteScope
from app.services.space_admission import ScopedOperationAdmission
from app.services.vault import VaultService
from scripts.windows import quick_setup

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Native Windows per-user ownership")


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(quick_setup.__file__).parent))
    import desktop

    home, vault = tmp_path / "home", tmp_path / "vault"
    home.mkdir()
    vault.mkdir()
    quick_setup.save_confirmation(home, confirm_directory(vault, mounted=False))
    desktop.ipc.provision(home)
    level = logging.root.manager.disable
    try:
        with patch.dict(os.environ, {"MCP_WRITE_ENABLED": "true", "MCP_HTTP_ENABLED": "true",
                                     "SEMANTIC_WATCH_ENABLED": "true", "APP_STATE_PATH": str(tmp_path / "other")}):
            yield desktop.Owner(home), vault
    finally:
        logging.disable(level)


def test_open_only_confirmed_folder_and_release_after_runtime(desktop, monkeypatch):
    owner, vault = desktop
    opened = Mock()
    monkeypatch.setattr(os, "startfile", opened)
    seen = []

    async def verify():
        runtime = owner.runtime
        assert runtime.admission.running and owner.handle is not None
        assert runtime.resource is runtime.scheduler is runtime.watcher is None
        assert not (owner.settings.mcp_write_enabled or owner.settings.mcp_http_enabled
                    or owner.settings.semantic_watch_enabled or owner.settings.app_state_path)
        scope = WriteScope(SpaceId("default"))
        for capability in (Capability.CREATE_NOTE, Capability.APPEND_NOTE, Capability.UPDATE_NOTE_SECTION,
                           Capability.CAPTURE):
            with pytest.raises(SpaceError, match="unknown_or_denied_space"):
                runtime.resolver.authorize_write(scope, capability)
        with pytest.raises(SpaceError, match="indexing_disabled"):
            runtime.resolver.authorize_index(scope)
        owner.status = "Running"
        owner._open()
        opened.assert_called_once_with(vault, "explore")
        vault.rename(vault.with_name("original"))
        vault.mkdir()
        owner._open()
        assert owner.status == "Unavailable" and opened.call_count == 1
        seen.append(True)

    owner._serve = verify
    owner._run()
    assert seen and owner.runtime._state == "stopped" and owner.status == "Stopped"
    assert not (owner.home / "desktop/owner").exists() and not (owner.home / "state").exists()
    replacement = type(owner)(owner.home)
    replacement.run()
    assert replacement.status == "Unavailable" and replacement.runtime is None


def lose_vault_before_publication(owner, vault):
    original = vault.with_name("original")
    verify = owner._verify

    def check():
        if owner.runtime is not None:
            vault.rename(original)
        verify()

    owner._verify = check
    return original


@pytest.mark.parametrize("stage", [
    "configuration", "composition", "enumeration", "runtime_start", "runtime_interrupt",
    "second_listener", "late_storage", "late_acl", "late_interrupt", "publication", "first_wait",
])
def test_failed_start_releases_clean_owner_and_allows_relaunch(desktop, monkeypatch, stage):
    import desktop_pipe as ipc
    import tray

    owner, vault = desktop
    record = owner.home / "desktop/owner"
    error = KeyboardInterrupt(stage) if stage.endswith("_interrupt") else RuntimeError(stage)
    closed = []
    release = ipc.Listener.__exit__

    def close(listener, *args):
        release(listener, *args)
        assert owner.handle is not None and record.exists() and not owner.runtime.admission.running
        closed.append(listener)

    with monkeypatch.context() as change:
        publish = Mock(wraps=ipc.publish) if stage == "first_wait" else Mock(side_effect=error)
        change.setattr(ipc, "publish", publish)
        change.setattr(ipc.Listener, "__exit__", close)
        if stage == "configuration":
            change.setattr("quick_setup.configure", Mock(side_effect=error))
        elif stage == "composition":
            error = LookupError(stage)
            change.setattr("app.services.space_runtime.SpaceRuntime", Mock(side_effect=error))
        elif stage == "enumeration":
            scandir = os.scandir

            def deny(path):
                if path == vault:
                    raise PermissionError
                return scandir(path)

            change.setattr(os, "scandir", deny)
        elif stage in ("runtime_start", "runtime_interrupt"):
            change.setattr(ScopedOperationAdmission, "open", Mock(side_effect=error))
        elif stage == "second_listener":
            create = ipc.listener

            def listener(name, first):
                if not first:
                    raise error
                return create(name, first)

            change.setattr(ipc, "listener", listener)
        elif stage == "late_storage":
            original = lose_vault_before_publication(owner, vault)
        elif stage in ("late_acl", "late_interrupt"):
            lookup = ipc.security.GetNamedSecurityInfo
            if stage == "late_acl":
                error = ipc.pywintypes.error(5, "GetNamedSecurityInfo", "Access denied")

            def denied_acl(*args):
                if owner.runtime is not None:
                    raise error
                return lookup(*args)

            change.setattr(ipc.security, "GetNamedSecurityInfo", denied_acl)
        elif stage == "first_wait":
            change.setattr(owner.stopping, "wait", Mock(side_effect=error))
        owner.run()
    assert publish.call_count == int(stage in ("publication", "first_wait"))
    expected = {"configuration": 0, "composition": 0, "enumeration": 0, "runtime_start": 0,
                "runtime_interrupt": 0, "second_listener": 1}
    assert len(closed) == len(set(closed)) == expected.get(stage, ipc.LIMIT)
    assert owner.done.is_set() and owner.sessions == 0
    if stage in ("configuration", "composition"):
        assert owner.runtime is None
    else:
        assert owner.runtime._state == "stopped" and not owner.runtime.admission.running
    if stage == "enumeration":
        binding, = owner.runtime.resolver.authorize_read(None, Capability.READ_NOTE)
        assert binding._owners is None
    assert owner.handle is None and not record.exists() and owner.cleanup_failure is None
    assert owner.status in ("Unavailable", "Error")
    if stage in ("late_storage", "enumeration"):
        assert isinstance(owner.failure, StorageUnavailableError)
    else:
        assert owner.failure is error
    with patch.object(tray, "gui") as gui:
        gui.GetCursorPos.return_value = (0, 0)
        tray._menu(1, owner.status, owner.sessions)
        menu = gui.CreatePopupMenu.return_value
        gui.AppendMenu.assert_any_call(menu, tray.con.MF_GRAYED, 0, f"Runtime: {owner.status}")
        gui.AppendMenu.assert_any_call(menu, 0, tray.EXIT, "Exit VaultBridge")

    if stage == "late_storage":
        original.rename(vault)
    assert_clean_launch(type(owner)(owner.home))


def test_normal_shutdown_allows_another_explicit_launch(desktop):
    owner, _ = desktop
    assert_clean_launch(owner)
    assert_clean_launch(type(owner)(owner.home))


def assert_clean_launch(owner):
    import desktop_pipe as ipc

    record = owner.home / "desktop/owner"
    duplicate = type(owner)(owner.home)
    publish = ipc.publish

    def stop_after_publication(handle, name):
        publish(handle, name)
        assert owner.status == "Running" and owner.runtime.admission.running
        duplicate.run()
        owner.stop()

    with patch.object(ipc, "publish", stop_after_publication):
        owner.run()
    assert duplicate.status == "Already running" and duplicate.runtime is None
    assert owner.done.is_set() and owner.failure is owner.cleanup_failure is None
    assert owner.status == "Stopped" and owner.runtime._state == "stopped" and not record.exists()
    assert owner.handle is None and not owner.runtime.admission.running


@pytest.mark.parametrize("failure", ["shutdown", "rollback", "late_shutdown", "late_listener"])
def test_incomplete_shutdown_retains_owner_and_fences_replacement(desktop, monkeypatch, failure):
    import desktop_pipe as ipc

    owner, vault = desktop
    close = Mock(side_effect=RuntimeError("ambiguous release"))
    if failure == "late_listener":
        release = ipc.Listener.__exit__

        def ambiguous(listener, *args):
            release(listener, *args)
            if not close.called:
                close()

        monkeypatch.setattr(ipc.Listener, "__exit__", ambiguous)
    else:
        monkeypatch.setattr(VaultService, "close_scoped_resources", close)
    if failure == "rollback":
        startup = RuntimeError("admission failed")
        monkeypatch.setattr(ScopedOperationAdmission, "open", Mock(side_effect=startup))
    elif failure != "shutdown":
        original = lose_vault_before_publication(owner, vault)
    else:
        owner.stop()
    owner.run()
    try:
        if failure == "rollback":
            assert owner.failure is startup
        elif failure != "shutdown":
            original.rename(vault)
            assert isinstance(owner.failure, StorageUnavailableError)
        assert owner.cleanup_failure is not None
        assert owner.status == "Cleanup incomplete"
        assert owner.runtime._state == ("stopped" if failure == "late_listener" else "stopping")
        assert not owner.runtime.admission.running and owner.handle is not None
        duplicate = type(owner)(owner.home)
        duplicate.run()
        assert duplicate.status == "Already running" and duplicate.runtime is None
        close.assert_called_once()
    finally:
        # Simulated failure with no vault operations. Release the fixture's test lock only.
        if owner.handle is not None:
            owner.handle.Close()


class Session:
    """Replace only pipe I/O. Wait for actual SDK handler settlement between cancellations."""

    def __init__(self, owner, group, events):
        self.input = asyncio.Queue()
        self.events = events
        self.task = group.create_task(owner._session(self, None))
        self.task.add_done_callback(lambda _: self.events.put_nowait("closed"))

    async def recv(self, channel, size):
        return await self.input.get()

    async def send(self, channel, data):
        self.events.put_nowait(json.loads(data))
        return len(data)

    def write(self, method, number=None, **params):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if number is not None:
            message["id"] = number
        self.input.put_nowait(json.dumps(message).encode() + b"\n")

    async def request(self, method, number, **params):
        self.write(method, number, **params)
        reply = await self.events.get()
        assert isinstance(reply, dict) and reply["id"] == number
        return reply

    async def initialize(self):
        reply = await self.request("initialize", 1, protocolVersion="2025-11-25", capabilities={},
                                   clientInfo={"name": "test", "version": "1"})
        assert "result" in reply
        self.write("notifications/initialized")


@pytest.mark.parametrize("cancel", [True, False], ids=["unanswered", "concurrent"])
def test_sdk_session_capacity(desktop, cancel):
    from app.mcp_server import create_private_read_server

    owner, vault = desktop
    (vault / "a.md").write_bytes(b"synthetic")
    events = asyncio.Queue()

    async def hold(context, call_next):
        if context.method == "test/hold":
            events.put_nowait("started")
            asyncio.current_task().add_done_callback(lambda _: events.put_nowait("settled"))
            await asyncio.Future()
        return await call_next(context)

    def factory(**kwargs):
        server = create_private_read_server(**kwargs)
        server._lowlevel_server.middleware.insert(0, hold)
        return server

    async def exercise():
        owner.status = "Running"
        owner.factory = factory
        async with asyncio.timeout(10), asyncio.TaskGroup() as group:
            first = Session(owner, group, events)
            second = Session(owner, group, asyncio.Queue())
            await first.initialize()
            await second.initialize()
            for number in range(2, 14 if cancel else 10):
                first.write("test/hold", number)
                assert await events.get() == "started", number
                if cancel:
                    first.write("notifications/cancelled", requestId=number)
                    assert await events.get() == "settled"
            assert "result" in await second.request("ping", 2)
            if cancel:
                for number in range(14, 34, 2):
                    assert "result" in await first.request("ping", number)
                    assert "error" in await first.request("unknown", number + 1)
                read = await first.request("tools/call", 34, name="read_note", arguments={"path": "a.md"})
                assert read["result"]["structuredContent"]["content"] == "synthetic"
                first.input.put_nowait(b"")
            else:
                # All eight handlers are still pending. A ninth request closes only this session.
                first.write("ping", 10)
            await first.task
            assert owner.sessions == 1
            assert "result" in await second.request("ping", 10)
            second.input.put_nowait(b"")

    owner._serve = exercise
    owner._run()
    assert owner.sessions == 0 and owner.runtime._state == "stopped"
