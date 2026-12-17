# VaultBridge product roadmap

Updated 2026-12-16 for the return to 1.x development.
This is product direction, not authorization to implement a feature or publish a release.
[BACKLOG.md](BACKLOG.md) owns task contracts and acceptance criteria.

## 1. Product vision

Make a personal Markdown knowledge base useful to people, scripts and AI clients through a small,
reliable, self-hosted interface. Keep notes portable and usable without VaultBridge.

The default deployment should remain practical on a home server or NAS: one application container,
SQLite and local CPU embeddings. More capability should not require a proprietary knowledge store,
cloud embedding service or infrastructure that costs more to operate than the vault itself.

## 2. Current stable baseline

Development targets **v1.7.0** on a single 1.x line. [VB-164B](docs/adr/0013-vaultbridge-v2-product-architecture.md#vb-164b-release-numbering)
discontinues 2.x development and retains the current implementation, including the
[Windows work](docs/WINDOWS.md). Publication and [withdrawal of the v2.0.0 recommendation](docs/V200_WITHDRAWAL.md)
remain pending.

[v2.0.0](docs/V200_RELEASE_NOTES.md) shipped on 2026-12-12. VB-161A–G are complete under
[ADR 0013](docs/adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200).
See [installation and migration](docs/VB161F_DEPLOYMENT.md) and [verification limits](PROJECT_STATE.md#verification-boundaries).

<a id="3-delivered-capabilities-at-v160"></a>

## 3. Delivered capabilities at v2.0.0

| Capability | Shipped boundary |
| --- | --- |
| Unified runtime | Default vault or explicit workspace import, managed settings after activation, default-only omitted scope |
| Knowledge Spaces | One to eight explicit roots, including `default`, independent policies and derived indexes |
| REST and MCP | REST aliases and operation IDs preserved. MCP batch reads, capture and guarded section editing. Writes default on for fresh writable MCP setups |
| CLI workflows | Local reads, Query, Capture, Promotion, Hygiene and default-vault index maintenance |
| Local semantic search | CPU embeddings, hybrid ranking, startup reconciliation and optional filesystem watcher |
| Knowledge Query | Bounded live constraints composed before unchanged semantic ranking |
| Knowledge Capture and Promotion | Controlled writes, explicit review, provenance and replay evidence |
| Knowledge Hygiene | Bounded read-only diagnostics and explicit coverage, without automatic repairs |
| Relationships | Verified outgoing links/backlinks and portable Markdown/wikilink domain support |
| Deep Ocean web application | Local administrator, Browse, Reader, Search, Query, Quick Capture, Web Clipper handoff, Settings and Integrations |

## 4. Current priorities

### P0 — Product adoption

Focus first on technically capable Obsidian users who already self-host services and use
MCP-compatible AI clients. The [adoption review](docs/PRODUCT_ADOPTION.md#adoption-decision)
recommends leading with a verifiable decision and showing how people can capture,
connect and maintain their Markdown over time. Demand and repeat use remain unknown.

The owner approved this sequence. The [task contracts](BACKLOG.md#product-adoption)
require separate authorization before execution.

| Order | Task | Evidence sought |
| --- | --- | --- |
| 1 · Merged | VB-162C — Verified Installation and First Value | Find and open one synthetic note by literal search after a fresh v2.0.0 Compose install. |
| 2 · Merged | VB-162D — Verified AI Integration | Verify one real AI client's read-only MCP answer against that same note and path. |
| 3 · Merged | VB-162H — Feedback and Adoption Review | Separate technical runs from voluntary independent feedback, including return for another real task. |
| 4 · For owner review | VB-162F — Product Presentation | Draft website and GitHub guidance for owner review and check both paths to setup. |
| 5 · Deferred | VB-162G — Discovery and Distribution | Assess one discovery channel and its upkeep. |

VB-162B (Product Positioning) merges into C and F. VB-162E (Use Cases and Examples)
merges into C and D through one shared fixture. Neither has a separate implementation.
G remains deferred until after F.
Publication and outreach require their own approval.

### P1 — Reliability and developer experience

- Define one release qualification entry point over the existing legacy, named and MCP verifiers.
  Preserve separate identity, semantic/model, lifecycle, cleanup and publication evidence.
- Improve configuration diagnostics without exposing roots, credentials or note content.
- Make partial-coverage reasons actionable, including size exclusions and unavailable indexes.
  Never turn incomplete coverage into an apparent complete result.
- Make synthetic integration scenarios reproducible with explicit readiness/coverage barriers.
  Preserve causal assertions and native-platform checks; arbitrary sleeps are not a repair.
- Complete remaining TrueNAS lifecycle evidence on an explicitly authorized disposable installation.
  Catalog form/migration delivery and lifecycle validation remain independent work.

### P2 — Performance and maintainability

- Measure full and incremental indexing latency, memory and CPU on sanitized workloads.
- Record dataset size, model/cache state, settings, source/image identity and platform with results.
- Use existing evaluation and benchmark tooling before changing retrieval or embedding behavior.
- Extract narrowly scoped responsibilities only after direct tests establish their contracts.
- Simplify duplicated test setup where it retains ownership, cancellation and failure assertions.
- Establish regression benchmarks with useful baselines before proposing latency gates.

File size alone is not a refactor criterion. Native release, filesystem containment and scoped
authorization code carry correctness obligations that a shorter implementation might obscure.
See the [maintainability audit](docs/MAINTAINABILITY_AUDIT.md) for bounded proposals and risks.

### P3 — Optional capabilities

| Candidate | Required decision before implementation |
| --- | --- |
| Verified backlink writes | VB-034 opt-in write contract, ambiguity and retry safety |
| Additional deployment architectures | Measured operator need and explicit ownership/coordination design |
| Alternative local embedding providers | Evaluation, resource cost and index-compatibility decision |
| Multi-architecture distribution | VB-055 feasibility, supported-platform qualification and image evidence |

## 5. Next release themes

No next release is selected. Candidate themes include clearer storage and recovery diagnostics,
better explanations of incomplete search results and measured large-vault performance.
TrueNAS package delivery and installed lifecycle qualification remain separate decisions.

## 6. Longer-term opportunities

Consider richer local integrations, larger-vault performance and additional deployment options only
when measured user value outweighs configuration, compatibility and support costs.

Relationship-aware ranking remains exploratory: VB-105's limited evaluation did not justify changing
production ranking. More evidence is needed before accepting a new retrieval signal.
Provider choice should preserve local operation, stable ranking expectations and rebuildable indexes.

Any new service, storage engine, authentication scheme, breaking API, major runtime dependency or
distributed coordination model requires an accepted ADR before implementation.

## 7. Explicit non-goals

- Replacing Markdown with a proprietary source of truth.
- Sending note content to external embedding/AI services by default.
- General filesystem APIs, arbitrary host-path access or an unapproved delete endpoint.
- Automatic note repair, silent mutation, cross-space promotion or unsafe write retries.
- Mandatory external databases, orchestration frameworks, Node builds or additional services.
- A general account/tenant system inferred from server-side Knowledge Space policy.
- Automatic in-place downgrade of named databases or v2 provenance to v1.4.0.
- Claiming production, catalog upgrade or rollback validation from source tests or a container restart.

## 8. Roadmap decision criteria

Before promoting a candidate to an implementation task, establish:

1. A concrete user/operator problem and a small observable improvement.
2. Evidence that the current owner and existing stack cannot solve it adequately.
3. Explicit API, authorization, filesystem, persistence and deployment compatibility boundaries.
4. A bounded contract, failure cases and reproducible validation using synthetic data.
5. Runtime, resource and long-term maintenance costs acceptable for home-server/NAS use.
6. An ADR where required, plus separate authority for any external delivery or operator action.

Prefer fixes that strengthen shipped behavior. Defer options with unclear demand, unmeasured benefit
or disproportionate operational cost. The roadmap does not weaken security or review gates.

## 9. Implementation and historical milestones

- [Current-work backlog entry point](BACKLOG.md#current-work-entry-point)
- [Current factual state](PROJECT_STATE.md)
- [Contributor workflow](docs/CODEX_PLAYBOOK.md)
- [Release evidence and historical ledger](docs/RELEASE_CHECKLIST.md)
- [Accepted architecture decisions](docs/adr/)
- [Historical milestone roadmaps and state snapshots](docs/history/README.md)

Completed specifications remain in BACKLOG.md under their existing IDs. Superseded roadmaps are
archived as dated evidence and are not alternate current plans.
