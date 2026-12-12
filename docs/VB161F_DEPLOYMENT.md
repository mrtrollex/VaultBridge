# VaultBridge v2.0.0 deployment and migration

Use the [v2.0.0 Compose file and environment template](https://github.com/mrtrollex/VaultBridge/tree/v2.0.0).
Read the [release notes](V200_RELEASE_NOTES.md) before upgrading. Installed TrueNAS upgrades
and rollback remain unverified.

## Before changing an installation

Stop serving, stdio, maintenance and other writers. Record and verify the prior image by
immutable digest and retain a usable copy. Preserve the effective Compose or appliance
configuration, secrets, ports, ACLs, mount sources, read-only flags, proxy configuration,
workspace IDs and paths. Keep these records private. Back up Markdown, indexes before
startup sync, configuration, application state and its independent latest continuity record.
Verify that the backups are readable and that you can restore the old configuration and
image. Do not start v2.0.0 against the only copy of your data.

## Compose and storage

For the published linux/amd64 image, replace `build: .` under `obsidian-api` in your local
`docker-compose.yml` with `image: ghcr.io/mrtrollex/vaultbridge:2.0.0`. For an immutable pin,
replace `:2.0.0` with `@sha256:` followed by the [verified OCI index digest](RELEASE_CHECKLIST.md#v200-published-image-verification).
For a source build, keep `build: .` in the tagged checkout.

Copy `.env.example` to a private `.env` for a new installation. Replace example credentials
or leave both keys empty for fresh administrator provisioning. For upgrades merge the new
fields into the existing configuration. Retain both keys, explicit feature disables, transport
settings and any version-1 `KNOWLEDGE_SPACES_JSON` with its exact container paths and binds.
An implicit single vault retains the default identity. Compare the rendered environment
privately with the prior effective values, including values supplied by the old template.

Pre-create and verify these bind sources on the host. Compose refuses to create missing
directories. Check the underlying dataset and mount source even if the directory exists.

| Container target | Required access and purpose |
| --- | --- |
| `/vault` | Existing Markdown. Set `VAULT_READ_ONLY=true` to retain a read-only mount. |
| `/data` | Writable semantic storage with a separate disposable cache at `/data/huggingface`. |
| `/state` | Private persistent local SQLite storage for the account and managed settings. |
| `/continuity` | Private persistent independent continuity directory outside state rollback snapshots. |
| `/operator` | Read-only directory for operator-verified `storage.json`. |

For a previous nested index, retain its original `SEMANTIC_DATA_PATH` (for example
`/vault/.obsidian-chatgpt-data`) and cache path via a Compose override. Verify that exact
subdirectory with `--local`. Do not silently relocate or discard an index. Resolve any
read-only conflict before activation using separately approved writable index storage.
Keep state and continuity outside every vault, index and cache. Use local filesystems with
SQLite locking and durable atomic replacement. Limit state directories to the service
identity and authorized operators (for example owner mode 0700). Match the existing non-root
UID/GID using PUID/PGID in generic Compose. The image defaults to 568:568. Verify traversal,
read and required write access as that identity. Preserve operator ACLs and avoid recursive
ownership or mode changes. Do not use privileged mode or mount a container engine socket.

Configure a dedicated certificate-backed `ACCOUNT_HTTPS_ORIGIN` such as
`https://vaultbridge.example.test` without a path. Allow only the proxy to reach the backend.
Set `FORWARDED_ALLOW_IPS` to its actual direct peer IP, never a wildcard. Strip incoming
forwarding headers, preserve the original Host and set X-Forwarded-Proto to https. For a
prefix strip it at the proxy and append `--root-path /bridge` to the image's Uvicorn command.
Open `/bridge/ui/` and use `/bridge/ui/#quick-capture` for Web Clipper. Without a prefix use
`/ui/` and `/ui/#quick-capture`.

## Confirm the actual storage

After independently checking the host mounts, run `docker compose config --quiet` and
`docker compose pull obsidian-api` (or `docker compose build` for source). Use a private staging file outside all mounts. Include each extra
workspace and enabled index according to [storage verification](VB161B_STORAGE.md).
Keep the previous confirmation. Never regenerate or accept confirmations at startup.
A bind mount can expose an empty host placeholder when its backing dataset is missing.

### Stable filesystem identities

Only use a disposable container to prepare a reusable receipt when **every** directory
has `identity[0]` equal to `linux-filesystem` or [`linux-zfs`](V200_RC2.md). Verify the
complete identity in the serving container. Inspect the complete JSON, paths and
mount types before installing it as `storage.json` in the protected OPERATOR_HOST_PATH.

```sh
umask 077
docker compose run --rm -T obsidian-api python -m app.core.storage_identity --mounted /vault --mounted /data > storage.new.json
```

After starting the service, repeat the observation in the running container with
`docker compose exec -T obsidian-api python -m app.core.storage_identity --mounted /vault --mounted /data`.
Compare the complete output with the approved receipt before import or use. Repeat the
comparison after every restart or recreation. If anything differs, stop and investigate.

### Mount-bound identities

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
interactive account command below. Start the server in the foreground in that container.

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

## Claim, import and activate

The Compose commands below assume stable identities. For manual operation use the same-container
commands above instead. For a genuinely new store run `docker compose run --rm obsidian-api python -m app.account_admin initialize fresh`
in a private interactive terminal. For an existing installation without a store use
`initialize upgrade --previous v1.6.0` or `--previous development` for the development
baseline. If a store already exists retain it and its continuity directory. Never initialize
over lost or invalid state.

Start with `docker compose up -d`. Claim the administrator at `/ui/account/` with the
one-time proof. Use `setup-proof` if it expires before claim. Follow
[Settings and Integrations](VB161D_MANAGED_SETTINGS.md) to review mounts, permissions,
features and machine grants, save the import and activate at next restart. Restart with
`docker compose restart obsidian-api` and verify the active revision, protected reads and
capture destination. A previous revision must also be reviewed and explicitly activated.
Managed workspace and feature values supersede legacy environment inputs. Host mounts,
read-only restrictions, credentials, proxy trust and transport allowlists still apply.

The [administrator application](DASHBOARD.md) uses a live session and CSRF. Retired browser
cookies and machine keys cannot unlock it. Keep current and previous Bearer keys for REST
and MCP HTTP. Preserve existing HTTP enablement and the exact allowed Host (including any
port) and present Origin entries. Check both accepted and denied requests. Keep stdio
restricted to trusted local processes with the same verified storage and managed settings.
Enabling a feature does not expand imported operation grants. Review expansions explicitly.
Stop serving before running another writer against the same state.

## TrueNAS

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
database backup. Secure the latest continuity record independently. For a lost password or
restore follow [stopped-service recovery](VB161C_ACCOUNT.md), preserving the database and
all sidecars together. Restore only a database matching the latest trusted seal and run
`python -m app.account_admin recover` interactively before restarting. This revokes sessions.
If either component is unavailable, preserve the remaining files and keep the service stopped.

To roll back, stop all writers and snapshot the current Markdown including new captures,
edits and promotion artifacts. Preserve v2.0.0 state, continuity and indexes separately.
Restore the verified prior image digest, settings, mounts, keys and compatible index backup.
Keep current Markdown in place or reconcile every post-upgrade change into a verified copy
before reconnecting it. Never revert the whole vault dataset to the pre-upgrade snapshot.
Keep incompatible artifacts isolated from older writers. Verify note bytes, permissions,
readiness and client access before resuming writes. Rebuild stale indexes from Markdown
only after preserving the original index. Stop on any unresolved identity or data mismatch.
