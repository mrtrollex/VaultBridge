"""Opt-in online Windows regression. Drive only the disposable VaultBridge wizard and its Python dialogs."""

import asyncio
import os
import subprocess
import tomllib
from pathlib import Path
from time import monotonic, sleep

import pytest
import win32api
import win32con as con
import win32gui as gui
import win32process

from tests.windows_desktop_session import exercise
from tests.windows_installer_containment import INSTALLER, control, wait_for, wizard_in


def dialog_for(python, kind, timeout=15):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        handle = 0
        while handle := gui.FindWindowEx(0, handle, kind, None):
            if not gui.IsWindowVisible(handle) or not gui.GetWindowText(handle).startswith("VaultBridge |"):
                continue
            pid = win32process.GetWindowThreadProcessId(handle)[1]
            process = win32api.OpenProcess(con.PROCESS_QUERY_INFORMATION | con.PROCESS_VM_READ, False, pid)
            try:
                if Path(win32process.GetModuleFileNameEx(process, 0)) == python:
                    return handle
            finally:
                process.Close()
        sleep(0.1)
    pytest.fail("Missing VaultBridge dialog")


def click(button):
    assert gui.IsWindowVisible(button) and gui.IsWindowEnabled(button)
    gui.PostMessage(button, con.BM_CLICK, 0, 0)


@pytest.mark.parametrize("desktop,semantic", [(False, False), (True, False), (True, True)],
                         ids=["lightweight", "desktop", "semantic"])
