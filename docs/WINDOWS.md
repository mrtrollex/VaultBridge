# Windows Quick Setup for local MCP

This Windows x64 candidate connects one existing Markdown or Obsidian vault to a local
stdio client or several local clients. It runs under your Windows account. No administrator account,
global Python, Git, Node.js, Docker, WSL, VaultBridge API key or HTTP endpoint is needed.

## Install with the test wizard

1. Use a disposable vault for the first test. **Before launching the EXE**, keep the vault
   separate from Windows temporary storage and `%LOCALAPPDATA%\VaultBridge`. Use local fixed
   drives without links or junctions. Setup refuses any existing installation directory.
2. Verify the SHA-256 against the local build report. Double-click `VaultBridge-Setup-x64.exe`
   as your normal user. This unsigned internal build needs internet access and Windows
   PowerShell 5.1 with permission to run the bundled script. If Windows blocks it, stop.
3. Browse to an existing folder on a local fixed drive. Leave the checkbox clear
   for **Lightweight** (a runtime per client), or select **Install VaultBridge Desktop
   with a system tray icon** for one shared runtime. Only Desktop offers **Enable
   semantic search**. Leave it clear to skip model downloads and indexing. Choose **Next**.
   Setup downloads private Python to check the folder. Verify the displayed path, volume,
   folder ID and creation time. Read the disclosure, type `READ ONLY` and choose
   **Approve read-only access** only for the intended storage.
