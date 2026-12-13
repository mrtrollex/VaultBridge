# VB-162A — User Journey Audit

13 December 2026 · v2.0.0 · Completed audit and revised roadmap

**The biggest likely stop is before the first search.** The three-item [README quick start](../README.md#quick-start)
assumes a trusted HTTPS endpoint, verified host storage and an operator who can restart the
service safely. A visitor can reach the installation guide without seeing what a successful
answer from their notes looks like.

## Who might benefit

Our primary audience hypothesis is **technically capable Obsidian users who already
self-host services and use MCP-compatible AI clients**. They may want to recover a prior
decision, check an AI answer against Markdown and control where processing happens.
Broader Second Brain users and REST developers remain secondary. Demand is unverified.
Embeddings run locally. A hosted AI client may send retrieved text to its provider.
VaultBridge supplies tools and notes. The client supplies the AI interaction.

## Fresh journey

Desk walkthrough at `60213ba`. Assume Linux/amd64, Docker Compose, host and DNS control,
a trusted certificate and reverse proxy, stable local storage with SQLite locking, model
download access or a populated cache, and a disposable vault with a known phrase.
For AI, assume a client supporting Streamable HTTP and Bearer authentication.

Count one action per numbered operator outcome, grouping related fields and checks.
This sample chooses the published image, one default workspace and read-only MCP access
planned before import. **21 actions through search, 26 through answer verification**,
excluding discovery, provisioning the prerequisites, retries and ongoing backup work.
These are planning counts for this route, not measured clicks or universal requirements.

| Stage | What the user must resolve or do |
| --- | --- |
| 1. Discover | [GitHub](https://github.com/mrtrollex/VaultBridge) describes an API and links to the [v1.0 story](https://richardsenko.com/vaultbridge-1-0/). The story explains the author's manual copying problem. |
| 2. Understand | The README lists search, capture and administration alongside developer operations. Infer how a client could use those tools to answer a question. |
| 3. Choose | (1) Obtain tagged Compose and environment files. (2) Replace the source build with the published image. Keep the [appliance path](../README_TRUENAS.md) separate. |
| 4. Prepare | (3) Prepare five bind sources. (4) Verify backing datasets and service access. (5) Configure private environment paths, identity and origin. (6) Configure TLS, proxy trust and backend isolation. (7) Set machine key, HTTP rules and explicit write disable. (8) Validate Compose. (9) Pull image. (10) Observe vault and index identities. (11) Inspect and install the approved receipt. |
| 5. Start | (12) Initialize a fresh store interactively before startup. (13) Start Compose. (14) Compare running identities and check live/ready status. |
| 6. Claim | (15) Claim at `/ui/account/` with proof, username and password. (16) Sign in. |
| 7. Import | (17) Review default mount, features and machine grants, confirm and save import. (18) Queue activation. (19) Restart. (20) Recompare receipts and verify active revision, health and protected read. |
| 8. Search | (21) Search literally for the known phrase, inspect coverage and open the expected note. One readable workspace is auto-selected. |
| 9. Connect | (22) Configure the client with HTTPS `/mcp` and its Bearer key. (23) Initialize and inspect tools for read-only access. (24) Check authenticated read and anonymous denial. |
| 10. Use AI | (25) Ask for a prior decision and source path using literal `search_notes` then `read_note`. (26) Compare the answer and path with the original Markdown. |

This count describes effort. Follow the [deployment guide](VB161F_DEPLOYMENT.md) for
execution, including stopped-writer backups after activation and settings decisions.
Deferring HTTP until after search can require another managed revision, restart and
verification cycle. With blank keys, fresh installs can instead provision a key in
Integrations, copy it once and activate it. Disabling MCP writes does not restrict REST.

## Evidence and limits

- **Observed here.** Public GitHub metadata linked the historical article on the audit date.
  In a temporary directory, `docker compose config --quiet` accepted the untouched
  [example](../.env.example) copied to `.env`, including placeholders. It also accepted
  the image substitution with blank keys. Removing `APP_GUARD_HOST_PATH` failed interpolation.
  The [Compose file](../docker-compose.yml) rendered five binds and user `1000:1000`,
  while the image defaults to `568:568`. Rendering proves neither mount access nor TLS.
- **Retained evidence.** The [stable smoke](RELEASE_CHECKLIST.md#bounded-stable-smoke)
  recorded a 503 read without a receipt and 503 readiness offline with an empty model
  cache. With verified storage and model download it read a marker over REST and MCP
  HTTP and rejected anonymous access. [Earlier browser evidence](evidence/vb-161e/README.md)
  and its [search test](../tests/e2e/test_admin_library.py) cover a literal result.
  [Candidate TLS checks](evidence/vb-161g1/README.md) recorded claim success, replay
  rejection and denied Host/Origin cases. These are separate fixtures.
- **Unverified here.** No live installation, migration, appliance, third-party client or
  model answer was exercised. No real-user observations, timing or conversion data.

## Priorities

Ordered by likely impact on reaching a trusted answer. Impact and effort are estimates.
Small means a localized editorial change. Medium includes a reproducible walkthrough or
coordination across surfaces.

| Evidence | Likely impact | Proposed improvement and effort | Security and upkeep |
| --- | --- | --- | --- |
| [Deployment](VB161F_DEPLOYMENT.md#compose-and-storage) interleaves upgrade preservation, source builds and fresh setup. Compose accepts placeholder paths. | Users may invest in an unsuitable host or mistake rendering for readiness. | C · Medium · Put image prerequisites and effective UID/GID checks first. Separate upgrade navigation. | Keep one authoritative command sequence. Preserve ACLs and host verification. |
| [Storage verification](VB161F_DEPLOYMENT.md#confirm-the-actual-storage) distinguishes stable receipts from mount IDs that can change on restart. | Importing on transient storage can leave a workspace unavailable after activation. | C · Medium · Add a stop decision before import and distinguish rebuildable data, private state, independent continuity and operator receipt. | Never auto-approve, rebind or initialize over lost state. Keep continuity outside state rollback snapshots. |
| [Account](VB161C_ACCOUNT.md#claim-the-administrator) gives ten minutes for proof. [Settings](VB161D_MANAGED_SETTINGS.md) separates saved, queued and active revisions. | Late proxy setup can consume the proof window. Saving alone or editing old environment values can appear ineffective. | C · Small · Check proxy readiness before initialization, point to proof replacement and verify the active revision after restart. | Retain exact peer trust, HTTPS, private proof and restart validation. Link recovery once. |
| [MCP guide](MCP.md) starts with generic stdio and shows HTTP with writes enabled. HTTP starts disabled. Fresh writable installs default to MCP writes. | A browser session cannot connect a machine. Copying the example may grant more than a first read needs. | D · Medium · Verify a real AI client's answer and source path with read-only MCP, exact Host and Origin rules and a denial check. | Protect keys, check effective grants and avoid concurrent stdio index writers. Client instructions age. |
| [Dashboard](DASHBOARD.md) offers literal, semantic and Query modes. [MCP implementation](../app/mcp_server.py) uses literal search for `search_notes`. | An empty result can be confused with failed indexing or missing notes. Tool discovery alone gives no checkable AI outcome. | C and D · Small · Reuse one synthetic phrase, expected path and decision across search and client checks. | Show incomplete coverage and absent evidence. Avoid promises about ranking or model output. |
| README leads with protocols. GitHub points to v1.0 and the [release ledger](RELEASE_CHECKLIST.md#v200-published-image-verification) records older preparation wording on the published release. | Readers may miss the benefit, misjudge privacy or follow outdated setup. | C · Small · Define the outcome and hosting cost first. Later, F · Medium · Align links. G · Small · Check one listing before expanding reach. | Distinguish hosted processing. Link current guidance instead of copying versioned commands. |

The README calls the same first collection a vault and a Knowledge Space. Settings calls
it a workspace. Explain once in C that import registers the mounted vault as `default`
without uploading Markdown. Keep the repeated claim and activation summaries in the
deployment guide short and link to Account and Settings for details (Small). This reduces
drift while keeping the proof and restart requirements visible.

## Upgrade costs

An existing operator also needs to stop writers, retain the previous digest and configuration,
verify restorable backups including index sidecars, and preserve keys, mounts, explicit disables
and prior grant ceilings. Select the actual upgrade baseline only when initializing a missing
store for a genuine upgrade. Preserve existing state and its matching latest continuity record.
Rollback must retain subsequent Markdown changes. Mixing these branches into first run can
obscure a destructive mistake. C should route upgrades directly to the
[existing recovery contract](V200_RELEASE_NOTES.md#upgrade-and-recovery) with no duplicate
procedure or reduced checks (Small). Exclude upgrades from fresh-install counts.

## Revised roadmap

The owner accepted the strategic review's recommendation to demonstrate first use before
expanding reach. [Task contracts](../BACKLOG.md#product-adoption) require separate approval.

1. **VB-162C — Verified Installation and First Value** is next. Use the published v2.0.0
   image and existing Compose setup with one fresh default workspace. Verify a literal
   hit and open the matching synthetic note. Prepare read-only MCP access for D.
2. **VB-162D — Verified AI Integration** uses one actual compatible AI client to retrieve
   that note and answer a question correctly with its source path.
3. **VB-162H — Feedback and Adoption Review** examines first use and whether independent
   users voluntarily report returning for another useful task.
4. **VB-162F — Product Presentation** defers website and GitHub changes until C and D
   demonstrate the journey and H reviews the evidence.
5. **VB-162G — Discovery and Distribution** defers channel assessment until after F.

VB-162B positioning is limited to the audience, outcome, prerequisites and privacy in C
and later F. VB-162E examples become one reusable synthetic Markdown fixture in C and D.
Neither remains a standalone task.

## Measurement

- **Per attempt**, distinguish a technical walkthrough from a voluntary independent user
  observation. Record prerequisites already met, time spent preparing missing ones,
  manual actions using the grouping above, failed attempts, first stop and assistance
  required. Keep retries, incomplete runs and upgrades identifiable.
- **At each milestone**, record elapsed time and actions from the first setup action
  to the first verified open note, then through the first correct AI answer with the
  matching path. Record client setup time separately if D runs later. Exclude the gap
  between sessions. Mark unreached milestones unknown. Stop on a failed safeguard and
  document the blocker and any separate product decision needed.
- **At voluntary follow-up**, ask whether the user returned for another real task and
  whether VaultBridge helped. Report the follow-up interval, respondents and missing
  responses separately. Never infer non-use from silence. Collect no private task details,
  note contents, secrets or telemetry.

Report observed counts with denominators and timing summaries with sample sizes for
comparable runs. A technical success establishes feasibility. It cannot establish demand,
conversion or retention.
