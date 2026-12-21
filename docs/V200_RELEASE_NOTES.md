# VaultBridge v2.0.0 release notes

Historical record of the 2026-12-12 build, withdrawn on 2026-12-20. Use the [current release notes](V170_RELEASE_NOTES.md)
and [deployment guide](VB161F_DEPLOYMENT.md) for new installations.
Application, MCP and Python package versions are `2.0.0`. The [release ledger](RELEASE_CHECKLIST.md#v200-published-image-verification)
records exact-source CI, publication and independent verification of the linux/amd64 image.
The stable smoke covered readiness, REST reads and read-only MCP HTTP. Migration, rollback
and ranking evidence remains tied to the release candidates.

## What changes since v1.6.0

- One runtime serves the default vault and explicit Knowledge Spaces. Requests without
  a space still target only the default. REST aliases and operation IDs are preserved.
- The Deep Ocean library replaces both Dashboards. Sign in with a local administrator
  over HTTPS. Browser API-key unlock, old sessions and recurring capture grants retire.
  Review Web Clipper captures in the browser before saving.
- MCP adds bounded batch reads, authorized capture and guarded section editing.
  Fresh writable installations enable MCP writes by default. Review grants before
  exposure. Explicit disables and existing client operation limits still apply.
  Machine credentials remain separate and stdio trusts the OS account.
- After activation, managed settings govern the workspace. Editing the old environment
  cannot override them. Protect administrator state and the independent continuity
  record separately from rebuildable indexes.
- On supported Linux ZFS hosts without a usable filesystem UUID, VaultBridge can bind
  a directory using its filesystem ID, inode and birth time across container changes.
  Existing approvals remain exact. There is no automatic conversion of RC1 receipts.

## Upgrade and recovery

1. Follow the [deployment guide](VB161F_DEPLOYMENT.md). Stop all writers including
   stdio. Retain the verified previous image by digest, configuration, keys, mount
   map and ACLs. Back up Markdown, application state, continuity and every index with
   its SQLite sidecars before startup sync. Verify restoration on a disposable copy.
2. Independently confirm the backing datasets, paths and permissions. Compare full
   receipts after restart and recreation before import. Mount-bound receipts can
   expire. A changed identity can prevent startup. Keep mismatched workspaces offline.
   Never rewrite approval files to force a match. Copies can duplicate identity fields
   and a filesystem ID collision can change an ID on reopen. See [ZFS limits](V200_RC2.md#what-the-receipt-proves).
3. Keep original indexes intact. Check a complete isolated copy before reuse. Never
   discard WAL or SHM files to bypass preflight. For incompatible or uncertain indexes,
   [preserve and rebuild](VB161B_STORAGE.md#preserve-and-rebuild-an-incompatible-index).
4. Configure a dedicated HTTPS origin and trusted proxy. Claim the administrator
   with local proof, choose the actual upgrade baseline and review [Settings](VB161D_MANAGED_SETTINGS.md),
   including roots, read-only policy and machine grants. Activate and restart.
   Verify receipts, protected reads, expected denials and note coverage in each
   workspace. An index-disabled default can return 503 for readiness. Back up activated state.

For rollback, stop writers and preserve the new state, continuity and indexes. Snapshot
current Markdown including new captures and edits. Restore the prior image, configuration
and compatible indexes while retaining current Markdown. Verify hashes, coverage and
permissions before reopening. For state recovery require the matching latest independent
seal and [revoke old sessions](VB161C_ACCOUNT.md) before serving. Stop if continuity is uncertain.

## Qualification and owner decision

[RC1](V200_RC1.md) passed G2 but failed TrueNAS storage preflight when mount IDs changed.
The [local RC1 evidence](evidence/vb-161g1/README.md) and [unpublished RC2 record](V200_RC2.md)
retain their original scope. The reviewed RC2 correction is unchanged in this source.
Only production version fields differ from that candidate.

The [owner's TrueNAS 25.10.8 probe](evidence/vb-161g3/README.md) verified the RC2
image provenance and identical vault and data receipts at initial startup, container
restart and recreation despite changing mount IDs. The record includes the OCI index,
platform manifest, classic Docker configuration ID and observations. The probe did
not start the service or qualify a stable image.

Under the [v2.0.0 owner exception](adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200),
the owner accepted the risks of skipping RC2 publication, installed TrueNAS Custom App
and Community App qualification and appliance reboot. Installed
upgrade and rollback, Edit App persistence, volume retention and recovery, pool import
and service readiness after reboot remain unverified. Changed mounts, lost state or
unavailable continuity can require manual recovery. A manually supervised container cannot
support unattended restart. The upstream Community App image pin is unchanged.

Catalog image updates are automatic. Publication did not deploy the application or update the catalog.
