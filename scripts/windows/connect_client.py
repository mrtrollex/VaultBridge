"""Optional native Windows registration for a verified Quick Setup installation."""

import os
import sys
import tomllib
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from app.core.storage_identity import ordinary_directory, ordinary_file

SERVER = "vaultbridge_local"
REGISTERED, FAILED, SKIPPED, ALREADY = range(4)
LIMIT = 2**20


def require(condition):
    if not condition:
        raise ValueError("Unsupported client configuration")


class Conflict(Exception):
    pass


class LauncherConflict(Conflict):
    pass


def proposed_bytes(original, client):
    """Only append the verified generated table. Never serialize the user's settings."""
    before = tomllib.loads(original.decode("utf-8"))
    source = tomllib.loads(client)
    entry = source["mcp_servers"][SERVER]
    require(source == {"mcp_servers": {SERVER: entry}})
    servers = before.setdefault("mcp_servers", {})
    require(isinstance(servers, dict))
    # A selected profile can override the apparent user defaults.
    require("profile" not in before and "profiles" not in before)
    if SERVER in servers:
        if servers[SERVER] == entry:
            return None
        raise Conflict
    for name, server in servers.items():
        require(name and isinstance(server, dict))
        require(("command" in server) != ("url" in server))
        require(isinstance(server.get("command", server.get("url")), str))
        args = server.get("args", [])
        require(isinstance(server.get("cwd", ""), str) and isinstance(args, list))
        require(all(isinstance(arg, str) for arg in args))
        # A filename match alone warrants manual review to avoid bypassing an existing policy.
        if any(PureWindowsPath(arg).name.casefold() == "quick_setup.py" for arg in args):
            raise LauncherConflict
        require(name.casefold() != SERVER)
    newline = b"\r\n" if b"\r\n" in original else b"\n"
    lines = original.replace(newline, b"")
    require(b"\r" not in lines and b"\n" not in lines)
    addition = client.encode("utf-8").replace(b"\n", newline)
    proposed = original + (newline if original else b"") + addition
    servers[SERVER] = entry
    require(len(proposed) <= LIMIT and tomllib.loads(proposed.decode("utf-8")) == before)
    return proposed


def config_path(home):
    # No CLI switch, directory search or fallback to a project config.
    require(not any(key in os.environ for key in ("CODEX_HOME", "WSL_DISTRO_NAME", "WSL_INTEROP", "SSH_CONNECTION")))
    profile = Path(os.environ["USERPROFILE"])
    require(profile.is_absolute() and len(profile.drive) == 2 and profile.parent != profile
            and ".." not in profile.parts)
    require(Path(os.environ.get("HOME", profile)) == profile)
    if "HOMEDRIVE" in os.environ or "HOMEPATH" in os.environ:
        require(Path(os.environ["HOMEDRIVE"] + os.environ["HOMEPATH"]) == profile)
    require(home == Path(os.environ["LOCALAPPDATA"]) / "VaultBridge" == profile / "AppData/Local/VaultBridge")
    return profile / ".codex/config.toml"


def installed_client(home, expected, verified_vault, folder):
    runtime = home / "runtime/cpython-3.12.13-windows-x86_64-none/python.exe"
    require(Path(sys.executable) == runtime)
    ordinary_directory(runtime.parent)
    for path in (runtime, home / "quick_setup.py", home / "client.toml"):
        ordinary_file(path)
    vault = verified_vault(home).resolve(strict=True)
    for location in (folder.resolve(strict=True), home.resolve(strict=True)):
        require(not location.is_relative_to(vault) and not vault.is_relative_to(location))
    with (home / "client.toml").open(encoding="utf-8") as file:
        client = file.read(len(expected) + 1)
    require(client == expected)
    return client


