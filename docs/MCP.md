# MCP integration

Both transports use the same domain services as REST. Follow [deployment](VB161F_DEPLOYMENT.md)
and review [managed grants](VB161D_MANAGED_SETTINGS.md) before connecting. Fresh writable
installations default to MCP writes. Explicit disables and imported permission limits still apply.
See [workspace scope and lifecycle](KNOWLEDGE_SPACES.md#mcp-transports).

## Verify a decision with Codex CLI

This [technical walkthrough](PRODUCT_ADOPTION.md#ai-integration-results) used Windows
Codex CLI 0.177.3 and an earlier VaultBridge build on native WSL Docker. Use only the
[synthetic note](PRODUCT_ADOPTION.md#decision-note). Embeddings stay local, but the
hosted model receives the question and tool results, including paths, snippets and
potentially full notes. Keep diagnostic output private. An ephemeral session does
not control provider retention.

### Check the server

Complete the [read-only installation](VB161F_DEPLOYMENT.md#compose-and-storage)
through activation and the verified open note. In **Integrations** check the active
`default` grants, HTTP enabled, MCP writes disabled and only the [ten read tools](#local-stdio).
Use the exact HTTPS Host including any non-default port and exact allowed Origin.
Codex omitted Origin in this run. Keep the allowlists strict. A private endpoint
reachable from the CLI is enough.

Use a fresh machine key, separate from the administrator password and Codex login.
VaultBridge expects a Bearer token at `/mcp`. Review the same key's REST grants too.
Before asking a question, use a private HTTP client without cookies to POST
`initialize` to that URL. Send `Content-Type: application/json` and
`Accept: application/json, text/event-stream`.

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}
```

Require 401 anonymously and 200 with `Authorization: Bearer <machine-key>`.
With the negotiated `MCP-Protocol-Version` header and the same authentication,
POST these two bodies separately. Expect 202 then 200. Compare the returned names
with the [ten read tools](#local-stdio). Stop on unexpected access or a certificate error.

```json
{"jsonrpc":"2.0","method":"notifications/initialized","params":{}}
```

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

### Connect a fresh client

In a new private PowerShell process outside any project, check `codex --version`,
`codex mcp add --help`, `codex features list` and `codex exec --help`. Use the native
executable if the npm launcher lacks Node. Start with a new private directory
outside system temp, the vault and the repository. Use two empty sibling folders.

```powershell
$run = Join-Path $env:LOCALAPPDATA ([guid]::NewGuid().ToString())
$env:CODEX_HOME = (New-Item -ItemType Directory -Path "$run\home" -Force).FullName
Set-Location (New-Item -ItemType Directory -Path "$run\empty").FullName
```

Create `config.toml` in that new `CODEX_HOME` only. This
[permission profile](https://learn.chatgpt.com/docs/permissions) limits file reads
to the empty workspace apart from CLI helpers. Avoid `--sandbox` overrides.
Check [feature names](https://developers.openai.com/codex/config-reference/) on other versions.

```toml
default_permissions = "isolated"
approval_policy = "never"
project_doc_max_bytes = 0
web_search = "disabled"

[permissions.isolated.filesystem]
":workspace_roots" = "read"

[agents]
enabled = false

[features]
shell_tool = false
view_image = false
apps = false
plugins = false
remote_plugin = false
memories = false
hooks = false
browser_use = false
computer_use = false
js_repl = false
image_generation = false
```

Use `codex login` for the hosted model if needed. Confirm with `codex login status`.
For a private CA set the process variable `CODEX_CA_CERTIFICATE` to the trusted
CA PEM path. Supply `VB_MCP_KEY` privately from your secret manager in this process.
Keep its value out of commands, prompts and TOML. Substitute your actual URL.

```powershell
codex mcp add vaultbridge --url https://vaultbridge.example.test/mcp --bearer-token-env-var VB_MCP_KEY
codex mcp list --json
```

Require just `vaultbridge`, `streamable_http` and `bearer_token`. Add `required = true`
under the generated `[mcp_servers.vaultbridge]` so startup fails if unavailable.
Inspect `codex debug prompt-input` privately. Stop if the client has other data
sources, shell access, wider file permissions, task context or the answer. In the
empty directory start a new session with only the question and no piped input.

```powershell
codex exec --strict-config --ignore-rules --skip-git-repo-check --ephemeral --json "Where did we decide to hold the amber lantern workshop, why, and which note says so?"
```

Inspect completed `mcp_tool_call` events for the server, arguments and results.
Follow the literal `search_notes` match to `read_note`. Compare its full content
with the original file and check the final answer against the decision, reason
and exact relative path. Record incomplete or wrong answers even if calls succeeded.
Clear the key, close the process and dispose of the private folders, credentials
and test installation after the [backup checks](VB161F_DEPLOYMENT.md#7-verify-the-decision-and-back-up).

## Local stdio

For a private Windows x64 runtime with a single read-only vault and no indexing, use
[Windows Quick Setup](WINDOWS.md). This source candidate runs independently of the HTTP deployment.

VaultBridge can be launched as a local MCP server for MCP-capable clients:

```text
python -m app.mcp_server
```

The stdio transport exposes `list_notes`, `read_note`, `read_notes`, `search_notes`, `related_notes`,
`duplicate_candidates`, `note_links`, `note_backlinks`, `knowledge_hygiene_scan`, and `knowledge_query` (ten read-only
tools), plus contained Markdown Resources such as
`vaultbridge://note/Projects%2FLaunch%20plan.md`. The process reuses `VAULT_PATH`,
`SEMANTIC_DATA_PATH`, model, size, and rate-limit settings. It does not require `API_KEY`; the local
spawning process and filesystem permissions are the trust boundary.

Stdio uses the shared runtime. Depending on the configured policy,
enabled spaces participate in startup reconciliation and the optional watcher. This can write
derived indexes even while the exposed MCP tools are read-only. Do not run it alongside another
writer on the same state. See the named-mode lifecycle guide above.

A generic client entry uses the current Python environment and repository as its working directory:

```yaml
command: python
args:
  - -m
  - app.mcp_server
```

## Streamable HTTP

The same ten read-only tools and contained Markdown Resources can be exposed over Streamable HTTP
at `/mcp` on the existing application port. It is disabled by default. Enable it with
`MCP_HTTP_ENABLED=true`, keep using `Authorization: Bearer <token>`, and configure
`MCP_HTTP_ALLOWED_HOSTS` plus `MCP_HTTP_ALLOWED_ORIGINS` for the actual deployment. The defaults
allow loopback Host/Origin values only; a request without `Origin` remains valid for non-browser
clients when its Host is allowed. The HTTP transport accepts the current `API_KEY` and optional
`API_KEY_PREVIOUS`, and shares the normal process-local peer rate limit and live application
services/index lifecycle.

Authorized profiles can add `create_note`, `append_note`, `update_note_section` and
`capture_note` subject to workspace permissions. Create never overwrites, append supports
an optional dedupe key, and committed changes queue targeted semantic refresh. For remote
read/write MCP, configure exact proxy values and TLS. These are example import settings.
Review the effective grants in Integrations and activate changes before use.

```env
MCP_HTTP_ENABLED=true
MCP_WRITE_ENABLED=true
MCP_HTTP_ALLOWED_HOSTS=vaultbridge.example.test
MCP_HTTP_ALLOWED_ORIGINS=https://vaultbridge.example.test
```

Do not use wildcard Host or Origin values. Streamable HTTP remains schema-hidden and adds no port,
service, container, OAuth flow, Prompt, subscription feature, or standalone HTTP+SSE endpoint.

## Read a batch of notes

Use `read_notes` when you already know the canonical paths of up to eight Markdown notes in one
Knowledge Space. For the default space, omit `space`. Each path must use `/` and fit within 1,024
UTF-8 bytes. Duplicate paths are invalid.

```json
{"space":"research","paths":["Projects/Launch plan.md","Projects/Decisions.md"]}
```

The result carries `space_id` and an ordered `result.notes` array. Each `ok` row has the verified
`path` and Markdown `content`. A `note_unavailable` or `size_limit` row identifies a failure by input
position. If the selected space is denied or unavailable, the batch returns a tool error with no
note data. The same applies if the combined structured and JSON text result would exceed 512 KiB.
For a batch-size error, split the list or use `read_note` for one individually readable large note.
Separate calls are also available for notes in different spaces. Each batch counts as one request
toward the existing transport rate limit.

## Edit a note section

Read the canonical path with `read_note` and `include_content_sha256: true`. The usual Markdown
text is accompanied by `content_sha256`, the revision of the exact source bytes. Confirm the
note, heading and replacement, then call `update_note_section` with that path, the exact
case-sensitive ATX label in `heading`, its level in `heading_level`, the new body in
`replacement_markdown`, and the read hash in `expected_content_sha256`. Use the same `space` as
the read. Omission selects the default. Named spaces need read and write policies and both the
`read_note` and `update_note_section` capabilities.

The edit stops at the next top-level heading, including a child heading. The selected heading,
frontmatter and all bytes outside the immediate body are preserved. Duplicate matches and
unsupported Markdown are refused. On `note_conflict`, re-read and confirm the revised edit.
On `commit_unknown`, re-read and reconcile the actual note before another save. The final hash
check coordinates VaultBridge writes but leaves a brief race with external editors that ignore
its lock. On Linux, a 9p-backed vault returns `write_unavailable` for a changed section update.
This includes Docker Desktop's Windows-backed vault binds. See the
[section editing contract](adr/0004-mcp-integration.md#vb-032-safe-note-editing-amendment).

## Named Quick Capture

Have the MCP client confirm the selected Markdown and destination with the user. Call `capture_note`
with `space`, `capture_id` (a client-generated lowercase UUIDv4), `title`, and Markdown `content`.
Optional `source` is an attribution-only HTTP(S) URL and `tags` is a string array. The server requires
read, write and Capture permission for the selected space and saves a v2 inbox artifact.

The response contains the space ID and a result with the capture ID, canonical vault-relative path,
write status and index state. `index_unavailable` can accompany a confirmed save. On `commit_unknown`,
the error contains the candidate `space_id`, `capture_id` and `path`. If the response is lost, use
the submitted space and `Inbox/Captures/<capture_id>.md` to check the artifact before attempting
another save. The UUID identifies the candidate artifact. An exact-byte replay may report
`already_applied`, and a same-path byte mismatch reports `conflict`. The server assigns the capture
timestamp, so resending the same arguments does not guarantee an exact-byte replay.