4. Wait for **VaultBridge installation verified**. Both local checks passed. Choose
   **Connect ChatGPT & Codex** to [review registration](#connect-and-verify) or **Finish**
   to skip. The two optional checkboxes open `client.toml` and this guide in Notepad.
   Keep `client.toml` and `config\storage.json` private and in place. The installation
   checks exercise the underlying read-only profile. Start Desktop separately to test the relay.
   Model download and indexing start on first launch only if selected.

[Inno Setup](https://jrsoftware.org/inno-setup/documentation/topic_securitymeasures.htm)
creates its temporary folders and loader files before you can select a vault. The wizard
checks the actual extraction directory before unpacking VaultBridge. It cannot prevent
those earlier Windows temporary writes. If the folders overlap, exit and use a vault
outside Windows temporary storage.

Cancelling before the download leaves nothing installed. Declining access or a later
failure can leave private files. See [Troubleshooting and removal](#troubleshooting-and-removal)
before retrying. No silent mode, automatic upgrade or uninstaller is provided.

## VaultBridge Desktop

Open `%LOCALAPPDATA%\VaultBridge` in File Explorer and double-click **VaultBridge
Desktop** (the shortcut) before starting your clients. Look in the notification
area, including hidden icons. Right-click the logo and wait for **Runtime: Running**.
**Open Vault** checks the original authorized folder again before asking Explorer to
open it. **Active MCP sessions** counts live sessions after an SDK response. It
doesn't identify applications or show stored registrations.

Desktop runs until you choose **Exit VaultBridge**. Exit disconnects all clients.
Wait for the icon to disappear before relaunching and reconnecting. There is no
automatic start, service or dashboard. If a client reports an unavailable owner,
check that Desktop is running in your Windows logon and has a free session.
Use **Exit VaultBridge** after a startup error and check storage before retrying.
If cleanup is incomplete, ownership stays fenced. Do not remove the owner file,
start a replacement or delete the installation. Windows may need to reclaim the
process at sign-out. Forced termination cannot confirm clean shutdown.

The [desktop owner](adr/0014-windows-desktop-owner.md) requires ordinary, private
local storage supporting Windows ACLs. Keep `desktop.json` and the `desktop` folder
in place. A user-only, delete-on-close file holds exclusive write ownership and
the current PID, creation time and random local pipe name. The pipe rejects remote
access and uses the logon SID. Both endpoints check the peer process token,
session and installed executable. The relay checks the owner record too.
Only use trusted clients and software under this account. Code with equivalent
user privileges can run the private interpreter or change the installation.
There is no isolation from such code or separate per-client grant.

Each Desktop registration uses the same server name with an extra `--relay` argument.
Keep that argument. A relay never starts the owner or falls back to Lightweight.
Use at most four simultaneous connections and eight outstanding requests per connection.
The first line, partial lines and pipe response writes have a 15-second deadline.
Requests over 1 MiB or replies over 32 MiB close that session. An initialized
session can stay idle. Close unused clients to free slots.

## Optional local semantic search

Select this option during a fresh Desktop installation. Lightweight and earlier
installations stay non-semantic. Desktop shares one CPU model, SQLite index, watcher
and indexing worker across clients. It downloads the FastEmbed model
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` from Hugging Face
on first use. Allow HTTPS to Hugging Face and its download hosts. No GPU or account
is needed. Allow disk space for the model (about 252 MB in the test download) and
index. Initial indexing uses CPU and can take time on a large vault.

Embeddings are generated locally. Markdown access stays read-only. A connected AI
client can still send returned content to its configured model provider. Treat
`%LOCALAPPDATA%\VaultBridge\desktop` as private. It contains `models` and
`semantic-index.sqlite3`, including excerpts. Keep the vault, this directory,
the cache and their identity records together in their original locations.
Desktop verifies the confirmed directories and requires a matching workspace,
vault root and index signature before reusing data.

Right-click the icon to see the latest **Semantic search** status. Desktop polls
about once a second. A short change can finish between samples.

| State | What to do |
| --- | --- |
| Disabled | Use literal search and direct reads. |
| Indexing | The worker has pending or active work, including initial model preparation. Once the runtime is running you can use `search_notes` and `read_note`. |
| Ready | The index is searchable with no outstanding refresh reported. External edits can take time to appear. |
| Unavailable | Check runtime status, network access, free disk space and original storage. After correcting a temporary problem, use **Exit VaultBridge**, wait for shutdown and launch again. |

During refresh or after a failure, an operation may return compatible earlier results.
Check the scoped coverage and read the matching Markdown to verify the source. Without a
usable index, semantic queries can report unavailable. If an index is incompatible or
storage identity is uncertain, stop and preserve the files for investigation. Never
swap in another database or edit the receipts. Exit can wait for an in-flight download.

### Try a meaning-based search

1. In a disposable vault, create `Arrivals.md` containing “Aircraft touch down on
   airport runways before taxiing towards terminals.” Add unrelated notes about cooking
   and gardening. Start Desktop and wait for **Ready**.
2. Ask your client to call `related_notes` with `text` set to “Where do pilots land
   airplanes?” and `spaces` set to `["default"]`. Repeat with `knowledge_query` using
   `semantic_text` and the same scope. Check the returned paths and coverage.
   `search_notes` still searches for literal text.
3. Use `read_note` with `space` set to `default` and `path` set to `Arrivals.md`.
   Compare the full result with your source. Edit the note externally and verify
   that retrieval updates. Exit, relaunch and reconnect to check persistence.

## Install from a trusted source copy

1. For Lightweight, use 64-bit Windows PowerShell 5.1 on Windows x64. Extract the complete candidate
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

Without the Desktop semantic option the explicit `default` space has no indexing, model download, watcher, HTTP server or
MCP writes. The [ten read tools](MCP.md#local-stdio) remain visible. Use `search_notes`
for literal text and `read_note` for the whole note within the normal size limit.
`related_notes` and semantic queries are unavailable. Duplicate and hygiene checks
have no semantic evidence.

## Connect and verify

### Optional Windows registration

Use this only if your client supports local MCP and uses the existing
`%USERPROFILE%\.codex\config.toml` on this computer. ChatGPT Desktop, Codex CLI and IDE
extensions on the [same host](https://learn.chatgpt.com/docs/extend/mcp) share this
configuration. You do not need to install the CLI.

1. Close those clients and any editors of the file. Choose **Connect ChatGPT & Codex**.
2. Check the displayed user file and server name. **Yes** authorizes adding
   `vaultbridge_local` from the installed `client.toml`, including the private Python
   command, arguments, working directory and 60-second startup timeout. A hosted
   AI provider may receive returned Markdown notes, excerpts and paths. Choose **No**
   if unsure. Skipping, declining or a failed registration leaves setup usable.
3. Acknowledge the result and choose **Finish**. **Already connected** means the same
   table was present. A conflict, including an entry with different approval settings
   or a disabled server, leaves the entry untouched. If another server has an argument
   named `quick_setup.py`, setup requires manual review even if the interpreter or folder
   differs. Check that server's tool access and approvals before adding any entry.
4. For Desktop, launch VaultBridge first. Restart the client yourself. Check `/mcp`
   for `vaultbridge_local` and ten read tools.
   Registration alone cannot verify client access. Account, policy and execution host
   can affect availability. The wizard never starts a conversation.

For a retry after Finish, run the same interactive step from a normal PowerShell window

```powershell
$vb = "$env:LOCALAPPDATA\VaultBridge"
& "$vb\runtime\cpython-3.12.13-windows-x86_64-none\python.exe" -I -S -B -X utf8 "$vb\quick_setup.py" --connect
```

Automatic setup requires an ordinary user-owned file and directory on local NTFS,
separate from the vault, with a standard Windows profile and local AppData layout.
It accepts UTF-8 without a BOM and consistent LF or CRLF, up to 1 MiB including the
addition. It preserves the original bytes and checks the complete parsed result and
file permissions. Only normal or archive file attributes are supported. If the file
excludes content indexing, setup stops before creating a backup or replacement.
Missing files, links, unsupported TOML, profiles, ambiguous permissions
and detected changes require manual setup. It never creates a client home or edits
project settings. Use manual setup for a [CODEX_HOME override](https://learn.chatgpt.com/docs/config-file/environment-variables),
remote execution or [WSL](https://learn.chatgpt.com/docs/windows/windows-app). Those hosts
can have different homes and may be unable to run this Windows launcher.

**Backup and recovery.** Registration keeps the original bytes in a unique, user-only
`config.toml.vaultbridge-*.bak` beside the file. Backups can contain credentials. Keep
them private and local, outside vaults, reports and source control. The installer checks
again before replacing the file from the same directory. Another writer can still race
that final step. To undo, close clients and remove only the added table. Restore the
matching backup's contents only after checking for later changes and preserving any edits.
Keep existing permissions and restart the client. Never post the file or backup in a report.

### Manual setup

Open `%LOCALAPPDATA%\VaultBridge\client.toml` locally. Keep existing approvals and sandbox
settings. If the file has been altered or setup is incomplete, stop and check the
installation first. Do not bypass an intentional restriction by duplicating a disabled server.

- **ChatGPT Desktop** — On a host that offers local MCP, open **Settings → MCP servers
  → Add server**. Use an unused name such as `vaultbridge_local` and select **STDIO**.
  Copy the `command` value without quotes, then each `args` item separately in order.
  Use `cwd` for the working directory if offered. The launcher also sets it itself.
  Leave environment and authentication empty. Save, select **Restart**, then type
  `/mcp` in the composer. Confirm the local server and ten read tools.
- **Codex** — If the server is absent, add just the generated table to the intended
  [user configuration](https://learn.chatgpt.com/docs/config-file/config-basic) under
  an unused name. Preserve all existing settings. Restart Codex and check `/mcp`.
  See [OpenAI's MCP instructions](https://learn.chatgpt.com/docs/extend/mcp).
  This workflow covers local clients only.

### Verify the client

For a client test, select a disposable vault containing a note you created beforehand
with a distinctive phrase. Ask the client to use only this server to search for the
phrase, read the matching note, and report its path and last line. Verify both tool
calls, the exact path and the answer against your fixture.

To repeat the local protocol check without an AI client, run in PowerShell

```powershell
$vb = "$env:LOCALAPPDATA\VaultBridge"
& "$vb\runtime\cpython-3.12.13-windows-x86_64-none\python.exe" -I -S -B -X utf8 "$vb\quick_setup.py" --check
```

For Desktop, start the owner first. The check tests literal search, complete retrieval and denial cases in a temporary
sample outside your vault. In the selected space, it looks up one randomly generated
Markdown filename and expects a missing note after authorization and storage checks.
It creates no file there, lists no notes and prints no note data. This verifies MCP
and client shutdown. The selected workspace check uses the relay on Desktop and leaves the owner running.
Check semantic readiness separately in the tray.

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
- For removal or retry, remove only this client entry, close clients and exit Desktop first. Setup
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
to check the freshly built wizard offline with disposable folders. Run
`python -m pytest tests/windows_installer_connection.py` separately for the online
installation, cancellation, concurrent edit, registration and repeat checks with a
disposable profile and vault. It tests all three installation choices, including
two Desktop relays, the native menu and Exit with indexing off. The semantic case
checks opt-in and deferral until launch. Use the [retrieval example](#try-a-meaning-based-search)
to exercise the real model after setup. Neither wizard automation nor isolated Codex CLI checks
qualify ChatGPT Desktop or a clean machine.

The compiler runs only at build time. The EXE carries the bootstrap, tracked Python
modules, requirements, license and this guide. It uses the same pinned downloads as
the source workflow. Inno's process-local RedirectionGuard blocks uv's private Python
version junction (Windows error 448), so this wizard opts out and rejects elevated
launches. The bootstrap still rejects reparse points, overlapping folders and
existing destinations. PowerShell policy stays in force.