def permissions(descriptor, user):
    import ntsecuritycon as nt
    import win32security as security

    acl = descriptor.GetSecurityDescriptorDacl()
    require(descriptor.GetSecurityDescriptorOwner() == user and acl is not None)
    # Decline shared writable settings and ACL layouts we don't understand.
    trusted = (security.WinLocalSystemSid, security.WinBuiltinAdministratorsSid, security.WinCreatorOwnerRightsSid)
    write = (nt.GENERIC_ALL | nt.GENERIC_WRITE | nt.DELETE | nt.WRITE_DAC | nt.WRITE_OWNER |
             nt.FILE_WRITE_DATA | nt.FILE_APPEND_DATA | nt.FILE_DELETE_CHILD |
             nt.FILE_WRITE_ATTRIBUTES | nt.FILE_WRITE_EA)
    for index in range(acl.GetAceCount()):
        (kind, flags), mask, sid = acl.GetAce(index)
        if kind == security.ACCESS_DENIED_ACE_TYPE or flags & security.INHERIT_ONLY_ACE:
            continue
        require(kind == security.ACCESS_ALLOWED_ACE_TYPE)
        if mask & write:
            require(sid == user or any(sid == security.CreateWellKnownSid(role) for role in trusted))
    return security.ConvertSecurityDescriptorToStringSecurityDescriptor(
        descriptor, 1, security.DACL_SECURITY_INFORMATION)


def security_info(path, user):
    import win32security as security

    descriptor = security.GetNamedSecurityInfo(
        str(path), security.SE_FILE_OBJECT, security.OWNER_SECURITY_INFORMATION | security.DACL_SECURITY_INFORMATION)
    return descriptor, permissions(descriptor, user)


@dataclass(frozen=True)
class Snapshot:
    identity: tuple
    acl: str
    data: bytes = field(repr=False)
    descriptor: object = field(compare=False, repr=False)


def snapshot(path, user):
    import win32con as con
    import win32file

    ordinary_directory(path.parent)
    info = ordinary_file(path)
    require(not info.st_file_attributes & ~(con.FILE_ATTRIBUTE_ARCHIVE | con.FILE_ATTRIBUTE_NORMAL))
    require(info.st_size <= LIMIT and win32file.FindStreams(str(path)) == [(info.st_size, "::$DATA")])
    descriptor, acl = security_info(path, user)
    with path.open("rb") as file:
        data = file.read(LIMIT + 1)
    require(len(data) == info.st_size)
    identity = (info.st_dev, info.st_ino, info.st_birthtime_ns, info.st_mtime_ns, info.st_file_attributes)
    return Snapshot(identity, acl, data, descriptor)


@contextmanager
def staged(path, data, descriptor, acl, user):
    """Create exclusively with the intended ACL. Verify it before writing any private bytes."""
    import win32con as con
    import win32file
    import win32security as security

    attributes = security.SECURITY_ATTRIBUTES()
    attributes.SECURITY_DESCRIPTOR = descriptor
    handle = win32file.CreateFile(str(path), con.GENERIC_WRITE | con.READ_CONTROL, 0,
                                  attributes, con.CREATE_NEW, con.FILE_ATTRIBUTE_NORMAL, None)
    created = None
    try:
        with closing(handle):
            created = ordinary_file(path)
            actual = security.GetSecurityInfo(handle, security.SE_FILE_OBJECT,
                                              security.OWNER_SECURITY_INFORMATION | security.DACL_SECURITY_INFORMATION)
            require(permissions(actual, user) == acl)
            require(win32file.WriteFile(handle, data) == (0, len(data)))
            win32file.FlushFileBuffers(handle)
        saved = snapshot(path, user)
        require(saved.identity[:2] == (created.st_dev, created.st_ino) and saved.acl == acl and saved.data == data)
        yield saved
    except BaseException:
        if created is not None and path.exists() and os.path.samestat(created, path.lstat()):
            path.unlink()
        raise


