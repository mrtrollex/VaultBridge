"""Windows source bootstrap and installed stdio entry point. Run with private Python -I -S."""

import asyncio
import json
import os
import shutil
import site
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter
from uuid import uuid4

FLAGS = ["-I", "-S", "-B", "-X", "utf8"]
TOOLS = {
    "list_notes", "read_note", "read_notes", "search_notes", "related_notes", "duplicate_candidates",
    "note_links", "note_backlinks", "knowledge_hygiene_scan", "knowledge_query",
}
NOTE = "Projects/Caf\u00e9 plan.md"
BODY = "# Plan\n\nThe courtyard opens on amber Tuesday.\n\nFinal line.\n"


def require(condition):
    if not condition:
        raise ValueError("Quick Setup check failed")


def save_confirmation(directory, receipt):
    config = directory / "config"
    config.mkdir()
    with (config / "storage.json").open("x", encoding="utf-8") as file:
        json.dump({"version": 1, "directories": [receipt]}, file)


def verified_vault(directory):
    from app.core.storage_identity import load_confirmations, verify_directory

    storage = directory / "config" / "storage.json"
    data = directory / "state"
    ((vault, receipt),) = load_confirmations(storage, (data,)).items()
    require(receipt["type"] == "local" and vault != vault.parent)
    verify_directory(vault, receipt)
    return vault


def configure(directory, *, semantic=False):
    from app.core.config import Settings

    vault = verified_vault(directory)
    storage = directory / "desktop.json" if semantic else directory / "config" / "storage.json"
    data = directory / ("desktop" if semantic else "state")
    space = {
        "space_id": "default", "root": str(vault), "semantic_data_path": str(data),
        "read": "allow", "write": "deny", "indexing": "enabled" if semantic else "disabled",
        "dialects": ["obsidian_wikilink", "markdown_link"],
        "capabilities": ["list_notes", "read_note", "literal_search", "relationships",
                         "knowledge_query", "duplicate_candidates", "hygiene"],
    }
    if semantic:
        space["capabilities"].append("semantic_retrieval")
        # FastEmbed imports the Hub lazily. Keep its caches private and do not
        # inherit another endpoint, credentials or a console progress bar under pythonw.
        for name in tuple(os.environ):
            if name.startswith(("HF_", "HUGGINGFACE_", "HUGGING_FACE_", "FASTEMBED_")) and name != "HF_HUB_OFFLINE":
                del os.environ[name]
        cache = str(data / "models")
        require(os.path.expandvars(cache) == cache)
        os.environ.update(
            HF_HOME=cache, HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_TELEMETRY="1",
            HF_HUB_DISABLE_UPDATE_CHECK="1", HF_HUB_DISABLE_PROGRESS_BARS="1",
            HF_HUB_DISABLE_SYMLINKS="1", HF_HUB_DISABLE_XET="1",
        )
    # In particular, never let a managed store supersede the explicit space.
    for name in Settings.ENVIRONMENT_VARIABLES:
        os.environ.pop(name, None)
    os.environ.update(
        VAULT_PATH=str(vault), SEMANTIC_DATA_PATH=str(data), STORAGE_IDENTITY_FILE=str(storage),
        KNOWLEDGE_SPACES_JSON=json.dumps({"version": 1, "spaces": [space]}),
        SEMANTIC_WATCH_ENABLED="true" if semantic else "false", MCP_HTTP_ENABLED="false", MCP_WRITE_ENABLED="false",
    )


def serve(directory):
    configure(directory)
    from app.mcp_server import main

    return main()


def serve_fixture(home):
    from app.core.storage_identity import confirm_directory

    with tempfile.TemporaryDirectory(dir=home) as temporary:
        directory = Path(temporary)
        vault = directory / "sample"
        (vault / NOTE).parent.mkdir(parents=True)
        (vault / NOTE).write_bytes(BODY.encode())
        save_confirmation(directory, confirm_directory(vault, mounted=False))
        return serve(directory)


def command(home):
    # Forward slashes are valid in Windows paths and copy directly out of TOML.
    return [Path(sys.executable).as_posix(), *FLAGS, (home / "quick_setup.py").as_posix()]


def client_text(home, *, desktop=False):
    executable, *args = command(home)
    if desktop:
        args.append("--relay")
    return (
        "[mcp_servers.vaultbridge_local]\n"
        f"command = {json.dumps(executable, ensure_ascii=False)}\n"
        f"args = {json.dumps(args, ensure_ascii=False)}\n"
        f"cwd = {json.dumps(home.as_posix(), ensure_ascii=False)}\n"
        "startup_timeout_sec = 60\n"
    )


