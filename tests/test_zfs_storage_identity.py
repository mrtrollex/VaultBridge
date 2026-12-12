"""Descriptor-bound Linux storage receipts and native replacement checks."""

import ctypes
import errno
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core import storage_identity as storage


def test_native_directory_replacement(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    receipt = storage.confirm_directory(root, mounted=False)
    storage.verify_directory(root, receipt)
    if os.name == "nt":
        assert receipt["identity"][0] == "windows"
    root.rename(tmp_path / "previous")
    root.mkdir()
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(root, receipt)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux owner shell probe")
def test_probe_rejects_unreviewed_inputs_before_creation(tmp_path):
    probe = Path(__file__).resolve().parents[1] / "scripts/probe_zfs_identity.sh"
    original = probe.read_bytes()
    assert b"\r" not in original
    local = tmp_path / probe.name
    local.write_bytes(original)
    expected = "sha256:" + "a" * 64
    wrong = "sha256:" + "b" * 64
    config = "sha256:" + "c" * 64
    source = "d" * 64
    layers = ["sha256:" + char * 64 for char in "ef"]
    (tmp_path / "VB-161G3-owner.sha256").write_text(
        f"# image_id {expected}\n# config_id {config}\n# source_sha256 {source}\n"
        f"# diff_ids {' '.join(layers)}\n{hashlib.sha256(original).hexdigest()}  scripts/{probe.name}\n")
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/sh\necho "$1" >> calls\ncat inspected\n')
    docker.chmod(0o700)
    inspected = tmp_path / "inspected"
    env = {"PATH": f"{tmp_path}:/usr/bin:/bin"}
    metadata = f"linux/amd64 {source} {' '.join(layers)}"
    inspected.write_text(f"{wrong} {metadata}")

    def deny(image, message):
        run = subprocess.run(["sh", local, image, "/unused", "/unused"], cwd=tmp_path,
                             env=env, capture_output=True, text=True)
        assert run.returncode == 1 and message in run.stderr

    deny("local:latest", "immutable image ID")
    deny(wrong, "immutable image ID")
    local.write_bytes(original + b"# changed\n")
    deny(expected, "checksum mismatch")
    assert not (tmp_path / "calls").exists()
    local.write_bytes(original)
    deny(expected, "immutable image ID")
    assert (tmp_path / "calls").read_text() == "image\n"
    for image in (expected, config):
        for bad in (metadata.replace("amd64", "arm64"), metadata.replace(source, "0" * 64),
                    metadata.replace(" ".join(layers), " ".join(reversed(layers))),
                    metadata.split(" " + layers[-1])[0]):
            inspected.write_text(f"{image} {bad}")
            deny(image, "mismatch")
        inspected.write_text(f"{image} {metadata}")
        subprocess.run(["sh", local, "--verify-only", image], cwd=tmp_path, env=env, check=True)
    assert set((tmp_path / "calls").read_text().splitlines()) == {"image"}


@pytest.fixture
def zfs(tmp_path, monkeypatch):
    if sys.platform != "linux":
        pytest.skip("Linux statx and fstatfs")
    import fcntl

    root = tmp_path / "source"
    root.mkdir()
    state = SimpleNamespace(root=root, mount=10, magic=0x2FC12FC1, low=0x837F8ACA, high=0x00751828,
                            error=0, birth=True, seconds=100, ns=123, ioctl=errno.ENOTTY)

    def statx(fd, path, flags, mask, out):
        state.fd = fd
        result = ctypes.cast(out, ctypes.POINTER(storage._Statx)).contents
        result.mask = mask if state.birth else mask & ~0x800
        result.inode = os.fstat(fd).st_ino
        result.mount_id = state.mount if result.inode == root.stat().st_ino else 1
        result.birth_time.seconds = state.seconds
        result.birth_time.nanoseconds = state.ns
        return 0

    def ioctl(fd, command, buffer):
        assert fd == state.fd
        if state.ioctl:
            raise OSError(state.ioctl, "ioctl")
        return bytes([16]) + bytes(range(16))

    def fstatfs(fd, out):
        assert fd == state.fd
        assert ctypes.sizeof(storage._Statfs) == 120
        assert storage._Statfs.fsid.offset == 56
        result = ctypes.cast(out, ctypes.POINTER(storage._Statfs)).contents
        result.magic = state.magic
        result.fsid[:] = state.low, state.high
        return state.error

    monkeypatch.setattr(storage, "_linux_context", lambda: (statx, "boot"))
    monkeypatch.setattr(fcntl, "ioctl", ioctl)
    monkeypatch.setattr(ctypes, "CDLL", lambda name: SimpleNamespace(fstatfs=fstatfs))
    return state


def test_zfs_recreation_and_exact_receipt(zfs):
    root = zfs.root
    receipt = storage.confirm_directory(root, mounted=True)
    assert receipt["identity"] == ["linux-zfs", "00751828837f8aca", root.stat().st_ino, 100, 123]
    for zfs.mount in (11, 12):
        storage.verify_directory(root, receipt)
    legacy = dict(receipt, identity=["linux-mount", "boot", 12, root.stat().st_ino, 100, 123])
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(root, legacy)
    root.rename(root.with_name("old"))
    root.mkdir()
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(root, receipt)


@pytest.mark.parametrize("field,value", [
    ("low", 1), ("high", 1), ("high", 1 << 24), ("seconds", 101), ("ns", 124),
    ("mount", 1), ("magic", 0xEF53), ("birth", False), ("error", -1), ("ioctl", errno.EACCES),
])
def test_changed_or_unavailable_evidence_denied(zfs, field, value):
    receipt = storage.confirm_directory(zfs.root, mounted=True)
    setattr(zfs, field, value)
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(zfs.root, receipt)


@pytest.mark.parametrize("missing_symbol", [False, True])
def test_unknown_type_preserves_mount_binding_only(zfs, monkeypatch, missing_symbol):
    approved = storage.confirm_directory(zfs.root, mounted=True)
    zfs.magic = 0xEF53
    mounted = storage.confirm_directory(zfs.root, mounted=True)
    assert mounted["identity"] == ["linux-mount", "boot", 10, zfs.root.stat().st_ino, 100, 123]
    if missing_symbol:
        monkeypatch.setattr(ctypes, "CDLL", lambda name: SimpleNamespace())
    else:
        zfs.error = -1
    storage.verify_directory(zfs.root, mounted)
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(zfs.root, approved)
    assert approved["identity"][0] == "linux-zfs"
    zfs.mount += 1
    with pytest.raises(storage.StorageUnavailableError):
        storage.verify_directory(zfs.root, mounted)


def test_zfs_invalid_evidence_cannot_be_confirmed(zfs):
    for zfs.low, zfs.high, zfs.seconds, zfs.ns in (
        (0, 0, 100, 0), (1, 1 << 24, 100, 0), (1, 0, 0, 0), (1, 0, 100, 10**9),
    ):
        with pytest.raises(storage.StorageUnavailableError):
            storage.confirm_directory(zfs.root, mounted=False)


def test_existing_linux_evidence(zfs):
    root = zfs.root
    ino = root.stat().st_ino
    zfs.magic = 0xEF53
    assert storage.confirm_directory(root, mounted=False)["identity"] == ["linux-mount", "boot", 10, ino, 100, 123]
    zfs.ioctl = 0
    zfs.error = -1
    assert storage.confirm_directory(root, mounted=False)["identity"] == [
        "linux-filesystem", bytes(range(16)).hex(), 0, ino, 100, 123]
    zfs.birth = False
    assert storage.confirm_directory(root, mounted=True)["identity"] == ["linux-mount", "boot", 10, ino]
    with pytest.raises(storage.StorageUnavailableError):
        storage.confirm_directory(root, mounted=False)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux fstatfs")
def test_real_procfs_descriptor():
    fd = os.open('/proc', os.O_RDONLY | os.O_DIRECTORY)
    try:
        assert storage._zfs_fsid(fd) is None
    finally:
        os.close(fd)
