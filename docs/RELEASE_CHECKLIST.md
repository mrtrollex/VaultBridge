# VaultBridge release checklist

This checklist records the evidence for each release since the VB-056 audit of
`v1.0.0`. Historical entries describe what was available at the time.

## Durable release checks

For a new release, preserve the existing task/finish/fresh-review and approved PR/CI gates.
Record the reviewed source SHA, exact-main CI jobs, version alignment, immutable tag target,
publication jobs, OCI index/platform/configuration identities, labels and alias readbacks.
Run legacy, named and MCP qualification as applicable against the exact immutable image using
synthetic data. Record semantic/model inputs, restart/persistence, cleanup and recovery separately.
Publication, full-image pull, runtime qualification and operator lifecycle are different evidence.
Never reuse a published tag; historical procedures below do not authorize repeating publication.
Renovate can propose catalog image changes automatically. Form migration, catalog acceptance and
installed lifecycle proof are separate work. A failed or unavailable required gate remains open.

## v1.7.1 publication

GitHub marked [VaultBridge v1.7.1](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.7.1)
as Latest at publication (`2026-12-24T07:39:42Z`). The tag points to
[`24ba2d70dfc07522e2ae195ba9ecad6d58b3f306`](https://github.com/mrtrollex/VaultBridge/commit/24ba2d70dfc07522e2ae195ba9ecad6d58b3f306).
[Main CI run 51535552577](https://github.com/mrtrollex/VaultBridge/actions/runs/51535552577)
passed Python, Dashboard E2E and Docker.
[Publication run 51537920789](https://github.com/mrtrollex/VaultBridge/actions/runs/51537920789)
passed. The public tags `1.7.1`, `1.7`, `1` and `latest` all resolved to the same
`ghcr.io/mrtrollex/vaultbridge` index at verification.

| GHCR object | Digest |
| --- | --- |
| Index | `sha256:062361c5b6903494d53fc9aca1a284e02fe573521d82c5a6b44dc29b39ecdf22` |
| linux/amd64 manifest | `sha256:e0361459138bda5fc109756c81f7686e12cf5afa042bb04eb1076d88099e9647` |
| Configuration | `sha256:dabd2e44770fea768af8e955a4ddb30ed21183836ef92ea0fcaed26de9d959fe` |

**Owner verification on 2026-12-24.** The owner ran the released scripts against
the published image pinned to the index digest above. The checks used Ubuntu WSL,
native Docker 29.1.3, linux/amd64, disposable ext4 storage and synthetic data.

- `verify_release_image.py` passed.
- `verify_named_image.py` passed with semantics disabled, using Python 3.12.15,
  `mcp` 2.4.1 and `httpx2` 2.18.2.
- `smoke_mcp_http.py` passed.
- Cleanup passed for the disposable resources managed by the scripts.

[TrueNAS Community package 1.0.17](#truenas-publication-gate) still selects v1.7.0.
Physical TrueNAS tests used candidate builds and do not qualify the v1.7.1 image.
Installed Community migration and rollback remain unverified. The
[v1.7.0 publication exception](adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v170)
does not extend to v1.7.1.

<a id="v170-development"></a>

## v1.7.0 publication

**Published 2026-12-20 at 11:51:47 UTC.** [VaultBridge v1.7.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.7.0)
was GitHub's latest stable release at publication. The annotated tag `3fc9ce87ca2a14cc7da58406f60064283db2943b` points to
[`356ef08d84b7abe8e7b841360e7f508794da7d4f`](https://github.com/mrtrollex/VaultBridge/commit/356ef08d84b7abe8e7b841360e7f508794da7d4f).
[Main CI](https://github.com/mrtrollex/VaultBridge/actions/runs/50619741053) passed Python,
Dashboard E2E and Docker. [Publication](https://github.com/mrtrollex/VaultBridge/actions/runs/50621460800)
verified the source, built and published the image and updated the stable aliases.
There are no installer assets.

| GHCR object | Digest |
| --- | --- |
| Index for `1.7.0`, `1.7`, `1` and `latest` | `sha256:fbc6093d5af96f1628b2b5215d43057ecf709da8b9508498c89c8eca9d76794a` |
| linux/amd64 manifest | `sha256:998cd4d697fe95d8c83189676ad8e66d4b6a42696c46e2339bbd47def8d4666a` |
| Configuration | `sha256:27af943b5f73fd74cbce426fd09ba1ea6137e0cd3daf1744ee60a5ffdae4b3b0` |

The owner verified public tag resolution after publication.
The [release exception](adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v170)
applies only to this publication. Keep the existing Community package pinned
until its [upgrade and rollback](#truenas-publication-gate) are qualified.

### Published image verification

**VB-164J · 2026-12-21.** Anonymous GHCR reads verified all three digests and
the four tags above. `1.6.0` and `1.6` retained their [previous digest](#tag-readback).
Docker matched all ten ordered layer DiffIDs, user `568:568` and OCI labels
(`https://github.com/mrtrollex/VaultBridge`, release commit, `v1.7.0` and MIT).

All three scripts passed against `ghcr.io/mrtrollex/vaultbridge` pinned to the
index digest above on Ubuntu 26.04 WSL2, native Docker 29.1.3, linux/amd64.
They used synthetic notes and disposable ext4 storage.

- `verify_release_image.py` passed the anonymous pull, revision and runtime
  version `1.7.0` checks, readiness, REST access and denial, literal search,
  MiniLM-L12-v2 semantic ranking, stopped-service CLI, restart, index reuse,
  unchanged Markdown and log checks.
- `verify_named_image.py` passed workspace isolation, REST, MCP HTTP and stdio,
  CLI profiles and persistence with semantics disabled. It did not exercise the
  named model, index or watcher.
- `smoke_mcp_http.py` passed disabled, read-only and write-enabled checks,
  including authentication, Host and Origin rejection, guarded edits and file readback.

Final inspection found no test containers, volumes, network or temporary roots.
The image remains cached. The [migration and rollback rehearsals](#v160-upgrade-and-rollback)
and [physical Custom App test](#vb-164g-physical-truenas-qualification) below
used candidates. Neither was repeated on the published image.

### Source and local qualification

[VB-164B merged](https://github.com/mrtrollex/VaultBridge/pull/196) at
`7171d1ed58a999a558ab1d0a82f64a469e05cab7`. Its [main CI](https://github.com/mrtrollex/VaultBridge/actions/runs/49993446909)
passed python, dashboard-e2e and docker. Package metadata, FastAPI and MCP product
versions agree on `1.7.0`. Protocol versions are unchanged.

**2026-12-17 · Candidate rehearsal.** Anonymous reads of all 26 GHCR tags confirmed
the [then-current pointers](#tag-readback). The [simulated publication](V200_WITHDRAWAL.md)
stopped on failed CI, stale Latest, alias drift and concurrent edits. It made no remote changes.

- Ubuntu WSL2, native Docker 29.1.3, linux/amd64. Built the root Dockerfile from
  the commit's Git archive of Docker inputs. Local image ID
  `sha256:72823a3f3364cbf330c50ed9b208d2e794f1e7ce5f902a48ce3ee9859f535028`,
  user `568:568`. Both `verify_release_image.py` and `verify_named_image.py` passed
  in local mode, including REST, CLI, authorization, restart, named isolation,
  MCP stdio and HTTP. `smoke_mcp_http.py` passed read-only and write-enabled checks.
  These checks ran in local mode before the stable build.
- Focused Windows 11 x64 / Python 3.12.13 tests passed 279 cases, including all
  156 Windows cases for setup, connections, Desktop, named pipes and watching.
  One symlink privilege skip passed under WSL. Focused WSL / Python 3.12.15
  release, API metadata/routes, named image, MCP and package tests passed 200
  with two PowerShell skips covered on Windows. The retained VB-163F wizard and
  real-model checks predate the version change. No new installer, clean-machine
  or live-client qualification. Keep the unsigned EXE internal.

### v1.6.0 upgrade and rollback

Used the released [v1.6.0 index](#tag-readback) by digest, verified anonymously
against GHCR, local layers and revision `932b762898a76721b5f2b50dd510544827165405`.
Both runs used disposable ext4 binds, UID/GID 568, no published ports, the default
workspace and the release verifier's two synthetic notes. The old service indexed
both and passed authenticated REST, denial, literal search and semantic ranking.
Stopped writers, copied and integrity-checked each standalone SQLite database
(no residual sidecars). Both used the real multilingual MiniLM-L12-v2 ONNX model
`634d0f66c29dc934c8fa72b8a4fe91dd4d420a22f1d82a241058d4316e659a99`.

| Rehearsal | Observed outcome |
| --- | --- |
| Image alone, catalog defaults | Kept `/vault`, `/data`, HF cache, API key, empty previous key, watcher off and debounce 1. Uvicorn stayed live (200). Readiness, authenticated list and read returned 503, anonymous list 401, `/ui/` 404. Semantic search unavailable. No sync. Stopped Markdown and database hashes unchanged. |
| Same installation, [supervised migration](VB161F_DEPLOYMENT.md#before-changing-an-installation) | Added persistent state, independent continuity, read-only verified receipt, HTTPS origin and proxy trust. Used upgrade proof for v1.6.0, administrator claim, login, preview, import, activation and restart. Bad proof 403 and replay 409. Watcher, MCP HTTP, MCP writes and Quick Capture stayed off. External Markdown addition survived. |
| Second v1.6.0 installation, supervised with both keys, read-only MCP HTTP and Quick Capture enabled | Both keys worked. Anonymous MCP returned 401. MCP initialized at 1.7.0, read the note and excluded create. Administrator capture persisted. Cookie alone could not access machine routes. |

Both supervised runs used HTTPS TestClient semantics for account operations and
offline Uvicorn containers for service checks. Complete filesystem receipts matched
across recreation and restart. Initial sync reused both 384-dimensional chunk rows
byte for byte. The astronomy query ranked the expected note first. The first probe
asserted three notes too early. Fresh runs observed two at readiness, then three
after sync. Verify actual coverage separately. Restart reused all three.
With writers stopped, preserved the candidate index, restored the original database
and v1.6.0 settings and image, and retained current Markdown. Both rollbacks indexed
one addition, reused two, preserved all three file hashes and passed SQLite integrity,
access, denial and ranking checks. Containers exited cleanly and fixtures were removed.

Separately, a managed installation imported under the [earlier image digest](#v200-published-image-verification)
reopened on this candidate with its state, continuity, receipt and settings unchanged.
Both keys, MCP reads, index reuse, administrator session and capture passed. These
VB-164C checks cover synthetic Docker storage only. No live proxy, ZFS or appliance was tested.

### VB-164G physical TrueNAS qualification

**Owner-reported pass, recorded 2026-12-20.** The owner installed the prepared
`vaultbridge:vb164c-7171d1e` candidate as a fresh native Custom App via YAML on
physical TrueNAS 25.10.8. The results below come from the owner's manual acceptance.
No independent appliance tests were run for this report.

The owner used two dedicated ZFS test datasets with independent continuity storage
and three synthetic read-only Markdown notes. Existing Nginx Proxy Manager served
trusted local HTTPS on a dedicated hostname. It reached the backend directly on
port 8000 over a shared Docker network. The deployed YAML published no backend port.

| Check | Owner's observation |
| --- | --- |
| Installation and storage | Installation and startup succeeded. The owner verified physical ZFS storage identity and all five mounts, then explicitly approved storage. `/vault` and `/operator` were read-only. `/data`, `/state` and `/continuity` were writable. |
| Administrator and restart | Administrator initialization and account creation succeeded. After Stop/Start through TrueNAS middleware, readiness returned `{"ready":true}`. |
| Dashboard | Listed `Garden.md`, `Observatory.md` and `Transit.md`. Markdown rendered correctly. Relationships and backlinks resolved. |
| Literal search | `COBALT-731` returned `Observatory.md`. |
| Semantic search | `astronomy telescope galaxies` returned `Observatory.md` with semantic score `0.6992` and combined score `0.4937`. |
| Machine access | The owner generated and activated a machine credential. Authenticated REST listed all three notes. |
| MCP | Initialization reported VaultBridge `1.7.0`. The server advertised exactly the ten expected read-only tools. `read_note` returned the complete contents of `Transit.md`. |
| Anonymous access | The REST request and MCP initialization each returned HTTP 401. |

This acceptance covers the fresh read-only installation and middleware restart.
The [VB-165 onboarding observations](../BACKLOG.md#vb-165-onboarding-feedback)
are follow-up work.

### TrueNAS publication gate

**Outstanding qualification.** Verify a supervised upgrade from an installed
v1.6.0 Community App to v1.7.0 and rollback to v1.6.0 using the generated catalog
package on an authorized disposable TrueNAS installation. Confirm that settings,
storage and access survive the transition and that rollback retains current
Markdown. VB-164E rehearsed the transition in Docker. VB-164F prepared the
packages offline. VB-164G used a fresh Custom App and exercised no catalog upgrade.

On 2026-12-17 the upstream [1.0.16 pin](https://github.com/truenas/apps/blob/7d23f9b00c541a0240dacb25b15d6bab98c701b9/trains/community/vaultbridge/1.0.16/ix_values.yaml)
was `1.6.0` plus digest. Its [template](https://github.com/truenas/apps/blob/7d23f9b00c541a0240dacb25b15d6bab98c701b9/trains/community/vaultbridge/1.0.16/templates/docker-compose.yaml)
checks only liveness and supplies neither a storage receipt for the two mounts
nor persistent state, continuity, HTTPS origin or proxy trust by default.
[Renovate](https://github.com/truenas/apps/blob/7d23f9b00c541a0240dacb25b15d6bab98c701b9/.github/renovate-config.js#L27-L114)
can group the exact `1.7.0` tag and digest as a minor update, as with the
[previous minor bump](https://github.com/truenas/apps/pull/6844). A proposed
image bump, merge, catalog publication and appliance upgrade are separate events.

The owner authorized publication without a confirmed Renovate hold and accepted
the possibility of an automated proposal.

**2026-12-21 · Community catalog update.** TrueNAS merged [Renovate PR #7004](https://github.com/truenas/apps/pull/7004)
and published [package 1.0.17](https://github.com/truenas/apps/blob/119011ce98bbe91e625c186e1590aa95cb43c888/trains/community/vaultbridge/app_versions.json).
Its [image pin](https://github.com/truenas/apps/blob/119011ce98bbe91e625c186e1590aa95cb43c888/trains/community/vaultbridge/1.0.17/ix_values.yaml)
matches the v1.7.0 index above. The [deployment template](https://github.com/truenas/apps/blob/119011ce98bbe91e625c186e1590aa95cb43c888/trains/community/vaultbridge/1.0.17/templates/docker-compose.yaml)
still mounts only `/vault` and `/data` and checks only `/health/live`. This public
package differs from the experimental 1.0.17 used in the migration rehearsal.
Verify an installed supervised migration and rollback before recommending a
Community upgrade.

**2026-12-22 · VB-164K owner report.** On TrueNAS 25.10.8, Community 1.0.17
ran the published v1.7.0 image with one named `default` space and no storage
approval. Inside the container, `/health/live` returned 200, `/health/ready`
503 and `/ui/` 404. The report did not establish an authenticated post-upgrade
read or rollback.

Disposable Docker tests reproduced those responses. With the public two-mount
template, a local prototype restored REST and previously enabled MCP HTTP on
compatible synthetic indexes after one explicit approval of both mounts. It
also limited tool discovery and calls to prior effective permissions. A storage
receipt alone left `read_notes` callable in the read-only MCP control. Released
v1.7.0 ignores the proposed environment setting. The Dashboard still requires
[separate state, continuity and HTTPS setup](VB161F_DEPLOYMENT.md#before-changing-an-installation).
Installed Community upgrade and rollback remain unverified. The v1.7.0
publication exception does not extend to v1.7.1.

**2026-12-23 · VB-164Q owner report.** On physical TrueNAS 25.10.8 the owner
installed a fresh split-layout Custom App via YAML. The local image was built from
`f855b66851d62f29a7a45639a78556d191d6be72` for `linux/amd64`, loaded from a
checksum-verified local archive and run as `568:568`. One implicit `default`
workspace used synthetic notes and just two bind mounts, a read-only vault and
read-write data with the index at `/data/index`.
The owner compared ZFS identities across two disposable containers and checked
the running identities and installed receipt against the approved copy before
and after the final application Stop/Start.

- HTTPS administrator claim and sign-in succeeded. Dashboard showed three notes,
  literal and semantic search found the expected note, and Integrations showed active revision 5.
- Before and after Stop/Start, readiness and authenticated REST list/read passed.
  Anonymous REST and MCP returned 401. MCP `2025-11-25` and `2026-07-28` each
  listed the expected ten tools. Only `read_note` and `related_notes` were exercised,
  and both passed on each version. Final REST and MCP checks used the installed
  test configuration. No separate post-restart browser sign-in or write-denial trial was reported.
- Settings showed “Semantic index · unavailable” and “Search unavailable · Refresh required”
  alongside ready indexing with 3 notes and 3 chunks. The owner read SQLite header
  bytes `02 02` at offsets 18 and 19 after restart, at a different time from the screenshot.

This result predates the Dashboard fix and leaves the publication gate unchanged.
It does not qualify an installed Community migration or rollback, ixVolume lifecycle,
NAS reboot, snapshot recovery, a release image or a build containing the fix.

## v2.0.0 published image verification

**Historical verification · 2026-12-12 UTC.** The following record describes the
images and tags as observed at publication. The owner retired the release, its tags
and the associated stable and candidate images on 2026-12-20. Use the [current deployment guide](VB161F_DEPLOYMENT.md).
The original release was published at 18:26:17 UTC. The [archived changelog](https://github.com/mrtrollex/VaultBridge/blob/356ef08d84b7abe8e7b841360e7f508794da7d4f/CHANGELOG.md)
retains the original stable and candidate entries.
The annotated tag pointed to `4065c83285bc08e50cced9d155b716a21279f090`, with the same
tree as reviewed checkout `258bb0055f79813b5d40e222a5ade8918f13258f`.
[CI](https://github.com/mrtrollex/VaultBridge/actions/runs/49009712239) passed python,
dashboard-e2e and docker. [Publication](https://github.com/mrtrollex/VaultBridge/actions/runs/49009921002)
passed source verification, build and push, and stable alias reconciliation on that release SHA.
The published manifest job reported the index below.

| GHCR object | SHA-256 |
| --- | --- |
| `ghcr.io/mrtrollex/vaultbridge` OCI index | `831c549773e2acb7be660cfad993fbff10a75a9796c4642eb342bc4bb62f6152` |
| linux/amd64 manifest | `310f10408eb08ab3772b6602122b9595d4cf45962589e4d28774742aa525bb7b` |
| Configuration | `cb23098c86848cd92269684af3ee8086b78b6d10dc74f2557ced73687575667a` |

An anonymous Docker pull by index digest with an empty client configuration succeeded.
Independent anonymous pull-scope GHCR reads verified the SHA-256 of each object against
its reference. The index had one runnable platform. Docker matched the index ID, all ten
ordered rootfs DiffIDs, user `568:568` and configuration labels. OCI source and URL were
`https://github.com/mrtrollex/VaultBridge`, revision was the peeled SHA, version was
`v2.0.0`, title was VaultBridge, license was MIT and creation time was 18:32:51.240 UTC.
All 99 files under the image's `/app/app` matched the release Git blobs byte for byte.
The release pyproject, application, FastAPI and MCP versions agreed on `2.0.0`.

### Tag readback

All 26 listed GHCR tags resolved anonymously. Hashing the returned manifests gave
the stable index for `2.0.0`, `2.0`, `2` and `latest`. The earlier G2 observations
still matched for the following tags.

| Preserved tags | Index SHA-256 |
| --- | --- |
| `2.0.0-rc.1` | `6f9cf37944044c98d24f559c77c6a8f91cb448f5453e483442fb718bf0b7f9c6` |
| `1.6.0`, `1.6`, `1` | `f1f94e9e0d51b2225a88045b742695635527fc4ed062d7d5ead82ccf09f7d497` |

All 13 v1 Git release tags matched local commit targets. The other exact GHCR tags
matched the historical digests in this ledger or the original publication logs for
[1.2.1](https://github.com/mrtrollex/VaultBridge/actions/runs/35507290152),
[1.4.0-rc.1](https://github.com/mrtrollex/VaultBridge/actions/runs/38045669465)
and [1.5.0-rc.1](https://github.com/mrtrollex/VaultBridge/actions/runs/43269828552).
Minor aliases 1.0 through 1.5 matched their latest stable patch, including 1.2.1 for 1.2.

### Bounded stable smoke

Native Ubuntu 26.04 WSL2 dockerd 29.1.3, linux/amd64, exact digest, no published
ports, dropped capabilities, two CPUs, 3 GiB limit, disposable tmpfs vault and data.
The first offline attempt without a mount receipt returned 503 for a valid read.
With a matching receipt the read succeeded, but offline startup with an empty model
cache left the semantic index in error and readiness at 503.

For the passing runs, the disposable harness compared two same-container mount
observations before starting Uvicorn and allowed normal model download with an empty
vault. This fixture procedure does not authorize automatic receipt approval in service.
Within the 165-second probe limit, liveness and readiness returned 200 and health
reported semantic search available. After sync, the probe added one synthetic note.
Missing and invalid credentials returned 401, and a random valid key read the exact
content over loopback REST. With MCP HTTP enabled and writes disabled, anonymous
access returned 401, initialization reported 2.0.0, tools included read_note and
excluded create_note, and read_note returned the marker. Clean stop exited 0 without
OOM. Containers and temporary data were gone at final inspection. The pulled image
remains cached. No stable migration or semantic ranking suite ran.

### Qualification carried forward

- [G1 local RC1](evidence/vb-161g1/README.md) owns the v1.6.0 and development
  migration and rollback checks with deterministic embeddings.
- G2 tested the [published RC1](https://github.com/mrtrollex/VaultBridge/actions/runs/48994709947)
  on native WSL Docker. The retained local G2 bundle passed its checksum check.
  It records v1.6.0 import, real MiniLM-L12-v2 semantic ranking, reuse of both
  384-dimensional embedding rows, capture and restart. The ONNX SHA-256 was
  `634d0f66c29dc934c8fa72b8a4fe91dd4d420a22f1d82a241058d4316e659a99`.
- RC1 failed TrueNAS storage preflight. The [owner's G3 probe](evidence/vb-161g3/README.md)
  verified stable, distinct ZFS identities through restart and recreation on the
  unpublished RC2 candidate. Direct readback of `app/core/storage_identity.py` from
  that retained OCI index and the published stable image matched the release source
  at SHA-256 `0701178903db9c7ade92b39b0a6c7ea955dd25b139ea4857542892b3b7f33cc2`.
  This confirms inclusion of the reviewed descriptor-based ZFS fallback.

The [owner exception](adr/0013-vaultbridge-v2-product-architecture.md#owner-exception-for-v200)
still applies. Stable TrueNAS service behavior, installed app lifecycle, appliance
reboot and pool import remain unverified. No deployment or catalog change occurred.

## v1.6.0 preparation

The [candidate release notes](V160_RELEASE_NOTES.md) cover the delivered Dashboard, legacy upgrade,
named opt-in and rollback. The [VB-156E qualification record](VB156E_QUALIFICATION.md) owns the source
and local-image results and open browser gates. Stable publication requires separate exact-source CI,
review and owner disposition of applicable qualification limits. Verify the released digest before
deployment testing and record TrueNAS catalog delivery independently.

## v1.5.0 release evidence

Read-only reconciliation on **2026-11-19**; no release or external repository was changed.
This section is the canonical v1.5.0 identity/evidence record for current documentation.

| Observation | Verified result / source |
| --- | --- |
| GitHub Release | [v1.5.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.5.0), published `2026-11-19T14:39:44Z`, non-draft, non-prerelease; latest published stable at inspection |
| Annotated tag | `38aeea3b4cc09fdb8657dd3f7ddadce5f43dd464` resolves to `90ec06fefe6d4f9ea77b090787b794861ef57235` ([tag object](https://api.github.com/repos/mrtrollex/VaultBridge/git/tags/38aeea3b4cc09fdb8657dd3f7ddadce5f43dd464)) |
| Exact-source CI | [44370500086](https://github.com/mrtrollex/VaultBridge/actions/runs/44370500086): `python`, `docker`, `dashboard-e2e` succeeded on that source SHA |
| Publication | [44546183208](https://github.com/mrtrollex/VaultBridge/actions/runs/44546183208): `Verify release source`, `Build and publish`, `Publish stable aliases` succeeded |
| Stable OCI index | `ghcr.io/mrtrollex/vaultbridge@sha256:e6547057d9dc495e9d25eb0970416076979fedae8cf0349628bad8bb988cd0dc` |
| linux/amd64 manifest | `sha256:ceb48a8f81cee386db28c60742f58d0177f0775ea445c02c203b0c3cd08c233b` |
| Image configuration | `sha256:96d8d4a730b8093a269f7bb42ec37781494f9da7b0ad62e31bbc83357292bdb4` |
| OCI labels | version `v1.5.0`, revision `90ec06fefe6d4f9ea77b090787b794861ef57235`, source `https://github.com/mrtrollex/VaultBridge`, license `MIT` |
| Mutable aliases at inspection | `1.5`, `1`, `latest` all resolve to the stable OCI index above; future alias movement does not change this dated observation |
| Preserved legacy stable | `1.4.0` and `1.4` resolve to `sha256:48dc17d501cab2ee0fc29da57f6194cd9e08e4215c04a81a88c7c37ab3faa4ee`; OCI revision `16488735e7a19a6283707a1b6995249432916ca8`, version `v1.4.0` |

GHCR observations used anonymous pull-scope registry authentication, SHA-256 calculation of returned
manifest bytes and image-configuration label readback. No local Docker credentials were used.
The local `docker buildx imagetools inspect` attempt was blocked by a missing
`docker-credential-desktop` helper; direct registry reads supplied the identity evidence instead.
This is manifest/configuration verification, **not a complete image-layer pull or runtime test**.
Remote CI/publication results are independent recorded evidence, not tests rerun by this cleanup.

### RC2 and operator-provided stable canary evidence

The published [v1.5.0-rc.2](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.5.0-rc.2)
retains source `c753b42400dc1232714172546d8b3ad1c39cc652` and OCI index
`sha256:4058242dc38fe4d1547a5dd5ecd944e95eb07f72cf192ddf3c32fc269cc5f5fc`.
Its [exact-source CI 43724876866](https://github.com/mrtrollex/VaultBridge/actions/runs/43724876866)
and published qualification record are historical RC evidence, not stable-image equivalence proof.

The prior isolated RC2 copied-vault canary enumerated **801** Markdown paths and evaluated **800**.
The operator subsequently identified one approximately **29.5 MB** Markdown file containing **36
inline Base64 image markers**, above default `MAX_NOTE_BYTES=1000000`. This explains the observed
`note_unavailable` outcome under the configured size policy. The report identifies no private note,
path, subject or content. It does **not** establish a later complete 801/801 semantic regression.

Separately, the task owner reports isolated stable-image passes for:

- REST authentication and space isolation;
- semantic retrieval and persisted index reuse;
- filesystem-watcher update and graceful restart;
- MCP HTTP read-only behavior and MCP stdio read-only behavior.

These are **operator-provided canary observations**, not independently recorded CI or a new run by
this cleanup. Raw canary logs were not supplied for independent requalification. Do not infer MCP
write verification, live production migration, Community catalog upgrade or rollback completion.
The public GitHub Release body still reflects the earlier unresolved-size diagnosis at inspection;
only repository documentation is corrected here. Native C/C++ security uncertainties retained by
the RC publication are not resolved or reclassified by the later operator report or this cleanup.

### TrueNAS upstream snapshot and remaining gates

Read-only inspection pinned [truenas/apps `8fd9c079ad13e823d4bd274655deabdbb6d7d97c`](https://github.com/truenas/apps/tree/8fd9c079ad13e823d4bd274655deabdbb6d7d97c).
[Development metadata](https://github.com/truenas/apps/blob/8fd9c079ad13e823d4bd274655deabdbb6d7d97c/ix-dev/community/vaultbridge/app.yaml)
and [generated package 1.0.12](https://github.com/truenas/apps/blob/8fd9c079ad13e823d4bd274655deabdbb6d7d97c/trains/community/vaultbridge/1.0.12/app.yaml)
select app `1.4.0`; generated `ix_values.yaml` pins the preserved 1.4.0 OCI index above.
Development/generated questions still omit dedicated MCP fields. This is a dated source snapshot,
not installed-state evidence. Catalog image versions update automatically; no version-only PR.
Dedicated fields, legacy `additional_envs` migration and named mounts/configuration need distinct
reviewed scope. VB-082 Edit App persistence, host reboot, actual generated-catalog upgrade,
rollback/recovery and ixVolume retain/remove remain open operator gates. A Custom App image swap
or generic restart does not establish them.

## v1.4.0 stable publication — reconciled 2026-11-11

[v1.4.0](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.4.0) was published on
`2026-10-10T18:13:27Z`, non-draft and non-prerelease. Annotated tag object
`714c849c53afa7f0747f2e377d80d17d790c3d46` resolves to source
`16488735e7a19a6283707a1b6995249432916ca8`. Publication workflow
[38074909687](https://github.com/mrtrollex/VaultBridge/actions/runs/38074909687) succeeded:
`Verify release source`, `Build and publish`, `Publish stable aliases` all passed.
The former pending-publication status is superseded; preserve the tag/Release/source/artifacts.

These live GitHub checks establish publication. A fresh anonymous stable-digest pull, alias/OCI
readback, functional/MCP gate or stable deployment was **not** executed by VB-153. Do not infer
those observations from a green workflow or assign the rc.2 digest to the stable rebuild.
The [v1.4.0 notes](V140_RELEASE_NOTES.md) describe that stable source; the
[P4 procedure](V140_RC_RUNBOOK.md#p4-stable-publication--v140) is retained historical reference.

## Historical v1.5.0 preparation snapshot — 2026-11-11 (superseded)

The following source-preparation claims retain their original date/scope;
the v1.5.0 record above supersedes their pending-publication language.

VB-154 begins at `65958c5a8b124fac899454aef64b7822021cb3e5`, merged VB-153 PR #152 after
accepted VB-151/VB-152. Exact-main [CI 43016049057](https://github.com/mrtrollex/VaultBridge/actions/runs/43016049057)
passed python, docker and dashboard-e2e. Current source metadata is prepared as **1.5.0-rc.2**;
it remains unpublished and requires separate acceptance and exact preparation-merge CI.
See [notes](V150_RELEASE_NOTES.md), [executable runbook](V150_RC_RUNBOOK.md) and
[VB-154 verification](VB154_VERIFICATION.md). The [VB-153 ledger and four-task plan](VB153_RELEASE_READINESS.md)
require version preparation, authorized RC publication, exact-image legacy **and named** checks,
disposable deployment/restart/recovery evidence, then explicit stable authority and stable-image
readback. Passing source tests or the old rc.2 canary cannot qualify this image. TrueNAS Community
App field delivery/migration/lifecycle remains separate and pending; no production access occurs.

## v1.4.0-rc.2 publication evidence — 2026-10-10

| Stage | State / required evidence |
|---|---|
| RC PUBLICATION — PASS | Published non-draft prerelease from exact reviewed source; source verification and image publication passed; stable-alias job skipped. |
| EXACT IMAGE — PASS | OCI identity agreed with release source; `verify_release_image.py` immutable-image gate and `smoke_mcp_http.py` read-only/write-enabled container smoke passed against the exact digest below. |
| BOUNDED O1 RUNTIME/IMAGE — PASS | TrueNAS 25.10.7 disposable Custom App rc.1 -> rc.2 image swap and real App Stop/Start passed the tested checks in the [RC runbook](V140_RC_RUNBOOK.md#completed-bounded-o1-runtimeimage-canary--2026-10-10). |
| P4 — HISTORICAL PRE-PUBLICATION STATE, SUPERSEDED | The original rc.2 record stopped at stable source preparation. Stable v1.4.0 was subsequently published; the verified publication identity is recorded above. This rc.2 ledger supplies no stable-digest functional verification. |
| PACKAGE / LIFECYCLE — NOT YET VERIFIED | Real current-package migration, legacy MCP Host/Origin into dedicated fields, Edit App persistence, generated public-catalog upgrade, host reboot, catalog rollback/recovery and new-package ixVolume retain/remove. P5 requires refreshed upstream and a verified published stable image; O3 remains pending. |

The [V140_RC_RUNBOOK.md](V140_RC_RUNBOOK.md) preserves historical procedures. Published stable
is now v1.4.0; the rc.2 evidence below retains its original image identity.
P2 pinned upstream package `1.0.3` / image `1.3.0`; refresh before package operations. `v1.4.0-rc.1` was published and its
exact OCI image verified; the bounded TrueNAS 25.10.7 runtime/image canary passed its tested checks.
The rc.2 Custom App image swap is not a real catalog migration and cannot live-prove the
watcher-debounce package-preparation repair. Historical sections below preserve their original SHA/digest and
then-current tool/session/package evidence. `verify-vb075-image.sh` is v1.1.0 evidence only.

### Exact rc.2 publication and OCI identity

- Tag / GitHub Release: [`v1.4.0-rc.2`](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.4.0-rc.2).
  `draft=false`, `prerelease=true`, `publishedAt=2026-10-10T14:19:41Z`.
- Exact reviewed/source commit: `01f3c105b9e5b787e91914ea89879881dd988fb4`.
- Release workflow: [run 38059164718](https://github.com/mrtrollex/VaultBridge/actions/runs/38059164718).
  `Verify release source` **PASS**; `Build and publish` **PASS**;
  `Publish stable aliases` **SKIPPED**. Stable aliases were not advanced by this RC publication.

```text
OCI index: sha256:6be3f86fd01b4b337704a17f8b8b8da57d6fb5ab62281344e18638acbf16a02f
immutable image: ghcr.io/mrtrollex/vaultbridge@sha256:6be3f86fd01b4b337704a17f8b8b8da57d6fb5ab62281344e18638acbf16a02f
linux/amd64 runtime manifest: sha256:633deac16bb757c37cc3792bc03e6ebb13caf8ebc24944147cdd27799c0c47f3
BuildKit attestation manifest: sha256:52a6a27b78f6249f6a2395a7dfb10a88d5a7d3cc367dcaedc1b2c3aaf1ccec8c
```

OCI revision/source/version/license identity agreed with the release source.
`scripts/verify_release_image.py` against this digest reported **Release immutable-image gate = PASS**,
revision `01f3c105b9e5b787e91914ea89879881dd988fb4`, runtime version `1.4.0-rc.2`.
`scripts/smoke_mcp_http.py` against the same digest reported **read-only/write-enabled container
smoke = PASS**. These are completed observations supplied by the assigned evidence task, not
checks rerun by this documentation change.

## `v1.3.0` release evidence

Release date: 2026-09-24. Independent verification date: 2026-09-25.

VaultBridge `v1.3.0` is a published stable, non-prerelease GitHub Release from source commit
`a7e14ece0de74632d1d9be599d53678931dc64b3`. The release workflow, immutable GHCR image,
stable aliases, OCI metadata, anonymous exact-digest pull, MCP smoke, and full functional gate were
independently verified after publication.

### Release scope

- VB-100 through VB-104 add contained Obsidian wikilink parsing/resolution, verified outgoing links
  and backlinks, shared REST/MCP relationship tools, and the dashboard Relationships UI.
- VB-105 adds separate graph-aware retrieval evaluation. Its evidence did not authorize or change
  production semantic ranking, model, chunking, or index/storage format.
- VB-106 adds default-off MCP `create_note` and `append_note` parity and first-class TrueNAS MCP
  configuration source.
- Existing REST compatibility and release-workflow behavior remain unchanged.

### Release gate ledger

| Gate | Status | Evidence |
|---|---|---|
| Source version alignment | **PASS** | `pyproject.toml`, FastAPI metadata, MCP server metadata, and the intentional application-version regression assertion all target `1.3.0`. |
| Stable GitHub Release | **PASS** | [`v1.3.0`](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.3.0) is published, non-draft, non-prerelease, and its annotated tag resolves to the exact release source. |
| Release workflow | **PASS** | Run [`36019163750`](https://github.com/mrtrollex/VaultBridge/actions/runs/36019163750) completed successfully at the release source; `Verify release source`, `Build and publish`, and `Publish stable aliases` all passed. |
| OCI identity and aliases | **PASS** | Exact OCI index, `linux/amd64` runtime manifest, BuildKit attestation, platform, and required OCI labels match the release. Tags `1.3.0`, `1.3`, `1`, and `latest` all resolve to the recorded index. |
| Anonymous pull | **PASS** | The exact digest was pulled successfully with a new empty Docker configuration, without operator credentials. |
| Immutable-image MCP verification | **PASS** | The exact digest passed disabled HTTP, the seven-tool read-only surface, official-client Streamable HTTP sessions with both current and previous keys, invalid Bearer/Host/Origin rejection, structured outgoing-link/backlink calls, the write-enabled nine-tool surface, disposable create/append/deduplication, clean shutdown, and fail-visible disposable-root cleanup with an explicit absence assertion. |
| Immutable-image functional gate | **PASS** | The exact digest passed health, dashboard/assets/security headers, authenticated list/read/literal/semantic retrieval, real semantic readiness, relationship endpoints, CLI, restart persistence, privacy-safe logs, clean stop, and disposable cleanup. |
| Upstream TrueNAS delivery | **PARTIAL / SEPARATE LIFECYCLE** | At upstream `truenas/apps` master commit `f39f282e8a58fe57372ca0f005123c84b2ecee31`, package `1.0.2` selects application image `1.3.0`. The upstream source/generated form still lacks the four first-class MCP fields, so that UI delivery remains separate. No live TrueNAS upgrade/runtime validation is claimed here. |

### Exact release source and workflow

```text
GitHub Release: https://github.com/mrtrollex/VaultBridge/releases/tag/v1.3.0
annotated tag object: 72fdecb09790b1399773de53a0192cf878f13440
release source commit: a7e14ece0de74632d1d9be599d53678931dc64b3
release workflow: 36019163750
release workflow URL: https://github.com/mrtrollex/VaultBridge/actions/runs/36019163750
release workflow conclusion: success
```

The public GitHub API reported `draft=false`, `prerelease=false`, publication at
`2026-09-24T15:18:06Z`, and an annotated tag whose target object is the exact commit above. The
workflow run used that same `head_sha`; all three release jobs completed successfully.

### Published OCI evidence

```text
repository: ghcr.io/mrtrollex/vaultbridge
verified aliases: 1.3.0, 1.3, 1, latest
OCI index digest: sha256:5a1709c279c3731f891b59026adb7e8f5497c299687596b74b49ffd64a9f5a0e
linux/amd64 runtime-manifest digest: sha256:13d41a301b9a43a460227c55ecc2e3244bd7ca3036301a1f405d60cbd08ebec3
BuildKit provenance attestation digest: sha256:e4a25b57865abfea0d39264c018036fbc571666e25145fa2a86662641b794094
platform: linux/amd64
org.opencontainers.image.revision: a7e14ece0de74632d1d9be599d53678931dc64b3
org.opencontainers.image.version: v1.3.0
org.opencontainers.image.source: https://github.com/mrtrollex/VaultBridge
org.opencontainers.image.licenses: MIT
```

All four tags resolved to the same OCI index. The exact immutable reference below was anonymously
pulled with an empty Docker configuration and used for every container verification:

```text
ghcr.io/mrtrollex/vaultbridge@sha256:5a1709c279c3731f891b59026adb7e8f5497c299687596b74b49ffd64a9f5a0e
```

### Immutable-image MCP verification

`scripts/smoke_mcp_http.py --image <exact digest>` passed. With MCP disabled, `/mcp` remained
unavailable. With it enabled, the official Streamable HTTP client saw exactly seven read-only tools.
Separate official-client sessions authenticated with the current key and `API_KEY_PREVIOUS`; each
successfully called `list_notes` and asserted the structured note list contained the disposable
`Smoke.md`. Missing and invalid Bearer credentials, invalid Host, invalid present Origin, REST
compatibility, and clean shutdown behaved as required.

With writes enabled, the surface added exactly `create_note` and `append_note`. The client created
sanitized `MCP Smoke/Relationship Target.md` and `MCP Smoke/Relationship Source.md` notes. A
`note_links` call on the source asserted structured content containing one resolved relationship
whose target was `MCP Smoke/Relationship Target`, heading was `Verified Section`, alias was
`Synthetic target`, and canonical `resolved_path` was `MCP Smoke/Relationship Target.md`. A
`note_backlinks` call on the target asserted structured content containing the canonical
`MCP Smoke/Relationship Source.md` source path with the same target, heading, and alias metadata.
The disposable create, append, duplicate-append suppression, read-back, and clean shutdown checks
also passed. The corrected verification run completed at `2026-09-25T16:25:31Z` against the exact
digest above. It created only
`<host-temporary-directory>/vaultbridge-vb093-<run-id>` (host-user path redacted), restored removal permissions for
the deliberately restricted `Smoke.md` when required, removed that root, and passed the harness's
explicit post-removal absence assertion. An independent `Test-Path -LiteralPath` check after the
process exited returned `False`. Earlier MCP smoke runs are not used as successful cleanup evidence;
their unrelated historical temporary roots were left untouched.

### Immutable-image full functional verification

A disposable local stream adaptation of the historical `scripts/verify-vb075-image.sh` behavior was
used without modifying that tracked evidence script. The final gate ran the VaultBridge container
as UID:GID `568:568` with all capabilities dropped; WSL root was used only so the harness could
remove model-cache files owned through the bind mount. The gate passed at `2026-09-25T15:15:02Z`
with Docker `29.8.0` on `linux/amd64`.

```text
initial semantic readiness: 22 seconds
restart semantic readiness: 4 seconds
liveness/readiness/rich health: PASS
dashboard/assets/security headers: PASS
authenticated API/list/read/literal/semantic: PASS
real semantic retrieval: PASS
outgoing links/backlinks on sanitized synthetic wikilinks: PASS
CLI availability: PASS
derived semantic persistence/restart: PASS
privacy-safe logs: PASS
clean stop: PASS
disposable cleanup: PASS
```

Only disposable synthetic Markdown, credentials, and derived data were used. No operator vault,
credential, semantic-data directory, or running production instance was accessed.

### Current TrueNAS boundary

The packet's task-start expectation was package `1.0.1` with image `1.2.1`, but upstream changed
independently before this verification completed. On 2026-09-25, `truenas/apps` master commit
`f39f282e8a58fe57372ca0f005123c84b2ecee31` and generated `catalog.json` reported Community
package `1.0.2`, application image `1.3.0`, and library `2.3.11`. Both upstream source and generated
package forms still omit `MCP_HTTP_ENABLED`, `MCP_WRITE_ENABLED`, `MCP_HTTP_ALLOWED_HOSTS`, and
`MCP_HTTP_ALLOWED_ORIGINS`. Thus the catalog now selects the v1.3.0 image, but first-class MCP form
delivery and live TrueNAS lifecycle verification remain separate from this completed application
release evidence.

## `v1.2.1` release evidence

Release date: 2026-09-20.

VaultBridge `v1.2.1` is a published stable, non-prerelease GitHub Release from source commit
`59666d75b6ec1d4ca01430d61669f212d46180b5`. Release-triggered workflow run
[`35507290152`](https://github.com/mrtrollex/VaultBridge/actions/runs/35507290152) passed release-source
verification, image publication, and stable-alias publication. The release contains the dashboard
favicon and sanitized TrueNAS canary screenshots prepared in the source release diff.

Publishing `v1.2.1` did not update the accepted TrueNAS Community App. At that release point, its
catalog package was `1.0.0` and its application image was `1.1.0`.

## `v1.2.0` release evidence

Release date: 2026-09-20.

VaultBridge `v1.2.0` is a published stable, non-prerelease GitHub Release from source commit
`375bf484fbe6a302424951d33c701f6fd9773e3f`. Exact-source CI and independent inspection of the
published immutable image passed. This section records both the initial pre-publication workflow
failure and the successful recovery without confusing the release image source with the later
workflow implementation commit.

### Release gate ledger

| Phase | Status | Evidence |
|---|---|---|
| Exact-source CI | **PASS** | CI run [`35497273752`](https://github.com/mrtrollex/VaultBridge/actions/runs/35497273752) passed on release source `375bf484fbe6a302424951d33c701f6fd9773e3f`. |
| Stable GitHub Release | **PASS** | Published [`v1.2.0`](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.2.0), prerelease false, at the recorded source commit. |
| Initial GHCR publication | **FAIL — no image published** | Release-triggered run `35497653952` failed during source verification before image publication. |
| Recovery publication | **PASS** | Manual recovery run [`35501442667`](https://github.com/mrtrollex/VaultBridge/actions/runs/35501442667) passed release verification, exact-image publication, and stable-alias publication. |
| OCI identity and anonymous pull | **PASS** | All four aliases resolve to the recorded index; runtime manifest, provenance manifest, labels, platform, and anonymous exact-digest pull were independently verified. |
| Immutable-image MCP verification | **PASS** | MCP 2.2.0 import, stdio lifecycle, disabled/enabled Streamable HTTP, REST compatibility, authentication and Host/Origin rejection, official client, exact five tools, synthetic-note access, and clean shutdown passed. |
| Immutable-image functional gate | **PASS** | Exact digest passed dashboard, health, API, retrieval, CLI, persistence, privacy-safe logging, clean-stop, and cleanup checks at `2026-09-20T09:35:30Z`. |

### Exact release source and publication recovery

```text
GitHub Release: https://github.com/mrtrollex/VaultBridge/releases/tag/v1.2.0
release source commit: 375bf484fbe6a302424951d33c701f6fd9773e3f
exact-source CI run: 35497273752
exact-source CI URL: https://github.com/mrtrollex/VaultBridge/actions/runs/35497273752
exact-source CI conclusion: success
```

The first release-triggered Publish GHCR image run, `35497653952`, failed before publishing any
`v1.2.0` image. Its source-verification job ran the complete pytest tree in one process, which both
collected Playwright E2E without installed Chromium and mixed that E2E runtime with tests using
`asyncio.run()`.

PR [#75](https://github.com/mrtrollex/VaultBridge/pull/75), merged as workflow implementation commit
`604417732ee98b95c46a5a1de6e486d284a18c8d`, separated unit/integration tests from Chromium
Playwright E2E and added explicit safe `workflow_dispatch` recovery. Recovery validates the existing
published release, expected immutable source SHA, and prerelease state; publication checks out the
verified release-source SHA. Exact-image publication is independent of rolling aliases, which
converge on GitHub's current latest stable exact image.

Recovery run `35501442667` used workflow source/main commit
`604417732ee98b95c46a5a1de6e486d284a18c8d`, but verified and built release source
`375bf484fbe6a302424951d33c701f6fd9773e3f`. `Verify release source`, `Build and publish`, and
`Publish stable aliases` all passed. The former is the workflow hotfix commit; the latter is the
immutable `v1.2.0` application/image source.

### Published OCI evidence

```text
repository: ghcr.io/mrtrollex/vaultbridge
verified aliases: 1.2.0, 1.2, 1, latest
OCI index digest: sha256:b130399ddaafc0f8132febcf9a9209eb36ede287b911ffdf1e8a653fd5666102
linux/amd64 runtime-manifest digest: sha256:f21cb016d3ccebc9df9b5ee33c9006396a1003db0d769721a495204bb34e2495
BuildKit provenance attestation digest: sha256:5d9007af52b3101719be83686082293bb2481b16cf3cf27de9c6af40fc51687c
platform: linux/amd64
org.opencontainers.image.revision: 375bf484fbe6a302424951d33c701f6fd9773e3f
org.opencontainers.image.version: v1.2.0
org.opencontainers.image.source: https://github.com/mrtrollex/VaultBridge
org.opencontainers.image.licenses: MIT
```

All four aliases resolved to the same OCI index digest. Anonymous pull passed with a temporary empty
Docker configuration using this exact immutable reference:

```text
ghcr.io/mrtrollex/vaultbridge@sha256:b130399ddaafc0f8132febcf9a9209eb36ede287b911ffdf1e8a653fd5666102
```

### Immutable-image MCP verification

Every check used the exact digest above, never a mutable tag. The image contained MCP package
`2.2.0`, and importing `app.mcp_server` passed. `python -m app.mcp_server </dev/null` emitted clean
start/stop events and exited successfully.

`scripts/smoke_mcp_http.py --image <exact digest>` passed the MCP-disabled path, MCP-enabled path,
REST compatibility, current and previous API keys, invalid Bearer/Host/present-Origin rejection,
official MCP client, exact five read-only tools, `list_notes` access to a synthetic note, and clean
shutdown.

### Immutable-image full functional verification

A disposable local adaptation of `scripts/verify-vb075-image.sh` was used as the verification
harness and was not added to tracked repository state. The final successful gate used Docker
`29.8.0` on `linux/amd64` and completed at `2026-09-20T09:35:30Z`.

```text
exact runtime reference: ghcr.io/mrtrollex/vaultbridge@sha256:b130399ddaafc0f8132febcf9a9209eb36ede287b911ffdf1e8a653fd5666102
initial semantic readiness: 10 seconds
restart semantic readiness: 2 seconds
dashboard/assets/security headers: PASS
liveness/readiness/rich health: PASS
authenticated API/literal/semantic/read: PASS
CLI availability: PASS
derived semantic persistence/restart: PASS
privacy-safe logs: PASS
clean stop: PASS
disposable cleanup: PASS
```

The final WSL harness ran as root only to remove model-cache files created through the bind mount by
runtime UID 568. The VaultBridge container itself continued to run as UID:GID `568:568` with
`--cap-drop ALL`; the application did not run as root.

### Upgrade and TrueNAS boundaries

Markdown remains authoritative and unchanged. No SQLite schema migration is required. Upgrading
from `v1.1.0` to `v1.2.0` triggers one automatic rebuild of the derived semantic index because the
effective embedding/backend-artifact fingerprint changed; this is not a manual data migration.

Publishing `v1.2.0` did not update the accepted TrueNAS Community App and did not close VB-082. Its
contract at that release point was catalog package `1.0.0`, application/image `1.1.0`, library
`2.3.11`, and default Web UI port `30491`. No `v1.2.0` Community App lifecycle validation is claimed.

## `v1.1.0` release evidence — VB-075

Preparation baseline: 2026-09-02.

VaultBridge `v1.1.0` is published from source commit
`e39ed91db75f912f390c7ec915dea73369bb9252`. GitHub Actions publish run `33641163374` generated and
pushed aliases `1.1.0`, `1.1`, `1`, and `latest` for `ghcr.io/mrtrollex/vaultbridge`. Exact-source
CI and the disposable exact-image functional gate were verified on 2026-09-07; the immutable
evidence is recorded below.

`v1.1.0` is the correct Semantic Versioning target because the post-v1 source adds backward-compatible
API-key rotation, verified related-note and duplicate-candidate operations, rate limiting, expanded
CLI/index maintenance, an optional filesystem watcher, non-root model-cache improvements, and a
bundled dashboard with Overview, Literal/Semantic Search, protected access, and complete read-only
note reading. Existing endpoints, operation IDs, request/response contracts, Markdown authority,
semantic-index format/ranking, and the one-process/one-image architecture remain compatible. A patch
would understate additive features; no breaking change justifies `v2.0.0`.

### Release gate ledger

| Phase | Status | Required evidence |
|---|---|---|
| A. Release preparation | **PASS** | Reviewed version/changelog/checklist/project-state preparation is included in the released source. |
| B. Exact release candidate commit | **PASS** | Exact-source `CI` run `33640580398` passed its `python` and `docker` jobs on release commit `e39ed91db75f912f390c7ec915dea73369bb9252`. |
| C. Tag and GitHub Release | **PASS** | Stable release `v1.1.0` exists at the recorded released source commit; it was not moved or recreated by this task. |
| D. GHCR workflow | **PASS** | Successful GitHub Actions publish run `33641163374`. |
| E. OCI aliases and digests | **PASS** | Four published aliases, OCI index, `linux/amd64` runtime manifest, BuildKit attestation, and required OCI labels are recorded below. |
| F. Anonymous pull | **PASS** | Anonymous pull of the exact OCI index digest succeeded with a temporary empty Docker config. |
| G. Immutable-image functional verification | **PASS** | The exact digest passed the disposable dashboard/API/CLI/semantic/persistence/privacy/cleanup gate at `2026-09-07T17:12:10Z`. |
| H. Post-release evidence | **PASS** | Release, workflow, image, digest, platform, labels, anonymous pull, exact-source CI, and exact-image runtime evidence are recorded. |

VB-075 is complete. Publication evidence, exact-source CI, and the reproducible exact-image runtime
gate all pass without changing the published image or conflating this release gate with VB-082's
separate TrueNAS Community App lifecycle work.

### A. Release preparation

1. Finalize the changelog date as `2026-09-02` in the final source-preparation diff without treating
   that date as tag, publication, or runtime evidence.
2. Align only the established version contract: `pyproject.toml`, `app/main.py`, and the regression
   assertion in `tests/test_api.py` must all read `1.1.0`.
3. Reconcile release notes against the exact `v1.0.0..HEAD` history, including dashboard polish,
   streamlined protected access, the safe full-note reader, and the release-neutral TrueNAS design
   and definition without claiming Community App availability.
4. Run the local checks and security scan below. Keep the working tree uncommitted for review.

### B. Exact release candidate commit

Current evidence:

```text
release commit SHA: e39ed91db75f912f390c7ec915dea73369bb9252
CI workflow: CI
CI event: push
CI run: 33640580398
CI URL: https://github.com/mrtrollex/VaultBridge/actions/runs/33640580398
CI commit SHA: e39ed91db75f912f390c7ec915dea73369bb9252
CI python job: success (tests and compile check passed)
CI docker job: success (Compose validation and image build passed)
CI conclusion: success
CI completed: 2026-09-02T14:13:24Z (before the release workflow started at 2026-09-02T14:18:13Z)
```

The release commit must contain the reviewed preparation and no unrelated changes. Local checks do
not substitute for exact-commit GitHub CI.

### C. Tag and GitHub Release

Stable release `v1.1.0` has been published from
`e39ed91db75f912f390c7ec915dea73369bb9252`. This task did not create, move, or recreate it.

### D. Current GHCR workflow contract

The sole publisher is [`.github/workflows/publish-ghcr.yml`](../.github/workflows/publish-ghcr.yml):

- trigger: GitHub `release` event with type `published`, plus a manual recovery dispatch that requires
  an existing published release tag, its expected full source SHA, and matching prerelease state;
- source: verification checks out the validated release tag and records its commit SHA; publication
  checks out that verified SHA, including during manual recovery;
- repository: `ghcr.io/${{ github.repository_owner }}/vaultbridge`, normalized to lowercase by the
  metadata action;
- verification: Ruff, isolated unit/integration pytest, separately installed Chromium Playwright E2E,
  application compilation, and Compose configuration must pass before publish;
- build: repository-root context and root `Dockerfile`, with no alternate TrueNAS image;
- stable aliases from `v1.1.0`: `1.1.0`, `1.1`, `1`, and `latest`;
- architecture: no `platforms` matrix is declared, so the current Ubuntu runner builds the native
  Linux/amd64 runtime; multi-architecture support remains out of scope;
- OCI labels: `org.opencontainers.image.source`, `.revision`, `.version`, and `.licenses` are set to
  repository URL, verified release-source SHA, release tag, and `MIT`;
- artifact form: BuildKit minimal provenance is enabled and the build output digest is inspected.
  The prior stable publication produced an OCI index containing the runtime manifest and
  attestation; the verified `v1.1.0` values are recorded below.

The manual recovery path reuses the same publish job and tag policy. Exact-version publication stays
independent across release tags, while duplicate runs for one tag are serialized as one transaction.
The separately serialized rolling-alias job resolves GitHub's current latest stable release
immediately before pointing major/minor, major, and `latest` at that release's exact image. Pending
alias work may coalesce safely because every surviving job converges on the current latest stable
release. Prereleases publish only their exact version tag and skip rolling aliases.

### E. OCI alias, digest, and label verification

Record without abbreviation:

```text
GHCR workflow run: 33641163374
GitHub Release URL: https://github.com/mrtrollex/VaultBridge/releases/tag/v1.1.0
GHCR workflow URL: https://github.com/mrtrollex/VaultBridge/actions/runs/33641163374
published image repository: ghcr.io/mrtrollex/vaultbridge
published aliases: 1.1.0, 1.1, 1, latest
OCI index digest: sha256:753e613617d221c3dac311600a36cab3f2727b09f630321664eaa7b7ad6eb48c
linux/amd64 runtime-manifest digest: sha256:62ddad69cf3e4af632d40c3bcdb8f9e601fa7c04009616350f9ab706a4171e92
BuildKit provenance attestation digest: sha256:744fe630075b91cc576a18b37012c4d37d0b551b17a74cab8088a1448e5fc4a3
org.opencontainers.image.source: https://github.com/mrtrollex/VaultBridge
org.opencontainers.image.revision: e39ed91db75f912f390c7ec915dea73369bb9252
org.opencontainers.image.version: v1.1.0
org.opencontainers.image.licenses: MIT
```

Inspect all four stable aliases and require the same OCI index digest. An alias match is not enough:
inspect the runtime manifest and labels from the exact digest.

### F. Anonymous pull verification

Anonymous pull with a temporary empty Docker config: **PASS**.

Pulled reference:

```text
ghcr.io/mrtrollex/vaultbridge@sha256:753e613617d221c3dac311600a36cab3f2727b09f630321664eaa7b7ad6eb48c
```

Runtime inspection reported `OS=linux` and `ARCH=amd64`.

### G. Immutable-image functional verification

The reproducible gate in [`scripts/verify-vb075-image.sh`](../scripts/verify-vb075-image.sh) passed at
`2026-09-07T17:12:10Z` against the anonymously pulled immutable OCI index on a disposable Ubuntu
WSL2 `linux/amd64` runner with Docker `28.3.3`. It used generated one-run credentials, two synthetic
notes, a unique container, an unused loopback port, separate disposable `/vault` and `/data` mounts,
and a temporary empty Docker auth directory.

Recorded results:

```text
exact runtime reference: ghcr.io/mrtrollex/vaultbridge@sha256:753e613617d221c3dac311600a36cab3f2727b09f630321664eaa7b7ad6eb48c
anonymous pull and OCI metadata: PASS
dashboard shell/assets/CSP/nosniff/no-referrer: PASS
liveness/readiness/rich health: PASS
authenticated list/read and invalid-key rejection: PASS
literal retrieval: PASS
real semantic retrieval: PASS
CLI availability: PASS
initial semantic readiness: 5 seconds
post-restart semantic readiness: 2 seconds
derived-data restart persistence: PASS
privacy-safe application logs and dashboard asset scan: PASS
clean stops with exit code zero: PASS
container/auth/vault/data/evidence cleanup: PASS
```

The validation host lacked a normal bridge/iptables setup, so this run used the script's explicit
host-network compatibility mode and selected an unused loopback port for Uvicorn. The earlier exact-
digest TrueNAS session independently retained the normal isolated-bridge/default-container startup,
health, API, semantic, and UI evidence. Together these prove the VB-075 image criteria without
turning host-network mode into a deployment recommendation.

Later VB-082 sessions partially validated this same tag and OCI index through a disposable TrueNAS
`25.10.6` Custom App. In addition to the core runtime/API/UI record, sanitized 2026-09-08 evidence
covers API-key rotation/removal, port edit/persistence, occupied-port rejection/recovery,
permission-denied/recovery behavior, and external host-path preservation on uninstall. Every
executable pre-upstream VB-082 gate is complete, while catalog-only and eventual rollback gates keep
VB-082 partial. The exact record is in
[`TRUENAS_COMMUNITY_APP_DESIGN.md`](TRUENAS_COMMUNITY_APP_DESIGN.md#vb-082-pre-upstream-lifecycle-evidence--2026-09-08).
This downstream evidence does not alter the already-complete VB-075 release gate.

### H. Post-release evidence and downstream handoff

The complete immutable release, exact-source CI, and exact-image runtime facts are recorded here and
handed to VB-081/VB-082. VB-083 is complete after upstream PR #5805 review/merge, accepted
source/generated-entry verification, and Discover Apps availability confirmation. VB-082 remains the
separate partial TrueNAS Community App lifecycle task; release evidence and catalog acceptance do not
close its unresolved post-merge gates.

### TrueNAS Community App field boundary

The historical local `ix-dev/community/vaultbridge/` source represented the published image through
the upstream repository-plus-tag convention during release preparation:

- `app.yaml` has `app_version: 1.1.0`;
- `ix_values.yaml` uses repository `ghcr.io/mrtrollex/vaultbridge` and exact tag `1.1.0`;
- fixtures inherit that production image map and keep synthetic API keys and disposable paths;
- `app.yaml` `version: 1.0.0` is independent of the VaultBridge runtime version;
- current upstream has no dedicated digest field in this image map, so the verified OCI index digest
  remains release/live-validation evidence rather than fabricated package syntax.

After this release gate completed, upstream PR #5805 supplied the TrueNAS CDN icon, retained catalog
package `1.0.0` / app `1.1.0` / library `2.3.11`, selected default Web UI port `30491`, and merged the
accepted source plus generated catalog entry. Initial real-catalog install/form/masking/Portal, Host
Path, ixVolume configuration, healthy vault visibility, and rotation migration are
operator-confirmed. The separate VB-082 lifecycle task remains partial because edit-form persistence,
ixVolume uninstall semantics, a valid prior-state upgrade, and rollback are unresolved.

### Local preparation validation evidence

Executed on native Windows with the checked-in Python 3.12 virtual environment on 2026-09-02:

| Check | Result |
|---|---|
| `.venv\Scripts\pytest.exe -q -ra` | **PASS:** 426 passed; 15 expected privilege-dependent symlink tests skipped |
| focused application metadata, route/operation-ID, versioning, and UI contracts | **PASS:** 61 passed |
| `.venv\Scripts\python.exe -m compileall -q app` | **PASS** |
| `.venv\Scripts\ruff.exe check .` | **PASS** |
| `.venv\Scripts\python.exe -m app.cli --help` | **PASS** |
| `git diff --check` | **PASS:** no whitespace errors; normal Windows LF-to-CRLF notices only |
| high-confidence credential/private-key scan of all nine changed files | **PASS:** no credential or private-key pattern found; the existing v1.0 Compose example contains only the intentional `ci-placeholder-secret` fixture |

These checks validate the working tree only. They do not prove the future exact release commit,
GitHub CI, GHCR workflow, image pull, OCI metadata, or TrueNAS runtime gates.

### `v1.1.0` draft release notes

VaultBridge 1.1 is a backward-compatible feature release built around one platform-neutral runtime:
one FastAPI process, one normal Docker image, and independently usable API, CLI, and bundled `/ui/`
dashboard. Markdown remains authoritative; semantic data stays local and rebuildable.

Highlights:

- controlled API-key rotation with one optional previous key;
- live-verified related-note suggestions and conservative read-only duplicate candidates;
- dependency-free process-local rate limiting for protected legacy and `/api/v1` routes;
- expanded local CLI for status, literal/semantic retrieval, incremental indexing, clean reindexing,
  and stopped-service index inspection/rebuild;
- optional disabled-by-default filesystem watching through the existing indexer;
- writable local model caching in the existing derived-data location for non-root containers;
- bundled same-origin dashboard with a health-backed Overview, protected Literal and Semantic Search,
  streamlined browser-tab access, final product/accessibility hardening, and a complete safe read-only
  note reader using the existing API;
- version-neutral TrueNAS Community App design and release-neutral/static definition work that is
  ready for production image finalization after publication.

The dashboard adds no editing, index mutation, accounts/multi-user system, graph visualization, or
NAS administration. This release does not claim multi-architecture images, TrueNAS Discover
availability, upstream `truenas/apps` acceptance, live Community App validation, or a TrueNAS-specific
runtime fork.

## v1.0.0 readiness audit

Audit baseline: 2026-08-26.

VB-056 through VB-060 established the source, CI, security, deployment, and distribution gates.
A subsequent public-history rewrite intentionally changed commit identities and retired the old
release candidate artifacts. Pre-rewrite commit SHAs, workflow runs, and RC1 digests are therefore
historical evidence only and must not be used as final `v1.0.0` release evidence.

The exact rewritten source and `v1.0.0-rc.2` prerelease gates completed first. Stable `v1.0.0` then
passed exact-main CI, GitHub/GHCR publication, alias/digest verification, and the final anonymous
exact-digest TrueNAS runtime smoke test. All v1.0 release gates are complete.

| ROADMAP acceptance criterion | Status | Evidence | Post-release note |
|---|---|---|---|
| Clean install succeeds from public documentation | **PASS** | On 2026-08-25 VaultBridge was anonymously cloned from the public GitHub repository onto TrueNAS SCALE / Linux amd64 with Docker Engine 28.3.1. The generic Docker Compose deployment built successfully from source against a disposable empty vault using isolated host port `8876`. The container started successfully; `GET /health/live` returned HTTP 200 `{"ok":true}`, `GET /health/ready` returned HTTP 200 `{"ready":true}`, and authenticated `GET /api/v1/notes/list?limit=5` returned `{"folder":"","notes":[]}`. Final stable verification also anonymously pulled the public image by exact OCI digest and passed the disposable-vault runtime checks. | Repeat for future releases or when deployment behavior changes. |
| CI is green | **PASS** | Exact-main [CI run 32932765995](https://github.com/mrtrollex/VaultBridge/actions/runs/32932765995) passed both `python` and `docker` on stable source commit `1a430996c9db331f448339d233e940d7aa7b3b6d`. | Branch protection is not enabled; retain exact-commit CI as a manual gate for future releases. |
| Container image is published | **PASS** | Stable publish workflow run `32932955416` passed `Verify release source` and `Build and publish`. Public package `ghcr.io/mrtrollex/vaultbridge` is linked to `mrtrollex/VaultBridge`. Aliases `1.0.0`, `1.0`, `1`, and `latest` all resolve to OCI index `sha256:0b6734d485df83326cac0ea394b17aaa86fde0be4f7ad7dca9ca49cb531ead71`, with `linux/amd64` runtime manifest `sha256:577522d36484888de6620cd168d9129c7c9ecbb44d1be35260956ca54ecc6791`. Anonymous exact-digest pull and the final disposable-vault smoke test passed. | VB-055 is optional post-v1 multi-architecture work. |
| Public API is versioned | **PASS** | `app/api/versioning.py` registers six protected legacy/v1 route pairs from shared handlers. `tests/test_api_versioning.py` passed 24 tests; `tests/test_api.py::test_router_registration_preserves_public_contract` checks all 15 public schema paths and operation IDs. Health and `/privacy` intentionally remain unversioned. | Keep legacy aliases until a separate migration decision. |
| Full semantic rebuild does not block ordinary request handling | **PASS** | `tests/test_indexer.py::test_application_startup_is_non_blocking_and_shutdown_waits_for_sync` proves lifespan startup completes while full sync is blocked. `test_ordinary_http_requests_continue_during_full_rebuild` proves liveness and authenticated non-semantic `/api/v1/notes/list` requests succeed during blocked full sync. Semantic tests prove an older compatible index remains searchable during and after a failed refresh. | Preserve the precise guarantee: initial semantic search waits for readiness, and shutdown can still wait on uninterruptible model/filesystem work. |
| Retrieval evaluation suite exists | **PASS** | `python -m pytest -q tests/eval` passed 9 tests. The deterministic production-pipeline fixture covers 13 cases: all 13/100% Hit@1/100% Hit@3/100% MRR; English 8/100%/100%/100%; Slovak 4/100%/100%/100%; cross-language 1/100%/100%/100%; heading context 2/100%/100%/100%. | Do not change `tests/eval/baseline.json` merely to clear a future gate. This does not measure real-model accuracy or latency. |
| No known authentication/path-traversal bypass | **PASS** | VB-057 centralizes resolved-target containment for literal search, listing, and semantic enumeration and uses the validated resolved path for stat/read. Real WSL/Linux service and legacy/v1 route tests cover external file and directory links, broken links, safe internal aliases, folder scope, direct reads, and semantic cleanup. The VB-058 focused Linux selection passed 52 tests with no symlink skips; native Windows passed the full suite with only privilege-dependent symlink skips. | Continue Linux symlink coverage for future path-sensitive changes. The proportionate path-based design does not claim an OS file-descriptor sandbox against hostile concurrent filesystem mutation. |
| Secrets are not committed or logged | **PASS** | VB-060 repeated targeted scans across 85 tracked files, 328 reachable unique blobs, and the historical source archive with zero high-confidence secret hits. Only example `.env` files are tracked; generated bundles are no longer tracked; reachable author/committer metadata uses the approved noreply/service identities. Logging/observability tests verify bodies, queries, credentials, headers, exception messages, and absolute paths are omitted. | Continue targeted scanning for future releases. This was not exhaustive entropy-based secret detection. Never paste resolved Compose output or environments. |
| Upgrade/rebuild procedure is documented | **PASS** | `README.md` covers source updates, automatic signature invalidation, stopped-service `index check`, explicit `index rebuild`, and Markdown as source of truth. `README_TRUENAS.md` covers managed/source updates, bundles, rollback, automatic incompatibility rebuilds, stopped-service inspection/rebuild, and recovery. Commands match current deployment files and CLI. | Recheck if deployment files change. |

The source-level ROADMAP acceptance criteria, rewritten-source/RC2 gates, and final stable
publication plus post-publication checks all have current supporting evidence. VaultBridge
`v1.0.0` is released and every v1.0 release gate is complete.

## v1.0.0 release conclusion

- Stable `v1.0.0` is released; there are no open v1.0 release blockers.
- The Git tag, GitHub Release, and published GHCR artifact are immutable release evidence.
- VB-042, VB-043, VB-051, VB-055, and other optional/future tasks are post-v1 work, not incomplete
  v1.0 release gates.

## Supported platform statement for v1.0.0

- Production runtime: the repository Dockerfile running as a Linux container, built from source or
  pulled from GHCR after publication.
- TrueNAS: the documented source-built Custom App/shell Compose workflow on Docker-based TrueNAS
  SCALE 24.10 or later.
- Windows/macOS hosts: Docker Desktop may run the Linux container. Native Windows is a development
  and test environment, not a documented production deployment.
- Published architecture: stable `v1.0.0` verified the workflow's `linux/amd64` runtime manifest.
  Do not claim ARM64/multi-architecture support before VB-055.

## Version and artifact contract

- The immutable release identity is the `v1.0.0` Git tag and GitHub Release from one verified commit.
- GHCR tags omit `v`. `1.0.0` must identify the image built from that release tag; `1.0`, `1`, and
  `latest` are mutable stable aliases to the same digest.
- A prerelease such as `v1.0.0-rc.2` publishes only `1.0.0-rc.2` and must not update stable aliases.
- Immutable deployments use `ghcr.io/<lowercase-owner>/vaultbridge@sha256:<digest>`.
- `pyproject.toml` and `app.main.APP_VERSION` are aligned to the stable target `1.0.0`. They do not
  replace tag/release and GHCR digest identity.

## Reusable source validation

Run from the repository root. On Windows:

```powershell
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest -q tests\eval
.\.venv\Scripts\python.exe -m pytest -q tests\test_cli.py
.\.venv\Scripts\python.exe -m pytest -q tests\test_api_versioning.py
.\.venv\Scripts\python.exe -m pytest -q tests\test_health.py
.\.venv\Scripts\python.exe -m pytest -q tests\test_logging.py tests\test_request_observability.py
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m compileall -q app
git diff --check
```

Also run focused authentication and path-containment tests, including Linux symlink tests. With
Docker available:

```bash
mkdir -p /tmp/vault
API_KEY=ci-placeholder-secret OBSIDIAN_VAULT_PATH=/tmp/vault docker compose config >/dev/null
docker build -t vaultbridge:release-check .
```

Do not paste resolved Compose output because it can contain `API_KEY`.

## Isolated clean-install smoke test

Use a disposable empty vault, never a production/TrueNAS vault. Set `RELEASE_REF` to the exact
release tag or commit.

```bash
set -eu
RELEASE_REF=v1.0.0
SMOKE_ROOT="$(mktemp -d)"
git clone --branch "$RELEASE_REF" --depth 1 https://github.com/mrtrollex/VaultBridge.git "$SMOKE_ROOT/VaultBridge"
mkdir "$SMOKE_ROOT/vault"
cd "$SMOKE_ROOT/VaultBridge"
cp .env.example .env
SMOKE_API_KEY="$(docker run --rm python:3.12-slim python -c 'import secrets; print(secrets.token_urlsafe(48))')"
{
  printf 'API_KEY=%s\n' "$SMOKE_API_KEY"
  printf 'OBSIDIAN_VAULT_PATH=%s\n' "$SMOKE_ROOT/vault"
  printf 'API_PORT=8765\nPUID=%s\nPGID=%s\n' "$(id -u)" "$(id -g)"
  printf 'MAX_NOTE_BYTES=1000000\n'
  printf 'SEMANTIC_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2\n'
  printf 'SEMANTIC_CHUNK_CHARS=600\nSEMANTIC_CHUNK_OVERLAP=100\nSEMANTIC_INDEX_BATCH_SIZE=25\n'
} > .env
docker compose up -d --build
docker compose ps
curl -fsS http://127.0.0.1:8765/health/live
until curl -fsS http://127.0.0.1:8765/health/ready; do sleep 5; done
curl -fsS 'http://127.0.0.1:8765/api/v1/notes/list?limit=5' \
  -H "Authorization: Bearer $SMOKE_API_KEY"
docker compose logs --tail 100
docker compose down
```

Record the source ref, host OS/architecture, Docker/Compose versions, readiness time, and result.
Inspect logs without copying secrets. Remove `SMOKE_ROOT` only after confirming it is disposable.

## CI release-time check

1. Confirm the exact release commit is on `main` and the worktree is clean.
2. Open the `CI` workflow run for that commit.
3. Require completed/success for both check runs named `python` and `docker`.
4. Confirm `python` ran dependency installation, full pytest, and compileall.
5. Confirm `docker` ran Compose validation and the root Dockerfile build.
6. Record the commit SHA and workflow-run URL in release evidence.

Local pytest supports the audit; it does not prove GitHub CI is green.

## `v1.0.0-rc.2` procedure

This sequence completed successfully for `v1.0.0-rc.2`; the durable evidence is recorded below.
Retain these steps as the verification procedure for future release candidates.

1. Verify clean `main` and green `python`/`docker` CI on the exact commit.
2. Record the current digest or absence of `latest` before publication.
3. Create tag `v1.0.0-rc.2` and publish a GitHub **prerelease** with the draft notes below.
4. Require `Publish GHCR image` jobs `Verify release source` and `Build and publish` to succeed.
5. Verify package `vaultbridge` exists, is linked to this repository, and has intended visibility.
   Deliberately make it public if anonymous pulls are intended.
6. Verify exact tag `1.0.0-rc.2`, inspect its manifest, and record digest/platform. Confirm `1.0.0`,
   `1.0`, `1`, and `latest` were not created or updated by the prerelease.
7. Pull the exact tag and digest; confirm both resolve to the recorded manifest.
8. Run the pulled image with disposable vault/data. Verify start, `/health/live`, initial and eventual
   `/health/ready`, and authenticated `/api/v1/notes/list`.
9. Inspect logs for safe lifecycle output and no secret/header/query/content/absolute-path exposure.
10. Record workflow/package URLs, visibility/linkage, tag, digest, platform, smoke evidence, and the
    unchanged/absent `latest`. Fix blockers before stable release.

## Verified `v1.0.0-rc.2` evidence

- Source commit: `f1131ceec2c003d94af7f9c0a67a802ed067902d`.
- Exact-source main CI: run `32880752547`; `python` and `docker` passed.
- GitHub prerelease: `v1.0.0-rc.2`.
- GHCR publish workflow: run `32881004757`; `Verify release source` and `Build and publish` passed.
- Package: public `ghcr.io/mrtrollex/vaultbridge`, linked to `mrtrollex/VaultBridge`.
- Published prerelease tag: `1.0.0-rc.2`; stable aliases `1.0.0`, `1.0`, `1`, and `latest` were absent.
- OCI index digest: `sha256:ce5c9c75e8757389fca06e3706379f4801e03312b3852d1338d82624af0a45b2`.
- `linux/amd64` runtime manifest:
  `sha256:dbc23ff9b921ce3e0502e2f4d3713c359c190e16ca289e21261888a6566d3d20`.
- BuildKit provenance attestation:
  `sha256:81a78834c34d26563ad0d52497e1cef6e19fb247805c7035bee9c064ca7ab0f2`.
- Anonymous pulls by tag and exact OCI digest passed; the tag resolved to the expected digest.
- TrueNAS disposable-vault/data runtime smoke passed for `linux/amd64`; OCI revision/version matched
  the source commit and `v1.0.0-rc.2`; `/health/live`, `/health/ready`, and authenticated
  `/api/v1/notes/list` passed; logs contained neither the API key nor disposable host path; and the
  disposable container/data were removed.
- This is historical prerelease evidence; the final stable evidence is recorded separately below.

## Stable `v1.0.0` procedure

This sequence completed successfully for stable `v1.0.0`; the durable evidence follows the
procedure.

1. Confirm every ROADMAP criterion and checklist blocker is closed with current evidence.
2. Verify the exact final `main` commit and successful `python`/`docker` CI checks.
3. Verify existing version metadata remains `1.0.0`, finalize `CHANGELOG.md`, and prepare final
   release notes.
4. Create immutable tag `v1.0.0` and publish the GitHub Release from that commit.
5. Require both GHCR publication jobs to succeed.
6. Verify GHCR tags `1.0.0`, `1.0`, `1`, and `latest` resolve to the stable digest.
7. Pull by digest and run the final disposable-vault smoke test.
8. Verify package linkage/visibility, manifest platform, health/readiness, authenticated v1 behavior,
   and safe logs.
9. Record release URL, commit, CI/publish runs, tags, digest, platform, visibility, and smoke evidence.
10. Record completion of every ROADMAP v1.0.0 criterion.

## Verified stable `v1.0.0` evidence

- Stable source commit: `1a430996c9db331f448339d233e940d7aa7b3b6d`.
- Exact-main CI: run `32932765995`; `python` and `docker` passed.
- Git tag and stable, non-prerelease GitHub Release: [`v1.0.0`](https://github.com/mrtrollex/VaultBridge/releases/tag/v1.0.0).
- GHCR publish workflow: run `32932955416`; `Verify release source` and `Build and publish` passed.
- Package: public `ghcr.io/mrtrollex/vaultbridge`, linked to `mrtrollex/VaultBridge`.
- Stable aliases `1.0.0`, `1.0`, `1`, and `latest` all resolve to OCI index
  `sha256:0b6734d485df83326cac0ea394b17aaa86fde0be4f7ad7dca9ca49cb531ead71`.
- `linux/amd64` runtime manifest:
  `sha256:577522d36484888de6620cd168d9129c7c9ecbb44d1be35260956ca54ecc6791`.
- BuildKit provenance attestation:
  `sha256:1b1c0596963f5c1ab56e628b9faecf39b8943d304ce46263ed47ff2e5ffe8aec`.
- OCI metadata verified revision `1a430996c9db331f448339d233e940d7aa7b3b6d`, version `v1.0.0`, source
  `https://github.com/mrtrollex/VaultBridge`, and license `MIT`.
- Published runtime platform: `linux/amd64`.
- Final TrueNAS stable verification: **PASS**. The public image was anonymously pulled by exact OCI
  digest using disposable vault/data; platform and revision/version checks passed; the container
  started; `/health/live`, `/health/ready`, and authenticated `/api/v1/notes/list` passed; the
  generated API key and disposable host path were absent from application logs; and the disposable
  test container and data were removed.
- All stable `v1.0.0` release gates are complete.

## `v1.0.0` release notes

VaultBridge 1.0 is a small self-hosted REST API for safe operations and local semantic retrieval over
an Obsidian Markdown vault. Markdown remains the source of truth.

Highlights:

- stable protected `/api/v1` note/search routes with compatibility aliases;
- local multilingual semantic search with heading-aware retrieval and hybrid ranking;
- background, batched semantic indexing with health/readiness visibility;
- Docker and TrueNAS SCALE deployment documentation;
- stopped-service semantic index inspection and rebuild commands;
- safe structured application logging and request correlation;
- GHCR distribution after release publication is verified.

This release does not claim multi-architecture images, rate limiting, API-key rotation, MCP, a
filesystem watcher, or native Windows production deployment.

## Non-blocking P1 follow-ups

VB-042 API-key rotation, VB-043 rate limiting, VB-051 CLI expansion, and VB-055 multi-architecture
remain high-value post-v1 work. They are not blockers unless a separate review finds a concrete
violation of a release criterion. The confirmed literal search/list containment defect is different:
it is P0 because it directly violates the security criterion.
