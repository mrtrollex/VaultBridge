# Current project state

Snapshot 2026-12-12. [v1.6.0](docs/V160_RELEASE_NOTES.md) is the published baseline.
[VB-161A through F](BACKLOG.md#vaultbridge-v20-product-consolidation) are merged and
independently approved. Feature freeze applies. Published [RC1](docs/V200_RC1.md) passed G2
but failed TrueNAS storage preflight. The owner verified both ZFS receipts across container
restart and recreation on TrueNAS 25.10.8 with the unpublished [RC2](docs/V200_RC2.md)
candidate. This closes the [ZFS container-lifecycle blocker](docs/evidence/vb-161g3/README.md).
The owner accepted the remaining deployment risks on 2026-12-12 and authorized
[v2.0.0 stable preparation](docs/V200_RELEASE_NOTES.md) without RC2 publication.
The [ADR 0013 exception](docs/adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200)
skips installed TrueNAS Custom App and Community App qualification and appliance reboot.
Installed upgrade, rollback and state retention remain unverified. The upstream pin
is unchanged. Exact-source hosted CI, release workflow verification and separate
publication authorization are still required.
See the [earlier snapshot](docs/history/PROJECT_STATE-pre-v150-cleanup.md) for historical context.

## Working production characteristics

These characteristics describe candidate source.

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
  Authorized write profiles can add `create_note`, `append_note` and `update_note_section`.
  Eligible profiles also offer `capture_note` with writes enabled.
  Imported ceilings and workspace policies may reduce the visible inventory.
  HTTP Host/present-Origin allowlists and Bearer checks remain separate from stdio OS trust.
- CLI supports reads, bounded Query, Capture, explicit Promotion and read-only Hygiene. Promotion remains
  CLI-only. Explicit scoped provenance uses v2; omitted selection preserves v1.
- The candidate serves Deep Ocean at `/ui/` with a local administrator, HttpOnly cookie and
  session-bound CSRF. Logout and `401` clear protected views. No browser API-key unlock remains.
  See [administrator deployment](docs/VB161F_DEPLOYMENT.md).
- Startup reconciliation, optional filesystem watching and persisted compatible-index reuse share
  existing semantic owners. Named readiness covers the authorized default, not every configured space.
  An index-disabled default returns 503 on readiness. Coverage is explicit; default `MAX_NOTE_BYTES` is 1,000,000 bytes.

## Verification boundaries

For historical v1.5.0 qualification see the [release ledger](docs/RELEASE_CHECKLIST.md#v150-release-evidence).
The following observations apply only to that release.

The task owner reports isolated stable-image passes for REST authentication/space isolation,
semantic retrieval/index reuse, watcher updates, graceful restart and MCP HTTP/stdio read-only
behavior. These are **operator-provided** observations, not independent CI evidence.
The earlier RC2 copy-vault coverage shortfall is explained by an oversized Markdown file exceeding
the default size limit; no subsequent complete 801/801 regression is established.
Details and evidence limits belong in the [release ledger](docs/RELEASE_CHECKLIST.md#v150-release-evidence).

No MCP-write stable canary, live production migration, public-catalog upgrade or rollback completion
is inferred. Old per-task verification reports retain their original source and platform boundaries.

## TrueNAS delivery

Local Community App source retains the v1.6.0 digest. Local rendering leaves installed
behavior unverified. Refresh upstream before any separately authorized package work.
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
