# Windows Quick Setup for local MCP

This source candidate connects one existing Markdown or Obsidian vault to a local
stdio client. It runs under your Windows account on demand. No administrator account,
global Python, Git, Node.js, Docker, WSL, VaultBridge API key or HTTP endpoint is needed.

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
  partial files. Without `client.toml` it is unverified. Rerun from source after cleanup.
