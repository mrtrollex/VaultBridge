# ADR 0013 — VaultBridge v2.0 product architecture

- **Status:** Accepted. Amended 2026-12-12 for v2.0.0 stable preparation, 2026-12-16 for [release numbering](#vb-164b-release-numbering) and 2026-12-20 for [v1.7.0 publication](#owner-exception-for-v170).
- **Date:** 2026-12-09
- **Authority:** Owner decisions in VB-161A and VB-164B (release numbering).
- **Source baseline:** `origin/main` at `82776688ac6bb015ae1eac6813573711cb59019f`. The shipped `v1.6.0` and this development baseline are separate compatibility fixtures. The standalone [product website](https://github.com/mrtrollex/VaultBridge/tree/82776688ac6bb015ae1eac6813573711cb59019f/website) is outside the bundled application.
- **Delivery contracts:** [VB-161A through VB-161G](../../BACKLOG.md#vaultbridge-v20-product-consolidation).

## Runtime and data

Use one FastAPI application and one [`SpaceRuntime`](../../app/services/space_runtime.py) composition. Reuse its registry, policy resolver, operations, scheduler, watcher and embedding resource. CLI and MCP stdio use the same composition with the resources their operation needs. Persisted inspection remains inert. Maintenance that would compete for a writable index requires exclusive service ownership.

Derive the initial `default` workspace from the existing single-vault paths. Explicit version-1 workspace definitions retain their IDs, policy, dialects, capabilities and root/data bindings through import. Compatibility adapters preserve REST aliases, operation IDs, response shapes and errors, unqualified default behavior, health/readiness contracts, MCP tool and resource contracts, and CLI commands.

VB-161B must assess existing indexes before startup synchronization can modify them. Reuse an index in place when its binding, model fingerprint and chunking/content signature are compatible. Preserve Markdown bytes. For an incompatible index, stop index writers and retain a consistent copy or existing storage snapshot of the database and required SQLite sidecars before any sync, reset or rebuild. Keep index writes disabled for the affected workspace until preservation and the rebuild destination are verified. Rebuild through existing maintenance from the authorized workspace. For rollback, stop the candidate and restore the preserved index with the prior configuration and binding. Use existing operator backup mechanisms.

## Managed workspaces and durable state

Manage workspace display names, attachment, detachment and authorized policy changes in the application. Automatically select the sole available workspace in the UI. A workspace ID stays bound to its vault root. Detachment preserves Markdown, records the ID as retired and removes its machine access. Attach a different vault under a new ID with its own explicitly authorized machine access. Ordinary edits cannot rebind roots or reuse IDs. Unqualified machine requests remain bound to the original default identity and fail closed if it is detached. A generic workspace migration engine is out of scope. Keep existing filesystem and index boundaries from [ADR 0009](0009-knowledge-spaces-and-scope-policies.md) and cleanup guarantees from [ADR 0010](0010-safety-first-e6-cleanup-outcomes.md).

The host or container operator controls exposed storage, allowed workspace mount roots, UID/GID, read-only mounts, proxy trust and externally supplied secrets. The web app can select only validated paths within those exposed vault roots and their approved semantic storage. It cannot change mounts or filesystem permissions. Existing mount paths remain eligible only after the operator confirms the corresponding allowlist entry. Reject traversal, path overlaps, symlink or reparse escapes, repository aliases and collisions with app state. A read-only vault can use a separate writable index directory.

Reject activation of unsafe or invalid bindings. If a valid configured mount is temporarily missing or inaccessible, keep the application live, mark that workspace unavailable, and keep healthy workspaces usable. Where readiness requires the default workspace, report it unready while the default is unavailable. An unavailable secondary workspace alone does not change default readiness. Verify the expected mount and binding before admitting operations. Never create a replacement vault, use an unmounted placeholder, substitute another workspace or broaden scope.

Use one versioned, app-owned SQLite database for the administrator, sessions, managed configuration and migration decisions. Keep it outside Markdown and derived index/cache storage and include it in backup and recovery. Reuse standard-library SQLite and existing path/identity checks where they meet the state-store boundary. The [semantic repository](../../app/repositories/semantic.py) owns rebuildable vectors and their metadata. Its reset and rebuild lifecycle has no authority over app state.

Use existing settings as the configuration authority until the administrator validates and commits the import. Show resolved paths, effective restrictions and the proposed access changes before committing. After activation, the saved configuration owns workspace and feature settings. Retained legacy environment values are migration inputs and cannot override saved values. Host-owned deployment constraints still apply. An authorized local action must declare a fresh install or an upgrade before initializing an empty store. Missing or invalid state leaves protected operations closed and provides setup or recovery guidance. Retain the last active configuration and allow a validated pending revision to be activated at controlled restart. Persist state and migration decisions atomically so restarting or retrying import cannot change permissions or reapply defaults.

VB-167 permits one exception to controlled restart. With a running active configuration and no pending or failed changes, the administrator can save existing workspace display names and the Dashboard Quick Capture switch together in the account transaction. Private Dashboard requests read these preferences from the active configuration. The runtime generation, recovery point and write authority stay unchanged. Mixed edits follow the normal pending configuration and restart process.

## Authentication and permissions

Use one local administrator and a first-run wizard at the canonical HTTPS origin through the existing trusted proxy. A short-lived, single-use setup proof comes from an authorized local host/container action. Account creation consumes it atomically. Existing API keys and browser cookies confer no setup authority. Use a salted, versioned password verifier with bounded verification cost. Persist only digests of random session tokens and enforce idle and absolute expiry server-side. Remember me extends persistence within those bounds. Support server-side logout, password change and local recovery. Require recent password verification for sensitive account or credential changes and revoke affected sessions on password change, recovery and state restore.

Use host-only Secure, HttpOnly, SameSite cookies, an exact same-origin and CSRF boundary, bounded request handling and account throttling independent of machine credentials. Serve protected browser responses with no-store and revalidate protected UI state across tabs and restored pages. A valid administrator session authorizes ordinary browser writes within a writable workspace after the normal capability, scope and filesystem checks. Quick Capture requires no additional recurring grant. Browser sessions have no authority over machine-only routes. Verify administrator-authenticated protected reads and Quick Capture before retiring API-key browser authentication. Temporary implementation sequencing ends before v2.0 ships with one web application and one browser authentication system.

Preserve current/previous bearer keys for configured REST and MCP HTTP clients. A deployment with supplied keys keeps them under operator control. A fresh deployment can provision a machine key from Integrations and store only its verifier in app state. Use exactly one key source per installation. Existing MCP stdio keeps its local process authorization. Machine credentials confer no browser session or setup access.

For **new writable installs**, default to semantic search, automatic indexing, file watching, MCP HTTP and writes, Quick Capture, relationships, hygiene and supported knowledge operations. MCP HTTP is usable after machine credentials and exact approved Host/Origin rules are configured. Explicit workspace policies, read-only mounts and operator restrictions take precedence. For **upgrades**, initialize machine authority from the previous effective configuration and tool inventory, including permitted operations and scope. Ask once whether to retain or expand that access. Skipping, retrying or interrupting the decision preserves previous authority. For example, an existing key allowed to create/append gains neither newer write tools nor access to another workspace merely because its app or workspace configuration was migrated.

## Web application and release

Use one shell with Home as the landing page and Notes, Search, Inbox, Relationships, Hygiene, Integrations and Settings. Provide prominent Quick Capture, readable Markdown, a compact sidebar and light/dark themes. Use Obsidian and Linear as visual references and Audiobookshelf for operational simplicity. Keep advanced diagnostics in Settings and Integrations. Reuse HTML, CSS and vanilla JavaScript ES modules. Obtain owner approval of visual prototypes before building the full UI.

This decision supersedes the v2-target assumptions about split composition, API-key browser sessions and temporary capture grants in [ADR 0003](0003-web-dashboard-architecture-and-security.md), [ADR 0011](0011-named-knowledge-spaces-dashboard.md) and the affected contracts in [ADR 0004](0004-mcp-integration.md). Historical releases and evidence retain their recorded scope. V2 browser qualification must establish its own evidence alongside the historical [ADR 0012 limitations](0012-vb-156b-qualification-amendment.md).

The original decision skipped v1.7.0 in favor of independent qualification of an exact v2.0 release candidate. Record application-image qualification, Custom App rehearsal and installed Community App qualification separately. Installed catalog lifecycle claims require an explicitly authorized disposable test of the generated Community App package on TrueNAS. Required downstream migration and rollback qualification must pass before stable image promotion. Product approval, visual approval, independent qualification and publication authorization are separate gates.

## Owner exception for v2.0.0

On 2026-12-12 the owner accepted the remaining deployment risk and authorized direct
[stable preparation](../V200_RELEASE_NOTES.md). Skip RC2 publication. For this release
only, installed TrueNAS Custom App and Community App qualification (including upgrade
and rollback) and appliance reboot are waived as prerequisites. They remain unverified.
The [RC2 owner probe](../evidence/vb-161g3/README.md) established ZFS identity across
container restart and recreation only. The exception confers no installed support claim.

Keep the upstream image pin unchanged. Hosted CI on the exact source, release workflow
verification and explicit publication approval remain required. Deployment and catalog
changes require separate decisions.

## VB-164B release numbering

On 2026-12-16 the owner superseded the decision to skip v1.7.0. Discontinue 2.x
development and target v1.7.0 on one active 1.x line. Retain the implementation,
including the storage and migration requirements above and the [Windows profiles](0014-windows-desktop-owner.md).
The earlier qualification exception applied only to that release. At the time,
compatibility with unchanged v1.6.0 installations was unverified. The owner
subsequently approved [withdrawal](../V200_WITHDRAWAL.md) on 2026-12-20.

## Owner exception for v1.7.0

On 2026-12-20 the owner accepted the risk of publishing the stable image and
moving the `1` and `latest` aliases without an installed Community upgrade and
rollback test or a confirmed package-specific Renovate hold. This exception
applies only to [v1.7.0 publication](../RELEASE_CHECKLIST.md#v170-publication).
A Renovate proposal remains possible. The decision confers no Community
upgrade support. Keep the existing catalog deployment on its pinned image.

The fresh Custom App test used a candidate on TrueNAS 25.10.8. The installed
Community upgrade and rollback remain separate, outstanding qualifications.