def register(home, expected, verified_vault, confirm):
    import win32api
    import win32con as con
    import win32file
    import win32security as security

    path = config_path(home)
    with closing(security.OpenProcessToken(win32api.GetCurrentProcess(), con.TOKEN_QUERY)) as token:
        require(not security.GetTokenInformation(token, security.TokenElevation))
        user = security.GetTokenInformation(token, security.TokenUser)[0]
    require(win32file.GetDriveType(path.anchor) == win32file.DRIVE_FIXED
            and win32api.GetVolumeInformation(path.anchor)[-1] == "NTFS")
    ordinary_directory(path.parent)
    require(not (path.parents[1] / ".git").exists())
    # Pin the directory against renames during review and replacement.
    with closing(win32file.CreateFile(str(path.parent), 0, con.FILE_SHARE_READ | con.FILE_SHARE_WRITE, None,
                                      con.OPEN_EXISTING, con.FILE_FLAG_BACKUP_SEMANTICS, None)):
        security_info(path.parent, user)
        client = installed_client(home, expected, verified_vault, path.parent)
        original = snapshot(path, user)
        proposed = proposed_bytes(original.data, client)
        if proposed is None:
            return ALREADY
        if not confirm(path):
            return SKIPPED

        installed_client(home, expected, verified_vault, path.parent)
        require(snapshot(path, user) == original)
        suffix = uuid4().hex
        backup = path.with_name(f"config.toml.vaultbridge-{suffix}.bak")
        temp = backup.with_suffix(".tmp")
        private = f"D:P(A;;FA;;;{security.ConvertSidToStringSid(user)})"
        protected = security.ConvertStringSecurityDescriptorToSecurityDescriptor(private, 1)
        with (staged(backup, original.data, protected, private, user) as saved,
              staged(temp, proposed, original.descriptor, original.acl, user)):
            require(snapshot(backup, user) == saved)
            # NTFS replacement needs the destination closed. This narrows the race with
            # other writers but cannot exclude a change after the final comparison.
            require(snapshot(path, user) == original)
            os.replace(temp, path)
        return REGISTERED


def connect(home, expected, verified_vault):
    import win32api
    import win32con as con

    title = "VaultBridge | Connect ChatGPT & Codex"
    flags = con.MB_TOPMOST | con.MB_SETFOREGROUND

    def confirm(path):
        prompt = (
            f"Register {SERVER} as a local read-only MCP server?\n\n"
            "Add one entry from client.toml to your Windows user settings and keep a private backup beside it.\n\n"
            f"{path}\n\n"
            "This affects ChatGPT Desktop, Codex and IDE extensions sharing these settings. "
            "Hosted AI providers may receive returned Markdown notes, excerpts and paths.\n\n"
            "Close these clients first. Choose Yes only if your client supports local MCP "
            "and uses this Windows file. Restart the client afterwards."
        )
        return win32api.MessageBox(0, prompt, title, flags | con.MB_YESNO | con.MB_DEFBUTTON2) == con.IDYES

    fallback = (
        "\n\nManual configuration required. Check your installation and open client.toml in the VaultBridge "
        "folder. In your client's MCP settings, review existing servers before adding a STDIO entry. "
        "See WINDOWS.md for details."
    )
    try:
        result = register(home, expected, verified_vault, confirm)
        message = {
            REGISTERED: "AI client registration successful. A private config.toml.vaultbridge-*.bak was saved.",
            ALREADY: "Already connected. The matching registration was left unchanged.",
            SKIPPED: "AI client registration cancelled. No settings changed.",
        }[result]
        if result != SKIPPED:
            message += "\n\nRestart your client and check /mcp for ten read tools. Client access is unverified."
    except LauncherConflict:
        result = FAILED
        message = (
            "Registration conflict. An MCP server under another name uses a quick_setup.py argument. "
            "Manual configuration required. Review the existing server and its permissions in your client's "
            "MCP settings. Do not add a duplicate. Nothing changed."
        )
    except Conflict:
        result = FAILED
        message = f"Registration conflict. {SERVER} has different settings. Nothing replaced." + fallback
    except Exception:
        # Parser and system errors can include unrelated configuration or credentials.
        result = FAILED
        message = "Client registration failed. Could not safely update the default Windows config." + fallback
    win32api.MessageBox(0, message, title, flags | (con.MB_ICONWARNING if result == FAILED else con.MB_ICONINFORMATION))
    return result
