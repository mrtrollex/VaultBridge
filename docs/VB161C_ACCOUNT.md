# Local administrator account

VaultBridge's local administrator uses `/ui/account/` at the installation's canonical HTTPS origin.
On an upgrade, the Dashboard continues to accept the existing browser API key and Quick Capture grant.
The administrator cookie authorizes the account and managed settings endpoints. Keep existing REST and MCP
keys, MCP stdio settings, and workspace configuration in place.

## Prepare the host

Set these variables for both the application and its local account commands.

| Variable | Example | Purpose |
|---|---|---|
| `ACCOUNT_HTTPS_ORIGIN` | `https://vaultbridge.example.test` | One canonical HTTPS origin. Include a non-default port if used. Leave off the path, trailing slash and default port. |
| `APP_STATE_PATH` | `/state` | Existing, writable app-state directory. Contains `application.sqlite3`. |
| `APP_STATE_GUARD_PATH` | `/state-guard` | Existing, writable directory for the host's account continuity record. Keep it outside database backups and rollback snapshots. |

Use persistent local storage that supports SQLite locking, durable atomic replacement and native file
identity. Mount the directories separately into a container. Keep both outside every vault, semantic
index and model cache. Give access only to the VaultBridge service identity and authorized local operators
using host ACLs or permissions. Provide the mounts and environment through the existing deployment tools.
The guards are checked on account requests and are independent of vault readiness.

Use a dedicated hostname with a browser-trusted certificate. HTTPS can terminate at the server or at
a trusted reverse proxy. Restrict backend access to the proxy, preserve the canonical `Host`, and have
the proxy strip client-supplied forwarding headers before setting its own values. Configure Uvicorn to
trust forwarded headers only from the actual proxy's peer address. Apply the same trust boundary on
every port and path for that hostname because cookies are shared across ports. A proxy prefix goes in
the account URL, for example `https://vaultbridge.example.test/vaultbridge/ui/account/`, with the same
ASGI root-path handling as the Dashboard. Keep passwords and proofs out of URLs, shell arguments,
access logs, and request-body tracing. See [Uvicorn's proxy settings](https://uvicorn.dev/settings/#http).

## Claim the administrator

1. In a private interactive terminal on the host or in the container, run
   `python -m app.account_admin initialize fresh` for a new installation or
   `python -m app.account_admin initialize upgrade` for an existing installation. In a container,
   use `docker exec -it <container> python -m app.account_admin initialize upgrade`, selecting the
   correct mode for the installation.
2. Visit `/ui/account/` over the configured HTTPS origin. Enter the displayed proof and choose a
   username and password. The proof expires in ten minutes. A successful claim consumes it and creates
   the sole administrator. If the proof expires before claiming the account, use
   `python -m app.account_admin setup-proof` to replace it.
3. Sign in. An ordinary session has a 30-minute idle limit and a 12-hour absolute limit. Remember me
   persists across browser restarts and allows seven days idle and 30 days absolute. A server restart
   preserves sessions that are still valid. Sign out revokes the active session on the server. Changing
   the password requires the current password and signs out all administrator sessions.

The browser UI uses Web Locks and BroadcastChannel to coordinate account changes across tabs. Navigating
back to the account page or returning to it rechecks the server. Passwords have a 15-character minimum
and a 256-character maximum. Password storage uses a random salt and a versioned PBKDF2-HMAC-SHA256
verifier with 600,000 iterations. See the [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).

## Back up, restore and recover

- Stop the application and finish any local account command before making a backup. A cleanly
  stopped store uses a single `application.sqlite3` file in SQLite DELETE journal mode. If an
  interrupted store has sidecars, preserve the complete set and resolve SQLite recovery on a
  separate copy before making a verified, standalone backup. Protect backups with the same care
  as the live database. They contain password verifiers and session digests.
- Keep the live continuity directory across ordinary application restarts. Store it separately from
  any snapshot that might roll back the database. A database copy has a different native file identity.
  An in-place rollback past a setup, login, logout or password operation has an older continuity record.
  Both cases close account access. Restoring an entire host, including the independent continuity record,
  removes the live evidence of rollback. Keep the service stopped and run recovery before serving traffic
  after any such restore.
### Restore a standalone backup

1. Stop the application and wait for every local account command and SQLite connection to finish.
   Keep the service stopped through recovery, including after a whole-host restore.
2. Move the current `application.sqlite3` and every associated sidecar present to the same protected
   preservation directory, keeping the original filenames. Include `application.sqlite3-journal`,
   `application.sqlite3-wal`, and `application.sqlite3-shm`, even if the main database is missing.
   Verify the preserved set and check that all four names are absent from `APP_STATE_PATH` before
   continuing. If a move fails, keep the service stopped and complete preservation before copying
   the backup. Keep the preserved files together for inspection or rollback. See
   [SQLite guidance on pairing databases and journals](https://www.sqlite.org/howtocorrupt.html#_mispairing_database_files_and_hot_journals).
3. Copy the verified, standalone DELETE-mode backup into the cleared location as
   `application.sqlite3`. Retain the existing continuity record in `APP_STATE_GUARD_PATH`.
   If the continuity directory was lost, supply a protected empty directory at its configured path.
4. With the service still stopped, run `python -m app.account_admin recover` from an authorized
   interactive terminal using the same settings. It checks the restored database, prompts for a new
   password without echo, deletes every saved session and records new continuity. Start the service
   only after recovery succeeds, then sign in with the new password. Every pre-recovery session,
   including sessions saved in the backup, is revoked.

Use the same `recover` command for a forgotten password. Add `--username <new-name>` if needed.
A missing or unreadable continuity record blocks recovery until the trusted record and a matching
database are available. See [managed state recovery](VB161D_MANAGED_SETTINGS.md#state-recovery).
A missing or unreadable database requires a verified backup. Before the account has been claimed,
preserve any failed initialization files and investigate their loss or corruption before repeating
an explicitly authorized initialization in new empty state and continuity directories.
