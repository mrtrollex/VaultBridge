"""Run explicitly on an interactive Windows desktop against the freshly built EXE."""

import os
import subprocess
from pathlib import Path
from time import monotonic, sleep

import pytest
import win32api
import win32con
import win32gui
import win32process

INSTALLER = Path(__file__).resolve().parents[1] / "dist/windows/VaultBridge-Setup-x64.exe"


def wait_for(lookup):
    deadline = monotonic() + 15
    while monotonic() < deadline:
        if result := lookup():
            return result
        sleep(0.1)
    pytest.fail("Expected installer window or control did not appear")


def wizard_in(temp):
    # Inno runs its wizard in a separate process under the disposable TMP.
    window = 0
    while window := win32gui.FindWindowEx(0, window, "TWizardForm", None):
        pid = win32process.GetWindowThreadProcessId(window)[1]
        process = win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION | win32con.PROCESS_VM_READ, False, pid)
        try:
            if Path(win32process.GetModuleFileNameEx(process, 0)).is_relative_to(temp):
                return window
        finally:
            process.Close()


def control(wizard, kind, text=""):
    def lookup():
        children = []
        win32gui.EnumChildWindows(wizard, lambda handle, _: children.append(handle), None)
        return next((h for h in children if win32gui.IsWindowVisible(h) and win32gui.GetClassName(h) == kind
                     and text in win32gui.GetWindowText(h)), None)

    return wait_for(lookup)


@pytest.mark.parametrize("case", ["inside", "short", "same", "reverse", "disjoint", "prefix", "application"])
def test_before_payload_extraction(tmp_path, case):
    local = tmp_path / "Local č"
    home = local / "VaultBridge"
    home.mkdir(parents=True)  # Stop disjoint controls before any download.
    sentinel = home / "unrelated"
    sentinel.write_bytes(b"preserve")
    vault = tmp_path / "Vault Ž"
    vault.mkdir()
    temp = tmp_path / "Temp"
    if case in ("inside", "short"):
        temp = vault / "Temp"
    elif case == "prefix":
        temp = tmp_path / "Vault Ž-other"
    temp.mkdir()
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "ComSpec", "PROCESSOR_ARCHITECTURE",
                                             "NUMBER_OF_PROCESSORS", "PATHEXT", "OS")}
    env.update(TMP=str(temp), TEMP=str(tmp_path), LOCALAPPDATA=str(local), PATH=env["SystemRoot"] + r"\System32")
    process = subprocess.Popen([INSTALLER], cwd=tmp_path, env=env)
    wizard = wait_for(lambda: wizard_in(temp))
    try:
        win32gui.PostMessage(control(wizard, "TNewButton", "Next"), win32con.BM_CLICK, 0, 0)
        field = control(wizard, "TNewPathEdit")
        # Inno 7.1.1 creates this marker in {tmp} before selection. The loader has its own folder.
        marker, = temp.glob("*/_isetup")
        if case in ("same", "reverse"):
            vault = marker.parent
            if case == "reverse":
                vault = vault / "nested"
                vault.mkdir()
        elif case == "application":
            vault = local
        note = vault / "Café.md"
        note.write_bytes(b"synthetic")
        assert not list(temp.glob("*/payload"))
        selected = win32api.GetShortPathName(str(vault)) if case == "short" else str(vault)
        win32gui.SendMessage(field, win32con.WM_SETTEXT, 0, selected.swapcase() + "\\")
        win32gui.PostMessage(control(wizard, "TNewButton", "Next"), win32con.BM_CLICK, 0, 0)
        blocked = case in ("inside", "short", "same", "reverse")
        message = "Windows temporary storage" if blocked else (
            "must be separate" if case == "application" else "existing installation")
        control(wizard, "TNewStaticText", message)
        # Observe before exit. Inno cleans up even if the payload was incorrectly extracted.
        if blocked:
            assert not list(temp.glob("*/payload"))
        else:
            assert (marker.parent / "payload/scripts/windows/setup.ps1").is_file()
        assert note.read_bytes() == b"synthetic"
    finally:
        win32gui.PostMessage(control(wizard, "TNewButton", "Cancel"), win32con.BM_CLICK, 0, 0)
        assert process.wait(timeout=15) == 7
    assert list(home.iterdir()) == [sentinel] and sentinel.read_bytes() == b"preserve"
    assert not (home / "client.toml").exists()
