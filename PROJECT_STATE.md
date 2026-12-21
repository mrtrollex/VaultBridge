# Current project state

**[VaultBridge v1.7.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.7.0) is the stable release as of 2026-12-20.**
The [release ledger](docs/RELEASE_CHECKLIST.md#v170-publication) records the source,
CI, published image and verification limits. See [installation and migration](docs/VB161F_DEPLOYMENT.md)
and [Windows profiles](docs/WINDOWS.md).

Keep TrueNAS Community deployments on their existing v1.6.0 image. A change to
the image alone caused readiness and authenticated reads to fail with HTTP 503.
The owner accepted the remaining upgrade risk for this release only.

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

CI passed on the release commit. The publishing workflow verified the source,
built the linux/amd64 image and published its stable tags. The
[published image](docs/RELEASE_CHECKLIST.md#published-image-verification) passed
release, named-workspace and MCP HTTP checks by digest on 2026-12-21.
The default vault exercised semantic search and index reuse. The named checks
ran with semantics disabled.

A [fresh read-only Custom App](docs/RELEASE_CHECKLIST.md#vb-164g-physical-truenas-qualification)
using a candidate build passed on physical TrueNAS 25.10.8. The owner verified
ZFS storage, restart, Dashboard search and authenticated REST and MCP reads.
Supervised migration and rollback passed with a candidate on disposable Docker storage.
The [installed Community workflow](docs/RELEASE_CHECKLIST.md#truenas-publication-gate)
remains unverified.

## TrueNAS delivery

The repository's [local Community source](ix-dev/community/vaultbridge/ix_values.yaml)
still pins v1.6.0. On 2026-12-21 TrueNAS published [Community package 1.0.17](docs/RELEASE_CHECKLIST.md#truenas-publication-gate)
with v1.7.0 and the previous two-mount template. Avoid image-only updates.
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
