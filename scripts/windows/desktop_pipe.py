"""Local-only Windows desktop transport for the pinned CPython 3.12 runtime."""

import asyncio
import ctypes
import json
import os
import re
import stat
from contextlib import closing
from pathlib import Path

import ntsecuritycon as nt
import pywintypes
import win32api
import win32con as con
import win32file as file
import win32pipe as pipe
import win32process
import win32security as security

LIMIT = 4
CHUNK = 65536
PREFIX = "\\\\.\\pipe\\VaultBridge-"


def require(condition):
    if not condition:
        raise PermissionError("Desktop identity unavailable")


def identity(process):
    with closing(security.OpenProcessToken(process, con.TOKEN_QUERY)) as token:
        info = security.GetTokenInformation
        require(not info(token, security.TokenElevation))
        # SE_GROUP_LOGON_ID and SE_GROUP_ENABLED
        logon, = [sid for sid, flags in info(token, security.TokenGroups) if flags & 0xC0000004 == 0xC0000004]
        return (info(token, security.TokenUser)[0], logon, info(token, security.TokenSessionId),
                info(token, security.TokenStatistics)["AuthenticationId"])


def attributes(sid, inherit=""):
    sa = pywintypes.SECURITY_ATTRIBUTES()
    sa.bInheritHandle = False
    sa.SECURITY_DESCRIPTOR = security.ConvertStringSecurityDescriptorToSecurityDescriptor(
        f"D:P(A;{inherit};FA;;;{security.ConvertSidToStringSid(sid)})", 1)
    return sa


def verify_peer(pid, executable, created=None):
    with closing(win32api.OpenProcess(0x1000, False, pid)) as process:  # PROCESS_QUERY_LIMITED_INFORMATION
        require(identity(process) == identity(win32api.GetCurrentProcess()))
        name = ctypes.create_unicode_buffer(32768)
        size = ctypes.c_ulong(len(name))
        require(ctypes.windll.kernel32.QueryFullProcessImageNameW(
            ctypes.c_void_p(int(process)), 0, name, ctypes.byref(size)))
        require(Path(name.value) == Path(win32api.GetModuleFileName(None)).resolve().with_name(executable))
        if created is not None:
            require(birth(process) == created)


def birth(process):
    return int(win32process.GetProcessTimes(process)["CreationTime"].timestamp() * 1000)


def provision(home, *, semantic_vault=None):
    from app.core.storage_identity import confirm_directory, ordinary_directory, verify_directory

    ordinary_directory(home)
    folder = home / "desktop"
    user = identity(win32api.GetCurrentProcess())[0]
    file.CreateDirectory(str(folder), attributes(user, "OICI"))
    receipts = [confirm_directory(folder, mounted=False)]
    if semantic_vault is not None:
        vault = Path(semantic_vault["path"])
        verify_directory(vault, semantic_vault)
        models = folder / "models"
        file.CreateDirectory(str(models), attributes(user, "OICI"))
        receipts.extend((semantic_vault, confirm_directory(models, mounted=False)))
    with (home / "desktop.json").open("x", encoding="utf-8") as output:
        json.dump({"version": 1, "directories": receipts}, output)
    if semantic_vault is not None:
        require(semantic_enabled(home, vault))
    return private_folder(home)


def private_folder(home):
    from app.core.storage_identity import load_confirmations, verify_directory

    folder = home / "desktop"
    receipts = load_confirmations(home / "desktop.json", ())
    verify_directory(folder, receipts.get(folder))
    _check_acl(folder)
    return folder


def semantic_enabled(home, vault):
    """Only an explicit install records the confirmed vault and private model cache together."""
    from app.core.storage_identity import load_confirmations, verify_directory

    folder = home / "desktop"
    models = folder / "models"
    receipts = load_confirmations(home / "desktop.json", (vault, folder))
    if receipts.keys() == {folder}:
        return False
    require(receipts.keys() == {folder, vault, models})
    verify_directory(vault, receipts[vault])
    verify_directory(models, receipts[models])
    _check_acl(models)
    return True


def check_semantic_files(home):
    """Before startup, reject redirected cache entries and non-private storage."""
    from app.core.storage_identity import ordinary_directory, ordinary_file
    from app.services.space_runtime import desktop_cache_path

    def check_cache(directory):
        ordinary_directory(directory)
        if directory != cache:
            _check_acl(directory, expected_flags=3 | security.INHERITED_ACE)
        for path in directory.iterdir():
            if stat.S_ISDIR(path.lstat().st_mode):
                check_cache(path)
            else:
                ordinary_file(path)
                _check_acl(path, expected_flags=security.INHERITED_ACE)

    folder = home / "desktop"
    cache = desktop_cache_path(folder / "models")
    check_cache(cache)
    database = folder / "semantic-index.sqlite3"
    try:
        ordinary_file(database)
    except FileNotFoundError:
        return  # The scheduler will create a fresh, bound index.
    _check_acl(database, expected_flags=security.INHERITED_ACE)


