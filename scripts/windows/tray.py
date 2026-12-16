"""VaultBridge Desktop notification icon. Only this thread touches the window."""

import threading
from contextlib import suppress

import win32con as con
import win32event
import win32gui as gui

ICON = 1
CALLBACK = con.WM_USER + 1
OPEN, EXIT = 100, 101


def _menu(hwnd, status, sessions, semantic="Disabled"):
    menu = gui.CreatePopupMenu()
    try:
        gui.AppendMenu(menu, con.MF_GRAYED, 0, f"Runtime: {status}")
        gui.AppendMenu(menu, con.MF_GRAYED, 0, f"Active MCP sessions: {sessions}")
        if status != "Running" and semantic != "Disabled":
            semantic = "Unavailable"
        gui.AppendMenu(menu, con.MF_GRAYED, 0, f"Semantic search: {semantic}")
        gui.AppendMenu(menu, con.MF_SEPARATOR, 0, "")
        gui.AppendMenu(menu, 0 if status == "Running" else con.MF_GRAYED, OPEN, "Open Vault")
        disabled = status in ("Stopping", "Cleanup incomplete")
        gui.AppendMenu(menu, con.MF_GRAYED if disabled else 0, EXIT, "Exit VaultBridge")
        x, y = gui.GetCursorPos()
        with suppress(gui.error):
            gui.SetForegroundWindow(hwnd)
        gui.TrackPopupMenu(menu, con.TPM_RIGHTBUTTON, x, y, 0, hwnd, None)
        gui.PostMessage(hwnd, con.WM_NULL, 0, 0)
    finally:
        gui.DestroyMenu(menu)


def run(home, owner):
    recreated = gui.RegisterWindowMessage("TaskbarCreated")
    tooltip = None
    exiting = False

    def request_exit():
        nonlocal exiting
        if not exiting:
            exiting = True
            owner.stop()

    def dispatch(hwnd, message, wparam, lparam):
        nonlocal tooltip
        if message == recreated:
            tooltip = None
        elif message == CALLBACK and lparam in (con.WM_RBUTTONUP, con.WM_LBUTTONUP):
            _menu(hwnd, owner.status, owner.sessions, owner.semantic_status)
        elif message == con.WM_COMMAND and wparam == OPEN:
            if not exiting and owner.status == "Running":
                owner.open_vault()
        elif message == con.WM_CLOSE or (message == con.WM_COMMAND and wparam == EXIT):
            request_exit()
        elif message == con.WM_QUERYENDSESSION:
            request_exit()
            return 1
        elif message == con.WM_ENDSESSION and wparam:
            request_exit()
            owner.done.wait(3)  # Best effort before Windows terminates remaining processes.
        else:
            return gui.DefWindowProc(hwnd, message, wparam, lparam)
        return 0

    # A hidden top-level window receives Explorer and session broadcasts.
    window = gui.WNDCLASS()
    window.hInstance = gui.GetModuleHandle(None)
    window.lpszClassName = "VaultBridgeDesktop"
    window.lpfnWndProc = dispatch
    atom = gui.RegisterClass(window)
    hwnd = gui.CreateWindow(atom, "VaultBridge Desktop", 0, 0, 0, 0, 0, 0, 0, window.hInstance, None)
    icon = gui.LoadImage(0, str(home / "VaultBridge.ico"), con.IMAGE_ICON, 0, 0,
                         con.LR_LOADFROMFILE | con.LR_DEFAULTSIZE)
    flags = gui.NIF_ICON | gui.NIF_MESSAGE | gui.NIF_TIP
    worker = threading.Thread(target=owner.run, name="VaultBridge Desktop")
    try:
        while True:
            if owner.done.is_set() and owner.status != "Cleanup incomplete":
                if exiting or owner.status in ("Stopped", "Already running"):
                    return 0 if owner.status == "Stopped" else 1
            text = f"VaultBridge Desktop | {owner.status} | MCP sessions: {owner.sessions}"
            if text != tooltip:
                try:
                    action = gui.NIM_MODIFY if tooltip else gui.NIM_ADD
                    gui.Shell_NotifyIcon(action, (hwnd, ICON, flags, CALLBACK, icon, text))
                    tooltip = text
                except gui.error:
                    if worker.ident is None:
                        raise  # Never start an invisible owner.
                    tooltip = None  # Explorer may still be restarting.
            if worker.ident is None:
                worker.start()
            win32event.MsgWaitForMultipleObjects((), False, 250, win32event.QS_ALLINPUT)
            if gui.PumpWaitingMessages():
                request_exit()
    finally:
        if worker.ident is not None:
            request_exit()
            worker.join()
        with suppress(gui.error):
            gui.Shell_NotifyIcon(gui.NIM_DELETE, (hwnd, ICON))
        gui.DestroyIcon(icon)
        gui.DestroyWindow(hwnd)
        gui.UnregisterClass(window.lpszClassName, window.hInstance)
