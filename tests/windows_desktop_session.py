"""Installed Desktop acceptance. Called only by the disposable online wizard test."""

import asyncio
import ctypes
import json
import subprocess
from ctypes import wintypes
from pathlib import Path
from time import monotonic
from urllib.parse import quote

import pythoncom
import win32con as con
import win32file
import win32gui as gui
import win32process
from win32com.shell import shell

from scripts.windows.quick_setup import TOOLS
from tests.windows_installer_containment import wait_for


def window(pid, kind):
    hwnd = 0
    while hwnd := gui.FindWindowEx(0, hwnd, kind, None):
        if win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
            return hwnd


def menu(pid, hwnd):
    gui.PostMessage(hwnd, con.WM_USER + 1, 1, con.WM_RBUTTONUP)
    popup = wait_for(lambda: window(pid, "#32768"))
    try:
        handle = gui.SendMessage(popup, 0x1E1, 0, 0)  # MN_GETHMENU
        labels = []
        text = ctypes.create_unicode_buffer(256)
        for i in range(6):
            ctypes.windll.user32.GetMenuStringW(ctypes.c_void_p(handle), i, text, len(text), con.MF_BYPOSITION)
            labels.append(text.value)
        return labels
    finally:
        gui.SendMessage(hwnd, con.WM_CANCELMODE, 0, 0)
        wait_for(lambda: not gui.IsWindow(popup))


class Icon(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("window", wintypes.HWND), ("uid", wintypes.UINT),
                ("guid", ctypes.c_ubyte * 16)]


async def request(client, number, method, **params):
    body = {"jsonrpc": "2.0", "method": method, "params": params}
    if number:
        body["id"] = number
    client.stdin.write(json.dumps(body).encode() + b"\n")
    await client.stdin.drain()
    if number:
        reply = json.loads(await client.stdout.readline())
        assert reply["id"] == number
        return reply["result"]


async def discover(client):
    await request(client, 1, "initialize", protocolVersion="2025-11-25", capabilities={},
                  clientInfo={"name": "same", "version": "1"})
    await request(client, None, "notifications/initialized")
    tools = (await request(client, 2, "tools/list"))["tools"]
    assert {t["name"] for t in tools} == TOOLS and all(t["annotations"]["readOnlyHint"] for t in tools)
    return tools


async def exercise(home, note, server, env):
    link = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)
    link.QueryInterface(pythoncom.IID_IPersistFile).Load(str(home / "VaultBridge Desktop.lnk"))
    exe = link.GetPath(0)[0]
    assert Path(exe) == Path(server["command"]).with_name("pythonw.exe") and Path(link.GetWorkingDirectory()) == home
    launch = f'"{exe}" {link.GetArguments()}'
    relay = [server["command"], *server["args"]]
    record = home / "desktop/owner"
    options = dict(cwd=home, env=env)
    absent = subprocess.run(relay, **options, capture_output=True, timeout=5)
    assert absent.returncode and not absent.stdout and b"Start VaultBridge Desktop" in absent.stderr
    started = monotonic()
    owner = subprocess.Popen(launch, **options)
    clients = []
    hwnd = 0

    def current():
        handle = win32file.CreateFile(str(record), con.GENERIC_READ, 7, None, con.OPEN_EXISTING, 0, None)
        try:
            return win32file.ReadFile(handle, 128)[1]
        finally:
            handle.Close()

    async def connect():
        client = await asyncio.create_subprocess_exec(*relay, stdin=-1, stdout=-1, stderr=-1, **options)
        clients.append(client)
        return client

    async def read(client, number, space="default"):
        return await request(client, number, "tools/call", name="read_note",
                             arguments={"space": space, "path": note.name})

    try:
        hwnd = wait_for(lambda: window(owner.pid, "VaultBridgeDesktop"))
        icon = Icon(ctypes.sizeof(Icon), hwnd, 1)
        rect = wintypes.RECT()
        wait_for(lambda: ctypes.windll.shell32.Shell_NotifyIconGetRect(ctypes.byref(icon), ctypes.byref(rect)) == 0)
        assert rect.right > rect.left and rect.bottom > rect.top
        print(f"Native icon {monotonic() - started:.2f}s")
        wait_for(lambda: record.exists() and record.stat().st_size)
        generation = current()
        assert int(generation.split()[0]) == owner.pid
        print(f"Owner ready {monotonic() - started:.2f}s")
        assert subprocess.run(launch, **options, timeout=8).returncode != 0
        assert current() == generation

        first, second = await asyncio.gather(connect(), connect())
        schemas = await asyncio.gather(discover(first), discover(second))
        assert schemas[0] == schemas[1]
        assert menu(owner.pid, hwnd) == ["Runtime: Running", "Active MCP sessions: 2", "Semantic search: Disabled",
                                         "", "Open Vault", "Exit VaultBridge"]
        for reply in await asyncio.gather(read(first, 3), read(second, 3)):
            assert reply["structuredContent"]["result"]["content"] == "synthetic note"
        first.stdin.close()
        assert await first.wait() == 0
        assert (await read(second, 4))["structuredContent"]["result"]["content"] == "synthetic note"
        assert menu(owner.pid, hwnd)[1] == "Active MCP sessions: 1"
        assert (await read(second, 5, "other"))["isError"]
        assert (await request(second, 6, "tools/call", name="create_note",
                              arguments={"title": "Denied", "content": "Denied"}))["isError"]
        resource = await request(second, 7, "resources/read", uri=f"vaultbridge://space/default/note/{quote(note.name)}")
        assert resource["contents"][0]["text"] == "synthetic note"
        for invalid in (b"{no\n", b"x" * (1024 * 1024 + 1) + b"\n"):
            bad = await connect()
            bad.stdin.write(invalid)
            assert await bad.wait() == 0 and not await bad.stdout.read()
        assert (await read(second, 8))["structuredContent"]["result"]["content"] == "synthetic note"
        vault = note.parent
        original = vault.rename(vault.with_name("original"))
        try:
            assert (await read(second, 9))["isError"]
            vault.mkdir()
            try:
                assert (await read(second, 10))["isError"]
                wait_for(lambda: menu(owner.pid, hwnd)[0] == "Runtime: Unavailable")
            finally:
                vault.rmdir()
        finally:
            original.rename(vault)
        assert current() == generation
        gui.PostMessage(hwnd, con.WM_COMMAND, 101, 0)
        assert owner.wait(timeout=10) == 0 and not record.exists()
        assert await second.wait() == 0 and not await second.stdout.read()
    finally:
        for client in clients:
            if client.returncode is None:
                client.kill()
                await client.wait()
        if owner.poll() is None:
            if hwnd:
                gui.PostMessage(hwnd, con.WM_CLOSE, 0, 0)
            try:
                owner.wait(8)
            except subprocess.TimeoutExpired:
                owner.kill()
                owner.wait()