def _check_acl(path, *, expected_flags=3):
    user = identity(win32api.GetCurrentProcess())[0]
    descriptor = security.GetNamedSecurityInfo(
        str(path), security.SE_FILE_OBJECT, security.OWNER_SECURITY_INFORMATION | security.DACL_SECURITY_INFORMATION)
    acl = descriptor.GetSecurityDescriptorDacl()
    require(descriptor.GetSecurityDescriptorOwner() == user and acl is not None and acl.GetAceCount() == 1)
    (kind, flags), mask, sid = acl.GetAce(0)
    require(kind == security.ACCESS_ALLOWED_ACE_TYPE and flags == expected_flags
            and mask == nt.FILE_ALL_ACCESS and sid == user)


def claim(folder):
    user = identity(win32api.GetCurrentProcess())[0]
    return file.CreateFile(str(folder / "owner"), con.GENERIC_WRITE, con.FILE_SHARE_READ,
                           attributes(user), con.CREATE_NEW, con.FILE_FLAG_DELETE_ON_CLOSE, None)


def publish(handle, name):
    record = f"{os.getpid()} {birth(win32api.GetCurrentProcess())} {name}".encode()
    require(file.WriteFile(handle, record) == (0, len(record)))


def connect(folder, *, flags=0):
    with closing(file.CreateFile(str(folder / "owner"), con.GENERIC_READ, 7, None, con.OPEN_EXISTING,
                                 0x00200000, None)) as handle:  # OPEN_REPARSE_POINT
        attrs, _, _, _, _, high, size, links, _, _ = file.GetFileInformationByHandle(handle)
        require(not attrs & con.FILE_ATTRIBUTE_REPARSE_POINT and high == 0 and size <= 128 and links == 1)
        record = file.ReadFile(handle, 128)[1]
    require(re.fullmatch(rb"[0-9]{1,10} [0-9]{13} [0-9a-f]{32}", record))
    pid, created, name = record.split()
    # Identification only, never allow the server to impersonate the relay.
    access = con.SYNCHRONIZE | nt.FILE_READ_DATA | nt.FILE_WRITE_DATA
    channel = file.CreateFile(PREFIX + name.decode(), access, 0, None, con.OPEN_EXISTING,
                              con.SECURITY_SQOS_PRESENT | 0x00010000 | flags, None)
    try:
        require(pipe.GetNamedPipeServerProcessId(channel) == int(pid))
        verify_peer(int(pid), "pythonw.exe", int(created))
        return channel
    except BaseException:
        channel.Close()
        raise


class Listener:
    """IOCP needs fileno(). Dispatch CloseHandle once, with no destructor retry."""

    def __init__(self, handle):
        self.handle = handle.Detach()

    def fileno(self):
        return self.handle

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        win32api.CloseHandle(self.handle)


def listener(name, first):
    mode = pipe.PIPE_ACCESS_DUPLEX | con.FILE_FLAG_OVERLAPPED
    if first:
        mode |= pipe.FILE_FLAG_FIRST_PIPE_INSTANCE
    logon = identity(win32api.GetCurrentProcess())[1]
    handle = pipe.CreateNamedPipe(PREFIX + name, mode, pipe.PIPE_REJECT_REMOTE_CLIENTS,
                                  LIMIT, CHUNK, CHUNK, 0, attributes(logon))
    return Listener(handle)


async def slot(channel, name, session):
    # The pinned Windows event loop owns OVERLAPPED cancellation and completion.
    io = asyncio.get_running_loop()._proactor
    while True:
        with channel:
            try:
                await io.accept_pipe(channel)
                verify_peer(pipe.GetNamedPipeClientProcessId(channel.fileno()), "python.exe")
                await session(io, channel)
            except (OSError, pywintypes.error, ValueError):
                pass
        channel = listener(name, False)


def relay(home):
    """Two raw byte pumps. EOF in either direction ends this dedicated process."""
    import _overlapped
    import msvcrt
    import sys
    import threading

    try:
        channel = connect(private_folder(home), flags=con.FILE_FLAG_OVERLAPPED)
    except Exception:
        sys.exit("Start VaultBridge Desktop and check its status. The owner is unavailable or busy.")

    msvcrt.setmode(0, os.O_BINARY)
    msvcrt.setmode(1, os.O_BINARY)
    finished = threading.Event()

    def forward(requests):
        try:
            while not finished.is_set():
                operation = _overlapped.Overlapped()
                if requests:
                    data = os.read(0, CHUNK)
                    if not data or finished.is_set():
                        return
                    operation.WriteFile(int(channel), data)
                    require(operation.getresult(True) == len(data))
                else:
                    operation.ReadFile(int(channel), CHUNK)
                    data = operation.getresult(True)
                    if not data:
                        return
                    while data:
                        count = os.write(1, data)
                        require(count > 0)
                        data = data[count:]
        except (OSError, pywintypes.error):
            pass
        finally:
            finished.set()

    # A client can hold stdin open after owner exit. Neither daemon uses buffered
    # stdio locks, touches a vault or participates in runtime resource cleanup.
    with closing(channel):
        for requests in (True, False):
            threading.Thread(target=forward, args=(requests,), daemon=True).start()
        finished.wait()
    return 0
