"""Verify operator-confirmed storage with native filesystem identities."""

from __future__ import annotations

import argparse
import ctypes
import errno
import json
import os
import re
import stat
import sys
from functools import cache
from pathlib import Path
from uuid import UUID

DEFAULT_SECRET = Path("/run/secrets/vaultbridge_storage_identity")
MAX_RECEIPT_BYTES = 16_384


class StorageUnavailableError(RuntimeError):
    def __init__(self):
        super().__init__("storage_unavailable")


def ordinary_directory(path: Path):
    for ancestor in reversed((path, *path.parents)):
        info = ancestor.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise StorageUnavailableError
    return info


def directory_writable(path: Path) -> bool:
    """Check proposed Markdown creation without adding a probe file to the vault."""
    try:
        ordinary_directory(path)
        if os.name != "nt":
            return os.access(path, os.W_OK | os.X_OK)
        from ctypes.wintypes import BOOL, DWORD, HANDLE, LPCWSTR

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (LPCWSTR, DWORD, DWORD, ctypes.c_void_p, DWORD, DWORD, HANDLE)
        create.restype = HANDLE
        # FILE_ADD_FILE and FILE_ADD_SUBDIRECTORY on an existing ordinary directory.
        handle = create(str(path), 0x6, 0x7, None, 3, 0x02200000, None)
        if handle == ctypes.c_void_p(-1).value:
            return False
        kernel.CloseHandle.argtypes = (HANDLE,)
        kernel.CloseHandle.restype = BOOL
        return bool(kernel.CloseHandle(handle))
    except (OSError, StorageUnavailableError):
        return False


class _StatxTimestamp(ctypes.Structure):
    _fields_ = [("seconds", ctypes.c_int64), ("nanoseconds", ctypes.c_uint32), ("reserved", ctypes.c_int32)]


class _Statx(ctypes.Structure):
    # Linux's fixed-width, 256-byte UAPI. Undisplayed fields have no role here.
    _fields_ = [
        ("mask", ctypes.c_uint32), ("prefix", ctypes.c_byte * 28), ("inode", ctypes.c_uint64),
        ("size_and_attributes", ctypes.c_byte * 24), ("access_time", _StatxTimestamp),
        ("birth_time", _StatxTimestamp), ("other_times_and_device", ctypes.c_byte * 48),
        ("mount_id", ctypes.c_uint64), ("alignment", ctypes.c_byte * 8),
        ("subvolume", ctypes.c_uint64), ("suffix", ctypes.c_byte * 88),
    ]


class _Statfs(ctypes.Structure):
    # Linux LP64 statfs on x86_64 and aarch64. f_fsid is two native words.
    _fields_ = [
        ("magic", ctypes.c_long), ("block_size", ctypes.c_long),
        ("counts", ctypes.c_uint64 * 5), ("fsid", ctypes.c_uint32 * 2),
        ("tail", ctypes.c_long * 7),
    ]


def _zfs_fsid(descriptor: int) -> str | None:
    if ctypes.sizeof(ctypes.c_long) != 8 or os.uname().machine not in ("x86_64", "aarch64"):
        return None
    status = _Statfs()
    fstatfs = getattr(ctypes.CDLL(None), "fstatfs", None)
    if fstatfs is None or fstatfs(descriptor, ctypes.byref(status)) != 0:
        # Unknown type retains mount pinning. It cannot match a linux-zfs receipt.
        return None
    if status.magic != 0x2FC12FC1:  # ZFS_SUPER_MAGIC
        return None
    # OpenZFS zfs_statvfs exports the low word first. This collision-adjustable
    # 56-bit identifier is distinct from the dataset GUID.
    low, high = status.fsid
    value = low | (high << 32)
    if not 0 < value < 1 << 56:
        raise StorageUnavailableError
    return f"{value:016x}"


