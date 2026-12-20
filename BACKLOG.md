# VaultBridge Backlog

Tasks are intentionally small enough to hand to Codex one at a time.

Legend:

- **P0** — required before public `v1.0.0`
- **P1** — high-value improvement
- **P2** — later / optional
- ✅ — completed
- ▶ — next recommended task

`BACKLOG.md` is the authoritative source for individual task scope. `ROADMAP.md` describes milestones and direction.

## Current-work entry point

Updated 2026-12-20. The [release ledger](docs/RELEASE_CHECKLIST.md#v200-published-image-verification)
records stable image verification. [PROJECT_STATE.md](PROJECT_STATE.md) summarizes current limits.

| Work class | Current boundary / where to start |
| --- | --- |
| VB-164G — Physical TrueNAS | Owner accepted the [fresh YAML Custom App](docs/RELEASE_CHECKLIST.md#vb-164g-physical-truenas-qualification) on 25.10.8. |
| VB-164C — Release preparation | [v1.7.0 is blocked](docs/RELEASE_CHECKLIST.md#truenas-publication-gate) pending installed Community App upgrade and rollback qualification. Complete the release before Windows Dashboard work. |
| VB-165 — Future onboarding work | [Owner feedback](#vb-165-onboarding-feedback) from the physical installation. |
| VB-164B — Return to 1.x | [v1.7.0](docs/adr/0013-vaultbridge-v2-product-architecture.md#vb-164b-release-numbering) is the only development target. Preserve all features and storage contracts. [Distribution changes](docs/V200_WITHDRAWAL.md) are deferred. |
| Current focus | [Product adoption](#product-adoption) takes priority over feature expansion. C, D and H merged. VB-162F is ready for owner review. |
| Completed in v2.0.0 | [VB-161A–F](#vaultbridge-v20-product-consolidation) delivered the unified runtime, account, managed configuration, web application and deployment consolidation. |
| Release completed | [VB-161G](#vb-161g--migration-qualification-and-v20-release-preparation) concluded under the owner exception. [v2.0.0](docs/V200_RELEASE_NOTES.md) was published and independently verified. |
| Also shipped | VB-156E release work, VB-158 Web Clipper, VB-159 MCP capture, VB-160 batch reads and VB-033 section editing. |
| Blocked on external/operator evidence | VB-082 remains partial. Edit App persistence, host reboot, generated-catalog upgrade, rollback/recovery and ixVolume retain/remove need authorized disposable TrueNAS evidence. |
| Separate downstream delivery | VB-106 package-source MCP fields and legacy migration preparation exist; upstream form delivery and lifecycle validation remain separate. Refresh upstream before any delivery task. |
| Optional candidates | VB-034 verified backlink insertion and VB-055 multi-arch remain optional. Diagnostics, qualification tooling and measured refactors are roadmap candidates requiring contracts. |
| Completed / historical | [VB-157 Quick Capture](#vb-157--quick-capture-mvp--p1) merged in PR #167. VB-001–VB-031 foundation/retrieval (where marked), VB-040–VB-060 (except VB-055), Dashboard/MCP/relationship/PKM/Query/Capture/Hygiene work, and accepted VB-150/VB-151/VB-152 retain their dated scope and evidence below. |

Renovate can propose TrueNAS catalog image updates automatically. Do not force an image update or open
a version-only upstream PR. No follow-up implementation is authorized here.
The P0 legend above describes the original v1.0 task taxonomy; current candidate priorities live in
[ROADMAP.md](ROADMAP.md#4-current-priorities) and do not reclassify those contracts.

## VB-165 onboarding feedback

The owner reported these issues during VB-164G. They are future usability work
and do not change the v1.7.0 release criteria.

- Before initialization, the Dashboard shows an unclear unavailable-state error.
- Manual storage initialization requires a terminal.
- Importing raw JSON is unsuitable for ordinary users.
- The distinction between saved and active revisions is confusing.
- The activation step for a newly generated machine credential is easy to miss.
- `Server API_KEY is not configured` is misleading when a credential awaits activation.
- Quick Capture remains visible when disabled.
- The desktop Dashboard leaves too much space unused.

## VB-163F — Native Windows semantic search

Offer [local semantic search](docs/WINDOWS.md#optional-local-semantic-search)
only by explicit selection during a new Desktop installation. Share the existing CPU
embedding model, persistent bound SQLite index, scheduler and watcher in the tray
owner. Keep Lightweight and existing profiles unchanged. Verify installation
independently of indexing, test real MCP retrieval, restart reuse, external edits
and failure handling with disposable Windows fixtures. Internal owner candidate only.
Owner client testing, signing and distribution remain separate.

## VB-163E — Windows Desktop and shared read-only MCP

Offer [Desktop](docs/WINDOWS.md#vaultbridge-desktop) explicitly in the existing x64
installer. Keep lightweight as the default. One manually launched native tray owner
serves independent stdio relays through local authenticated named pipes under
[ADR 0014](docs/adr/0014-windows-desktop-owner.md). Verify two clients, isolation,
storage refusal, cleanup, registration conflicts and lightweight installation.
Internal owner test only. Semantic activation, dashboard, upgrades and distribution
remain separate.

Deferred lifecycle hardening. If a client stops reading stdout, its dedicated relay
can remain blocked after Desktop exits. The owner can still shut down cleanly.

## VB-163C — Optional ChatGPT Desktop and Codex connection

Extend the [verified Windows installer](docs/WINDOWS.md#connect-and-verify) with a separate
informed approval to append only the installed read-only stdio entry to an existing native
Windows user configuration. Preserve unrelated bytes and permissions, retain a private
backup and refuse ambiguous, conflicting or changed settings. Repeating an equivalent
registration must do nothing. Keep installation, manual setup and retry independent of
registration. Exercise the rebuilt EXE, storage containment and isolated client discovery
and retrieval. Actual desktop access still requires owner verification after restart.
No client installation, hosted turn, upgrade, signing or release.

## VB-163B — Native Windows x64 installer

Build an unsigned [owner test installer](docs/WINDOWS.md) for VB-163A. Run as the current
user, require interactive approval of the live storage identity and publish client settings
only after both stdio checks pass. Exercise the compiled wizard against disposable storage,
including cancellation and occupied destinations. Keep cleanup and client registration manual.
No release, upgrades, additional runtime or change to the read-only profile.

## VB-163A — Native Windows read-only MCP Quick Setup

[Source candidate](docs/WINDOWS.md) for owner review. Provision private CPython 3.12 and the
existing requirements on Windows x64. Explicitly confirm one local vault, then verify the
existing stdio server with writes, indexing, watching and HTTP disabled. Require literal
search, exact synthetic Markdown retrieval, clean exit and safe failure without replacing
existing state. Keep client registration manual. Signed distribution, upgrades, semantic
onboarding and other deployment modes are outside this task.

## Product adoption

The first audience hypothesis is technically capable Obsidian users who already self-host
services and use MCP-compatible AI clients. The owner approved the order **C → D → H → F → G**.
Each task requires separate authorization. No runtime changes, new infrastructure, telemetry,
publication, outreach or TrueNAS work are authorized here.

### VB-162A — User Journey Audit

**Complete.** The [journey audit](docs/PRODUCT_ADOPTION.md) estimates fresh-install effort,
separates upgrade costs and records findings, trade-offs and evidence limits. The owner
accepted the strategic review's recommendation to revise the roadmap.

### VB-162B — Product Positioning

**Merged into C and F.** C needs only a short explanation of audience, outcome, hosting
prerequisites and privacy. F may later adapt verified claims for public entry points.

### VB-162E — Use Cases and Examples

**Merged into C and D.** C defines one synthetic Markdown decision note with a known
phrase, expected path, question and reference answer. D reuses it unchanged.

### VB-162C — Verified Installation and First Value

**Merged.** [Installation results](docs/PRODUCT_ADOPTION.md#installation-results) · PR #186.

Document and perform one disposable fresh installation
using the [existing Compose deployment](docs/VB161F_DEPLOYMENT.md), published stable
`ghcr.io/mrtrollex/vaultbridge:2.0.0` on linux/amd64, one default workspace and the
single fixture described under VB-162E. Keep upgrades and recovery in their existing guides.

1. Record prerequisites and image identity. Verify the five bind sources, service access,
   independent state and continuity persistence, trusted HTTPS proxy and storage receipts.
2. Initialize fresh, claim the administrator, review the mount and machine grants, save
   the import, queue activation and restart. Recheck identities, active revision, health
   and protected access. Preserve the documented backup requirements.
3. Verify that literal search returns the expected path. Open the source note and compare
   the decision with the fixture. Record coverage and the [walkthrough measures](docs/PRODUCT_ADOPTION.md#measurement).
4. Record what D needs for read-only MCP HTTP, including separate credentials, exact
   Host and Origin rules and disabled MCP writes. Leave client testing to D.

Accept only with evidence of the opened, matching note and intact safeguards. If storage
identity changes, readiness fails or another prerequisite blocks the path, record the
failed step, expected and actual result, and any product decision needed. Leave blocked
steps unverified. No workarounds that weaken controls or expand the task.

### VB-162D — Verified AI Integration

**Merged.** [AI integration results](docs/PRODUCT_ADOPTION.md#ai-integration-results) · PR #187.

Use one actual compatible AI client with C's workspace and fixture. Record client version
and data handling. Verify Streamable HTTP, exact allowlists, Bearer authentication,
anonymous denial and effective read-only MCP tools. Ask the fixture question without
supplying its answer. Verify that the client retrieves the note and gives the correct
decision with its exact source path. Record measures through that answer. Tool success
alone is insufficient. Report missing evidence or a wrong answer as a failed attempt.

### VB-162H — Feedback and Adoption Review

**Merged in PR #188.** The [adoption decision](docs/PRODUCT_ADOPTION.md#adoption-decision)
recommends F. Independent use and retention remain unknown.

Immediately after C and D, review technical runs separately from voluntary independent
walkthroughs. Include opt-in follow-up on return for another real task and usefulness.
Report observed counts, assistance, first stops and unknowns, including absent feedback.
Recommend one improvement, proceeding or waiting for more evidence.

### VB-162F — Product Presentation

**For owner review.** [Drafts and publication recommendation](docs/PRODUCT_ADOPTION.md#product-presentation).

Draft minimal website and GitHub changes for owner review. Verify both routes reach current setup, label
historical material and explain what a hosted AI client may receive. No redesign or publishing.

### VB-162G — Discovery and Distribution

**Deferred until after F.** Assess one existing Obsidian or self-hosting directory listing
against the demonstrated journey. Record claims, destination, ownership and correction
cost. Recommend update or skip with evidence. No submission or package changes.

## VaultBridge v2.0 product consolidation

**Completed with v2.0.0.** The original [ADR 0013](docs/adr/0013-vaultbridge-v2-product-architecture.md)
contracts below preserve the v1.6.0 and development baselines. Their sequencing and approval
requirements record the release history. The VB-161G exception governs outstanding evidence.

### VB-161A — Accepted product architecture

- **Scope and dependencies:** Record the owner's decisions against the verified `origin/main`, the released contract and the accepted ADRs. Deliver this ADR and the B–G contracts.
- **Acceptance:** Specify one runtime, one application, one local administrator and one managed configuration authority after import. Record the change from the original assessment on workspace management, new-install MCP writes, browser write grants, visual approval and the v2.0 release path. Carry the five accepted review corrections into the implementation and release gates below.
- **Compatibility and security:** Identify superseded decisions and retained machine, data, policy, browser and cleanup boundaries. Keep historical evidence tied to its source.
- **Non-goals:** Runtime, authentication, UI, deployment, release execution or a catalog change.
- **Owner decisions:** Product direction accepted in VB-161A. The visual prototype and release authorization gates belong to E and G.

### VB-161B — Unified runtime and default workspace

- **Scope and dependencies:** After A, normalize implicit and explicit configuration once. Route FastAPI, MCP HTTP, stdio and CLI through the existing runtime owners. Use the existing operation-specific resource profiles where possible. Retain the existing browser behavior until C and E take over.
- **Acceptance:** One serving generation for either configuration. The derived `default` resolves the same vault and index. Verify shared lifecycle admission and shutdown, external-change coverage and read-only mounts with separate writable index storage. With a configured mount unavailable, liveness stays up, healthy workspaces remain usable and affected workspace operations fail closed. An unavailable default fails default readiness, while an unavailable secondary alone leaves default readiness unchanged. On a compatible warm fixture, unchanged notes require zero re-embedding. Record startup time and memory against v1.6.0 to expose regressions.
- **Compatibility and migration:** Preserve CLI maintenance and inspect modes, default/explicit REST projections including health/readiness, MCP schemas and resource URIs, and the development baseline's batch reads, capture and section editing. Preserve workspace IDs, paths and index bindings. Before startup sync can mutate an incompatible index, stop writers and verify a consistent copy or existing storage snapshot of the database and required sidecars. Keep affected index writes blocked until preservation and the rebuild destination are verified. Qualify an existing-maintenance rebuild from the authorized root and a stopped-service rollback to the preserved index and prior configuration. Record any public difference before switching an entry point.
- **Security:** Reject unsafe or invalid bindings before activation. Test missing and inaccessible mounts, unmounted placeholders, unsafe or overlapping paths, namespace mismatch, scope denial and cleanup failures on native Windows and Linux/WSL. Verify the expected mount before resuming workspace operations. No replacement vault, substituted scope or expanded authority.
- **Storage identity decision:** Verify retained native storage evidence automatically. Ambiguous path-only installations require one operator confirmation before activation. Fail closed when the expected source cannot be verified. Support confirmed ordinary directories and read-only mounts. Keep confirmation and index preservation under existing operator control. See [workspace storage verification](docs/VB161B_STORAGE.md).
- **Non-goals and owner decisions:** Managed workspace UI, new defaults, account setup, a new backup subsystem, package changes and version bump. No new owner choice unless a public contract cannot be preserved.

### VB-161C — Local account authentication

- **Scope and dependencies:** After B, add the app-state database and a minimal HTTPS wizard, login and account flows. Use an operator-issued setup proof, server-side sessions, Remember me, logout, password change and local recovery. Verify password-hash cost and concurrency alongside indexing on a representative small host.
- **Acceptance:** An authorized operator can claim the sole account exactly once, log in, restart, sign out, change the password and recover access. Verify setup races and expiry, ordinary and remembered session limits, revocation after logout/password change/recovery, restored state, stale requests and cross-tab/browser history behavior.
- **Compatibility and migration:** Keep current and previous machine keys, MCP's local stdio trust and the existing machine-rate-limit contract independent. Upgrade users create the administrator using the same operator-proven wizard. Leave retirement of API-key browser authentication to F, after E demonstrates protected reads and Quick Capture with an administrator session and without the former recurring write grant. Document the HTTPS prerequisite and the backup/restore procedure for app state.
- **Security:** Require trusted canonical HTTPS, secure cookies, a strict browser route boundary, CSRF, bounded inputs, independent setup/login throttling and no secret-bearing logs. Reauthenticate sensitive account operations. Verify browser cookies cannot authorize REST/MCP machine operations and machine keys cannot claim an account.
- **Non-goals and owner decisions:** Registration, multi-user roles, SSO, email workflows and a new authentication service. No new owner choice unless an added security dependency needs approval.

### VB-161D — Workspace and feature management

- **Scope and dependencies:** After B and C, add focused Settings and Integrations workflows for listing, importing, attaching and detaching workspaces under operator-exposed roots, changing display names and making authorized policy changes. Detach retires the identity and preserves Markdown. Manage the supported feature controls and fresh-install machine-key provisioning. Activate saved changes through a controlled restart.
- **Acceptance:** An implicit upgrade imports its current paths and policy. Explicit version-1 JSON imports losslessly. Test that display-name and authorized policy changes preserve identity, root rebinding and retired ID reuse are rejected, and a different vault receives a new ID with no inherited machine access. Show validation results and pending, active or unavailable workspace state. Test interrupted and repeated import, rejected activation, recovery of the previous revision, explicit disables, and safe default behavior across fresh writable, read-only and existing installations.
- **Compatibility and migration:** Preserve the effective machine authority as a ceiling on upgrades. Retaining access, dismissing the prompt and restarting all keep that ceiling. Require an authenticated, recorded operator decision naming the affected workspaces and operations before expanding it. Check generated and discovered MCP tools as well as dispatch permissions. Retain existing externally managed keys and carry forward effective Compose/catalog settings, including absent values with historical defaults.
- **Security:** Keep mounts, proxy and filesystem permissions host-owned. Validate root and repository identity at save and activation. Reject symlink/reparse escapes, overlap, state collisions, mixed or conflicting configuration and scopes outside the allowed mounts. A detached default cannot retarget unqualified machine access. App-state loss cannot silently restore old configuration authority or fresh-install defaults.
- **Non-goals and owner decisions:** Hot reconfiguration, filesystem administration, a generic workspace migration engine, automatic data movement, generic environment editing and per-client RBAC. Each installation's operator approves its imported mount allowlist and any machine-access expansion.

### VB-161E — Web application redesign and feature parity

- **Scope and dependencies:** Base the functional UI on C and D. Design Home, Notes, Search, Inbox, Relationships, Hygiene, Integrations and Settings with one vanilla ES-module shell. Before full implementation, present desktop and mobile prototypes with the sidebar, Home, reader and Quick Capture, including the light and dark direction.
- **Acceptance:** Home is the landing page. Single-workspace navigation requires no selection. Carry forward Browse, reader, literal and semantic Search, filters and coverage, bounded Query, outgoing links/backlinks, Hygiene, status and integration references. Make Markdown readable and safe. Prove administrator-session protected reads and Quick Capture without a recurring write grant before the browser authentication cutover. Preserve capture IDs and uncertain-save handling. Verify keyboard navigation, focus, 320px reflow, empty and denied states, partial coverage and mobile capture. Retain actual desktop and mobile screenshots for visual review.
- **Compatibility and migration:** Preserve `/ui/`, proxy-prefix navigation, the `#quick-capture` Web Clipper copy/paste handoff, capture provenance and the existing CLI promotion path. Keep technical diagnostics accessible under Settings and Integrations.
- **Security:** An active admin session and the normal CSRF, scope, capability, mount and read-only checks authorize ordinary capture. Keep protected responses no-store. Exclude active HTML and automatic remote resources from Markdown, validate navigation targets and clear stale protected views.
- **Non-goals and owner decisions:** No frontend framework, general note editor, graph editor or new browser promotion workflow. Owner approval of visual prototypes gates full UI implementation.

### VB-161F — Legacy removal and deployment consolidation

- **Scope and dependencies:** After B–E pass their parity gates, including protected reads and Quick Capture on administrator authentication, delete the alternate app/lifespan, raw-owner composition, superseded indexer/watcher wiring, old Dashboard shell and signed API-key browser auth. Move behavioral assertions before deleting implementation-specific tests. Update Docker, Compose, Custom App and in-repository Community package source and operator docs in this slice.
- **Acceptance:** One runtime, one shell and one browser authentication system remain. Compatibility adapters delegate to existing operations and own no workers or repositories. Verify Compose and candidate image defaults, mount/state permissions and proxy-prefix setup. Check local catalog rendering and migration fixtures for port, Portal/HTTPS guidance, managed storage, read-only vaults, API key fields and existing Additional Environment Variables.
- **Compatibility and migration:** Keep rollout and rollback instructions for existing single-vault, explicit workspace and Custom App installations. Preserve effective appliance settings and mounts, state and index backups and a verified prior image. Rebase catalog changes on the upstream package and its current schema before qualifying the generated package.
- **Security:** Run non-root and preserve operator ACLs and mount restrictions. Keep a dedicated trusted HTTPS hostname, explicit forwarded-header trust and safe MCP Host/Origin checks. Liveness remains usable for container checks without issuing browser sessions.
- **Non-goals and owner decisions:** No v1.7.0 release, production rollout or publication in this slice. Upstream package delivery needs its own authorization and acceptance.

### VB-161G — Migration qualification and v2.0 release preparation

**Completed under the [owner exception](docs/adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200), 2026-12-12.**
RC1 failed TrueNAS storage preflight. The [RC2 probe](docs/evidence/vb-161g3/README.md)
verified ZFS identities through container restart and recreation. RC2 publication, installed
Custom App and Community App qualification and appliance reboot were skipped. Installed
migration and rollback remain unverified. VB-082 stays separate.

**Original qualification plan**

- **Scope and dependencies:** After F and the accepted E prototype gate, run source-bound release qualification, prepare `v2.0.0-rc.1` metadata and document the operator upgrade/recovery sequence. Compare the candidate with the recorded release and development fixtures, then obtain independent review.
- **Acceptance:** Verify fresh bootstrap, legacy single-vault upgrade, explicit workspace import, active machine-client continuity and denied expansion, read-only installations, account recovery and rollback using disposable data. Qualify native Windows and Linux/WSL and record actual browser screenshots and session behavior behind the proxy. Record application-image qualification by exact digest, a separate disposable Custom App upgrade/rollback rehearsal, and separate installed Community App evidence. Claim installed catalog coverage only after an explicitly authorized disposable test of the generated package on TrueNAS. Record installed digest and lifecycle results, including generated-package upgrade, Edit App persistence, reboot, rollback and app-state volume retention/recovery.
- **Compatibility and migration:** Prove Markdown preservation, compatible index reuse and preservation of incompatible indexes before sync can change them. Restore the verified old digest/settings without losing Markdown written since upgrade. Recover app state with old sessions revoked. Hold stable aliases until required downstream migration and rollback checks pass and catalog adoption is coordinated.
- **Security:** Recheck setup claim denial, session replay and revocation, unauthorized machine writes, read-only behavior, proxy and Host/Origin boundaries and absence of secret material from evidence.
- **Non-goals and owner decisions:** Release preparation does not include stable publication, upstream submission or operator deployment. Any RC distribution, stable promotion or deployment requires explicit authorization, including the disposable installed-catalog test path. An unresolved migration, rollback or downstream acceptance failure holds stable promotion.

## Retained task contracts

The specifications below preserve task IDs, acceptance criteria, design-only/runtime distinctions
and dated execution notes. A missing checkmark is not by itself an open-work instruction; consult
the task's explicit status/evidence. Historical release plans are not authority to reuse a tag.

## Accepted named Knowledge Spaces Dashboard design

### VB-156A — Knowledge Spaces Dashboard architecture and security design — P1

**Status:** ✅ Completed and ACCEPTED on 2026-11-20 for architecture/design only, after the fresh
independent architecture/security review returned APPROVE and the owner accepted the reviewed design.
Owner acceptance covers all six decisions in ADR 0011 section 16, including the journal exception,
fail-closed recovery, stateless session limits and whole-hostname deployment trust.
At VB-156A design acceptance, no Dashboard implementation, publication or deployment was claimed;
VB-156B–E were future work. The later VB-156B implementation acceptance is recorded below.
The first independent architecture/security review returned FIXES REQUIRED for two HIGH findings:
cross-tab cookie resurrection and the hostname/port cookie trust boundary. The documentation-only
repairs were approved by the second fresh independent review; the owner accepted those reviewed decisions.

**Goal:** define a practical read-only first-party named Dashboard using existing domain owners,
with precise authentication, discovery, selection, compatibility, security and phased UX contracts.
Current named `/ui`/assets/session 404 and named REST cookie rejection remain unchanged.

**Design:** [ADR 0011 — ACCEPTED](docs/adr/0011-named-knowledge-spaces-dashboard.md).
The accepted design replaces only VB-152's named UI/cookie/discovery exclusions through separately
authorized implementation; its current runtime constraints remain in force until that implementation.

**Scope and acceptance criteria:**

- Inspect repository guidance, current state, ADRs 0003/0009, actual UI/session/authentication,
  registry/runtime/operations/REST Query and nearest backend/browser tests. Distinguish implemented
  behavior from accepted invariants, superseded sessionStorage history and proposed additions.
- Specify `/ui/` unlock/restore/logout, readable-space selection, one-space browsing/raw Markdown
  reader, explicit federated literal/semantic search, practical typed Query filters, local verified
  wikilink relationships, and honest capabilities/status/coverage with accessible failure states.
- Resolve current-format signed cookie reuse, current/previous-key rotation, exact named read-route
  validation, CSRF/origin, rate/error semantics, HTTPS/proxy prefixes, logout/401/cancellation races,
  no-store/history/BFCache privacy and stateless revocation limits. Tokens confer no space grants.
- Address the confirmed session finding with validation-only named GET (no Set-Cookie/renewal),
  origin-wide Web Locks for explicit POST/DELETE, and two bounded nonsecret lifecycle records to
  quarantine abandoned cookie mutations across reload/tab closure. BroadcastChannel is optional
  notification, never the ordering authority. Missing required features disables protected named UI;
  no per-tab fallback, browser-held Bearer or automatic uncertainty reset. Copied/orphaned tokens
  remain valid until expiry/effective current-key rotation; browser deletion is not server revocation.
- Address the confirmed deployment finding with a dedicated VaultBridge hostname and trust of all
  its ports/proxy routes, one canonical session issuer and drained legacy-session handover. Secure,
  HttpOnly, SameSite=Strict, Path=/ and host-only cookies provide no TCP-port isolation. Preserve
  trusted HTTPS/proxy-prefix compatibility; legacy/local HTTP runtime contracts are unchanged.
- Require the [session and hostname regression matrix](docs/adr/0011-named-knowledge-spaces-dashboard.md#required-cross-tab-session-regression-and-browser-qualification)
  on Chromium, Firefox and WebKit, including a GET response held before headers until after another
  tab completes logout, cookie-jar/header assertions, concurrent login/401 and orphan POST/DELETE,
  unsupported-browser fallback and same-host/different-HTTPS-port cookie-delivery demonstrations.
  Explicit owner acceptance of the narrow journal exception, fail-closed recovery and whole-hostname
  deployment trust is required; passing source tests cannot certify live listeners or revoke tokens.
- Compare manual IDs, filtered discovery and hybrid selection. Specify exactly the proposed named-only
  GET `/api/v1/knowledge/spaces` and GET `/api/v1/knowledge/spaces/status` contracts, response fields,
  errors/cache and policy-first zero-probe rules. No labels/roots/denied IDs/counts or implicit all.
- Preserve 1–8 configured spaces/exactly one default, default-only omission, complete authorization
  before owner/index/filesystem work, unknown=denied errors, whole mixed-selection denial, qualified
  identities, local relationship boundaries and all legacy REST/MCP/CLI/index/deployment contracts.
- Include a diagram, component responsibilities, request cancellation/stale-response design and
  concrete threat scenarios with current/proposed protections and automated regression tests.
- Define independently reviewable B–E slices with user outcomes, exact modules/contracts, positive/
  negative acceptance, tests, dependencies, exclusions and definition of done. A separate session
  must be able to implement B without inventing authentication/discovery/authorization semantics.
- Validate local Markdown links/fragments, IDs, source schema names, current/proposed claims, privacy
  and documentation-only scope. Run task/finish workflow and create the fresh review packet; do not
  perform independent review in this session or mark this task complete from packet generation.

**Future implementation tasks, not implementation authority:**

| Slice | Outcome and contract owner | Dependency |
| --- | --- | --- |
| VB-156B | Named session foundation, policy-filtered choices, explicit selection and selected status; [exact contract](docs/adr/0011-named-knowledge-spaces-dashboard.md#vb-156b--named-session-foundation-and-authorized-space-selection) | Accepted ADR 0011/A and separately authorized B |
| VB-156C | Complete and merged in PR #166. Scoped browsing, qualified reader and federated Search. | Approved B |
| VB-156D | Deferred. Typed Knowledge Query and local relationship views. | Approved C |
| VB-156E | Integrated Playwright, accessibility, proxy/privacy and release-source hardening for the delivered Dashboard surfaces. | Delivered slices and their qualification boundaries. VB-156D is deferred. |

**VB-156E hardening.** The owner deferred the VB-157 LOW finding at integration on 2026-12-06.
The candidate clears the busy state when hidden Spaces status loading is skipped. The regression
returns from Quick Capture and checks that Spaces is idle. The capture route also revalidates the
grant after parsing and before dispatch. See the [qualification record](docs/VB156E_QUALIFICATION.md)
for evidence and open gates.

**Accepted VB-156B qualification amendment (2026-11-22):** after the latest fresh independent
review returned APPROVE, the project owner explicitly accepted
[ADR 0012 — ACCEPTED](docs/adr/0012-vb-156b-qualification-amendment.md) and decisions W/C/H:
exclude affected Windows Playwright WebKit builds until a corrected build passes unchanged Strict
tests; accept the unresolved historical Chromium bootstrap availability risk without a causal-fix
claim; accept demonstrated safe non-BFCache history restoration as the current evidence, with
unobserved authenticated BFCache admission/suspension remaining unqualified. The exact profile
matrix, security invariants and reopening/removal criteria are preserved. **At amendment acceptance,
VB-156B final implementation integration and acceptance remained separate and incomplete.** The earlier
implementation review APPROVE did not establish final-source qualification. ADR 0011 remains ACCEPTED
and technically unchanged; the amendment merge itself did not import the separately reviewed
implementation. The later B integration and final owner acceptance are recorded below. The earlier future-task descriptions record
the VB-156A baseline, not a new implementation-status assessment. Release/deployment gates remain separate.
All 150 artifacts in the [durable sanitized evidence record](docs/evidence/vb-156b/README.md) remain
unchanged, including capture-time PROPOSED/PENDING wording, original failures, review verdicts and
verified repair hashes. Exact source linkage for original/intermediate runs remains unverified;
historical passes cannot establish final-source qualification. The accepted amendment does not
repair or waive those provenance limitations. No release, deployment, actual Safari qualification
or VB-156C implementation is claimed or authorized by this acceptance record.

**Explicit non-goals:** application/test/dependency/CI/Docker/TrueNAS/release changes in A; B–E
implementation, general editing/writes, arbitrary files, cross-space promotion/graphs, accounts/RBAC/
OAuth/session database, frontend service/build dependency, label publication, named Hygiene UI or
maintenance. No commit, push, publish, deploy, reviewer launch or accepted-ADR rewrite.

**Definition of done:** architecture documentation and applicable checks, the fresh review packet,
the separate independent APPROVE review and owner acceptance establish VB-156A design completion.
Those review/owner gates are satisfied on 2026-11-20. B–E implementation, browser/security qualification,
release and deployment retain their separate authorization and acceptance gates.

### VB-156B — Named Knowledge Spaces Dashboard foundation — P1

**Status:** ✅ Completed and owner-accepted on 2026-11-22 for the precisely qualified
named session, policy-filtered discovery, explicit selection and selected-status foundation
under accepted ADRs 0011 and 0012. The latest fresh final independent review returned **APPROVE**
and closed the remaining HIGH evidence-durability finding; the project owner then explicitly
accepted this implementation and authorized PR preparation. The reviewed source remains unchanged
over accepted main at `8dd6f2a421f0`. The earlier TCP/DELETE fixture and legacy 320 px reflow
repairs, original failures, both accepted ADRs, all 150 historical artifacts and the final-source
evidence bundle are preserved. VB-156C/D/E remain unimplemented and outside this acceptance.

**Accepted final-source evidence (2026-11-22):** [qualification and owner-acceptance record](docs/VB156B_QUALIFICATION.md).
Windows Chromium/Firefox complete E2E: **501 passed**; native Linux Chromium/Firefox/WebKit:
**749 passed**, neither with failures/skips. Full backend/Python suites including evaluation:
Windows **4053 passed / 316 platform skips**; native Linux **4277 passed / 92 Windows-only skips**.
HTTP 401 subsets: 200/300 passed; native TCP/truncated mutation cases:
16/24; complete DELETE controls: 4/6; three deterministic socket regressions per platform.
Raw code/check-input fingerprint: `cf8961d2a813117393a08aa7159c602548e5fdfbe4538ea1ce0a649eb801a32e`.
The final canonical Windows Python/Chromium/Docker/MCP and packet result is retained in
[durable qualification bundle](docs/evidence/vb-156b-final/README.md), including original
execution output/source maps and its hash index. Final independent review APPROVE and explicit
owner acceptance cover this source; successful tooling alone did not establish acceptance. The
original four integration browser failures remain historical records, not silently replaced or
attributed to another source.

**Qualified scope and residual risks:** Windows Playwright 1.63.0 Chromium 153.0.8010.12 / r1243
and Firefox 155.0 / r1543; native WSL/Linux Playwright 1.64.0 Chromium 156.0.8078.4 / r1248,
Firefox 157.0 / r1555 and WebKit 27.2 / r2370, within ADR 0012's tested top-level browser
context/storage partition, root and `/proxy` HTTPS, native Web Locks/shared-localStorage and
TLS/proxy trust boundaries. W: Windows Playwright WebKit 26.6 / r2359 remains **EXCLUDED / NOT
QUALIFIED**, with all four original Strict failures retained; no Safari qualification. C: the
Chromium bootstrap availability risk remains unresolved, with no causal fix claimed. H: all four
alternative evidence classes are retained; authenticated BFCache admission and logout of an
actually suspended authenticated page remain **UNQUALIFIED**. Security/privacy requirements and
all ADR 0012 reopening/removal criteria remain unchanged. PR preparation does not authorize PR
creation, a new release, publication or deployment; exact-source CI and release/image/operator
acceptance remain separate future gates. No commit, push or PR has been made.

**Contract:** [ADR 0011 sections 5, 6, 8, 9, 13 and 14](docs/adr/0011-named-knowledge-spaces-dashboard.md),
preserved unchanged. Named-only discovery/status GETs, isolated shell/assets/session routes, exact
read-cookie allowlist, nonrenewing restoration, current/previous unlock semantics, complete-scope
authorization, explicit in-memory single/multiple Apply/Cancel selection and selected status.
No content views, Search/Query/Relationships/Hygiene controls, new dependencies, storage formats,
ranking, scheduler execution, MCP tools, CLI commands or packaging changes.

**Implementation:** pure allowlisted discovery in SpacePolicyResolver through SpaceOperations;
selected status snapshots scheduler booleans before scoped admission, then bound semantic metadata
and chunk existence. Disabled/not-permitted policy rows have zero operational probes. Status does
not count, walk, initialize, repair, refresh or write. WAL observations conservatively return
unavailable/false/true: a mode=ro precheck cannot guarantee sidecar noncreation, and immutable mode
is forbidden against live WAL. Compatible rollback-journal storage supports ready/indexing and
previous-searchable/debt/error mapping. Legacy routes/controllers and renewal are retained.

**Session security:** exact named browser guard and shared direct-peer limiter; only explicit POST
issues and DELETE deletes cookies. Exclusive native Web Lock plus the two fixed bounded nonsecret
records order mutations and quarantine abandonment. Logout intent fences older queued login and
rendering; stale GET/401 cannot mutate a newer cookie. No in-page uncertainty reset, automatic retry,
browser-readable key storage, selection persistence or copied-token revocation claim. Dedicated
hostname trust includes every port/route and one canonical issuer with drained legacy handover.

**Historical pre-integration verification snapshots (source linkage limits retained):** focused backend suite: 84 passed on native Windows. Actual
WSL/Linux backend/UI focus: 144 passed, including guarded storage, binding loss and cancellable
scheduler observation. Named Chromium/Firefox: 120 passed across root and prefixed HTTPS, including
journal/empty-state cases; four additional concurrent-logout cases passed after the newer-intent
completion fence. Full legacy plus named Chromium: 96 passed at its earlier snapshot. Ruff and
`git diff --check` passed. Canonical `agent_finish.py` runs with the original task; its local output
is retained in `.agent/vb156b-finish.log`. These snapshots do not replace final checks or any
unavailable security gate. No skipped test substitutes for an acceptance gate.

**Historical continuation qualification (2026-11-21; predates accepted ADR 0012):** [Detailed matrix and evidence](docs/VB156B_QUALIFICATION.md).
Windows WebKit 26.6 still fails Strict-cookie delivery for both production unlock and an independent
minimal issuer, at root and prefix (4 failed); receiving HTTP headers establish a browser-port
failure, not a wrong port-isolation expectation. No assertion or cookie attribute is relaxed.
Linux WebKit 27.2 dependencies are installed and native tests execute. Docker build and all three
MCP container checks now pass. Final named suites: Windows Chromium/Firefox 214 passed plus 8
subsequent origin-isolation cases; Linux Chromium/Firefox/WebKit 320 passed plus 12 origin-isolation
cases, then 332 passed in a complete rerun with the recording fixture. Focused backend tests:
84 passed per platform. Real native storage partitions/quota, missing notifications,
partial HTTP bodies/TCP failure, persistent browser reopen, trusted/untrusted TLS termination,
public Chromium BFCache admission and native non-BFCache authenticated history revalidation have focused tests.
The continuation fixes verified reverse-order login/logout queuing and two failure-state defects.
The full Windows Python snapshot has 4053 passed/316 skipped; all 316 exact platform/privilege
skips passed as ordinary WSL user, with none hiding a named Dashboard gate. Final canonical
results remain in `.agent/vb156b-finish.log`; separate browser logs retain the additional engine
qualification. One canonical Chromium case also failed before orphan DELETE setup: the page stayed
at Checking browser support and no spaces.js request was observed. Custom contexts now use the
project trace recorder. Thirty exact-node runs, 300 contexts, 200 fresh server startups and a full
148-case Chromium rerun passed, but no causal fix is established; the failure is not dismissed as
flakiness. See the retained first finish failure and qualification matrix. Windows WebKit remains
unqualified and overall acceptance INCOMPLETE. Synthetic
hostname/port evidence does not certify real listeners or copied-token revocation. No independent
review, deployment, release or TrueNAS validation is claimed.

### VB-156C — Scoped browsing, reader and federated Search — P1

**Complete.** Independent review approved the slice and [PR #166](https://github.com/mrtrollex/VaultBridge/pull/166)
merged it on 2026-12-06. The named Dashboard uses scoped list and read, plus the existing federated literal
and semantic search routes. The exact behavior and acceptance matrix are in
[ADR 0011 section 13](docs/adr/0011-named-knowledge-spaces-dashboard.md#vb-156c--scoped-browsing-reader-and-federated-search).
See the [Dashboard guide](https://github.com/mrtrollex/VaultBridge/blob/v1.6.0/docs/DASHBOARD.md#browse-search-and-read-notes) for the operator workflow.
The [qualification addendum](docs/VB156C_QUALIFICATION.md) records the accepted Windows Firefox
exception and its reassessment in VB-156E before release qualification.
Knowledge Query and Relationships are deferred under VB-156D. Integrated release hardening is VB-156E.

### VB-157 — Quick Capture MVP — P1

Merged in [PR #167](https://github.com/mrtrollex/VaultBridge/pull/167) on 2026-12-06.

Owner-approved on 2026-12-06 under the [ADR 0011 amendment](docs/adr/0011-named-knowledge-spaces-dashboard.md#17-vb-157-quick-capture-amendment).
Capture one note from the named Dashboard into an explicitly selected authorized space. Require a
title and content or an HTTP(S) source URL. Accept optional manually entered tags. Use the existing
scoped capture service, portable provenance, `Inbox/Captures`, atomic create-if-absent and index
enqueue. Keep draft fields after recoverable failure, retain the selected space after save and require
manual reconciliation when the outcome is uncertain. Qualification and independent review precede
completion. VB-156E remains a separate release-hardening task.

**Follow-up:** [VB-158 VaultBridge Web Clipper](#vb-158--vaultbridge-web-clipper--p1).

### VB-158 — VaultBridge Web Clipper — P1

**Status:** Owner-approved for implementation. Depends on VB-157 and its
[accepted ADR 0011 amendment](docs/adr/0011-named-knowledge-spaces-dashboard.md#17-vb-157-quick-capture-amendment).

**Goal:** Capture a page, a selected passage or a YouTube video into one explicitly chosen
Knowledge Space using the existing Dashboard confirmation flow. Ship a small unpacked Manifest V3
extension for desktop Chrome and Edge.

#### User flow and implementation

1. The toolbar captures the current HTTP(S) page's title and URL. A selection-only context menu
   also captures the browser-supplied selected text. Use the tab that triggered the action. Skip
   selections from editable controls and subframes to avoid misattribution or accidental capture
   of typed data. Reject unsupported and credential-bearing URLs with a clear message.
2. Show what will be copied in an extension page. The user explicitly copies one bounded,
   versioned plain-text clip with **Copy clip**. Provide selectable text for native copy if the
   Clipboard API is unavailable. The user opens their trusted Dashboard normally, unlocks with
   Quick Capture enabled if needed, and pastes into a dedicated import control in Quick Capture.
   The system clipboard replaces its previous contents and may retain or sync the clip under OS
   settings. Make this visible before copying. An optional shortcut stores only the operator-entered
   trusted HTTPS Dashboard URL and opens Quick Capture without transferring clip data.
3. Validate the pasted text before changing any fields. Accept one versioned clip with only title,
   source URL and optional body text. Populate the editable Quick Capture fields, require confirmation
   before replacing a draft, and clear the space selection and prior tags on import. The user edits
   the preview, adds optional comma-separated tags and optional transcript or notes, selects a space
   from existing discovery, then clicks **Save capture**. Import never dispatches a write or carries
   a destination. Disable import during a save and while its outcome is unresolved.
4. For recognized desktop YouTube watch URLs and short video links, match the parsed host and path
   against the supported forms, then keep the video ID and a valid
   explicit timestamp in the source URL. On a standard watch page, allow one top-frame read on the
   invoking gesture for channel text and playback time. Use only metadata attributable to the same
   video ID. Prefer an explicit URL timestamp and use a finite playback position only when the
   current main video can be distinguished from ads, previews, live streams and transitions.
   Drop uncertain fields and keep the URL capture usable. Keep channel attribution in editable
   Markdown body text. The user can correct the URL and paste a transcript or add notes by hand.
5. Reuse the existing submit handler, scoped capture service, v2 provenance, collision-safe
   creation in `Inbox/Captures` and index enqueue. The Dashboard reports confirmed save and
   index state, actionable validation and policy failures, or an unknown outcome requiring
   manual reconciliation. A rejected import leaves the existing draft intact.

#### Transfer and security

- Explicit clipboard transfer trades one paste for a small trust boundary. It works across Dashboard
  hostnames and proxy prefixes without direct extension API calls. URL/query/fragment transport
  would put private draft text into navigation state, contrary to ADR 0011. A direct extension POST
  would require a new cross-origin trust path. A Dashboard content script or message bridge also
  adds a privileged integration surface that this flow does not need.
- Use `activeTab` and `contextMenus`, with `scripting` limited to the single YouTube read and
  `storage` limited to a bounded, short-lived, extension-only `storage.session` handoff from the
  MV3 worker to its preview. Consume pending data once in its intended preview, keep edits in
  page memory, and discard abandoned or expired drafts. Use no website host permissions,
  persistent content scripts, clipboard permissions, background scraping, external messaging,
  remote code, credentials or synced/disk draft storage. Persist only the optional Dashboard URL
  as an extension setting.
  [Active tab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab)
  · [Context menus](https://developer.chrome.com/docs/extensions/reference/api/contextMenus)
  · [Extension session storage](https://developer.chrome.com/docs/extensions/reference/api/storage)
- Capture URLs are attribution only. Never fetch them. Render website fields as text or form
  values and treat the pasted clipboard payload as untrusted. Keep imported content literal in
  the generated Markdown body so source text cannot create embeds or active markup. Preserve
  existing server limits, including 256 UTF-8 bytes for title, 2,048 for source and 65,536 for
  body, and the final configured note limit. Reject oversize handoffs before staging or copying.
  Explain how to recapture a shorter selection or shorten an edited draft, without silently
  truncating text.
- No new authentication or authorization contract is required. Only the existing named HTTPS
  Dashboard can submit through the same-origin capture flow. Keep the existing feature flag,
  capture-purpose cookie and 24-hour grant, Web Locks/session lifecycle, exact Origin and UI
  marker, Fetch Metadata, CSRF, no-store, rate limits and single-space read/write/capture checks.
  The discovery list remains the existing readable-space list, with final write authorization
  at dispatch. Keep Dashboard drafts and capture identifiers out of URLs, history, browser
  storage and logs. Clear imported fields with the existing Dashboard lifecycle. If implementation
  requires changing these trust boundaries, stop for owner acceptance before proceeding.

#### Acceptance criteria

- Load the unpacked extension in Chrome and Edge. Verify toolbar URL/title, context-menu
  selection, restricted-page handling, Unicode and multiline copy/paste, clipboard failure
  fallback, editable preview, optional tags/notes, cancel, and explicit space choice even when
  only one space is listed. Inspect the manifest and verify the extension performs no network
  reads or writes for clip transfer. Test the HTTPS Dashboard at its root and under a proxy prefix.
- Confirm YouTube timestamp and channel where attributable. Exercise missing metadata,
  playback transitions, ads, invalid timestamps and unsupported YouTube surfaces. Verify a
  usable URL-only capture and manual transcript paste without automatic transcript requests.
- Cover malformed, unsupported-version, oversized and malicious pasted input, including HTML,
  Markdown embeds and unexpected fields. Verify inert rendering, no draft replacement on invalid
  input, no write before Save and no payload in navigation or persistent state.
- Reuse and extend Quick Capture regressions for disabled/read-only/expired or invalid grants,
  cross-origin rejection, unauthorized or unwritable spaces, logout/stale state, and unknown
  outcomes. Verify a confirmed save produces exactly one portable capture in the chosen space,
  leaves an existing capture untouched on collision, and reports index queued or unavailable. Verify
  ambiguous responses block resubmission and import until manual reconciliation.

**Out of scope:** Video or audio downloads, automatic transcript scraping, AI summaries or
external AI, automatic article extraction, new databases or services, automatic saves,
Chrome Web Store publication, Firefox and mobile.

### Future enhancement — Automatic YouTube transcript import

Consider only after a separate feasibility review demonstrates a supported, permitted access
method for the intended videos, clear language/track and availability behavior, user-initiated
preview, and failure back to manual paste. Google's
[caption download API](https://developers.google.com/youtube/data/reference/rest/v3/captions/download)
requires permission to edit the video's captions. That API therefore covers creator-authorized
access. Evaluate permission and credential costs, quotas, privacy, representative missing/private
and auto-generated caption cases, and who will maintain compatibility before scheduling work.

### VB-159 — MCP Quick Capture — P1

**Status:** Owner-approved on 2026-12-08. The
[ADR 0004 amendment](docs/adr/0004-mcp-integration.md#vb-159-named-mcp-quick-capture-amendment)
adds `capture_note` alongside `create_note` and `append_note` in **named composition only**, using
the existing `MCP_WRITE_ENABLED=true` opt-in. This intentionally expands what that setting exposes
for existing named deployments. The default read-only surface and the legacy write-enabled
inventory retain their current contracts.

**Goal:** Save one user-selected excerpt or note from an AI conversation to one explicitly chosen
Knowledge Space as portable Markdown. The MCP client should obtain the user's confirmation of the
destination and content before calling. Server authorization remains independent of client behavior.

#### Contract

- Register one tool, `capture_note`, for named stdio and named Streamable HTTP when MCP writes
  are enabled. HTTP continues to require `MCP_HTTP_ENABLED` and the existing `/mcp` Bearer,
  Host/Origin and peer rate-limit checks. Stdio uses the existing local process trust and operation
  limiter. The Dashboard capture grant and CLI profiles keep their current contracts.
- Accept a strict object with required `space`, `capture_id`, `title` and `content` strings and
  optional `source` (HTTP(S) URL) and `tags` (string array). `space` is one configured ID, including
  explicit `default` where authorized. The client generates a lowercase UUIDv4 `capture_id` per
  intended save, as Dashboard Quick Capture does, so it can identify the candidate path even if
  the response is lost. The server supplies UTC capture time and `inbox` state. Reject unknown
  fields, explicit nulls, invalid UTF-8, duplicate members, non-finite values and invalid selection.
  Classify `capture_note` in the existing strict MCP ingress before SDK parsing, including requests
  with missing `space`, and require the exact validated shape before policy dispatch.
- Require nonblank title and Markdown content. Apply existing capture limits (256 UTF-8 bytes
  for title, 65,536 for content, 2,048 for source, at most 16 tags of at most 1,024 bytes each),
  frontmatter limits and the configured final note limit. Reuse the Dashboard URL validation rules
  for attribution, including rejection of credential-bearing URLs. Preserve the submitted Markdown
  and tag order. URLs are stored as metadata and never fetched. Reuse capture validators where
  possible and retain strict type and size handling without coercion or truncation.
- Use `SpaceOperations.scoped_capture(WriteScope(...))` on the existing runtime. The resolver
  checks read, write and `capture` capability before admission or owner work. The existing Capture
  and Vault services own v2 provenance, canonical `Inbox/Captures/<capture_id>.md`, atomic
  create-if-absent and collision handling. The existing scheduler receives only a new committed
  capture's qualified path. Reuse the explicit MCP write cancellation and drain path. Named HTTP
  borrows its parent runtime and named stdio uses its existing runtime and writer constraints.
- Return a structured confirmed result of `{space_id, result: {capture_id, path, status, index_state}}`.
  `path` is canonical, vault-relative and uses `/`. Preserve `created` versus exact-byte
  `already_applied` and `index_pending` versus `index_unavailable`. Queue rejection, failure or
  disabled indexing leaves the capture confirmed. Keep the existing scoped MCP safe error format
  and indistinguishable unknown/denied scope errors. Preserve `conflict`, `unsafe_destination`,
  `write_unavailable` and `commit_unknown` as distinct outcomes. A received `commit_unknown` is an
  MCP tool error with structured `{space_id, capture_id, path}` evidence for the candidate artifact.
  On an uncertain or missing response, the client reconciles that identity before any further
  attempt. The UUID is a reconciliation identifier, with no promise of request-level
  idempotency because the server supplies the timestamp. Never retry a write or generate a
  replacement UUID on the client's behalf.

#### Acceptance criteria

- Assert exact tool inventories with writes off and on for legacy and named composition, through
  real stdio and both supported Streamable HTTP protocol paths. Direct calls when the tool is
  unavailable must perform zero policy, owner and queue work. Preserve existing tool schemas,
  Resources, authentication, rate limiting, HTTP opt-in and read-only startup behavior.
- Reject missing, malformed or ambiguous inputs at the MCP boundary. Cover scope and payload
  duplicates before SDK parsing, invalid UTF-8, surplus arguments, blank fields, size limits and
  invalid source URLs. Verify denied, unknown, read-only and capture-disabled spaces do no owner
  or scheduler work and expose no registry membership or private data. Reuse the existing
  MCP write-adapter and Dashboard Capture regressions.
- Verify a real capture in an explicitly selected nondefault space and in explicit `default`.
  Check one contained Markdown artifact with v2 provenance, the supplied content and metadata,
  and matching canonical response identity. Cover mismatched and exact-byte collisions without
  replacement, unsafe destinations, final note size, and one qualified enqueue per new commit.
  Check disabled indexing, queue refusal and queue failure preserve confirmed saves.
- Prove cancellation before mutation prevents the write and disconnect or cancellation during
  a commit drains through the existing admission path. A confirmed commit or `commit_unknown`
  survives late cancellation in the operation, and no response is required after disconnect.
  Inject an uncertain commit and assert a distinct safe error while connected, no fallback write
  or silent retry, and no enqueue based on an unconfirmed commit. Check errors and logs exclude
  capture content, source, tags, credentials and host paths.
- After approval, use the normal task and finish workflow, update the owning MCP docs for the
  approved inventory, and require fresh review. Exercise the focused transport and real capture
  cases on native Windows and Linux/WSL under the repository validation contract.

**Out of scope:** Legacy MCP capture, new authentication or settings, new REST routes, new
services or dependencies, automatic capture, promotion, deduplication, AI processing, write retries,
new discovery tools, and unrelated release evidence or documentation corrections.

### VB-160 — Batch Note Reading

**Status:** Preflight complete on 2026-12-09. The owner approved implementation and the default
read-only inventory expansion in both compositions. Independent review is pending.

**Goal:** Retrieve a short set of known Markdown notes from one Knowledge Space in a single
MCP tool call. Use the existing single-note read path for each item.

#### Preflight decision

The current omitted `read_note` adapter uses the default-only compatibility read. Explicit
`space` uses `SpaceOperations.read_note` with a qualified path. Both delegate containment,
Markdown validation and the configured single-note limit to `VaultService.read_note`.
`SpaceOperations.read_note` already authorizes the space and `READ_NOTE` before admission
and owner access. A serial loop over that method can serve the batch in both compositions
without a new domain operation, permission, storage format or concurrency mechanism.
[MCP integration ADR](docs/adr/0004-mcp-integration.md#tool-surface),
[Knowledge Spaces ADR](docs/adr/0009-knowledge-spaces-and-scope-policies.md),
[runtime cleanup ADR](docs/adr/0010-safety-first-e6-cleanup-outcomes.md).

Clients can already issue independent `read_note` calls, and some hosts can request several
tools in one model turn. For example, the Responses API supports multiple MCP calls in one
API request, with a remote request for each tool invocation. MCP removed JSON-RPC batching in
revision 2025-06-18. A dedicated batch gives clients one invocation, one ordered result and
one aggregate size bound even when the host schedules calls sequentially. Independent calls
remain useful for notes in different spaces, over-budget batches and isolated retries.
Parallel client calls may already reduce elapsed time, so lower latency is an open measurement.
[Responses API MCP calls](https://developers.openai.com/api/docs/guides/tools-connectors-mcp#step-2-calling-tools),
[MCP 2025-06-18 changelog](https://modelcontextprotocol.io/specification/2025-06-18/changelog).

#### Accepted contract

- Add one tool, `read_notes`, with the existing read-only annotations in legacy and named
  stdio and Streamable HTTP, with writes off or on. This intentionally grows the default
  read-only inventory from nine to ten. Preserve the existing HTTP opt-in, transport auth,
  rate-limit boundaries, tool schemas, Resources and write gates. Existing request limiting
  charges one batch invocation per applicable limiter. That permits up to eight note-read
  attempts per admitted call, a deliberate tradeoff for a small fixed bound.
- Accept only `{"paths":["Notes/Plan.md","Notes/Decisions.md"],"space":"research"}` and the
  same shape with `space` omitted. Omission selects only `default` in both compositions.
  An explicit `space` uses the existing singular ID grammar and authorization, including
  explicit `default`. Reject null, plural, wildcard, nested and conflicting selections
  with `invalid_scope`. Reject other unknown arguments with `invalid_request`. Classify
  `read_notes` by tool name at the existing strict raw MCP ingress even without `space`.
  Reject duplicate JSON members, invalid Unicode and non-finite numbers before SDK
  coercion or dispatch, using the existing sanitized ingress rejection.
- Require a JSON array of 1–8 strings. Each must be 1–1,024 UTF-8 bytes and use canonical
  vault-relative Markdown spelling with literal `/` separators and a case-insensitive
  `.md` suffix. Reject absolute or drive paths, backslashes, colons, control characters,
  surrounding whitespace, empty segments and `.` or `..` segments. Paths are literal
  filenames with no URI decoding, glob expansion, or title/alias lookup. Reject exact
  duplicate inputs with `invalid_request`. Use the same error for array and path
  syntax failures. Validate the entire array before policy,
  admission or filesystem work. The eight-entry ceiling keeps each invocation small, and
  the path byte bound matches qualified single-note input.
- Use `SpaceOperations.read_note` with the same selected space for each item, in request
  order, through the existing MCP read execution and cancellation boundary. Let each
  single read authorize and enter its existing admission and resource owner. Check
  cancellation before each read and before publishing the response, and let an in-flight
  read drain on disconnect or shutdown through the existing owner. The first authorization
  failure aborts before any owner lookup, root probe or file read. Unknown and denied
  spaces both return `scope_not_allowed`. Missing `READ_NOTE` returns
  `capability_unavailable`. No default retry, other-space lookup, indexing or folder discovery.
- Return structured `{space_id, result: {notes: [...]}}` plus the existing JSON text
  compatibility representation. Return one row per input position in request order.
  Success is `{status: "ok", path, content}` with the service-verified canonical path
  (forward slashes) and the existing read service's Markdown content. Compare the
  verified identity to the requested spelling exactly before returning content. If
  they differ, return `{status: "note_unavailable"}` for that position. This also handles
  contained symlink aliases or alternate case spellings without collapsing valid
  case-distinct files on case-sensitive filesystems. Independent reads do not promise
  a point-in-time snapshot.
- Use `{status: "note_unavailable"}` for expected note-level missing or invalid/unsafe
  paths after authorization. Use `{status: "size_limit"}` when the current per-note
  `MAX_NOTE_BYTES` check reports an oversized note. These rows carry no path, content
  or message, and the tool returns a normal structured result even if all rows fail
  this way. When the single-read boundary reports operational unavailability, including
  I/O or decoding failures it cannot distinguish safely from a failed space binding,
  abort the batch with `space_unavailable`. Cancellation, rate limiting and unexpected
  errors also abort using the existing safe tool error mapping. Whole-call errors
  contain no rows, selected IDs, requested paths, roots, credentials, content or raw
  exception text. Logs use existing sanitized operation fields.
- Cap the aggregate serialized MCP tool result at **512 KiB (524,288 bytes), inclusive**.
  Count the compact ASCII-escaped JSON encoding of the success result object with
  `structuredContent` and its matching JSON text block in `content`. Serialize the
  embedded JSON with the same compact ASCII-escaped rules. This budget includes both
  copies, JSON escaping, paths, status rows and the result envelope. It excludes
  JSON-RPC routing, transport framing and HTTP headers. Enforce it while accumulating
  rows and ensure the actual tool result serialized by each transport also fits before
  publishing. On overflow, stop reading and return a whole-call
  `size_limit` tool error with no note data. The client can split the batch or fall
  back to `read_note` for an individually readable note that cannot fit. This cap
  bounds the response independently of the configured per-note limit. Keep both
  batch constants fixed in the initial release.

#### Implementation acceptance

- Assert the exact inventory addition across legacy/named and writes off/on through real
  stdio and the supported Streamable HTTP protocol paths. Cover discovery schema,
  read-only annotations, structured/text agreement and the existing single-note and
  Resource contracts. Update the owning MCP inventory documentation and smoke assertions
  with the runtime change.
- Cover default and explicit selection, same-path notes in two spaces, and a denied
  default with another permitted space available. Assert zero policy, admission and
  owner work for malformed input, including a bad last path, duplicate keys before
  coercion, duplicate paths and count/UTF-8 boundaries. Assert zero admission and owner
  work for unknown, denied or capability-disabled selections.
- Verify canonical nested paths and Markdown parity, ordered mixed and all-row failures,
  per-note size limits, foreign paths and symlink containment, and exact spelling on
  Windows and native Linux/WSL. Exercise strings with multibyte characters and JSON
  escapes, the exact aggregate limit and one byte over. Assert no data or later reads
  on overflow or batch-wide failure, and no new reads after cancellation. Reuse existing
  transport and runtime regressions for authorization, disconnect, admission and cleanup.
- Run the repository task and finish workflow and obtain fresh review for implementation.
  Keep the benchmark results with implementation evidence before making performance claims.

#### Reproducible benchmark for implementation

Use the existing MCP SDK client and test fixtures with a disposable vault of eight
deterministically generated 4 KiB UTF-8 Markdown files and a second set of eight 16 KiB
files named `fixture-01.md` through `fixture-08.md` in separate size directories. Fill
each with a distinct numbered Markdown heading followed by repeated ASCII body text
trimmed to the exact byte size. Use a legacy default-only disposable server with an
initialized real stdio client and loopback Streamable HTTP on the same machine. For
each transport and file size, compare the same ordered set of the first 1, 4 and 8
paths via sequential `read_note` calls versus one `read_notes` call. For HTTP also run
independent calls issued concurrently by the client with at most eight in flight.
Use the same server build, scope, synthetic data and rate-limit configuration for each
pair, with a benchmark-only allowance high enough to avoid throttling. Verify all
returned path/content pairs match. Exclude startup and discovery, use 10 warm-up and
50 measured sets per mode with rotating mode order, and time from request dispatch
to the final decoded result using a monotonic clock. Record transport/protocol, profile,
platform, revision, invocation count, bytes received, p50 and p95 per complete set.
A single-item control shows the overhead of the batch wrapper. This preflight contains
no batch measurements.

**Out of scope:** Changes to `read_note`, cross-space batches, new REST/CLI/Dashboard
surfaces, Resources, settings, dependencies, storage or infrastructure, automatic
retrieval, summarization, context generation, folder traversal, parallel server reads
and Knowledge Context Export.

## Foundation

### VB-001 — Establish public project metadata — P0 ✅

**Status:** Completed.

**Goal:** normalize README/project naming around VaultBridge without changing runtime behaviour.

### VB-002 — Add typed configuration — P0 ✅

**Status:** Completed.

**Goal:** replace scattered environment reads with a tested typed settings object.

### VB-003 — Split FastAPI routers from domain logic — P0 ✅

**Status:** Completed.

**Depends on:** VB-002

### VB-004 — Extract VaultService — P0 ✅

**Status:** Completed.

### VB-005 — Extract semantic repository/service — P0 ✅

**Status:** Completed.

Semantic orchestration/ranking is separated from SQLite persistence. Existing index compatibility is preserved.

---

## Indexing

### VB-010 — Add index state model — P0 ✅

**Status:** Completed.

States:

- `uninitialized`
- `indexing`
- `ready`
- `error`

**Implemented behavior**

- SQLite `meta.index_state` is the persisted source of truth.
- `SemanticSearchService` owns transitions.
- `SemanticRepository` persists state only.
- compatible legacy index with chunks → `ready`
- no indexed chunks → `uninitialized`
- synchronization start → `indexing`
- synchronization success → `ready`
- synchronization failure → `error`
- interrupted persisted `indexing` after restart → `error`
- signature mismatch invalidation → `uninitialized`

### VB-011 — Batch index commits — P0 ✅

**Status:** Completed.

**Goal:** make large initial/full synchronization durable in bounded batches instead of one large transaction.

**Depends on:** VB-010

**Acceptance criteria**

- configurable batch size,
- no single transaction covers the entire initial vault,
- completed batches survive interruption,
- interruption loses at most the active batch,
- incremental indexing semantics remain unchanged,
- ranking, embedding generation, chunking and result ordering remain unchanged,
- no background worker is introduced in this task,
- tests cover successful batches and interruption/retry behavior.

**Implemented behavior**

- `SEMANTIC_INDEX_BATCH_SIZE` configures the maximum number of notes mutated per transaction (default `25`).
- changed/new notes and stale-note removals commit in bounded batches.
- completed batches remain durable after a later batch fails; the active batch rolls back.
- retry reuses completed batches through the existing incremental synchronization logic.
- synchronization remains synchronous and preserves existing lifecycle, ranking, embedding, chunking, and API behavior.

**Out of scope**

- background startup tasks,
- async indexing,
- filesystem watcher,
- rich health progress,
- ranking/chunking changes.

### VB-012 — Background startup indexing — P0 ✅

**Status:** Completed on 2026-08-23.

**Depends on:** VB-010, VB-011

**Goal:** move synchronization out of normal semantic-search request latency.

**Acceptance criteria**

- API can start without blocking on a complete vault synchronization,
- indexing lifecycle is application-managed,
- no Redis/Celery/task queue,
- shutdown behavior is deterministic,
- previous valid index may remain searchable during refresh where safe.

**Implemented behavior**

- FastAPI lifespan starts one in-process background synchronization job without waiting for it to finish,
- concurrent job submission is rejected while synchronization is already running,
- initial semantic searches return no results until the first index reaches `ready`,
- an initial synchronization failure with no valid index makes semantic search return HTTP `503`,
- a previously ready committed index remains searchable while a refresh is `indexing`,
- a previously ready committed index also remains searchable after a failed compatible refresh,
- synchronization failures persist `error`; a later application startup or explicit manager retry can run synchronization again,
- embedder calls are serialized without locking the surrounding search/synchronization pipelines,
- shutdown requests cooperative cancellation, finishes the active batch normally, and skips remaining batches,
- shutdown can still wait for an active uninterruptible model or filesystem call to return.

### VB-013 — Enqueue reindex after note writes — P0 ✅

**Status:** Completed on 2026-08-23.

**Depends on:** VB-012

**Goal:** successful note writes enqueue only affected notes for semantic refresh.

**Implemented behavior**

- successful `createNote` and `appendNote` mutations enqueue their vault-relative note path,
- unchanged creates, already-applied appends, and failed writes do not enqueue work,
- enqueue/submission failure after a committed write does not fail or repeat the HTTP mutation,
- one process-local, uncapped path set coalesces duplicate pending notes to one entry per path,
- the VB-012 worker serializes full and targeted synchronization; no request embeds inline,
- writes arriving during active targeted work or a full synchronization remain queued for a targeted follow-up,
- a failed/cancelled full synchronization retains recovery debt, so later queued writes trigger a full retry before targeted work can restore `ready`,
- targeted refresh uses VB-011 note-count batches and preserves the previous committed note index if its active transaction fails,
- unavailable, unreadable, non-UTF-8, oversized, excluded, and escaping targeted paths fail and remain retryable rather than being silently skipped,
- failed targeted paths remain pending for a later write-triggered retry or full synchronization,
- shutdown discards the in-memory queue after requesting cancellation; the next startup full synchronization recovers from Markdown source files.

VB-014 later extends safely contained missing targets into targeted derived-row removal for external
delete/rename handling; the other strict failure behavior remains unchanged.

### VB-014 — Optional filesystem watcher — P1 ✅

**Status:** Completed on 2026-08-26.

**Depends on:** VB-012, VB-013

**Implemented behavior**

- disabled by default through typed settings; disabled applications start no observer/dispatcher,
- `watchdog` supplies recursive native cross-platform events without polling full-vault scans,
- safe Markdown create/modify/delete/move paths pass through existing vault containment semantics,
- one monotonic dispatcher coalesces path bursts before one atomic call to the existing thread-safe
  indexer queue,
- targeted missing paths remove only their derived semantic rows; rename queues old and new paths,
- watcher shutdown precedes dispatcher flush and semantic-indexer shutdown,
- startup full synchronization remains the downtime reconciliation authority.

### VB-015 — Rich health/readiness output — P0 ✅

**Status:** Completed on 2026-08-23.

**Depends on:** VB-010; progress fields also depend on VB-011/VB-012 as applicable.

Expose:

- index state,
- ready-for-search condition,
- note/chunk counts,
- progress counters,
- last successful update.

Preserve existing compatibility unless an explicit API-shape decision is made.

**Implemented behavior**

- `/health` preserves `ok`, `vault_exists`, `semantic_index_ready`, and operation ID `healthCheck`,
- lifecycle state and semantic-search availability are reported separately,
- process-local indexer activity and full-sync-required/recovery-debt state are exposed,
- indexed-note/chunk counts use one coherent read-only SQLite snapshot,
- vault-note count uses the same containment, exclusion and size policy as full synchronization
  without reading note contents,
- `last_successful_sync` is persisted in existing metadata only after a successful full synchronization,
- health does not initialize the model, synchronize, search, embed, or mutate lifecycle state.

The counts provide inferred completeness and operator context. VB-015 does not add explicit
per-sync counters such as current note, percentage complete, current batch or ETA.

---

## Retrieval quality

### VB-020 — Markdown heading-aware chunker — P0 ✅

**Status:** Completed on 2026-08-23.

**Acceptance criteria**

- chunk metadata includes heading hierarchy,
- fenced code is not arbitrarily split when avoidable,
- tests cover headings, lists, code fences and long sections.

**Implemented behavior**

- ATX headings outside fenced code divide notes into semantic sections,
- chunk metadata retains the complete available heading hierarchy,
- sections remain bounded by the configured character policy and oversized sections split
  deterministically at source-preserving line/word/character boundaries,
- adjacent undersized sections coalesce into bounded chunks with truthful first-to-last hierarchy
  metadata rather than producing one tiny embedding per heading,
- hierarchy metadata is bounded leaf-first so the current heading cannot be hidden by long ancestors,
- overlap reuses exact source slices and is limited to split oversized prose rather than crossing
  section, list or code boundaries,
- fenced code remains intact whenever the complete fence fits in one configured chunk,
- notes without headings, nested/heading-only sections, Unicode text, lists and empty notes have
  deterministic fallback behavior,
- the `v2-heading-aware` index signature invalidates old chunk data and triggers an automatic rebuild
  from Markdown without changing the SQLite schema.

### VB-021 — Embed title + heading hierarchy + chunk — P0 ✅

**Status:** Completed on 2026-08-23.

**Depends on:** VB-020

**Implemented behavior**

- headingless embedding input remains `title + chunk content`,
- headed embedding input adds the canonical VB-020 heading metadata between title and content,
- a matching plain or ATX heading already at the start of a chunk is not prepended again,
- embedding input is built separately from the source-preserving chunk persisted in SQLite,
- full synchronization and targeted refresh use the same deterministic embedding-input builder,
- query embedding and hybrid ranking behavior remain unchanged,
- the `v3-heading-context` signature invalidates VB-020 embeddings and triggers an automatic full
  rebuild from Markdown without a SQLite schema migration,
- targeted refresh against an older signature falls back to that safe full rebuild rather than
  mixing embedding generations.

### VB-022 — Retrieval evaluation fixture — P0 ✅

**Status:** Completed on 2026-08-23.

**Implemented behavior**

- nine sanitized Markdown notes exercise ambiguous backup, replication, storage, deployment,
  authentication, Oracle/APEX REST and unrelated-media/garden vocabulary,
- thirteen structured English, Slovak and cross-language cases define expected path, optional
  heading, accepted top-k rank and selected top-1 confusion exclusions,
- a deterministic concept-vector embedder replaces only FastEmbed while production chunking,
  embedding input, SQLite indexing, scoring, filtering, aggregation and ordering remain active,
- the runner reports per-case ranks with useful failure diagnostics and calculates Hit@1, Hit@3
  and mean reciprocal rank for all, English, Slovak, cross-language and heading-context groups,
- a checked `baseline.json`, documentation-table verification, material-tie guard and reversed-order
  run keep ranks and metrics reproducible,
- controlled test variants prove that structural cases depend on VB-021 hierarchy context and that
  the English-to-Slovak case depends on multilingual concept equivalence,
- the measured baseline is Hit@1 `13/13` (100%), Hit@3 `13/13` (100%) and MRR `13/13` (100%).

### VB-023 — Retrieval benchmark command — P1 ✅

**Status:** Completed on 2026-09-07.

The repository command `python -m tests.eval.benchmark` runs the sanitized VB-022 corpus through a
disposable production-model `SemanticSearchService` and reports stable Markdown or JSON. It records
per-query latency, expected-result rank, vault-relative paths, headings, and semantic/lexical/final
scores plus Hit@1, Hit@5, MRR, and latency aggregates. Synchronization/model loading is timed
separately, normal tests inject the deterministic embedder and fake timing, and `baseline.json`
remains the unchanged VB-022 regression authority.

### VB-024 — Tune hybrid ranking from evaluation data — P1 ✅

**Status:** Completed on 2026-08-24.

**Depends on:** VB-022

No arbitrary weight changes without before/after evaluation results.

**Implemented behavior**

- the VB-022 baseline remains 13/13 Hit@1, 13/13 Hit@3 and 100% MRR before and after,
- the existing semantic-to-lexical ratio remains `1.0:0.70`; no boost or threshold changed,
- hybrid scores are normalized by the `1.70` total weight instead of clamped, preserving existing
  non-saturated ordering while preventing distinct high-scoring candidates from collapsing to `1.0`,
- equal note scores sort by semantic score, lexical score and canonical path, in that order,
- equal chunks within one note use the same relevance signals and then lower source chunk index,
- reversed repository/chunk iteration produces identical paths and selected chunks,
- controlled ablations prove semantic, lexical, heading-context and multilingual sensitivity,
- no API, schema, embedding, chunking, index-signature or dependency change was introduced.

### VB-025 — Fingerprint semantic embedding compatibility — P0 ✅

**Status:** Completed on 2026-09-19.

**Implemented behavior**

- the versioned semantic signature retains the `v3-heading-context` content contract, model and
  effective chunk settings and adds an embedding implementation fingerprint;
- the fingerprint combines an application-owned FastEmbed attention-mask mean-pooling,
  VaultBridge-float32/L2 contract with hashes of the exact resolved ONNX and tokenizer/config files;
- FastEmbed is pinned to `0.8.0`, while runtime memory/batch/provider and ranking settings remain
  outside compatibility;
- legacy v3 or missing signatures with existing derived rows trigger one safe full rebuild and are
  never exposed as compatible runtime search data;
- artifact-resolution failure leaves recoverable rows/signature intact, reports semantic error state
  and remains retryable.

---

## Knowledge operations

### VB-030 — Duplicate candidate service — P1 ✅

**Status:** Completed on 2026-08-26.

Added one advisory, read-only operation under shared legacy and `/api/v1` routes:

- live filename titles use NFKC normalization, trim, Unicode casefolding, and collapsed whitespace;
  fuzzy and substring-only matches are not exact-title evidence;
- one existing semantic search call supplies conceptual candidates without changing ranking, model,
  chunking, index signature, or persistence;
- every semantic path is verified against the live contained Markdown vault through the VB-031
  boundary before response serialization;
- exact-title candidates lead, semantic-only candidates retain semantic order, canonical paths are
  deduplicated, semantic evidence enriches overlapping exact matches, and bounded overfetch precedes
  the caller-visible limit;
- semantic unavailability falls back to exact-title evidence when present and otherwise retains the
  semantic-search `503`; unexpected programming failures are not converted into that expected error;
- results are candidates, not duplicate verdicts. No note or semantic-index write, merge, append,
  rename, delete, backlink insertion, or reindex is performed.

### VB-031 — Verified related-note suggestions — P1 ✅

**Status:** Completed on 2026-08-26.

Hardened the existing related-note contract without adding backlink writes or another endpoint:

- every semantic candidate crosses the existing `VaultService` containment boundary before response
  serialization and must resolve to a live regular Markdown file inside the vault;
- safe internal symlinks return their canonical vault-relative target, while missing, directory,
  non-Markdown, traversal, absolute, broken, external-symlink, and expected filesystem-error
  candidates are filtered;
- related search requests use a bounded three-times candidate window capped at `50`, then preserve
  surviving rank order and the caller-visible limit so small stale prefixes can be backfilled;
- verified paths determine the returned title; score, semantic score, lexical score, snippet, and
  heading remain the existing semantic-result values;
- legacy and `/api/v1` routes remain one shared endpoint with unchanged schemas, operation IDs,
  authentication, ranking, model, chunking, index signature, and semantic persistence;
- verification is read-only. Externally edited live note content can still leave scores, snippets,
  and headings stale until normal synchronization updates the derived index.

### VB-032 — Section-level update design/ADR — P1

**Status:** Design complete. [ADR 0004 Safe Note Editing amendment](docs/adr/0004-mcp-integration.md#vb-032-safe-note-editing-amendment).

Acceptance criteria:

- Define one MCP write for an explicitly selected heading's immediate body in an existing note.
- Identify the section by a unique exact ATX label and level. Define the byte span, newline and
  frontmatter preservation, conflict behavior and unsupported Markdown that causes refusal.
- Document how a bounded existing note read supplies both the section context and the exact-byte
  revision hash without a dedicated section-reader tool.
- Identify the authorization, coordination, staging and enqueue owners to reuse, the additional
  atomic replacement step, and the limit of optimistic checks against uncoordinated external writers.

### VB-033 — Safe Note Editing in MCP — P1

**Depends on:** VB-032

**Status:** Implemented in this change. Independent review is pending.

Acceptance criteria:

- Legacy and named `read_note` with `include_content_sha256: true` return the existing Markdown
  and SHA-256 from the same authorized snapshot. Check LF and CRLF bytes that yield the same
  returned text and different hashes. Omitted and false retain existing payloads. Batch, search
  and Resource responses retain their contracts.
- Both MCP transports advertise and dispatch `update_note_section` only with
  `MCP_WRITE_ENABLED=true`. Cover legacy default, named default and an explicit named space
  containing the same relative path as another space. Deny malformed scope, inaccessible spaces
  and missing read, write or capability grants before vault access. Preserve existing tool contracts.
- Require the expected whole-note hash. Exercise concurrent VaultBridge writes against the same
  preimage and external edits detected by the last recheck, including changes outside the selected
  body. A stale call returns `note_conflict` with no replacement or direct enqueue.
- Verify the exact post-edit bytes with fixtures for frontmatter/BOM, non-ASCII text, LF, CRLF,
  mixed endings outside the span, EOF with and without a terminator, a child heading, and heading
  lookalikes in fences. Verify insertion into an empty body and a byte-identical no-op.
- Refuse duplicate or missing headings, unsupported syntax or structural changes, oversized or
  invalid input, alias or escaped paths, symlinks/reparse points, and missing targets. Prove that
  pre-commit rejections and failures leave the original intact and enqueue nothing.
- On native Windows and Linux, verify atomic replacement through the normal owner, including a
  changed target or staging entry before dispatch, cancellation before dispatch and an uncertain
  post-dispatch outcome. Refuse replacement when the required path/atomicity guarantees are
  unavailable. Return `commit_unknown` on an uncertain outcome and do not retry.
- Return the canonical path, status and resulting hash. Request one targeted enqueue for the
  selected path and space after a confirmed changed commit when indexing is enabled. Exercise
  enqueue failure and verify the Markdown success still reaches the client.
- Ship no REST, Action, CLI or Dashboard editing surface, generic patch format, new dependency,
  storage or revision history.

### VB-034 — Opt-in verified backlink insertion — P2

**Status:** Planned / optional. Do not implement before the read-only relationship work.

**Depends on:** VB-102

**Goal:** add an explicitly requested backlink to an existing verified Markdown note only after the
relationship resolver is established.

This is the first task in the relationship track allowed to mutate Markdown. It must remain opt-in,
must never invent or create a target note, and must define conflict detection, idempotency, write
safety, and reindex behavior before implementation. Automatic backlink insertion remains out of
scope.

---

## Operations and security

### VB-040 — Structured JSON logging — P0 ✅

Completed:

- VaultBridge application records use standard-library logging with one UTF-8 JSON object per line;
- the stable core fields are `timestamp`, `level`, `logger`, `event`, and `message`;
- startup/shutdown, full synchronization, targeted refresh, and committed note writes expose stable events with safe operation context;
- exception records retain type and basename-only stack frames without exception text, vault content, query text, credentials, or absolute host paths;
- configuration is idempotent, emits to stderr for container collection, and deliberately leaves Uvicorn/FastAPI logging unchanged;
- logging failures cannot change note-write, indexing, lifecycle, or API behavior.

### VB-041 — Request IDs and latency logging — P0 ✅

**Depends on:** VB-040

Completed:

- every HTTP request receives one internally generated 32-character UUID hex request ID;
- the same ID is returned in `X-Request-ID` and added automatically to VaultBridge application logs
  emitted in the request context;
- `request_started`, `request_completed`, and `request_failed` expose safe method, route-template,
  observed response status when available, and monotonic `duration_ms` metadata without bodies, raw
  query strings, credentials, or exception messages;
- caller-provided request IDs are not accepted; incoming `X-Request-ID` values are ignored and
  replaced with the server-generated ID;
- context-local propagation isolates concurrent requests and is restored after completion;
- synchronous targeted-reindex scheduling retains request correlation, while later executor worker
  execution does not inherit stale HTTP context;
- logging failures remain isolated from response and exception behavior, and Uvicorn logging remains
  separately managed.

### VB-042 — API key rotation — P1 ✅

**Status:** Completed on 2026-08-26.

Added a deliberately bounded operator-controlled rotation window:

- `API_KEY` remains the required current credential and preserves the existing missing-configuration
  error;
- optional secret-safe `API_KEY_PREVIOUS` defaults to empty and, when configured, is accepted by the
  shared legacy and `/api/v1` authentication dependency;
- exact Bearer credentials are compared with the standard-library constant-time primitive, while
  missing, malformed, and unknown credentials retain the generic HTTP `401` response;
- public health routes, endpoint paths, operation IDs, request/response schemas, and semantic behavior
  remain unchanged;
- deployment examples and operator documentation cover adding the previous key only during client
  migration, then removing it and restarting/redeploying to end the window.

### VB-043 — Lightweight rate limiting — P1 ✅

**Status:** Completed on 2026-08-26.

Added deliberately small in-process protection without Redis or another dependency:

- protected legacy and `/api/v1` note, literal/semantic search, related, duplicate-candidate,
  read/list, create, and append traffic shares a direct-ASGI-peer fixed-window allowance;
- the limiter executes before the existing authentication dependency, so repeated invalid
  credentials eventually receive HTTP `429`, while current/previous keys and the missing-current-key
  configuration error retain VB-042 behavior;
- timing uses `time.monotonic`; state is lock-protected, non-persistent, reclaimed when stale, and
  hard-capped with deterministic least-recently-used eviction and no background thread;
- `GET /health`, `GET /health/live`, `GET /health/ready`, and schema-hidden `/privacy` are exempt;
- forwarded client-address headers are ignored. A reverse proxy can therefore aggregate external
  clients into one peer bucket, and multiple VaultBridge processes do not share limiter state;
- operators can disable or tune the `true`, `120` requests, `60` seconds, and `1024` clients defaults
  through typed environment settings.

### VB-044 — Liveness and readiness endpoints — P0 ✅

**Status:** Completed on 2026-08-24.

Added public, minimal orchestration probes while preserving the richer compatibility endpoint:

- `GET /health/live` (`livenessCheck`) returns HTTP `200` with `{"ok": true}` and does not
  consult the vault, semantic model, index, storage, or background indexer,
- `GET /health/ready` (`readinessCheck`) returns `{"ready": true}` with HTTP `200` only when
  the vault is an inspectable directory and semantic search is available; otherwise it returns the
  same minimal shape with HTTP `503`,
- readiness uses a read-only SQLite schema/signature/state plus chunk-existence snapshot without
  vault scans or note/chunk counts and does not initialize storage or lifecycle state,
- compatible legacy indexes with chunks but no persisted state are available without mutation, and
  a compatible previously searchable index remains ready during an active or failed refresh,
  while missing, corrupt, incompatible, uninitialized, initially indexing, or initially failed
  storage remains unavailable,
- expected vault/semantic filesystem and SQLite availability failures return not-ready rather than
  an application error, while unexpected programming errors retain normal HTTP `500` behavior,
- both probes use the existing request-ID header and standard request lifecycle events without
  feature-specific logging.

### VB-045 — Index integrity/rebuild CLI — P0 ✓

- `python -m app.cli index check` performs a cheap, filesystem-immutable stopped-service vault/index
  integrity check without constructing FastEmbed, scanning note contents, changing semantic storage,
  or exposing paths; it refuses inspection when SQLite WAL/SHM sidecars exist.
- check output distinguishes missing/unreadable/schema/signature/lifecycle conditions and reuses the
  persisted interpretation for compatible legacy indexes, standalone searchability, physical counts,
  and stored last-success timestamp; `/health` remains authoritative for live-process availability.
- `python -m app.cli index rebuild` validates the vault, atomically invalidates only derived semantic
  rows/metadata, and runs the production batched full synchronization with the current signature.
- exit codes are `0` for healthy/success, `1` for an integrity/readiness or operational rebuild
  problem, and `2` for CLI/configuration/programming failure.
- check and rebuild are offline administrative operations because VaultBridge has no cross-process
  index lock; the application must be stopped first.

---

## Developer experience / distribution

### VB-050 — Introduce `/api/v1` — P0 ✅

**Status:** Completed on 2026-08-24.

The protected note/search application API is available under `/api/v1` with explicit `*V1`
operation IDs. The original unversioned paths and operation IDs remain compatibility aliases for
existing clients, including the current ChatGPT Action. Both path families register the same
endpoint functions, dependencies, models, services, error handling, and request observability.

Operational `/health`, `/health/live`, and `/health/ready` routes remain public and unversioned.
The schema-hidden `/privacy` endpoint also remains unversioned. Runtime OpenAPI/docs endpoints remain
disabled. Contract tests cover methods, schemas, auth, success/validation/failure parity, unique
operation IDs, shared endpoint ownership, exactly-once domain calls, and versioned route-template
logging.

### VB-051 — Add VaultBridge CLI — P1 ✅

**Status:** Completed on 2026-08-26.

Commands:

```text
status
index
reindex
search
related
```

The standard-library local CLI now reuses the production vault and semantic services. `status`
shares VB-045's immutable persisted inspection; `index` runs an offline incremental/full sync without
discarding a compatible index; `reindex` is the friendly alias for the existing clean rebuild;
`search` uses literal title/content search without embeddings; and `related` queries an existing
compatible semantic index without synchronizing it. Search folders use the vault-relative
containment boundary, and semantic paths are live-verified before display. The VB-045 `index check`
and `index rebuild` commands and exit-code contract remain supported.

### VB-052 — Generic Docker deployment docs — P0 ✅

**Status:** Completed on 2026-08-25.

`README.md` now provides a linear source-build Docker Compose workflow for a normal host: prerequisites,
safe API-key creation, host vault and UID/GID mapping, generic semantic-data persistence, asynchronous
first-start behavior, public health probes, an authenticated `/api/v1` smoke test, structured logs,
updates, stopping/removal semantics, offline index maintenance, and loopback-only exposure guidance.
The generic `/vault/.obsidian-chatgpt-data` layout remains separate from the TrueNAS `/data` layout.
Runtime, Compose, Dockerfile, API, index, and TrueNAS compatibility behavior are unchanged.

### VB-053 — TrueNAS deployment docs — P0 ✅

**Status:** Completed on 2026-08-25.

`README_TRUENAS.md` is now a self-contained operational runbook for the existing TrueNAS SCALE
Custom App deployment. It preserves the legacy source/dataset/service/container identifiers,
documents the `truenas-install.yml` include model, UID/GID `568:568` ACL principle, asynchronous
first startup, public health probes, an authenticated `/api/v1` smoke test, safe log correlation,
managed and shell-only lifecycle boundaries, bundle/no-Git updates, backup/rollback guidance, and
stopped-service semantic maintenance. Compose, Dockerfile, runtime, and API behavior are unchanged.

### VB-054 — Publish GHCR image workflow — P0 ✅

**Status:** Completed on 2026-08-25.

Published GitHub Releases with validated `v`-prefixed semantic-version tags now build the existing
root Dockerfile and push `ghcr.io/<lowercase-repository-owner>/vaultbridge` with an exact version
tag. Stable releases also update `major.minor`, `major`, and `latest`; prereleases update only their
exact tag. The release workflow repeats tests, compilation, and Compose validation before a
minimal-permission publish job can use `GITHUB_TOKEN`, pins every action to a verified commit SHA,
adds OCI source/revision/version/license labels, and inspects the published digest. Source-build
Docker/TrueNAS deployment, runtime behavior, and single-architecture scope remain unchanged. The
existing BuildKit path emits minimal provenance without external signing credentials; stronger
GitHub attestations or signing require a separate hardening decision.

### VB-055 — Multi-arch image — P1

### VB-056 — GitHub v1.0 release checklist — P0 ✅

**Status:** Completed on 2026-08-25.

`docs/RELEASE_CHECKLIST.md` turns every ROADMAP `v1.0.0` criterion into an evidence-backed gate and
documents reusable source/CI/clean-install checks, supported platforms, artifact/version identity,
RC and stable publication procedures, post-publication GHCR verification, draft release notes, and
non-blocking P1 follow-ups. VB-056 completion means the audit/checklist exists; it does not mean
`v1.0.0` was released. Clean-install and image-publication gates remain unmet.

### VB-057 — Enforce symlink containment in vault enumeration — P0 ✅

**Status:** Completed on 2026-08-25.

Literal search, note listing, and semantic full synchronization now share contained Markdown
enumeration: each discovered candidate is resolved, checked against the resolved vault root,
deduplicated by its contained canonical path, and only then read or inspected through that validated
path. External file and directory symlinks and broken links are skipped without exposing content,
metadata, or host paths. Internal file symlinks resolve to the canonical vault-relative note without
duplicates. Linux/WSL service, legacy/v1 route, direct-read, and semantic synchronization regressions
execute with real symlinks. No API, schema, index-signature, ranking, lifecycle, CLI, deployment, or
dependency change was required.

### VB-058 — Fix cross-platform path assertion — P0 ✅

**Status:** Completed on 2026-08-25.

The end-to-end create/read/search/append test now compares the returned vault-relative note path as
a native `Path` instead of comparing it with a hard-coded POSIX-separator string. Repository review
confirmed that the response model and Action schema promise a vault-relative Markdown path but do
not define separator serialization, while `VaultService._relative_path()` deliberately returns the
native filesystem representation. Runtime and API behavior are unchanged. Native Windows now has
zero test failures, and focused WSL/Linux path, authentication, legacy/v1, and real-symlink tests pass.

### VB-059 — Align v1.0 version metadata — P0 ✅

**Status:** Completed on 2026-08-25.

The existing `pyproject.toml` package version and `app.main.APP_VERSION` application metadata are
aligned from `0.1.0` to the stable target `1.0.0`. FastAPI uses the latter only for application and
internal OpenAPI metadata; routes, operation IDs, schemas, authentication, runtime behavior, API
namespace, semantic index signature, dependencies, deployment files, and the GHCR workflow are
unchanged. The Git tag/GitHub Release and GHCR digest remain the authoritative release and immutable
deployment identities. A prerelease derives only its exact prerelease image tag from its GitHub Release tag and does not update stable aliases.

### VB-060 — Public repository exposure audit — P0 ✅

**Status:** Completed on 2026-08-25.

The complete tracked tree and reachable Git history were audited before public exposure. A verified
external Git bundle was created before rewriting only the repository owner's historical personal
author/committer email to the configured GitHub noreply identity. All 11 existing remote branches
were updated atomically with explicit force-with-lease protection; deleted stale branches were not
recreated, no tags existed, and the removed identity has zero reachable occurrences after fetch and
prune. The generated `dist/` bundle is no longer tracked and future bundles are ignored.

`SECURITY.md` now accurately states that no confirmed dedicated private external vulnerability
reporting channel exists. Repeated HEAD/history secret, personal/internal-data, artifact, workflow,
test, lint, compilation, and diff checks passed. The repository remains private; VB-060 completion
does not satisfy the separate public anonymous clean-install or release-publication gates.

---

## Web Dashboard / operator experience

### VB-070 — Web Dashboard architecture and security design — P1 ✅

**Status:** Completed on 2026-08-29. Documentation/design only.

**Goal:** define the deliberately small dashboard boundary, routing model, authentication handling,
first-release information architecture, and reuse of the existing API/domain capabilities before UI
implementation begins.

**Depends on:** the completed v1.0 application/API/container baseline.

**Accepted decisions:** [ADR 0003](docs/adr/0003-web-dashboard-architecture-and-security.md)
defines a same-origin dashboard with canonical `/ui/` routing, explicit `/ui/assets/`, no SPA
catch-all, and an operator-supplied Bearer key retained in namespaced `sessionStorage` only after
successful protected API validation. Logout and `401` clear the browser session. The dashboard must
use strict CSP/security headers, render untrusted values as text, load no third-party resources, and
reuse the current health and search contracts without note/index mutation. The first implementation
is static HTML/CSS/vanilla JavaScript in the existing application/image, with no new frontend build
pipeline, framework, service, container, or dependency. Watcher state is not available through the
current HTTP API and must be omitted or identified as unavailable rather than inferred.

**Acceptance criteria**

- the dashboard remains in the `mrtrollex/VaultBridge` repository and is served by the existing
  application in the same production container;
- the design is platform-neutral and has no TrueNAS runtime dependency;
- the API and CLI remain independently usable, first-class interfaces when the UI is unused;
- first-release areas and boundaries are agreed for Overview, Search, API / Integration, and About;
- the design identifies which existing health, vault, semantic-index, literal-search, and semantic
  retrieval capabilities are reused, with no duplicate frontend business logic;
- routing and same-origin behavior are documented without prematurely fixing internal filenames;
- an authentication threat model covers browser credential entry/retention, protected requests,
  same-origin behavior, logout/session clearing, injection, XSS, browser history, storage, logs, and
  error rendering;
- no configured API key is injected into generated HTML or JavaScript source, put in a URL, returned
  by an endpoint, logged, or persisted server-side merely for the dashboard;
- the selected browser model stores an operator-supplied key in namespaced `sessionStorage` only
  after successful protected validation, sends it only as the existing Bearer header, and clears it
  on logout or `401`;
- accessibility, responsive behavior, privacy-safe rendering, and reduced-motion expectations are
  documented for later implementation;
- index state may be displayed, but note/index mutation is excluded unless separately designed;
- the design explicitly prefers lightweight bundled assets with no mandatory Node/npm pipeline,
  frontend framework, second service, or second container unless a demonstrated requirement is
  documented;
- no runtime implementation is added by this task.

**Out of scope**

- HTML, CSS, JavaScript, UI routes, bundled assets, screenshots, or browser automation;
- note creation/editing, WYSIWYG editing, graph visualization, file management, account management,
  multi-user administration, general NAS administration, or a general Obsidian replacement;
- username/password accounts, OAuth, a user database, or another authentication subsystem;
- an HTTP/live UI action for semantic-index rebuild or any conversion of stopped-service CLI
  maintenance into a serving-process mutation;
- TrueNAS catalog packaging or a release/version decision.

**Safety/privacy constraints**

- preserve the current Bearer-auth, rate-limit, safe-logging, request-observability, vault
  containment, and offline-index-ownership boundaries;
- design with credentials, queries, note-derived text, snippets, paths, and error data treated as
  sensitive/untrusted browser inputs; do not create analytics or persistence for them by default.

**Validation expectations**

- review the design against current FastAPI routing, Bearer authentication, health/search services,
  CLI index ownership, Dockerfile, Compose, and TrueNAS Custom App documentation;
- verify that the design changes no endpoint, operation ID, request/response contract, dependency,
  runtime file, container behavior, or release artifact.

### VB-071 — Dashboard shell and authenticated session — P1 ✅

**Status:** Completed on 2026-08-29.

**Goal:** implement the approved lightweight first-party browser entry point and safe operator
credential/session flow.

**Depends on:** VB-070.

**Acceptance criteria**

- public `GET`/`HEAD /ui` returns a `307` redirect to canonical `/ui/`; the entry document and
  explicit `/ui/assets/` namespace are served by the existing application/container, while unknown
  UI paths return `404` without an SPA catch-all;
- Overview, Search, API / Integration, and About navigation follows the agreed first-release scope;
- credential/session handling implements ADR 0003, including validation through
  `GET /api/v1/notes/list?limit=1`, namespaced `sessionStorage`, reload revalidation, explicit
  logout/session clearing, and status-specific `401`/`429`/`503`/network behavior;
- protected data requests retain the existing Bearer-auth boundary and no secret is embedded in
  assets, HTML, URLs, logs, server responses, or server-side dashboard persistence;
- bundled assets are static HTML/CSS and small vanilla JavaScript modules, with no frontend
  framework, build chain, inline code, remote asset, or new dependency;
- the API/CLI operate unchanged when the dashboard is disabled or unused;
- focused tests cover routing, authentication failure, secret non-disclosure, safe rendering, and
  compatibility of existing API routes/operation IDs.

**Out of scope**

- overview/search feature completion beyond the minimum shell wiring;
- note/index mutation, editing, accounts, OAuth, or TrueNAS-specific runtime behavior.

**Safety/privacy constraints**

- never place credentials in URLs or persistent application storage contrary to VB-070;
- render server/user-controlled strings as text unless an explicitly reviewed sanitizer boundary exists;
- do not log browser credentials, queries, note content, headers, bodies, or raw paths.

**Validation expectations**

- focused route/auth/security tests, existing API/OpenAPI compatibility checks, browser smoke tests,
  and normal Python/compile checks;
- verify the production container serves the bundled shell without a second service.

**Implemented behavior**

- explicit schema-hidden `GET`/`HEAD` routes serve the canonical `/ui/` document and two known
  `/ui/assets/` resources; `/ui` redirects with `307`, reverse-proxy `root_path` is preserved, and
  unknown UI paths return `404` without a catch-all;
- the bundled semantic HTML/CSS/vanilla JavaScript shell provides responsive Overview, Search,
  API / Integration, and About navigation with locked, checking, unlocked, and unavailable states;
- unlock and reload validation reuse `GET /api/v1/notes/list?limit=1`; only a successful response
  stores the operator-supplied credential under `vaultbridge.ui.apiKey` in `sessionStorage`;
- one same-origin authenticated fetch helper owns Bearer injection and controlled
  `401`/`429`/`Retry-After`/`503`/server/network handling; logout clears credentials and protected
  state, aborts controlled requests, and ignores stale responses;
- UI documents and assets receive the ADR 0003 CSP, `nosniff`, and no-referrer headers; dynamic
  browser text uses `textContent`, with no inline/third-party code, Markdown rendering, or remote
  resource;
- focused static and HTTP tests plus a real desktop/mobile browser smoke test cover the shell and
  session lifecycle. At VB-071 completion, Overview data and search behavior remained placeholders
  for VB-072/VB-073.

### VB-072 — Dashboard overview and health visibility — P1 ✅

**Status:** Completed on 2026-08-30.

**Goal:** provide a concise operator overview using facts already owned by VaultBridge.

**Depends on:** VB-071.

**Acceptance criteria**

- the overview presents applicable application health, vault availability, semantic lifecycle,
  semantic-search availability, indexed-note/chunk/vault-note counts, last successful full sync, and
  existing watcher/indexer state;
- backend/domain owners remain authoritative; frontend-specific code does not recalculate health,
  readiness, index state, counts, or synchronization status;
- public versus protected visibility follows VB-070 and does not weaken authentication;
- unknown/unavailable/stale states are represented honestly rather than inferred as healthy;
- the page is read-only and exposes no index rebuild or other maintenance mutation;
- loading, empty, unavailable, and refresh/error states are covered by focused tests.

**Out of scope**

- new detailed progress/ETA promises, historical telemetry, log streaming, or NAS administration;
- index, note, configuration, or process mutation.

**Safety/privacy constraints**

- expose only allowlisted operational facts; never display credentials, absolute host paths, note
  content, queries, headers, or raw exception details.

**Validation expectations**

- service/API reuse tests, browser rendering/smoke tests, accessibility checks, and container-path verification.

**Implemented behavior**

- the Overview automatically reads the existing public same-origin `GET /health` contract without
  sending the dashboard Bearer credential and remains usable while locked, unlocked, or logged out;
- compact Overall status, Vault, Semantic index, and Background indexing cards expose only the
  existing health facts, with lifecycle state and semantic-search availability kept separate;
- the display-only overall label is deterministically Ready, Indexing, Degraded, or Unavailable,
  while every underlying health fact remains visible and no backend health calculation is replaced;
- counts use locale-aware non-negative integer formatting, last successful sync uses locale-aware
  date/time formatting with a semantic `datetime` value, and null or invalid timestamps remain safe;
- initial loading, manual refresh, network/HTTP unavailability, and malformed-response states are
  explicit, announced without focus stealing, and never render response bodies or raw exceptions;
- the responsive read-only UI adds no polling, watcher inference, maintenance control, external
  resource, frontend dependency, API/auth change, or TrueNAS-specific behavior.
- a small dependency-free ES-module split keeps session/auth/navigation ownership in `app.js` and
  public health fetching/rendering ownership in `overview.js` without a build step.

### VB-073 — Dashboard search interface — P1 ✅

**Status:** Completed on 2026-08-30.

**Goal:** provide browser access to existing literal and semantic retrieval behavior without a
second search implementation.

**Depends on:** VB-071.

**Acceptance criteria**

- the interface supports the existing literal search and semantic related-note search capabilities;
- requests reuse stable VaultBridge APIs/domain services and preserve production ranking, thresholds,
  ordering, folder/path containment, live-note verification, result limits, and error semantics;
- score/debug fields are shown only where useful and already available, without inventing new
  relevance meaning;
- query, folder, result, empty, unavailable, and validation states are usable and accessible;
- note content/snippets and paths are rendered safely as untrusted data;
- search remains read-only and creates no alternative index, cache, or ranking pipeline.

**Out of scope**

- note creation/editing, automatic backlinks, duplicate merging, graph search, arbitrary filesystem
  browsing, or index mutation;
- model, chunking, ranking, schema, or API-contract changes unless separately approved.

**Safety/privacy constraints**

- do not log or persist queries, note content, snippets, credentials, or raw paths for UI analytics;
- preserve the existing authentication, rate-limit, containment, and safe-error boundaries.

**Validation expectations**

- focused API/domain-reuse and browser tests covering literal/semantic results, auth, empty/error
  states, safe rendering, ordering, and path filtering.

**Implemented behavior**

- the protected Search area exposes accessible Literal and Semantic modes backed directly by
  `POST /api/v1/notes/search` and `POST /api/v1/notes/related`, with request fields and HTML input
  limits matching the current Pydantic contracts;
- result cards preserve server order, render only existing response fields, show semantic rank and
  score components without recalculation, and handle null heading/snippet/score values safely;
- Search reuses the VB-071 Bearer/session helper, clears protected form/results on logout or `401`,
  retains authentication for `429`, validation failures, network failures, and semantic `503`, and
  aborts/invalidate stale UI-controlled requests;
- query, folder, results, snippets, paths, and scores remain in memory only and never enter browser
  storage, URLs, history, analytics, or telemetry;
- `search.js` owns mode, request, lifecycle, and text-only result rendering while `app.js` retains
  session/auth/navigation ownership and `overview.js` retains public `/health` ownership;
- the interface remains retrieval-only and adds no note read/mutation, duplicate workflow, index
  mutation, backend search/ranking change, API endpoint, dependency, or TrueNAS-specific behavior.

### VB-074 — Dashboard usability, accessibility and release hardening — P1 ✅

**Status:** Completed on 2026-08-31.

**Goal:** harden the completed dashboard for supported browsers and the normal production image
without declaring a release version in advance.

**Depends on:** VB-071, VB-072, VB-073.

**Acceptance criteria**

- keyboard navigation, focus visibility/order, labels, landmarks, contrast, zoom/reflow, responsive
  layout, and reduced-motion behavior meet the agreed accessibility baseline;
- credential, loading, empty, validation, unavailable, retry, and unexpected-error states are clear
  and privacy-safe;
- note-derived text, snippets, headings, and paths cannot inject executable markup;
- browser smoke tests cover the chosen lightweight implementation and supported responsive states;
- documentation and sanitized screenshots accurately distinguish the dashboard from the API and do
  not claim unsupported editing/index/NAS functionality;
- the normal Dockerfile/image serves API, CLI, and dashboard together, with startup, health,
  authenticated UI data access, and existing API behavior verified;
- release-readiness evidence is recorded, but no release/version is automatically assigned.

**Out of scope**

- scope expansion into editing, accounts, graph/file/NAS management, a frontend framework migration,
  or TrueNAS Community App packaging.

**Safety/privacy constraints**

- sanitized test data/evidence only; no API keys, vault contents, queries, absolute host paths, or
  private environment details in screenshots, logs, fixtures, or documentation.

**Validation expectations**

- accessibility review, responsive/browser smoke suite, reduced-motion checks, Python/API regression
  checks, container build/startup/runtime checks, and documentation consistency review.

**Implemented behavior and evidence**

- keyboard focus/session handling, error associations, explicit score labels, stale-request
  suppression, narrow/mobile reflow, long-content wrapping, contrast coverage, and reduced-motion
  behavior are hardened without changing API or runtime contracts;
- focused static/HTTP coverage and a real Chrome audit verify keyboard, responsive, privacy-safe,
  injection-safe, session/error, and latest-request behavior with disposable synthetic data;
- the normal Dockerfile image passed a disposable TrueNAS production-image gate covering liveness,
  rich health, dashboard assets and security headers, authenticated literal and semantic retrieval,
  CLI availability, safe logs, restart persistence, clean stop, and complete disposable cleanup;
- screenshot capture remained unavailable after repeated connected-Chrome timeouts, so no screenshot
  artifact is claimed or fabricated; rendered Chrome inspection still passed;
- no release version, tag, GitHub Release, or dashboard-capable GHCR image was created by VB-074.

### VB-075 — Publish and verify dashboard-capable VaultBridge image — P1 ✅

**Status:** Completed on 2026-09-07. Release `v1.1.0`, source commit
`e39ed91db75f912f390c7ec915dea73369bb9252`, exact-source CI run `33640580398`, GHCR workflow
`33641163374`, four stable aliases, OCI/runtime/attestation digests, required labels, anonymous
exact-digest pull, and the full disposable exact-image functional runtime gate are recorded.

**Goal:** publish and verify the normal VaultBridge image containing the completed bundled Web
Dashboard so downstream packaging can consume an immutable dashboard-capable artifact.

**Depends on:** VB-074.

**Acceptance criteria**

- make an explicit release/version decision from the completed source without preassigning a version
  in this backlog item;
- require successful source/CI release gates on the exact release commit before publication;
- publish through the existing release-triggered GHCR workflow without changing the normal
  Dockerfile, API, CLI, dashboard, semantic behavior, mounts, or single-image architecture;
- verify the public package, exact tag, immutable digest, OCI source/revision/version/license
  metadata, intended platform, and anonymous pull;
- run the exact published image against disposable vault/data and verify dashboard assets, health,
  authenticated API behavior, literal and semantic retrieval, CLI availability, safe logs, restart
  persistence, clean stop, and cleanup;
- record sanitized release, workflow, tag, digest, platform, and runtime evidence for VB-081/VB-082.

**Out of scope**

- TrueNAS Community App design/implementation, a runtime/UI fork, unrelated application behavior,
  multi-architecture expansion, or use of production vaults, credentials, ports, or derived data.

**Safety/privacy constraints**

- use disposable synthetic data and never expose API keys, resolved environments, private paths,
  vault content, queries, or credentials in logs or published evidence.

**Validation expectations**

- exact-source CI and release workflow PASS, GHCR tag/digest/metadata verification, anonymous pull,
  and a disposable exact-image TrueNAS runtime gate with sanitized recorded evidence.

### VB-076 — Persistent Web Dashboard session — P1 ✅

**Status:** Completed on 2026-09-26.

**Goal:** replace the dashboard's browser-held Bearer credential with a stateless, server-issued,
HttpOnly session cookie while preserving external REST and MCP Bearer authentication unchanged.

**Implemented behavior**

- `POST /ui/session` applies the shared protected-peer rate limit and current/previous API-key
  verification, then issues a seven-day, current-key-derived HMAC-SHA256 session containing only
  version and bounded timestamps;
- `GET /ui/session` validates and renews the same-origin session, while `DELETE /ui/session`
  idempotently clears it; session responses are non-cacheable;
- the cookie is `HttpOnly`, `SameSite=Strict`, `Path=/`, has explicit bounded expiry, no `Domain`,
  and is `Secure` when the effective request scheme is HTTPS;
- protected API routes accept the cookie only with `X-VaultBridge-UI-Request: 1`; cookie-only and
  marker-only requests remain unauthorized, existing Bearer requests remain unchanged, and the
  shared peer rate limit still runs first;
- the dashboard stores no raw credential, session token, or Bearer header in browser-readable
  storage and preserves its existing cancellation, stale-response, safe-rendering, and
  authentication-versus-transient-error behavior;
- rotation of the current API key invalidates existing UI sessions; an accepted previous key may
  unlock a new session, but that session is always signed from the current key.

**Out of scope:** accounts, OAuth/OIDC, a session database, Redis, cross-origin sharing, TrueNAS
packaging changes, REST/MCP Bearer changes, and VB-111.

---

## TrueNAS Community App distribution

### VB-080 — TrueNAS Community App packaging design — P1

**Status:** Completed on 2026-09-02. The accepted packaging contract is recorded in
[`docs/TRUENAS_COMMUNITY_APP_DESIGN.md`](docs/TRUENAS_COMMUNITY_APP_DESIGN.md); no catalog definition,
image publication, or upstream submission was performed.

**Goal:** define the upstream TrueNAS catalog packaging, supported configuration, and upgrade
contract around the normal published VaultBridge image.

**Design input:** VB-074. A published and verified dashboard-capable VaultBridge image was a
dependency for VB-081 production finalization and is now available as `v1.1.0`; it was not required
for the version-neutral packaging design itself.

**Acceptance criteria**

- current `truenas/apps` contribution conventions and ownership are documented from authoritative
  upstream sources at implementation time;
- the design defines image/tag/digest policy, application metadata, storage mappings, API-key input,
  port exposure, health/readiness probes, resource settings, and the Web Portal target;
- UID/GID/user behavior follows then-current TrueNAS conventions without moving platform behavior
  into VaultBridge domain services;
- authoritative Markdown storage and persistent derived semantic data remain distinct, and external
  vault ownership is preserved across upgrade/uninstall;
- upgrade and rollback expectations, supported versions, configuration migration, and evidence gates
  are documented;
- the catalog definition pulls `ghcr.io/mrtrollex/vaultbridge:<released-version>` and does not build,
  fork, or reimplement VaultBridge;
- `mrtrollex/VaultBridge` and `truenas/apps` ownership boundaries are explicit, with the published
  image as their interface and no permanent `VaultBridge-TrueNAS` runtime repository/fork;
- no catalog implementation is added in this design task.

**Out of scope**

- core runtime/domain/API changes, an alternative container image, upstream submission, or claiming
  TrueNAS catalog availability.

**Safety/privacy constraints**

- secret fields use current upstream UI masking and must not be deliberately emitted in app notes,
  portal URLs, logs, retained render output, support bundles, fixtures, or screenshots; the privileged
  TrueNAS/Docker control plane necessarily carries the values into the container environment and is
  not an encrypted secret boundary;
- packaging must not gain arbitrary filesystem, Docker socket, host administration, or vault-deletion behavior.

**Validation expectations**

- compare the design with current upstream TrueNAS documentation/schema and the VaultBridge runtime
  contract; keep publication, immutable-image, live TrueNAS, and upstream-version gates explicit.

### VB-081 — Implement TrueNAS Community App definition — P1

**Status:** Completed on 2026-09-08 against `truenas/apps` commit
`906a20a22ee885add8c620660eba3d6ed51289da`. The historical pre-submission definition pins
`ghcr.io/mrtrollex/vaultbridge:1.1.0`, uses matching `app_version`, library `2.3.11`, officially
generated hash/library/catalog artifacts, and the then-free Community App port `30486`. Upstream
schema, catalog-port, render, deploy/health/cleanup, hash/generator, and dev-catalog checks passed for
all three synthetic fixtures. The accepted upstream package later moved to default port `30491` and
the reviewer-supplied CDN icon under VB-083. Live lifecycle validation remains VB-082.

**Goal:** create the catalog packaging approved by VB-080 using current TrueNAS Community App conventions.

**Depends on:** VB-080. The production image and official deployable-definition validation are
complete.

**Acceptance criteria**

- the definition consumes the published VaultBridge GHCR release image and does not rebuild runtime code;
- configuration, metadata, storage, secret, user/identity, port, health/readiness, resource, and Web
  Portal fields implement the VB-080 contract;
- the portal opens the bundled VaultBridge dashboard rather than a TrueNAS-specific UI fork;
- catalog validation/lint/schema checks pass under the required upstream toolchain;
- local fixtures are kept only where useful for reproducibility and do not become a second
  authoritative copy after upstream acceptance;
- no TrueNAS-specific code enters VaultBridge application/domain services.

**Out of scope**

- changing VaultBridge API, semantic behavior, CLI, Dockerfile, or image contents;
- upstream acceptance claims or production-data testing.

**Safety/privacy constraints**

- use placeholders/sanitized fixtures only; do not commit API keys, vault content, private host paths,
  resolved environment output, or generated semantic data.

**Validation expectations**

- upstream schema/lint/render checks and a review proving the image reference, mounts, secret handling,
  health probes, and Web Portal match VB-080.

### VB-082 — TrueNAS install/upgrade/portal validation — P1

**Status:** In progress / partial validation as of 2026-09-17. A fresh TrueNAS `25.10.6` custom-YAML
installation of `ghcr.io/mrtrollex/vaultbridge:1.1.0` at OCI index digest
`sha256:753e613617d221c3dac311600a36cab3f2727b09f630321664eaa7b7ad6eb48c` validated the core
runtime/API/UI path. Restart/persistence and watcher-disabled/watcher-enabled behavior are recorded
separately as **OPERATOR-CONFIRMED PASS** because raw command output was not retained. Sanitized
operator evidence now also records **PASS** for API-key overlap/removal, Web Port runtime behavior,
occupied-port rejection/recovery, permission-denied/recovery behavior, and preservation of the
external vault and host-path `/data` on uninstall. Upgrade is **UNSUPPORTED / NO VALID PRIOR PACKAGE
STATE** and rollback is **BLOCKED** until a prior catalog revision exists. After PR #5805 merged, a
real Community catalog install was **OPERATOR-CONFIRMED PASS** for Discover Apps availability,
installation, the usable install form, masked API-key inputs, `/ui/` Portal/dashboard access, Host
Path mounting of an existing vault, ixVolume configuration for derived data, healthy vault
visibility, and API-key rotation compatibility during migration. Edit-form persistence and ixVolume
uninstall retain/remove semantics remain unverified; acceptance and initial installation do not
close those gates.

**Goal:** validate the Community App lifecycle on a real disposable TrueNAS installation and capture
sanitized evidence.

**Depends on:** VB-081.

**Acceptance criteria**

- fresh install and startup succeed with disposable vault and semantic-data storage;
- vault mount, semantic-data persistence, liveness/readiness, dashboard Web Portal, and authenticated
  `/api/v1` access are verified;
- restart and supported configuration edits preserve intended data and behavior;
- upgrade is verified from an explicitly supported prior package/image state;
- rollback is verified where current TrueNAS/App conventions support it, or accurately documented as
  unsupported/blocked rather than claimed;
- uninstall does not delete externally owned vault data; semantic-data behavior matches the approved
  storage contract;
- logs, UI evidence, commands, paths, and screenshots are sanitized of secrets and private content;
- failures are classified as PASS, FAIL, or REQUIRES LIVE/UPSTREAM VERIFICATION with concrete evidence.

**Out of scope**

- production vaults, destructive tests against user-owned data, runtime forks, or upstream submission.

**Safety/privacy constraints**

- disposable data and scoped paths only; resolve storage targets before cleanup and preserve all
  externally owned Markdown by default.

**Validation expectations**

- real TrueNAS install/start/health/portal/API/restart/configuration/upgrade/rollback/uninstall runbook
  with sanitized artifact, image tag/digest, platform, and result evidence.

**Recorded partial validation evidence**

- the retained session evidence, its operator-confirmed-only results, the deliberately deferred gates,
  and the exposed-disposable-key warning are recorded in
  [`docs/TRUENAS_COMMUNITY_APP_DESIGN.md`](docs/TRUENAS_COMMUNITY_APP_DESIGN.md#vb-082-partial-validation-record--2026-09-02);
- the remaining-gate classification and sanitized copy/paste operator plan are recorded in
  [`docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md`](docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md), together
  with the sanitized 2026-09-08 execution evidence and result ledger;
- custom-YAML installation does not expose the catalog-generated Web UI / Portal button, so that
  historical pre-upstream limitation is preserved rather than treated as catalog evidence;
- all currently executable pre-upstream VB-082 gates are complete as of 2026-09-08; the retained
  Web Port evidence proves the new UI route loaded and showed Ready / 2 indexed notes plus an
  authenticated API response, but does not prove the stricter authenticated UI unlock/note-read
  subcheck after that historical port change;
- post-merge operator evidence confirms the initial real-catalog install/form/masking/Portal,
  Host Path, ixVolume configuration, healthy vault visibility, and rotation-migration checks listed
  in the status above, but does not prove edit-form persistence or ixVolume uninstall behavior;
- this partial record does not satisfy or remove any acceptance criterion above and does not complete
  VB-082.

### VB-083 — Submit VaultBridge to upstream TrueNAS Apps catalog — P1

**Status:** Completed on 2026-09-17. Upstream PR
[#5805](https://github.com/truenas/apps/pull/5805), **Add VaultBridge to the community train**, was
reviewed and merged on 2026-09-16 at `2026-09-16T20:04:07Z`; merge commit
`fd185603de32444f9e36f872dbcd84af44509115`. The accepted source exists under
`ix-dev/community/vaultbridge/`, the generated entry exists under
`trains/community/vaultbridge/1.0.0/`, and Discover Apps availability is operator-confirmed.

**Goal:** prepare and submit the verified VaultBridge Community App contribution to `truenas/apps`.

**Depends on:** VB-081 and completion of all executable pre-upstream VB-082 gates for the
submission/review phase. Those prerequisites were satisfied before PR #5805; VB-082 continues as a
separate post-merge lifecycle-validation task.

**Acceptance criteria**

- the contribution follows current upstream repository, metadata, review, and testing requirements;
- submission uses the VB-082-verified published VaultBridge image and approved packaging contract;
- release notes/operator documentation state prerequisites and current limitations accurately;
- review feedback is resolved without introducing a VaultBridge runtime fork or duplicating domain logic;
- submission, review, and merge states are recorded separately;
- catalog availability/acceptance is claimed only after the upstream pull request is merged and the
  accepted app is visible through the applicable catalog delivery path.

**Out of scope**

- changing core runtime behavior solely to bypass upstream review, maintaining a permanent parallel
  catalog fork, or claiming acceptance from an open pull request.

**Safety/privacy constraints**

- no secrets, private vault data, host paths, account details, or unsanitized validation artifacts in
  commits, pull-request text, screenshots, or review logs.

**Validation expectations**

- upstream-required checks pass; record pull-request URL/state and, after merge, independently verify
  the accepted catalog entry before marking the task complete.

---

## MCP integration

### VB-090 — MCP integration architecture / ADR — P1 ✅

**Status:** Completed on 2026-09-07. The accepted design is recorded in
[`docs/adr/0004-mcp-integration.md`](docs/adr/0004-mcp-integration.md). No MCP server, dependency,
runtime route, configuration, image change, or write capability was implemented.

**Goal:** define how MCP becomes an additive first-class VaultBridge integration without replacing
REST or duplicating vault, semantic, indexing, authentication, or deployment behavior.

**Accepted decision**

- VB-091 is a read-only stdio-first MVP with `list_notes`, `read_note`, `search_notes`,
  `related_notes`, and `duplicate_candidates`;
- note content will also be available through a contained `vaultbridge://note/...` Resource template;
- Prompts, writes, Streamable HTTP, new ports, a permanent second service/container, and legacy
  HTTP+SSE are outside VB-091;
- future network MCP uses current-spec Streamable HTTP at opt-in `/mcp` in the existing FastAPI
  process/port with explicit Origin validation, Bearer authentication, and rate limiting;
- the official Python `mcp` v2 SDK is the selected bounded normal runtime dependency for VB-091;
- stdio starts no background indexer or synchronization and performs semantic queries only against a
  compatible ready persisted index through the existing read-only service boundary.

**Acceptance criteria**

- current authoritative MCP specification and official Python SDK sources are dated and referenced;
- transport, process, authentication, tool/Resource/Prompt, error, observability, configuration,
  packaging, compatibility, and dependency decisions are explicit;
- service ownership and the no-cross-process-index-writer constraint are preserved;
- the ADR defines exact stable tool schemas and a bounded VB-091 implementation contract;
- VB-032/VB-033, VB-075, and VB-081 through VB-083 retain their prior truth and scope.

### VB-091 — MCP server implementation — P1 ✅

**Status:** Completed on 2026-09-07. PR #55 pull-request CI passes. Its Python job passes the full
test suite and compile check. Its Docker job passes Compose validation, the Linux image build, MCP
dependency import inside that built image, and the MCP stdio EOF smoke. VB-091 did not replace or
alter VB-075's release-evidence criteria, which were completed separately on 2026-09-07.

**Dependency review:** the only declared MCP contract is `mcp>=2,<3`; validation used `mcp==2.1.1`
without the optional `mcp[cli]` extra. Its incremental local closure uses MIT/MIT-0, BSD-3-Clause,
Apache-2.0, and PSF license families. The measured installed footprint was approximately 20.9 MB
excluding Windows-only `pywin32` (approximately 20.3 MB more on this host). The exact Linux
production-image delta remains unmeasured because the PR #55 build did not capture a before/after
size comparison.

**Depends on:** VB-090.

**Goal:** implement the ADR 0004 read-only stdio MCP adapter over existing VaultBridge services.

**Acceptance criteria**

- use the official Python `mcp` v2 SDK through one bounded normal runtime dependency;
- provide explicit `python -m app.mcp_server` stdio startup with stdout reserved for MCP messages and
  safe structured logs on stderr;
- register exactly `list_notes`, `read_note`, `search_notes`, `related_notes`, and
  `duplicate_candidates`, plus the canonical read-only note Resource template;
- inject/reuse `VaultService`, `SemanticSearchService`, and `DuplicateCandidateService` directly;
  do not call REST through loopback or move MCP concepts into those services;
- do not start FastAPI, a listener, `BackgroundSemanticIndexer`, filesystem watcher,
  synchronization, rebuild, or any semantic-index write path;
- allow semantic tools only when the existing read-only persisted-index boundary confirms a
  compatible ready index; otherwise return safe retryable MCP execution errors;
- preserve validation, containment, symlink protection, Markdown-only access, result order/scores,
  and no-secret/no-content logging;
- apply one process-wide stdio operation budget through the existing fixed-window limiter primitive
  without claiming ASGI peer protection;
- add focused fake-service, schema, error, Resource containment/canonicalization, rate-limit,
  logging/stdout, lifecycle, and no-persistence-write tests;
- run the full Python/compile and changed-image dependency checks required by ADR 0004, while proving
  REST paths/operation IDs and existing clients remain unchanged.

**Out of scope**

- Streamable HTTP, `/mcp`, OAuth, write tools, Prompts, Resource subscriptions/catalogue
  notifications, index maintenance, a second service/container/image, and any API/dashboard/CLI
  behavior change;
- `semantic_search` as a duplicate alias for `related_notes`;
- create, append, overwrite, update, delete, backlink, or arbitrary filesystem operations.

### VB-092 — Opt-in read-only MCP Streamable HTTP transport — P1

**Status:** Implemented on 2026-09-17 with local Python, Ruff, compile, official MCP v2.1.1 and
v2.2.0 client, in-process protocol coverage, and disposable loopback runtime coverage.
The implementation host did not have Docker, so the original local evidence did not include
Docker/Compose validation. VB-093 subsequently completed production-image/container validation on
2026-09-18; neither task makes a release, catalog, or production TrueNAS runtime claim.

**Depends on:** VB-090 and VB-091.

**Goal:** expose the existing read-only MCP surface at opt-in `/mcp` inside the running FastAPI
process and port without adding a service, index owner, write capability, or transport fork.

**Acceptance criteria**

- add typed `MCP_HTTP_ENABLED`, `MCP_HTTP_ALLOWED_HOSTS`, and `MCP_HTTP_ALLOWED_ORIGINS` settings;
  remain absent by default and require explicit external Host/Origin values;
- mount the official MCP v2 Streamable HTTP ASGI app at exact `/mcp`, with no `/mcp/mcp`, legacy
  HTTP+SSE endpoint, REST OpenAPI entry, second port, service, or container;
- have the parent FastAPI lifespan enter and exit the SDK session manager while preserving indexer
  and watcher startup/shutdown ownership;
- reuse the exact application-owned `VaultService`, `SemanticSearchService`,
  `DuplicateCandidateService`, and `FixedWindowRateLimiter` objects;
- require the existing current/previous Bearer-key rotation verifier for every MCP HTTP request and
  use the direct ASGI peer budget once, without the stdio operation limiter double counting it;
- delegate Host/Origin and protocol framing validation to SDK `TransportSecuritySettings` and the
  current Streamable HTTP implementation;
- retain exactly the five read-only tools and contained Markdown Resource, with accurate `stdio` or
  `streamable-http` safe operation logs;
- preserve stdio trust, operation limiting, immutable semantic reads, and all REST/API/dashboard
  behavior and operation IDs;
- verify disabled/enabled routing, authentication, rate limiting, transport security, modern
  official-client tool/Resource calls, lifecycle, logging privacy, and compatibility.

**Out of scope**

- write tools, OAuth, Prompts, VaultBridge subscription features, standalone HTTP+SSE, a second
  semantic store/indexer, TrueNAS catalog changes, release/version selection, or publication.

### VB-093 — Container-level validation for MCP Streamable HTTP — P1

**Status:** Completed on 2026-09-18. PR #62 merged as `f03f48b`, and follow-up GitHub Actions run
`35355236057` passed both the Python and Docker jobs. The Docker job passed Compose validation, the
`vaultbridge:ci` image build, MCP dependency verification, the stdio MCP smoke, fresh disabled and
enabled MCP HTTP container smokes, the official Streamable HTTP client round trip, current/previous
authentication and invalid Bearer/Host/Origin checks, and clean container shutdown. This is
container CI evidence, not production TrueNAS runtime validation.

A separate disposable TrueNAS smoke built main commit `8ae99d3` from source and passed liveness,
authenticated REST listing of synthetic `Smoke.md`, an official MCP Python client connection over
Streamable HTTP protocol `2026-07-28`, the exact five read-only tools, and MCP `list_notes`. The
production app on port `30491` remained healthy, and the disposable app, image, vault, and data were
removed afterward. This did not use or validate the production vault.

**Depends on:** VB-092.

**Goal:** exercise the built production image with MCP HTTP disabled and enabled, including the
official MCP client and container-level authentication and transport-security failures.

**Acceptance criteria**

- preserve Compose validation, the `vaultbridge:ci` image build, MCP dependency verification, and
  MCP stdio smoke;
- run fresh disabled and enabled containers from that exact image with disposable vault and semantic
  data, loopback-only dynamically allocated host ports, and clean shutdown/cleanup;
- prove liveness and authenticated REST in both modes and prove `/mcp` is absent when disabled;
- use the official Python MCP client over Streamable HTTP to initialize, list exactly the five
  read-only tools, and list the synthetic Markdown note;
- reject missing and invalid Bearer credentials, invalid Host, and invalid present Origin at the
  container boundary, and accept `API_KEY_PREVIOUS`;
- do not publish an image or claim production TrueNAS validation.

---

## Obsidian Knowledge Graph / Note Relationships

This track derives a read-first relationship view from live Obsidian Markdown. Markdown remains
authoritative; relationship data is derived and non-authoritative. VB-100 through VB-105 perform no
note mutation and initially use live Markdown inspection rather than a persistent graph or link
index. VB-034 is the separately controlled, opt-in write task.

### VB-100 — Parse and safely resolve Obsidian wikilinks — P1 ✅

**Status:** Completed on 2026-09-21.

**Goal:** introduce one application/domain-level wikilink parser and resolver that later
relationship features can reuse without creating a second filesystem-security implementation.

**Dependencies:** existing `VaultService` path containment, Markdown verification, and canonical
live-path behavior.

**Acceptance criteria**

- parse at minimum `[[Note]]`, `[[Folder/Note]]`, `[[Note|Alias]]`, `[[Note#Heading]]`, and
  `[[Note#Heading|Alias]]`, preserving target, heading, and display alias as separate metadata;
- ignore wikilink-looking text inside fenced code blocks and handle Unicode, folders, malformed or
  incomplete links, and repeated links deterministically;
- resolve only exact, unambiguous Markdown targets; do not use fuzzy matching or guess among
  ambiguous candidates;
- route every actual target through the existing `VaultService` containment and live-Markdown
  verification boundary, returning its canonical vault-relative path when resolved;
- reject absolute and traversal targets, non-Markdown targets, directories, external symlinks, and
  broken symlinks; safe internal filesystem aliases may resolve only through the existing canonical
  path behavior;
- represent missing, unsafe, or ambiguous targets as unresolved without creating files or mutating
  Markdown or semantic storage;
- keep output ordering and resolution deterministic across repeated runs;
- add focused tests for normal syntax, aliases, headings, Unicode, folders, malformed links, fenced
  code, unresolved and ambiguous notes, traversal and absolute-path attempts, safe internal aliases
  where the host supports them, external and broken symlinks, and deterministic behavior.

**Out of scope**

- a persistent relationship/graph index, Neo4j, Qdrant, Redis, another database, or another service;
- REST endpoints, MCP tools, CLI behavior, dashboard UI, graph visualization, retrieval/ranking
  changes, note creation, backlink insertion, or any other Markdown mutation.

### VB-101 — Verified outgoing note relationships — P1 ✅

**Status:** Completed on 2026-09-21.

**Depends on:** VB-100

**Goal:** expose domain/service-level outgoing wikilink relationships from one live, contained
Markdown note.

**Acceptance criteria**

- read the source note only through `VaultService` and reuse the single VB-100 parser/resolver;
- return resolved and unresolved relationships distinctly, with canonical resolved paths and target
  heading/display-alias metadata where present;
- preserve deterministic source order and define deterministic handling of duplicate links;
- read no arbitrary or non-Markdown file and perform no write, reindex, or persistent graph update;
- add focused service tests for contained source validation, resolved/unresolved output, metadata,
  duplicates, ordering, size/read failures, and inherited VB-100 containment behavior.

**Out of scope:** REST, MCP, CLI, dashboard presentation, backlinks, ranking changes, graph
visualization, and note mutation.

### VB-102 — Verified backlinks — P1 ✅

**Status:** Completed on 2026-09-22.

**Depends on:** VB-100 and VB-101

**Goal:** determine which live, contained Markdown notes have verified outgoing relationships to a
requested live note.

**Acceptance criteria**

- verify the requested target and enumerate only eligible contained Markdown notes through existing
  vault boundaries;
- reuse VB-100/VB-101 resolution and include a source only when its link resolves canonically to the
  requested target, never from raw-text matching alone;
- return deterministic, deduplicated results and preserve useful heading/display-alias metadata;
- start with a measured live scan suitable for expected personal-vault sizes; document benchmark
  evidence before proposing a persistent link index;
- perform no writes and add focused tests for valid backlinks, same-name/ambiguous notes, unresolved
  raw matches, containment and symlink failures, deterministic ordering, and an empty result.

**Out of scope:** persistent graph/link storage, REST, MCP, dashboard UI, ranking changes, graph
visualization, and note mutation.

### VB-103 — REST and MCP note relationships — P1

**Status:** Complete.

**Depends on:** VB-101 and VB-102

**Goal:** expose the implemented outgoing-link and backlink services through stable, read-only
client adapters without adding a second relationship implementation.

**Proposed contract to confirm before implementation**

- REST: `GET /api/v1/notes/links?path=...` with operation ID `listNoteLinksV1`, and
  `GET /api/v1/notes/backlinks?path=...` with operation ID `listNoteBacklinksV1`;
- MCP: `note_links` and `note_backlinks` tools over the same injected domain services.

**Acceptance criteria**

- add only `/api/v1` REST routes; do not add legacy unversioned compatibility aliases without a
  separate explicit justification and migration decision;
- keep REST and MCP as thin adapters over the same VB-101/VB-102 services and response semantics;
- preserve existing Bearer authentication, rate limiting, validation, safe logging, MCP transport,
  and error boundaries;
- keep both operations read-only and verify schemas, operation-ID uniqueness, official MCP client
  behavior, and unchanged existing REST/MCP contracts with focused tests.

**Out of scope:** relationship parsing/resolution in adapters, writes, graph storage, CLI or dashboard
changes, graph visualization, and ranking changes.

### VB-104 — Dashboard note relationships — P2

**Status:** Complete.

**Depends on:** VB-103

**Goal:** add a small read-only outgoing-links/backlinks section for a note already selected or read
in the dashboard, using the existing authenticated backend capabilities.

**Acceptance criteria**

- call the VB-103 `/api/v1` endpoints through the existing authenticated fetch/session boundary;
- render bounded outgoing and backlink facts with explicit loading, empty, failure, logout, and
  stale-request behavior while preserving text-only dynamic rendering and current privacy rules;
- add no client-side relationship parsing, resolution, ranking, filtering, persistence, or mutation;
- verify keyboard, focus, responsive layout, long Unicode paths/aliases/headings, reduced motion,
  browser security, and current dashboard regressions through focused tests and browser acceptance.

**Out of scope:** graph visualization, editing, file management, an Obsidian replacement, a second
relationship implementation, and any API or note mutation.

### VB-105 — Evaluate graph-aware retrieval signal — P1

**Status:** Completed on 2026-09-23. Evaluation evidence does not support a production ranking
change.

**Depends on:** VB-102 and the existing retrieval evaluation/benchmark infrastructure.

**Goal:** measure whether verified Obsidian relationships improve retrieval quality relative to the
accepted semantic/lexical baseline.

**Acceptance criteria**

- define sanitized relationship-aware cases, metrics, latency/cost observations, and before/after
  evidence using the existing deterministic evaluation and benchmark paths;
- preserve the current semantic/lexical baseline and compare any graph signal against it without
  changing production weights or thresholds during evaluation;
- reject a production graph signal when evidence does not demonstrate useful quality improvement;
- if evidence supports a later ranking change, document weighting, failure behavior, rebuild/index
  compatibility, and live-versus-derived-data implications as a separate implementation decision;
- use only verified resolved relationships and add no persistent graph database/index merely for
  the evaluation.

**Out of scope:** an implicit production ranking change, model/chunking changes, graph storage or
services, REST/MCP/dashboard changes, graph visualization, and note mutation.

**Evidence and decision**

- four sanitized relationship-intent cases compare the unchanged semantic/lexical baseline with an
  evaluation-only verified one-hop interleaving candidate;
- deterministic and real-model runs both moved every expected related note from absent in the top
  five to rank 2 (Hit@3 `0%` to `100%`, MRR `0` to `0.5`), while the accepted VB-024 baseline stays
  unchanged;
- the real-model Windows AMD64 run added `55.481 ms` mean live relationship cost to a `93.903 ms`
  mean baseline query on only 17 notes; the existing 1,000-note backlink measurement also warns
  against synchronous live-scan scaling;
- conclusion: **not supported for production ranking** because the narrow quality gain does not
  establish acceptable cost or representative general-query benefit. No production weight,
  threshold, API, storage, model, chunking, or index behavior changed.

### VB-106 — MCP write parity and first-class TrueNAS MCP configuration — P1

The original inventory below remains the legacy MCP contract. The owner-approved
[VB-159 amendment](#vb-159--mcp-quick-capture--p1) adds one tool in write-enabled named composition.

**Status:** Implemented on 2026-09-23 and published in `v1.3.0`. The then-inspected upstream TrueNAS package
`1.0.2` selects image `1.3.0`, but delivery of the first-class MCP form fields remains separate.

**Goal:** add default-off MCP create/append parity with the protected REST note API and expose all
supported MCP HTTP settings as first-class TrueNAS package fields.

**Acceptance criteria**

- keep the exact seven-tool MCP surface when `MCP_WRITE_ENABLED=false`, and add only `create_note`
  and `append_note` when it is `true`;
- reuse `VaultService` write behavior, safe MCP error mapping, and the existing post-commit targeted
  semantic reindex rule without rolling back authoritative Markdown on queue failure;
- use the live application indexer for Streamable HTTP and an owned, cleanly shut down targeted
  indexer for write-enabled stdio without an unnecessary full synchronization;
- expose safe default-off HTTP/write toggles and explicit non-wildcard Host/Origin allowlists in the
  checked-in TrueNAS form and map them to the existing container and Web Port;
- preserve Bearer rotation, rate limiting, Host/Origin enforcement, storage permissions, REST/API
  compatibility, and the external upstream catalog boundary.

**Out of scope:** delete, overwrite/edit-in-place, arbitrary file management, VB-034 backlink
insertion, graph ranking/storage, OAuth, unauthenticated MCP, a second port, Apps SDK UI, and
OpenAI-specific protocol behavior.

---

## Portable PKM model

### VB-110 — Define portable PKM document model / ADR — P1 ✅

**Status:** Complete. ADR 0005 is accepted, and VB-111 through VB-114 are implemented under their
authoritative contracts.

**Goal:** define a portable, bounded domain model for Markdown notes, metadata, headings, and
relationships without introducing a second authoritative store or changing current runtime
behavior.

**Acceptance criteria**

- accept `docs/adr/0005-portable-pkm-document-model.md` as the conceptual contract for VB-111
  through VB-114;
- retain the verified canonical vault-relative Markdown path as note identity and keep containment,
  symlink protection, note-size enforcement, and note reads owned by `VaultService`;
- define title precedence, ordered headings, aliases, tags, bounded portable frontmatter, and a
  normalized relationship occurrence that preserves source, written target, resolved/unresolved
  state, dialect, type, fragment, label, source order, and dialect-specific metadata;
- distinguish authoritative Markdown and metadata stored in it from live parsed domain values and
  rebuildable projections; do not require persistence or a public schema for every conceptual
  field;
- specify deterministic source ordering, occurrence-preserving duplicate behavior, explicit exact
  deduplication views, and conservative ambiguity handling that never guesses among paths, aliases,
  or targets;
- specify strict UTF-8 input and explicit document, frontmatter, scalar, container-depth, and item
  bounds for later parsing;
- define safe single-document YAML behavior for duplicate keys, malformed delimiters, anchors,
  aliases, custom tags, executable constructors, nested maps/lists, supported scalar types, and
  unknown safe keys;
- keep note content available when metadata is malformed or unsupported unless the existing
  document safety boundary rejects the note, and never alter authoritative Markdown on a parse
  failure;
- preserve current REST, MCP, CLI, dashboard, `VAULT_PATH`, resource URI, class-name, semantic
  index, and packaging contracts; do not cosmetically rename `VaultService` or introduce generic
  `DocumentService` / `KnowledgeSpace` runtime abstractions.

**Out of scope:** runtime Python or parser implementation; dependencies; REST, MCP, CLI, or
dashboard changes; database, semantic-index, or persistent-graph changes; production relationship
ranking; multiple knowledge spaces; VB-034 backlink insertion; TrueNAS packaging/lifecycle work;
release work; and authoritative task contracts or implementation for VB-111 through VB-114.

---

### VB-111 — Implement bounded YAML frontmatter parser — P1

**Status:** Completed on 2026-09-27. `FrontmatterParser` accepts only decoded Markdown, recognizes
the exact bounded envelope, and returns immutable `absent`, `valid`, or privacy-safe `invalid`
results. It uses PyYAML's event parser without object construction or implicit resolution, while
VaultBridge owns YAML 1.2 Core scalar resolution, feature rejection, duplicate detection, ordering,
and every ADR 0005 bound. No adapter, title, persistence, relationship, or write behavior changed.

**Goal:** add a small read-only domain parser for bounded, safe YAML frontmatter in Markdown content
already returned by `VaultService`, following ADR 0005 without changing any public behavior.

**Authoritative implementation contract**

- The parser accepts decoded Markdown content only. It never accepts, resolves, or reads a path;
  containment, symlink protection, Markdown validation, `max_note_bytes`, and UTF-8 decoding remain
  owned by `VaultService`.
- After an optional leading UTF-8 BOM, frontmatter exists only when the first line is exactly `---`.
  The first subsequent line exactly equal to `---` or `...` closes it; delimiter line endings may be
  LF or CRLF, and a closing delimiter may end at EOF. Any other text is ordinary Markdown. An exact
  opener with no exact closer inside the frontmatter byte limit is invalid frontmatter, not hidden
  Markdown.
- The complete envelope from the opening delimiter through the closing delimiter, including their
  line endings when present but excluding the optional preceding BOM, is at most `65,536` UTF-8
  bytes. The existing `VaultService.max_note_bytes` remains the whole-note limit. A
  scalar's source representation is at most `8,192` UTF-8 bytes; a string mapping key is at most
  `256` UTF-8 bytes; container depth is at most `8`, with the root mapping at depth `1`; and the
  aggregate number of mapping entries plus sequence items is at most `1,024`. Checks must not
  require alias expansion or another unbounded intermediate representation.
- Parse exactly one YAML document whose root is a mapping. Nested mappings and sequences are
  supported within the bounds, mapping and sequence order is preserved, and unknown safe keys are
  retained. Mapping keys must be strings. Values are limited to strings, null, booleans, integers,
  finite floating-point numbers, mappings, and sequences.
- Implicit values follow YAML 1.2 Core Schema exactly: `true`/`false` are booleans; `null`/`~` are
  null; `yes`, `no`, `on`, and `off` are strings; date-like plain scalars such as `2026-09-26` are
  strings; and `0123` never has YAML 1.1 octal meaning and, when resolved numerically, is decimal
  `123`. The implementation must configure or verify the selected parser against these cases and
  must not silently coerce incompatible types.
- Reject the entire block for invalid YAML, a non-mapping root, duplicate keys at any mapping depth,
  a second YAML document, anchors, aliases, merge keys, explicit or custom tags, unsafe/general
  object construction, non-string mapping keys, timestamps/dates, binary or set values,
  language-specific or otherwise unsupported values, non-finite floats, or any exceeded bound.
- Return one immutable/read-only domain result in exactly one state: `absent`; `valid`, including a
  valid empty mapping and its ordered bounded metadata; or `invalid`, with no metadata. These states
  remain distinct from an unavailable/rejected note at the existing `VaultService` boundary.
- An invalid result carries one bounded diagnostic with one of these stable reason codes:
  `malformed_envelope`, `invalid_yaml`, `non_mapping_root`, `duplicate_key`, `multiple_documents`,
  `disallowed_yaml_feature`, `non_string_key`, `unsupported_value`, `frontmatter_too_large`,
  `scalar_too_large`, `mapping_key_too_large`, `container_too_deep`, or `too_many_items`. It may also
  carry one-based line and column integers relative to the YAML payload when safely available. No
  diagnostic or log may include a metadata key/value, parser excerpt, YAML snippet, or note content.
- Invalid or absent frontmatter never makes an otherwise readable note unreadable. Parsing is
  deterministic and read-only: it never rewrites, repairs, truncates, normalizes, or otherwise
  modifies Markdown.

**Implementation and tests**

- Choose the smallest safe YAML dependency or parsing approach that satisfies this contract;
  dependency selection belongs to the implementation change and must follow repository dependency
  policy. Do not use an unsafe loader or general object constructor.
- Keep ownership in a focused parser and the minimum domain result types; do not add a generic
  metadata/document service or publish the parser through REST, MCP, CLI, or dashboard surfaces.
- Test every envelope rule, result state, rejection class, exact bound (including just-below/at/over
  cases), YAML 1.2 scalar case above, order preservation, and privacy-safe diagnostics. Tests must
  prove malformed metadata leaves the original decoded Markdown available and unchanged.

**Compatibility / explicit non-goals:** existing REST and operation IDs, MCP tools/resources, CLI,
dashboard, semantic search/ranking/model/chunking/index signature, duplicate candidates, title and
relationship behavior, SQLite/schema/persistence/cache/graph storage, authentication, note writes
and frontmatter editing, Docker/TrueNAS/release artifacts, and all public schemas remain unchanged.
VB-111 does not implement alias/tag projection (VB-112), standard Markdown relationship parsing
(VB-113), the normalized relationship view (VB-114), multiple knowledge spaces, or any new endpoint,
response field, tool, resource, or UI capability.

---

### VB-112 — Implement portable aliases and tags projection — P1 ✅

**Status:** Completed on 2026-09-27. `project_portable_fields` derives independent immutable alias
and tag results from valid VB-111 metadata, with exact occurrence ordering, field-local bounds, and
bounded privacy-safe diagnostics. It does not change title, relationship, adapter, persistence,
semantic, write, or deployment behavior.

**Goal:** add the smallest immutable, read-only domain projection for portable `aliases` and `tags`
from the already-valid generic metadata produced by VB-111, following ADR 0005 without changing
canonical identity, title selection, relationships, public behavior, persistence, or Markdown.

**Authoritative implementation contract**

- Consume only a VB-111 `FrontmatterResult` in the `valid` state and read only the top-level keys
  exactly named `aliases` and `tags`. Do not parse YAML again or create a second metadata parser.
  Absent or invalid frontmatter produces no portable-fields projection and must not be
  reinterpreted as two valid empty fields. Within valid frontmatter, a missing key is the distinct
  `absent` state for that field.
- Represent each field independently with an immutable/read-only `absent`, `valid`, or `invalid`
  result. A valid result carries its ordered usable occurrences and any empty-value diagnostics; an
  invalid result carries no occurrences. Invalid `aliases` must not affect `tags`, invalid `tags`
  must not affect `aliases`, and neither can change the valid VB-111 frontmatter result or its
  generic metadata mapping.
- A present field accepts exactly one string or the VB-111 sequence representation containing only
  strings. A scalar string is one source value at source index `0`; sequence indexes are the source
  indexes. An empty sequence is valid with zero occurrences. A non-string scalar produces an
  invalid field, and any non-string sequence member produces an invalid field. Numbers, booleans,
  null, mappings, nested sequences, and other containers are never coerced to strings.
- Count source values before empty-value omission: the scalar form has count `1`, and the sequence
  form has its original length. Counts `255` and `256` are within the field limit; count `257` is
  over the limit and makes only that portable field invalid. More generally, every count from `0`
  through `256` passes the count check and any count greater than `256` is invalid.
- After type and count validation, use Python `str.strip()` only to decide whether each source
  string is empty. An empty or whitespace-only value is omitted from occurrences and produces an
  `empty_value` diagnostic without invalidating the otherwise well-typed field. A field containing
  only such values is therefore `valid`, with zero occurrences and diagnostics. For every usable
  value, `len(value.encode("utf-8"))` of `1,023` or `1,024` bytes is accepted and `1,025` bytes is
  over the limit; more generally, at most `1,024` UTF-8 bytes is accepted and any larger usable
  value makes only that portable field invalid. Empty-value classification occurs before this
  usable-value size check.
- Preserve every usable string exactly as held in VB-111 metadata, including surrounding
  whitespace, case, Unicode code points, and a written leading `#`. Preserve source order and
  repeated values in the primary occurrence view; do not silently deduplicate. The projection must
  never rewrite or mutate the generic metadata mapping, its nested values, or source Markdown.
- Do not add case folding, Unicode compatibility normalization, hierarchy expansion, or automatic
  `#` insertion/removal. A convenience set-like view is not required. If a future implementation
  includes one in this task, it must trim surrounding whitespace for exact comparison only, retain
  the first occurrence, and otherwise preserve these same non-normalizing rules.

**Diagnostics and deterministic validation**

- A portable-field diagnostic has only a stable reason, the allowlisted field name (`aliases` or
  `tags`), and an optional zero-based source index. The complete reason vocabulary is
  `field_type`, `member_type`, `source_value_count`, `value_size`, and `empty_value`. It contains no
  source value, metadata content, free-form parser text, or runtime type representation.
- Validate in this order: accepted outer field form; source-value count; member types in ascending
  source-index order; usable-value byte sizes in ascending source-index order; then construct the
  occurrence output and empty-value diagnostics. `field_type` and `source_value_count` have no
  source index; `member_type`, `value_size`, and `empty_value` identify the relevant source index.
- An invalid field exposes exactly one diagnostic for the first failure under that order. An absent
  field has no diagnostics. A valid field exposes one `empty_value` diagnostic for each omitted
  source occurrence, in source order, so diagnostics are bounded to at most `256` per valid field.
  Diagnostic objects and collections are immutable/read-only and must never include the offending
  alias or tag text.

**Alias and tag semantics**

- Aliases are portable lookup candidates only. They never become canonical note identity, override
  the verified canonical vault-relative path, change title behavior, resolve or select a note, or
  alter relationship resolution in VB-112. Any future alias lookup with zero or multiple live
  canonical-path candidates remains unresolved; alias resolution/search requires a separately
  authorized task.
- Tags come only from the valid top-level frontmatter `tags` field under the rules above. VB-112
  adds no inline Markdown `#tag` parsing, nested or hierarchical expansion, leading-`#`
  normalization, case normalization, or tag search/filter/query behavior.

**Implementation and future tests**

- Extend the VB-111 frontmatter/domain layer with only the minimum projection and immutable result
  types needed to own these invariants. Do not duplicate its parser or move filesystem, containment,
  decoding, generic metadata, title, relationship, adapter, or persistence ownership into this
  projection.
- Add focused tests for absent fields and absent/invalid frontmatter; scalar and sequence forms;
  field independence; non-string scalars and members, including mappings and nested sequences;
  empty and whitespace-only values, including an all-empty valid field; ordering and duplicates;
  source counts `255`/`256`/`257`; usable sizes `1,023`/`1,024`/`1,025` UTF-8 bytes with ASCII and
  multibyte strings; exact value preservation without coercion, case folding, Unicode
  normalization, hierarchy expansion, or `#` changes; unchanged generic metadata; and diagnostic
  reason, ordering, cardinality, immutability, and privacy bounds.
- Regression tests must prove existing title, REST, MCP, CLI, dashboard, semantic, relationship,
  persistence, and write behavior remains unchanged.

**Compatibility / explicit non-goals:** VB-112 adds no alias resolution; title projection or title
behavior change; tag search/filter/query behavior; inline Markdown tags; standard Markdown links
(VB-113); normalized relationships (VB-114); REST endpoint, operation ID, request/response schema,
MCP tool/resource, CLI, or dashboard change; SQLite/schema/persistence/cache/index change; semantic
ranking, embedding, model, chunking, or index-signature change; note write or frontmatter editing;
multiple knowledge spaces; dependency, Docker, TrueNAS, packaging, publication, or release change.
Existing public and deployment behavior remains unchanged.

---

### VB-113 — Implement contained standard Markdown note relationships — P1 ✅

**Status:** Completed on 2026-09-27. `MarkdownLinkResolver` provides bounded inline note-link
parsing and source-relative resolution through `VaultService`; additive `RelationshipService`
methods derive outgoing Markdown relationships and verified backlinks without changing existing
wikilink-backed adapters. Focused and full non-E2E validation pass. VB-114 later added the shared
normalized domain view without changing these dialect-specific methods.

**Goal:** add a bounded parser/resolver for inline standard Markdown links that target contained
Markdown notes, plus domain-only outgoing/backlink derivation through `RelationshipService`.
Standard Markdown links are supported alongside existing Obsidian wikilinks and do not replace or
reinterpret VB-100 through VB-104 behavior. REST, MCP, CLI, and dashboard relationship behavior
remain unchanged until a later task deliberately adopts a normalized multi-dialect view.

**Supported Markdown-link profile**

- Parse decoded Markdown in source order for `[Label](Note.md)`, `[Label](Folder/Note.md)`,
  `[Label](../Note.md)`, `[Label](Note.md#Heading)`, `[Label](<My Note.md>)`, and
  `[Label](<Folder/My Note.md#Heading>)`, including raw Unicode labels, paths, and fragments.
- This is deliberately not a full CommonMark parser. Support inline links only. Ignore image,
  reference-style, autolink, HTML-link, footnote, and wiki syntax; ignore links inside fenced code
  and inline code spans; preserve duplicate valid occurrences.
- Optional link titles such as `[Label](Note.md "Title")` are unsupported and must not become part
  of a filename. Non-angle destinations containing unescaped whitespace are unsupported, while
  angle-bracket destinations may contain spaces. Ignore malformed, incomplete, or NUL-containing
  syntax.
- Do not percent-decode or perform URI normalization. `%xx` remains literal source text.
- Preserve the written destination/path, optional written fragment after the first `#`, written
  label, optional verified canonical `resolved_path`, result order, and duplicates in the smallest
  immutable occurrence type. Do not case-fold, slugify, Unicode-normalize, title-resolve,
  alias-resolve, or rewrite these values.
- VB-114 owns the future shared `RelationshipOccurrence` shape. VB-113 must not replace existing
  wikilink types with that future model.

**Note-target classification and resolution**

- A candidate must have a non-empty local path portion ending in `.md`; a fragment may follow the
  path after the first `#`. Empty paths and fragment-only targets are not candidates.
- Exclude `http:`, `https:`, `mailto:`, all other URI schemes, `//host/...`, absolute POSIX paths,
  Windows drive/UNC paths, and non-Markdown destinations.
- Keep syntactically valid local `.md` targets as unresolved relationships when the destination is
  missing, escapes containment, is a directory, is an external/broken symlink, or fails exact-path
  verification.
- Resolve standard Markdown paths relative to the directory of the verified canonical source note:
  `Folder/Source.md` plus `Sibling.md` targets `Folder/Sibling.md`, and `../Root.md` targets
  `Root.md` only when it remains contained. Do not use wikilink global filename lookup.
- `VaultService` remains the sole owner of canonical path identity, containment, exact spelling,
  file/type checks, and symlink safety. Safe internal symlinks use existing canonical behavior;
  external and broken symlinks remain unresolved.
- Fragments are occurrence metadata only. Do not verify heading existence or implement fragment
  slug rules. Do not use VB-112 aliases, titles, tags, frontmatter mutation, or metadata heuristics
  for target resolution.

**RelationshipService integration**

- Add only additive domain methods for outgoing standard Markdown note-link relationships from one
  verified source and backlinks to one verified target. Existing public wikilink-backed
  `outgoing_relationships()` and `backlinks()` remain unchanged.
- Source reads and target verification go through `VaultService`; results are immutable and
  deterministic. Outgoing occurrences preserve source order and duplicates. Backlink sources use
  deterministic canonical enumeration.
- Include a backlink only when the occurrence's verified canonical `resolved_path` equals the
  requested canonical target, never by raw-text matching. Deduplicate stably only exact identical
  source + written destination + fragment + label occurrences.
- Keep parsing and relationship derivation read-only and deterministic. Use bounded scanning rather
  than catastrophic/backtracking regular expressions; do not read host files in the parser,
  perform network access, decode percent escapes, guess malformed syntax, or select ambiguous
  targets.

**Required tests**

- Parsing covers root/folder/parent-relative links, fragments, angle destinations with spaces,
  Unicode, duplicates/order, fenced and inline code exclusion, images and excluded syntaxes,
  optional titles, malformed/incomplete/NUL input, external/network/absolute targets, and
  non-Markdown destinations.
- Resolution covers source-relative siblings, contained parent traversal, vault escape, exact case,
  missing and directory targets, supported internal symlinks, external/broken symlinks, unverified
  fragments, literal percent escapes, and absence of alias/title fallback.
- Relationship tests cover VaultService-owned reads, resolved/unresolved output, duplicate/order
  preservation, canonical-only backlink inclusion, deterministic backlink order and deduplication,
  and unchanged existing wikilink relationships.
- Regression verification must keep existing REST/OpenAPI operation IDs and responses, MCP tools
  and resources, CLI/dashboard behavior, VB-111/VB-112 behavior, semantic/index/persistence
  behavior, and writes unchanged.

**Compatibility / explicit non-goals:** no shared normalized multi-dialect relationship view
(VB-114); public REST/MCP/CLI/dashboard exposure of Markdown-link relationships; alias/title target
resolution; reference links or full CommonMark; percent-decoded paths; fragment heading validation;
relationship persistence or graph/index storage; semantic ranking; writes/backlink insertion;
multiple knowledge spaces; dependency, Docker, TrueNAS, packaging, publication, or release work.

---

### VB-114 — Implement normalized multi-dialect relationship view — P1

**Status:** Completed on 2026-09-27. `RelationshipOccurrence` and additive `RelationshipService`
methods now normalize both existing dialects with true mixed source order and explicit bounded
resolution reasons. `VaultService` owns typed containment/path classification, legacy and public
adapters remain unchanged, and focused/full non-E2E plus real-symlink WSL validation pass.

**Goal:** normalize the already-supported Obsidian wikilink and standard Markdown-link dialects
into one immutable, live-derived domain view. Markdown remains authoritative, canonical
vault-relative path remains note identity, `VaultService` retains filesystem-safety ownership, and
`RelationshipService` owns relationship-domain composition.

**Normalized occurrence**

- Add one immutable occurrence type containing `source_path`, `written_target`, optional verified
  canonical `resolved_path`, explicit `resolution`, `origin`, `relationship_type`, optional
  `fragment`, optional `label`, zero-based cross-dialect `source_order`, and immutable bounded
  `origin_metadata`.
- `resolution` must distinguish at least `resolved`, `missing`, `ambiguous`, and `unsafe` without
  exposing absolute host paths, exception strings, symlink destinations, metadata content, or
  other private filesystem details. `ambiguous` applies only when current unqualified wikilink
  exact-name semantics find multiple valid candidates. `unsafe` covers traversal, absolute,
  external or broken symlink, out-of-vault, and other security-invalid targets. A safe supported
  local target without one exact live Markdown note is `missing`.
- `origin` is exactly `obsidian_wikilink` or `markdown_link`, and is part of relationship identity.
  `relationship_type` is exactly `note_link`. Keep `origin_metadata` minimal and use one shared
  immutable empty representation when no additional dialect-specific fact is required.
- Preserve duplicates and raw Unicode. Do not case-fold, normalize, slugify, or rewrite written
  target, fragment, or label values.

**Dialect mapping and source order**

- Wikilinks map `Wikilink.target`, `heading`, `alias`, and `resolved_path` to `written_target`,
  `fragment`, `label`, and `resolved_path`, with origin `obsidian_wikilink`.
- Standard Markdown links map `MarkdownLink.destination`, `fragment`, `label`, and `resolved_path`
  to the corresponding normalized fields, with origin `markdown_link`.
- Preserve true document order across both dialects, including alternating and same-line
  occurrences; do not concatenate all wikilinks before all Markdown links. Assign contiguous
  zero-based `source_order` across the combined supported occurrences.
- Reuse the existing dialect parsers. If merging requires source positions, add only the smallest
  internal immutable fact without changing existing semantic equality or public compatibility. Do
  not add a third parser.
- Preserve current wikilink global exact-name/ambiguity semantics and current Markdown-link
  source-relative exact-path semantics. Unsupported or malformed syntax remains excluded by its
  owning parser and does not become a normalized error occurrence.

**Resolution and ownership**

- `VaultService` remains the sole owner of containment, exact-path verification, canonicalization,
  Markdown file/type checks, and symlink safety. If explicit classification is needed, add only a
  small internal typed verification result/helper there and reuse it from both dialect resolvers.
- Safe internal symlinks resolve to the canonical contained target. External and broken symlinks
  are unsafe. Do not infer filesystem reasons from host exceptions in parsers.
- Do not use aliases, titles, tags, heading existence, frontmatter mutation, or metadata heuristics
  for resolution.

**RelationshipService integration**

- Add additive methods for normalized outgoing relationships from one verified source note and
  normalized backlinks to one verified target note. Existing `outgoing_relationships()`,
  `backlinks()`, `outgoing_markdown_relationships()`, and `markdown_backlinks()` outputs and
  behavior remain unchanged.
- Outgoing normalization reads the source through `VaultService`, derives both dialects from the
  same content snapshot, parses each dialect at most once, preserves duplicates, and returns one
  immutable tuple in true source order.
- Normalized backlinks verify the requested target through `VaultService`, enumerate source notes
  in deterministic canonical order, derive normalized outgoing occurrences from each source
  snapshot, and include only occurrences whose verified `resolved_path` equals the requested
  canonical target. Raw-text or unresolved matches never count.
- Backlink order is deterministic source-note order followed by source occurrence order. Stable
  deduplication removes only exact duplicate normalized occurrences. Wikilink and Markdown-link
  occurrences that resolve to the same note remain distinct because origin is part of identity.
- The normalized view is derived live from current Markdown. Add no persistence, cache, graph or
  relationship index, and perform no extra full-vault scan beyond the normalized backlink operation.

**Required tests**

- Cover exact field mapping for both dialects; resolved, missing, ambiguous, and unsafe outcomes;
  fragments, labels, and Unicode; immutable result/model/origin metadata; no alias/title/tag
  lookup; safe internal symlinks; and external/broken symlinks without host-detail leakage.
- Cover alternating dialects, multiple same-line and multi-line occurrences, duplicates,
  deterministic repeated runs, and contiguous true cross-dialect source order.
- Cover normalized backlinks from both dialects, both origins from one source, verified-path-only
  inclusion, deterministic source/path ordering, exact deduplication, and preserved source order.
- Prove existing wikilink, Markdown-link, legacy relationship, REST/OpenAPI, MCP, CLI, dashboard,
  VB-111, VB-112, semantic/index/persistence, and write behavior remains unchanged.

**Compatibility / explicit non-goals:** no REST/OpenAPI endpoint, operation ID, schema, MCP tool or
resource, CLI, or dashboard exposure; no alias/title resolution, tag relationships, heading
validation, persistence/cache/graph storage, semantic ranking/index-signature changes, note writes
or backlink insertion, multiple knowledge spaces, dependency, Docker, TrueNAS, packaging,
publication, or release work. VB-114 does not implement Milestone 13, VB-120, or any later task.

---

## Knowledge Query Layer

### VB-120 — Define bounded Knowledge Query capability / ADR — P1 ✅

**Status:** Completed on 2026-09-27. ADR 0006 is accepted as the authoritative domain contract for
bounded composition of live literal, path, portable-tag, frontmatter, normalized-relationship, and
existing semantic-search constraints. No runtime query engine, public adapter, persistence, ranking,
index-signature, dependency, infrastructure, or write behavior was added.

**Goal:** define one finite, client-agnostic Knowledge Query domain capability over the owners
established by ADR 0005 and VB-111 through VB-114. Markdown remains authoritative; every parsed,
relationship, semantic, cache, and query projection remains derived and rebuildable.

**Acceptance criteria**

- accept `docs/adr/0006-bounded-knowledge-query-capability.md` as the semantic contract for a future
  VB-121 runtime task;
- preserve `VaultService` ownership of containment, exact spelling, verified canonical
  vault-relative paths, safe reads, note bounds, and symlink handling; preserve the existing
  frontmatter/portable-field layer as metadata owner, `RelationshipService` as normalized
  relationship owner, and `SemanticSearchService` as semantic availability/ranking owner;
- define one conceptual immutable request with optional semantic text, optional exact literal text,
  recursive folder scope, a bounded exact-path tuple, required portable tags, bounded top-level
  metadata predicates, bounded normalized relationship predicates, and a visible result limit;
- define one conceptual immutable result containing ordered verified canonical paths, existing
  semantic score evidence only in semantic mode, deterministic ordering mode, and a bounded
  semantic-index-basis fact that does not claim freshness;
- allow text-free queries only when at least one structural or metadata constraint exists; reject an
  empty effective request and compose all constraints with AND except the bounded path tuple and
  optional relationship-origin choice defined by ADR 0006;
- define literal text as an exact case-sensitive Unicode substring live-content filter, never a
  ranking signal, regex, glob, normalization, or token language;
- define segment-aware recursive folder scope and exact canonical Markdown path identity through
  `VaultService`; unsafe scopes fail safely, while safely missing scopes match nothing;
- define tag matching from valid VB-112 tags after surrounding-whitespace trimming, with exact
  case-sensitive/non-normalized Unicode, literal `#`, stable duplicate handling, and no alias/title
  resolution;
- limit metadata to exact top-level keys and the finite `exists`, `equals`, `not_equals`, and
  `sequence_contains` operators over exact portable scalar types; absent/invalid frontmatter,
  nested traversal, coercion, recursive sequence search, and arbitrary YAML paths do not match;
- limit relationship predicates to resolved normalized `note_link` occurrences, canonical
  `other_path`, incoming/outgoing direction, and optional exact origin; unresolved relationships,
  written targets, fragments, labels, source order, and origin metadata are not queryable;
- require live path/content/metadata/tag/relationship constraints to establish eligibility before
  semantic selection; preserve the current semantic threshold, hybrid weights, relative floor,
  per-note aggregation, scores, tie-breaks, model, chunking, embedding input, and index signature;
- use `(path.casefold(), path)` ordering without semantic text and the existing semantic score chain
  plus canonical path with semantic text;
- define conservative non-atomic consistency: current Markdown owns live facts; compatible previous
  semantic data may remain searchable during refresh or after failure; stale deleted/unsafe notes
  are excluded; unindexed live notes cannot appear in semantic mode; unreadable/racing notes are
  omitted without unbounded retries or private diagnostics;
- fail a semantic request explicitly when no compatible searchable semantic index exists rather
  than silently changing query mode; keep non-semantic queries independent of index availability;
- enforce ADR 0006's exact request bounds: default/max visible limit `20`/`100`, `64` path scopes,
  `16` tags, `16` metadata predicates, `16` relationship predicates, bounded text/key/path/value
  sizes, signed-64-bit/finite-binary64 numeric request values, and at most
  `min(500, max(limit * 5, limit))` post-eligibility semantic candidates;
- reject arbitrary SQL/FTS, host-path predicates/globs/regex, YAML-path/JMESPath/JSONPath-style
  execution, user expressions, recursive boolean DSLs, and adapter-specific query semantics;
- require privacy-safe reason codes/aggregates that expose no absolute host path, symlink target,
  exception string, query or metadata value, note content, SQL, embedding, or storage detail;
- keep any later measured query projection derived, fingerprinted, compatibility/invalidation
  governed, and rebuildable from Markdown; authorize no projection or persistence in VB-120;
- require a separately accepted VB-121 BACKLOG contract and evaluation covering semantic, literal,
  scope, tag, metadata, relationship, mixed, failure, ordering, race, stale-index, English/Slovak,
  and bounds cases plus no regression of the accepted VB-022/VB-024 retrieval baseline.

**Compatibility / explicit non-goals:** VB-120 is documentation and architecture only. It adds no
runtime `KnowledgeQueryService` or query engine and does not implement VB-121 or VB-122. No
REST/OpenAPI endpoint, schema, or operation ID; MCP tool/resource; CLI command; dashboard behavior;
public JSON schema; dependency; database/schema/cache/index/graph/vector store; Redis, Celery, Qdrant,
background worker, or external service; ranking/model/chunking/index-signature change; metadata or
relationship persistence; note write; alias/title resolution; Docker/TrueNAS/package/release change;
multiple knowledge spaces; or Milestone 14+ work is authorized.

---

### VB-121 — Implement bounded Knowledge Query runtime and evaluation — P1

**Status:** Completed on 2026-09-28. The immutable domain runtime implements ADR 0006 through the
existing vault, frontmatter, relationship, and semantic owners. Focused owner/compatibility tests,
the unchanged 13-case retrieval baseline, full non-E2E tests, and real-symlink WSL validation pass.
No public adapter, persistence, dependency, write, or VB-122 behavior was added.

**Goal:** add one immutable, bounded, client-agnostic runtime capability that composes current live
Markdown facts from `VaultService`, VB-111/VB-112 metadata and portable tags, VB-114 normalized
relationships, and the existing `SemanticSearchService` ranking contract. Markdown remains
authoritative and semantic SQLite data remains derived and rebuildable.

**Domain boundary and safe failures**

- Add the smallest domain module, normally `app/services/knowledge_query.py`, with frozen request,
  predicate, match, and result values. `KnowledgeQuery` contains optional non-empty
  `semantic_text`, `literal_text`, and vault-relative `folder`; ordered bounded tuples of exact
  Markdown `paths`, required portable `tags`, `MetadataPredicate`, and `RelationshipPredicate`;
  and a positive visible `limit` defaulting to `20`.
- `MetadataPredicate` contains an exact top-level key, one of `exists`, `equals`, `not_equals`, or
  `sequence_contains`, and a value representation that distinguishes omission from supplied YAML
  null. `RelationshipPredicate` contains `outgoing` or `incoming`, an exact Markdown `other_path`,
  and optional `obsidian_wikilink` or `markdown_link` origin.
- `KnowledgeQueryResult` contains an immutable ordered tuple of `KnowledgeQueryMatch`, ordering
  `semantic` or `canonical_path`, and semantic-index basis `none`, `compatible_ready`,
  `compatible_previous_refresh`, or `compatible_previous_error`. A match exposes only verified
  canonical path and, in semantic mode, the existing final, semantic, and lexical scores.
- Use domain types, not Pydantic HTTP schemas. Expose bounded expected failure categories for
  `invalid_request`, `unsafe_scope`, and `semantic_unavailable`. Their messages, reprs, and logs
  must not expose host paths, symlink destinations, exception strings, query/literal text, tag or
  metadata values, note content, SQL, embeddings, or storage details. Programming errors are not
  converted into expected failures.

**Validation and exact bounds**

- Validate cheap shape, cardinality, UTF-8, and numeric constraints before vault enumeration,
  reads, relationship parsing, or embedding. Cardinality is checked before stable deduplication.
- Enforce visible limit default/max `20`/`100`; at most `64` paths and `16` each of tags, metadata
  predicates, and relationship predicates; semantic/literal text at most `4,096`/`8,192` UTF-8
  bytes; folder/path/relationship path at most `1,024`; metadata key at most `256`; and tag or
  string predicate value at most `1,024` UTF-8 bytes. Integer request values are signed 64-bit;
  float request values are finite IEEE-754 binary64.
- Reject non-positive or excessive limits; supplied empty text/folder; empty-after-trim tags; an
  empty effective query; unknown operators, directions, or origins; `exists` with a value; another
  metadata operator without a value; unsupported metadata types/containers; non-finite floats;
  out-of-range ints; and over-bound values. Do not coerce or stringify. Semantic/literal whitespace
  is content and is not trimmed.

**Scope and one-read live evaluation**

- Start with one deterministic live Markdown enumeration. `VaultService` remains sole owner of
  containment, traversal/absolute-path rejection, exact spelling, canonical vault-relative
  Markdown identity, safe reads, size/UTF-8 bounds, and symlink safety. Add only a minimal typed
  folder classifier if needed.
- Folder scope is recursive and segment-aware. A safely missing folder yields no matches; an
  unsafe, escaping, invalid, or broken-symlink folder fails with `unsafe_scope`; discovered spelling
  is exact; omission means vault root. Each `paths` entry is an exact Markdown identity OR choice:
  safely missing branches match nothing, unsafe paths fail the whole request, valid duplicates are
  stably deduplicated, and folder plus paths intersect. No alias/title/filename heuristic, glob,
  regex, or case-insensitive lookup is permitted.
- For each cheap-scope survivor, verify/read once through `VaultService`; reuse that content for
  literal, one frontmatter parse, VB-112 tag projection, metadata, and outgoing normalized
  relationship evaluation. A racing, missing, unsafe, unreadable, oversized, or invalid-UTF-8
  candidate is conservatively omitted without retry. Verify the canonical path again before final
  inclusion and omit stale/deleted/unsafe notes.

**Live predicates**

- Literal text is an exact case-sensitive Unicode code-point substring over complete decoded
  Markdown, including frontmatter source. It is filter-only: no case folding, normalization,
  regex/glob, tokenization, stemming, rendering, or ranking effect.
- Tags come only from `project_portable_fields(FrontmatterParser.parse(content)).tags`. All are
  required. Trim request tags and stored occurrences for exact case-sensitive/non-normalized
  comparison; `#` is literal. Stable-deduplicate request tags after trim and after cardinality
  validation. Invalid, absent, or unusable tags do not match; aliases/titles are not consulted.
- Metadata uses only the valid VB-111 top-level mapping. `exists` requires the exact key regardless
  of portable value shape. `equals` requires the same exact portable scalar type and value.
  `not_equals` additionally requires the stored scalar to be present and unequal. `sequence_contains`
  requires one immediate scalar member of the same exact type and value. Keys are exact and never
  nested paths; strings are not trimmed/normalized; bool differs from int and int from float;
  mappings and nested sequences support only `exists`; all predicates compose with AND; absent or
  invalid frontmatter matches none. Generic `title`, `aliases`, and `tags` keys retain these generic
  semantics rather than invoking projections.
- Relationship predicates use only resolved VB-114 `note_link` occurrences with verified canonical
  `resolved_path`. Validate each unique fixed `other_path` once: safely missing means that predicate
  matches none, unsafe fails the request, valid paths use canonical identity. Outgoing matches one
  candidate occurrence resolving to `other_path`; incoming matches an occurrence from `other_path`
  resolving to the candidate; optional origin is exact. Written target, fragment, label, order,
  origin metadata, and unresolved reason are not queryable.
- Incoming evaluation must read/derive each unique valid `other_path` once and reuse its target set;
  it must not call `normalized_backlinks()` per candidate. Add only minimal additive
  `RelationshipService` helpers to derive normalized relationships from verified content and reuse
  one immutable query-level wikilink resolution snapshot. Existing relationship behavior remains
  unchanged.

**Composition, semantic integration, ordering, and consistency**

- All constraints compose with AND except the path tuple OR and an omitted relationship origin
  accepting either supported origin. Both text modes may coexist. Text-free queries require at
  least one folder, path, tag, metadata, or relationship constraint. Do not add generic NOT/OR
  groups, expressions, SQL/FTS passthrough, regex/glob, nested paths, or user functions.
- With semantic text, every live constraint establishes the finite eligible canonical-path set
  before semantic chunk scoring, aggregation, ranking, and truncation. Extend
  `SemanticSearchService` additively to rank a caller-supplied eligible set. Existing `search()`
  behavior when no such set is supplied remains exact: query embedding, minimum score, lexical
  scoring, hybrid weights, best-chunk selection, relative floor, tie breaks, model, chunking,
  embedding input, signature, and persistence do not change.
- Request at most `min(500, max(limit * 5, limit))` post-eligibility semantic candidates, consume
  once, and return at most `limit` after final live verification; never widen/retry. An eligible live
  note absent from the compatible index cannot appear.
- Add/reuse a semantic-owned query-basis helper reflecting the existing lifecycle. No searchable
  compatible index fails as `semantic_unavailable`; do not fall back. Report ready, usable previous
  index during refresh, or usable previous index after error as the corresponding basis. Nonsemantic
  queries require no index and report `none`.
- Nonsemantic results sort exactly by `(path.casefold(), path)` and omit scores. Semantic results
  preserve existing semantic order and score evidence. No snippets, headings, content, tags,
  metadata, or relationships appear in results.
- Preserve conservative non-atomic semantics: one deterministic live enumeration starts the query;
  live Markdown owns live predicates; compatible semantic facts may be older; stale indexed paths
  are excluded; new unindexed live notes cannot appear in semantic mode; current live filters may
  combine with an older compatible score; races may return fewer than the limit; no vault-wide
  snapshot or unbounded retry is claimed; cached metadata never substitutes for a failed live read.

**Performance, tests, and compatibility**

- Keep the live-derived implementation bounded: enumerate candidate paths once; parse a candidate's
  frontmatter once; reuse candidate content; do not perform a full-vault backlink scan per candidate;
  validate fixed relationship sources once; and reuse one query-level resolution snapshot. Add no
  persistence, cache, metadata/relationship/query index, graph/vector store, or dependency.
- Focused tests cover immutable types and omitted/null distinction; every bound and invalid shape;
  root/folder/path scope, exact spelling and symlink safety; deterministic ordering; literal, tag,
  metadata, outgoing/incoming relationship semantics and bounded work; semantic-only and mixed
  queries, pre-ranking eligibility, unchanged thresholds/floor/ties, candidate window, stale/current
  combinations and all basis states; races, safe per-note omission, retries, and diagnostic privacy.
  Use only fake/local deterministic embedders. Run `tests/eval` and preserve all 13 accepted
  VB-022/VB-024 baseline cases. Real-symlink behavior requires WSL validation.
- Preserve all existing semantic callers/ranking/index behavior; VaultService reads/writes;
  VB-111/VB-112; wikilink/Markdown parsers and all existing relationship methods; REST/OpenAPI paths,
  schemas and operation IDs; MCP, CLI, dashboard, writes/reindex, Docker/TrueNAS/package/publication.
  No migration.

**Explicit non-goals:** no VB-122 adapter adoption; REST/OpenAPI, MCP, CLI, or dashboard query
surface; persistence/cache/query/metadata/relationship index; graph/vector database, Redis, Celery,
Qdrant, worker, or dependency; arbitrary query language; nested metadata; title/alias/time/heading or
unresolved/fragment/label predicates; semantic ranking changes; writes; multiple knowledge spaces;
or Milestone 14+ work.

---

### VB-122 — Expose bounded Knowledge Query through the CLI — P1 ✅

**Status:** Completed on 2026-09-28. One read-only `query` command exposes the accepted bounded
subset through `KnowledgeQueryService` without duplicating domain semantics.

**Accepted surface and behavior**

- Accept optional `--semantic-text`, `--literal-text`, and `--folder`; repeatable exact `--path` and
  required `--tag`; and `--limit`, with the domain default of `20`.
- Construct the existing vault, relationship, and semantic owners and pass one immutable
  `KnowledgeQuery` directly to `KnowledgeQueryService`. Domain validation, filtering, ordering,
  semantic availability, ranking, live verification, and bounds remain owned by VB-121.
- Print only deterministic canonical vault-relative paths, result ordering, compatible semantic
  index basis, and the existing final/semantic/lexical scores when present. Never print query text,
  note content, snippets, metadata, relationships, exception details, host paths, or credentials.
- Preserve the expected `invalid_request`, `unsafe_scope`, and `semantic_unavailable` categories as
  privacy-safe operational exit `1`; unexpected configuration/programming failures remain exit `2`.
- The command is read-only: it performs no implicit synchronization or rebuild and changes neither
  Markdown nor semantic persistence.

**Explicit non-goals:** no REST/OpenAPI, MCP, dashboard, persistence, dependency, write, semantic
ranking, index compatibility, metadata parsing, relationship, Docker/TrueNAS, or release change.

---

## Knowledge Capture / Portable Memory

### VB-130 — Define Knowledge Capture and provenance model / ADR — P1 ✅

**Status:** Completed as design-only work on 2026-09-28. ADR 0007 is accepted as the
authoritative domain contract. VB-131 subsequently implemented capture runtime and one CLI adapter;
VB-130 itself added neither.

**Goal:** define bounded, inspectable capture into portable Markdown, with provenance and an
explicit human/operator decision before captured material becomes promoted knowledge. Keep the
Markdown bytes and safe portable metadata authoritative under ADR 0005.

**Acceptance criteria**

- accept `docs/adr/0007-knowledge-capture-and-provenance.md` as the conceptual capture,
  provenance, intake-state, review, and promotion contract for separately scoped VB-131/VB-132;
- distinguish an inbox/draft Markdown capture artifact from a reviewed destination note: both are
  authoritative files, but intake is not implicitly promoted or included as curated knowledge;
- define source/provenance, capture event time, optional portable tags and capture type, including
  absent/unknown versus asserted facts, safe scalar types, bounds, and preservation in Markdown;
- require one explicit human/operator choice of create or append and its destination for each
  promotion; related/duplicate evidence is advisory and cannot choose a target, merge, rewrite,
  rename, delete, or silently discard a capture;
- reuse `VaultService` containment, size, UTF-8, create/append compatibility, and post-commit
  indexing boundaries conceptually; do not claim its current create/append checks are atomic under
  cooperating writers or retries; require separately contracted VB-131/VB-132 write protection that
  preserves non-overwriting create, idempotent append, contained Markdown-only writes, and existing
  caller behavior; state where existing methods do not yet implement arbitrary capture provenance;
- define deterministic validation/conflict/failure outcomes, privacy-safe diagnostics, bounded
  duplicate/related interaction, and ownership of metadata, relationships, query, and writes;
- keep VB-131 limited to its separately contracted portable inbox/draft capture capability and
  VB-132 limited to a separately contracted explicit review/promotion capability. This design
  task itself implemented neither capability or public adapter.

**Compatibility / explicit non-goals:** documentation and architecture only. No runtime capture,
REST/OpenAPI, MCP, CLI, dashboard, persistence/database/cache/index, dependency, automatic
promotion/merge/rewrite/rename/delete, silent chat-history ingestion, mandatory LLM/cloud/embedding
provider/external service, or change to current `create_note`/`append_note` behavior. No release or
deployment change.

---

### VB-131 — Portable inbox/draft capture — P1 ✅

**Status:** Implemented and merged as `c61d7c6` (PR #107). The capture domain service, coordinated
atomic create-if-absent boundary, local CLI `capture` adapter, and focused tests are present.
ADR 0007 governs capture authority, provenance, and scope; ADR 0005 governs portable metadata.
This item specifies VB-131 intake only; it grants no review or promotion behavior.

**Goal:** one explicit request creates exactly one new, contained, inspectable UTF-8 Markdown
artifact in `inbox` or `draft` state. Intake does not append to an existing note, promote content,
select a related target, merge duplicates, or change existing notes.

**Domain input and portable representation**

- The capture boundary accepts authored Markdown `content`, `state` (`inbox` or `draft`), a
  caller-supplied `capture_id`, and a caller-supplied `captured_at`. It accepts optional `title`,
  `source`, ordered `tags`, `capture_type`, and a bounded mapping of additional safe portable
  metadata. The caller must retain the same ID and timestamp for retries. No default timestamp or
  generated ID is substituted during a retry. A first-time adapter may help the caller construct
  these values before invoking the domain boundary, but must make them available for retry.
- `capture_id` is a canonical lowercase UUID version 4 string. It is an idempotency context and
  filename component, recorded visibly as `capture_id` in frontmatter. The verified canonical
  vault-relative Markdown path remains artifact identity; neither this ID nor a database row,
  source, timestamp, or title is a second identity authority. ID reuse with different request
  facts is a conflict, not an update.
- Emit one ADR 0005-valid YAML 1.2 Core frontmatter mapping followed by a blank line and the
  exact authored Markdown body, without inferred heading, content rewrite, or extra source stamp.
  Fixed fields appear in this order: `capture_id` (string), `capture_state` (string `inbox` or
  `draft`), `captured_at` (UTC RFC 3339 string at second precision, emitted with `Z`), then
  optional `title` (string), `source` (string), `tags` (sequence of strings), and `capture_type`
  (string). A supplied `+00:00` timestamp is normalized to `Z`; missing offset, fractional
  seconds, non-UTC offset, malformed timestamp, or invalid calendar value is rejected. Omitted
  optional fields stay absent. An explicitly supplied `source: unknown` remains an unverified
  declared value, distinct from an omitted source. A supplied empty tags sequence remains `[]`.
  Tags preserve order and duplicates without case folding, trimming, or `#` insertion/removal.
- Additional metadata is serialized after fixed fields, preserving its mapping/sequence order and
  parsed portable values. Reject keys that collide with any fixed field or each other;
  reject unsupported types and ADR 0005 profile violations. Additional metadata cannot override
  state, provenance, or ID. Use a safe serializer whose output round-trips through the existing
  frontmatter parser with the same typed values; quoted strings must stay strings. Unknown safe
  portable metadata is retained, not discarded or promoted into hidden storage. An additional
  safe `created` value retains its own meaning and is never reinterpreted as `captured_at`.

**Destination and exact conflict policy**

- The sole VB-131 destination is `Inbox/Captures/<capture_id>.md`, with that exact spelling and
  lowercase UUID filename. The request cannot supply a folder or target path. The optional title
  is display metadata only; it does not choose or sanitize a filename. A missing `Inbox/Captures`
  directory may be created only through a verified contained path. Existing directories must have
  exact spelling and be safe; case variants, files in place of a directory, traversal, absolute
  paths, symlink escapes, or a non-Markdown target fail without falling back elsewhere. The
  `VaultService` boundary owns verification and canonical path results, including fail-closed
  handling of traversal and symlink attacks through VaultBridge inputs. Active out-of-band
  namespace mutation during a commit has the separate concurrency boundary below.
- Create only if the exact path is absent. If it exists, read it through the verified bounded
  Markdown boundary and compare its complete bytes with the canonical bytes for this same
  request. Exact equality with the matching visible `capture_id` returns `already_applied` and
  the canonical path; any difference returns `conflict`. Unreadable, oversized, malformed, or
  unsafe existing targets fail safely and are never overwritten, repaired, renamed, or treated as
  successful retries. No suffix counter, alternate folder, or content-based deduplication is used.

**Validation, write, and retry contract**

- Validate types and all bounds before directory creation, enumeration, indexing, or write.
  Required content is non-empty, non-whitespace authored Markdown of at most 65,536 UTF-8 bytes;
  `title` is at most
  256 bytes, `source` 2,048, `capture_type` 64. At most 16 supplied tags, each at most 1,024
  bytes, are allowed before deduplication (which VB-131 does not do). Reject empty required
  content, invalid UTF-8 or non-string fields, invalid state/ID/time, unsupported metadata types,
  and exceeded bounds without coercion, truncation, or partial acceptance. Frontmatter including
  delimiters must fit ADR 0005's 65,536-byte profile and its 8,192-byte scalar source, 256-byte
  key, depth-8, and 1,024-item limits. The complete serialized Markdown must fit the configured
  `VaultService.max_note_bytes`; serialization growth counts toward both limits.
- The capture domain capability composes and validates the request and delegates contained,
  Markdown-only atomic creation to `VaultService`. VB-131 must introduce an additive internal
  create-if-absent primitive or an otherwise compatible VaultService-owned boundary that commits
  complete bytes atomically at the exact path across concurrent VaultBridge-mediated writers
  participating in the same coordination mechanism, including supported processes and threads.
  A cooperating VaultBridge writer must never overwrite an existing capture destination or expose
  a partial artifact as a successful commit. Verify containment and canonical destination safety
  at the filesystem commit boundary and fail closed on detected instability. The current
  `create_note` check-then-`write_text` is not atomic and cannot fulfill this requirement. Preserve
  its existing public signature, `created`/`unchanged`/conflict semantics,
  frontmatter defaults, and existing REST/MCP callers; do not route them through a changed
  capture policy. The concurrency mechanism must also coordinate any existing `create_note` or
  `append_note` caller targeting the same path, so it cannot overwrite or interleave with a
  capture commit. Internal synchronization may change; existing append semantics must not.
- The strong atomicity and idempotency guarantee applies to those cooperating VaultBridge writers
  while the `Inbox/Captures` destination namespace is stable. Ordinary external editing of Markdown
  remains supported. A non-cooperating filesystem writer can actively rename, replace, or relocate
  the `Inbox/Captures` directory chain or destination/staging during a capture; that concurrent
  namespace mutation is outside the strong guarantee. Directory descriptors can remain attached
  to renamed directories, advisory locks constrain only participants, and checks before or after
  commit cannot make namespace verification and commit one atomic operation. Neither locks nor
  descriptors establish exclusive namespace control. No such control is a VB-131 deployment
  prerequisite. Detected unsafe paths must fail closed; if the implementation cannot prove the
  canonical destination contains the expected complete bytes, it must not report `created`.
- A request with a confirmed `created` or `already_applied` result must never create another
  artifact on retry. On lost response or uncertain commit, retry only with the original ID and
  identical request facts; inspect the one exact path and return `already_applied` only after
  verified byte equality. Under a stable namespace and without evidence of a possible relocated
  commit, an absent path permits a new atomic create attempt. A different ID is a new capture
  request, not a retry. A conflicting or uninspectable path requires operator resolution; do not
  infer success or choose a new target. Once possible out-of-band namespace mutation makes a
  commit uncertain, `commit_unknown` remains unresolved even if the canonical path is currently
  absent. Neither an automatic retry nor a fresh create for that known same-ID request is allowed
  until an operator resolves the possible relocated artifact and explicitly authorizes another
  write attempt. If the operator cannot establish that another artifact will not be produced,
  no further write is authorized. This unresolved outcome must be retained by the caller across
  retries; VB-131 does not add hidden persistent idempotency state or require a global filesystem
  scan. Concurrent cooperating same-ID/same-request attempts yield one `created` and verified
  `already_applied` results; differing requests sharing an ID yield one `created` and conflicts.
  No hidden idempotency table, cache, or semantic index becomes authoritative.
- Return stable categories: `created` and `already_applied` with canonical path and committed
  Markdown status; `invalid_request`, `unsafe_destination`, `conflict`, `size_limit`, and
  `write_unavailable` without claiming a commit. Detected unsafe destination or namespace state
  before any possible commit is `unsafe_destination`; a write failure or detected namespace
  instability after a possible commit is `commit_unknown` unless canonical placement and complete
  bytes can be proved. `commit_unknown` is not a safe invitation to choose another ID or retry a
  write automatically. After a confirmed Markdown commit, post-commit semantic enqueue/index
  failure is `created` (or `already_applied` on retry) with `index_pending` after accepted enqueue or
  `index_unavailable` after failed enqueue as separate derived-state evidence. A later index
  failure leaves the Markdown result unchanged and the index stale until recovery. It never
  rolls back Markdown, reports the capture as uncommitted, or
  repeats the write. Index work may be retried for the canonical path independently. Programming
  errors are not silently recast as expected validation failures.
- Routine logs and errors contain only stable categories, operation identifiers, and safe counts
  or booleans. They contain no captured content, title/source/tag/other metadata values, URLs,
  vault-relative or host paths, credentials, symlink destinations, or raw exception strings.
  A successful authorized result may return the canonical vault-relative path for inspection;
  that path is not emitted in routine diagnostics. Existing authentication and read controls
  continue to govern inspection.

**Initial adapter and ownership:** VB-131 adds exactly one local CLI `capture` command as a thin
adapter over the one capture domain capability. It reads one explicitly supplied UTF-8 JSON
request object from standard input, bounded to 1,048,576 input bytes before parsing; JSON keys
are the domain field names above, with `metadata` for additional fields. Reject duplicate or
unknown top-level keys. Require the caller to supply `capture_id` and `captured_at`, including on
retry; echo the ID and canonical path on committed outcomes so they can be retained. Return the
stable category and index state without echoing content or metadata. No REST, MCP, dashboard,
background chat ingestion, remote URL fetch, duplicate search, or additional adapter is in scope.
The domain boundary owns capture semantics and portable composition; the ADR 0005 frontmatter
layer owns typed profile validation; `VaultService` owns filesystem safety and atomic creation;
the existing indexer owns derived post-commit work. No mandatory LLM, cloud, or external embedding
service is introduced.

**Focused implementation acceptance tests:** cover every bound and invalid type before mutation;
frontmatter parse/serialize round-trips (including quoted timestamps, `unknown` versus absent
source, ordered duplicate tags, empty tags, and ordered unknown safe metadata); title-independent
fixed filename; contained exact path and symlink/case/traversal failures; exact-byte retry versus
same-ID different-payload conflict and no overwrite; lost-response retry; simultaneous same-ID
same/different requests among cooperating threads and processes; complete-byte commit under
injected write failure; detected namespace instability before a possible commit versus after an
uncertain commit,
including absent canonical path with no automatic second write pending operator resolution;
post-commit enqueue/index failure with confirmed Markdown success and no second file;
privacy-safe diagnostics under invalid input and I/O failures; and unchanged behavior of existing
`create_note` callers. Tests must prove the atomic guarantee rather than only sequential checks.
They must not claim protection against arbitrary non-cooperating namespace mutation.

**Explicit non-goals:** VB-131 adds no VB-132 promotion or
review, append promotion, automatic target selection/merge/rewrite/rename/delete, hidden capture
database/index/cache, silent chat-history ingestion, remote fetching, new dependency or service,
broad VaultService API change, unrelated adapter, release, or deployment change.
No hidden idempotency database, global filesystem scan, privileged mount namespace, immutable
directory flag, exclusive host filesystem ownership, or deployment-specific ACL is required.

---

### VB-132 — Explicit review and promotion workflow — P1 (complete)

**Status:** Implemented and merged. The bounded review/promotion domain and local CLI adapter
implement this accepted contract; no REST, MCP, or dashboard adapter was added. ADR 0007 owns the
capture/provenance model, ADR 0005 the portable Markdown model, and VB-131 owns intake and its
cooperative-writer boundary. The contract below records its implementation scope and semantics.

**Goal:** let a local human/operator inspect one VB-131 capture and explicitly approve exactly one
create or append of selected Markdown into one chosen authoritative destination. The capture stays
intact. A review, suggestion, timeout, prior decision, or semantic match cannot cause a write.

**Review snapshot and advisory evidence**

- Review accepts exactly one supplied canonical `Inbox/Captures/<capture_id>.md` path and matching
  lowercase UUID v4 `capture_id`. `VaultService` must verify exact spelling, containment, regular
  Markdown file, size, and readable UTF-8 bytes. Parse the current bounded ADR 0005 frontmatter
  from that same read; require one valid VB-131 `capture_id`, `capture_state` (`inbox` or `draft`),
  and UTC second-precision `captured_at` matching the fixed path/ID. Preserve absent versus
  explicitly declared optional fields and safe additional metadata. An unsafe, missing, oversized,
  unreadable, malformed, or mismatched artifact is not a reviewable capture (`unsafe_source` or
  `invalid_request` as applicable). Never repair or normalize it in place.
- Return the canonical source path, ID, state, capture metadata, exact authored body, and SHA-256
  of the **entire current capture byte stream** as the review snapshot. The digest is a bounded
  version check, not a second identity authority or approval. No hidden persistent review state,
  mtime-only check, or index snapshot is required.
- At operator request, obtain finite, explicitly limited duplicate/related/relationship or
  Knowledge Query evidence through their existing owners. Preserve their own ordering and
  unavailability signals; exclude unsafe/unverified candidate paths. Evidence is advisory even
  when exact title, link, or semantic results agree. It neither fills a destination nor changes
  the approved content, action, or disposition. Review remains possible without an index or any
  candidates; no broad scan is required merely to review a valid capture.

**One explicit `PromotionDecision`**

- The operator supplies `source_path`, `capture_id`, `expected_source_sha256`, exact
  `approved_content` (non-empty UTF-8 Markdown, at most 65,536 bytes), `action` (`create` or
  `append`), explicit canonical vault-relative `.md` `destination`, a caller-retained lowercase
  UUID v4 `promotion_id`, and caller-retained UTC second-precision `approved_at`. `approved_at`
  records this decision, not the capture event. The operator reviews the exact final
  `approved_content` alongside the capture; it may be a verbatim selection or an explicitly
  edited selection, never a silent transformation. The decision supplies `transfer_fields` as
  an ordered subset of only `title`, `tags`, and `capture_type`, in that fixed order; each
  selected field must be present in the reviewed capture. No other field is selectable in
  VB-132: reject `created`, arbitrary additional safe metadata, `capture_state`, and unknown
  names rather than accepting and dropping them. The source path/ID, source digest,
  `captured_at`, and any present declared source are mandatory provenance outside this subset
  and cannot be changed or invented. Do not infer a verified source from a declared `source`,
  URL, title, link, or match.
- `promotion_id` is a lowercase UUID v4 idempotency key scoped to the **one exact canonical
  destination path**, not a vault-wide unique promotion identity. The idempotency context is
  `(destination, promotion_id)`; `decision_sha256` binds the exact approved facts within that
  context. Compute it as lowercase SHA-256 of the UTF-8 bytes of one canonical JSON object:
  `action`, `approved_at`, `approved_content`, `capture_id`, `captured_at`, `destination`,
  `expected_source_sha256`, `promotion_id`, `source_path`, `transfer_fields` (the fixed-order
  selected-name list), and `transfer` (selected values under `capture_title`, `capture_tags`,
  or `capture_type`, exactly as emitted below), plus `capture_declared_source` only when present
  and exactly one of
  `expected_destination: "absent"` or `expected_destination_sha256`. Do not include the digest
  itself or serialized destination Markdown. Serialize this object with sorted keys, compact
  `,`/`:` separators, ASCII-escaped non-ASCII JSON strings, no nonfinite numbers, and no
  trailing LF. Use the same normalized `Z` timestamp, canonical paths, and exact approved
  content on every retry. Thus the digest does not depend on frontmatter or fence choices. A changed
  fact requires fresh operator approval for that exact decision. The same UUID at another
  destination denotes a separate context and cannot be detected as a conflict from the chosen
  path alone; it never carries approval to that destination. No global uniqueness or
  cross-destination conflict guarantee is claimed.
- Require lowercase 64-character SHA-256 hex digests. Accept `approved_at` only as a valid UTC
  RFC 3339 timestamp at second precision with `Z` or `+00:00`, normalize it to `Z` before
  composing bytes, and retain that normalized fact on retry. Reject changed review facts rather
  than silently recalculating hashes or timestamps. `approved_content` is UTF-8 with LF-only
  line breaks: reject CR, NEL, LINE SEPARATOR, and PARAGRAPH SEPARATOR before either write;
  never normalize, escape, or rewrite the approved bytes.
- `create` requires `expected_destination: absent`; `append` requires
  `expected_destination_sha256` from a verified read of the one selected existing destination.
  The operator must see that destination's current Markdown before approving append. Neither
  action, destination, content, provenance selection, expected hashes, ID, nor timestamp is
  defaulted at the write boundary. A retry repeats the exact decision, including ID and time;
  changing any bound fact requires a new review and decision. Validate the full request and
  composed size before filesystem mutation or advisory lookup. Unknown/duplicate fields, invalid
  types, path aliases, unsafe values, and omitted destination are `invalid_request` or the
  specific unsafe category. No best-match selection or create/append fallback exists.
- The destination cannot equal the source or be inside `Inbox/Captures`; append also rejects a
  destination whose current valid metadata marks it `inbox` or `draft`. Create requires an
  already existing, exactly spelled, verified contained parent directory and an absent `.md`
  basename; it does not create folders. A missing parent is `destination_missing`, a case alias,
  traversal, symlink escape, or non-Markdown target is `unsafe_destination`. Append requires one
  existing regular contained Markdown file at the exact chosen spelling.
- At the write boundary, re-read and verify the exact source path, matching capture metadata,
  and whole-byte digest under the same cooperating-writer coordination used for the destination.
  A difference from the reviewed source is `source_changed`; no write occurs. For append, re-read
  the exact canonical destination and compare its whole-byte digest to the approved preimage
  before a first write. Byte equality at the same canonical path is the review precondition; file
  timestamps are insufficient. A changed, missing, or unsafe destination requires a fresh human
  decision, never reuse of approval. Reverify path safety at commit and after a possible commit.

**Portable provenance and deterministic bytes**

- Compose the complete proposed destination bytes deterministically before writing. For create,
  insert frontmatter fields in this **exact order**: `promotion_id`,
  `promotion_decision_sha256`, `promotion_approved_at`, `promoted_from_capture_id`,
  `promoted_from_capture_path`, `promoted_from_sha256`, `captured_at`, then
  `capture_declared_source` if present, `capture_title` if selected, `capture_tags` if selected,
  and `capture_type` if selected. The last three carry the reviewed string, ordered string
  sequence (including duplicates or empty sequence), and string, respectively; an unselected
  field is absent. `capture_declared_source` is unverified: absent stays absent and declared
  `unknown` stays a string. No `verified_source` or destination `created` field is emitted;
  the capture's `created` is never copied or equated with `captured_at` or `approved_at`.
  `capture_id` and capture path identify only the source; the destination's canonical path is
  its identity.
- Pass that insertion-ordered mapping to the existing deterministic
  `app.services.frontmatter.serialize_frontmatter` contract: one YAML 1.2 Core JSON-flow
  mapping with fields in insertion order, `, ` between entries and `: ` between each key and
  value, double-quoted keys and string scalars using JSON escaping with literal valid Unicode,
  flow sequences for tags, and escaped U+0085/U+2028/U+2029 in YAML scalars. Its exact envelope
  is `---\n` + one mapping line + `\n---\n`. Append one LF and then the exact
  `approved_content` bytes, with no added terminal LF: complete create bytes are UTF-8 without
  BOM, with LF-only line endings and exactly one blank line between the closing delimiter and
  body. Reject serializer/profile/whole-note bound failures before write. The same normalized
  decision must emit identical bytes; no inferred heading, fetched content, or content rewrite.
- For append, leave existing frontmatter and prior body bytes untouched. Emit one block using
  the same source provenance and selected typed values as create. The canonical single-line
  manifest has exactly `source_path`, `capture_id`, `source_sha256`, `captured_at`,
  `approved_at`, and `transfer`, plus `capture_declared_source` only when present; `transfer`
  maps selected fields to the same `capture_title`, `capture_tags`, or `capture_type` values as
  create. Serialize the manifest with JSON `sort_keys=True`, `separators=(",", ":")`,
  `ensure_ascii=True`, and `allow_nan=False`, then escape every literal `<` as JSON `\u003c`
  before UTF-8 encoding; append no LF to the manifest itself. This fixes key order and quoting
  independently of mapping insertion order and prevents provenance values from creating marker
  prefixes in the manifest. Use the same JSON options without the `<` replacement for the
  normalized-decision digest object above.
  Let `fence_length = max(3, longest consecutive backtick run in the canonical manifest + 1)`;
  a manifest with no backtick run has longest run zero. The opening fence is exactly
  `fence_length` ASCII backticks followed immediately by `json`; the closing fence is exactly
  `fence_length` ASCII backticks with no suffix.
- The append bytes are exactly: two LF bytes; ASCII header
  `<!-- vaultbridge-promotion:v1 id=<promotion_id> sha256=<decision_sha256> -->`; LF;
  opening fence; LF; canonical manifest bytes; LF; closing fence; two LF bytes; unchanged
  UTF-8 `approved_content`; LF; ASCII closing marker
  `<!-- /vaultbridge-promotion:v1 id=<promotion_id> -->`; LF. The framing uses LF only,
  including when the approved content already ends in LF. No frontmatter edit, merge, or
  rewrite of prior content is permitted.
- Use one **reserved-marker recognition rule** for both pre-write validation and retry scanning.
  For the active `promotion_id`, the scanner recognizes either UTF-8 byte prefix
  `<!-- vaultbridge-promotion:v1 id=<promotion_id>` or
  `<!-- /vaultbridge-promotion:v1 id=<promotion_id>` anywhere, without relying on the digest,
  line position, or remaining suffix. Reject `approved_content` as `invalid_request` before
  either write if it contains either prefix. Do not escape or rewrite it. On append retry,
  scan the selected destination using those identical prefixes: exactly one opening and one
  closing occurrence at the expected block positions, with the complete canonical block bytes
  and matching digest, prove `already_applied`; any extra, partial, or different-digest
  occurrence for this destination-scoped ID is `conflict`. An identical retry cannot reinterpret
  previously accepted approved content as promotion evidence.

**Create, append, concurrency, and retries**

- Create uses an additive `VaultService` exact-path atomic create-if-absent operation for the
  composed complete Markdown bytes. It must coordinate with existing `create_note`, `append_note`,
  VB-131 capture, and other promotion writers across supported threads and processes. It never
  overwrites. If the exact path already contains the exact complete bytes and matching portable
  promotion attribution, including the same `promotion_decision_sha256`, for this decision,
  return `already_applied`; otherwise `conflict` at this destination.
  Existing `create_note` `unchanged` means only a matching tail and is **never** promotion proof:
  surface it as unresolved conflict and require a new decision. A retry uses the same ID,
  destination, and bytes; it never generates another filename or silently appends.
- Append uses an additive `VaultService` exact-path, expected-preimage, append-once operation
  under the same cross-process/thread coordination as every VaultService writer. Lock, verify
  source and destination, inspect for this promotion ID, compare the approved preimage, append
  the full block once, flush, and verify its exact complete occurrence at the canonical path
  before reporting `appended`. The legacy `append_note` signature, optional `dedupe_key`, marker,
  normalization, statuses, and existing caller behavior remain unchanged. Concurrent identical
  retries yield one `appended` and proven `already_applied`; the same ID at this destination
  with a different decision digest or incomplete block is `conflict`. A retry may report
  `already_applied` after later unrelated destination edits only if the exact attributable block
  remains complete and unique; otherwise
  `destination_changed` or `conflict`, with no new append. If no block is present, a changed
  preimage is `destination_changed`, a missing note `destination_missing`, and an unsafe path
  `unsafe_destination`; none selects another note.
- The strong guarantee covers cooperating VaultService-mediated writers with stable source and
  destination namespaces. Ordinary external Markdown editing is supported but active
  non-cooperating rename, replacement,
  or relocation during commit is outside that guarantee. Detected ambiguity is never reported as
  a successful promotion. Do not add exclusive filesystem ownership, ACLs, immutable directories,
  mount namespaces, a hidden database, or a deployment prerequisite.
- A failure before any possible write is `write_unavailable` (or a specific validation, missing,
  unsafe, or conflict category). After a possible write, inspect the one canonical path: return
  `already_applied` only when exact complete attribution is proved; otherwise `commit_unknown`.
  A known `commit_unknown` caused by possible namespace relocation remains unresolved even when
  the canonical path is absent. The caller retains that fact; there is no automatic second write,
  new destination, or replacement ID until an operator resolves possible committed material and
  explicitly authorizes another attempt. If absence of another copy cannot be established, no
  further write is authorized. Partial append evidence is `conflict`/`commit_unknown`, never a
  successful retry. No global filesystem scan or hidden retry table is required.

**Disposition, results, indexing, and privacy**

- A confirmed destination write leaves the source capture byte-for-byte intact in `inbox` or
  `draft`; no automatic promoted flag, two-file transaction, cleanup, move, rename, or delete.
  The result reports destination promotion separately. A later disposition action needs its own
  explicit contract.
- Stable categories include `invalid_request`, `unsafe_source`, `source_changed`,
  `unsafe_destination`, `destination_missing`, `destination_changed`, `conflict`,
  `already_applied` (proved only), `commit_unknown`, `write_unavailable`, `created`, and
  `appended`; `size_limit` may refine validation. Return `committed` separately. A confirmed
  Markdown commit remains `created`/`appended` or proven `already_applied` when derived indexing
  is `index_pending` (enqueue accepted) or `index_unavailable` (enqueue failed). Later index
  failure leaves the Markdown result committed and triggers only independent indexing recovery;
  never repeat the write for indexing. Programming defects are not recast as expected failures.
- Routine logs, errors, and failure output contain stable categories, operation IDs, and safe
  counts/booleans only: no capture/destination content, source/title/tag/metadata values, URLs,
  vault-relative or host paths, credentials, symlink destinations, or raw exceptions. Authorized
  successful output may include the minimum canonical source/destination paths and IDs needed to
  inspect the commit, never content or arbitrary metadata.

**Initial adapter and ownership:** Add exactly one local CLI `promote` adapter with `review` and
`apply` modes over one domain review/promotion capability. `review` takes one explicit capture
path/ID and, when requested, a finite candidate limit; it displays the bounded capture snapshot,
hash, and optional advisory evidence to the local operator, with an explicit option to inspect
the chosen append destination and its hash. `apply` reads one UTF-8 JSON decision from standard
input, capped at 1,048,576 bytes before parsing, rejects duplicate/unknown keys, and returns
category, committed flag, index state, and only committed canonical identifiers/paths. The
operator retains the review hash, approved content, destination preimage hash, promotion ID,
approved time, and any `commit_unknown` result in the decision file for exact retry; the CLI
does not persist approval. The domain owns decision/provenance semantics; ADR 0005 parsing owns
metadata validity; `VaultService` owns safe reads/writes and coordination; existing candidate,
relationship, query, and index owners retain their boundaries. No REST, MCP, or dashboard adapter.

**Focused future runtime tests:** require source path/ID/frontmatter/UTF-8/size rejection;
changed capture between review and write; explicit action/destination/content and advisory-only
evidence; no automatic target selection; deterministic portable create frontmatter and exact
append block provenance; byte-identical create/append serialization on retries, fixed field
order, JSON escaping and fence length, reserved-marker rejection even with another digest;
exact same-decision retry, same-destination conflicting ID reuse,
independent same-ID contexts at distinct destinations requiring distinct approvals, rejection
of unsupported selected metadata, and exact representation of each supported selection;
concurrent create and append retries among threads and processes;
destination changed/missing/unsafe and partial
block conflicts; conservative `create_note` `unchanged`; lost response and `commit_unknown`,
including absent canonical path after possible relocation; post-commit index failure without
second write; intact source capture; privacy-safe diagnostics; unchanged legacy
`create_note`/`append_note` callers; and Windows/POSIX behavior under the accepted
cooperative-writer threat model. Tests must exercise failure paths, not merely sequential success.

**Explicit non-goals:** automatic promotion, duplicate
merge, target selection, capture disposition/cleanup, broad Markdown editing, REST/OpenAPI, MCP,
dashboard, hidden workflow database, job queue, mandatory LLM/cloud/embedding/external service,
semantic-ranking change, VB-140, Milestone 16, release, or deployment change.

---

### VB-140 — Knowledge Hygiene definitions / ADR — P1 (complete; design only)

**Status:** Accepted design in [ADR 0008](docs/adr/0008-knowledge-hygiene-diagnostics.md).
Milestone 14 is complete: VB-130 established the model, and VB-131/VB-132 were implemented and
merged. VB-140 adds no diagnostic runtime, public adapter, persistence, or repair capability.

**Goal:** define bounded, deterministic, read-only diagnostics over the current one-root Markdown
vault. A finding separates observed Markdown or derived-state fact, diagnostic classification,
advisory evidence, and any future repair decision. No finding authorizes a write.

**Accepted scope:** ADR 0008 fixes owner boundaries, finding shape and ordering, normalized
relationship categories, isolated-note eligibility, advisory duplicate evidence, exact portable
alias collisions, supported metadata and empty-body states, measurable index-state evidence,
capture treatment, scan consistency, privacy, and resource bounds. It preserves ADR 0005–0007
and the implemented capture/promotion semantics.

**VB-141 prerequisite:** A separate authoritative BACKLOG implementation contract must specify
the read-only service request, result, scan-completeness and failure behavior, concrete limits and
tests before runtime work begins. It must compose existing owners under ADR 0008 and cannot infer
new parsing, ranking, persistence, or mutation authority from this design entry. Before exposing
derived-state findings, VB-141 must add the strictly read-only `SemanticSearchService` inspection
boundary required by ADR 0008; `query_basis()` is not safe for this use. Optional duplicate
analysis must use the bounded `DuplicateCandidateService` batch boundary over one verified
candidate universe, not repeated full-vault scans.

**VB-142 boundary:** Thin diagnostic adapters and optional dashboard views require their own
contract after VB-141. VB-140 chooses no REST, MCP, CLI, or dashboard surface.

**Explicit non-goals:** no VB-141 or VB-142 implementation; no automatic repair, delete, merge,
rewrite, rename, move, retag, link fix, metadata normalization, index rebuild, capture promotion,
duplicate winner selection, hidden diagnostic database/cache, new semantic ranking, LLM/cloud
dependency, REST/OpenAPI/MCP/dashboard change, Milestone 16 work, release, or deployment change.

---

### VB-141 — Bounded read-only Knowledge Hygiene diagnostic service — P1 (complete; runtime merged)

**Status:** Implemented and merged via PR #112. `app/services/knowledge_hygiene.py` and
`tests/test_knowledge_hygiene.py` provide the bounded read-only domain runtime and its focused
coverage. The implementation contract below remains authoritative; its original design-only
delivery boundary describes the contract task, not the current runtime status.

**Authority and delivery boundary:** This is the implementation contract for the VB-141
domain service under [ADR 0008](docs/adr/0008-knowledge-hygiene-diagnostics.md), consistent with
ADRs 0005–0007 and the implemented VB-131/VB-132 capture and promotion behavior. This entry is
design only; no diagnostic runtime, owner extension, adapter, or persistence is implemented by
accepting it. `KnowledgeHygieneService` may compose `VaultService`, `RelationshipService`,
`FrontmatterParser`/`project_portable_fields`, `DuplicateCandidateService`, and
`SemanticSearchService`. Those owners retain filesystem security, normalized resolution, portable
metadata, candidate matching, ranking, and index lifecycle respectively. No write coordinator or
VB-131/VB-132 capture lock is acquired to freeze externally editable Markdown.

**Immutable domain API:** Define one frozen, slots-based `KnowledgeHygieneRequest` and one frozen,
slots-based `KnowledgeHygieneResult`, independent of Pydantic and HTTP. The request has exactly:

- `groups: frozenset[Literal["relationships", "isolation", "frontmatter", "aliases"]]`, defaulting
  to all four. `frontmatter` enables invalid frontmatter, invalid/empty portable fields, and empty
  authored body; `aliases` enables both alias-duplication kinds and requires the same owner
  projection. `isolation` requires normalized relationships even when `relationships` is disabled.
- `finding_limit: int = 500`, valid range `1..500` (reject booleans and coercion).
- `duplicate_source_limit: int = 0`, valid range `0..20`; positive means advisory exact-title
  analysis of the first that many successfully read canonical notes in path order. It never means
  an all-vault uniqueness claim. `semantic_candidates: bool = False` is valid only with a positive
  `duplicate_source_limit`; it requests the optional bounded semantic candidate path.
- `inspect_derived_index: bool = False`; it requests one strictly read-only index inspection.

Reject unknown groups, wrong types, or out-of-range combinations as `invalid_request` before
enumeration or semantic work. There is no caller-selected path/folder scope, raw traversal, SQL,
regex, predicate, callback, expression, ranker, or semantic configuration in this request. The
defaults perform only the bounded Markdown pass. The only authorized kinds are
`missing_relationship_target`, `unsafe_relationship_target`,
`ambiguous_relationship_target`, `isolated_note`, `duplicate_alias_in_note`, `colliding_alias`,
`invalid_frontmatter`, `invalid_portable_field`, `empty_portable_field_value`,
`empty_authored_body`, `duplicate_candidate`, `near_duplicate_candidate`,
`previous_compatible_index`, and `derived_index_unavailable`. The latter four are considered only
when their optional evidence is requested, with unavailable evidence handled by the rules below.
No fuzzy,
per-note-stale, missing-heading, metadata-conflict, or suspiciously-empty kind is implied.

**Result and privacy contract:** `KnowledgeHygieneResult` contains only
`findings: tuple[DiagnosticFinding, ...]` (at most `finding_limit` and 500),
`scan: ScanCompleteness`, `candidates: CandidateCoverage`, `derived_index: DerivedIndexEvidence`,
and `findings_truncated: bool`. Each is an immutable domain value, not a response schema.
`ScanCompleteness` contains `state: complete | partial`,
`reasons: tuple[path_ceiling | enumeration_unavailable | note_unavailable |
relationship_unavailable, ...]` in that fixed
order, `eligible_paths: int` in `0..10000`, `inspected_notes: int` in `0..eligible_paths`, and
`unavailable_notes: int` in `0..eligible_paths`. `complete` requires an exhausted enumeration and
successful, stable owner reads and required relationship derivation for every eligible note;
otherwise it is `partial`. Do not count an unobserved path as inspected. A walk interrupted after
a safe bounded view is `enumeration_unavailable`; a missing/inaccessible vault or owner failure
that prevents such a view is `scan_unavailable`, not an empty scan.
`CandidateCoverage` contains `state: not_requested | complete | partial | unavailable`,
`source_notes: int` in `0..20`, and fixed ordered reasons drawn only from `scan_partial`,
`source_unavailable`, `candidate_unavailable`, `semantic_unavailable`. `complete` means the
requested source set and requested exact/semantic owner paths finished over a complete verified
universe; it does not mean all vault notes were candidate sources or that an empty answer proves
uniqueness. `DerivedIndexEvidence` contains only
`status: not_requested | compatible_ready | compatible_previous_refresh |
compatible_previous_error | missing | incompatible | invalid_metadata | corrupt_storage |
storage_unavailable | inspection_unavailable`. No signature, timestamp, count, or storage path is
included in this result.

`DiagnosticFinding` contains exactly `kind`, `primary_path: str | None`,
`related_paths: tuple[str, ...]` (at most 10), `evidence_source: live_markdown | derived_index`,
`category: str` from the fixed rule/owner vocabularies below, and a frozen typed evidence value
with only applicable fields: `origin` (`obsidian_wikilink | markdown_link`), nonnegative
`source_order` (at most the configured maximum note bytes), `field` (`aliases | tags`),
`source_index` or `source_indices` (one or exactly two distinct ascending integers in `0..255`),
one-based `line`/`column` (at most the configured maximum note bytes) from the frontmatter
owner, `peer_count` (distinct peers, at most 9,999), and `related_paths_truncated: bool`.
Absent fields are absent, not arbitrary key/value data. `category` is the normalized relationship
resolution (`missing | unsafe | ambiguous`), the owner's stable frontmatter/portable-field reason,
or the fixed rule value `no_resolved_edges`, `exact_alias`, `empty_body`, `exact_title`,
`semantic`, or the derived-index status. Only `colliding_alias` uses `peer_count` and
`related_paths_truncated`; its peer count may be asserted only for a complete grouping pass.
`duplicate_candidate` uses `live_markdown` evidence; `near_duplicate_candidate` uses
`derived_index` evidence. Candidate findings have one related candidate path and no score.
Vault-level index findings have
`primary_path=None` and no related paths; all other paths are verified canonical vault-relative
Markdown paths. Never expose Markdown, alias/comparison strings, arbitrary metadata, written link
targets, fragments, labels, snippets, query text, embeddings, SQL, host paths, exception strings,
or credentials in results, failures, or routine logs. No debug log may print omitted peer paths.

**One bounded ordinary enumeration and read:** Add one small read-only `VaultService` operation
returning a bounded canonical Markdown candidate snapshot plus `complete`. Existing
`live_markdown_paths()` and `markdown_path_candidate_snapshot()` materialize an unbounded vault and
cannot be used for this scan. In one complete eligible filesystem discovery pass, enumerate each
visited directory once and apply existing Markdown eligibility, exclusions, exact-spelling,
containment, and symlink rules; deduplicate by verified canonical path. Discovery order does not
affect the deterministic final `(path.casefold(), path)` selection. Retain bounded state so a later
contained alias can introduce a canonical target before the current ordering cutoff. Detection of
more than 10,000 distinct eligible canonical paths makes the scan partial; the 10,000 ceiling
limits selected canonical notes and downstream note/content work, not discovery termination.
Return the smallest 10,000 distinct paths, sorted by `(path.casefold(), path)`, with the
owner's bounded candidate/unsafe-name resolution evidence needed by
`RelationshipService.normalized_resolution_snapshot()`. Each currently selected canonical note
retains at most one mandatory owner-valid relationship spelling (at most 10,000 total); an
alias-only target retains an eligible alias spelling. Prefer its discovered canonical spelling
when available, otherwise choose the smallest eligible alias by `(path.casefold(), path)`,
independent of discovery order. A separate allowance retains at most 10,000 additional alias
spellings. Its overflow makes relationship resolution conservatively incomplete without evicting
canonical notes or mandatory spellings. Evicting a note from canonical top-K removes its owner
path fact and mandatory spelling evidence so stale selected-note state does not accumulate.
Exactly 10,000 with exhausted traversal is complete; detecting an additional distinct path is
partial. Never silently drop the extra path and claim completeness, retain unbounded host
paths/metadata, or walk the filesystem from hygiene. A contained symlink alias is one canonical
note; an unsafe alias is never a node. If the partial snapshot cannot safely establish normalized
resolution against the full vault,
withhold all relationship and isolation findings rather than label missing targets from a
truncated candidate set.

For each eligible path perform at most one ordinary authored-content read in the main pass.
`VaultService` supplies a verified read-only snapshot containing the canonical path and decoded
content, with bounded size/UTF-8 and best-effort read/path stability checks; extend its read API
minimally if existing `read_note()` cannot identify a detected race without a second content read.
The owner must fail closed if a path swap could redirect that read outside the vault; hygiene
does not implement its own descriptor or symlink checks.
Pass that one content value to the frontmatter owner and to
`RelationshipService.normalized_relationships_from_content()` with one owner-built resolution
snapshot; do not call relationship methods that re-read or re-enumerate. Do not add another YAML
or link parser. A file removed, changed during the read, unreadable, oversized, invalid UTF-8,
or unsafe at verification contributes one `note_unavailable` count, no affected note findings,
and a partial scan. A failed relationship owner derivation on otherwise readable content is
`relationship_unavailable` and suppresses relationship/absence claims; programming errors still
propagate. No unbounded retry. Reverify finding paths before return where practical; drop
affected findings and mark partial on a detected race. A later undetectable external edit does
not turn the sequential scan into an atomic snapshot.

**Relationship and isolation rules:** For supported `relationship_type=note_link` normalized
occurrences, map only owner `resolution=missing | unsafe | ambiguous` to the corresponding three
relationship kinds. Preserve `origin`, zero-based `source_order`, and that stable resolution as
category; omit owner `written_target`, label, fragment, and origin metadata. A resolved occurrence
contributes its verified canonical edge and no failure finding. Unsupported/external syntax and
unparsed text contribute nothing. No heading validation. Build one bounded adjacency view while
deriving each source once: for every resolved occurrence record outgoing connectivity of its
source and incoming connectivity of its resolved target; self-links count. Never call backlinks
per target or rescan N notes for N targets. Emit `isolated_note` only if the entire eligible scan
and required relationship evidence are complete, the note is verified live, and it has zero
resolved outgoing and incoming edges. Unresolved-only links do not establish connectivity.
Valid `capture_state` `inbox`/`draft` excludes a note from isolation, including after a separate
promotion leaves the capture intact; a promoted destination is its own ordinary note unless its
own metadata says otherwise. Absent `capture_state` is ordinary-note absence. Explicit unknown,
invalid, or unreadable `capture_state`, or invalid frontmatter that makes a declared state
uncertain, excludes the note from isolation. Do not infer intake from `Inbox/Captures` path alone.

**Frontmatter, body, and alias rules:** Parse each read content once through
`FrontmatterParser`, then `project_portable_fields()` only for valid frontmatter. The owner's
`invalid` frontmatter state produces one `invalid_frontmatter` with owner reason and optional
one-based line/column. Invalid `aliases`/`tags` produce one `invalid_portable_field` per field
with owner reason and optional source index; every owner `empty_value` diagnostic produces
`empty_portable_field_value` with field and source index. Unknown safe metadata and duplicate YAML
keys have only their existing parser meaning; do not infer new conflicts. Add only a body-boundary
offset/result to the existing frontmatter owner if needed. Valid frontmatter: classify the exact
remaining authored body; absent frontmatter: classify the whole content after an optional initial
UTF-8 BOM. Emit `empty_authored_body` only when this body has no non-whitespace Unicode character.
Withhold it for invalid frontmatter, whose body boundary is uncertain.

In one bounded alias grouping pass across successfully read notes with valid frontmatter and a
valid portable `aliases` field, group usable occurrences by `value.strip()` using exact Unicode
code-point equality. Do not emit or log this comparison key. No case folding, Unicode
normalization, interior-whitespace collapsing, fuzzy matching, or alias-based identity. The
existing 256-value/1,024-byte field limits and 10,000-note ceiling bound input to at most
2,560,000 alias occurrences; retain only each `(key, canonical path)`'s two smallest distinct
zero-based indices and the set of distinct paths. For each key repeated within one note emit one
`duplicate_alias_in_note` with exactly those two indices. For a key in at least two distinct
canonical notes emit one `colliding_alias` per participating path, with its single smallest
source index, `peer_count` equal to the number of other distinct paths, and up to the first 10
peers in canonical path order; set `related_paths_truncated` iff more than 10 peers exist.
Suppress cross-note collision findings on any partial scan, since the group and peer count might
be incomplete; within-note duplicates from stable inspected notes remain valid.

**Bounded duplicate owner prerequisite:** Add one read-only batch entry point to
`DuplicateCandidateService`: input is the scan's one verified canonical candidate universe
(at most 10,000 distinct paths) and at most 20 selected verified `(source_path, already-read
content)` snapshots in canonical path order; output is at most five candidates per source plus
stable coverage status. Derive each source title from its canonical filename stem and reuse the
owner's `normalize_note_title`, exact-title rule, merge ordering, overfetch cap, and result limit.
Build exact-title lookup once over the universe; do not call `find_candidates()` or enumerate the
whole vault per source. Exclude self before applying the five-result limit. Reverify returned
paths through `VaultService` and omit a raced candidate. Do not let hygiene copy the matching
algorithm. With a partial scan or raced source/candidate, return positive verified evidence only
where still safe and mark candidate coverage partial; an owner failure makes coverage unavailable.
An empty result never proves uniqueness. Captures may receive advisory candidates, but no
promotion or duplicate winner follows.

`near_duplicate_candidate` is authorized only after an additive `SemanticSearchService` bounded
batch path exists. It must constrain repository chunk retrieval to the supplied eligible path set
*before* loading or scanning unrelated chunks, use a bounded path-filtered repository read and at
most 20 source queries, and reuse the current local embedding, chunk, score threshold, relative
floor, ranking, signature, compatibility, and candidate merge rules. It must enforce a finite
chunk/work budget derived from existing note-size/chunk settings (or return unavailable when
stored rows exceed that budget), never run an all-pairs comparison, and preserve the existing
semantic search contract for other callers. This path must avoid state/lifecycle persistence,
index/SQLite writes, sidecar creation or mutation, directory creation, and diagnostic cache writes.
It cannot use `state`, `query_basis()`, or other write-capable availability paths.
Current `search(..., eligible_paths=...)` loads all chunks first and is prohibited here. If the
bounded owner path is absent or unavailable, emit no
`near_duplicate_candidate` and set `semantic_unavailable` in partial candidate coverage, while
retaining safe exact-title evidence. Semantic evidence is optional for a successful hygiene scan.
For either match type, reverify both paths, remove self-results, and emit advisory findings only;
no scores, snippets, headings, or query text leave the domain result.

**Strictly read-only derived-index prerequisite:** Add one `SemanticSearchService` inspection
operation that returns only the fixed `DerivedIndexEvidence.status` categories above. The semantic
owner may compose its repository and existing compatibility logic over already-existing
persisted and in-memory facts. It must not initialize storage, repair metadata, persist lifecycle
state, refresh/rebuild, enqueue, write the DB/index or SQLite WAL/SHM files, create directories,
or mutate caches. It must never fall back to `query_basis()`, `state`, `inspect_index()`'s live
`mode=ro` path, or any write-capable path. An immutable read may classify stopped storage; if
existing sidecars or live storage cannot be observed with a proven no-sidecar-mutation method,
return `inspection_unavailable` rather than risk a write. `compatible_ready` requires observed
compatible completed storage. `compatible_previous_refresh` and
`compatible_previous_error` require both compatible usable previous persisted results and the
corresponding current in-memory lifecycle state; persisted counts or a timestamp alone do not
suffice. Missing storage is `missing`, signature mismatch is `incompatible`, invalid lifecycle or
metadata is `invalid_metadata`, recognizable corrupt storage is `corrupt_storage`, I/O or storage
failure is `storage_unavailable`, and unsafe-to-inspect/indeterminate live evidence is
`inspection_unavailable`. Do not reveal raw metadata or signatures. An inspection request emits
`previous_compatible_index` only for the two previous-compatible categories;
`compatible_ready` yields no finding; every unavailable/incompatible/missing category emits one
vault-level `derived_index_unavailable` with its exact category. The summary always records the
status, including unavailable evidence. None of these asserts per-note freshness or triggers a
rebuild.

**Identity, order, and output bounds:** First normalize owner evidence, then deduplicate by
these exact internal identities: relationship `(primary_path, kind, origin, source_order)`;
frontmatter/body/isolation `(primary_path, kind)`; portable-field diagnostic
`(primary_path, kind, field, owner reason, source_index if present)`; alias
`(primary_path, kind, exact private comparison key)`; candidate
`(unordered two-canonical-path pair, match_type)`; index `(kind, category)` with no primary path.
For a candidate observed in both source directions, keep the first source in canonical source
order as primary and the other as its one related path; `exact_title` and `semantic` remain
distinct match types. For same-key alias repeats, evidence uses the smallest required indices,
which do not change identity. Order all paths by `(casefold(), path)`, then findings by ADR 0008's
`(primary_path is absent, primary_path.casefold(), primary_path, kind, category,
evidence_source, source_order or -1, first alias source_index or -1,
private alias comparison key or "", related_paths)`; use remaining fixed safe evidence fields
and internal identity only as tie breakers. The private key is never returned or logged. Sort
and deduplicate before taking the first `finding_limit`; `findings_truncated` means at least one
additional distinct finding was observed. A bounded first-`limit + 1` selection equivalent to
full sorting is allowed. Do not run expensive optional work merely for an exact global finding
total; the result contains no such total. No severity, confidence, or repair priority is added.
Identical stable Markdown and owner evidence must yield byte-equivalent domain facts and order.

**Failures, partial evidence, and proof:** Stable service failure categories are
`invalid_request` and `scan_unavailable`; a requested semantic-only suboperation may report
`semantic_evidence_unavailable` internally, but the scan returns partial candidate coverage
rather than throwing it after safe Markdown work. There is no `unsafe_scope` because this
request has no scope. Individual path races, deletion, unreadability, oversize, invalid UTF-8,
and unsafe paths make scan evidence partial, not whole-scan exceptions, unless the owner cannot
continue safely. Programming errors propagate. Failures/logs contain only stable categories and
safe bounded counts/booleans. Zero findings with any partial scan/candidate/index evidence must
never be presented as complete cleanliness. The scan is sequential, not an atomic vault
snapshot; a finding describes evidence its owners actually observed. No unbounded retry or
coordination with external Markdown editors is promised.

Future VB-141 tests must prove the structural no-write guarantee, not merely inspect code: take
before/after byte and existence snapshots of Markdown, semantic DB, WAL/SHM, and diagnostic/cache
locations, including missing, invalid/corrupt, and live-sidecar cases; instrument or mock all
write, directory-creation, lifecycle-persist, indexing-enqueue, and cache-mutation seams. Run
the applicable cases on Windows and POSIX, accounting for platform-specific symlink behavior.
Use call counters to prove exactly one bounded ordinary enumeration, at most one main content read
per eligible note, no per-source vault rescans, exact-title lookup built once, bounded filtered
semantic chunk retrieval if enabled, no all-pairs duplicate work, the 10,000-path ceiling before
excess note work, the 500-finding cap, and the 10-related-path cap. Focused fixtures must cover
deterministic repeated runs; canonical dedup/symlinks; 10,000 and 10,001 eligible paths; all
relationship reasons and source order; incoming/outgoing/self/unresolved-only isolation;
isolation suppression under partial evidence; valid inbox/draft and invalid/unknown capture
state; invalid frontmatter, aliases/tags, empty values/body, and body withholding; cross-note and
within-note alias grouping/indices/privacy; exact-title and optional semantic candidate coverage;
strict index inspection including compatible previous refresh/error and no per-note stale claim;
raced/deleted/unreadable paths; identity/order/truncation; privacy-safe errors/logs; and zero
findings under partial coverage. Instrumentation and focused mocks suffice; unrealistic
huge-vault benchmarks are not required.

**Explicit non-goals:** no VB-141 runtime in this contract task; no VB-142 CLI, REST/OpenAPI, MCP,
or dashboard adapter; no repair, delete, merge, rewrite, rename, move, retag, link repair,
frontmatter normalization, capture promotion/disposition, automatic index rebuild, hidden
diagnostic DB/cache, new ranking/model/chunking/index format, LLM/cloud dependency, Milestone 16,
release, or deployment change. VB-142 requires its own contract.

---

### VB-142 — Knowledge Hygiene thin adapters — P1 (complete; implementation merged)

**Status:** Contract complete and merged via PR #113. Required runtime adapters are implemented
and merged: REST via PR #114, MCP via PR #115, and CLI via PR #116. VB-142 implementation and
Milestone 15 are complete. Knowledge Hygiene remains bounded, diagnostic, read-only, and advisory.
Dashboard presentation is implemented separately by v1.4.0 plan P1 — Read-only Knowledge Hygiene
Dashboard; it remains outside VB-142 and is not a Milestone 15 completion dependency.
Repair/mutation workflows and bounded semantic candidate retrieval remain separate future work.

**Historical contract and authority:** The original design-only task defined the implementation
contract below; accepting that contract added no runtime. Its surface decisions and acceptance
criteria remain authoritative for the subsequently merged adapters. Accepted ADR 0008 and the
completed VB-141 runtime remain authoritative for semantics. No new ADR is needed: these adapters
add no service, storage, dependency, authentication model, or breaking migration.

**Inspected conventions and surface decision**

| Surface | Decision | Repository basis and delivery |
| --- | --- | --- |
| CLI | IN VB-142 | `app/cli.py` already exposes local domain operations through argparse, injectable runners, human-readable Knowledge Query output, and bounded capture/promotion JSON output. Add one diagnostic scan command. |
| REST | IN VB-142 | `app/main.py` constructs shared owners; `app/api/dependencies.py` injects them into protected typed routes. One v1-only scan operation makes the bounded result available to integrations without new domain logic. |
| MCP | IN VB-142 | `app/mcp_server.py` supplies typed structured results, read-only annotations, sanitized ToolErrors, and the same owner composition for stdio and opt-in HTTP. Add one tool with REST parity. |
| Dashboard | DEFERRED | ROADMAP's “thin diagnostic adapters and optional dashboard views” makes views optional. The existing Overview/Search/Relationships UI consumes APIs; a whole-vault diagnostics view needs its own presentation/trigger contract and browser checks. A later separately scoped ticket may consume this REST result. No UI work or milestone completion dependency is implied here. |

Repair/mutation surfaces, per-finding endpoints/tools, diagnostic resources/prompts, scheduled or
background scans, persisted diagnostics, and Milestone 16 are OUT OF SCOPE. The older VB-140
boundary selected no surface; this contract now selects the three above. It does not authorize
any historical broad dashboard wording as additional implementation scope.

Reuse `app/api/relationships.py`'s additive v1-only route pattern and `app/api/notes.py` /
`app/api/search.py`'s typed request/result models. Legacy paired routes use
`versioned_api_route`; a new hygiene operation needs no legacy alias. Existing relationship
adapters preserve their wikilink behavior; hygiene must not invoke those public adapters to
reconstruct normalized domain evidence. Knowledge Query currently has only the accepted CLI
adapter (`run_knowledge_query`), not a REST/MCP/dashboard precedent. Capture and promotion currently
have local CLI adapters (`run_capture`, `run_promote_review`, `run_promote_apply`), not REST/MCP/UI
surfaces; their explicit write/review/enqueue behavior is not a hygiene pattern.
`app/ui/assets/app.js` provides same-origin authenticated fetch with the UI-session header;
`search.js` consumes relationship responses without owning resolution. Preserve that boundary
if a later dashboard ticket is accepted.

**Composition and ownership:** Construct `KnowledgeHygieneService` from the existing shared
`VaultService`, `RelationshipService`, `DuplicateCandidateService`, and
`SemanticSearchService`. Add injectable hygiene ownership at existing FastAPI/MCP composition
roots and one FastAPI dependency; MCP HTTP must receive the same instance/owners as REST.
CLI constructs these owners from Settings like its existing injectable domain runners, without
starting an indexer, watcher, server lifespan, or background worker. Construction must stay lazy,
model-free and filesystem-immutable, including on invalid requests and missing storage.

Each invocation parses one `KnowledgeHygieneRequest`, calls `scan(request)` exactly once after
transport validation, and serializes the result. Domain validation remains the final authority
and occurs before hygiene owner work. Adapters must not implement filesystem discovery/path
verification, relationship resolution, frontmatter validation, alias comparison, isolation,
duplicate matching, semantic inspection, finding deduplication/order, scan completeness,
candidate coverage, or privacy filtering of domain facts. Narrow shared transport models and
an explicit evidence serializer are justified only to keep REST/MCP/CLI JSON faithful and
privacy-safe; they are not a new domain framework. No second YAML parser or path walker.

**Request representation:** All five fields are optional on the wire; omitted fields use the
current `KnowledgeHygieneRequest()` defaults, never adapter-specific defaults. REST uses a JSON
object body and MCP uses the same argument object. Reject unknown properties, explicit nulls,
wrong types, coercion, and unsupported groups. A missing REST body is invalid; `{}` requests
defaults. MCP `{}` and the default CLI invocation also request defaults.

| Domain field | REST/MCP representation | CLI mapping | Default / validity |
| --- | --- | --- | --- |
| `groups` | Array of enum strings; map to frozenset | Repeat `--group NAME`; `--no-groups` selects empty set and conflicts with `--group` | All four: `relationships`, `isolation`, `frontmatter`, `aliases`. Empty array/set is valid. Repeated names collapse as set membership; input order has no semantic effect. |
| `finding_limit` | Strict integer | `--finding-limit N` parses integer text | 500; 1..500 |
| `duplicate_source_limit` | Strict integer | `--duplicate-source-limit N` parses integer text | 0; 0..20 |
| `semantic_candidates` | Strict boolean | `--semantic-candidates` sets true | false; true requires `duplicate_source_limit > 0` |
| `inspect_derived_index` | Strict boolean | `--inspect-derived-index` sets true | false |

Strict integer validation rejects JSON booleans, strings and floats (including `1.0`), rather than
coercing them. Strict booleans reject integers and strings. CLI integer tokens produce real
integers; boolean switches take no value. Transport validation may express the same bounds,
enum and cross-field requirement, but must not reinterpret them. Default group arrays in schemas
use the table's order only for documentation; the domain value is a frozenset. There is no
path/folder, raw source text, predicate, semantic configuration, limit-bypass, or repair parameter.
An empty group set does not skip the domain scan; candidates/index inspection remain independently
controlled. `semantic_candidates=true` is accepted with a positive source limit even though
bounded semantic evidence is currently unavailable; it produces domain partial coverage.

**Stable result serialization:** Serialize the existing `KnowledgeHygieneResult` faithfully.
The REST body, MCP structuredContent and optional CLI JSON are the same object, with exactly
`findings`, `scan`, `candidates`, `derived_index`,
`findings_truncated`. Serialize tuples as arrays, booleans as booleans, integers as integers,
and None as JSON null. Preserve all domain-returned array order, including related paths and
reasons. Do not omit result fields, add IDs/timestamps/severity/cleanliness/repair recommendations,
or recalculate totals. No adapter sorting, deduplication, additional filtering, inferred target,
or canonical winner. No finding ID is needed for diagnostics.

`DiagnosticFinding` has exactly:

- `kind`: `missing_relationship_target | unsafe_relationship_target |
  ambiguous_relationship_target | isolated_note | duplicate_alias_in_note | colliding_alias |
  invalid_frontmatter | invalid_portable_field | empty_portable_field_value |
  empty_authored_body | duplicate_candidate | near_duplicate_candidate |
  previous_compatible_index | derived_index_unavailable`.
- `primary_path`: canonical vault-relative string or null (vault-level index finding).
- `related_paths`: array of at most 10 canonical vault-relative strings.
- `evidence_source`: `live_markdown | derived_index`.
- `category`: exact domain rule/owner string. Relationship categories are `missing | unsafe |
  ambiguous`; isolation is `no_resolved_edges`; aliases use `exact_alias`; body uses
  `empty_body`; candidates use `exact_title | semantic`; index findings use their derived
  status. Frontmatter reasons are `malformed_envelope | invalid_yaml | non_mapping_root |
  duplicate_key | multiple_documents | disallowed_yaml_feature | non_string_key |
  unsupported_value | frontmatter_too_large | scalar_too_large | mapping_key_too_large |
  container_too_deep | too_many_items`. Portable-field reasons are `field_type | member_type |
  source_value_count | value_size | empty_value`. No adapter-generated free text.
- `evidence`: the applicable object below, with no type tag or extra fields.

| Runtime evidence type / applicable kind | Exact JSON fields |
| --- | --- |
| `RelationshipEvidence` / three relationship kinds | `origin: obsidian_wikilink \| markdown_link`, `source_order: int` |
| `FrontmatterEvidence` / `invalid_frontmatter` | `line: int \| null`, `column: int \| null` |
| `PortableFieldEvidence` / invalid or empty portable field | `field: aliases \| tags`, `source_index: int \| null` |
| `DuplicateAliasEvidence` / `duplicate_alias_in_note` | `source_indices: [int, int]` |
| `CollidingAliasEvidence` / `colliding_alias` | `source_index: int`, `peer_count: int`, `related_paths_truncated: bool` |
| `RuleEvidence` / isolation, empty body, candidate and index kinds | `{}` |

Evidence uses only the selected dataclass's fields; applicable nullable fields remain present
as null, while fields of other variants are absent. Response schemas must constrain each kind
to its evidence shape rather than a permissive arbitrary dictionary or an ambiguous empty-object
union that drops fields. Source order is nonnegative, line/column are one-based when present,
portable indices are zero-based 0..255, the alias pair is distinct and ascending, and peer_count
is at most 9,999. These are owner facts, not adapter-derived interpretations.

`ScanCompleteness` serializes exactly `state: complete | partial`, `reasons`,
`eligible_paths`, `inspected_notes`, `unavailable_notes` (integer counts). Reasons are
`path_ceiling | enumeration_unavailable | note_unavailable | relationship_unavailable`,
in domain-returned order. Counts describe selected/inspected/unavailable evidence; do not
recompute one count by subtracting another.

`CandidateCoverage` serializes exactly `state: not_requested | complete | partial | unavailable`,
`source_notes: int`, and `reasons` (including an empty array).
Reasons are `scan_partial | source_unavailable | candidate_unavailable | semantic_unavailable`.
Complete coverage applies to the bounded selected source set, not all-vault uniqueness.
`DerivedIndexEvidence` serializes exactly `status: not_requested | compatible_ready |
compatible_previous_refresh | compatible_previous_error | missing | incompatible |
invalid_metadata | corrupt_storage | storage_unavailable | inspection_unavailable`.
These vocabularies match `app/services/knowledge_hygiene.py`. They are supported result values,
not a promise that every status is reachable through every current owner configuration:
`inspect_hygiene_index()` currently conservatively reports `inspection_unavailable` for persisted
refresh/error evidence without sufficient corroboration, and may do so for an unresolved model
fingerprint or live sidecars. Adapters must not warm a model, read write-capable lifecycle state,
or infer a previous-compatible status to improve that answer.

**REST:** Add protected synchronous `POST /api/v1/knowledge/hygiene/scan`, operation ID
`scanKnowledgeHygieneV1`, tag `knowledge`, with the request/result models above. POST carries
bounded scan options, not mutation. No unversioned alias or per-finding operation. Use existing
`PROTECTED_ROUTE_DEPENDENCIES` for rate limiting and bearer authentication (including the existing
UI-session alternative); do not introduce a new auth path. Keep `/docs`, `/redoc`, and
`/openapi.json` disabled. The operation must appear in `app.openapi()` with exact defaults,
strict types, enums, limits, cross-field rule description, evidence variants, response/error
schemas and documented statuses. Do not expand `action_openapi.yaml` or migrate the external
ChatGPT Action as part of this task.

**CLI:** Add `python -m app.cli hygiene scan` with the flags above and optional `--json`.
Default invocation uses the domain defaults. No scan-on-start, interactive repair prompt,
`--fix`, fail-on-findings option, or indexing side effect. Follow injectable runner/stdout/stderr
conventions. Human output reports all scan counts/state/reasons, candidate state/source count/
reasons, derived status, and findings_truncated, then every returned finding in domain order,
with its paths/category/evidence. An empty complete result means “no findings in this bounded
scan,” not a quality guarantee; an empty partial result must explicitly say evidence is partial.
Make truncation visible without inventing a global total. `--json` is justified by existing
capture/promotion JSON output and provides one JSON result object plus newline on stdout, no
human preamble. Errors go to stderr and stdout stays empty; JSON mode adds no failure schema.

**MCP:** Register `knowledge_hygiene_scan` on both existing transports independent of
`MCP_WRITE_ENABLED`, with `READ_ONLY_ANNOTATIONS` and `structured_output=True`. Description:
“Run bounded, read-only Knowledge Hygiene diagnostics over canonical Markdown notes. Results may
be partial; duplicate candidates are advisory and semantic candidate evidence is currently
unavailable. Does not repair notes or refresh indexes.” Input schema is the REST request object
with the same defaults, enum, strict types and bounds, `additionalProperties=false`, and the
positive-source-limit requirement for semantic candidates. Use shared transport models/parsing
if needed to enforce strictness through the SDK; do not rely on SDK coercion. Output schema
matches REST; structuredContent is the result object and SDK text content represents the same
JSON, with no extra snippets, Resource URIs, raw paths or repair hints. Preserve stdio stdout for
protocol traffic. Reuse existing `_execute`, operation logging and privacy middleware; add only
the narrowly needed hygiene availability error mapping. HTTP retains existing peer auth/rate
limiting; stdio retains its existing process operation budget, without double counting HTTP.

**Error model and privacy**

| Class | REST | CLI | MCP |
| --- | --- | --- | --- |
| A: malformed/invalid caller request, including `KnowledgeHygieneError(invalid_request)` | 422, `{"detail":"invalid_request"}` | exit 2; static `Knowledge hygiene failed: invalid_request.` on stderr | isError true; `validation_error: Tool arguments are invalid.` |
| B: returned partial scan/candidate evidence, unavailable derived evidence, findings or truncation | 200 with unchanged result | exit 0 with explicit evidence metadata | success, isError false with unchanged result |
| C: `KnowledgeHygieneError(scan_unavailable)` (no safe scan view) | 503, `{"detail":"scan_unavailable"}` | exit 1; static `Knowledge hygiene failed: scan_unavailable.` | isError true; `hygiene_unavailable: A bounded hygiene scan is unavailable.` |
| D: unexpected programming/construction/serialization error | 500, `{"detail":"internal_error"}` | exit 2 via existing safe CLI class-name boundary | isError true; existing `internal_error: The operation could not be completed.` |

CLI configuration failures retain exit 2 and the existing static configuration message.
This command's invalid-request exit 2 uses the existing CLI/configuration failure category;
it does not change Knowledge Query's existing domain-error exit 1.
REST auth/configuration/rate-limit statuses and headers retain the existing protected-route
contract (401 for invalid credentials, 500 for an unconfigured API key, and 429 with Retry-After).
MCP transport/protocol framing and unknown-tool errors retain SDK behavior; tool argument errors
must pass through the privacy boundary. Ordinary reasons such as `enumeration_unavailable`,
`semantic_unavailable`, or `inspection_unavailable` are class B, never 5xx/CLI crash/ToolError.
Do not catch arbitrary exceptions as a successful empty/partial scan or retry a failed scan.

Sanitize request-validation errors locally for the new REST route, including malformed JSON and
extra fields; the default FastAPI validation detail may echo rejected input. Reuse the
route-local privacy wrapper approach of `app/ui/router.py:UISessionRoute` rather than changing
unrelated routes. Extend MCP's safe error allowlist narrowly for `hygiene_unavailable`; SDK
validation and domain-invalid cases must both produce the static validation message. CLI hygiene
parser errors (unknown flags/groups, wrong numeric values, conflicting flags) must not echo raw
tokens; a local sanitized parser/error boundary is justified for this new command only.
Use static messages/allowlisted categories and counts in routine logs. Existing CLI unexpected
error class names and privacy-safe logging type information are allowed; exception messages,
traceback source data, request bodies and evidence paths are not routine diagnostics.

Authorized results may expose only the domain-safe canonical vault-relative paths and typed
bounded evidence above. Never expose Markdown/body text, arbitrary metadata values, raw aliases
or private comparison keys, written relationship targets/labels/fragments/source strings,
semantic query/snippets/scores, embeddings, SQL, host filesystem paths, symlink destinations,
raw exceptions, API keys or other credentials. Do not enrich findings by reading notes or linking
raw Resource content. Human rendering and SDK text output follow the same privacy boundary as JSON.

**Read-only bounds and compatibility:** Every command/endpoint/tool is diagnostics only.
No Markdown edit/delete/rename/move, alias fix, duplicate merge, frontmatter rewrite, capture
promotion/disposition, index rebuild/refresh/state initialization, indexing enqueue, diagnostic
persistence/cache, or future repair trigger is permitted. Any repair needs a separate contract.
The complete invocation, including owner construction, validation, serialization and error
handling, must not create/mutate Markdown, semantic storage, SQLite WAL/SHM, model caches or
diagnostic files. In a running server, independent existing indexer/watcher activity is not
attributed to the scan; tests isolate these owners and prove the adapter initiates none.

Inherit VB-141's ceilings: <=10,000 selected canonical notes; <=500 findings and caller
finding_limit; <=10 related paths per finding; duplicate_source_limit <=20; <=5 candidates per
source. Semantic candidate evidence remains unavailable until a separate bounded owner path is
accepted and implemented; do not fall back to ordinary search or enable it in VB-142. No options
bypass these ceilings. Preserve deterministic bounded domain behavior and disclose the sequential,
non-atomic scan and partial/truncated evidence. Findings are advisory, never mutation targets.

Preserve existing VaultService, RelationshipService, WikilinkResolver, Markdown-link behavior,
DuplicateCandidateService, SemanticSearchService, Knowledge Query, Capture and Promotion
contracts, all existing REST aliases/operation IDs and MCP/CLI operations. New schemas are
additive; no accepted ADR semantics, dependencies, deployment or release changes.

**Acceptance criteria for future implementation**

1. Exact five-field mapping/defaults on all included surfaces, including empty/repeated groups,
   optional flags and `{}`. Reject unknown groups/properties, nulls, bool-as-int, numeric strings,
   floats, wrong booleans, both numeric bounds and the semantic/source combination before owner
   hygiene work. Valid operations call the injected domain scan once with the exact request.
2. Assert full JSON equality against domain facts across every finding/evidence variant, nullable
   fields, all completeness/coverage reasons, all ten derived statuses, and truncation. Synthetic
   domain result fixtures may cover currently unreachable statuses without changing owner behavior.
   Preserve finding/related/reason order and identities; add no domain logic, IDs or inferred targets.
3. Successful complete/partial/unavailable sub-evidence and zero-findings/truncated cases remain
   REST 200, CLI 0 and MCP success; only class C is availability failure. Test classes A/C/D,
   construction/serialization failures, sanitized SDK/parser/malformed-body failures, and stderr/
   stdout separation. Unexpected errors must not turn into domain partial results.
4. Auth/rate-limit and OpenAPI tests cover route, operation ID, request defaults/limits/enums,
   evidence shapes and statuses; disabled docs endpoints and existing route contracts remain intact.
   MCP schema/annotation tests cover the new read-only tool on both write settings and transports.
5. REST/MCP parity tests use the same injected request/result/error fixtures and real bounded
   disposable-vault cases, including defaults, invalid inputs and partial results. Compare the
   result object structurally; verify transport-specific failure mapping independently.
6. CLI tests cover default and every flag, empty groups, conflicting/invalid arguments, human
   completeness/truncation/evidence display, `--json` fidelity, exit codes and existing-command
   compatibility. No dashboard behavior is required or authorized.
7. Privacy tests plant synthetic secrets/content/alias/link/query/host-path markers in input,
   owner errors and unavailable/raced evidence; assert absence from results, stderr, MCP text,
   HTTP errors and captured logs. Only authorized domain-safe paths and evidence are emitted.
8. Prove adapter-wide no-write behavior with before/after bytes and existence snapshots and
   write/lifecycle/enqueue/model-load spies, including missing/corrupt storage and sidecars.
   Verify inherited bounds through real owner integration plus boundary fixtures; no per-source
   rescan, model warm-up, unbounded semantic fallback or adapter-side domain implementation.
   Keep the existing VB-141 focused tests unchanged as domain regression coverage.

**Future implementation sequence (each slice has its own narrow review boundary)**

1. Shared transport representation, only if needed for fidelity: add a small
   `app/diagnostics.py` request/result/evidence mapping module with focused
   `tests/test_hygiene_adapters.py`. Prove strict input, nullable/empty evidence and ordered output.
   Non-goals: new domain models, domain validation redesign, semantic/index changes or public wiring.
2. REST: add `app/api/knowledge_hygiene.py`, dependency and construction/router wiring in
   `app/api/dependencies.py` / `app/main.py`; test in `tests/test_api_knowledge_hygiene.py` and
   applicable OpenAPI/versioning/observability tests. Cover auth, local error sanitation,
   partial-success, injected ownership and no writes. Non-goals: Action schema, legacy aliases,
   dashboard, other REST surfaces or global error-policy changes.
3. MCP: extend `app/mcp_server.py` and `app/mcp_http.py` composition plus parent wiring as needed;
   update `tests/test_mcp_server.py` / `tests/test_mcp_http.py` and parity fixtures. Cover exact
   schemas, annotations, both transports/write settings, privacy middleware and shared ownership.
   Non-goals: new transport, Resource/Prompt, repair/write tool or candidate-ranking change.
4. CLI: extend `app/cli.py` and `tests/test_cli.py`; cover flag mapping, sanitized parser errors,
   rendering/JSON, exits, model-free construction and no-write snapshots. Add concise usage/
   compatibility documentation only once adapters exist. Non-goals: interactive actions,
   indexing, dashboard, changed existing exit codes or a new CLI framework.

Run the change-aware workflow checks required for each implemented slice. This contract task
changes documentation only, and stops after `agent_finish.py` creates the review packet.

---

## Knowledge Spaces and Scope Policies

### VB-150 — Knowledge Spaces and Scope Policies architecture / ADR — P1 (complete; accepted design only)

**Status:** Complete as design-only work. Accepted design is recorded in
[ADR 0009](docs/adr/0009-knowledge-spaces-and-scope-policies.md) after independent design review returned APPROVE.
At design acceptance Milestone 16 remained planned; later VB-151/VB-152 runtime/adapter
acceptance is now complete. This task defined architecture only; a review packet does not
constitute ADR acceptance or runtime authorization.

**Scope:** Inspect current Settings, containment, relationships, Knowledge Query, capture/promotion,
hygiene, semantic/index ownership and REST/MCP/CLI composition before defining the smallest future
multi-space boundary. Preserve current one-root support, Markdown authority, privacy, deterministic
behavior, derived rebuildability, bounded operations and public compatibility.

**Design acceptance criteria:**

- Distinguish stable logical space ID from private contained root; define finite read/write/index
  and supported dialect/capability policy through one authoritative domain boundary.
- Define future note identity as `(space_id, canonical_relative_path)` without changing current
  default-relative path identity or rewriting notes/provenance/indexes.
- Preserve legacy `VAULT_PATH` as implicit `default`, with no mandatory single-root migration;
  omitted scope never expands beyond default or falls back to another space.
- Define bounded 1–8-space read scope, exactly one write destination, explicit invalid empty scope,
  safe unknown/denied/unavailable handling and no partial authorization.
- Compare index models and select independent derived per-space indexes as the future baseline;
  retain existing default storage and defer precise composition/work/resource contracts.
- Define bounded cross-space query identity/order/partial availability, local-only link/backlink
  resolution, same-space explicit capture/promotion and logical provenance, and one-space hygiene
  with disambiguating logical result context and unchanged ADR 0008 semantics.
- Record alternatives, compatibility/security impacts, implementation gates and non-goals; define
  conceptual operator configuration and adapter-visible IDs without final APIs or host paths.
- Synchronize ARCHITECTURE/ROADMAP/PROJECT_STATE to distinguish current support, accepted design
  and future work. Run docs consistency/link checks, `git diff --check` and docs-only
  `agent_finish.py`; generate `.agent/review_packet.md` with actual evidence and stop.

**Excluded:** Runtime, tests, adapters, configuration behavior, database/policy store, arbitrary
roots, multi-tenancy/RBAC/account administration, cross-space automatic moves/repair, VB-151/VB-152
implementation, release/deployment, commit or reviewer launch. ADR acceptance must precede a
separately accepted runtime contract; sequence alone never authorizes implementation.

### VB-151 — Compatibility-safe multi-space domain boundary — P1 (complete; A–G merged)

**Authority / status:** This is the authoritative implementation contract under
[Accepted ADR 0009](docs/adr/0009-knowledge-spaces-and-scope-policies.md). VB-150 is complete and
merged. The original contract was documentation-only. Runtime Slice A now implements immutable
config/types/registry/resolver, strict startup validation and authorization/no-work tests. Existing
direct-owner composition rejects supplied named configuration. Slice B implements real private
owner bundles and qualified nonsemantic one-space operations: note read, outgoing/backlinks,
local title duplicate advice, hygiene and immutable index inspection. Query/capture/promotion
owners are local structural references, without new scoped execution. The inspection-only factory
retains immutable inspection and a no-worker lifecycle handle; disabled spaces have no scheduler.
Explicit E6 runtime composition activates enabled semantic owners separately. Scoped writes,
capture/promotion index callbacks and provenance use the private Slice F boundary.
Slice C adds internal sequential Markdown-only list/literal/nonsemantic Scoped Query federation,
qualified predicates, supplied snapshots, request-local work admission, incremental mixed-dialect
relationship derivation, cancellation and finite coverage. D1–D3b add bounded precise semantic
retrieval and semantic Query. E1–E5 implement binding validation, shared lazy embedding ownership,
resumable synchronization, bounded scheduling and native monitoring. E6 now composes those
primitives through private SpaceRuntime with exact final owner identity, single operation
admission and coordinated startup/rollback/shutdown. Slices A–F are implemented and accepted.
Slice G adds cross-component integration and reproducible native regression/parity evidence in
[VB151_G_VERIFICATION.md](docs/VB151_G_VERIFICATION.md). The task owner confirms A–G complete
and merged through PR #145 (`5d6f0298e8511c3287366e0c7876db20ea2e6287`). Those private slices
did not activate public named serving. VB-152 A–D below are now accepted/merged and D enables
supported public composition; release/image/deployment qualification remains separate.
Later explicitly requested implementation must follow this contract and ADRs 0005–0008 without
reopening their semantics.

#### Inspected owners and permitted extensions

`Settings.from_env()` reads a finite environment allowlist, without a file loader or precedence
stack. `vault_path` is resolved; `semantic_data_path` is expanded but not resolved by Settings.
Defaults `/vault` and `/vault/.obsidian-chatgpt-data` are independent. `VaultService` owns containment,
canonical paths, verified reads, coordinated writes and bounded hygiene snapshots. Current
list/search/path enumeration and the hygiene walker do not bound all filesystem-entry work.
List orders by modification time; literal search case-folds title/body. Knowledge Query instead
uses ADR 0006 exact literal matching and live eligibility before semantic ranking; its current
snapshot has no hard whole-vault work ceiling. `RelationshipService` already accepts verified
content and a reusable local resolution snapshot. No replacement parser/resolver is authorized.

`SemanticSearchService` owns fingerprints/signatures, lifecycle, sync locks, per-note best chunk,
hybrid ranking and local relative floor. Current search loads all chunks before eligible filtering
and returns four-decimal scores. `SemanticRepository` owns SQLite/WAL, state, batches and immutable
inspection. `BackgroundSemanticIndexer` owns one executor, cancellation and coalesced relative-path
jobs; it has no aggregate space queue bound. Capture/promotion own portable fields, exact hashes
and coordinated commit/replay primitives. Duplicate bounded batches provide local title evidence,
not bounded semantic retrieval. Hygiene consumes those owners with strictly immutable inspection.

REST composition (`app/main.py`, `app/api/dependencies.py`), MCP HTTP shared injection, MCP stdio
standalone composition and CLI local/lazy immutable readers/indexers remain adapter-owned.
Inspecting them does not authorize editing them here. Future extensions are limited to budgeted
VaultService discovery/verification, supplied-snapshot Query evaluation, precise bounded semantic
retrieval, private repository binding checks, resource/scheduler leases and scoped v2 provenance.
Federated relationship predicates additionally require the quota-aware relationship/parsing owner
path specified below; current tuple-returning relationship APIs cannot enforce occurrence ceilings.

#### Operator configuration and precedence

Future Settings adds exactly `knowledge_spaces_json: str | None`, alias/environment name
`KNOWLEDGE_SPACES_JSON`, to the existing allowlist, with `repr=False`. Absence or Python `None`
means legacy mode. Empty/whitespace string is invalid, never absence. Direct Settings construction
uses the same JSON string; supplying both alias and Python field name is invalid. No config-file
indirection, YAML, dotenv loader, interpolation, second environment field, discovery or hot reload.
Existing unrelated Settings parsing/defaults and ignored unknown environment names remain intact.

Encoding: one UTF-8 JSON object with exactly `version` (strict integer 1, not bool) and `spaces`
(array of 1..8 records). Raw field, including whitespace, is at most 32,768 UTF-8 bytes. Reject BOM,
invalid Unicode/surrogates, duplicate keys at every depth, non-finite constants, trailing data,
comments, unknown keys, type coercion and alternative encodings. Maximum nesting depth is 4
(object=1, spaces array=2, record=3, finite-set array=4). Parse once before composition.

Each record has these required fields and optional `label`; no nested policy object:

| Field | Exact value and bound |
| --- | --- |
| `space_id` | ASCII string matching `[a-z][a-z0-9_-]{0,63}` |
| `root` | Private absolute native path string, 1..4,096 UTF-8 bytes |
| `semantic_data_path` | Private absolute native directory path string, same bound |
| `label` | Optional nonempty string, <=128 UTF-8 bytes, no control characters; no automatic exposure |
| `read`, `write` | Each exactly `allow` or `deny` |
| `indexing` | Exactly `enabled` or `disabled` |
| `dialects` | Array of 0..2 distinct names: `obsidian_wikilink`, `markdown_link` |
| `capabilities` | Array of 0..12 distinct names from the set below |

Capability names: `read_note`, `list_notes`, `literal_search`, `relationships`,
`semantic_retrieval`, `knowledge_query`, `duplicate_candidates`, `capture`, `promotion`,
`create_note`, `append_note`, `hygiene`. Empty sets deliberately deny those operations. Duplicate
IDs/names/keys fail configuration, never last-wins. Check cardinalities before deduplication.
No implicit string trimming. Root/data strings reject NUL/control characters, surrounding
whitespace, `~`, substitutions, relative paths and dot/dot-dot components; reject Windows
drive-relative/device paths. Ordinary absolute drive/UNC paths and native separators use owner
containment checks; JSON backslashes must be escaped. These are operator fields, never caller roots.

Named mode requires exactly one explicit reserved `default`. Its resolved root must equal effective
legacy `Settings.vault_path`; its resolved data directory must equal effective legacy
`Settings.semantic_data_path`, resolved against the same startup CWD. Compare effective defaults
even when legacy environment fields are absent. Conflicts fail closed; neither source wins.
Nonstandard default requires matching legacy and named fields. No per-space model, chunk, batch
or note-size override: current global settings apply. Named policy fields are all explicit.

Without the new field, preserve Settings and startup exactly; compose implicit `default` with
existing root/data, all twelve capabilities, both dialects, read/write allow and indexing enabled.
Current narrower adapter exposure, write opt-ins and approval still apply. New named startup checks
must not retrofit fail-fast missing-root or binding-metadata requirements into legacy startup.
An unavailable implicit default retains current errors/readiness, with no alternate fallback.

#### Immutable domain types and privacy

Use strict frozen/slotted dataclasses or equivalent immutable values in a small domain module.
Space ID validation is owned by the shared domain validator used by config and policy resolution.
No trimming, case-folding, Unicode normalization, aliases or fuzzy matching. Config invalid IDs
produce `invalid_configuration`; caller invalid IDs produce `invalid_scope`. `default` denotes
only the reserved legacy binding. Paths never substitute for logical IDs.

| Type | Exact fields / semantics |
| --- | --- |
| `SpaceId` | `value: str`, regex above, 1..64 ASCII chars; exact equality/hash and ASCII lexical order |
| `QualifiedNoteIdentity` | `space_id: SpaceId`, `canonical_relative_path: str`; equality/hash on both; order `(id, path.casefold(), path)`; path only from that VaultService's canonical verification |
| `QualifiedPath` | Unverified input `space_id: SpaceId`, `relative_path: str`, 1..1,024 UTF-8 bytes; exact equality/hash; becomes identity only after owner verification |
| `KnowledgeSpacePolicy` | `read`, `write`: `Literal['allow','deny']`; `indexing: Literal['enabled','disabled']`; `dialects: frozenset[Dialect]`, `capabilities: frozenset[Capability]`; finite enums above, structural equality, no ordering |
| `KnowledgeSpaceDefinition` | `space_id: SpaceId`, `label: str | None`, `policy: KnowledgeSpacePolicy`, private `root_binding: Path`, private `semantic_data_binding: Path`; startup record, structural equality, no order |
| `ReadScope` | `space_ids: tuple[SpaceId, ...]`; raw 1..8 count validated first, then exact dedup and ASCII sort; structural equality/hash on effective tuple |
| `WriteScope` | `space_id: SpaceId`; exactly one, explicit on new write entry points |
| `AuthorizedSpaceBinding` | `space_id: SpaceId`, `policy: KnowledgeSpacePolicy`, private `owners: SpaceOwners`, private `registry_token: object`; opaque internal handle, identity equality, no ordering/serialization |
| `SpaceRegistry` | ID-sorted `definitions: tuple[KnowledgeSpaceDefinition, ...]`, private immutable owner mapping and startup token; <=8 records, identity equality, no discovery API |
| `SpaceOwners` | Private fixed references to vault, relationships, query, duplicates, capture, promotion, hygiene, semantic/inspection facade and scheduler handle; semantic runtime optional when disabled; identity equality |

Filesystem Paths appear only in private configuration/binding/owner objects. New scoped canonical
output paths exceeding 1,024 UTF-8 bytes are omitted with partial coverage; legacy path behavior
does not change. Definitions/owners exclude roots/data/labels from repr and generic serialization.
Errors/logs contain stable categories and bounded counts, not host paths, labels, note/query text,
SQL, embeddings, raw exceptions or symlink targets. Safe IDs/relative identities may appear in
authorized results, not routine private-note diagnostics. VB-151 exposes no label listing.
Bindings cannot be forged by adapters or reused across a different startup token; no durable grant.

#### Registry startup validation

Validate every named record before serving, storage preparation, workers or models. Operator-only
startup may inspect denied roots to check configuration; an operation may never probe them.
Strictly resolve roots as existing directories, compare resolved ancestry and native same-file
identity, and check directory-open/enumeration access without recursive scans/probe-file writes.
Write allow also checks OS permission hints; actual writes still fail safely through current owners.
Write deny does not require OS read-only storage. Do not create a missing root.

| Condition | Named startup result |
| --- | --- |
| Duplicate/invalid ID, absent default, bad schema/name/bound | Fatal `invalid_configuration` |
| Identical roots, ancestor/descendant roots, same-file/case/short-name aliases, symlink/junction aliases | Fatal; one namespace cannot have two policy bindings |
| Missing/unreadable/non-directory root or failed strict resolution/access | Fatal including default/denied records; never silently drop |
| Write allow with read deny; indexing enabled with read deny | Fatal |
| Read allow, write deny, indexing enabled | Valid; writable derived state with read-only Markdown policy |
| Duplicate/overlapping data directories or aliased SQLite/state/sidecar locations | Fatal even when indexing disabled |
| Data equals/contains a root, or lies inside another space's root | Fatal |
| Data inside its own root | Only strictly below an existing `SEMANTIC_EXCLUDED_DIRECTORIES` component; all discovery/watch/sync paths exclude it |
| Data outside all roots | Valid if distinct and not ancestor/descendant of another data binding |
| Missing data directory | Valid with resolvable accessible existing ancestors and create-capable parent when enabled; selected lifecycle creates it later |
| Existing non-directory/unsafe data binding or inaccessible enabled storage parent | Fatal |
| Legacy/named default root or data mismatch | Fatal, no precedence |

Resolve missing data leaves using a strict existing ancestor plus validated components; reverify
identity/containment before create/open. Disabled data is structurally checked without opening DB;
unreadable existing disabled data may remain and immutable inspection returns unavailable.
There is no configured-temporarily-unavailable **named root at startup**. After startup, loss of an
authorized root is `unavailable_space`; changed root identity/escape fails closed, never substitutes
content. Legacy-only startup stays unchanged. Checks do not promise all-hardlink detection or
operator/OS isolation; retain ADR 0009's no intentional file aliasing and cooperating-writer limits.

#### Policy resolution and owner composition

`SpacePolicyResolver` exclusively owns policy decisions. Internal APIs:
`authorize_read(scope: ReadScope | None, operation: Capability, required_dialects: frozenset[Dialect])
-> tuple[AuthorizedSpaceBinding, ...]`; `authorize_write(scope: WriteScope | None, operation:
Capability, legacy: bool = False) -> AuthorizedSpaceBinding`; equivalent one-binding index
authorization/inspection under the matrix below. None read scope means default. None write scope
is permitted only for legacy calls, bound to default before review/mutation.

Reject empty explicit scope, >8 raw IDs (even all duplicates), malformed/nested/wildcard selection,
conflicting singular/plural fields and multi-space writes as `invalid_scope`. Valid duplicate IDs
within raw bounds are exactly deduplicated as ADR 0009 requires; evaluate sorted effective IDs.
Validate syntax, then authorize **all** selected read/write policies before any owner operation.
Unknown and denied share `unknown_or_denied_space`, without echoing the offending ID or revealing
registry membership. Next check all required capabilities/dialects/indexing/current enablement;
only then issue immutable bindings. No path/root/repository probe, model load or discovery first.
Unsafe supplied path scopes fail the request, never become partial authorization/availability.

Each owner bundle contains one VaultService(root, global note-size), local RelationshipService,
bound semantic/inspection facade/repository and existing query/duplicate/capture/promotion/hygiene
owners injected with those same references. Capture/promotion enqueue closes over stable binding.
Disabled semantic facade permits strictly immutable inspection only; search/init/sync unreachable.
No union root, mutable switched-root service, second containment layer or giant replacement owner.
Existing classes need no new mandatory public parameter. A small `SpaceOperations` orchestrator
resolves policy then delegates. Trusted owner injection is not a new public bypass. Adapters may
validate wire types but never permissions; adapter adoption/wiring waits for VB-152.

Activation gate: VB-151 may construct/test named registries through its domain composition factory,
but cannot serve named mode through today's direct-owner adapters. Until VB-152 integrates every
applicable operation/resource/background entry point with the resolver, existing REST/MCP/CLI
composition must reject supplied named configuration with a safe unsupported-configuration startup
error, rather than ignore it or expose owners with bypassed policy. Enabling named serving is blocked
on that separate contract. Legacy mode continues unchanged; no adapter schema/wiring is designed here.

#### Domain errors (no transport mappings)

| Category | Meaning |
| --- | --- |
| `invalid_configuration` | Startup fatal malformed/unsafe registry; bounded reason only |
| `invalid_scope` | Shape/cardinality/conflicting scope or cross-space write/edge request |
| `unknown_or_denied_space` | Whole-selection authorization failure, unknown and denied indistinguishable |
| `unsupported_capability`, `unsupported_dialect` | Authorized selection lacks requested semantics; reject before work |
| `indexing_disabled` | Selected semantic/sync operation forbidden even with old rows; whole-request rejection |
| `unsafe_path`, `unsafe_scope` | Existing containment failure; preserve owner categories |
| `unavailable_space` | Authorized root operation cannot execute after startup |
| `semantic_unavailable` | No compatible executable semantic contribution |
| `incompatible_semantic_configuration` | Present selected scoring descriptors differ; fail before scoring |
| `operation_cancelled` | Cooperative request/shutdown cancellation, never successful partial |

These refine ADR 0009's conceptual `scope_not_allowed`, `space_unavailable` and internal capability
reasons. Its safe `capability_unavailable` projection/final HTTP/MCP/CLI mappings belong to VB-152.
Authorization failures differ from runtime availability and post-authorization partial coverage.
Unexpected programming errors propagate through current safe boundaries, not successful omissions.

#### Operation matrix and compatibility freeze

R=read allow; W=write allow plus R; I=indexing enabled plus R. Current auth/enablement, containment,
sizes, approvals and errors also apply. Scoped one-space results use an outer ID; legacy shapes stay.

| Operation | Scope | Required policy / capability | Dialect/index requirement | Partial eligibility |
| --- | --- | --- | --- | --- |
| Read note | One read ID | R / `read_note` | None | No |
| List notes | ReadScope 1..8 | R / `list_notes` | None | New federation yes |
| Literal search | ReadScope 1..8 | R / `literal_search` | None | New federation yes |
| Outgoing/backlinks | One read ID | R / `relationships` | Requested origin; omitted normalized origin requires both dialects | Existing unresolved facts only |
| Semantic retrieval | ReadScope 1..8 | R+I / `semantic_retrieval` | Compatible scoring/index | New federation yes |
| Knowledge Query | ReadScope 1..8 | R / `knowledge_query`; relationship predicates add `relationships`; semantic mode adds `semantic_retrieval`+I | Predicate origin (omitted=both); text/tag/metadata need no dialect | New federation yes |
| Duplicate candidates | One read ID | R / `duplicate_candidates` | Optional semantic evidence adds `semantic_retrieval`+I; absent/disabled means unavailable evidence, no search | Existing advisory fallback |
| Capture | One write ID, explicit on new calls | W / `capture` | No indexing needed | Existing commit-unknown/index evidence only |
| Promotion review/destination inspection | One read ID | R / `promotion`; optional advice adds `duplicate_candidates` | No indexing needed | Existing optional advice only |
| Promotion apply | One write ID, same source/destination | W / `promotion` | Exact approval; no extra create/append capability (promotion is its own approved operation) | Existing uncertain-commit semantics |
| Create/append note | One write ID | W / respective capability | No indexing needed | No |
| Knowledge Hygiene | One read ID | R / `hygiene`; candidates add `duplicate_candidates`; relationship/isolation groups add `relationships` and both dialects | Immutable inspection allowed when disabled | ADR 0008 coverage only |
| Full sync/targeted enqueue | One stable internal binding/job | R+I; indexing policy owns maintenance, no note-write capability | Binding/signature check | Existing lifecycle failure, no federation |
| Immutable hygiene index inspection | One read ID | R / `hygiene` | Never initialization, disabled permitted | Existing unavailable classification |

New list preserves modification-descending order with qualified path tie-break. New literal and
nonsemantic Query order `(space_id, path.casefold(), path)`. New list/literal must use budget-aware
owner entries, not repeat current full walks. Literal federation retains current case-folded
title/body match and <=400-character snippets; Query literal stays exact case-sensitive full
Markdown substring. New list/literal/semantic limits default 50/10/5, maximum 100 **global**;
strict integers 1..100 (not bool). Common relative folder omission=root, missing=empty, explicit
empty invalid, <=1,024 UTF-8 bytes. Literal text nonempty <=8,192 bytes; semantic text nonempty
<=4,096; min-score default 0.28, finite float [0,1]. These new bounds do not retrofit legacy calls.

No named configuration means exact Settings/startup/service-signature/response/relative-path/
index/signature/ranking/write compatibility. Omitted scope and every existing adapter request stay
default-only after adding records. Denied/unavailable default never falls back. Intentional named
default policy denial may disable an old operation but cannot reroute it. No mandatory new legacy
parameter, prefix, response field or adapter exposure. VB-151 adds domain APIs, not VB-152 syntax.

#### Whole-request execution budgets

New list/literal/semantic/Scoped Query entry points use these fixed ceilings, even with one explicit
ID; legacy calls retain existing contracts. Federation is sequential in ID order, no opportunistic
parallelism/repeated scans. Allocate each space `min(per_space_ceiling, floor(global_ceiling/n))`
at admission (n=effective authorized IDs). Never redistribute unused quota; availability cannot
raise another space's budget. Every phase, including symlink probes/rechecks, shares the counters.

| Resource | Global ceiling | Per-space ceiling / rule |
| --- | --- | --- |
| Spaces / visible results | 8 / 100 | Operation limit global |
| Retained canonical candidate paths | 20,000 | 10,000; below ADR 0009's 80,000 upper ceiling |
| Consumed directory entries (all types, excluded/unsafe included) | 100,000 | 25,000 |
| Directory opens | 10,000 | 2,500; depth <=64 below root |
| Primitive filesystem probes | 2,000,000 | 500,000; stat/lstat, DirEntry probes, readlink, descriptor opens, resolve component checks and revalidation |
| Extra alias spellings / directory-alias facts | 20,000 / 20,000 | 10,000 each, separate from mandatory spelling |
| Verified authored reads | 20,016 | Candidate quota plus <=16 unique incoming sources globally, one-read reuse |
| Authored bytes actually read | 268,435,456 (256 MiB) | Divide by n; includes extra reads and size-detection byte |
| Relationship occurrences examined | 200,000 | 50,000; existing parser/target bounds apply |
| Relationship predicate comparisons | 320,000 | <=16 global predicates times <=20,000 candidates; normalized target/origin sets precomputed |
| Semantic chunk rows loaded/decoded/scored | 100,000 | 50,000, including overflow detection |
| Semantic row payload bytes (content, heading, path, embedding) | 268,435,456 | Divide by n; preflight lengths before materialization |
| SQLite VM steps in federation reads | 10,000,000 | 5,000,000; progress handler charges quotas and aborts |
| Semantic note candidates sent to merge | <=4,000 | `min(500, max(global_limit*5, global_limit))` per space after eligibility |

For the authored-read counter, reserve 16 reads globally for distinct incoming predicate sources,
assigned to their qualified endpoint spaces; candidate reads use each space's candidate quota.
Reuse a candidate read when it is also a source. No per-space reservation of 16 is permitted.

Owner discovery counts before materialization, never `sorted(scandir)`/post-truncated `rglob`.
At most one iterator step detects EOF/overflow and is charged. One contained pass retains canonical
top-K plus mandatory verified spelling and separate aliases. If full discovery completes with
candidate overflow, return smallest canonical quota with `path_limit`. If entry/open/probe/depth
quota prevents full discovery, discard that space's candidate contribution and report
`discovery_limit`; OS-order prefixes cannot define deterministic selection. No restart. Complete
empty discovery is success. This strategy preserves bounded work without claiming full-vault top-K.

Content/byte exhaustion evaluates a canonical prefix and marks `content_limit`. Unreadable,
oversized, invalid-UTF-8/raced notes are omitted with `note_unavailable`. Read at most min(note-size+1,
remaining byte quota); no preliminary full read or unlimited content cache. Release content after
deriving required facts while retaining one-read identity. Relationship Query requires a complete
resolution universe: incomplete path/alias/discovery coverage or exhausted relationship work
discards that space's relationship contribution as `relationship_limit`, rather than inventing
unambiguous targets. No full scan per predicate/backlink/source. Explicit paths share probe quotas.

Chunk/payload/SQLite quota exhaustion discards that space's semantic contribution as `semantic_limit`;
never rank a partial chunk prefix as a complete local floor. Read only eligible-path rows through
the repository's indexed path lookup; count compatibility metadata/overflow queries too. One final
live revalidation pass over merged candidates (<=4,000), no refill/widen/retry. Primitive-count
tests instrument the full operation, not just a helper. If an OS resolver cannot prove ceilings,
that slice blocks until an owner-contained bounded implementation/native/POSIX evidence exists.

Cancellation token is checked before every directory entry/note/relationship source, every <=128
chunk rows and <=1,000 SQLite VM steps. Cancellation fails whole request as `operation_cancelled`,
closes iterators/cursors/descriptors and releases leases. Unexpected programming failures also
fail whole request. Blocking OS/model calls need not be forcibly interrupted: these are work
ceilings, not latency guarantees. Expected availability failures use coverage below.

#### Required quota-aware relationship-owner path

Confirmed owner limitation: `WikilinkResolver.parse()` and `MarkdownLinkResolver.parse()` each
materialize per-line lists and then a complete whole-note tuple. RelationshipService's
`_derive_normalized_relationships()` resolves all wikilinks and Markdown links, accumulates a
combined positioned list, sorts that complete list, then materializes the normalized tuple.
`normalized_relationships_from_content()` delegates to it; `normalized_backlinks()` repeats it
for every source before collecting results. These paths currently have no quota/cancellation
input. A post-return counter cannot enforce the declared occurrence work ceilings. The following
additive owner extension is a prerequisite for slice C's federated relationship predicates;
no runtime implementation or legacy API change is made by this contract repair.

Pin the new internal interface (equivalent names may preserve this exact contract):
`RelationshipService.derive_normalized_bounded(content: str, *, source_path: str,
snapshot: RelationshipResolutionSnapshot, budget: RelationshipBudgetView,
cancel: CancellationToken) -> BoundedRelationshipDerivation`.
Content is one already verified read; snapshot is the existing complete, budgeted same-space
resolution snapshot, never an implicit new scan. Result is immutable with
`occurrences: tuple[RelationshipOccurrence, ...]`,
`state: Literal['complete','limited']`, `reason: Literal['relationship_limit'] | None`.
Complete requires EOF proven without exhausting a quota; limited always carries relationship_limit.
The tuple contains only admitted occurrences in source order, never a full tuple subsequently sliced.

Orchestration owns one request-local global occurrence counter initialized to **200,000** and
one counter per authorized selected space with ceiling **50,000**. Preserve the existing fixed
allocation rule `min(50,000, floor(200,000/n))`; it may lower effective quota for n>4, never raise
either ceiling. A private `RelationshipBudgetView` binds the shared aggregate counter, that space's
effective remaining quota, parse-work counter and cancellation token. `try_admit()` atomically
checks/decrements both occurrence counters once, before constructing/materializing the occurrence
object or resolving it. No negative counts, refunds, reset per note/predicate/dialect, or local
copies of the global counter. The handle lives for the whole federated request, including incoming
sources and outgoing candidate evaluation across selected spaces. Admitted unresolved/missing/
unsafe occurrences consume one unit too; filtering/deduplication does not refund work.

Exactly one logical occurrence (source position plus dialect origin under current parser semantics)
costs one occurrence unit **once at admission**. Parsing normalization/resolution/return conversion
never charges it again. Reuse derived facts when a verified source serves multiple predicates or
both incoming and outgoing evaluation; do not derive/charge the same source snapshot again.
Identical repeated links at different source positions remain separate occurrences. If both owners
recognize an occurrence at one offset, each distinct origin is a separate logical occurrence,
ordered wikilink then Markdown as the current stable positioned sort does.

Both existing dialect owners must supply incremental recognition through one combined source-order
cursor coordinated by RelationshipService, preserving their existing fence/code/link exclusions,
written values and source offsets. Recognize syntax using bounded cursor/span state; call
try_admit before creating a Wikilink/MarkdownLink/normalized occurrence or invoking a resolver.
No complete `.parse()`, `_parse_line()` list, `resolve_markdown()`, positioned list/sort, or full
normalized tuple may precede admission. A lazy wrapper around those eager APIs is nonconforming.
Do not process all wikilinks before all Markdown links: combined `(source_position, origin tie)`
order controls admission. Both dialects consume the **same** view, not one full quota each.
For mixed 50,000-wiki/50,000-Markdown input with effective quota 50,000, admit at most 50,000 total.

Before starting/continuing syntax recognition check remaining occurrence credit and cancellation;
when either occurrence counter reaches zero, stop both dialect cursors immediately. No further
candidate scan, overflow occurrence/lookahead, resolution, normalization or continuation is allowed
for unadmitted occurrences. The last admitted occurrence may finish its already-authorized
resolution/normalization, with a cancellation check before resolution; no new occurrence is admitted
afterward. Conservatively report limited even if exactly quota links would have been the complete
note; reaching zero never produces complete coverage. Do not scan the rest to prove EOF after
quota exhaustion.

Rejected/malformed/excluded candidate syntax consumes **no occurrence unit** and performs no
resolution. Its cost is explicit parse-probe work: count each inspected Unicode code point,
including delimiter lookahead/backtracking/rechecks, separately from filesystem probes and
occurrence admission. For each verified content derive parse credit of `16 * UTF-8 byte length`,
at most once for that source snapshot; sum credit cannot exceed 16 times the existing request/per-
space authored-byte quotas. Both dialects share this credit. This bounds repeated recognition of
rejected syntax without changing existing byte/occurrence/filesystem/predicate ceilings. Owner
helpers must instrument scans/searches, not hide unbounded native find/regex loops. Exhausting
parse credit also stops both cursors as relationship_limit. Do not allocate a whole split-lines
array or rejected-candidate list; retain bounded cursor/span state plus admitted results only.

Check cancellation before each admission and each resolution, and at most every 1,024 parse-probe
units including inside long malformed labels/targets/code-span searches; never just between notes.
Cancellation stops further recognition/admission/resolution, closes owner iterators and raises
operation_cancelled for the entire request; a buffered prefix is not returned as successful partial.
Current containment probes during admitted resolution still share the existing filesystem budget.

Only Scoped Knowledge Query with relationship predicates currently requires federated relationship
derivation. Both outgoing candidate facts and incoming endpoint-source facts must use this bounded
path and shared view. It cannot call existing eager outgoing/backlink APIs or scan backlinks per
predicate. List/literal/semantic-only federation has no relationship work. Standalone outgoing and
backlink calls remain one-space with unchanged legacy semantics; this extension does not broaden
their scope or add successful partial results. Any future internal use that claims these ceilings
must use this bounded path (and budgeted source discovery for backlinks), never an eager fallback.

On limited derivation, retain the admitted source-order prefix only as internal bounded evidence
while unwinding; it cannot prove a failed/negative relationship predicate or complete result.
Preserve the existing Query rule: discard **all** relationship-query matches from that space,
including earlier matches, and stop its remaining relationship evaluation. Record
SpaceCoverage(state='unavailable', reasons containing relationship_limit) for that selected ID,
with counts reflecting charged work, not discarded matches. A per-space/parse limit need not
stop other spaces with remaining authorized credits. Global occurrence exhaustion forbids further
relationship parsing in every remaining space; those requiring relationship evaluation receive
relationship_limit coverage too. Prior fully completed spaces may retain their qualified matches.
Coverage stays in selected-ID order, retained results use existing canonical/semantic qualified
ordering, and the outer ScopedReadResult is partial, never complete after a reported limit.
If no space supplies an executable contribution, preserve unavailable_space for nonsemantic Query
or semantic_unavailable for semantic Query; an already-completed available empty space permits
explicit partial empty success. No hidden retries/continuation or public transport mapping.
For a non-partial operation, incomplete evidence fails safely without returning a successful prefix;
existing one-space relationship/backlink APIs and their error behavior are not retrofitted here.

#### Knowledge Query: wrapper B

Pin B: `ScopedKnowledgeQuery(scope: ReadScope | None, query: KnowledgeQuery,
paths: tuple[QualifiedPath, ...] = (), relationships: tuple[QualifiedRelationshipPredicate, ...] = ())`.
Qualified predicate fields: `direction: Literal['incoming','outgoing']`, `other: QualifiedPath`,
`origin: Dialect | None`. Immutable request; wrapped query's bare paths/relationships must be empty
on this new API even for one ID. Qualified raw bounds 64 paths/16 relationships globally before
deduplication. Retain all ADR 0006 text/scalar/tag/metadata bounds, default20/max100 limit and empty
query rejection. Scope alone is not a query. Qualified IDs outside selected scope fail before work.

Qualified paths are one global OR; a space with no listed paths contributes empty when paths are
present. Relationships remain AND/same-space: candidate ID must equal every endpoint ID. Mixed
endpoint IDs yield no candidates, not cross-space resolution. Common folder applies recursively,
segment-aware in each root; missing is empty locally. Text/tag/metadata semantics reuse ADR 0006.
No bare path fan-out, first match or global edge. Omitted origin requires both dialects.

Add narrow internal KnowledgeQueryService evaluation accepting one supplied budgeted VaultService
snapshot, authorized per-space projection, counters/token and precise semantic owner API. Reuse
current validation/filter helpers and supplied-content relationship derivation, not n calls to the
unbounded legacy query. Relationship predicates require derive_normalized_bounded and its shared
budget for incoming/outgoing facts, never eager derivation or a full backlink scan. Nonsemantic
ordering `(id, path.casefold(), path)`; semantic ordering
`(-final, -semantic, -lexical, id, path.casefold(), path)` before rounding. Live eligibility comes
first; final verification may reduce count. Existing `query(KnowledgeQuery)` stays unchanged.

#### Precise semantic federation

Add internal `search_federation_candidates(text, eligible_paths, limit, min_score, budget, cancel)`
to SemanticSearchService returning immutable full-precision candidates plus owner index basis.
Candidate has canonical local path and binary64 final/semantic/lexical scores as currently
calculated from float32 vectors/dot-product and existing best-chunk tie rules; bounded display
fields only where needed. Rounded public SemanticResult cannot enter merge. Existing public
scores still round four decimals after ordering; no new public score precision contract.

Repository adds a quota-aware eligible-path chunk reader inside one read transaction per space,
deterministic `(path.casefold(), path, chunk_index, row_id)` order, preflight lengths and SQLite
progress limits before payload materialization. No all-index loader or second vector store/ranker.
Before embedding/scoring collect exact `ScoringDescriptor`: model string, embedding-v1 fingerprint,
full existing index signature (schema/content/chunk size/overlap), vector dimensions/backend
normalization, weights 1.0/0.70, hybrid formula, threshold and local floor 0.78. Available selected
scoring descriptors must match exactly; equal model names alone do not suffice. A present
incompatible scoring configuration fails whole request before scoring, not partial omission.
Missing/unreadable index is availability coverage. Lazy fingerprint validation is authorized and
resource-controlled. Space/root identity never enters the scoring signature.

`ScoringDescriptor` is an immutable structural value with `model: str`, `embedding_fingerprint: str`,
`index_signature: str`, `dimensions: int` (>0), `backend_contract: str`,
`rank_contract: Literal['vaultbridge-hybrid-v1']`, `semantic_weight: float = 1.0`,
`lexical_weight: float = 0.70`, `min_score: float`, `relative_floor: float = 0.78`.
The rank contract denotes the current normalization/lexical/hybrid/best-chunk rules, not a new model.
An old stored signature incompatible with its own effective owner configuration is index unavailable;
different effective descriptors of otherwise searchable selected owners are whole-request mismatch.
Visit eligible paths in Python canonical order, then rows by chunk_index/id, rather than assuming
SQLite collation equals Python casefold. Cursor/connection snapshot and payload limits remain bounded.

Keep existing threshold (default0.28), lexical/hybrid formula, best-chunk selection and each
space's **local** 0.78 floor on its eligible universe. Obtain the local window
`min(500,max(limit*5,limit))`, merge precise windows once, qualified tie-break, reverify, truncate
globally. No global floor or concatenation of rounded/truncated public results; no widening.
ADR 0009 deliberately permits a weaker local winner. Exhausted work drops the contribution,
not the floor. Require below-four-decimal tie tests, within-budget single-space ranking parity
and unchanged deterministic evaluation baseline; no ranking-model redesign.

Basis is `none`, `compatible_ready`, `compatible_previous_refresh`, `compatible_previous_error`.
Compatible previous states remain usable without Markdown freshness claims. Missing/incompatible
index never becomes literal mode. Disabled indexing rejects before search/init even with old rows.
No executable semantic contribution fails `semantic_unavailable`; a searchable empty contribution
is successful. Live eligible Markdown may be newer than its compatible indexed score.

#### Qualified result and availability model

New `ScopedReadResult[T]`: `items: tuple[T,...]`, `coverage: tuple[SpaceCoverage,...]`,
`state: Literal['complete','partial']`, `ordering: Literal['canonical_path','modified','semantic']`,
`result_limited: bool`. Note items contain QualifiedNoteIdentity and operation payload/scores,
even on explicit default-only calls. Single-owner envelopes such as ScopedHygieneResult carry
`space_id: SpaceId` and the unchanged owner result; local/pathless findings inherit that ID.
Legacy default shapes remain unchanged. These are domain types, not final public JSON.

SpaceCoverage fields: `space_id: SpaceId`, `state: Literal['complete','partial','unavailable']`,
`reasons: tuple[CoverageReason,...]`, `semantic_index_basis: SemanticIndexBasis`,
`enumerated_paths: int`, `evaluated_paths: int`, `returned_candidates: int` (nonnegative quota-bound).
Reasons are sorted distinct finite names: `root_unavailable`, `index_unavailable`, `discovery_limit`,
`path_limit`, `alias_limit`, `content_limit`, `relationship_limit`, `semantic_limit`, `note_unavailable`.
Exactly one coverage row per authorized selected ID in ID order. No host details or inaccessible
counts. Unavailable means no executable contribution; partial means an inspected subset with omitted
evidence. Alias limits matter only for resolution-dependent operations. Ordinary top-limit truncation
sets result_limited, not partial: complete means work coverage, not every hit returned.

Only new list/literal/semantic/Scoped Query federation permits partial space availability. Root
loss drops that space's items with root_unavailable; index loss drops semantic contribution only,
with index_unavailable. Nonsemantic requests never check/open indexes. Per-note races omit the
identity with partial coverage. Root failure during final verification drops all buffered items
from that space. Preserve other authorized contributions. All unavailable fails unavailable_space
for nonsemantic, semantic_unavailable for semantic, never successful empty. At least one executable
empty contribution permits explicitly partial empty success. Unknown/denied IDs never reach coverage.
Policy/scoring/unsafe-input errors fail whole request; one-space reads/relationships/writes and
existing hygiene/advisory coverage retain owner semantics, without default fallback.

#### Independent index binding and lifecycle

Each private data directory maps to existing `semantic-index.sqlite3`, its sidecars/state and
`models`; default preserves SEMANTIC_DATA_PATH. No owner opens another's note repository; validate
directory/DB aliases before use. Existing SQLite schema and scoring signature remain unchanged.
New non-default repositories use private meta keys `knowledge_space_binding_version='1'`,
`knowledge_space_id=<ID>`, `knowledge_space_root_sha256=<64 lowercase hex>`. Digest is SHA-256 of
UTF-8 native `normcase(str(strict_resolved_root))`. This private relocation detector is neither
note identity, permission nor scoring signature; no raw root persisted/logged.

Empty new repository writes binding keys only at authorized initialization. Populated non-default
storage missing/mismatching them is not adopted/searched/synced: unavailable until explicit
stopped-service rebuild of that binding. Never borrow default rows. Default retains optional legacy
metadata and compatible indexes; adding records cannot reset it. Check compatibility without
destructive prepare; signature rebuild uses current authorized lifecycle. Hygiene writes no keys.
Root rebinding/ID rename requires stopped service, deliberate logical-namespace confirmation and
explicit derived rebuild/binding validation before resume; no automatic reuse on matching paths.
Default relocation retains existing operator-controlled rebuild responsibilities. Operator-facing
rebind/rebuild/migration command syntax needs a separate blocking contract, not runtime invention.

Legacy lifecycle stays current. Named mode constructs cheap <=8 owner shells, no eager models or
per-space executors. Extend current indexer to accept one process-owned single-thread executor,
execute one bounded sync batch then yield. Independent locks/state/cancellation per semantic owner.
Ready jobs round-robin sorted IDs; coalesce qualified path plus registry token, never bare path.
Targeted queues cap 10,000 identities globally, 2,000 per space; overflow becomes one full-sync-needed
flag per binding. <=8 full-sync flags, one active sync batch, current durable batch-size semantics.
Startup schedules enabled validated owners once; disabled never initializes/enqueues/searches or
loads model. Root loss fails that binding's jobs safely. Enqueue after durable note commit cannot
negate/repeat the write; existing pending/unavailable evidence remains.

Named composition owns one lazy process FastEmbedder resource, one global embedding lease/lock,
at most one loaded model. Global settings make its scoring configuration common. Serialize embed,
backend validation and fingerprint calls; current per-owner locks alone do not guard a shared
instance. Shared assets are immutable model files under default data's `models`, not note/index
storage; never cache note/query texts/vectors/results or per-space lifecycle there. Repositories
and owner locks remain separate. Fake/local embedder tests prove no cloud/runtime dependency.

New scoped domain operations share an admission lock (one active operation including scoped
writes/hygiene); sole background worker may coexist under existing owner/write locks and embedding
lease. No distributed coordinator. Acquire admission before resource/owner access; scheduler never
waits for admission holding an owner lock. Shared embedder wrapper owns its lease during `_embed`,
so no inversion with current sync/configuration locks. Named watch enablement reuses local event
interpreters/debounce with one process observer scheduling <=8 enabled roots and capped bound jobs;
disabled not watched. Safe observer/executor/resource injection is an implementation acceptance
gate; failure cannot be resolved by starting eight independent expensive workers/models.
Debounce pending identities share the same 10,000-global/2,000-per-space caps before enqueue;
overflow requests one coalesced full-sync flag, rather than retaining an unbounded pre-worker queue.

Shutdown rejects new work, signals all owner cancellation first, stops observer/debounce submission,
cancels queued tasks, then drains the one active safe batch/blocking call and releases resources.
Do not wait through eight full syncs. Policy restart never deletes old derived files. Stopped-service
maintenance and existing cooperating-writer guarantees remain; no cross-process locking claim.

#### Capture/promotion: portable version and replay binding

Keep v1/default bytes, digest, manifest/markers and retry proof unchanged. Provenance without
version/space means default only, even if copied elsewhere. It cannot authorize promotion/retry
in another space; ordinary authorized Markdown read remains possible. New scoped entry points,
including explicit default, use v2; legacy default entry points use v1. Unknown/incomplete versions,
conflicting IDs and mixed replay evidence fail safely. No automatic rewrite/rehash/conversion.

V2 capture adds reserved frontmatter `capture_provenance_version: 2` (strict YAML integer),
`capture_space_id: <SpaceId>` alongside current fields. Caller metadata cannot override them;
current envelope/item/complete-note bounds include them. Identity is qualified
`(ID, Inbox/Captures/<capture_id>.md)`; exact-byte idempotency remains local. Declared source is
attribution, never selector. Artifact claiming another ID is unsafe promotion source. Preserve
inbox/draft, size, coordinated commit and commit-unknown semantics.

`ScopedPromotionReview(space_id: SpaceId, provenance_version: Literal[2], review: PromotionReview)`
and scoped decision preserve reviewed hashes and exact approval. Bind policy before source/read/
destination/decision/apply; verify outer ID, artifact ID and authorized registry token. Source and
destination IDs must agree or invalid_scope before reads. This is logical review context, not a
new authentication scheme or durable bearer token. V2 promotion consumes v2 capture only; v1
promotion consumes v1 default capture only. Old-artifact conversion needs its own migration contract.

V2 decision digest: current v1 digest_object plus exactly `provenance_version: 2`,
`source_space_id: <ID>`, `destination_space_id: <same ID>`; SHA-256 of unchanged `_json_bytes`
rules (sorted keys, separators `(',', ':')`, ensure_ascii=True, allow_nan=False, UTF-8), existing
exact content/hashes/timestamps/transfer order. V2 create frontmatter adds
`promotion_provenance_version: 2`, `promotion_space_id`, `promoted_from_capture_space_id` to
current fields. V2 append manifest adds `provenance_version: 2`, source_space_id, destination_space_id;
opening `<!-- vaultbridge-promotion:v2 id=<uuid> sha256=<digest> -->`, closing
`<!-- /vaultbridge-promotion:v2 id=<uuid> -->`, current JSON '<' escaping/fence rules. Reserve/check
both v1/v2 marker families for the same UUID. Retry proves exact complete bytes/block, digest,
logical IDs and canonical binding with current coordinated source/destination rechecks. No mixed
format or downgrade establishes success. Advice never picks destination/action or supplies approval.

#### Local relationships, hygiene and duplicates

One RelationshipService per space; no unqualified global lookup or cross-space missing-target
fallback. Backlinks scan only selected root. Multi-space Query creates no edges; symlink into
another root is escape even when selected. Cross-space Markdown syntax is out of scope.

`hygiene(space_id, existing KnowledgeHygieneRequest)` binds one owner and outer ID; keep ADR 0008
finding semantics and local paths, including pathless index evidence. Keep 10,000 paths, 500 findings,
10 related paths, optional 20 sources/5 candidates and immutable coverage/inspection. No cross-space
alias/duplicate/isolation inference, repairs or newly authorized hygiene semantic candidates.
Disabled index inspection remains no-write. Do not infer unrelated hygiene fixes from this contract.

DuplicateCandidateService stays strictly per-space including promotion advice; no cross-space
comparison/authorization. Optional forbidden semantic advice marks evidence unavailable without
calling search. Existing local fallback remains; cross-space duplicate evidence needs separate scope.

#### Required future tests and implementation slices

Future implementation requires focused fake/local-embedder tests for:

- JSON size/depth/keys/types, duplicate IDs/names, exact ID/default validation, config precedence;
  legacy direct/environment defaults and startup parity.
- Duplicate/overlapping/alias/symlink/junction roots, native case behavior, data binding ancestry,
  missing/unreadable roots, policy combinations and excluded derived directories.
- Cross-space traversal/absolute/symlink escape; unavailable/denied default never fallback;
  mixed authorized+unknown/denied scopes fail with zero operation filesystem/index/model work.
- Omitted scope stays default, cardinality-before-dedup; identical relative paths stay distinct;
  reversed enumeration/registry/caller order gives deterministic identities/order/coverage.
- No relationship/backlink fallback; same-space qualified predicates and dialect enforcement;
  one-space hygiene/duplicate evidence, no global collisions/graph edges.
- Multi-space writes/capture/promotion rejected before reads, v2 digest/review binding, copied v1/v2
  artifacts and mixed markers cannot replay elsewhere, exact default v1/commit-unknown parity.
- Disabled indexing never initializes/prepares/searches/syncs; immutable DB/sidecar proof;
  repository/callback/job isolation despite equal paths, binding mismatch blocks adoption.
- Primitive counts across full federation including rechecks, byte/row/VM limits, adversarial deep/
  non-Markdown/alias trees; deterministic overflow discard, no scan-per-predicate/retries.
- Precise sub-rounding ranking ties, local-floor parity, scoring mismatch before ranking,
  chunk overflow unavailable, previous-compatible/stale states, partial/all-unavailable/empty cases.
- Queue caps/fairness/cancellation, one model/executor, lock order, cleanup/shutdown, concurrent
  external edits and existing coordinated-write/TOCTOU root/parent/staged/destination races.
- No host paths/labels/raw exceptions/unselected counts/chunks in errors/logs/representations;
  legacy REST/MCP/CLI/dashboard/service/index signature and evaluation regression parity.
- Native Windows and **actual POSIX/WSL** containment/symlink/concurrency coverage; Windows
  privilege skips are not POSIX proof. No stronger hostile-writer guarantee than current owners.

Future quota-aware relationship tests must use synthetic compact content and instrument owner
admission, recognition, resolution and counters end-to-end, not create a huge expected-result list:

- One note with >50,000 short wikilinks and one with >50,000 short Markdown note links each stops
  at effective single-space quota 50,000; no overflow candidate is scanned/materialized/resolved.
- Mixed interleaved dialects share one quota with exact source-order prefix, not 50,000 each;
  unresolved/duplicate written links consume once per occurrence, normalization never charges twice.
- Multiple selected spaces share one 200,000 counter with existing fixed allocations; repeated
  sources/predicates cannot reset credit. Assert total admissions/resolutions never exceed it and
  no remaining space parses after global exhaustion; n>4 retains the existing lower quotas.
- relationship_limit discards that space's Query matches, produces the specified unavailable
  coverage/partial envelope in deterministic order, retains only other completed contributions,
  and preserves all-unavailable versus available-empty failure/success semantics.
- Cancellation during long valid and rejected-syntax parsing/resolution stops work at specified
  checkpoints, fails whole request and performs no continuation; rejected syntax uses shared
  parse-probe credit without consuming occurrence units.
- Legacy outgoing/backlink/parser/normalized APIs remain unchanged; normal small-input bounded
  results are semantically identical, including both dialect exclusions, offsets, ties, duplicates,
  unresolved reasons and same-space qualified incoming/outgoing predicate meaning.

Fixtures need only quota+1 compact occurrences per dialect plus a small interleaved fixture; assert
prefix counters/digests or streamed comparisons. Use small injected remaining credits to exhaust
each boundary deterministically, plus production-ceiling cases; do not allocate millions of objects
or invoke an eager parser to manufacture the bounded path's expected output.

Completed runtime slices (A–G merged); retained boundaries for traceability:

1. **A: immutable config/types/registry/resolver**, strict startup and authorization/no-work tests.
2. **B: owner bundles/qualified one-space orchestration**, disabled inspection facade, local owners
   and default compatibility; no adapters. Implemented through explicit `compose_space_registry`
   and `SpaceOperations`; named serving remains blocked. No new semantic or scoped write execution.
3. **C: budgeted discovery/nonsemantic federation**, supplied-snapshot Query and qualified predicates,
   quota-aware relationship/parsing owner admission, list/literal ordering, full counters and coverage.
   Implemented through new internal `SpaceOperations.scoped_list`, `scoped_literal_search` and
   `scoped_query`; legacy calls and public activation gates are unchanged. No semantic execution.
4. **D: precise semantic federation**, bounded repository reads/descriptors/local merge and eval parity.
5. **E: binding/lifecycle/resources**, private meta binding, shared scheduler/embedder/observer leases,
   bound targeted jobs, queue caps/cancellation/shutdown.
6. **F: scoped v2 capture/promotion**, portable fields/digest/replay isolation and atomic protections.
   Private `SpaceOperations.scoped_capture`, `scoped_promotion_review`, `scoped_promotion_destination`,
   `scoped_promotion_decide` and `scoped_promotion_apply` bind the existing owners, same-space
   qualified paths and registry context. Explicit default uses v2; unscoped legacy remains v1.
   Runtime admission retains confirmed/uncertain write outcomes during shutdown; qualified index
   enqueue follows a new durable commit only. Inspection-only composition cannot execute writes.
7. **G: integration/regression hardening**, full Windows/POSIX work/privacy/compatibility evidence.
   Implemented through `tests/test_space_integration.py`, the reproducible baseline export and
   the existing A–F regression matrix; see the verification report above. No public activation
   or additional production architecture is introduced. A–G completion/merge is confirmed above.

B exposes nonsemantic one-space behavior only; new semantic scope stays gated until D+E pass,
scoped writes with index callbacks until E+F pass. Existing legacy calls remain valid throughout.
Failure to meet budgets/owner safety/resource/provenance rules blocks the dependent slice; no
silent relaxation/ranking change/root adoption. Each later scoped PR uses task/check/finish and
separate fresh review. VB-152's separate authoritative adapter contract follows below.

Resolved ADR 0009 gates: exact config/precedence, immutable policy/registry/owners, fixed aggregate
discovery/probe/chunk/byte/cancellation work, qualified Query, precise local-floor merge, coverage,
storage/binding/resource lifecycle and portable v2 replay. Remaining **blocking separate contracts**:
operator-facing root/ID rebind and old-artifact migration tooling; expanded registry/label/diagnostic
exposure. VB-152 below defines minimal health, adapter/error contracts and explicit deferral fences;
it does not authorize those separate tools. Normally configured new spaces need no migration tooling.

**Non-goals:** multi-tenancy/users/groups/RBAC; policy DB/DSL; caller host roots/hot reload;
cross-space Markdown links/graph/duplicates; automatic note migration/move; cross-space promotion;
hygiene repair; new ranker/model/index format; cloud embeddings; distributed queue/coordinator;
VB-152 adapters; Docker/release/deployment. The original contract task was documentation-only;
runtime changes require explicitly scoped slices. Slice B changes no public adapter or accepted
ADR, commits nothing and launches no reviewer. VB-151 alone did not complete Milestone 16;
its runtime/adapter acceptance is now complete after the separately accepted VB-152 D.

<a id="vb-152--permission-aware-query-and-write-adapter-integration--p1-complete-ad-accepted-and-merged"></a>

<a id="vb-152--permission-aware-query-and-write-adapter-integration--p1-slices-a-b-and-c-private-activation-blocked"></a>

### VB-152 — Permission-aware query and write adapter integration — P1 (complete; A–D accepted and merged)

**Authority / status:** This section is the authoritative accepted implementation contract under
accepted ADRs [0009](docs/adr/0009-knowledge-spaces-and-scope-policies.md) and
[0010](docs/adr/0010-safety-first-e6-cleanup-outcomes.md). Contract design is documentation-only;
design acceptance and separately requested slices precede implementation. The starting baseline is
PR #145, merge `5d6f0298e8511c3287366e0c7876db20ea2e6287`, with VB-151 A–G complete and merged
(task-owner confirmation; native evidence is recorded in
[VB151_G_VERIFICATION.md](docs/VB151_G_VERIFICATION.md), not rerun by this contract task).
The contract was independently approved and merged through PR #146,
`3653b1644ad9041b6c073370fd761bf0116edf82`. Slice A was independently accepted and merged
through PR #147, `670ca21df166f34e989e88d86a95fe6bf81d67b5` (task-owner confirmation).
[VB152_A_VERIFICATION.md](docs/VB152_A_VERIFICATION.md) retains its implementation evidence.
Slice B now implements the shared strict Knowledge Query request, REST route, MCP tool on both
transports and structured CLI input; its evidence and separate-review boundary are recorded in
[VB152_B_VERIFICATION.md](docs/VB152_B_VERIFICATION.md). The task owner confirms Slice B was
independently accepted and merged through PR #148, `216f84e1f3c7ad25b9a069178292f823a758768f`.
Slice C implements authorized create/append orchestration, existing REST/MCP write extensions and
CLI v2 capture/promotion privately; [VB152_C_VERIFICATION.md](docs/VB152_C_VERIFICATION.md)
records its verification and retained limitations. The task owner confirms Slice C independently
accepted and merged through PR #149, `6d6c257a33d4710a0a6a9c2f92975fac8c50d08b`.
Slice D now implements coordinated public composition, parent-owned HTTP MCP, runtime-owned
named stdio, CLI profiles and explicit UI/maintenance fences. Its executable matrix and current
verification/activation status are in [VB152_D_VERIFICATION.md](docs/VB152_D_VERIFICATION.md).
The task owner confirms independent D acceptance; PR #150 merged as
`a35fb060d61f5d6db837a54aeba90467df6b3983`. The test-only Python CI repair PR #151 merged as
`246178eb679b0393c7dda3e07fc7cc613115810c`; see
[repair verification](docs/VB152_D_CI_REPAIR_VERIFICATION.md). Repair PR CI #320 and exact-main
[CI #321](https://github.com/mrtrollex/VaultBridge/actions/runs/42513741045) pass python, docker
and dashboard-e2e. Milestone 16 runtime/adapter acceptance is complete. Historical implementation
reports retain their original pending-review exclusions; they do not claim release/deployment proof.

#### Decisions and compatibility boundary

1. Extend current note/search REST routes and MCP tools; add exactly one Knowledge Query route
   and tool. Do not introduce `/spaces/{id}/notes`, a v2 API family, duplicate scoped tools, or
   a second query engine. Existing aliases and operation IDs remain registered from one function.
2. Omission on every existing operation means **default only**, with its existing wire shape,
   defaults, limits, ordering, error categories and v1 artifact behavior. Explicit scope, even
   `default`, selects the scoped contract and qualified output below. A new Query operation has
   no old wire contract: omitted scope still selects default, but always uses scoped output/budgets.
3. One startup registry generation, one authoritative resolver, and `SpaceOperations` own all
   dispatch. Domain owners retain containment, ranking, writes and provenance. Adapters validate
   transport shapes only; credentials authenticate the deployment, not a tenant or per-user grant.
4. Capture/promotion remained CLI-only in VB-152, with explicit one-space selection and v2 facts.
   VB-157 later adds named Dashboard Capture and [VB-159](#vb-159--mcp-quick-capture--p1) adds
   write-enabled named MCP Capture. Promotion remains CLI-only.
5. Defer named Dashboard interaction to a separate later contract. In named mode fence the entire
   Dashboard/session surface, rather than leave a single-vault UI attached to raw owners.
6. Do not enumerate the registry or expose labels. Callers obtain configured IDs from their
   operator and select them explicitly. Expanded discovery/diagnostics, maintenance, rebind and
   old-artifact migration remain separate contracts; none is a prerequisite for ordinary new spaces.

#### Composition inventory, activation and lifecycle

The following inventory is an acceptance checklist, including compatibility paths, not permission
to remove current single-vault behavior. All named entry points must be policy-bound or fenced.

| Entry point / current assumption | Required VB-152 disposition |
| --- | --- |
| `app/main.py:create_app`, module-level app, lifespan and dependency getters in `app/api/dependencies.py` | Named composition injects one `SpaceRuntime.operations`; no exposed raw default owners, switched-root reconfigure or second registry. Legacy injection/test seams remain compatible only in legacy mode; reject conflicting raw-owner injection in named mode before construction. |
| `app/api/notes.py` create/append/read/list, `search.py` literal/related/duplicates, versioning aliases | Every operation, including scope-omitted aliases, dispatches through SpaceOperations after resolver authorization; exact paths below. |
| `relationships.py` links/backlinks and `knowledge_hygiene.py` scan | One-space operations, explicitly projected capabilities/dialects; inherited relative paths belong only to the selected envelope. |
| New REST/MCP Query | Existing ScopedKnowledgeQuery and scoped_query; complete selection and all supplementary requirements authorized before admission/work. |
| `app/mcp_server.py:create_mcp_server`, adapter methods, all tools, resource reads, stdio `main` | Same operations/policy boundary for every dispatch, including old default resource template. Named stdio owns one runtime; old standalone default owners cannot survive beside it. |
| `app/mcp_http.py:create_mcp_http_transport`, mounted `/mcp`, SDK session lifecycle | Inject parent's exact runtime operations and limiter; no child runtime/startup, direct owner fallback or cookie authentication. |
| `app/cli.py:main`, exported `run_*` functions and lazy persisted readers | Scope-aware read/write paths use SpaceOperations; direct invocation cannot skip policy. Named status/index/rebuild/reindex are fenced below before owner/filesystem work. |
| `/ui`, `/ui/`, explicit assets, POST/GET/DELETE `/ui/session`, cookie auth branch | Named mode returns static 404 and never serves assets or creates/restores sessions; previously issued cookies grant no API access in named mode. Bearer access remains available. Legacy mode is unchanged. |
| `/health`, `/health/live`, `/health/ready`, `/privacy` | Named-safe projections below; no dependency resolving a raw default vault or global space enumeration. |
| Startup full sync, post-commit create/append/capture/promotion enqueue, watcher callbacks/debounce/recovery | Use exact runtime registry-issued bindings, SharedSemanticScheduler and SharedFilesystemWatcher. Jobs retain QualifiedPath/owner binding; no legacy BackgroundSemanticIndexer or SemanticFilesystemWatcher in named mode. |
| Startup failure, shutdown, MCP disconnect/session end, CLI exit/cancellation | Retain the same runtime and resource owners; fence/drain and propagate incomplete cleanup under ADR 0010. No second generation/replacement watcher or claim of stopped after ambiguous disposal. |

Existing scoped methods are reused. Minimal domain orchestration additions are required for
`scoped_create_note(WriteScope, request)`, `scoped_append_note(WriteScope, request)` and
compatibility dispatch for the old operations (including v1 capture/promotion). These are future
SpaceOperations work, not adapter-side owner lookup: resolve all requirements, verify exact registry
token/root identity, enter admission once, delegate to the existing local owner, preserve the result,
and enqueue only after a new durable commit. Compatibility dispatch must preserve old bounds,
scores, duplicate semantic advice and output; do not project an old request through new tighter
federation limits. Named owners remain pinned: never `reconfigure` them from legacy Settings.
V1 compatibility dispatch binds default before review/write, without adding v2 fields or digests.
The same resolver also gates legacy-mode public domain operations; legacy composition/startup and
default policy stay unchanged. No filesystem validation is retrofitted into implicit-default startup.
Add `SpaceOperations.probe_default_readiness()` for named probes: authorize the default semantic
read/index requirements, then admit once and invoke only the existing minimal owner probes; return
false for expected denial/unavailability, propagate programming failures to the safe server boundary.
The runtime-running boolean needs no registry enumeration or owner access.

**Public activation gate:** through slices A–C below, retain `require_legacy_composition()` on
every production constructor/entry point. Tests may explicitly assemble private named adapters.
Slice D may replace those guards only after the full inventory, compatibility and native acceptance
matrix passes. This is one coordinated activation decision, not a new environment toggle per adapter.
An unsupported enabled surface or incompatible injection is fatal `invalid_configuration` with
safe internal reason `named_serving_unsupported`, before storage/model/worker construction; never
ignore KNOWLEDGE_SPACES_JSON or silently drop a surface. Deliberately fenced named UI/maintenance
are supported exclusions, not unintegrated fallback. MCP HTTP being disabled by its existing setting
does not bypass integration requirements when enabled later.

Named startup uses existing VB-151 strict configuration/binding validation before allocations;
start E5 to native readiness, then E4 startup reconciliation, then open operation admission and
serve requests. Index readiness is asynchronous, not a new startup requirement. All-disabled
indexing starts no semantic model/scheduler/watcher. No adapter accesses an owner before policy;
startup's operator-only structural validation retains the accepted exception. On failure roll back
the same generation; preserve unresolved cleanup and refuse admission. Shutdown first fences new
requests/operations and indexing, closes MCP ingress/sessions, then follows SpaceRuntime's E5/E4/
operation drain/E2 order. Never double-shutdown owners independently from adapters.

Runtime admission remains one active operation and at most 64 waiters, with the existing 50 ms
cancellation polling and fixed work budgets. HTTP disconnect, MCP cancellation and CLI interrupt
signal the same operation token; waiters release capacity, and cancelled reads fail wholly. Blocking
OS/model calls drain to their safe boundary. A confirmed or uncertain write outcome takes precedence
over late cancellation: return/preserve that outcome, never invite an automatic repeat. Cleanup
failure is a safe operational failure, not permission to replace ownership or declare stopped.

#### Shared scope and result schemas

These are exact proposed wire names, independent of Python dataclass names. JSON objects for new
requests and explicit scoped branches forbid unknown/duplicate keys, non-finite numbers, coercion,
invalid Unicode and null for optional fields unless explicitly stated nullable below. Absent means
omitted; `null`, `[]`, `""`, wildcard, comma-separated IDs and host paths never mean all/default.
Transport parsers must reject foreign scope spellings rather than silently ignore them (including
scope fields on existing legacy requests). Preserve other pre-existing legacy validation behavior.

| Schema | Fields / rules |
| --- | --- |
| `SpaceId` | Exact ASCII `[a-z][a-z0-9_-]{0,63}`; no normalization or aliases. |
| `ReadScope` | Wire `spaces: [SpaceId, ...]`, raw length 1..8 before exact dedup/ASCII sort. Single-note/advisory/hygiene operations instead accept only singular `space: SpaceId` and construct a one-ID ReadScope. No singular/plural alternatives on one operation. |
| `WriteScope` | Wire `space: SpaceId`, exactly one; new explicit writes require it. Existing omitted writes use the default-only compatibility path. Never infer selection from content, portable provenance, result URI, title or approval bytes. |
| `QualifiedPath` input | `{space_id: SpaceId, path: string}`; path 1..1,024 UTF-8 bytes, owner-validated vault-relative Markdown path. It is not yet canonical. |
| `QualifiedIdentity` output | `{space_id: SpaceId, path: string}`; path is the selected owner's verified canonical relative path, `/` separators; no host root. Equal paths in different spaces remain different identities. |
| `OneSpace<T>` output | `{space_id: SpaceId, result: T}`. All primary, related, source and destination relative paths inside T inherit that one ID; pathless findings inherit it too. Never combine envelopes after dropping the ID. |
| `ScopedRead<T>` output | `{items: T[], coverage: Coverage[], state: "complete"\|"partial", ordering: "canonical_path"\|"modified"\|"semantic", result_limited: boolean}`. <=100 global items; coverage exactly one row per authorized selected ID, ASCII sorted. |
| `Coverage` | `{space_id, state: "complete"\|"partial"\|"unavailable", reasons: Reason[], semantic_index_basis: Basis, enumerated_paths: int, evaluated_paths: int, returned_candidates: int}`. Counts respectively 0..10,000 / 0..10,016 / 0..10,000, charged domain facts, not hidden-space counts. Reasons sorted/distinct; empty iff complete. |
| `Reason` | Exactly `root_unavailable`, `index_unavailable`, `discovery_limit`, `path_limit`, `alias_limit`, `content_limit`, `relationship_limit`, `semantic_limit`, `note_unavailable`. |
| `Basis` | Exactly `none`, `compatible_ready`, `compatible_previous_refresh`, `compatible_previous_error`; never synthesize ready from persisted state alone. |
| `NoteMatch` | `{identity: QualifiedIdentity, title: string, snippet: string\|null, modified: string\|null}`; list has modified and null snippet, literal has snippet and null modified, nonsemantic Query has both null. |
| `SemanticMatch` | `{identity: QualifiedIdentity, title: string, score: finite number, semantic_score: finite number, lexical_score: finite number, snippet: string, heading: string\|null}`. Preserve domain full-precision ordering; public numbers may use existing four-decimal serialization only after merge/truncation. |

No response serializes definitions/bindings/owners/dataclasses generically. Explicit allowlists only.
ScopedRead state is partial iff any coverage row is not complete; result_limited describes final
global truncation separately, not incomplete authorization or a pagination promise. Preserve exact
domain availability/discovery discard rules, fixed quotas and local semantic floors/windows. If no
selected space can execute, fail unavailable; an available empty contribution is successful empty.
No semantic-to-literal fallback, refill, expanded scope, budget redistribution or hidden-space counts.
Single explicit-space federation can return partial; direct one-note operations cannot.

#### REST surface and OpenAPI

All paths below are under `/api/v1`; shown paths are complete. Existing seven note/search
unversioned aliases remain, use the same function as v1, and accept the same explicit scope
extension. New clients use v1. No new aliases for Query, relationships or hygiene.
No route changes occur during this documentation task.

| Method / path | Stable operation ID | Proposed input | Explicit-scope response / dispatch |
| --- | --- | --- | --- |
| POST `/api/v1/notes` | `createNoteV1` | Existing CreateNoteRequest plus `space` | `OneSpace<NoteResult>`; scoped_create_note. |
| POST `/api/v1/notes/append` | `appendNoteV1` | Existing AppendNoteRequest plus `space` | `OneSpace<NoteResult>`; scoped_append_note. |
| GET `/api/v1/notes/read` | `readNoteV1` | `path` and optional singular query `space` | `OneSpace<{path, content}>`; read_note(QualifiedPath). |
| GET `/api/v1/notes/list` | `listNotesV1` | Optional repeated query `spaces`, folder, limit | `ScopedRead<NoteMatch>`; scoped_list. Example `?spaces=default&spaces=research`. |
| POST `/api/v1/notes/search` | `searchNotesV1` | `{query, folder?, limit?, spaces?}` | `ScopedRead<NoteMatch>`; scoped_literal_search, case-folded title/body semantics. |
| POST `/api/v1/notes/related` | `findRelatedNotesV1` | `{text, folder?, limit?, min_score?, spaces?}` | `ScopedRead<SemanticMatch>`; scoped_semantic_search. |
| POST `/api/v1/notes/duplicates` | `findDuplicateCandidatesV1` | Existing DuplicateCandidatesRequest plus `space` | `OneSpace<DuplicateCandidatesResponse>`; duplicates, local title advice only on explicit scopes. |
| GET `/api/v1/notes/links` | `listNoteLinksV1` | `path`, optional singular query `space` | `OneSpace<NoteLinksResponse>`; outgoing with explicit obsidian_wikilink origin. |
| GET `/api/v1/notes/backlinks` | `listNoteBacklinksV1` | `path`, optional singular query `space` | `OneSpace<NoteBacklinksResponse>`; backlinks with explicit obsidian_wikilink origin. |
| POST `/api/v1/knowledge/hygiene/scan` | `scanKnowledgeHygieneV1` | Existing KnowledgeHygieneScanRequest plus `space` | `OneSpace<KnowledgeHygieneScanResponse>`; hygiene with all supplementary capabilities. |
| POST `/api/v1/knowledge/query` (new) | `queryKnowledgeV1` | KnowledgeQueryRequest below | Always `ScopedRead<NoteMatch\|SemanticMatch>`; scoped_query. |

Scope fields are optional on existing operations; absent selects the exact legacy payload, without
new fields. Supplied plural fields on singular operations or vice versa are invalid_scope, including
when both are present. Repeated singular GET fields are invalid_scope. For explicit scope, preserve
existing create/append/title/tag/body validation and NoteResult `{success,path,status}`; read path
uses QualifiedPath's byte bound. Existing schema payloads are defined by `app/api/notes.py`,
`search.py`, `relationships.py` and `app/knowledge_hygiene_transport.py`; OneSpace wraps those exact
fields rather than redefining their semantics. Explicit duplicates accepts the old title/text/folder/
limit bounds (180/4,000/500 characters and 1..20, default 5); it executes no semantic search and
rejects a supplied min_score as capability_unavailable rather than pretending it was honored.
Omitted duplicate scope retains existing title-plus-semantic behavior and min_score handling.
Links/backlinks remain the current wikilink public subset; no origin flag or normalized relationship
API is added. Scoped Query can use both existing dialects through domain predicates.

Explicit list/literal/related limit is strict integer 1..100 with defaults 50/10/5; folder omission
means root, explicit empty is invalid, missing folder is empty, <=1,024 UTF-8 bytes. Literal query
is nonempty <=8,192 UTF-8 bytes; semantic text nonempty <=4,096; scoped min_score finite [0,1],
default 0.28. Query-string numeric parsing accepts decimal syntax once, then enforces strict bounds;
reject bool-like words, duplicate numeric/folder fields and non-finite values. Legacy omitted-scope
list limit 200, search limit 50, related limit 20 and min_score [-1,1] remain unchanged.

**KnowledgeQueryRequest:** object with optional `spaces`, `semantic_text`, `literal_text`, `folder`,
`paths`, `tags`, `metadata`, `relationships`, `limit`. Default arrays are empty, limit 20 (1..100).
Text/folder omission maps to the domain None, never explicit null. Semantic/literal byte bounds are
4,096/8,192; path/folder <=1,024. `paths` is <=64 QualifiedPaths (OR); `tags` <=16 strings (AND),
each nonblank <=1,024 UTF-8 bytes, with the existing trim/exact-dedup comparison semantics;
`metadata` <=16 `{key,operator,value?}` predicates (AND), key <=256 bytes, operators `exists`,
`equals`, `not_equals`, `sequence_contains`. Value is one ADR 0005 portable scalar, strings <=1,024
bytes, integers signed int64, floats finite, null permitted only as an explicitly supplied scalar;
exists omits value, other operators require it. Preserve ADR 0006 typed comparison and tag semantics.
`relationships` <=16 `{direction: "incoming"|"outgoing", other: QualifiedPath, origin?:
"obsidian_wikilink"|"markdown_link"}` (AND). Omitted origin requires both dialects. Paths/other IDs
must belong to the selected scope; they never expand it. An edge is local to other's space; it cannot
select an edge between two spaces. All global collection limits apply before normalization. Reuse
ScopedKnowledgeQuery validation including empty-request rejection and no bare path/relationship
predicates; no adapter expression language. Semantic text selects SemanticMatch items; otherwise
NoteMatch items. Apply exactly the existing domain operation matrix and supplementary requirements.

REST protected operations retain the shared direct-peer limiter, current/previous Bearer verifier,
headers and request observability once per request. Legacy UI-cookie authentication remains only
in legacy composition. API keys confer no policy override. Authentication/limiting precedes policy
and owner access; malformed scoped payloads must be redacted even when validation occurs first.
Responses for new/scoped content use `Cache-Control: no-store`; no credential or grant in URLs.

OpenAPI generation documents all additions, strict scopes, response alternatives and errors with
safe examples and stable existing IDs. Existing response models become explicit legacy-or-scoped
unions selected by scope presence; defaults are documented per branch, never legacy field coercion
into scoped limits. Query's output union is selected by semantic_text. `/docs`, `/redoc`,
`/openapi.json` stay disabled; generated schemas are test artifacts. The checked-in external ChatGPT
Action schema/operation subset stays unchanged; external client migration is not inferred.

#### Domain-to-transport error contract

For new/scoped REST failures return exactly `{detail: code}` (no input echo). MCP tool failures use
`isError=true` with one static text `code: Operation failed.`; resource failures follow the privacy
rule below. JSON CLI scope failures use `{category: code}` and the exit below. No raw exceptions,
validation input arrays, unavailable root names, note existence or registry membership in errors.

| Domain / boundary | Public code | HTTP | CLI exit |
| --- | --- | --- | --- |
| invalid_scope; conflicting/oversized/empty/malformed selection | invalid_scope | 422 | 2 |
| InvalidKnowledgeQuery / strict request validation | invalid_request | 422 | 2 |
| KnowledgeHygieneError with reason invalid_request | invalid_request | 422 | 2 |
| KnowledgeHygieneError with reason scan_unavailable | space_unavailable | 503 | 1 |
| NoteUnavailableError escaping a scoped owner operation | space_unavailable | 503 | 1 |
| unknown_or_denied_space | scope_not_allowed | 403 | 2 |
| unsupported_capability / unsupported_dialect / indexing_disabled / incompatible_semantic_configuration | capability_unavailable | 409 | 2 |
| VaultValidationError / unsafe_scope / containment escape | invalid_path | 400 | 2 |
| NoteNotFoundError, only after complete authorization | note_not_found | 404 | 1 |
| NoteConflictError | note_conflict | 409 | 1 |
| NoteTooLargeError | size_limit | 413 | 1 |
| unavailable_space (including saturated admission or stopping), semantic_unavailable | space_unavailable / semantic_unavailable respectively | 503 | 1 |
| operation_cancelled before write outcome | operation_cancelled | 503 if still connected; otherwise no response | 1 |
| invalid_configuration | invalid_configuration | Startup failure; no serving response | 2 |
| unexpected programming/serialization failure | internal_error | 500 | 2 |

The three owner-exception rows apply to new/scoped calls, including explicit `default`;
new Query with omitted scope still uses its scoped contract. REST uses
`{detail: "invalid_request"}` or `{detail: "space_unavailable"}` with the status above. MCP tools
on both transports use `isError=true`, exactly one text content item containing respectively
`invalid_request: Operation failed.` or `space_unavailable: Operation failed.`, and no structured
success content. JSON CLI uses `{category: "invalid_request"}` (exit 2) or
`{category: "space_unavailable"}` (exit 1); human CLI uses the same category in its static stderr
error. These reuse the existing invalid_request and space_unavailable public vocabulary; introduce
no new code or transport-specific alias. Scan/note availability is operational failure, not invalid
input, note-not-found, successful empty, or internal_error. MCP resource reads retain the uniform
note_resource_unavailable representation defined below, rather than exposing tool error details.

On existing operations, omitted scope remains the legacy-default branch, even in named
composition; do not apply these new owner-exception projections to it. The existing compatibility
outcomes are:

| Legacy owner failure | REST | MCP tools | CLI |
| --- | --- | --- | --- |
| KnowledgeHygieneError(invalid_request) | 422, `{detail: "invalid_request"}` | isError with `validation_error: Tool arguments are invalid.` | Exit 2; stderr `Knowledge hygiene failed: invalid_request.` and empty stdout, including --json. |
| KnowledgeHygieneError(scan_unavailable) | 503, `{detail: "scan_unavailable"}` | isError with `hygiene_unavailable: A bounded hygiene scan is unavailable.` | Exit 1; stderr `Knowledge hygiene failed: scan_unavailable.` and empty stdout, including --json. |
| NoteUnavailableError | Preserve current operation-specific handling: no dedicated entry in the legacy vault HTTP handler; a directly escaping instance can reach the existing server-error boundary (hygiene route: 500/internal_error). | A directly escaping instance retains existing internal_error tool handling; resource reads retain note_resource_unavailable. | Preserve command-specific handling: search/related catch VaultServiceError as exit 1; an uncaught instance, including one escaping the hygiene adapter, retains the CLI main failure boundary/exit 2. |

Owner conversions/omissions remain authoritative: for example hygiene converts snapshot
VaultServiceError (including NoteUnavailableError) to KnowledgeHygieneError(scan_unavailable),
and federation may consume note unavailability into its existing coverage. Map the exception that
actually escapes SpaceOperations; do not reinterpret successful partial evidence or inspect raw
exception messages. Catch KnowledgeHygieneError by its reason and NoteUnavailableError by type
before generic runtime/vault/programming-error fallbacks. SpaceOperations.hygiene delegates owner
validation/scan failures unchanged; _safe_local_errors also converts UnicodeError to
NoteUnavailableError. Its OSError-to-unavailable_space conversion already reaches the same public
space_unavailable mapping. Thus future scoped transport projections require no change to domain
exceptions, authorization, owner semantics or legacy failure behavior.

Existing auth/configuration/429 behavior and Retry-After/WWW-Authenticate/request ID headers retain
their current boundaries. Existing omitted-scope errors retain transport categories; new policy
denial/unavailability in named mode uses this table because legacy clients cannot bypass default
policy. Expected operational errors are sanitized at source-facing transport boundaries. Do not
preserve raw exception interpolation from old semantic HTTP errors when dispatching named owners.
Cancellation/descriptor mismatch/denial never becomes partial success. No 206/207 status or HTTP
retry instruction for partial results. Partial successful results use 200 and explicit coverage.
Capture/promotion keep their existing operational categories/committed/index evidence and 0/1
outcomes; scope/configuration failures use 2, never claim committed=false proves no possible commit.

#### MCP tools, resource identities and transport parity

Reuse existing `list_notes`, `read_note`, `search_notes`, `related_notes`, `duplicate_candidates`,
`note_links`, `note_backlinks`, `knowledge_hygiene_scan`, and optional `create_note`, `append_note`.
Add **only** `knowledge_query`. Tool argument objects are the corresponding REST operation bodies
or GET query objects above; mappings are `search_notes.query`, `related_notes.text` and the same
`space` versus `spaces` fields. List accepts JSON `spaces` array, not repeated query syntax.
Existing omitted arguments/defaults and old structured results remain unchanged. No list_spaces,
index/health/capture/promotion tool, prompts, registry resource or parallel scoped tool family.
Explicit result shapes use the same OneSpace/ScopedRead schemas. On explicit list/literal/semantic
items add `resource_uri: string` beside identity; on explicit read add `resource_uri` and
`mime_type: "text/markdown"` inside result, matching old MCP metadata semantics. Explicit duplicate
items also retain resource_uri inside their one-space envelope. New Query items have resource_uri
as well. Do not emit a legacy default URI for a non-default item.

Preserve `vaultbridge://note/{path}` as a **default-only** resource template, including old URI
encoding/validation and MIME/text content. Add exactly one template
`vaultbridge://space/{space_id}/note/{path}`, name `space_note`, MIME `text/markdown`.
Emit the latter for all explicit scoped results, including explicit default. Space ID is the strict
ASCII ID; encode the entire canonical relative UTF-8 path as one RFC 3986 percent-encoded component
(unreserved characters literal, all other bytes uppercase `%HH`, slash encoded `%2F`). Decode once,
validate path/containment via QualifiedPath/SpaceOperations.read_note, and require canonical URI
re-encoding equality. Reject malformed escapes, double-encoding aliases, query/fragment/userinfo/
port, alternate authority, embedded raw slash and noncanonical ID; never interpret encoded roots.
Old template's path spelling semantics are not retrofitted to this new strict template.

Resource reads always authorize read_note for the selected one ID, then use admission and verified
owner read. Validly shaped denied/unknown/missing/unavailable resources all return the same static
`note_resource_unavailable: Note resource is invalid or unavailable.` without echoing URI or path;
malformed new resource identifiers use that same response. Protocol errors retain existing SDK
privacy middleware; tool validation and scoped domain failures follow the table. Existing unscoped
tool error codes and old resource behavior remain compatible. Resource listing/templates never
enumerate space membership, labels or Markdown; resource_uri is a locator, never an authorization.

Stdio retains local trusted-process access and its existing process-local operation limiter; no
Bearer requirement is added. Streamable HTTP remains opt-in, stateless `/mcp`, same Host/Origin
allowlist, current/previous Bearer auth on every request, shared direct-peer HTTP limiter once, no
UI-cookie substitute or per-tool second HTTP limiter. Both transports use the exact same resolver,
argument projection and domain execution. `MCP_WRITE_ENABLED=false` still omits create/append tool
registration; true permits only the selected policy/capability, not broad write access. Read-only/
write annotations stay accurate; tool availability is not a policy grant.

Named stdio's runtime startup reconciliation is explicit background indexing permitted only by
read+index policy; disabled owners remain inert even if old rows exist. HTTP shares parent runtime.
To avoid two processes owning the same writable derived state, named stdio is operated instead of
the serving application, not beside it. No cross-process lock or new coordination is claimed.
Legacy stdio's persisted read-only behavior and write opt-in lifecycle remain unchanged.

#### CLI commands, selection and offline boundaries

Keep `python -m app.cli` and existing commands/positional arguments. Add these flags only:

| Command | Proposed additions / behavior |
| --- | --- |
| `search QUERY`, `related TEXT` | Repeatable `--space ID` builds ReadScope (1..8 raw); `--json` selects ScopedRead JSON for explicit scopes, matching REST items without resource_uri. Existing folder/limit/min-score flags have scoped bounds only when selection is explicit. |
| `query` | Repeatable `--space ID`, `--json`; preserve existing semantic/literal/folder/tag/limit flags. Existing `--path PATH` stays valid for default-only omission or exactly one effective explicit space, inheriting it. Add repeatable `--qualified-path JSON` for a QualifiedPath; forbid mixing the two forms. Add `--request-json` to read one full KnowledgeQueryRequest from stdin for typed metadata/relationship predicates. It is mutually exclusive with query-content flags; --space may supply selection only if the JSON omits spaces, otherwise reject conflicting selectors. Always use scoped output for explicit scope or --request-json, legacy output otherwise. |
| `hygiene scan` | Singular nonrepeatable `--space ID`; preserve all group/candidate/index/json options. Explicit output is `OneSpace<existing hygiene result>`. |
| `capture` | Singular nonrepeatable `--space ID`; same bounded stdin capture object. Explicit selects v2; omitted selects default v1, including in named composition. Output remains JSON, explicit `OneSpace<CaptureEvidence>`. |
| `promote review --source-path PATH --capture-id ID` | Singular nonrepeatable `--space ID`; existing --candidate-limit and --destination retained. Explicit scoped review requires --destination (chosen create or append path), returns `OneSpace<ReviewEvidence>` with provenance_version=2. Source and destination inherit the selected ID. |
| `promote apply` | Singular nonrepeatable `--space ID`; unchanged bounded stdin decision fields below. Explicit selects scoped v2 binding, omitted default v1. Output JSON `OneSpace<PromotionEvidence>` only when explicit. |
| `status`, `index`, `index check`, `index rebuild`, `reindex` | Legacy mode unchanged, including aliases and 0/1/2 conventions. Named mode is unsupported even for default/omission: fail invalid_configuration (2) before registry root probes, owner construction, DB/model/watcher work. No --space/--all/--force addition. |

No new CLI note CRUD/list/links/discovery command. JSON stdin limits for --request-json, capture
and promotion apply are 1,048,576 bytes before parsing; reject duplicate keys, non-finite values,
invalid encoding, trailing objects/data and excessive structural nesting using the existing bounded
portable/domain validation. --qualified-path parses one object with the same strict QualifiedPath
schema; count before dedup and never split space/path on punctuation. Bare --path in a multi-space
selection is invalid_scope even if its text occurs in only one space. Omitted query scope cannot
be expanded by qualified path or relationship selectors. JSON request mode uses the same new Query
schema and validation as REST/MCP, including default-only omission and empty-request rejection.

Human output for explicit scopes prefixes every result with JSON-escaped `[space_id] path`, escapes
terminal controls in all displayed titles/snippets/paths, and prints a coverage line per selected ID
with state/reasons/basis plus global result_limited. Hygiene keeps the one-space header even for
pathless findings; Query preserves semantic scores. Never collapse equal relative paths across IDs.
--json emits exactly one allowlisted JSON result object to stdout, errors as category-only objects;
static human errors go to stderr. Capture/promotion keep JSON as their existing default. Existing
omitted-scope human formatting stays unchanged. Without explicit --space, the new --json option
on search/related serializes the corresponding legacy REST `{query,results}` / `{text,results}`
payload; on existing CLI query it serializes `{matches:[{canonical_path,final_score,semantic_score,
lexical_score}],ordering,semantic_index_basis}` from KnowledgeQueryResult, nullable scores included.
It does not select scoped budgets. --request-json always selects scoped output/budgets, even with
omitted spaces. Successful partial/empty read or confirmed write
is exit 0; operational inability/commit_unknown is 1; invalid/denied/capability/config/programming
failure is 2 as above. Existing legacy command exit classifications remain unchanged.

All CLI commands remain local and require the serving application/stdio runtime stopped when they
could touch the same derived state; no HTTP client, daemon RPC, new lock or stopped-service detector.
Named reads use inspection-only composition where sufficient (hygiene, promotion review and
nonsemantic reads); semantic CLI uses a selected, persisted read-only owner view with shared domain
federation/admission and **no startup sync**, database initialization, model download or watcher.
If a required persisted index/model is unavailable, fail/cover unavailable rather than rebuild it.
Named writes use the existing runtime lifecycle so qualified post-commit enqueue can drain before
exit; unselected enabled spaces retain runtime's established startup reconciliation semantics, with
only operator-policy-authorized index work. No command narrows/rebuilds the registry or forges grants.
These composition profiles must be implemented/tested in SpaceOperations/runtime owners, not by
CLI loading chunks or inventing an adapter-local authorizer. Maintenance's separate missing contract
does not permit named use of old direct-owner index functions.

#### Writes, approval and v1/v2 compatibility

Create/append accept exactly one WriteScope; capabilities are respectively create_note/append_note
plus read+write policy and existing transport enablement. Retain existing title/tags/body size,
dedupe, conflict and containment checks. No delete, move, overwrite, arbitrary Markdown write or
backlink insertion is added. A committed write cannot be repeated/failed because enqueue failed.

Capture stdin keeps required `{content,state,capture_id,captured_at}` and optional title/source/
tags/capture_type/metadata from VB-131; content <=65,536 UTF-8 bytes, canonical UUIDv4 and UTC
second timestamp, existing metadata and max-note limits unchanged. Portable capture_space_id and
capture_provenance_version are reserved output facts, never input selectors. CaptureEvidence is
the existing `{category,committed}` with capture_id/path/index_state on confirmed outcomes; the
explicit OneSpace adds the bound ID, never content. Explicit default also creates v2. Omitted
capture remains v1, default only, with unchanged bytes/idempotency.
Explicit capture delegates to `SpaceOperations.scoped_capture`; explicit review delegates to
`scoped_promotion_review`, and append destination inspection to `scoped_promotion_destination`.

Scoped promotion review requires read+promotion, and duplicate_candidates only when requested;
apply reauthorizes read+write+promotion, not an additional create/append capability. ReviewEvidence
retains existing category/source_path/capture_id/capture_state/metadata/body/source_sha256/
evidence_state/evidence and optional destination `{destination,markdown,sha256}`; explicit review
adds provenance_version=2. Optional duplicate evidence remains local nonsemantic advice, never a
destination selector. The explicit destination string is retained by ScopedPromotionReview even
when the create target is absent; do not inspect an absent create target as an existing append note.

Apply stdin keeps exactly the existing required source_path, capture_id, expected_source_sha256,
approved_content, action (`create`|`append`), destination, promotion_id, approved_at, transfer_fields;
create additionally requires expected_destination=`absent`, append instead requires
expected_destination_sha256. Preserve UUID/time/hash/content/transfer rules, including <=65,536
approved-content bytes. The CLI --space supplies the only scope; no source_space/destination_space
override or serialized AuthorizedSpaceBinding is accepted. Do not trust a client-supplied digest
as an approval token. In the current process, reconstruct the same-space scoped review with the
chosen destination, call scoped_promotion_decide with the exact approved request, then
scoped_promotion_apply on that registry-bound decision. Recheck hashes/bytes/policy immediately
before commit using existing coordinated primitives. No durable approval cache/session is added.
Restart requires reconstruction and reauthorization, never reuse of an old registry binding.

PromotionEvidence retains category/committed and confirmed source_path/destination/capture_id/
promotion_id/index_state, inside OneSpace only when explicit. V2 digest/manifests retain exact
provenance_version/source_space_id/destination_space_id and portable fields from VB-151 F.
Source and destination must have the same exact ID; cross-space proposals fail before reads.
V1 artifacts are accepted only on the unscoped legacy-default flow; v2 only on explicit matching
scope, including default. No copied artifact establishes authorization, automatic v1-to-v2
conversion, cross-space retry, root rebind or destination inference. Preserve commit_unknown,
same-ID conflict/replay rules, exact approved-content binding and cooperating-writer limitations.
Index callbacks use that exact binding/QualifiedPath only after a new durable commit; indexing
disabled creates no work, including when old index rows exist. No automatic retry of an uncertain
write and no successful-shutdown claim from completed futures alone.

#### Dashboard, health, discovery and privacy

**Dashboard deferred:** current UI assumes default-relative result identity, a global overview and
same-origin session access. A safe named selector/result/session design is a separate vertical UI
task; adding a visual dropdown here would not establish those contracts. Legacy mode keeps all UI,
session, search, hygiene and overview behavior. Named mode is API/MCP/CLI-only: `/ui` and everything
under `/ui/` (including session methods/assets) return static 404 with no-store before session/body/
owner work. Ignore existing UI cookies for REST auth in named mode; require Bearer. This fence is
mandatory before named activation and may not be disabled with a cookie, query parameter or proxy
root_path. Operators choose legacy configuration for the current dashboard. No named UI selection,
persisted session space, dashboard counts or automatic redirect to another space is implemented.

Public `/health/live` stays dependency-free `{ok:true}`. Named `/health` becomes only `{ok:boolean}`
(runtime admission running); it exposes no per-space counts/state, labels/IDs or roots. Its generated
schema distinguishes legacy HealthResponse from this named minimal object; legacy /health rich
fields/semantics are unchanged. Named `/health/ready` keeps `{ready:boolean}` and 200/503: false
unless runtime admission is open and default is authorized for read+semantic_retrieval+indexing
and can execute the existing minimal vault/semantic probe. This default-only readiness does not
claim all configured spaces are available, and never falls back to another space. Resolve policy
before any probe; denial/disabled capability returns false without owner work. Keep probes cheap,
side-effect-free and unversioned, with normal middleware and no extra per-probe events. `/privacy`
remains static, public and schema-hidden. No scoped health query or public registry listing.

Safe operational information is limited to authorized result identity, exact selected-space coverage
and existing one-space hygiene index evidence. Health cannot reveal unavailable space membership
or total hidden-space counts. No public space discovery endpoint/tool/CLI or label exposure is
selected, even for read-allowed spaces; operator labels have no publication approval mechanism.
Roots/data paths, configured denied IDs, root hashes/binding tokens, DB locations, raw index metadata,
worker/native handles and unselected index state never cross the boundary. IDs in caller-supplied
requests may themselves be private: do not echo them in errors or routine logs. Unknown/denied have
identical status/body/error timing paths up to inevitable runtime variability; no existence claim.
Authorized coverage may name an unavailable selected ID, never an unselected or denied one.

Use allowlisted static categories/counts and operation/route names in diagnostics. No note/query/
capture/approved text, titles/tags/source URLs, scope lists/IDs/labels, relative paths, absolute paths,
validation input, symlink targets or raw exception messages in new/named routine logs. Preserve
legacy logging contracts in legacy mode. Host/proxy access logs remain separately operated; client
documentation must warn that GET path/scope parameters can appear there, without claiming application
middleware controls external logs. Do not introduce a new logging field or background request context.

#### Security and compatibility acceptance matrix

Each implementation slice must supply executable denial/failure evidence, not only schema checks.

| Area | Required acceptance evidence |
| --- | --- |
| Selection / authorization-before-work | Unknown vs denied identical safe results; malformed/empty/>8 raw/duplicate/conflicting selectors; one valid plus one denied rejects whole request before root/DB/model/parser/admission work. Duplicate IDs within raw bound dedup exactly. Default denied/unavailable never falls back. |
| Capabilities | Supplementary Query/hygiene/promotion requirements on every selected space checked before work; indexing disabled never searches/initializes/enqueues/watches old state; MCP write opt-in adds no authorization. |
| Containment / identity | Same relative paths across spaces stay distinct; traversal, absolute/UNC/device path, cross-root symlink/junction, encoded URI and replacement-root cases fail closed even when both spaces selected. Local relationships/duplicates never discover another root. |
| Coverage / ranking | Available-empty success vs all-unavailable failure, one/many partial contributions, unchanged domain reason/count/basis projection and discard rules, fixed quotas, no semantic fallback/refill; deterministic qualified ties and full-precision merge before rounding. |
| Admission / cancellation / cleanup | Saturation, waiter cancellation/disconnect/interrupt, startup/MCP failure rollback and concurrent shutdown; no read partial success on cancellation; confirmed/uncertain writes survive late cancellation; no false stopped, unsafe numeric close retry or replacement generation. |
| Background behavior | Watch/startup reconciliation precedes admission, qualified commit enqueue reaches exactly its owner, disabled/denied no work, queue/recovery bounds remain VB-151's, no legacy worker/watcher beside shared runtime. |
| Writes / artifacts | Exact v1 default bytes/digests/replay parity; explicit default/non-default v2 round trip, stale source/destination and registry rejection, copied v1/v2 and cross-space replay denial, create/append conflict/dedupe, commit_unknown and enqueue failure preserve durable outcome. |
| REST / MCP / CLI parity | Frozen old route/operation IDs/schema fields/defaults/errors/auth/aliases and tool/resource/CLI outputs; explicit scoped equivalent request gives equivalent domain identities/coverage on both MCP transports and REST/CLI; strict validation cannot leak supplied values. |
| Dashboard / health | Full existing legacy UI backend/session/browser regression; named /ui prefix/session/cookie fence through root_path and method variations; minimal public health has no registry/label/index-count leak; readiness denial has zero probes. |
| Platform / baseline | Windows plus actual native WSL/Linux runs (not mocked POSIX) for path/native lifecycle, cancellation, watcher and containment matrix; exact 13-case semantic and v1 reference parity from VB-151 G. Report platform skips and required missing evidence; no CI/browser/deployment claim without execution. |

Retain ADR 0010: certified-safe no-allocation failures are retryable, ambiguous ownership may remain
permanently stopping with bounded retained records, and process exit is not successful in-process
shutdown. Native tests cover before/after opaque release, same/different-object numeric reuse, final
proof disposal and independent safe cleanup. No contract here adds universal cleanup liveness,
hardlink/hostile-writer isolation, cross-process locking, atomic multi-root snapshots or wall-clock
latency guarantees. Local CPU embeddings, SQLite and Markdown authority remain unchanged.

#### Independently reviewable implementation slices

All slices use task -> implementation -> agent_finish -> separate fresh review. Each has a complete
executable vertical path in private tests before production activation; no disconnected public stub.

| Slice | Exact deliverables / dependencies | Activation / acceptance / tests | Compatibility and exclusions |
| --- | --- | --- | --- |
| **A — Policy-bound read integration** | Depends on accepted design and merged VB-151. Domain compatibility dispatch, strict shared scope/result/error projection; existing REST and both MCP read tools/resources plus CLI search/related/query/hygiene through operations; named health/UI/maintenance fences and injection validation. Private end-to-end default/explicit read, coverage, URI and denial paths. | Keep all public named startup guards. Windows/WSL owner-spy no-work tests, same-path identities/URI attacks, partial availability, cancellation/saturation; frozen legacy API/MCP/CLI and health/UI regressions. No guard removal to demonstrate endpoints. | Existing omitted behavior unchanged; no new Query REST/tool yet, no scoped writes, no maintenance/discovery/UI support. A's CLI scoped reads must prove read-only persisted composition; otherwise A is incomplete. |
| **B — End-to-end Knowledge Query** | Depends A. New POST /api/v1/knowledge/query + knowledge_query tool + CLI --request-json/qualified selectors, shared ScopedKnowledgeQuery projection, OpenAPI and full result/error/coverage parity. | Named serving still guarded. End-to-end live eligibility/typed predicates/both dialects/semantic basis/partial discard and denial tests, all bounds, exact 13-case ranking parity on Windows/native WSL. | No legacy query CLI expansion without explicit flags; no graph/cross-space edges/ranking or index schema change. |
| **C — End-to-end authorized writes** | Depends A+B and VB-151 F. scoped_create_note/append_note and v1 compatibility orchestration; REST/MCP existing create/append; CLI capture/promotion v2 scope/review/decide/apply and bound enqueue/drain. | Named serving still guarded. Both platforms test capability/opt-in/zero-work denial, exact approval/source/destination/replay, v1/v2 parity, races/uncertain commit/cancellation and index callback isolation. | No REST/MCP capture/promotion, destination inference/conversion/move/delete/rebind or new write setting. No one-surface named activation. |
| **D — Coordinated public composition and activation** | Depends accepted A+B+C and inventory-complete evidence. Replace public guards with runtime-aware composition, parent/shared MCP lifecycle, named stdio ownership, CLI profile dispatch, background wiring, named UI/maintenance fences and operational client docs. | Enable named mode only here, after every row is covered or deliberately fenced. Execute full Windows/native WSL integration, lifecycle fault matrix, all legacy contracts, frozen schemas/IDs, 13-case/v1 exports, browser regression for legacy Dashboard and named fence tests. Run change-aware completion workflow; separate fresh acceptance required. | Legacy startup/defaults stay unchanged. Named dashboard/discovery/maintenance remain unavailable by contract. No deployment/release/packaging, dependencies, DB migrations or accepted ADR change. |

**Remaining activation gates:** the contract and Slices A/B/C are independently accepted and merged
(task-owner confirmation). Slice D implements production composition; its complete cross-surface
native matrix must pass and a separate fresh independent acceptance review remains required.
The read-only CLI composition and its complete supplementary preflight retain the full registry.
A failed/unavailable required check blocks activation. No unresolved API spelling or policy decision
is delegated to individual adapters; if existing owner contracts cannot implement this projection,
stop for a contract amendment, not a fallback. Future named Dashboard, registry/label/diagnostic
exposure, operator-facing rebind, old-artifact migration and named maintenance tooling require
separate contracts; none may be smuggled into these slices or interpreted as permission to bypass
the fences. Accepted ADRs remain unchanged.

---

### VB-153 — Post-Knowledge-Spaces Release Readiness and Version Reconciliation — P1

> Historical planning record from 2026-11-11. The original status and ordered tasks below are
> retained as written. v1.5.0 has since been published; use the current-work entry point and
> release ledger for current status. This notice does not assert that all operator gates closed.

**Status:** Documentation plan implemented; separate fresh acceptance pending. No release executed.
The corrected task-owner instruction preserves published v1.4.0 (2026-10-10), source
`16488735e7a19a6283707a1b6995249432916ca8`, tag and GHCR identities. VB-151/VB-152 acceptance
and exact-main CI #321 do not qualify a new deployment. Current metadata remains 1.4.0.

**Recommendation:** qualify accepted current functionality as provisional v1.5.0. Historical
v1.4.0 publication is complete; never retag/republish it with Knowledge Spaces. The rationale,
alternatives, reusable versus old-source/image evidence, missing gates, TrueNAS separation and
STOP conditions are in [VB153_RELEASE_READINESS.md](docs/VB153_RELEASE_READINESS.md).

**Ordered next tasks:** (1) exact RC/stable release preparation and version alignment;
(2) explicitly authorized RC publication and immutable-image verification including named adapters;
(3) bounded disposable deployment/restart/recovery canary; (4) stable metadata preparation and
explicitly authorized stable publication, followed by exact stable-image and alias verification.
Each task's dependencies/checks/evidence/exclusions are defined in the readiness plan. Preparation
does not authorize publication. Existing accepted evidence is reused only with verified applicability.

**Acceptance:** reconcile current release/named-source status while preserving historical records;
document the four-class evidence ledger and minimal execution plan; pass documentation consistency
and workflow checks; regenerate `.agent/review_packet.md` and stop for separate acceptance.
No runtime/test/version/ADR/dependency/package changes, deployment, tags/releases/images/aliases,
production access, commits/pushes/PRs, reviewer launch or subagents.

## Release history

### v1.2.0 release

**Status:** Published and independently verified on 2026-09-20.

Stable GitHub Release `v1.2.0` and its GHCR image were published from release source commit
`375bf484fbe6a302424951d33c701f6fd9773e3f`. Exact-source CI, the recovered publication workflow,
all stable aliases and OCI metadata, anonymous exact-digest pull, both MCP transports, and the full
immutable-image functional gate pass. The durable record, including the initial pre-publication
workflow failure and the distinct workflow hotfix commit, is in
[`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md#v120-release-evidence).

At the `v1.2.0` release point, the accepted TrueNAS Community App was still on application image
`1.1.0`; that release did not update the catalog or close VB-082. Its edit-persistence,
ixVolume-uninstall, valid-prior-state upgrade, and rollback gates remain open. Upgrading the
VaultBridge application from `v1.1.0` to `v1.2.0` performs one safe automatic derived-index rebuild;
Markdown and the SQLite schema remain unchanged.

### v1.2.1 release

**Status:** Published as a stable GitHub Release on 2026-09-20.

Package, FastAPI, and MCP server metadata target `1.2.1` at release source commit
`59666d75b6ec1d4ca01430d61669f212d46180b5`. This backward-compatible patch contains only the
already-merged dashboard favicon and two sanitized real TrueNAS canary screenshots. It adds no API,
MCP tool, data format, migration, semantic-index contract, configuration, or deployment architecture
change.

Release-triggered workflow run `35507290152` passed release-source verification, GHCR image
publication, and stable-alias publication. The release did not update the accepted upstream TrueNAS
catalog, which at that release point was package `1.0.0` with application image `1.1.0`.

### v1.3.0 release

**Status:** Published and independently verified on 2026-09-25.

Package, FastAPI, and MCP server metadata target `1.3.0`. This published backward-compatible feature
release collects the completed VB-100 through VB-106 work: Obsidian wikilink parsing/resolution,
outgoing links and backlinks, REST and MCP relationship tools, the dashboard Relationships UI,
graph-aware retrieval evaluation, default-off MCP `create_note`/`append_note`, and first-class
TrueNAS MCP configuration source. The graph-aware evaluation did not change production ranking.

Stable GitHub Release `v1.3.0` and its GHCR image were published from release source commit
`a7e14ece0de74632d1d9be599d53678931dc64b3`. Workflow `36019163750`, all stable aliases, OCI
metadata, anonymous exact-digest pull, MCP read/write smoke, and the full immutable-image functional
gate pass. Durable evidence is in
[`docs/RELEASE_CHECKLIST.md`](docs/RELEASE_CHECKLIST.md#v130-release-evidence).

At the v1.3.0 release inspection, upstream TrueNAS package `1.0.2` selected image `1.3.0`; its form omitted
the first-class MCP fields. Delivering those fields and completing live TrueNAS lifecycle validation
remain separate from the application release.

---

## Historical Codex sequence

This retained sequence predates v1.5.0 publication and contains then-current status statements.
It is historical evidence, not current task-selection advice. Use the current-work entry point.

```text
VB-001 ✓
→ VB-002 ✓
→ VB-004 ✓
→ VB-003 ✓
→ VB-005 ✓
→ VB-010 ✓
→ VB-011 ✓
→ VB-012 ✓
→ VB-013 ✓
→ VB-015 ✓
→ VB-020  ✓
→ VB-021  ✓
→ VB-022  ✓
→ VB-024  ✓
→ VB-040  ✓
→ VB-041  ✓
→ VB-042  ✓
→ VB-044  ✓
→ VB-045  ✓
→ VB-050  ✓
→ VB-051  ✓
→ VB-056  ✓
→ VB-057  ✓
→ VB-058  ✓
→ VB-059  ✓
→ VB-060  ✓
→ v1.0.0 ✓
→ VB-070 ✓
→ VB-071 ✓
→ VB-072 ✓
→ VB-073 ✓
→ VB-074 ✓
→ VB-075 ✓
→ VB-076 ✓
→ VB-080 ✓
→ VB-081 ✓
→ VB-082 PRE-UPSTREAM GATES ✓
→ VB-083 ✓
→ VB-082 POST-MERGE LIFECYCLE VALIDATION IN PROGRESS / PARTIAL
→ VB-090 ✓ (independent MCP design track)
→ VB-091 ✓ (not NEXT)
→ VB-092 IMPLEMENTED
→ VB-093 ✓
→ VB-100 ✓
→ VB-101 ✓
→ VB-102 ✓
→ VB-103 ✓
→ VB-104 ✓
→ VB-105 ✓ (production ranking not supported)
→ VB-106 ✓
→ v1.2.1 ✓
→ v1.3.0 ✓
→ VB-110 ✓ (accepted portable PKM document model / ADR)
→ VB-111 ✓ (bounded YAML frontmatter parsing)
→ VB-112 ✓ (portable aliases and tags projection)
→ VB-113 ✓ (contained standard Markdown note relationships)
→ VB-114 ✓ (normalized multi-dialect relationship domain view)
→ VB-120 ✓ (accepted bounded Knowledge Query capability / ADR)
→ VB-121 ✓ (bounded Knowledge Query domain runtime and evaluation)
→ VB-122 ✓ (read-only bounded Knowledge Query CLI adapter)
→ VB-130 ✓ (accepted Knowledge Capture and provenance model / ADR)
→ VB-034 (optional opt-in write task)
```

VB-057 through VB-060 close the confirmed containment, native-Windows test-portability,
release-version alignment, and repository-exposure-safety blockers. Stable `v1.0.0` and its final
distribution gates are complete; immutable evidence remains recorded in `docs/RELEASE_CHECKLIST.md`.

VB-070 through VB-076 complete the bundled Web Dashboard architecture, shell, public health-backed
Overview, protected literal/semantic Search, usability/accessibility/image hardening, publication,
and the persistent HttpOnly session replacement. VB-080 completes the version-neutral Community
App packaging design, and VB-081 is
complete with the released `1.1.0` image, current upstream metadata, officially generated artifacts,
and Docker-backed render/deploy validation. VB-083 is complete after PR #5805 review/merge, accepted
source and generated-entry verification, and operator-confirmed Discover Apps availability. The
accepted package uses the reviewer-provided CDN icon and default Web UI port `30491`. VB-075 is
complete with exact-source CI and full exact-image functional runtime evidence. VB-023 retrieval benchmarking is
complete. VB-032 defines the design for VB-033. VB-055 remains optional
and is not a dashboard prerequisite. Milestone 9 is **UPSTREAM ACCEPTED / POST-MERGE VALIDATION IN
PROGRESS**. VB-082 remains partial: the initial catalog install/form/masking/Portal, Host Path,
ixVolume configuration, healthy-vault, and rotation-migration checks are operator-confirmed, while
edit-form persistence, ixVolume uninstall semantics, a valid prior-state upgrade, and rollback remain
open. VB-090 and VB-091 complete the read-only stdio MCP design and implementation. VB-092 adds the
opt-in read-only Streamable HTTP path, and VB-093 completes its container CI validation. This does
not establish production TrueNAS runtime behavior. A separate isolated TrueNAS source-build smoke
also passed against synthetic data without using the production vault. The favicon-and-screenshot-only
`v1.2.1` patch and `v1.3.0` release from source
`a7e14ece0de74632d1d9be599d53678931dc64b3` remain historical evidence in
`docs/RELEASE_CHECKLIST.md`. Published stable is now v1.4.0 from
`16488735e7a19a6283707a1b6995249432916ca8`. Upstream package 1.0.11 selects image 1.4.0 at the
2026-11-11 pin, still without dedicated MCP fields. VB-082 lifecycle gates remain open; VB-153
defines the provisional v1.5.0 preparation/qualification sequence. Milestone 11 is complete as a read-first relationship track; VB-105 records evaluation
evidence but does not support a production graph-ranking change, while VB-106 adds default-off MCP
write parity and first-class TrueNAS MCP configuration source. VB-033 is scoped by VB-032, and
VB-034 remains a later, opt-in write capability. VB-110 accepts ADR 0005 as the portable PKM
document-model contract. VB-111 implements its bounded read-only YAML frontmatter parser, and
VB-112 implements immutable field-local alias/tag projection without changing public behavior, and
VB-113 implements bounded contained standard Markdown relationships at the domain layer without
changing wikilink-backed public adapters. VB-114 completes the Portable PKM milestone with an
immutable live normalized relationship view and no public adapter or persistence change. VB-120
accepts ADR 0006 as the bounded Knowledge Query domain contract. VB-121 implements that contract as
an immutable domain-only runtime with live eligibility before unchanged semantic ranking, bounded
safe failures, and no persistence. VB-122 exposes only its accepted read-only CLI subset without
adding another query implementation or any REST, MCP, dashboard, persistence, or write surface.

Do not infer scope from sequence alone. Always read the exact task definition before implementation.