def test_graphical_setup_and_registration(tmp_path, desktop, semantic):
    profile = tmp_path / "User č"
    local = profile / "AppData/Local"
    home = local / "VaultBridge"
    python = home / "runtime/cpython-3.12.13-windows-x86_64-none/python.exe"
    vault = tmp_path / "Test Ž vault"
    temp = tmp_path / "Temp"
    config = profile / ".codex/config.toml"
    roaming = profile / "AppData/Roaming"
    for folder in (local, vault, temp, config.parent, roaming):
        folder.mkdir(parents=True)
    note = vault / "Note café.md"
    note.write_bytes(b"synthetic note")
    initial = b'# synthetic\r\napproval_policy = "on-request"\r\n'
    config.write_bytes(initial)
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "ComSpec", "PROCESSOR_ARCHITECTURE",
                                             "NUMBER_OF_PROCESSORS", "PATHEXT", "OS")}
    env.update(TMP=str(temp), TEMP=str(temp), LOCALAPPDATA=str(local), PATH=env["SystemRoot"] + r"\System32",
               USERPROFILE=str(profile), APPDATA=str(roaming), HOMEDRIVE=profile.drive, HOMEPATH=str(profile)[2:])
    process = subprocess.Popen([INSTALLER], cwd=tmp_path, env=env)
    wizard = wait_for(lambda: window if (window := wizard_in(temp)) and gui.IsWindowVisible(window) else None)
    click(control(wizard, "TNewButton", "Next"))
    gui.SendMessage(control(wizard, "TNewPathEdit"), con.WM_SETTEXT, 0, str(vault))
    option = control(wizard, "TNewCheckBox", "Install VaultBridge Desktop")
    search = control(wizard, "TNewCheckBox", "Enable semantic search")
    assert gui.SendMessage(option, con.BM_GETCHECK, 0, 0) == con.BST_UNCHECKED
    assert not gui.IsWindowEnabled(search)
    assert gui.SendMessage(search, con.BM_GETCHECK, 0, 0) == con.BST_UNCHECKED
    if desktop:
        click(option)
        wait_for(lambda: gui.IsWindowEnabled(search))
        assert gui.SendMessage(option, con.BM_GETCHECK, 0, 0) == con.BST_CHECKED
        assert gui.SendMessage(search, con.BM_GETCHECK, 0, 0) == con.BST_UNCHECKED
        click(search)
        wait_for(lambda: gui.SendMessage(search, con.BM_GETCHECK, 0, 0) == con.BST_CHECKED)
        if not semantic:
            click(option)
            wait_for(lambda: not gui.IsWindowEnabled(search))
            click(option)
            wait_for(lambda: gui.IsWindowEnabled(search))
            assert gui.SendMessage(search, con.BM_GETCHECK, 0, 0) == con.BST_UNCHECKED
    click(control(wizard, "TNewButton", "Next"))
    consent = dialog_for(python, "TkTopLevel", timeout=120)
    assert gui.GetWindowText(consent) == "VaultBridge | Confirm read-only access"
    assert not (home / "client.toml").exists() and config.read_bytes() == initial
    for char in "READ ONLY":
        gui.PostMessage(consent, con.WM_CHAR, ord(char), 0)
    for key in (con.VK_TAB, con.VK_SPACE):
        gui.PostMessage(consent, con.WM_KEYDOWN, key, 1)
        gui.PostMessage(consent, con.WM_KEYUP, key, 1)
    wait_for(lambda: not gui.IsWindow(consent))
    manual = home / "client.toml"
    deadline = monotonic() + 240
    while not manual.is_file() and process.poll() is None and monotonic() < deadline:
        sleep(0.2)
    assert manual.is_file()
    control(wizard, "TNewStaticText", "installation verified")
    control(wizard, "TNewStaticText", "not been requested")
    connect = control(wizard, "TNewButton", "Connect ChatGPT")
    settings = manual.read_bytes()
    server = tomllib.loads(settings.decode())["mcp_servers"]["vaultbridge_local"]
    assert Path(server["command"]) == python
    assert server["args"] == ["-I", "-S", "-B", "-X", "utf8", (home / "quick_setup.py").as_posix()] + (
        ["--relay"] if desktop else [])
    assert (home / "VaultBridge Desktop.lnk").is_file() == desktop
    if desktop:
        control(wizard, "TNewStaticText", "open VaultBridge Desktop")
    if semantic:
        control(wizard, "TNewStaticText", "indexing start on first launch")
    assert config.read_bytes() == initial

    def result(expected):
        dialog = dialog_for(python, "#32770")
        control(dialog, "Static", expected)
        click(control(dialog, "Button", "OK"))
        wait_for(lambda: gui.IsWindowEnabled(connect))
        assert manual.read_bytes() == settings

    def review():
        click(connect)
        dialog = dialog_for(python, "#32770")
        prompt = gui.GetWindowText(control(dialog, "Static", "vaultbridge_local"))
        assert str(config) in prompt and "read-only" in prompt and "Hosted AI providers" in prompt
        return dialog

    dialog = review()
    click(gui.GetDlgItem(dialog, con.IDNO))
    wait_for(lambda: not gui.IsWindow(dialog))
    result("cancelled")
    assert config.read_bytes() == initial and list(config.parent.iterdir()) == [config]

    if desktop:
        # An existing lightweight registration has different semantics even at the same path.
        lightweight = initial + settings.replace(b', "--relay"', b"")
        assert lightweight != initial + settings
        config.write_bytes(lightweight)
        click(connect)
        result("different settings")
        assert config.read_bytes() == lightweight and list(config.parent.iterdir()) == [config]

    # A renamed, restricted copy must never lead to a second registration prompt.
    restricted = initial + settings.replace(b"mcp_servers.vaultbridge_local", b"mcp_servers.personal")
    restricted += b'enabled = false\r\ndisabled_tools = ["read_note"]\r\n'
    config.write_bytes(restricted)
    click(connect)
    result("another name")
    assert config.read_bytes() == restricted and list(config.parent.iterdir()) == [config]

    config.write_bytes(initial)
    attributes = config.stat().st_file_attributes
    win32api.SetFileAttributes(str(config), attributes | con.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED)
    try:
        click(connect)
        result("Manual configuration required")
        assert config.stat().st_file_attributes & con.FILE_ATTRIBUTE_NOT_CONTENT_INDEXED
        assert config.read_bytes() == initial and list(config.parent.iterdir()) == [config]
    finally:
        win32api.SetFileAttributes(str(config), attributes)

    dialog = review()
    changed = initial + b"# external edit\r\n"
    config.write_bytes(changed)
    click(gui.GetDlgItem(dialog, con.IDYES))
    wait_for(lambda: not gui.IsWindow(dialog))
    result("Manual configuration required")
    assert config.read_bytes() == changed and list(config.parent.iterdir()) == [config]
    control(wizard, "TNewStaticText", "installation verified")

    dialog = review()
    click(gui.GetDlgItem(dialog, con.IDYES))
    wait_for(lambda: not gui.IsWindow(dialog))
    result("registration successful")
    control(wizard, "TNewStaticText", "Restart your client")
    registered = config.read_bytes()
    assert registered.startswith(changed)
    assert tomllib.loads(registered.decode()) == tomllib.loads(changed.decode()) | tomllib.loads(settings.decode())
    backup, = config.parent.glob("*.bak")
    assert backup.read_bytes() == changed
    click(connect)
    result("Already connected")
    assert config.read_bytes() == registered and set(config.parent.iterdir()) == {config, backup}
    click(control(wizard, "TNewButton", "Finish"))
    assert process.wait(timeout=15) == 0
    if desktop and not semantic:
        asyncio.run(asyncio.wait_for(exercise(home, note, server, env), timeout=60))
    cache = home / "desktop/models"
    if semantic:
        assert cache.is_dir() and not list(cache.iterdir())
    else:
        assert not cache.exists()
    assert not (home / "desktop/semantic-index.sqlite3").exists()
    assert list(vault.iterdir()) == [note] and note.read_bytes() == b"synthetic note"
    assert not (home / "state").exists() and not list(temp.rglob("setup.ps1"))
