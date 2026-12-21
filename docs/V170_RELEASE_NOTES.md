# VaultBridge v1.7.0

**Upgrading from v1.6.0 requires operator action.** Pin the current image by digest
before changing anything. With the previous TrueNAS catalog settings, switching only
the image left liveness green while authenticated reads and readiness returned 503.
Wait for a qualified migration for your installed package.

## Testing and compatibility

The release commit passed the Python, Docker and Chromium Dashboard CI checks.
We also tested a fresh, read-only 1.7.0 candidate as a YAML Custom App on
physical TrueNAS 25.10.8. The checks covered storage, restart, sign-in,
literal and semantic search, REST and MCP reads, and rejection of unauthenticated requests.

**TrueNAS Community App users:** Keep the existing 1.6.0 deployment pinned.
We tested supervised migration and rollback in Docker. Upgrade and rollback of an
installed Community App remain unverified. An image-only upgrade failed with the
old catalog settings. If you track `1` or `latest`, pin your current digest before pulling.

## What changes

The Python package, application and MCP server report `1.7.0`. MCP protocol versions
are unchanged.

- Since v1.6.0, one library serves the default vault and named workspaces. A local
  administrator signs in over HTTPS. Browser API-key sessions and recurring capture
  grants are retired. Machine keys remain separate.
- Manage settings in the Dashboard, review Web Clipper submissions, read notes in
  batches through MCP, and grant access to capture and guarded section edits.
  Review machine grants before exposure. Fresh writable installs default to MCP writes.
- Windows supports read-only local MCP through Lightweight or a shared Desktop process.
  Desktop can opt into local semantic search. The unsigned test installer remains internal
  and is excluded from public release assets.

## Upgrade and rollback

1. Stop all writers, including stdio. Keep the previous image digest, configuration,
   keys, mount map and permissions. Back up Markdown, indexes with SQLite sidecars,
   existing state and its independent continuity record. Test restoration on a copy.
2. Use the deployment files from tag `v1.7.0` and the verified linux/amd64 image
   `ghcr.io/mrtrollex/vaultbridge:1.7.0` pinned by digest. Follow the
   [supervised upgrade procedure](VB161F_DEPLOYMENT.md#before-changing-an-installation)
   with the v1.7.0 files and image. Confirm backing storage and
   complete receipts across restart and recreation. Keep mismatched mounts offline.
   Preserve incompatible indexes before rebuilding on separately verified storage.
3. Configure HTTPS and proxy trust, persistent state, separate continuity and the
   read-only operator receipt. For a v1.6.0 installation without a prior store, use
   `python -m app.account_admin initialize upgrade --previous v1.6.0` locally in the
   service environment in a private interactive terminal. Claim the account, review
   paths, permissions and feature settings, save the import, activate and restart.
   For an existing managed installation, retain its state, continuity, approvals and
   settings. Never initialize over missing or invalid state.
4. Verify readiness, expected note coverage, protected reads, denied access and
   semantic retrieval before resuming writes. A deliberately index-disabled default
   can remain unready. Back up activated state.

To roll back, stop writers and preserve the new state, continuity and indexes separately.
Retain current Markdown including new edits and captures. Restore the prior image,
configuration and compatible index backup. Recheck hashes, coverage and access. Follow
[account recovery](VB161C_ACCOUNT.md#back-up-restore-and-recover)
for a managed store and require the matching latest continuity record.
