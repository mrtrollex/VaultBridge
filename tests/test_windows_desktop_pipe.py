"""Exercise the actual local pipe, executable and token boundaries in separate processes."""

import asyncio
import subprocess
import sys
from contextlib import ExitStack, closing
from pathlib import Path
from uuid import uuid4

import pytest

if sys.platform == "win32":
    import pywintypes
    import win32api
    import win32con as con
    import win32file
    import win32pipe
    import win32security as security
    import winerror

    from app.core.storage_identity import StorageUnavailableError
    from scripts.windows import desktop_pipe as ipc

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Native Windows named pipes and token ACLs")


def test_private_storage_rejects_acl_drift_and_substitution(tmp_path):
    folder = ipc.provision(tmp_path)
    original = folder.rename(tmp_path / "original")
    with pytest.raises(StorageUnavailableError):
        ipc.private_folder(tmp_path)
    folder.mkdir()
    with pytest.raises(StorageUnavailableError):
        ipc.private_folder(tmp_path)
    folder.rmdir()
    original.rename(folder)
    assert ipc.private_folder(tmp_path) == folder
    info = security.DACL_SECURITY_INFORMATION
    acl = security.GetFileSecurity(str(folder), info).GetSecurityDescriptorDacl()
    acl.AddAccessAllowedAce(security.ACL_REVISION, con.GENERIC_READ, security.CreateWellKnownSid(security.WinWorldSid))
    security.SetNamedSecurityInfo(str(folder), security.SE_FILE_OBJECT, info, None, None, acl, None)
    with pytest.raises(PermissionError):
        ipc.private_folder(tmp_path)


def test_wrong_owner_and_competing_first_instance(tmp_path):
    folder = ipc.provision(tmp_path)
    name = uuid4().hex
    with closing(ipc.claim(folder)) as owner, ipc.listener(name, True):
        with pytest.raises(pywintypes.error) as error:
            ipc.listener(name, True)
        assert error.value.winerror == winerror.ERROR_ACCESS_DENIED
        ipc.publish(owner, name)
        # Correct owner PID and creation time, wrong executable.
        subprocess.run(_command("python.exe", "relay", folder), cwd=Path(__file__).parents[1], check=True, timeout=10)


async def _owner(folder):
    async def echo(io, channel):
        while data := await io.recv(channel, 1024):
            await io.send(channel, data)

    name = uuid4().hex
    with closing(ipc.claim(folder)) as handle:
        tasks = [asyncio.create_task(ipc.slot(ipc.listener(name, i == 0), name, echo)) for i in range(ipc.LIMIT)]
        ipc.publish(handle, name)
        print(name, flush=True)
        await asyncio.to_thread(sys.stdin.readline)
        for task in tasks:
            task.cancel()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        assert all(isinstance(result, asyncio.CancelledError) for result in results), results


def _deny_without_logon_sid(name):
    process = win32api.GetCurrentProcess()
    sid = ipc.identity(process)[1]
    with closing(security.OpenProcessToken(process, con.TOKEN_DUPLICATE | con.TOKEN_QUERY)) as token:
        with closing(security.CreateRestrictedToken(token, 0, [(sid, 0)], [], [])) as restricted:
            security.ImpersonateLoggedOnUser(restricted)
            try:
                with pytest.raises(pywintypes.error) as error:
                    win32file.CreateFile(ipc.PREFIX + name, con.SYNCHRONIZE | 3, 0, None, con.OPEN_EXISTING, 0, None)
                assert error.value.winerror == winerror.ERROR_ACCESS_DENIED
            finally:
                security.RevertToSelf()


def _wrong_client(folder):
    with closing(ipc.connect(folder)) as channel:
        with pytest.raises(pywintypes.error) as error:
            win32file.WriteFile(channel, b"bad")
            win32file.ReadFile(channel, 3)
        assert error.value.winerror in (winerror.ERROR_BROKEN_PIPE, winerror.ERROR_NO_DATA,
                                        winerror.ERROR_PIPE_NOT_CONNECTED)


def _command(executable, role, folder):
    return [Path(sys.executable).with_name(executable), "-m", "tests.test_windows_desktop_pipe", role, folder]


def _clients(folder):
    owner = subprocess.Popen(_command("pythonw.exe", "owner", folder), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        name = owner.stdout.readline().decode().strip()
        assert name
        with pytest.raises(pywintypes.error):
            ipc.claim(folder)
        _deny_without_logon_sid(name)
        subprocess.run(_command("pythonw.exe", "wrong", folder), check=True, timeout=10)
        with ExitStack() as stack:
            with closing(ipc.connect(folder)) as first:
                win32file.WriteFile(first, b"one")
                assert win32file.ReadFile(first, 3)[1] == b"one"
                for _ in range(ipc.LIMIT - 1):
                    win32pipe.WaitNamedPipe(ipc.PREFIX + name, 3000)
                    channel = stack.enter_context(closing(ipc.connect(folder)))
                    win32file.WriteFile(channel, b"hello")
                    assert win32file.ReadFile(channel, 5)[1] == b"hello"
                with pytest.raises(pywintypes.error) as error:
                    ipc.connect(folder)
                assert error.value.winerror == winerror.ERROR_PIPE_BUSY
            win32file.WriteFile(channel, b"still")
            assert win32file.ReadFile(channel, 5)[1] == b"still"
            owner.stdin.close()
            assert owner.wait(timeout=5) == 0
            assert not (folder / "owner").exists()
    finally:
        if owner.poll() is None:
            owner.kill()
            owner.wait(timeout=5)


def test_independent_processes_and_cancellation(tmp_path):
    # Bound even synchronous reads from an unresponsive or incorrectly authorized peer.
    command = _command("python.exe", "clients", ipc.provision(tmp_path))
    subprocess.run(command, cwd=Path(__file__).parents[1], check=True, timeout=30)


if __name__ == "__main__":
    role, path = sys.argv[1:]
    if role == "owner":
        asyncio.run(_owner(Path(path)))
    elif role == "relay":
        with pytest.raises(PermissionError):
            ipc.connect(Path(path))
    elif role == "wrong":
        _wrong_client(Path(path))
    else:
        _clients(Path(path))