async def probe(home, mode):
    """Check each stdout frame and require the stdio owner's successful EOF exit."""
    started = perf_counter()
    process = await asyncio.create_subprocess_exec(
        *command(home), *mode, cwd=home, limit=2**20,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )

    async def request(number, method, **params):
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if number:
            body["id"] = number
        process.stdin.write(json.dumps(body).encode() + b"\n")
        await process.stdin.drain()
        if number:
            response = json.loads(await process.stdout.readline())
            require(response["jsonrpc"] == "2.0" and response["id"] == number)
            return response["result"]

    try:
        version = "2025-11-25"
        hello = await request(1, "initialize", protocolVersion=version, capabilities={},
                              clientInfo={"name": "vaultbridge-check", "version": "1"})
        require(hello["protocolVersion"] == version and "tools" in hello["capabilities"])
        elapsed = perf_counter() - started
        await request(None, "notifications/initialized")
        tools = await request(2, "tools/list")
        require({item["name"] for item in tools["tools"]} == TOOLS and not tools.get("nextCursor"))
        require(all(item["annotations"]["readOnlyHint"] for item in tools["tools"]))
        if mode == ["--fixture"]:
            listed = await request(3, "tools/call", name="list_notes", arguments={"spaces": ["default"], "limit": 1})
            coverage, = listed["structuredContent"]["coverage"]
            require(coverage["space_id"] == "default" and coverage["state"] != "unavailable")
            search = await request(4, "tools/call", name="search_notes", arguments={"query": "amber Tuesday"})
            match, = search["structuredContent"]["results"]
            require(match["path"] == NOTE)
            read = await request(5, "tools/call", name="read_note", arguments={"space": "default", "path": NOTE})
            result = read["structuredContent"]
            require(result["space_id"] == "default" and result["result"]["path"] == str(Path(NOTE))
                    and result["result"]["content"] == BODY)
            denied = await request(6, "tools/call", name="read_note", arguments={"space": "other", "path": NOTE})
            require(denied["isError"] and denied["content"][0]["text"].startswith("scope_not_allowed:"))
            write = await request(7, "tools/call", name="create_note",
                                  arguments={"space": "default", "title": "Denied", "content": "Denied"})
            require(write["isError"])
        else:
            # Scoped read authorizes default and checks its live storage before looking up
            # this fresh path. Only an absent note proves access without listing the vault.
            lookup = await request(3, "tools/call", name="read_note",
                                   arguments={"space": "default", "path": f"vaultbridge-check-{uuid4().hex}.md"})
            require(lookup["isError"] is True and lookup["content"][0]["text"].startswith("note_not_found:"))
        process.stdin.close()
        require(await process.stdout.read() == b"" and await process.wait() == 0)
        return elapsed
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


def check(home, *, installing=False):
    profile = ["--verify"] if installing else (["--relay"] if (home / "desktop.py").exists() else [])
    for mode, name in ((["--fixture"], "synthetic note search and full read"), (profile, "selected default workspace")):
        print(f"Checking {name}...", flush=True)
        elapsed = asyncio.run(asyncio.wait_for(probe(home, mode), timeout=90))
        print(f"Passed with ten read tools and clean shutdown. Initialization {elapsed:.2f} s.")


def ask_in_window(disclosure):
    """Keep the live receipt in this process. No approval file or command-line answer."""
    import tkinter as tk
    from tkinter import ttk

    window = tk.Tk()
    window.title("VaultBridge | Confirm read-only access")
    window.attributes("-topmost", True)
    panel = ttk.Frame(window, padding=20)
    panel.pack()
    ttk.Label(panel, text=disclosure, wraplength=520, justify="left").pack(anchor="w")
    ttk.Label(panel, text="Verify this folder and identity. Type READ ONLY to approve access.").pack(
        anchor="w", pady=(16, 6))
    answer = tk.StringVar()
    entry = ttk.Entry(panel, textvariable=answer)
    entry.pack(fill="x")
    approved = False

    def approve():
        nonlocal approved
        if answer.get() == "READ ONLY":
            approved = True
            window.destroy()

    buttons = ttk.Frame(panel, padding=(0, 16, 0, 0))
    buttons.pack(anchor="e")
    submit = ttk.Button(buttons, text="Approve read-only access", command=approve, state="disabled")
    submit.pack(side="left", padx=8)
    ttk.Button(buttons, text="Cancel", command=window.destroy).pack(side="left")
    answer.trace_add("write", lambda *_: submit.configure(
        state="normal" if answer.get() == "READ ONLY" else "disabled"))
    window.bind("<Escape>", lambda _: window.destroy())
    window.tk.call("tk::PlaceWindow", window, "center")
    entry.focus_set()
    window.mainloop()
    return approved


def install_desktop(home, *, semantic_vault=None):
    for name in ("desktop.py", "desktop_pipe.py", "tray.py", "VaultBridge.ico"):
        shutil.copyfile(Path(__file__).with_name(name), home / name)
    sys.path.insert(0, str(home))
    site.addsitedir(str(home / "packages"))
    import desktop_pipe
    import pythoncom
    from win32com.shell import shell

    desktop_pipe.provision(home, semantic_vault=semantic_vault)
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    require(pythonw.is_file())
    shortcut = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER,
                                          shell.IID_IShellLink)
    shortcut.SetPath(str(pythonw))
    shortcut.SetArguments(subprocess.list2cmdline([*FLAGS, str(home / "quick_setup.py"), "--desktop"]))
    shortcut.SetWorkingDirectory(str(home))
    shortcut.SetIconLocation(str(home / "VaultBridge.ico"), 0)
    shortcut.QueryInterface(pythoncom.IID_IPersistFile).Save(str(home / "VaultBridge Desktop.lnk"), True)


