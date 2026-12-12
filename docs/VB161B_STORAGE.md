# Verifying workspace storage

VaultBridge uses one runtime for the implicit `default` workspace and for explicit version-1 workspace definitions.
It keeps `/health/live` available when a workspace cannot activate. An unavailable default returns 503 from
`/health/ready`. Available secondary workspaces can continue serving their authorized operations, and loss of a
secondary workspace alone leaves default readiness unchanged. A workspace omitted at activation can rejoin after
its storage is verified at a controlled restart.

Path-only configurations can require a migration confirmation. A cold process can encounter the same path for
an ordinary local directory and for a placeholder exposed by a missing mount. Confirm the intended directories
once using trusted host or deployment information. VaultBridge verifies the retained confirmation automatically
before use and leaves an unverified workspace unavailable. The same confirmation applies to REST, MCP, and CLI.

## Record confirmed directories

1. Stop VaultBridge and any other index writers. Verify that each configured workspace and index directory is on
   the intended source using the host's mount or volume tools and the deployment configuration. Provision an
   ordinary index directory within that verified storage if it does not exist. Keep the index outside the vault when
   the vault is read-only.
2. Record the observed identities using the same path spelling the service will use. Use `--local` for an ordinary
   directory. Use `--mounted` for a directory configured at a mount point. For an ordinary subdirectory on a mounted
   source, verify the enclosing mount on the host first and record the subdirectory with `--local`. Specify each vault
   root and each enabled index directory once. The command prints a JSON document and creates no files in either root.

   ```sh
   python -m app.core.storage_identity \
     --mounted /vault --local /vault/.obsidian-chatgpt-data \
     > /operator-config/vaultbridge-storage.json
   ```

3. Keep the document outside the vaults and index directories under operator control. Supply its path via
   `STORAGE_IDENTITY_FILE`, or place a read-only deployment secret at `/run/secrets/vaultbridge_storage_identity`
   on Linux. Start VaultBridge and verify default readiness after the index becomes ready. The service does not
   rewrite the confirmation or create identity markers in mounted storage.

Linux uses directory identity and birth time together with a kernel filesystem UUID where available. When the kernel
cannot supply a filesystem UUID, supported [Linux ZFS](V200_RC2.md) directories use the filesystem ID,
inode and birth time. Other fallback receipts bind to the current boot and unique mount identity. A restart of
the application can reuse an identity that still verifies. Storage presented with a changed identity needs the same
independent verification before a new confirmation. Linux needs a kernel that supplies unique `statx` mount IDs.
Ordinary directories require a filesystem that supplies directory birth time. A confirmed mount point without birth
time can use a boot and mount confirmation. [Linux `statx`](https://man7.org/linux/man-pages/man2/statx.2.html)

On native Windows, use absolute local drive paths. The confirmation compares the volume GUID, directory file ID,
and directory creation time. A reparse path or a share without the required native identity stays unavailable.
Use the same file after restart if those values still verify. [Windows volume naming](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-volume)

For Docker and TrueNAS, confirm the host-side source before recording the paths visible inside the application.
An apparent container bind mount is insufficient if the host source is itself an unmounted placeholder. A filesystem
UUID confirmation can survive a container mount namespace change when the same filesystem and directory identities
remain visible. If only a boot and mount confirmation is available, a recreated mount namespace needs fresh evidence.
On TrueNAS, storage support depends on the kernel and filesystem identities visible to the container.

## Preserve and rebuild an incompatible index

1. Stop all writers on the affected index. Use the existing storage snapshot or make a consistent stopped-service copy
   of the SQLite database and any WAL, SHM, or rollback-journal material. Verify the copied files, then use an isolated
   copy to verify that SQLite can open the captured set and pass `PRAGMA integrity_check`. Keep the prior configuration
   and preserved files together for rollback.
2. Provision and verify an empty index destination on the authorized storage. Keep the old index in place. Configure
   the candidate to use the verified destination with the same workspace ID and vault root. The existing implicit
   maintenance command `python -m app.cli index rebuild` builds the new index from the vault. Explicit workspace
   definitions keep their existing CLI maintenance guard. Serving startup will refuse to write an incompatible
   existing database, including one whose sidecars prevent immutable verification.
3. Before rollback, stop the candidate and all index writers. Restore the preserved SQLite files to the original
   destination and restore the prior application and configuration. Files written to the Markdown vault after upgrade
   remain authoritative. Check the restored index and let the prior service reconcile subsequent Markdown changes.
