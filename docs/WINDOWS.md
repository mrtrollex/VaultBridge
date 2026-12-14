# Windows Quick Setup for local MCP

This Windows x64 candidate connects one existing Markdown or Obsidian vault to a local
stdio client. It runs under your Windows account on demand. No administrator account,
global Python, Git, Node.js, Docker, WSL, VaultBridge API key or HTTP endpoint is needed.

## Install with the test wizard

1. Use a disposable vault for the first test. **Before launching the EXE**, keep the vault
   separate from Windows temporary storage and `%LOCALAPPDATA%\VaultBridge`. Use local fixed
   drives without links or junctions. Setup refuses any existing installation directory.
2. Verify the SHA-256 against the local build report. Double-click `VaultBridge-Setup-x64.exe`
   as your normal user. This unsigned internal build needs internet access and Windows
   PowerShell 5.1 with permission to run the bundled script. If Windows blocks it, stop.
3. Browse to an existing folder on a local fixed drive and choose **Next**.
   Setup downloads private Python to check the folder. Verify the displayed path, volume,
   folder ID and creation time. Read the disclosure, type `READ ONLY` and choose
   **Approve read-only access** only for the intended storage.
4. Wait for **VaultBridge connection verified**. Choose **Finish** to open `client.toml`
   in Notepad. You can also open this guide. Follow [Connect and verify](#connect-and-verify)
   to register the server manually. Keep `client.toml` and `config\storage.json` private.

[Inno Setup](https://jrsoftware.org/inno-setup/documentation/topic_securitymeasures.htm)
creates its temporary folders and loader files before you can select a vault. The wizard
checks the actual extraction directory before unpacking VaultBridge. It cannot prevent
those earlier Windows temporary writes. If the folders overlap, exit and use a vault
outside Windows temporary storage.

Cancelling before the download leaves nothing installed. Declining access or a later
failure can leave private files. See [Troubleshooting and removal](#troubleshooting-and-removal)
before retrying. No silent mode, automatic upgrade or uninstaller is provided.

## Install from a trusted source copy

1. Use 64-bit Windows PowerShell 5.1 on Windows x64. Extract the complete candidate
   outside the vault. Open PowerShell in its top folder and run
   `.\scripts\windows\setup.ps1`. No signed installer is published for this workflow.
2. Select an existing folder on a local fixed drive. Avoid drive roots, shares,
   junctions and symlinks. Keep the vault separate from `%LOCALAPPDATA%\VaultBridge`.
   Cancelling the picker leaves nothing installed.
3. Setup downloads private Python to check [storage identity](VB161B_STORAGE.md).
   Confirm that the displayed directory is the intended storage. Type `READ ONLY`
   to approve that identity and install the dependencies. Any other answer stops setup.
4. Wait for both checks and **Ready**. Open `%LOCALAPPDATA%\VaultBridge\client.toml`
   locally. Keep this file and `config\storage.json` private and in place. The installed
   copy runs independently of the source tree.

**Privacy.** VaultBridge can read Markdown notes. This profile cannot create, append,
update or delete them. A hosted AI provider may receive paths, excerpts or complete
notes when you use a connected client. Only connect clients you trust. Other client
tools may have their own filesystem permissions.

The explicit `default` space has no indexing, model download, watcher, HTTP server or
MCP writes. The [ten read tools](MCP.md#local-stdio) remain visible. Use `search_notes`
for literal text and `read_note` for the whole note within the normal size limit.
`related_notes` and semantic queries are unavailable. Duplicate and hygiene checks
have no semantic evidence.

## Connect and verify

- **ChatGPT Desktop** — On a host that offers local MCP, open **Settings → MCP servers
  → Add server**. Use an unused name such as `vaultbridge_local` and select **STDIO**.
  Copy the `command` value without quotes, then each `args` item separately in order.
  Use `cwd` for the working directory if offered. The launcher also sets it itself.
  Leave environment and authentication empty. Save, select **Restart**, then type
  `/mcp` in the composer. Confirm the local server and ten read tools.
- **Codex** — Clients on the same host can share this registration. Otherwise, add
  just the generated table to a trusted project's `.codex/config.toml` under a unique
  server name. Preserve all existing settings. Restart Codex and check `/mcp`.
  See [OpenAI's MCP instructions](https://learn.chatgpt.com/docs/extend/mcp).
  This workflow covers local clients only.

For a client test, select a disposable vault containing a note you created beforehand
with a distinctive phrase. Ask the client to use only this server to search for the
phrase, read the matching note, and report its path and last line. Verify both tool
calls, the exact path and the answer against your fixture.

To repeat the local protocol check without an AI client, run in PowerShell

```powershell
$vb = "$env:LOCALAPPDATA\VaultBridge"
& "$vb\runtime\cpython-3.12.13-windows-x86_64-none\python.exe" -I -S -B -X utf8 "$vb\quick_setup.py" --check
```

The check tests literal search, complete retrieval and denial cases in a temporary
sample outside your vault. In the selected space, it looks up one randomly generated
Markdown filename and expects a missing note after authorization and storage checks.
It creates no file there, lists no notes and prints no note data. This verifies MCP
and shutdown independently of desktop integration.

## Troubleshooting and removal

- If Windows blocks the script, check `Get-ExecutionPolicy -List`. Under RemoteSigned,
  after verifying the source and reviewing the script, use the file's **Properties →
  Unblock** if permitted. Otherwise request an approved script from your administrator.
  Keep [execution policy](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1) intact.
- Setup checks the pinned [uv 0.12.5](https://pypi.org/project/uv/0.12.5/) wheel's
  SHA-256. Allow HTTPS to PyPI, files.pythonhosted.org and GitHub release downloads.
  uv installs CPython 3.12.13 privately and resolves wheels from the existing
  `requirements.txt` with a 2026-12-13 00:00 UTC cutoff. No package cache is reused.
  On missing DLL errors, check the x64 [Visual C++ runtime prerequisite for ONNX Runtime](https://onnxruntime.ai/docs/install/).
  A clean Windows machine without that runtime is unverified.
- Missing or replaced storage fails closed. Restore the original folder or independently
  verify the replacement before a fresh setup. Never edit or copy a receipt to force access.
- For removal or retry, remove only this client entry and close clients first. Setup
  refuses an occupied destination. Verify that `%LOCALAPPDATA%\VaultBridge` is the
  directory this run created, contains `QuickSetup.txt` and holds only its files.
  Delete only that directory in File Explorer. Leave the separate vault, unrelated
  installations and any uncertain files untouched. An interrupted install can leave
  partial files. Without `client.toml` it is unverified. Retry only after cleanup.

## Build the local test EXE

On Windows, use the [Python 3.12 development environment](../DEVELOPMENT.md) with Git
and Pillow (already included via FastEmbed). Obtain [Inno Setup 7.1.1 x64](https://jrsoftware.org/inno-setup/downloads)
from the publisher and [verify the Pyrsys B.V. signature](https://jrsoftware.org/inno-setup/downloads/verify).
From the repository root, pass the path to its command-line compiler, for example

```powershell
python scripts/windows/build_installer.py "C:\Tools\Inno Setup 7\ISCC.exe"
Get-FileHash .\dist\windows\VaultBridge-Setup-x64.exe -Algorithm SHA256
```

On an interactive Windows desktop, run `python -m pytest tests/windows_installer_containment.py`
to check the freshly built wizard offline with disposable folders.

The compiler runs only at build time. The EXE carries the bootstrap, tracked Python
modules, requirements, license and this guide. It uses the same pinned downloads as
the source workflow. Inno's process-local RedirectionGuard blocks uv's private Python
version junction (Windows error 448), so this wizard opts out and rejects elevated
launches. The bootstrap still rejects reparse points, overlapping folders and
existing destinations. PowerShell policy stays in force.
