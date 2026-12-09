"""Local filesystem coordination used only by VaultService write boundaries."""

from __future__ import annotations

import ctypes
import errno
import hashlib
import os
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

_THREAD_LOCK = threading.RLock()


class UnsafeWritePathError(Exception):
    """An opened filesystem object violates the write path policy."""


def open_windows_staged_file(path: Path, *, replaceable: bool = False) -> int:
    """Create staging with a handle that denies external writes and replacement."""
    import msvcrt
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    # GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ, CREATE_NEW.
    access = 0xC0000000 | (0x10000 if replaceable else 0)  # DELETE permits rename by this handle.
    handle = kernel.CreateFileW(str(path), access, 1, None, 1, 0x80, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise


def replace_windows_staged_file(fd: int, destination: Path) -> None:
    """Replace by handle so the staging pathname cannot select another file."""
    import msvcrt
    from ctypes import wintypes

    class RenameInfo(ctypes.Structure):
        _fields_ = [
            ("replace_existing", wintypes.BOOL),
            ("root_directory", wintypes.HANDLE),
            ("name_length", wintypes.DWORD),
            ("name", wintypes.WCHAR * 1),
        ]

    name = str(destination).encode("utf-16-le")
    offset = RenameInfo.name.offset
    buffer = ctypes.create_string_buffer(max(ctypes.sizeof(RenameInfo), offset + len(name) + 2))
    info = RenameInfo.from_buffer(buffer)
    info.replace_existing = True
    info.name_length = len(name)
    ctypes.memmove(ctypes.addressof(buffer) + offset, name, len(name))
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.SetFileInformationByHandle.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    if not kernel.SetFileInformationByHandle(msvcrt.get_osfhandle(fd), 3, buffer, len(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())


def open_root_directory(root: Path) -> int:
    """Open a resolved POSIX root without following swapped ancestor symlinks."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.anchor, flags)
    try:
        for part in root.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def require_posix_section_replacement(directory: int) -> None:
    if os.rename not in os.supports_dir_fd:
        raise OSError(errno.ENOTSUP, "descriptor-relative replacement unavailable")
    if sys.platform != "linux":
        return
    with open(f"/proc/self/fdinfo/{directory}", encoding="ascii") as info:
        mount_id = next((line.split()[1] for line in info if line.startswith("mnt_id:")), None)
    with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as mounts:
        for line in mounts:
            if line.split(" ", 1)[0] == mount_id:
                # Windows-backed 9p can report a completed rename while the
                # destination is temporarily absent with the staging FD held.
                if line.partition(" - ")[2].split(" ", 1)[0] not in {"9p", ""}:
                    return
                break
    raise OSError(errno.ENOTSUP, "guarded replacement unavailable on mount")


@contextmanager
def coordinated_write(root: Path):
    """Serialize cooperating VaultService writers across threads and processes.

    No note, capture cache, or persistent lock file is created. POSIX locks the
    vault directory inode; Windows uses a named kernel mutex for the resolved root.
    """
    with _THREAD_LOCK:
        if os.name == "nt":
            from ctypes import wintypes

            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
            kernel.CreateMutexW.restype = wintypes.HANDLE
            kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            digest = hashlib.sha256(os.path.normcase(str(root)).encode()).hexdigest()
            handle = kernel.CreateMutexW(None, False, "Global\\VaultBridge-write-" + digest)
            if not handle:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if kernel.WaitForSingleObject(handle, 0xFFFFFFFF) not in (0, 0x80):
                    raise OSError("write_unavailable")
                try:
                    yield
                finally:
                    kernel.ReleaseMutex(handle)
            finally:
                kernel.CloseHandle(handle)
        else:
            import fcntl

            fd = open_root_directory(root)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                yield
            finally:
                os.close(fd)


@contextmanager
def windows_pinned_path(path: Path, *, probe=None, _cleanup_owner, _cleanup_budget=None):
    """Reject reparse points and deny rename/delete while a path is in use."""
    from ctypes import wintypes

    from app.core.resource_cleanup import reserve_cleanup, windows_file_allocation_failure

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    # GENERIC_READ; attribute-only handles do not prevent directory renames.
    # Share read/write, but deliberately not delete.
    def allocate():
        handle = kernel.CreateFileW(str(path), 0x80000000, 3, None, 3, 0x02200000, None)
        if handle == ctypes.c_void_p(-1).value:
            return windows_file_allocation_failure(kernel.CreateFileW, ctypes.WinError(ctypes.get_last_error()))
        return handle

    credit = (reserve_cleanup() if _cleanup_budget is None else
              _cleanup_budget[0].reserve_cleanup(_cleanup_budget[1]))
    try:
        if probe is not None:
            probe()
        with _cleanup_owner.handle(allocate, closer=kernel.CloseHandle, _credit=credit) as handle:
            information = (ctypes.c_byte * 52)()
            if probe is not None:
                probe()
            if not kernel.GetFileInformationByHandle(handle, information):
                raise ctypes.WinError(ctypes.get_last_error())
            attributes = ctypes.cast(information, ctypes.POINTER(wintypes.DWORD))[0]
            if attributes & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                raise UnsafeWritePathError("unsafe_destination")
            yield
    finally:
        if credit is not None:
            credit.finish()
