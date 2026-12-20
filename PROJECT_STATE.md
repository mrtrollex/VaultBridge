# Current project state

Snapshot 2026-12-20. **v1.7.0 is the sole development target and is unreleased.**
[VB-164B](docs/adr/0013-vaultbridge-v2-product-architecture.md#vb-164b-release-numbering)
ends 2.x development. The current implementation retains the administrator application,
managed storage and [Windows profiles with optional Desktop semantic search](docs/WINDOWS.md).
The owner [accepted the fresh v1.7.0 Custom App](docs/RELEASE_CHECKLIST.md#vb-164g-physical-truenas-qualification)
on physical TrueNAS 25.10.8, including ZFS verification, restart, Dashboard search
and authenticated REST and MCP reads. Publication remains blocked on the
[installed Community App upgrade and rollback](docs/RELEASE_CHECKLIST.md#truenas-publication-gate).
The v1.6.0 image-only update lost access in the catalog configuration. Supervised
migration and rollback passed with disposable Linux storage.

[v2.0.0](docs/V200_RELEASE_NOTES.md) remains the published stable release.
The [distribution change](docs/V200_WITHDRAWAL.md) is planned only.
[VB-161A through G](BACKLOG.md#vaultbridge-v20-product-consolidation) concluded under the
[ADR 0013 owner exception](docs/adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200).
See [installation and migration](docs/VB161F_DEPLOYMENT.md) for the operator sequence.
See the [earlier snapshot](docs/history/PROJECT_STATE-pre-v150-cleanup.md) for historical context.

## Working production characteristics

- Markdown remains authoritative. One container uses local CPU embeddings and rebuildable SQLite indexes.
- One runtime handles implicit default and explicit version-1 workspace imports. After activation,
  managed configuration governs the workspace. Persistent state and independent continuity are required.
- Explicit named mode supports one to eight disjoint roots, including exactly one `default`,
  independent policy/index ownership and bounded explicit retrieval federation. An omitted scope
  selects default only; it never expands to the registry.
- REST `/api/v1` and legacy aliases preserve their operation IDs and compatibility behavior.
  HTTP uses current/previous Bearer keys; these authenticate a deployment, not per-user space grants.
  Configured policy/capabilities authorize named operations before owner dispatch.
- Local MCP stdio and enabled HTTP `/mcp` expose exactly ten default read-only tools:
  `list_notes`, `read_note`, `read_notes`, `search_notes`, `related_notes`, `duplicate_candidates`,
  `note_links`, `note_backlinks`, `knowledge_hygiene_scan`, `knowledge_query`.
  Fresh writable installs default to MCP writes.
  Authorized write profiles can add `create_note`, `append_note` and `update_note_section`.
  Eligible profiles also offer `capture_note` with writes enabled.
  Imported ceilings and workspace policies may reduce the visible inventory.
  HTTP Host/present-Origin allowlists and Bearer checks remain separate from stdio OS trust.
- CLI supports reads, bounded Query, Capture, explicit Promotion and read-only Hygiene. Promotion remains
  CLI-only. Explicit scoped provenance uses v2; omitted selection preserves v1.
- VaultBridge serves Deep Ocean at `/ui/` with a local administrator, HttpOnly cookie and
  session-bound CSRF. Logout and `401` clear protected views. No browser API-key unlock remains.
  See [administrator deployment](docs/VB161F_DEPLOYMENT.md).
- Startup reconciliation, optional filesystem watching and persisted compatible-index reuse share
  existing semantic owners. Named readiness covers the authorized default, not every configured space.
  An index-disabled default returns 503 on readiness. Coverage is explicit; default `MAX_NOTE_BYTES` is 1,000,000 bytes.

## Verification boundaries

The [v2.0.0 image verification](docs/RELEASE_CHECKLIST.md#v200-published-image-verification)
records exact-source CI and publication, anonymous GHCR verification and a bounded linux/amd64
smoke covering readiness, authenticated REST reads and read-only MCP HTTP. Stable migration
and semantic ranking were not rerun. Migration, rollback and real-model checks retain their
respective RC1 scopes.

RC1 failed TrueNAS storage preflight. The [unpublished RC2 probe](docs/evidence/vb-161g3/README.md)
verified ZFS receipts across container restart and recreation on TrueNAS 25.10.8. Stable includes
that correction. The probe did not start the service. For v2.0.0, installed Custom App and
Community App qualification, reboot and pool import remain unverified. Earlier [v1.5.0 observations and
coverage limits](docs/RELEASE_CHECKLIST.md#v150-release-evidence) apply only to that release.

## TrueNAS delivery

Local and upstream Community App sources retain the v1.6.0 digest. The upstream template
lacks the local migration settings. Hold automated image bumps until migration is safe.
Form and migration changes require separate authorization.
VB-082 remains partial: Edit App persistence, host reboot, actual generated-catalog upgrade,
rollback/recovery and ixVolume retain/remove evidence remain open. A Custom App restart/image swap
does not close those gates. See [TrueNAS setup](README_TRUENAS.md) and the
[lifecycle runbook](docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md).

## Retained constraints and open work

No cross-process semantic-index lock, atomic multi-root snapshot or hostile-writer/hardlink isolation
is claimed. Stop serving/stdio and other writers before CLI writes or maintenance on the same state.
An uncertain write must be reconciled before retry. ADR 0010 allows opaque native cleanup to retain
a generation in `stopping`; process exit does not prove successful in-process release.
Native dependency security uncertainties retained by the RC publication are not classified as fixed
by this documentation task; no new vulnerability or reachability audit was performed.

The [VB-032 design](docs/adr/0004-mcp-integration.md#vb-032-safe-note-editing-amendment) governs
the implemented VB-033 MCP section update. Deferred options include VB-034 backlink writes and
VB-055 multi-arch.
Reliability/diagnostics/benchmark/refactor candidates need individual accepted contracts.
Use the [backlog navigation](BACKLOG.md#current-work-entry-point) and
[maintainability audit](docs/MAINTAINABILITY_AUDIT.md), not historical implementation sequences.
