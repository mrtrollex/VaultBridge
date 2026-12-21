# VaultBridge product adoption

**[Install and verify a note](VB161F_DEPLOYMENT.md)** · [Walkthrough results](#installation-results) ·
[AI answer](#ai-integration-results) · [Reusable decision note](#decision-note) ·
[Adoption decision](#adoption-decision) · [Product presentation](#product-presentation) ·
[Discovery and distribution](#discovery-and-distribution)

## VB-162A — User Journey Audit

13 December 2026 · The audit through **Upgrade costs** describes the
original guide before VB-162C. Its estimates and observations remain historical.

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
[recovery instructions](V170_RELEASE_NOTES.md#upgrade-and-rollback) with no duplicate
procedure or reduced checks (Small). Exclude upgrades from fresh-install counts.

## Installation results

**VB-162C · 13 December 2026 · 2/2 technical walkthroughs reached the opened note.**
Both found exactly one literal match for `amber lantern workshop` with complete
`default` coverage and no result limit. Selecting it opened
`default / Decisions/Lantern.md`. The reader showed the courtyard and step-free
access. **Raw Markdown** matched the [fixture](#decision-note) exactly, including the
final newline. The host file was unchanged.

### Before and after

One run per guide on the same host. Start at extraction of the tagged files and stop
at the verified browser open. Count the [audit outcomes](#fresh-journey) once each,
including the approvals. Both runs used 2 actions to obtain files and select the image,
9 preparation actions, 3 initialization and startup actions, 2 account actions,
4 import and restart actions, and 1 search and open. Count retries separately.
Prerequisite provisioning and
stopped backups are outside that interval.

| Measure | Before · guide at `395bc58` | After · [revised guide](VB161F_DEPLOYMENT.md) |
| --- | --- | --- |
| Prerequisite preparation | About 39 s for fixture, temporary CA, browser trust and loopback TLS proxy | 2.2 s for a fresh trusted browser profile using the same CA and proxy |
| First setup to verified open, UTC | 06:41:41–06:43:10 · 89 s | 06:46:06–06:46:37 · 31 s |
| Operator actions completed | 21/21 | 21/21 |
| Receipt and import review intervals | About 13 s + 12 s | About 3 s + 2 s |
| Image pull, layers already local | 1.6 s | 1.3 s |
| Cold model download estimate | 5.0 s | 5.1 s |
| Extra attempts | One replacement proof, two additional health checks | One restart of the startup polling script, no replacement proof |

These are elapsed times on the WSL clock. Pull, model and review intervals are
**within** the setup times. The model estimate spans the first and last model cache
file writes, excluding prior network negotiation. Active effort is counted in grouped
operator actions. The two timed decisions span candidate output to installation and
preview display to starting the save step. They include preparing commands.
Shell and Firefox automation performed the mechanics. Total hands-on human time
was not measured. The first run included writing and correcting probes reused in
the second. The timing difference cannot be attributed to the guide.

### What needed clarification

- **Before.** The guide mixed fresh and upgrade steps. As the audit showed, Compose
  accepts placeholders. We used the tagged Compose file, Account, Settings and MCP
  references to resolve the effective user, read-only grants and proof window.
  We tested the proxy before initialization and compared receipts explicitly.
  The first stop was our terminal capture missing the proof after successful
  initialization. We corrected the capture and used `setup-proof` once without
  reinitializing. During prerequisite setup the first two attempts to trust the
  temporary CA failed. Importing it into the isolated browser profile succeeded.
  Health checks saw a gateway 502 during startup, then live 200
  and ready 503 during model loading, then both 200. No import while unready.
- **After.** The revised steps specify the five host variables, access checks,
  exact transport rules, pre-claim proxy test, receipt comparisons, activation
  checks and expected note. The first polling invocation returned no reading.
  Reissuing the check showed ready 503 then 200. Restart briefly gave 502 then
  503 before 200. No storage changes, grant expansion or product workaround
  was needed. No material product blocker surfaced in these runs.

### Verification boundary

- **Host and image.** Native WSL2 Ubuntu 26.04, kernel 6.18, Docker Engine 29.1.3,
  Compose 2.40.3, local ext4, Firefox 157 and network access were available.
  After each pull, inspection of the original walkthrough image showed linux/amd64,
  revision `4065c83285bc08e50cced9d155b716a21279f090` and the [published index](RELEASE_CHECKLIST.md#v200-published-image-verification)
  `sha256:831c549773e2acb7be660cfad993fbff10a75a9796c4642eb342bc4bb62f6152`.
- **Storage.** New directories, empty index and separate state and continuity binds
  each time. Host mount and ownership inspection matched the five Compose sources.
  UID/GID 1000:1000 could read the note and installed receipt, write to index,
  state and continuity, and could not write to vault or operator mounts.
  Both `linux-filesystem` UUIDs and inodes matched host observations. After explicit
  review the full approved receipts matched the running observations at startup
  and after restart in both runs. The same database and separate, updated continuity
  record persisted. Stopped database copies passed DELETE mode and integrity checks.
  Continuity was copied outside the database backup and compared. The binds shared
  one ext4 filesystem. No whole-host rollback, restore or reboot was tested.
- **Trust and activation.** The disposable certificate authority was trusted in
  isolated browser profiles and HTTPS probes. No certificate bypass. A temporary
  responder on the Compose port checked preserved Host, stripped forwarding inputs,
  HTTPS scheme and the single observed Docker peer before proof issuance. Only
  loopback ports were published. In both runs we claimed the administrator and
  signed in over HTTPS, reviewed the available default mount and grants, saved
  revision 1, queued activation and saw **Active revision 1** after Compose restart.
  Cookie-free live and ready checks passed. The protected REST read returned 401 anonymously
  and 200 with matching path and content using the separate machine key.

### VB-162C review disposition

**Resolved.** The [image check](VB161F_DEPLOYMENT.md#3-set-private-configuration-and-check-https)
previously inspected the fixed tag even when Compose used a digest pin. It now inspects
the image that Compose resolves for `obsidian-api`. With the original Compose
files and Compose 2.40.3 on WSL, both the version tag and the published `@sha256:` pin
resolved to their respective configured references. The documented command returned
`linux/amd64` and the [published OCI index digest](RELEASE_CHECKLIST.md#v200-published-image-verification)
for both. This check used the local image without repeating either installation.

### Handoff to VB-162D

Reuse the fixture unchanged and the [read-only configuration](VB161F_DEPLOYMENT.md#3-set-private-configuration-and-check-https).
The second run also checked the saved **Integrations** view against the preview.
It showed operator-managed credentials, exact Host `lantern.localhost:18443`,
Origin `https://lantern.localhost:18443` and ten read-only tools, including
`search_notes` and `read_note`. HTTP was enabled, MCP writes and Quick Capture
disabled, and the vault read-only. Both stopped database copies confirmed revision 1,
the exact allowlists, ten tools and disabled MCP writes. Recreate the disposable
workspace with a new machine key and exact values for the actual endpoint and
any client Origin. Keep credentials and session data private.

Client setup, MCP protocol and denial checks, AI answer, path attribution and
time to answer remain unverified in C. No independent user, conversion or
retention observations.

## AI integration results

**VB-162D · 13 December 2026 · 1/1 technical answer attempts passed.**
[Codex CLI 0.177.3 on Windows](MCP.md#verify-a-decision-with-codex-cli) retrieved the
[unchanged note](#decision-note) from the [walkthrough build](#installation-results) over Streamable HTTP.
No independent users participated. Other clients, repeatability across models,
demand, conversion and retention remain unverified.

### Question and evidence

We supplied only the fixture question to a fresh `codex exec` session.

> Where did we decide to hold the amber lantern workshop, why, and which note says so?

Sanitized trace from completed CLI JSON events, matched to loopback HTTPS requests
by order, tool and time. The server name was `vaultbridge`. Both calls completed
without tool errors.

| UTC | Event | Returned evidence |
| --- | --- | --- |
| 07:29:49 | Bearer POSTs to `/mcp`, no Origin | `initialize` 200, `notifications/initialized` 202, `tools/list` 200 |
| 07:29:58 | `search_notes({"query":"amber lantern"})` | One hit, `Decisions/Lantern.md`. The snippet included the decision and reason. |
| 07:30:00 | `read_note({"path":"Decisions/Lantern.md"})` | Same path, `text/markdown`, full fixture including final LF, URI `vaultbridge://note/Decisions%2FLantern.md`. |

The final answer linked the source text below to the URI returned by `read_note`.

> We chose **the courtyard** for the amber lantern workshop because it has **step-free access**.
>
> Source: Lantern workshop — Decisions/Lantern.md.

The structured read content, original fixture and unchanged host file matched byte
for byte (SHA-256 `0552d80f7d3a207aee13fc81671e5bf34948c60d522a60ad1bf22eb383e78769`).
The answer matched the decision, reason and exact case-sensitive path. Only this
synthetic question and tool evidence were used for the hosted answer. Paths, snippets
and the entire note were available to the model. Raw session and credential files
were discarded.

### Controls and measurements

- **Deployment.** Repeated [C's procedure](VB161F_DEPLOYMENT.md#compose-and-storage)
  on native WSL2 Ubuntu 26.04, Docker 29.1.3, Compose 2.40.3 and ext4. The pulled
  linux/amd64 tag matched [C's index digest and revision](#verification-boundary).
  Verified all five binds and service access, preserved Host, stripped forwarding
  inputs, HTTPS and the actual Docker peer before initialization. Only loopback
  ports. Reviewed both filesystem identities against host UUID and inodes. Full
  receipts matched at startup and after restart. Claimed and signed in over trusted
  HTTPS, reviewed and saved one read-only `default`, queued and confirmed active
  revision 1. Both health checks reached 200. State and separate continuity persisted.
  REST read gave 401 anonymously and 200 with matching content using a new machine
  key. Firefox 159 showed one complete, unlimited literal result and matching raw
  Markdown. After the run, stopped copies matched, SQLite reported DELETE mode and
  integrity OK, and continuity matched separately. Removed the disposable setup.
- **Protocol.** HTTP enabled, MCP writes and Quick Capture disabled. Only Host
  `lantern.localhost:18443` and Origin `https://lantern.localhost:18443` allowed.
  Separate HTTPS probes at 07:28:33 saw anonymous 401, authenticated wrong Host
  421 and wrong Origin 403. With the allowed pair, initialization negotiated
  `2025-11-25` (200), initialized notification returned 202 and an authenticated
  read matched the fixture. Without Origin, authenticated `tools/list` returned
  200 and exactly the [ten read tools](MCP.md#local-stdio) shown in the import
  and Integrations. No write tools.
- **Isolation.** Checked installed help, features, MCP configuration and rendered
  prompt before execution. Used an empty non-repository working directory, new
  `CODEX_HOME` with only existing ChatGPT authentication carried over, a clean
  process environment, process-scoped CA trust and Bearer key, and one required
  server. File read scope covered only the empty folder and CLI helper directory.
  Disabled shell, image reader, web search, apps, plugins and memories. No history,
  fixture or reference answer in the starting context. The only tools invoked
  were the two VaultBridge calls above. The CLI emitted
  two deprecation notices for `features.multi_agent = false`. Collaboration tools
  remained listed but unused. The [quickstart](MCP.md#connect-a-fresh-client) uses
  `agents.enabled = false`, verified separately in prompt inspection to remove
  those tools. No second answer run.

One continuous walkthrough, rounded UTC wall times. The [action groups](#fresh-journey)
count outcomes once, including approvals. Retries and probe corrections are described
below. No time from C was added.

| Interval | Elapsed | Completed actions |
| --- | ---: | --- |
| Temporary CA and proxy setup to first trusted browser response, 07:24:12–07:25:25 | 73 s | Prerequisite, outside setup |
| First tagged extraction attempt to verified browser open, 07:25:45–07:28:19 | 154 s | 21/21, same grouping as C |
| Client configuration to final preflight, 07:28:48–07:29:39 | 51 s | 22–24, connect and verify, with the separate protocol probe at 07:28:33 |
| Fresh invocation to returned answer, 07:29:49–07:30:04 | 15 s | 25, ask |
| Returned answer to completed source comparison, 07:30:04–07:30:18 | 14 s | 26, verify |
| First setup to correct answer, then through verification | 259 s, then 273 s total | 26/26 through verification |

Totals include intervening checks and command preparation. Docker, local image layers,
network access, Firefox automation and a signed-in CLI were available. Preliminary
environment and CLI discovery, writing the harness before setup and stopped backups
are outside setup. An agent operated the shell, browser and probes. No owner
intervention was needed. Human effort was not timed.

**Stops and assistance.** Initial CA imports failed and Firefox rejected the issuer.
Importing with Firefox's own certificate library worked. The first setup stop was
WSL Git reading a Windows worktree pointer. Used the same tag from the main Git
directory. Separated Docker stdin from the probe script to finish receipt capture.
Transient 502 and startup 503 cleared before use. Corrected browser probes for
allowlist field values, the grants display and nested search identity. A strict
Python TLS check rejected missing CA key usage. Reissued the CA certificate with
explicit signing usage, verified the chain and repeated with trusted clients.
No certificate bypass or grant expansion.

The npm wrapper lacked Node, so we used its installed native executable. Moved
the isolated home outside system temp after a helper warning. The empty home
needed provider authentication. `--strict-config` was rejected on `mcp list` and
used on `exec` instead. A preflight without the key variable failed closed.
These were setup issues. No failed or retried AI answer attempts.

## Decision note

Use this single synthetic UTF-8 file at `Decisions/Lantern.md` in an otherwise empty
vault for VB-162C and VB-162D. Use LF endings and a final newline. Keep the question
and reference answer outside the vault.

```markdown
# Lantern workshop

For the amber lantern workshop we chose the courtyard because it has step-free access.
```

- Literal phrase — `amber lantern workshop`.
- Question — Where did we decide to hold the amber lantern workshop, why, and which note says so?
- Reference — The courtyard because it has step-free access, from `Decisions/Lantern.md`.

## Adoption decision

**VB-162H · 13 December 2026 · Recommend VB-162F for separate owner approval.**
Draft the website and GitHub introductions around the [workshop question](#decision-note).
Show how to check the answer against Markdown, then explain how someone could
capture and maintain decisions of their own. State the hosting requirements and
what a hosted AI provider may receive before linking to setup. The runs reveal no
unresolved product blocker that warrants a fix before drafting. Another automated
run would tell us little about who finds this worth doing twice.

### What the walkthroughs establish

| Retained technical evidence | First value and elapsed time from setup | First stops and assistance |
| --- | --- | --- |
| [C, original guide](#before-and-after) · 1/1 | Matching note open in 89 s, 21 grouped actions | The operator consulted several guides for permissions and trust. After two failed CA imports during preparation, the first setup stop was a missed proof in terminal capture. A replacement proof recovered the run. |
| [C, revised guide](#what-needed-clarification) · 1/1 | Same result in 31 s, 21 actions | Reused the CA, proxy and corrected probes. The first readiness poll gave no reading and had to be reissued. |
| [D, fresh setup](#controls-and-measurements) · 1/1 open, 1/1 answer | Open at 154 s, correct answer at 259 s, source checked at 273 s, 26 actions total | Certificate trust failed during preparation. A WSL Git path stopped setup first. The agent corrected extraction, TLS, probes and CLI configuration without owner intervention. No answer retry. |

These are **automation timings**. D includes 51 s of client configuration, 15 s to
answer and 14 s to compare the source, with intervening checks. Each clock excludes
prerequisite preparation and stopped backups. C used shell and browser automation
and reused work between runs. We cannot attribute the faster second run to the guide
or estimate human effort or unaided success.

The largest apparent cost comes before search. Even with Docker, local image layers
and model download access, the operator must establish HTTPS trust, confirm access
to five mounts and storage identities, claim the account and verify activation after
restart. Startup 502/503 responses required distinguishing readiness from failure.
D also needed a compatible authenticated client and separate machine credentials.
The [image selection correction](#vb-162c-review-disposition) is resolved. No run
needed weaker controls.

**Reproducibility is narrow.** All three runs opened the note using the same December 13 walkthrough
image, WSL2 Linux/amd64 with ext4, one default workspace and one synthetic note.
Only D used Windows Codex CLI 0.177.3. Literal search and a full read supported
the decision, reason and exact path. One answer cannot establish repeatability
across clients, models, hosts or a vault full of competing notes. Embeddings run
locally. In D the path, a snippet and the full synthetic note were available to the
hosted model.

**Independent evidence is absent.** The record contains zero independent walkthroughs,
zero user feedback reports and zero follow-up responses. There is no cohort or
observation interval for measuring conversion or retention. The biggest unknown is demand. Which task
would justify hosting this service? Next, can someone complete setup unaided and
how long would it take? Would they return and find it useful?

### What might bring someone back

VaultBridge lets people build and maintain a self-hosted Markdown collection through
a browser, scripts and permitted AI tools. The files remain usable in Obsidian.
The [workspace policy](KNOWLEDGE_SPACES.md#rest-and-explicit-selection) keeps equal
paths in different roots distinct. Omitted API scope selects only the default.
[Operation checks](../app/services/knowledge_spaces.py) enforce workspace permissions
and applicable machine grants. A valid key alone grants no workspace access.

These are **ranked hypotheses** based on shipped capabilities. C and D demonstrated
only the read-only starting point of the first one.

1. **Resume a project before the next meeting.** Recover the reason for a decision
   by phrase, or try [local semantic search](DASHBOARD.md) when the wording escapes
   you. Follow [outgoing links and verified backlinks](../app/mcp_server.py) to see
   which plans depend on it. Start here because the answer has a checkable source
   and the reader can get value without granting writes.
2. **Keep the decision current after each meeting.** Save a new observation as
   Markdown with [Quick Capture](DASHBOARD.md) in a permitted inbox. Reviewed
   [CLI promotion](KNOWLEDGE_SPACES.md#stopped-service-cli) is a separate step.
   Authorized MCP clients can [create or append notes](MCP.md#streamable-http).
   Creation refuses to overwrite an existing note.
   A [section edit](MCP.md#edit-a-note-section) replaces one heading's immediate body.
   Section edits check for stale revisions and refuse ambiguous headings.
   This gives the next search something useful to find, at the cost of write access
   and review. D exposed no write tools.
3. **Review a growing vault periodically.** Use [read-only hygiene findings](adr/0008-knowledge-hygiene-diagnostics.md)
   to inspect ambiguous links or colliding aliases. Compare [duplicate candidates](../app/services/duplicate_candidates.py)
   based on titles or semantic similarity. Check coverage and decide manually.
   The scan makes no automatic repairs. This task may matter more as the collection grows.

### Voluntary feedback

If someone independently shares a walkthrough, they can opt into a short
self-report and decide whether to return with an update.
Accept incomplete attempts and approximate times under the [measurement rules](#measurement).
No recruitment, contact, tracking or collection of private material is part of H.

- **At first use** — What was already set up, where did you first stop or need help,
  and how far did you get (open note, checked answer or neither)? Include rough
  setup time and retries if known.
- **Optional self-report after a week** — Did you return for another real task?
  If so, did VaultBridge help (yes, partly or no)? No task details needed.

Record the actual interval. Count replies among opt-ins, returns among replies
and usefulness among returners who answered. Keep missing replies and skipped
questions separate. A voluntary sample can surface a repeated obstacle or a useful
routine without establishing population demand.

## Product presentation

**VB-162F · 13 December 2026 · Drafts for owner review.**
The [GitHub README](../README.md) and [product page](../website/public/index.html)
introduce VaultBridge as a self-hosted knowledge layer connecting Markdown notes to AI.
Start with a decision the reader can check. Then show how to capture the next one,
find the plans it affects, update a section and review possible duplicates while
controlling access to each workspace.

The personal website hosts the historical v1.0 story and is the proposed home for
the practical articles below.

### VB-162F review disposition

**Both findings confirmed and corrected.** The README and product page now describe
the page title, URL and optional selected text that Web Clipper copies. Both drafts
and this record now describe the revision check without promising protection against
every concurrent edit.
The [MCP guide](MCP.md#edit-a-note-section) explains the remaining race with external editors.

**Manual deployment confirmed.** Merging to `main` does not deploy the website.
After separate owner approval, [run **Deploy product website** manually on `main`](../website/README.md#publish-manually).
The [Pages workflow](../.github/workflows/pages.yml) publishes only `website/public/`.
No publication or deployment occurred in F.

### Paths to first use

From [Quick start](../README.md#quick-start) or **Check requirements** on the
product page, follow the [deployment guide](VB161F_DEPLOYMENT.md) to open
the sample note, then the [MCP walkthrough](MCP.md#verify-a-decision-with-codex-cli)
to check the answer. Both drafts explain the hosting requirements and potential
disclosure of the question, paths, excerpts and full notes before those steps.
The [TrueNAS guidance](VB161F_DEPLOYMENT.md#truenas) is separate.

Both routes use the [same note](#decision-note) and [recorded answer](#ai-integration-results).
The one read-only Codex CLI run supports the example. It did not exercise writes,
other clients or routine use. F checked the draft links without repeating C or D.
Both public guides returned HTTP 200 and the Codex CLI section resolved. Local
Chromium and Firefox previews under `/VaultBridge/` loaded the images and reached
the example and setup sections at 320, 390, 900 and 1440 CSS pixels without
horizontal overflow.

### Screenshot recommendations

Consider two [existing application renders](evidence/vb-161e/README.md) from a
disposable test vault. Keep their original context distinct from the Lantern run.

- [Literal search](evidence/vb-161e/windows/search.png) shows how a reader can check
  coverage, paths and matching text before opening a note.
- [Quick Capture](evidence/vb-161e/windows/capture.png) shows the imported clip and
  destination before saving. This requires a writable inbox.

The current page retains its labeled v1.6.0 and canary images. Neither depicts
the original walkthrough.

## Discovery and distribution

**VB-162G · 13 December 2026 · Recommend one new [selfh.st/apps](https://selfh.st/apps/)
listing after owner approval.** Nothing submitted.

**Why this directory.** VaultBridge fits the Software category as a self-hosted,
[MIT-licensed](../LICENSE) service with a [Docker Compose guide](VB161F_DEPLOYMENT.md).
The Note-Taking tag already includes Obsidian LiveSync and Ignis. Directory search
matches descriptions, so “Obsidian” can reach people looking for vault tools long
after a social post. Readers who already manage Docker and HTTPS have a head start
on setup. Referral volume and [repeat use](#what-the-walkthroughs-establish) are unknown.

**Listing check.** A case-insensitive search of the public
[Software](https://r2.selfh.st/directory/software.json) (1,310 entries) and
[Companions](https://r2.selfh.st/directory/companions.json) (177 entries) catalogs
found no match for VaultBridge, Vault Bridge or `mrtrollex`. Pending requests are unknown.

### Listing draft for owner review

The directory's [Requests form](https://selfh.st/submit/) accepts maintainer submissions.
Choose **My Project** → **Other** for the [new walkthrough](https://richardsenko.com/connecting-obsidian-to-ai/).
Enter **VaultBridge** and the [product page](https://mrtrollex.github.io/VaultBridge/),
which links to setup and the MCP example. The owner must select **AI-Written Code**
(Mostly, Some or None). Email is optional.

**Suggested directory description**

> Self-hosted search for Obsidian vaults with MCP access to the original Markdown notes.

**What Changed** · 500 characters maximum

> Please consider VaultBridge for the Software directory. Our new walkthrough shows
> how to check an AI answer against an Obsidian note. In one read-only test, Codex CLI
> used VaultBridge’s MCP tools to find a decision and cite the exact Markdown path.
> You host VaultBridge and run embeddings locally. A hosted AI provider may receive
> full notes.

**Effort and ownership.** Allow about ten minutes for the owner to recheck for duplicates
and send one request. [selfh.st](https://selfh.st/about/) curates entries and may decline.
If listed, the owner can check the link and wording once and use **Directory Fix** for
an incorrect claim or changed URL. Leaving versions and commands in the linked guides
avoids routine edits.

## Revised roadmap

The owner accepted the strategic review's recommendation to demonstrate first use before
expanding reach. [Task contracts](../BACKLOG.md#product-adoption) require separate approval.

1. **VB-162C — Verified Installation and First Value** has [walkthrough evidence](#installation-results)
   and a [resolved review finding](#vb-162c-review-disposition). The read-only configuration is prepared for D.
2. **VB-162D — Verified AI Integration** has [one verified Codex CLI answer](#ai-integration-results)
   with the decision, reason and exact source path.
3. **VB-162H — Feedback and Adoption Review** records the [decision and evidence gaps](#adoption-decision).
4. **VB-162F — Product Presentation** merged in [PR #189](https://github.com/mrtrollex/VaultBridge/pull/189).
   The [README](../README.md) and [product page](https://mrtrollex.github.io/VaultBridge/) are live.
5. **VB-162G — Discovery and Distribution** has a [listing draft](#listing-draft-for-owner-review) for owner review.

VB-162B positioning is limited to the audience, outcome, prerequisites and privacy in C
and later F. VB-162E examples become one reusable synthetic Markdown fixture in C and D.
Neither remains a standalone task.

### Publication checkpoint

After each completed milestone, recommend **publish**, **defer** or **skip**.
Record the suggested topic, platform and supporting evidence. If deferring, say
when to reconsider. Publication always requires separate, explicit owner approval.

| Milestone | Recommendation | Suggested topic and platform | Evidence and rationale |
| --- | --- | --- | --- |
| VB-162A | Skip | Installation friction · project blog | The [desk audit](#fresh-journey) estimated effort without observing independent users. Keep it as planning evidence. |
| VB-162C | Defer | Finding a decision in a self-hosted Obsidian vault · GitHub README | [Two technical runs](#installation-results) verified the opened note. Reconsider in F after D checks a real client's answer and H reviews feedback. |
| VB-162D | Defer | Checking an AI answer against Markdown with Codex CLI · GitHub README | [One technical run](#ai-integration-results) verified retrieval and attribution. Reconsider in F after H reviews independent feedback and gaps. |
| VB-162H | Defer | From a question to a verified decision · owner's website | C and D support one worked example. Reconsider after F checks both entry points. There is no adoption success story to publish. |
| VB-162F | Publish after explicit owner approval | Checking the courtyard decision against Obsidian · GitHub README and product page, then article 1 on the personal website | [C](#installation-results) verified the open note, [D](#ai-integration-results) verified one attributed answer and [F](#paths-to-first-use) checked both routes. Present a technical example. Demand and repeat use remain unknown. |
| VB-162G | Submit after explicit owner approval | VaultBridge · selfh.st/apps Software | [Directory check](#discovery-and-distribution) found relevant Obsidian tools and no existing entry. [D](#ai-integration-results) supports the single read-only example. |

### Practical articles in English

[Article 1](https://richardsenko.com/connecting-obsidian-to-ai/) is published on the
personal website. It shows how to check the [workshop answer](#question-and-evidence)
against the original Markdown.
Keep the full articles on the owner's personal website. Link to current guides for
commands and limits. Where relevant and permitted, share a short example and link
in the indicated community. Each publication or distribution step needs separate
approval. The later topics are ideas with evidence requirements, outside F and G.

| Article on the personal website | Reader and practical outcome | Evidence needed before publication | Optional secondary channel |
| --- | --- | --- | --- |
| 1. Why did we choose the courtyard? Checking an AI answer against Obsidian | Self-hosting Obsidian users can verify a decision and its source. | C's opened fixture and D's tool trace, answer and path. Include prerequisites, read-only scope and hosted data exposure. Check current links in F. | Obsidian Forum, workflow discussion |
| 2. Turn a meeting fragment into a durable decision | Project note-takers can capture a thought and review it for promotion. | A permitted synthetic capture, saved inbox file and reviewed CLI outcome with provenance. Show the separate write permission. | Obsidian Forum, note-taking workflows |
| 3. Change one section without rewriting the plan | MCP developers can update a decision and recognize a conflicting edit. | A supported writable setup, before/after Markdown diff, unchanged surrounding text and stale revision refusal. | DEV Community, MCP developers |
| 4. Find the plans affected by an old decision | Obsidian users can rediscover a topic by meaning and trace references. | A linked multi-note example comparing literal and semantic results with verified backlinks, coverage and workspace scope. | Obsidian Forum, linking workflows |
| 5. Are these two notes really duplicates? | Vault maintainers can triage a hygiene report before editing. | A bounded scan with coverage, a plausible match and a distinct near-match checked against the files. | Personal website only |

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