def install(home, vault, *, wizard=False, desktop=False, semantic=False):
    source = Path(__file__).parents[2]
    sys.path.insert(0, str(source))
    from app.core.storage_identity import confirm_directory, verify_directory

    require(not semantic or (wizard and desktop))
    require(not (home / "quick_setup.py").exists() and (home / "uv.exe").is_file())
    print("VB storage" if wizard else
          "Verifying local storage. Links and overlapping locations are unsupported.", flush=True)
    receipt = confirm_directory(vault, mounted=False)
    require(vault.is_absolute() and not home.resolve().is_relative_to(vault.resolve())
            and not vault.resolve().is_relative_to(home.resolve()))
    indexing = (
        "Semantic search is enabled. On first launch Desktop downloads an embedding model over the internet. "
        "It generates embeddings locally and stores the model and derived index outside your Markdown vault. "
        "Initial indexing uses CPU and disk space. Installation checks do not verify semantic readiness."
        if semantic else "No embedding model download or semantic indexing."
    )
    disclosure = (
        f"VaultBridge will read Markdown notes in\n{vault}\n\n"
        f"Volume, folder ID and creation time\n{' / '.join(map(str, receipt['identity'][1:]))}\n\n"
        "This profile cannot create, append, update or delete notes. No HTTP listener.\n\n"
        f"{indexing}\n\n"
        "A connected hosted AI provider may receive paths, excerpts or complete Markdown notes."
    )
    if wizard:
        approved = ask_in_window(disclosure)
    else:
        print(disclosure)
        approved = input("Verify this folder and identity. Type READ ONLY to approve access: ") == "READ ONLY"
    if not approved:
        print("VB cancelled" if wizard else "Cancelled. No access configured.")
        return 1
    verify_directory(vault, receipt)
    print("VB packages" if wizard else
          "Installing runtime wheels from PyPI. If this fails, check network access and free space.", flush=True)
    subprocess.run([
        str(home / "uv.exe"), "--no-config", "--no-cache", "pip", "install", "--no-build",
        "--no-sources", "--no-python-downloads", "--default-index", "https://pypi.org/simple",
        "--exclude-newer", "2026-12-13T00:00:00Z", "--python", sys.executable, "--target", str(home / "packages"),
        "-r", str(source / "requirements.txt"),
    ], check=True, cwd=home)
    (home / "uv.exe").unlink()
    verify_directory(vault, receipt)
    # Copy only trusted application modules. No checkout configuration, caches or development tools.
    for module in (source / "app").rglob("*.py"):
        target = home / module.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(module, target)
    shutil.copyfile(__file__, home / "quick_setup.py")
    shutil.copyfile(Path(__file__).with_name("connect_client.py"), home / "connect_client.py")
    save_confirmation(home, receipt)
    if wizard:
        print("VB check", flush=True)
    check(home, installing=True)
    if desktop:
        install_desktop(home, semantic_vault=receipt if semantic else None)
    verify_directory(vault, receipt)
    pending = home / "client.tmp"
    pending.write_text(client_text(home, desktop=desktop), encoding="utf-8")
    pending.rename(home / "client.toml")
    print(f"Ready. Open {home / 'client.toml'} for ChatGPT Desktop or Codex settings.")
    return 0


def main():
    if len(sys.argv) == 3 and sys.argv[1] in ("--setup", "--setup-wizard", "--setup-desktop", "--setup-semantic"):
        return install(Path(sys.executable).parents[2], Path(sys.argv[2]), wizard=sys.argv[1] != "--setup",
                       desktop=sys.argv[1] in ("--setup-desktop", "--setup-semantic"),
                       semantic=sys.argv[1] == "--setup-semantic")
    home = Path(__file__).parent
    os.chdir(home)
    if sys.argv[1:] == ["--check"]:
        check(home)
        return 0
    sys.path.insert(0, str(home))
    site.addsitedir(str(home / "packages"))  # Includes pywin32's private .pth bootstrap.
    desktop = (home / "desktop.py").exists() or (home / "desktop.json").exists()
    if sys.argv[1:] == ["--connect"]:
        from connect_client import connect

        return connect(home, client_text(home, desktop=desktop), verified_vault)
    if sys.argv[1:] == ["--fixture"]:
        return serve_fixture(home)
    if desktop:
        require((home / "client.toml").is_file())
        if sys.argv[1:] == ["--relay"]:
            from desktop_pipe import relay

            return relay(home)
        require(sys.argv[1:] == ["--desktop"] and Path(sys.executable).name.lower() == "pythonw.exe")
        from desktop import Owner
        from tray import run

        return run(home, Owner(home))
    # A previous client registration may still point here during a retry.
    if sys.argv[1:] != ["--verify"]:
        require(len(sys.argv) == 1 and (home / "client.toml").is_file())
    return serve(home)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Exception, KeyboardInterrupt):
        sys.exit("VaultBridge could not verify setup or storage. Check the selected folder and docs/WINDOWS.md.")