def _linux_identity(path: Path, info, *, mount_root=False):
    import fcntl

    statx, boot = _linux_context()
    if statx is None:
        raise StorageUnavailableError
    # AT_EMPTY_PATH, STATX_INO, STATX_MNT_ID_UNIQUE, STATX_BTIME, STATX_SUBVOL.
    required = 0x0100 | 0x4000
    result = _Statx()
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        held = os.fstat(descriptor)
        if ((held.st_dev, held.st_ino) != (info.st_dev, info.st_ino)
                or statx(descriptor, b"", 0x1000, required | 0x0800 | 0x8000, ctypes.byref(result)) != 0
                or result.mask & required != required or result.inode != info.st_ino):
            raise StorageUnavailableError
        if not result.mask & 0x0800:
            if not mount_root:
                raise StorageUnavailableError
            # A confirmed mount root stays pinned to its unique kernel mount
            # for this boot, even on filesystems without inode birth times.
            return result.mount_id, ["linux-mount", boot, result.mount_id, result.inode]
        try:
            # FS_IOC_GETFSUUID, struct fsuuid2 (one length byte and a 16-byte UUID).
            fs_uuid = fcntl.ioctl(descriptor, 0x80111500, bytes(17))
        except OSError as exc:
            if exc.errno not in (errno.ENOTTY, errno.EOPNOTSUPP, errno.EINVAL, errno.ENOSYS):
                raise
            fs_uuid = b""
        inode = [result.inode, result.birth_time.seconds, result.birth_time.nanoseconds]
        if fs_uuid and fs_uuid[0] == 16 and any(fs_uuid[1:]):
            identity = ["linux-filesystem", fs_uuid[1:].hex(), result.subvolume, *inode]
        elif (fsid := _zfs_fsid(descriptor)) is not None:
            if not result.inode or result.birth_time.seconds <= 0 or result.birth_time.nanoseconds >= 10**9:
                raise StorageUnavailableError
            identity = ["linux-zfs", fsid, *inode]
        else:
            identity = ["linux-mount", boot, result.mount_id, *inode]
        return result.mount_id, identity
    finally:
        os.close(descriptor)


@cache
def _linux_context():
    boot = str(UUID(Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()))
    return getattr(ctypes.CDLL(None, use_errno=True), "statx", None), boot


def _windows_identity(path: Path, info):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    root = ctypes.create_unicode_buffer(32_768)
    volume = ctypes.create_unicode_buffer(64)
    if (not kernel.GetVolumePathNameW(ctypes.c_wchar_p(str(path)), root, len(root))
            or not kernel.GetVolumeNameForVolumeMountPointW(root, volume, len(volume))
            or not info.st_ino or not getattr(info, "st_birthtime_ns", 0)):
        raise StorageUnavailableError
    key = volume.value.lower()
    return key, ["windows", key, info.st_ino, info.st_birthtime_ns]


def _identity(path: Path, *, mount_root=False):
    info = ordinary_directory(path)
    if sys.platform == "linux":
        return _linux_identity(path, info, mount_root=mount_root)
    if os.name == "nt":
        return _windows_identity(path, info)
    raise StorageUnavailableError


def confirm_directory(path: Path, *, mounted: bool):
    """Record evidence only after the operator has verified the intended source."""
    path = path.absolute()
    if ".." in path.parts or path.anchor == str(path) and os.name != "nt":
        raise StorageUnavailableError
    mount, identity = _identity(path, mount_root=mounted)
    if mounted and path != path.parent and mount == _identity(path.parent, mount_root=True)[0]:
        raise StorageUnavailableError
    return {"path": str(path), "type": "mounted" if mounted else "local", "identity": identity}


def load_confirmations(path: Path | None, protected_roots: tuple[Path, ...]):
    """Read one bounded, out-of-vault operator input. Missing proof denies activation."""
    try:
        default = DEFAULT_SECRET if os.name != "nt" else None
        path = path or default
        if path is None:
            return {}
        path = path.absolute()
        ordinary_directory(path.parent)
        if any(path == root or root in path.parents for root in protected_roots):
            return {}
        ancestors = {(info.st_dev, info.st_ino) for parent in path.parents for info in (parent.stat(),)}
        for root in protected_roots:
            try:
                info = root.stat()
            except OSError:
                continue  # An inaccessible workspace must not disable verification of its peers.
            if (info.st_dev, info.st_ino) in ancestors:
                return {}
        ordinary_file(path)
        with path.open("rb") as stream:
            return _parse_confirmations(stream.read(MAX_RECEIPT_BYTES + 1))
    except (OSError, ValueError, StorageUnavailableError):
        return {}


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def _parse_confirmations(data: bytes, *, strict=False):
    try:
        if len(data) > MAX_RECEIPT_BYTES:
            return {}
        documents = json.loads(data, object_pairs_hook=_unique_fields if strict else None)
        if (type(documents) is not dict or set(documents) != {"version", "directories"}
                or type(documents["version"]) is not int or documents["version"] != 1
                or type(documents["directories"]) is not list or len(documents["directories"]) > 16):
            return {}
        receipts = {}
        for item in documents["directories"]:
            if (type(item) is not dict or set(item) != {"path", "type", "identity"}
                    or type(item["path"]) is not str or item["type"] not in ("local", "mounted")
                    or type(item["identity"]) is not list):
                return {}
            directory = Path(item["path"])
            if not directory.is_absolute() or directory in receipts:
                return {}
            receipts[directory] = item
        return receipts
    except (ValueError, RecursionError):
        return {}


