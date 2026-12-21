# VaultBridge v1.7.0 deployment and migration

**Find a decision in your Obsidian vault and check the original Markdown.** This fresh
install is for people comfortable running Docker Compose and an HTTPS proxy. Start with
one disposable, read-only vault. Import registers it as the `default` workspace (a
Knowledge Space). Markdown stays on disk. Embeddings run locally. The first model
download needs network access unless cached. A hosted AI client can send retrieved
text to its provider. No client is needed for this check.

You need Linux/amd64, Docker Engine with Compose, control of the host and DNS, a dedicated
hostname with a browser-trusted certificate, and persistent local storage with SQLite
locking, durable atomic replacement and stable [directory identities](VB161B_STORAGE.md).
Keep the backend private. Reserve time to restart the service and back it up with writers stopped.

**Already running VaultBridge?** Start with [upgrade preparation](#before-changing-an-installation).
For lost or invalid state use [recovery](#backup-recovery-and-rollback). Never initialize
over it. [TrueNAS](#truenas) has separate requirements.

## Compose and storage

Follow steps 1–7 for an empty installation. For [upgrades](#before-changing-an-installation)
preserve the existing configuration and data.

### 1. Select the published image

For a fresh install, put `docker-compose.yml` and `.env.example` from the
[v1.7.0 tag](https://github.com/mrtrollex/VaultBridge/tree/v1.7.0) in a private directory
outside all five mounts. Work there throughout. Replace `build: .` under `obsidian-api`
with this line, keeping its indentation.

```yaml
    image: ghcr.io/mrtrollex/vaultbridge:1.7.0
```

To pin the [published OCI index](RELEASE_CHECKLIST.md#v170-publication), use this line instead.

```yaml
    image: ghcr.io/mrtrollex/vaultbridge@sha256:fbc6093d5af96f1628b2b5215d43057ecf709da8b9508498c89c8eca9d76794a
```

### 2. Prepare five separate host directories

Create the directories first. For each, use host tools such as `findmnt -T /absolute/path`
to confirm the intended backing storage and inspect ownership and ACLs. A missing dataset
can leave an empty directory at the right path. Compose refuses missing directories but
cannot detect that substitution.

| Set this host path in `.env` | Inside Compose | Purpose and service access for this check |
| --- | --- | --- |
| `OBSIDIAN_VAULT_PATH` | `/vault` | Original Markdown. Put the [one example note](PRODUCT_ADOPTION.md#decision-note) here before mounting read-only. |
| `SEMANTIC_HOST_PATH` | `/data` | Writable, rebuildable semantic index and model files, including the disposable cache at `/data/huggingface`. |
| `APP_STATE_HOST_PATH` | `/state` | Private, writable administrator and settings database. Start empty. |
| `APP_GUARD_HOST_PATH` | `/continuity` | Private, writable record that detects replacement or rollback of state. Start empty and keep outside state rollback snapshots. |
| `OPERATOR_HOST_PATH` | `/operator` | Operator-approved `storage.json` identifying the vault and index. Read-only to the service. |

Keep state and continuity outside all vaults, indexes and caches. Restrict both to the
service identity and authorized operators (for example owner mode 0700). Preserve ACLs.
Avoid recursive ownership or mode changes, privileged mode and container engine socket mounts.

### 3. Set private configuration and check HTTPS

```sh
umask 077
cp .env.example .env
```

Edit `.env` privately. Replace all path placeholders with verified absolute paths.
Set `PUID` and `PGID` to the intended non-root service identity. Compose defaults to
1000:1000 and overrides the image default of 568:568. Leave `KNOWLEDGE_SPACES_JSON` unset.

Use a new long random `API_KEY` for machines, separate from the administrator password.
Leave `API_KEY_PREVIOUS` empty. Keep secrets out of commands, logs and version control.
For this read-only check with later MCP HTTP access, replace or uncomment the corresponding
entries. Substitute your own exact values.

```env
VAULT_READ_ONLY=true
DASHBOARD_QUICK_CAPTURE_ENABLED=false
ACCOUNT_HTTPS_ORIGIN=https://vaultbridge.example.test
MCP_HTTP_ENABLED=true
MCP_WRITE_ENABLED=false
MCP_HTTP_ALLOWED_HOSTS=vaultbridge.example.test
MCP_HTTP_ALLOWED_ORIGINS=https://vaultbridge.example.test
```

The account origin has no path, trailing slash or default port. Host must match the
forwarded Host including any port. Allow only the actual client Origin if sent, including
scheme and any non-default port. No wildcards. Non-browser clients can omit Origin with
an allowed Host. [Streamable HTTP](MCP.md) uses HTTPS `/mcp` and the machine Bearer key.
That key also works for REST. Disabling MCP writes alone leaves REST permissions unchanged.

Point the proxy to Compose's loopback `API_PORT` (default 8765). Restrict backend access
to the proxy. Preserve Host, strip incoming forwarding headers and set
`X-Forwarded-Proto: https`. Set `FORWARDED_ALLOW_IPS` to the actual peer IP seen by the
container. Docker networking can change it. Never trust a wildcard.

```sh
docker compose config --quiet
docker compose pull obsidian-api
docker image inspect "$(docker compose config --images obsidian-api)" \
  --format '{{.Os}}/{{.Architecture}} {{.RepoDigests}}'
```

Check linux/amd64 and the published digest. Review resolved paths, access modes, user
and settings with `docker compose config` only in a private, unrecorded terminal.
Rendering accepts placeholders and can expose secrets. Check for shell variables
overriding `.env`.

**Before initialization**, verify DNS and certificate trust in the browser. Confirm
the route, peer and rewritten headers using your proxy diagnostics or a temporary
non-sensitive test backend on the same network and port. Remove it before starting.
A gateway error alone does not verify forwarding. Correct any mismatch and recheck
the rendered configuration before continuing.

## Confirm the actual storage

### 4. Check access and approve the receipt

Run as the configured service user. Check the printed IDs. The access check below
should exit successfully for the read-only example.

```sh
docker compose run --rm -T obsidian-api sh -ec '
  id
  for p in /vault /data /state /continuity /operator; do test -r "$p"; test -x "$p"; done
  test -r /vault/Decisions/Lantern.md
  test ! -w /vault
  test ! -w /operator
  for p in /data /state /continuity; do test -w "$p"; done'
```

#### Stable filesystem identities

Only after host verification, record a candidate in private staging outside the mounts.

```sh
umask 077
docker compose run --rm -T obsidian-api python -m app.core.storage_identity --mounted /vault --mounted /data > storage.new.json
```

Inspect the **entire** JSON. Require both exact paths, type `mounted` and each
`identity[0]` equal to `linux-filesystem` or [`linux-zfs`](VB161B_STORAGE.md#record-confirmed-directories). Stop on
any discrepancy or [mount-bound identity](#mount-bound-identities). Only after explicit
approval install the reviewed file as `storage.json` in the verified operator directory.
For example, when the operator and service share the file owner and the container
mount is read-only, use `install -m 600 storage.new.json /verified/operator/storage.json`
with your actual host path. Otherwise preserve operator write access and grant the
service read access via the host ACL. Verify with
`docker compose run --rm -T obsidian-api test -r /operator/storage.json`.
Keep the approved copy. Never automatically approve or regenerate receipts at startup.

## Claim, import and activate

### 5. Start and check the running container

For a genuinely new store only, use a private interactive terminal. Keep the one-time
proof private. It expires in ten minutes.

```sh
docker compose run --rm obsidian-api python -m app.account_admin initialize fresh
```

If initialization fails, stop and preserve both state directories for investigation.
On success, run `docker compose up -d`.

**Repeat these checks after every restart or recreation**, before import or use.

```sh
docker inspect --format '{{json .Mounts}}' obsidian-chatgpt
docker compose exec -T obsidian-api python -m app.core.storage_identity --mounted /vault --mounted /data > storage.running.json
docker compose exec -T obsidian-api cat /operator/storage.json > storage.installed.json
cmp storage.new.json storage.installed.json
cmp storage.new.json storage.running.json
```

Check all five sources, destinations and read-only flags against the host. Both
comparisons must be silent and successful. Stop and investigate any difference.
Over HTTPS without cookies, expect HTTP 200 from both `/health/live` and
`/health/ready`. Look for `{"ready":true}` on the latter. Wait for startup and the first model download.
If readiness stays at 503, check the receipts, permissions, model access and cache.
Do not import while unavailable.

### 6. Claim and activate one workspace

1. Open `/ui/account/` on the dedicated HTTPS origin. Enter the proof, username and
   unique password (at least 15 characters), create the administrator and sign in.
   If unclaimed and expired, run `docker compose exec obsidian-api python -m app.account_admin setup-proof`
   privately. See [account setup](VB161C_ACCOUNT.md#claim-the-administrator).
2. In [Settings](VB161D_MANAGED_SETTINGS.md#import-and-activate), require one available
   `default` workspace, only `/vault` and `/data` on the mount allowlist, read allowed,
   write denied and indexing enabled. Review features and actual REST and MCP grants.
   Require read operations only, including literal search and note reads. Stop on any
   unexpected access. Confirm the paths and select **Save imported configuration**.
3. Note the saved revision number. Check **Integrations** for the operator-managed key,
   exact Host and Origin rules and **Workspace and operation grants**. Verify that
   all listed tools are read-only. Select **Activate at next restart**.
   Wait for the restart prompt, then run `docker compose restart obsidian-api`.
4. Repeat step 5's running checks. Confirm the same state and independent continuity
   directories persisted. Reload Settings and require **Active revision** with the
   saved number. On rejection inspect the validation error and keep the deployment
   private. Saving or queuing alone does not activate settings. Once active, managed
   workspace and feature settings take precedence over their old environment values.
5. Without browser cookies, request `GET /api/v1/notes/read?path=Decisions%2FLantern.md`
   over HTTPS. Expect 401 anonymously and 200 with matching path and content using
   `Authorization: Bearer <machine-key>` in a private HTTP client. Stop on unexpected access.

### 7. Verify the decision and back up

In [the library](DASHBOARD.md) at `/ui/`, open Search, choose **Literal** and enter
`amber lantern workshop`. Expect complete coverage of `default` and one result.
Open it. Check `default / Decisions/Lantern.md`, the decision and **Raw Markdown**
against the [original](PRODUCT_ADOPTION.md#decision-note). A snippet alone is insufficient.
For a missing or partial result check coverage details, scope, path and source bytes
before drawing conclusions.

After activation and each settings decision, stop writers (`docker compose stop obsidian-api`
and any other writers), then [verify backups](#backup-recovery-and-rollback). When resuming
with `docker compose start obsidian-api`, repeat the running checks and protected read.

## Before changing an installation

Stop serving, stdio, maintenance and other writers. Record and verify the prior image by
immutable digest and retain a usable copy. Preserve the effective Compose or appliance
configuration, secrets, ports, ACLs, mount sources, read-only flags, proxy configuration,
workspace IDs and paths. Keep these records private. Back up Markdown, indexes before
startup sync, configuration, application state and its independent latest continuity record.
Verify that the backups are readable and that you can restore the old configuration and
image. Do not start v1.7.0 against the only copy of your data.

Follow [upgrade and rollback](V170_RELEASE_NOTES.md#upgrade-and-rollback). Use the
tagged deployment files and image in step 1. For a source build keep `build: .` in the
tagged checkout and use `docker compose build` instead of pulling.

Merge new fields into the existing configuration. Retain both keys, explicit feature disables, transport
settings and any version-1 `KNOWLEDGE_SPACES_JSON` with its exact container paths and binds.
An implicit single vault retains the default identity. Compare the rendered environment
privately with the prior effective values, including values supplied by the old template.

For a previous nested index, retain its original `SEMANTIC_DATA_PATH` (for example
`/vault/.obsidian-chatgpt-data`) and cache path via a Compose override. Verify that exact
subdirectory with `--local`. Do not silently relocate or discard an index. Resolve any
read-only conflict before activation using separately approved writable index storage.
Use the host and proxy checks above with the existing access policy. Keep the prior
receipt. Include every additional workspace and enabled index according to
[storage verification](VB161B_STORAGE.md). Compare complete approvals in the running
container before import and after every restart or recreation.

Only for a genuine upgrade without a prior store, replace `initialize fresh` in
the interactive command in step 5 with `initialize upgrade --previous v1.6.0` or
`initialize upgrade --previous development` for the corresponding baseline.
If a store already exists retain it and its continuity directory. Never initialize
over lost or invalid state.

For a new upgrade store start Compose and claim as above. Review the effective
configuration and prior grant ceilings in [Settings](VB161D_MANAGED_SETTINGS.md).
Save, queue and restart, then verify the active revision, protected reads and intended
capture destination for the installation. A previous revision must also be
reviewed and explicitly activated.
Managed workspace and feature values supersede legacy environment inputs. Host mounts,
read-only restrictions, credentials, proxy trust and transport allowlists still apply.

The [administrator application](DASHBOARD.md) uses a live session and CSRF. Retired browser
cookies and machine keys cannot unlock it. Keep current and previous Bearer keys for REST
and MCP HTTP. Preserve existing HTTP enablement and the exact allowed Host (including any
port) and present Origin entries. Check both accepted and denied requests. Keep stdio
restricted to trusted local processes with the same verified storage and managed settings.
Enabling a feature does not expand imported operation grants. Review expansions explicitly.
Stop serving before running another writer against the same state.

## Proxy prefixes

For a prefix strip it at the proxy and append `--root-path /bridge` to the image's Uvicorn command.
Open `/bridge/ui/` and use `/bridge/ui/#quick-capture` for Web Clipper. Without a prefix use
`/ui/` and `/ui/#quick-capture`.

## Mount-bound identities

Any `linux-mount` entry binds the receipt to the boot and unique kernel mount ID.
Discard the disposable candidate. Even the same host directory can have a different
ID in another container or after restarting the same container. For persistent managed
installations use storage exposing stable filesystem identities before initial import.
Managed revisions retain their approved identities. Replacing the operator JSON cannot
rebind a saved workspace. If those identities are lost, keep it unavailable and preserve
the state and continuity record. Do not initialize over them or substitute a new vault.

For manual operation within one live mount namespace, stop the regular service first.
Start one container with the service mounts and ports, holding the application stopped.
After starting the holder and before recording identities, verify its bind sources
and the underlying host datasets again.

```sh
docker compose run -d --no-deps --service-ports --name vb-serving obsidian-api sleep infinity
docker inspect --format '{{json .Mounts}}' vb-serving
# Pause here for independent host verification.
umask 077
docker exec vb-serving python -m app.core.storage_identity --mounted /vault --mounted /data > storage.serving.json
```

Inspect the receipt, then install it on the host as described above only for the verified
storage. Repeat the observation in that same container and compare it with the installed
file. Use `docker exec -it vb-serving python -m app.account_admin ...` for any required
interactive account command above. Start the server in the foreground in that container.

```sh
docker exec -it vb-serving uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Keep the terminal supervised. For activation, stop Uvicorn cleanly with Ctrl+C, verify
the mounts and receipt again and repeat the foreground command in the same container.
Do not use Compose up, restart or a separate CLI container for this procedure. The holder
does not supervise Uvicorn. After stopping the server, `docker stop vb-serving` followed by
`docker rm vb-serving` ends this session. Treat every subsequent container as unverified.
This procedure cannot guarantee recovery of mount-bound managed settings after mount loss.

For either procedure check cookie-free `/health/live`, default `/health/ready` and a
protected read of known Markdown in each workspace. Liveness alone proves no storage access.

## TrueNAS

The owner tested a [fresh read-only YAML Custom App](RELEASE_CHECKLIST.md#vb-164g-physical-truenas-qualification)
using a candidate on TrueNAS 25.10.8. Keep existing Community installations on the pinned
v1.6.0 image. An image-only update failed, and installed Community upgrades and
rollback remain unverified.

For a Custom App adapt `compose.truenas.yml` and `.env.truenas.example`. Supply the
environment through the host deployment tool, replace local build instructions with the
verified stable image when using image-based installation, and retain the prior published
port (sample 8765), datasets, ACLs and UID/GID. Restrict that port to the proxy. Use the
same verification and interactive account commands in the service environment.

For the local Community source preserve the existing web port, Run As values, vault and
data selections, watcher setting, API key fields and Additional Environment Variables.
Fresh catalog installs default to watching. Explicit false remains disabled. On upgrade
retain the saved boolean and treat missing historical watcher settings as disabled.
Check the effective value in the import preview before saving.
Add persistent state and continuity datasets and read-only Additional Storage at `/operator`
with `STORAGE_IDENTITY_FILE=/operator/storage.json`. Audit additional mounts for conflicts
before rendering. Enter the dedicated hostname and proxy peer. An existing additional
FORWARDED_ALLOW_IPS value takes precedence, so verify it explicitly. The Portal targets
HTTPS port 443 at `/ui/`. Configure TLS separately. Local rendering checks template output
only. Installed migration, reboot, Edit App persistence and rollback remain separate gates.

## Backup, recovery and rollback

After each activation or settings decision stop writers and verify a standalone DELETE-mode
`application.sqlite3` backup. Keep Markdown, configuration, operator approvals and index
backups protected. Secure the latest continuity record separately from state snapshots.
Check the stopped copy with SQLite (`PRAGMA journal_mode` returns `delete` and
`PRAGMA integrity_check` returns `ok`). If sidecars remain, preserve the complete set
and resolve recovery on a separate copy before relying on a standalone backup.

For a lost password or restore follow [stopped-service recovery](VB161C_ACCOUNT.md#back-up-restore-and-recover),
preserving the database and all sidecars together. Restore only a database matching the
latest trusted seal and run
`python -m app.account_admin recover` interactively before restarting. This revokes sessions.
If either component is unavailable, preserve the remaining files and keep the service stopped.

To roll back, stop all writers and snapshot the current Markdown including new captures,
edits and promotion artifacts. Preserve v1.7.0 state, continuity and indexes separately.
Restore the verified prior image digest, settings, mounts, keys and compatible index backup.
Keep current Markdown in place or reconcile every post-upgrade change into a verified copy
before reconnecting it. Never revert the whole vault dataset to the pre-upgrade snapshot.
Keep incompatible artifacts isolated from older writers. Verify note bytes, permissions,
readiness and client access before resuming writes. Rebuild stale indexes from Markdown
only after preserving the original index. Stop on any unresolved identity or data mismatch.
