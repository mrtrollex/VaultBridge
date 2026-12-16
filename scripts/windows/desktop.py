"""One manually launched tray owner. Each pipe borrows only its read operations."""

import asyncio
import logging
import os
import threading
from uuid import uuid4

import desktop_pipe as ipc
import quick_setup as setup


async def frames(io, channel):
    """Bound startup and partial lines, but allow an established client to idle."""
    pending = bytearray()
    first = True
    while True:
        async with asyncio.timeout(15 if first or pending else None) as timeout:
            while b"\n" not in pending:
                chunk = await io.recv(channel, ipc.CHUNK)
                if not chunk:
                    return
                if not pending and not first:
                    timeout.reschedule(asyncio.get_running_loop().time() + 15)
                pending.extend(chunk)
                if len(pending) > 1024 * 1024 + ipc.CHUNK:
                    raise ValueError
        line, _, pending = pending.partition(b"\n")
        if len(line) > 1024 * 1024:
            raise ValueError
        first = False
        yield bytes(line)


class Owner:
    def __init__(self, home):
        self.home = home
        self.done = threading.Event()
        self.stopping = threading.Event()
        self.sessions = 0
        self.status = "Starting"
        self.semantic_status = "Unavailable"
        self.runtime = self.handle = self.loop = None
        self.failure = self.cleanup_failure = None

    def stop(self):
        self.stopping.set()
        if self.status in ("Starting", "Running", "Unavailable") and not self.done.is_set():
            self.status = "Stopping"

    def open_vault(self):
        if self.loop and not self.stopping.is_set() and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self._open)

    def _verify(self):
        from app.core.storage_identity import verify_directory

        ipc.private_folder(self.home)
        verify_directory(self.vault, self.receipt)
        setup.require(setup.verified_vault(self.home) == self.vault)
        setup.require(ipc.semantic_enabled(self.home, self.vault) == self.semantic)

    def _semantic_status(self):
        from app.services.scoped_budget import CancellationToken

        if not self.semantic:
            return "Disabled"
        # A first sync can be preparing the model before SQLite even exists.
        # Never infer readiness from the presence of files or an idle worker.
        try:
            # Exit must interrupt a status check waiting behind an admitted MCP read.
            cancel = CancellationToken(self.stopping)
            work = self.indexer.observe_status(cancel)
            if work.blocked:
                return "Unavailable"
            if work.active_work:
                return "Indexing"
            row, = self.runtime.operations.selected_space_status(cancel=cancel)
            if row["index_state"] == "indexing":
                return "Indexing"
            return "Ready" if row["index_state"] == "ready" and row["search_available"] else "Unavailable"
        except Exception:
            # A failed observation must not take literal search offline.
            return "Unavailable"

    def _open(self):
        if self.status == "Running" and not self.stopping.is_set():
            try:
                self._verify()
                os.startfile(self.vault, "explore")
            except Exception:
                self.status = "Unavailable"

    def run(self):
        logging.disable(logging.CRITICAL)  # No SDK diagnostics containing client data.
        try:
            self._run()
        except BaseException as error:
            if self.handle is None:
                self.failure = error
                self.status = "Error"
            else:
                # Preserve both failures and their owners. Never retry an opaque close.
                self.cleanup_failure = error
                self.status = "Cleanup incomplete"
        finally:
            self.done.set()

    def _run(self):
        folder = ipc.private_folder(self.home)
        try:
            self.handle = ipc.claim(folder)
        except ipc.pywintypes.error as exc:
            if exc.winerror not in (80, 183):
                raise
            self.status = "Already running"
            return
        try:
            self._start_runtime()
        except BaseException as error:
            # The worker records interruptions too. Only completed teardown permits release.
            self.failure = error
        else:
            asyncio.run(self._serve())
        finally:
            if self.runtime is not None:
                # start() may already have attempted rollback. A failed rollback stays fenced.
                if self.runtime._state == "stopping":
                    raise RuntimeError("Desktop runtime startup rollback is incomplete")
                self.runtime.shutdown()
                setup.require(self.runtime._state == "stopped" and not self.runtime.admission.running)

        # Reached only after all acquired listeners and the runtime have drained successfully.
        setup.require(self.sessions == 0)
        self.handle.Close()
        self.handle = None
        self.status = "Unavailable" if self.failure is not None else "Stopped"

    def _start_runtime(self):
        from app.core.storage_identity import StorageUnavailableError, confirm_directory
        from app.services.knowledge_spaces import Capability
        from app.services.space_runtime import compose_space_runtime
        from app.services.workspace_settings import bootstrap_settings

        self.vault = setup.verified_vault(self.home)
        self.receipt = confirm_directory(self.vault, mounted=False)
        self.semantic = ipc.semantic_enabled(self.home, self.vault)
        self._verify()
        if self.semantic:
            ipc.check_semantic_files(self.home)
        setup.configure(self.home, semantic=self.semantic)
        self.settings = bootstrap_settings()
        self.runtime = compose_space_runtime(self.settings, verify_storage=True, desktop_index=self.semantic)
        binding, = self.runtime.resolver.authorize_read(None, Capability.READ_NOTE)
        if binding._owners is None:
            # Verified composition can omit an inaccessible workspace. Never open admission for it.
            raise StorageUnavailableError
        self.indexer = binding._owners.scheduler
        setup.require(binding.space_id.value == "default" and binding.policy.write == "deny"
                      and binding.policy.indexing == ("enabled" if self.semantic else "disabled")
                      and (Capability.SEMANTIC_RETRIEVAL in binding.policy.capabilities) == self.semantic
                      and self.settings.vault_path == self.vault
                      and all((owner is not None) == self.semantic for owner in
                              (self.runtime.resource, self.runtime.scheduler, self.runtime.watcher, self.indexer))
                      and not (self.settings.mcp_write_enabled or self.settings.mcp_http_enabled))
        self.runtime.start()

    async def _serve(self):
        self.loop = asyncio.get_running_loop()

        async def listen(first, ready):
            # Allocate in the owning task so a scheduling failure cannot strand a pipe.
            try:
                channel = ipc.listener(name, first)
            except Exception as error:
                self.failure = error
                return
            finally:
                ready.set()
            await ipc.slot(channel, name, self._session)

        async with asyncio.TaskGroup() as group:
            listeners = []
            try:
                from app.mcp_server import create_private_read_server

                name = uuid4().hex
                for index in range(ipc.LIMIT):
                    ready = asyncio.Event()
                    listeners.append(group.create_task(listen(index == 0, ready)))
                    await ready.wait()
                    if self.failure is not None:
                        return
                self.factory = create_private_read_server
                if self.stopping.is_set():
                    return
                self.semantic_status = await asyncio.to_thread(self._semantic_status)
                if self.stopping.is_set():
                    return
                self._verify()
                self.status = "Running"
                ipc.publish(self.handle, name)
                while not await asyncio.to_thread(self.stopping.wait, 1):
                    try:
                        self._verify()
                        self.status = "Running"
                    except Exception:
                        self.status = "Unavailable"
                        continue
                    if self.semantic:
                        self.semantic_status = await asyncio.to_thread(self._semantic_status)
            except BaseException as error:
                # Keep the initiating failure separate. Teardown and TaskGroup exit can still fail.
                self.failure = error
            finally:
                self.runtime.begin_shutdown()
                for task in listeners:
                    task.cancel()

    async def _session(self, io, channel):
        import anyio
        import mcp_types as types
        from mcp.shared._context_streams import create_context_streams
        from mcp.shared.message import ServerMessageMetadata, SessionMessage

        from app.mcp_read_input import normalize_scoped_message

        if self.stopping.is_set() or self.status != "Running":
            return
        server = self.factory(settings=self.settings, operations=self.runtime.operations)._lowlevel_server
        incoming, reader = create_context_streams(0)
        writer, outgoing = create_context_streams(0)
        active = False
        requests = set()

        async def receive():
            async for line in frames(io, channel):
                if self.stopping.is_set():
                    return
                message = types.jsonrpc_message_adapter.validate_json(normalize_scoped_message(line), by_name=False)
                metadata = None
                if isinstance(message, types.JSONRPCRequest):
                    if len(requests) >= 8 or message.id in requests:
                        return
                    requests.add(message.id)

                    async def unanswered(request_id=message.id):
                        requests.discard(request_id)

                    metadata = ServerMessageMetadata(on_request_unanswered=unanswered)
                elif not active and not requests:
                    return
                await incoming.send(SessionMessage(message, metadata=metadata))

        async def send():
            nonlocal active
            async for envelope in outgoing:
                message = envelope.message
                data = message.model_dump_json(by_alias=True, exclude_unset=True).encode() + b"\n"
                async with asyncio.timeout(15):
                    if len(data) > 32 * 1024 * 1024 or await io.send(channel, data) != len(data):
                        return
                if isinstance(message, (types.JSONRPCResponse, types.JSONRPCError)):
                    requests.discard(message.id)
                    if not active and isinstance(message, types.JSONRPCResponse):
                        self.sessions += 1
                        active = True

        async def drive(action, *args):
            try:
                await action(*args)
            finally:
                group.cancel_scope.cancel()

        try:
            async with incoming, outgoing, anyio.create_task_group() as group:
                group.start_soon(drive, server.run, reader, writer, server.create_initialization_options())
                group.start_soon(drive, send)
                group.start_soon(drive, receive)
        except ExceptionGroup:
            # Protocol rejection and transport failures close only this session.
            pass
        finally:
            if active:
                self.sessions -= 1