def upgrade_confirmations(raw: str, roots: tuple[Path, Path]):
    """Accept only unambiguous, persistent mount evidence. The registry checks it live."""
    try:
        DEFAULT_SECRET.lstat()
    except FileNotFoundError:
        pass
    else:
        raise StorageUnavailableError
    if len(raw) > MAX_RECEIPT_BYTES or raw.startswith("\ufeff"):
        raise StorageUnavailableError
    receipts = _parse_confirmations(raw.encode("utf-8"), strict=True)
    if set(receipts) != set(roots):
        raise StorageUnavailableError
    for path, receipt in receipts.items():
        identity = receipt["identity"]
        if (receipt["type"] != "mounted" or receipt["path"] != str(path)
                or not identity or identity[0] not in ("linux-filesystem", "linux-zfs")
                or len(identity) != (6 if identity[0] == "linux-filesystem" else 5)
                or type(identity[1]) is not str or any(type(n) is not int for n in identity[2:])):
            raise StorageUnavailableError
    return receipts


def verify_directory(path: Path, receipt):
    try:
        if receipt is None or confirm_directory(path, mounted=receipt["type"] == "mounted") != receipt:
            raise StorageUnavailableError
    except (OSError, ValueError):
        raise StorageUnavailableError from None


def ordinary_file(path: Path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & 0x400):
        raise StorageUnavailableError
    return info


def file_birth_identity(path: Path, info):
    """Detect file replacement without binding an ordinary file to a boot or mount ID."""
    if os.name == "nt":
        return _windows_identity(path, info)[1]
    if sys.platform == "linux":
        statx, _ = _linux_context()
        if statx is not None:
            result = _Statx()
            flags = 0x0100 | 0x0800  # Inode and birth time.
            with open(path, "rb", opener=lambda name, mode: os.open(
                name, mode | os.O_NOFOLLOW | os.O_NONBLOCK,
            )) as stream:
                held = os.fstat(stream.fileno())
                if ((held.st_dev, held.st_ino) == (info.st_dev, info.st_ino)
                        and statx(stream.fileno(), b"", 0x1000, flags, ctypes.byref(result)) == 0
                        and result.mask & flags == flags and result.inode == info.st_ino):
                    return ["linux", result.inode, result.birth_time.seconds, result.birth_time.nanoseconds]
    raise StorageUnavailableError


def linux_storage_locations(paths):
    """Resolve checked paths to filesystem-relative locations across bind aliases."""
    statx, _boot = _linux_context()
    if statx is None:
        return {}
    try:
        records = Path("/proc/self/mountinfo").read_text(encoding="utf-8", errors="surrogateescape").splitlines()
    except OSError:
        return {}
    mounts = {}
    for fields in (line.split(" ") for line in records):
        if len(fields) >= 6 and fields[0].isdigit():
            source, root = (Path(re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), field))
                            for field in fields[3:5])
            mounts[int(fields[0])] = (fields[2], source, root)
    locations = {}
    for path in paths:
        result = _Statx()
        # The mountinfo mount ID is the older, namespace-local statx ID.
        if (statx(-100, os.fsencode(path), 0x0100, 0x1000, ctypes.byref(result)) != 0
                or not result.mask & 0x1000 or result.mount_id not in mounts):
            continue
        device, source, root = mounts[result.mount_id]
        if path.is_relative_to(root):
            locations[path] = device, source / path.relative_to(root)
    return locations


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record storage identity after verifying the source independently.")
    parser.add_argument("--local", type=Path, action="append", default=[])
    parser.add_argument("--mounted", type=Path, action="append", default=[])
    parser.add_argument("--compact", action="store_true", help="Print one compact JSON line")
    args = parser.parse_args(argv)
    if not 1 <= len(args.local) + len(args.mounted) <= 16:
        parser.error("supply one to sixteen verified storage directories")
    try:
        directories = [confirm_directory(path, mounted=False) for path in args.local]
        directories.extend(confirm_directory(path, mounted=True) for path in args.mounted)
        if len({item["path"] for item in directories}) != len(directories):
            raise StorageUnavailableError
    except (OSError, StorageUnavailableError, ValueError):
        parser.exit(2, "Could not verify the storage identity.\n")
    document = {"version": 1, "directories": directories}
    print(json.dumps(document, separators=(",", ":")) if args.compact else json.dumps(document, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
