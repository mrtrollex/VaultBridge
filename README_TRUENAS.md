<p align="center">
  <a href="README.md"><img src="docs/assets/vaultbridge-logo.webp" alt="VaultBridge logo" width="180"></a>
</p>

# VaultBridge on TrueNAS SCALE

[Community 1.0.18](#guided-community-upgrade-local-prototype) selects
[VaultBridge v1.7.1](docs/RELEASE_CHECKLIST.md#v171-publication).
The [Custom App deployment guide](docs/VB161F_DEPLOYMENT.md#truenas)
uses v1.7.0 examples.
A [fresh read-only installation via YAML](docs/RELEASE_CHECKLIST.md#vb-164g-physical-truenas-qualification)
of a candidate build passed on physical TrueNAS 25.10.8. The owner verified
storage, restart, sign-in, search, REST and MCP. Installed Community App upgrade
and rollback, appliance reboot and pool import remain unverified.

**Do not accept an image-only update from v1.6.0 to v1.7.0.** In a
[Docker rehearsal of the catalog configuration](docs/RELEASE_CHECKLIST.md#v160-upgrade-and-rollback),
liveness passed while readiness and authenticated reads returned 503. Keep the existing
v1.6.0 image pinned until a supervised migration is available for your installation.

The [Community package 1.0.17](docs/RELEASE_CHECKLIST.md#truenas-publication-gate)
published on 2026-12-21 selects v1.7.0 but still mounts only `/vault` and `/data`.
It lacks `/state`, `/continuity` and `/operator`. Use the Custom App guide above
for a fresh v1.7.0 installation. [Installed lifecycle checks](docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md)
remain outstanding.

**An image-only update to v1.7.1 does not migrate an installation.**
Choose one procedure on verified copies after testing your backups.
[Machine-only recovery](#restoring-community-machine-access) uses
`V160_STORAGE_IDENTITY_JSON` for `/vault` and `/data`. The
[two-mount Dashboard](#dashboard-with-two-mounts-isolated-rehearsal-only)
uses `VAULTBRIDGE_DATA_LAYOUT=split` and a separate operator-approved receipt
for `/vault` and `/data/index`. Never combine the two modes. On failure, stop
writers and [roll back](docs/VB161F_DEPLOYMENT.md#backup-recovery-and-rollback)
with the previous image and settings while preserving current Markdown.

## Guided Community upgrade (local prototype)

**Package 1.0.18 cannot perform this action.** The
[published image pin](https://github.com/truenas/apps/blob/5f7592f4a818a656c733eab71ba1b97881e8f84b/trains/community/vaultbridge/1.0.18/ix_values.yaml)
selects v1.7.1. The [form](https://github.com/truenas/apps/blob/5f7592f4a818a656c733eab71ba1b97881e8f84b/trains/community/vaultbridge/1.0.18/questions.yaml)
accepts ordinary environment values for the HTTPS origin and proxy peer. Its private fields
hold the two machine keys. The [template](https://github.com/truenas/apps/blob/5f7592f4a818a656c733eab71ba1b97881e8f84b/trains/community/vaultbridge/1.0.18/templates/docker-compose.yaml)
ignores Additional Storage and fixes the two paths. It provides no private one-time
action. Never put a setup proof in Additional Environment Variables, a URL or logs.

If an image-only upgrade left liveness green but readiness at 503 and both Dashboard
URLs at 404, stop and preserve the installation. Verify the prior configuration and
backups before rollback. That symptom alone says nothing about account ownership or
whether a store once existed. The [machine-only procedure](#restoring-community-machine-access)
is separate.

### One-time System Shell rehearsal

Use disposable copies only. The [host script](scripts/upgrade_truenas_community.py)
targets TrueNAS 25.10.8. No compatible release or catalog update has been qualified.
Keep the same installed Community app, name, user, storage and ports. Never run this
on a fresh install, at startup, as a scheduled job or for later ordinary updates.

Stop external writers and suspend other Apps operations. Verify a restorable backup of the old
settings, both keys, current Markdown, model cache and the complete SQLite set.
Confirm that v1.6.0 was the last effective configuration, with one explicit `default`
workspace and no previous account store. If history is uncertain or state was lost,
use [recovery](docs/VB161C_ACCOUNT.md#back-up-restore-and-recover).
Prepare the [dedicated HTTPS proxy](docs/VB161F_DEPLOYMENT.md#3-set-private-configuration-and-check-https)
first. Restrict backend access to the proxy. The import supports up to 32 MCP Hosts
and 32 MCP Origins. It rejects longer lists in full.

1. Start with **Community 1.0.18 / v1.7.1 already installed and uninitialized**.
   The earlier 1.0.16 / v1.6.0 package must still be in the app's rollback history.
   Once available, use Apps to upgrade directly to an approved Community package
   newer than 1.0.18 with the same two-mount template and a digest-pinned VaultBridge
   image newer than 1.7.1. It must include [PR #208](https://github.com/mrtrollex/VaultBridge/pull/208),
   including the matching `app.community_upgrade` helpers, split layout and HTTPS wizard.
   Wait for **Running**. Do not edit the app between upgrade and first invocation.
   The script checks the previous package in the upgrade context and both rollback versions.
   These checks cannot establish whether an account ever existed. Verify that separately.
2. Obtain the matching verified script and approved image digest independently.
   Place the script in a root-only location outside the app. In a private, unrecorded
   root **System → Shell** session with the built-in TrueNAS API client and local Docker,
   replace the example name with the exact installed name and run once.

   ```sh
   python3 -I /root/upgrade_truenas_community.py my-vaultbridge
   ```

   Enter the release digest (`sha256:…`), canonical HTTPS origin and the exact proxy IP
   as seen by the container. Compare the preview, including sources, access modes and
   persistent identities, with independent records. Confirm the named operation only
   if all checks pass and you approve creating a private `/data/index` and account
   storage. The script stops the app, prepares and publishes the copies, saves and
   verifies the settings, then starts the same app. Keep the terminal and proof private.
3. Follow the supplied HTTPS link to `/ui/account/?open=upgrade`. Within ten minutes of issuance,
   enter the proof, choose an administrator name and password, then sign in.
4. Review the resolved paths, access policy, REST permissions and MCP tools. Confirm
   the paths, choose **Save imported configuration**, then **Activate at next restart**.
   If the wizard confirms that you can list and read notes, select **Open Dashboard**
   and compare an existing note with the original. If the policy restricts either
   operation, verify the paths and permissions in the summary.
   The original permissions remain in effect if you leave or reload the wizard.
5. At the next controlled restart, reopen the link and verify the active revision
   and workspace access. If the wizard cannot verify access, keep writers stopped
   and check startup and index compatibility on the host. Sign-in and storage checks
   can still work during recovery. Check semantic readiness and results when indexing
   is enabled. With indexing disabled, readiness can return 503 while notes remain
   readable. Verify both keys and denials before reconnecting writers. Reading the
   note does not require waiting for this restart.

### Host action and recovery

The script waits for TrueNAS `app.stop`, `app.update` and `app.start` jobs.
It compares `app.config` with the deployed container before shutdown. The
[25.10.8 update](https://github.com/truenas/middleware/blob/TS-25.10.8/src/middlewared/middlewared/plugins/apps/crud.py#L224-L268)
merges top-level sections. The script sends the entire `vaultbridge` section with
both key fields and watcher settings intact, replacing additional variables by name.
The template still sets `SEMANTIC_DATA_PATH=/data`. Only the workspace index moves
to `/data/index`. Redaction or drift stops the handoff. Never edit managed files.

The [existing migration](app/community_upgrade.py) runs offline as the configured
UID and GID on the original mounts. A private checkpoint in
`/root/.vaultbridge-<app-name>.json` records the approval and, before publication,
the pending ticket outside both mounts. Protect it through claim. It holds neither
machine keys nor the proof. Leave the app and storage unchanged if interrupted.
Check the Apps job history and ensure no job or runner is still active. Reinvoke the
same command with the original checkpoint to resume. A failed update may have saved
its values before rendering, so a retry requires a successful update before startup.

Preparation validates a stopped SQLite backup and independent cache copy in private
staging before publishing the split directories. Every transferred database must pass
offline schema, vault binding and signature checks against the existing local model.
Each chunk must match that model's vector dimension and contain exactly that many
finite float32 values in a binary field. Each vector must have at least one nonzero
component. With indexing enabled, the application user must
be able to create a temporary file in the staged `models` directory. Validation
never downloads a model or repairs the cache. With indexing disabled, the database
is optional, the cache needs no write access and indexing stays disabled.
Preparation changes only the explicit workspace's
index path within the old workspace definition. Keep the original database and models
for rollback. If any WAL, SHM or journal remains, preserve the entire set and recover
and cleanly close a verified offline copy before retrying. Stop on incompatibility,
changed bindings, unavailable storage or conflicting destinations.

If preparation stops before the host records a ticket, preserve the unfinished
`.upgrade-…` directory and the originals. Stop and verify the backups on the host
before recovery. Another preparation will refuse to start a second copy.
After interrupted publication or proof issuance, resume with the recorded ticket and the same inputs.
Until publication finishes, the ticket identifies the transferred database even
after its directory moves. Preserve both copies if the evidence differs.
The host can use this operation to replace an expired or lost proof for an unclaimed
store. Keep the ticket private until administrator creation is confirmed. If setup is
interrupted, reopen the wizard. When it offers sign-in, use the administrator you
created. If the account is unavailable, stop the service and resume the original
action with its ticket. Only a verified, unclaimed store can receive a replacement
proof. A claimed account cannot be reset this way. Never recreate missing state or continuity.
For rollback, isolate writers, preserve all copies and restore the old v1.6.0 image,
settings and original index binding with **current** Markdown. Avoid reverting a
vault snapshot over newer notes. Verify both keys and denials before reconnecting clients.
Keep independent backup evidence because one data snapshot can roll back state
and continuity together.

### Host script rehearsal on 2026-12-26

Ubuntu WSL, Docker 29.1.3 and ext4 ran the actual script in a private pseudoterminal
against synthetic data. The [published fixture](tests/test_community_package.py) and
2.3.22 renderer supplied the service settings. The TrueNAS API, job outcomes and
candidate catalog selection were simulated. The Docker image built from PR #208,
UID/GID 568:568, bind mounts, cached model, SQLite copies and HTTPS proxy were real.

After v1.6.0 and an uninitialized v1.7.1 start, the script resumed after interruption
both before publication and after the simulated settings merge. A lost proof was
replaced before claim. Chromium completed setup, import and activation scheduling
and read the original Markdown byte for byte. Fresh history and a second invocation
after claim were refused. Both machine keys retained REST and MCP reads and denials
through restart, recreation and a rerender with a different CPU limit. Revision 1
remained active. The original SQLite bytes were unchanged before the successful
v1.6.0 rollback rehearsal. The [host tests](tests/test_truenas_community_script.py)
also exercise configuration drift, redaction and job failures.

Release, catalog delivery and physical qualification remain open. Verify the real
System Shell, job and log privacy, installed upgrade, Edit App persistence, permissions,
ZFS/ixVolumes, reboot, pool import and rollback on a disposable NAS installation.

### Local evidence on 2026-12-25

The [pinned rendering test](tests/test_community_package.py) uses the upstream template
and 2.3.22 library. Separately, Ubuntu WSL with native Docker 29.1.3, ext4 and UID/GID
568:568 ran the published images by digest on disposable data. A v1.6.0 explicit
`default` with writes denied, both keys, MCP HTTP and cached BAAI/bge-small-en-v1.5
produced the original index. With unchanged settings, v1.7.0 and v1.7.1 both returned
200 for live, 503 for ready and authenticated reads, and 404 for both UI paths.

With the working application source mounted read-only over v1.7.1, preparation,
administrator claim, login, import, restart and revision 1 passed. Both keys read
the same note over REST and MCP. The original SQLite set stayed byte-identical
through candidate shutdown. Restarting v1.6.0 with the old settings passed readiness
and both REST reads. The [Chromium test](tests/e2e/test_community_upgrade_wizard.py)
uses a separate TLS fixture and deterministic embeddings to compare Dashboard Markdown
byte for byte. Installed Community upgrade, rollback, persistence across Edit App,
ZFS and ixVolume behavior remain unverified.

## Restoring Community machine access

**v1.7.0 ignores `V160_STORAGE_IDENTITY_JSON`.** On v1.7.1 this procedure
restores REST and previously enabled MCP HTTP for one implicit or explicit
`default` space. Installed Community recovery and rollback remain unverified.
The Dashboard still needs [separate account setup](docs/VB161F_DEPLOYMENT.md#before-changing-an-installation).

1. Stop writers. Retain the v1.6.0 image reference, original settings, keys and
   a restorable backup of Markdown and the stopped index including any SQLite
   sidecars. Keep the original policies and transport settings. The receipt
   cannot establish what rights an earlier configuration granted.
2. Compare the app's storage configuration and actual container mounts with
   your pre-upgrade dataset or volume records. Independently confirm both
   sources, destinations (`/vault`, `/data`) and read/write modes. Stop on any
   discrepancy. Do not combine this procedure with account settings, a storage
   identity file or a deployment secret.
3. In the verified v1.7.1 container, obtain one line with
   `python -m app.core.storage_identity --mounted /vault --mounted /data --compact`.
   Both identities must be persistent (`linux-filesystem` or `linux-zfs`).
4. In **Edit App → Additional Environment Variables**, set
   `V160_STORAGE_IDENTITY_JSON` to that entire line once. Save and retain it
   across restarts and updates. Keep the value private. Check readiness and
   authenticated reads with the existing clients. If verification fails,
   stop and recheck the original sources and index before any new approval.

### Dashboard after machine recovery

Community package 1.0.17 with released v1.7.0 cannot provide the full Dashboard. Its
[form](https://github.com/truenas/apps/blob/119011ce98bbe91e625c186e1590aa95cb43c888/trains/community/vaultbridge/1.0.17/questions.yaml#L411-L453)
offers **Additional Storage**, but the
[published template](https://github.com/truenas/apps/blob/119011ce98bbe91e625c186e1590aa95cb43c888/trains/community/vaultbridge/1.0.17/templates/docker-compose.yaml#L17-L25)
attaches only the vault and index. An HTTPS proxy cannot supply the missing
storage. The Community template in this repository differs from the published one.

To rehearse the [managed upgrade](docs/VB161F_DEPLOYMENT.md#before-changing-an-installation),
stop writers and use a separate YAML Custom App with verified copies. Keep the
original installation stopped and recoverable. [TrueNAS 25.10 conversion](https://cdn.truenas.com/docs/scale/25.10/scaleuireference/apps/#convert-to-custom-app)
is permanent. The separate app requires operator-managed updates.

Remove `V160_STORAGE_IDENTITY_JSON` entirely at cutover. Even an empty value
selects machine recovery on v1.7.1. Set `APP_STATE_PATH=/state`
and `APP_STATE_GUARD_PATH=/continuity` on separate private writable mounts.
Keep continuity outside state rollback snapshots. Set
`STORAGE_IDENTITY_FILE=/operator/storage.json` on a read-only mount after
verifying and approving the copied vault and index. Configure
`ACCOUNT_HTTPS_ORIGIN` and the trusted proxy peer at the same time.

Preserve both keys, mount modes and prior permissions. Only for a v1.6.0
profile that never had an account store, run
`python -m app.account_admin initialize upgrade --previous v1.6.0`.
Never initialize over missing or damaged administrator state.

## Dashboard with two mounts (isolated rehearsal only)

**v1.7.0 ignores `VAULTBRIDGE_DATA_LAYOUT`.** Use v1.7.1 with one
`default` workspace for this rehearsal. The five-mount Custom App above
continues to work with the selector unset.

The [VB-164Q owner test](docs/RELEASE_CHECKLIST.md#truenas-publication-gate)
on physical TrueNAS 25.10.8 used a fresh YAML Custom App built from
`f855b66851d62f29a7a45639a78556d191d6be72`. Its application restart and REST/MCP
checks passed before the Settings fix. This test did not cover the v1.7.1 image
or an upgrade and rollback using the generated Community package. The v1.7.0
publication exception applies only to that release.

1. Stop all writers. Keep the original installation recoverable with its image,
   settings, both keys, Markdown, index, SQLite sidecars and model cache.
   Independently verify the backup, actual mount sources, modes and ownership
   against your records before preparing disposable copies. Verify persistent
   identities, SQLite locking and access as the service user (normally 568:568).
2. Prepare private writable `/data/index`, `/data/state` and `/data/continuity`
   and an operator-controlled `/data/operator`. Start with empty destinations.
   For an upgrade, prepare a consistent offline SQLite backup of
   `/data/semantic-index.sqlite3` as `/data/index/semantic-index.sqlite3`.
   Include all required sidecars in recovery. Never discard them, copy a live
   main file alone or overwrite a destination. Stop on damage, incomplete
   recovery or incompatible model, chunking or binding. Copy the complete
   compatible `/data/models` tree to a new `/data/index/models`. Verify internal
   links stay inside the copy. Never link back to the original. Keeping
   `HF_HOME=/data/huggingface` alone does not move the FastEmbed cache.
3. Keep the catalog's `VAULT_PATH=/vault` and `SEMANTIC_DATA_PATH=/data`
   unchanged. A duplicate override is rejected. Remove `V160_STORAGE_IDENTITY_JSON`
   entirely, even if empty. Keep an implicit default implicit. For an explicit
   `KNOWLEDGE_SPACES_JSON` default, change only `semantic_data_path` to
   `/data/index`. Preserve keys, policies and transport restrictions. Configure
   [HTTPS and proxy trust](docs/VB161F_DEPLOYMENT.md#3-set-private-configuration-and-check-https)
   with the exact `ACCOUNT_HTTPS_ORIGIN` and actual proxy peer in
   `FORWARDED_ALLOW_IPS`. Add these settings once.

   ```env
   VAULTBRIDGE_DATA_LAYOUT=split
   APP_STATE_PATH=/data/state
   APP_STATE_GUARD_PATH=/data/continuity
   STORAGE_IDENTITY_FILE=/data/operator/storage.json
   ```

4. In the verified container run
   `python -m app.core.storage_identity --mounted /vault --local /data/index`.
   Inspect both paths, types and persistent identities (`linux-filesystem` or
   `linux-zfs`). Only after explicit approval install that exact receipt at
   `/data/operator/storage.json`. Never regenerate it at startup. Verify it
   against the running container after each restart and stop on any mismatch.
5. In a private terminal run `python -m app.account_admin initialize fresh`
   only for a new installation. For a verified v1.6.0 profile that never had
   an account store, including after an uninitialized v1.7.0 start, use
   `python -m app.account_admin initialize upgrade --previous v1.6.0`.
   Start privately and keep clients disconnected until activation. Check
   readiness, claim the proof at `/ui/account/` over HTTPS and sign in.
   In Settings verify both paths, availability and prior
   grants. Save the import, choose **Activate at next restart**, then restart.
   Confirm the active revision, note reads, semantic results and client access.

A shared snapshot can roll back state and continuity together without detection.
A writable parent can allow replacement even of a read-only receipt. Keep
independent recovery evidence. On failure stop the candidate and preserve the
copies. Use [account recovery](docs/VB161F_DEPLOYMENT.md#backup-recovery-and-rollback)
for missing or damaged state. Never reinitialize it or approve substitute storage.
ZFS, ixVolume, Edit App persistence, receipt protection and installed Community
migration and rollback still require separate qualification.

## Earlier releases

The remaining instructions and package snapshots describe releases through v1.6.0.
Do not use their mount, browser authentication or startup procedures for v1.7.0 or v1.7.1.

> **Upstream source snapshot (2026-11-19):** package `1.0.12` selects app `1.4.0`
> at commit `8fd9c079ad13e823d4bd274655deabdbb6d7d97c`. Dedicated MCP form fields remain absent.
> Catalog application image versions update automatically; no version-only PR is needed.
> Source metadata does not prove an installed upgrade or lifecycle outcome. See the
> [release ledger](docs/RELEASE_CHECKLIST.md#v150-release-evidence).

## Application release and source boundary

**v1.5.0** was released and includes opt-in named Knowledge Spaces with REST/MCP/CLI.
The ordinary Community App installation remains a legacy single-vault setup with the bundled
Dashboard. Its form does not imply named settings or independent root/data mount support.
See [Knowledge Spaces](docs/KNOWLEDGE_SPACES.md), [release notes](docs/V150_RELEASE_NOTES.md)
and the [v1.5.0 README](https://github.com/mrtrollex/VaultBridge/blob/v1.5.0/README.md).

Application publication, automatic catalog image updates, dedicated MCP fields/legacy migration
and operator lifecycle validation are distinct. VB-082 Edit App persistence, host reboot,
generated-catalog upgrade, rollback/recovery and ixVolume retain/remove remain **NOT YET VERIFIED**.
Isolated Custom App canary reports do not close catalog gates. Preserve historical v1.4.0 images
and backups; old code cannot interpret named/v2 artifacts. No production access is authorized by
this runbook or the documentation cleanup.

## Preferred installation: TrueNAS Community App

1. Open **Apps > Discover Apps**.
2. Search for **VaultBridge** and select the Community App.
3. Select **Install**, configure the API key and storage, and confirm the vault host path points to
   the intended Obsidian vault.
4. After the app becomes healthy, open **Web UI** to reach the bundled `/ui/` dashboard.

The checked-in VB-106 package source defines an **MCP Configuration** group with **Enable MCP
HTTP**, **Enable MCP Writes**, **MCP Allowed Hosts**, and **MCP Allowed Origins**. Those fields use
the same Web Port and remove the normal need for Additional Environment Variables. The dated
upstream snapshot above still lacks these form fields; they require a separate reviewed
`truenas/apps` source update rather than only an automated image-version bump.

[P2 delivery preparation](ix-dev/preparations/vaultbridge-mcp/README.md) provides a pinned
current-upstream candidate and tested legacy MCP carry-forward/conflict handling. It does not
change catalog availability. Bounded O1 TrueNAS runtime/image qualification is complete; the supported
pre-merge candidate catalog migration path was unavailable. Actual TrueNAS Community package delivery
belongs to P5; subsequent real catalog migration, Edit App persistence, rollback/recovery and ixVolume
lifecycle verification belong to O3 and remain **NOT YET VERIFIED**. Custom App image-swap evidence
does not prove package migration.

The catalog form masks secret API-key inputs. Masking prevents casual display in the form; a
privileged TrueNAS or Docker administrator can still inspect deployed container configuration.
The default semantic/derived-data storage is a TrueNAS-managed ixVolume, while an existing host path
can be selected when its lifecycle is managed separately. The accepted catalog source is published
at [apps.truenas.com/catalog/vaultbridge_community/](https://apps.truenas.com/catalog/vaultbridge_community/).

A real post-merge installation confirmed Discover Apps availability, successful installation, a
usable masked-secret configuration form, the `/ui/` Web Dashboard, an existing vault mounted by Host
Path, ixVolume-backed derived data, healthy vault visibility, and API-key rotation compatibility.
The ixVolume uninstall retain/remove choices, upgrade from a valid prior Community App revision, and
rollback remain separate lifecycle gates; see
[`docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md`](docs/VB_082_TRUENAS_LIFECYCLE_RUNBOOK.md).

The repository includes sanitized, real canary captures of the public
[Overview](docs/assets/vaultbridge-dashboard-overview.png) and
[About](docs/assets/vaultbridge-dashboard-about.png) views for a future catalog metadata update.
They contain no API key, note content, private path, or browser address. The currently accepted
catalog metadata remains upstream-owned and will not display them until a separate `truenas/apps`
change uploads the assets to the TrueNAS media CDN and references those supplied URLs.

## Source-built Custom App deployment

The remainder of this guide documents the known-working source-built Custom App path. It remains a
valid manual alternative and preserves its existing compatibility identifiers and operational
procedures.

The installation intentionally retains older identifiers. `ObsidianChatGPT*`, `obsidian-api`, and
`obsidian-chatgpt` are compatibility names from the working installation, not the public product
name. Do not rename them merely to match VaultBridge.

## Deployment contract

```text
/mnt/Apps/AppsData/ObsidianChatGPT      -> Docker build context
/mnt/Apps/AppsData/ObsidianVault       -> /vault (authoritative Markdown)
/mnt/Apps/AppsData/ObsidianChatGPTData -> /data  (derived semantic state/cache)
TrueNAS host port 8765                 -> container port 8000
container process                      -> UID:GID 568:568
Compose service                        -> obsidian-api
container                              -> obsidian-chatgpt
```

`/vault` is the source of truth. `/data` holds `semantic-index.sqlite3`, FastEmbed's model files, and
the Hugging Face cache under `/data/huggingface`; it is disposable and rebuildable from Markdown. The
container fixes `HF_HOME` to that writable derived-data path for UID/GID `568:568`. Do not sync
`/data` through Obsidian.

The primary lifecycle owner in this guide is a TrueNAS **Custom App installed via YAML**. The small
[`truenas-install.yml`](truenas-install.yml) file points the TrueNAS-managed app at
[`compose.truenas.yml`](compose.truenas.yml):

```yaml
include:
  - /mnt/Apps/AppsData/ObsidianChatGPT/compose.truenas.yml
```

Current TrueNAS documentation calls this path **Apps > Discover > Install via YAML** and calls the
YAML field **Custom Config**. See the
[TrueNAS Custom App screen reference](https://www.truenas.com/docs/scale/apps/installcustomappscreens/).
UI wording can vary by TrueNAS release; this guide does not invent version-specific click sequences.

Prerequisites:

- a Docker-based TrueNAS SCALE release with an Apps pool configured;
- shell or SSH access for the reproducible commands below;
- enough space for the source, Docker image, semantic index, and local model cache;
- internet access for the initial image build and first model download.

## Fresh installation

### 1. Prepare storage and source

Create datasets where that is your normal TrueNAS storage policy, or create the directories from a
TrueNAS shell:

```bash
mkdir -p /mnt/Apps/AppsData/ObsidianChatGPT
mkdir -p /mnt/Apps/AppsData/ObsidianVault
mkdir -p /mnt/Apps/AppsData/ObsidianChatGPTData
```

The vault directory can already contain an Obsidian vault. Do not copy VaultBridge files into it.

Install the source at the compatibility path. If Git is intentionally available on the NAS:

```bash
git clone --branch v1.6.0 https://github.com/mrtrollex/VaultBridge.git \
  /mnt/Apps/AppsData/ObsidianChatGPT
cd /mnt/Apps/AppsData/ObsidianChatGPT
```

If the production NAS does not use Git, use the supported bundle workflow described in
[Bundle and no-Git updates](#bundle-and-no-git-updates). Git is not required on TrueNAS.

### 2. Create `.env` and the API key

The TrueNAS Compose file loads `/mnt/Apps/AppsData/ObsidianChatGPT/.env` through `env_file`. The file
contains the secret `API_KEY` and may temporarily contain `API_KEY_PREVIOUS`; it must not be
committed, included in an update archive, pasted into support logs, or exposed through an
environment dump.

```bash
cd /mnt/Apps/AppsData/ObsidianChatGPT
cp .env.truenas.example .env
docker run --rm python:3.12-slim python -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Copy the generated value into `API_KEY` in `.env` using a local editor. Do not put a real key in
Compose or documentation. Restrict access to `.env` according to the ACL model used on the source
dataset.

`API_KEY`, optional `API_KEY_PREVIOUS`, and the process-local rate-limit settings come from `.env`
in this deployment. The example defaults are:

```text
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=120
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_CLIENTS=1024
MCP_HTTP_ENABLED=false
MCP_WRITE_ENABLED=false
MCP_HTTP_ALLOWED_HOSTS=127.0.0.1:*,localhost:*,[::1]:*
MCP_HTTP_ALLOWED_ORIGINS=http://127.0.0.1:*,http://localhost:*,http://[::1]:*
SEMANTIC_WATCH_ENABLED=false
SEMANTIC_WATCH_DEBOUNCE_SECONDS=1.0
```

`compose.truenas.yml` directly fixes the application settings that must match the mounts and current
semantic index:

```text
VAULT_PATH=/vault
MAX_NOTE_BYTES=1000000
SEMANTIC_DATA_PATH=/data
SEMANTIC_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
SEMANTIC_CHUNK_CHARS=600
SEMANTIC_CHUNK_OVERLAP=100
SEMANTIC_INDEX_BATCH_SIZE=25
```

Avoid casual use of `docker compose config`: resolved output can contain both API keys from `.env`.
Never paste resolved Compose output or the complete container environment into a support request.

For remote MCP read/write access, explicitly set both MCP toggles to `true`, add the real Host and
any present client Origin to their allowlists, and use HTTPS through a trusted reverse proxy or a
private VPN. Do not use wildcard allowlists. Enabling MCP writes does not change the vault mount's
read-only setting or filesystem permissions.

#### Rotate the API key safely

The current `API_KEY` remains mandatory. A non-empty `API_KEY_PREVIOUS` temporarily allows the old
credential on the same protected legacy and `/api/v1` routes; both use
`Authorization: Bearer <key>`. The previous key cannot replace a missing current key.

1. Generate a new long random key.
2. Edit the protected, untracked `.env` with placeholders representing the new and old values:

   ```env
   API_KEY=<new-current-key>
   API_KEY_PREVIOUS=<old-key-during-rotation>
   ```

3. Redeploy/restart the TrueNAS Custom App so both keys are loaded.
4. Migrate every client to the new key and verify a protected request.
5. Remove `API_KEY_PREVIOUS` or leave it empty, then redeploy/restart again.

There is no automatic expiry or hot reload. The old key remains accepted until the final
redeploy/restart, so keep the overlap as short as practical.

#### Tune process-local rate limiting

Protected legacy and `/api/v1` note/search traffic uses a fixed-window bucket keyed by the direct
ASGI peer address. Health probes and `/privacy` are exempt. Exceeding the allowance returns HTTP
`429`, `{"detail":"Rate limit exceeded"}`, and `Retry-After` for the remaining window.

The limiter is held only in one VaultBridge process; restart clears it and multiple workers do not
share it. Forwarded client-address headers are deliberately ignored. With the documented reverse
proxy pattern, the proxy may be the peer, so multiple external clients can consume the same bucket.
Tune `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`, and `RATE_LIMIT_MAX_CLIENTS` for that shared
traffic, or set `RATE_LIMIT_ENABLED=false` only when equivalent upstream protection is intentional.

#### Watch external vault edits

`SEMANTIC_WATCH_ENABLED=false` preserves the existing disabled behavior. Set it to `true` in `.env`
and redeploy/restart the Custom App to observe recursive Markdown creates, changes, deletes, and
renames made by Obsidian or Syncthing. `SEMANTIC_WATCH_DEBOUNCE_SECONDS=1.0` coalesces their common
event bursts before using the existing targeted semantic queue. The watcher ignores non-Markdown,
Obsidian-internal, temporary, semantic-data, escaping, and unsafe symlink paths.

This is one-process, local incremental freshness. Startup full synchronization still reconciles
changes made during downtime, and watching is not a substitute for backing up the authoritative
Markdown dataset. Leave it disabled if the dataset/mount does not deliver reliable native filesystem
notifications to the container.

### 3. Grant deliberate dataset access

Compose runs the container as numeric UID/GID `568:568`. Every parent directory and ACL on the two
mount paths must let that identity traverse the path, and:

- `/mnt/Apps/AppsData/ObsidianVault` needs read access for indexing and read/write access for enabled
  create/append operations;
- `/mnt/Apps/AppsData/ObsidianChatGPTData` needs read/write access for SQLite and the model cache.

TrueNAS installations can use POSIX ownership, NFSv4 ACLs, or both. The repository does not encode a
universal ACL entry, so use the dataset's existing ACL model and verify the effective access for
numeric `568:568`. Do not use `chmod 777`, and do not recursively strip or replace an existing vault
ACL merely to make the container start.

Typical permission symptoms are:

- `/health/ready` remains `503` and `/health` reports the vault unavailable;
- create/append requests fail even though reads work;
- initial indexing fails or the semantic SQLite index cannot persist under `/data`.

### 4. Audit the deployment file

The checked-in `compose.truenas.yml` must retain this contract unless the local datasets genuinely
differ:

| Compose field | Required value |
|---|---|
| service | `obsidian-api` |
| build context | `.` relative to the included Compose file |
| container | `obsidian-chatgpt` |
| restart policy | `unless-stopped` |
| runtime user | `568:568` |
| environment file | `.env` |
| vault mount | `/mnt/Apps/AppsData/ObsidianVault:/vault` |
| semantic mount | `/mnt/Apps/AppsData/ObsidianChatGPTData:/data` |
| port | `8765:8000` |

If local host paths are different, change only the host side of the two volume mappings and the
absolute path in `truenas-install.yml`. Keep `/vault`, `/data`, the service name, and the container
name stable.

The Dockerfile builds from `python:3.12-slim`, installs `libgomp1` for ONNX Runtime, uses `/app` as
its work directory, exposes port `8000`, and starts
`uvicorn app.main:app --host 0.0.0.0 --port 8000`.

### 5. Install the TrueNAS-managed Custom App

In the Docker-based TrueNAS Apps UI:

1. Open **Apps > Discover > Install via YAML**.
2. Choose a valid local app name. This UI name is separate from the required Compose service and
   container identifiers.
3. Put the contents of `truenas-install.yml` in **Custom Config**.
4. Save to deploy the app.

TrueNAS reads the external Compose file, builds the source at
`/mnt/Apps/AppsData/ObsidianChatGPT`, and owns the resulting application lifecycle. Do not also run
`docker compose up` for the same deployment; that can create a duplicate stack/container outside
TrueNAS management.

## First startup and verification

Startup is asynchronous:

```text
container starts
  -> FastAPI/Uvicorn begins serving
  -> background full synchronization starts
  -> FastEmbed may download the local model into /data
  -> semantic search becomes ready later
```

Container startup does not wait for the model download or full vault indexing. An empty model cache
needs internet access on first use. Follow logs and poll readiness rather than waiting for the
container start action itself to finish indexing.

From the TrueNAS host:

```bash
curl -fsS http://127.0.0.1:8765/health/live
curl -i http://127.0.0.1:8765/health/ready
curl -fsS http://127.0.0.1:8765/health
```

- `/health/live` returns `200` with `{"ok":true}` when the API process is alive. It does not inspect
  the vault, model, database, or indexer.
- `/health/ready` returns `200` with `{"ready":true}` only when the vault is usable and semantic
  search is available. Initial indexing, missing storage, or expected permission/SQLite failures
  return `503` with `{"ready":false}`.
- `/health` returns richer vault, lifecycle, search-availability, background-work, count, and
  last-successful-sync diagnostics.

Health routes are public and unversioned. Do not use `/api/v1/health`.

After readiness succeeds, make a non-destructive authenticated request from the TrueNAS host:

```bash
(
  set -a
  . /mnt/Apps/AppsData/ObsidianChatGPT/.env
  set +a
  curl -fsS 'http://127.0.0.1:8765/api/v1/notes/list?limit=5' \
    -H "Authorization: Bearer $API_KEY"
)
```

For a LAN client, replace `127.0.0.1` with `TRUENAS_IP`. The subshell loads the key without placing
its value in shell history and discards the variable afterward. New integrations should prefer
`/api/v1`. Unversioned note/search routes remain compatibility aliases for existing clients.

## Logs and first-response troubleshooting

Two operator paths are supported:

- in TrueNAS, select the installed app and use the Workloads **View Logs** action where available;
- from a TrueNAS shell, follow the actual container name:

```bash
docker logs --tail 100 obsidian-chatgpt
docker logs --follow obsidian-chatgpt
```

VaultBridge-owned events are UTF-8 JSON objects, one per line. Uvicorn server/access records are
separate and can remain plain text, so a combined container stream can contain both formats. Every
HTTP response carries a server-generated `X-Request-ID`; the same ID appears on VaultBridge events
emitted while that request is handled. Background index work does not inherit a request ID.

VaultBridge JSON events intentionally exclude API keys, Authorization headers, note content,
embedding/query text, exception messages, and absolute host paths. Do not dump environment variables
while troubleshooting.

When readiness is `503`:

1. Inspect `/health` and logs; first startup may simply still be downloading/indexing.
2. If the vault is unavailable, correct its mount, path traversal, or `568:568` access.
3. If note writes fail, verify write access to `/vault`.
4. If semantic persistence/model setup fails, verify write access and free space on `/data`, plus
   internet access for an empty model cache.
5. Use offline `index check` only after the app is stopped if diagnostics indicate an index problem.

Do not assume every `503` needs a rebuild, and do not delete SQLite files manually.

## Backup before an update

Back up according to what each location means:

| Data | Role | Backup priority |
|---|---|---|
| `/mnt/Apps/AppsData/ObsidianVault` | authoritative Markdown | required by the normal vault backup policy |
| source `.env` and deployment YAML | secret and operational configuration | preserve securely before update |
| source directory | application rollback convenience | optional but recommended before a risky source update |
| `/mnt/Apps/AppsData/ObsidianChatGPTData` | derived SQLite index/model cache | not required for Markdown safety; rebuildable |

The external `/vault` and `/data` datasets must never be overwritten by source extraction. A source
backup can make runtime rollback faster, but it is not a substitute for backing up Markdown.

## Updating the TrueNAS-managed app

For the v1.6.0 candidate, see the [upgrade and rollback guide](docs/V160_RELEASE_NOTES.md).
It covers existing single-vault deployments, optional named Knowledge Spaces and Quick Capture,
and the separate image publication and TrueNAS catalog gates.

This sequence updates source/image without starting a second Compose stack. Run the image lookup
while the app is still running:

```bash
cd /mnt/Apps/AppsData/ObsidianChatGPT
app_image=$(docker inspect obsidian-chatgpt --format '{{.Config.Image}}')
test -n "$app_image"
printf 'Current managed image: %s\n' "$app_image"
```

Then:

1. Back up the items described above.
2. Stop the app from the TrueNAS Apps UI. Confirm that
   `docker ps --filter name=obsidian-chatgpt --format '{{.Names}}'` prints nothing.
3. Use the release tag and full commit SHA from the verified release record. The example uses
   `v1.6.0` after publication. Replace the SHA placeholder before running the commands.

   ```bash
   release_tag=v1.6.0
   release_commit='<verified full release commit SHA>'
   (
     set -e
     cd /mnt/Apps/AppsData/ObsidianChatGPT
     git fetch origin tag "$release_tag"
     test "$(git rev-parse --verify "refs/tags/${release_tag}^{commit}")" = "$release_commit"
     test -z "$(git status --porcelain --untracked-files=all)"
     git checkout --detach "$release_commit"
     test "$(git rev-parse --verify HEAD)" = "$release_commit"
   )
   ```

   Continue to the build only if all checks pass. Preserve the existing `.env`. For a NAS without
   a Git repository, use the [bundle procedure](#bundle-and-no-git-updates) with a bundle verified
   to have been exported from the same release commit.
4. Rebuild the exact image tag already referenced by the TrueNAS-managed app:

   ```bash
   cd /mnt/Apps/AppsData/ObsidianChatGPT && docker build --tag "$app_image" .
   ```

5. If `compose.truenas.yml` or `truenas-install.yml` changed, edit the installed app YAML and save so
   TrueNAS rereads the include. For an application-source-only update, keep the existing YAML.
6. Start the app from the TrueNAS Apps UI.
7. Verify `/health/live`, then poll `/health/ready` and inspect `/health` and logs.

The image lookup variable exists only in that shell session. Record the non-secret image tag before
stopping if the session will be closed. Do not use `docker compose up` to restart a TrueNAS-managed
app.

Ordinary compatible updates reuse `/data`. If model, chunking, or other semantic signature settings
become incompatible, startup automatically invalidates and rebuilds the derived semantic data from
Markdown. This is different from an operator-requested `index rebuild`; do not rebuild manually after
every application upgrade.

## Bundle and no-Git updates

On a trusted Windows source workstation, use the full commit SHA from the verified release record
to export the source bundle. Calculate the ZIP's SHA-256 on that workstation.

```powershell
$releaseCommit = '<verified full release commit SHA>'
$bundle = "VaultBridge-$releaseCommit.zip"
$resolved = git rev-parse --verify "${releaseCommit}^{commit}"
if ($LASTEXITCODE -ne 0 -or $resolved -ne $releaseCommit) { throw 'Release commit verification failed' }
git archive --format=zip "--output=$bundle" $releaseCommit
if ($LASTEXITCODE -ne 0) { throw 'Release bundle export failed' }
(Get-FileHash -LiteralPath $bundle -Algorithm SHA256 -ErrorAction Stop).Hash
```

Transfer the ZIP to a temporary location on TrueNAS. Retain the expected checksum independently,
for example in the trusted release record on the source workstation. Use that value on TrueNAS.

With the TrueNAS-managed app stopped, verify the SHA-256 before extraction or build. If the check
fails, abort the upgrade and leave the installed source in place.

```bash
bundle='/path/to/VaultBridge-<full-release-commit>.zip'
expected_sha256='<independently retained SHA-256>'
(
  set -e
  printf '%s  %s\n' "$expected_sha256" "$bundle" | sha256sum --check
  stamp=$(date +%Y%m%d-%H%M%S)
  stage="/mnt/Apps/AppsData/VaultBridge-stage-$stamp"
  rollback="/mnt/Apps/AppsData/ObsidianChatGPT.rollback-$stamp"
  mkdir -p "$stage"
  unzip "$bundle" -d "$stage"
  test -f "$stage/Dockerfile"
  test -f "$stage/compose.truenas.yml"
  test -f "$stage/truenas-install.yml"
  test -f /mnt/Apps/AppsData/ObsidianChatGPT/.env
  mv /mnt/Apps/AppsData/ObsidianChatGPT "$rollback"
  mv "$stage" /mnt/Apps/AppsData/ObsidianChatGPT
  cp -p "$rollback/.env" /mnt/Apps/AppsData/ObsidianChatGPT/.env
)
```

This leaves the previous source as a timestamped rollback copy and explicitly restores `.env`.
`/mnt/Apps/AppsData/ObsidianVault` and `/mnt/Apps/AppsData/ObsidianChatGPTData` are external and are
not part of the extraction target. Rebuild the managed image and start the app using the update
workflow above only after the staging block succeeds. Remove a rollback source copy only after the
new deployment is accepted and its contents have been checked.

For a fresh no-Git installation, set `bundle` and `expected_sha256` as above, then verify and
extract into the empty compatibility source directory before creating `.env`.

```bash
printf '%s  %s\n' "$expected_sha256" "$bundle" | sha256sum --check &&
  unzip "$bundle" -d /mnt/Apps/AppsData/ObsidianChatGPT
```

## Shell-managed Compose alternative

Use this only when the deployment was intentionally created and is managed entirely from the
TrueNAS shell. Do not run it alongside the TrueNAS-managed Custom App.

Fresh deploy or source/image update:

```bash
cd /mnt/Apps/AppsData/ObsidianChatGPT
docker compose -f compose.truenas.yml up -d --build obsidian-api
docker compose -f compose.truenas.yml ps
docker logs --tail 100 obsidian-chatgpt
```

Lifecycle commands for this shell-managed mode are:

```bash
docker compose -f compose.truenas.yml stop obsidian-api
docker compose -f compose.truenas.yml start obsidian-api
docker compose -f compose.truenas.yml restart obsidian-api
```

After an update, verify liveness and readiness exactly as in the primary workflow. Do not mix these
commands into the TrueNAS-managed app sequence.

## Offline semantic-index maintenance

VaultBridge has no cross-process semantic-index lock. Stop the API service before `status`, `index`,
`reindex`, `index check`, or `index rebuild`, and do not use `docker exec` against the running API
container.

For a TrueNAS-managed app, stop it in the Apps UI and confirm that the serving container is absent:

```bash
docker ps --filter name=obsidian-chatgpt --format '{{.Names}}'
```

Then run an isolated maintenance container. `--build` ensures the command uses the current source;
Compose supplies the same `.env`, `/vault`, `/data`, and semantic settings as the API service:

```bash
cd /mnt/Apps/AppsData/ObsidianChatGPT
docker compose -f compose.truenas.yml run --rm --no-deps --build \
  obsidian-api python -m app.cli index check
check_status=$?
printf 'index check exit: %s\n' "$check_status"
```

To bring a compatible derived index up to date without resetting it:

```bash
docker compose -f compose.truenas.yml run --rm --no-deps --build \
  obsidian-api python -m app.cli index
```

Review the check result before choosing a clean rebuild. If the issue is a corrupt/incompatible
derived index and the vault and permissions are healthy:

```bash
docker compose -f compose.truenas.yml run --rm --no-deps --build \
  obsidian-api python -m app.cli reindex
rebuild_status=$?
printf 'reindex exit: %s\n' "$rebuild_status"
```

`index` updates a compatible derived index without resetting it. `reindex` is equivalent to the
still-supported `index rebuild` command and performs a clean derived-data rebuild. Both use the
production synchronization path and leave Markdown unchanged.

Exit codes are stable:

| Code | Meaning |
|---|---|
| `0` | check is healthy or rebuild succeeded |
| `1` | integrity/readiness or operational rebuild problem |
| `2` | CLI, configuration, or programming failure |

Start the app again from the TrueNAS UI and verify liveness/readiness. For shell-managed Compose,
stop/start `obsidian-api` with the shell lifecycle commands instead.

`index check` is a stopped-service persisted view and does not load the model or modify semantic
storage. It refuses inspection when SQLite WAL/SHM sidecars indicate the storage is not safely
isolated. `/health` and `/health/ready` remain authoritative for the running process.

`index rebuild` explicitly clears and regenerates only derived embeddings/chunks through the
production full-sync path. It can download the model when `/data` has no cache, and it never changes
Markdown.

## Recovery decision flow

```text
/health/ready returns 503
  -> inspect /health and logs
  -> first model download/index still active? wait and monitor
  -> vault/mount/568:568 access problem? fix access, then restart
  -> /data access/free-space/network problem? fix it, then restart
  -> persisted semantic-index problem? stop the service, then run index check
  -> check confirms corrupt/incompatible derived state? optionally run index rebuild
  -> start the service and verify live, ready, and authenticated list
```

Do not treat every readiness failure as corruption, do not delete SQLite manually, and do not run
maintenance concurrently with the API.

## Restart, image rebuild, and index rebuild

These operations solve different problems:

| Operation | What changes | Use when |
|---|---|---|
| app restart | restarts the same code/image | retry startup after correcting external access/network issues |
| Docker image rebuild | packages new source and dependencies | source, requirements, or Dockerfile changed |
| semantic index rebuild | regenerates derived embeddings/chunks from Markdown | offline inspection justifies explicit semantic recovery |

A restart does not package new source. An image rebuild does not inherently erase `/data`. An index
rebuild does not update application code and does not modify `/vault` Markdown.

## Conservative rollback

There is no automatic VaultBridge rollback subsystem. For a source/image deployment failure:

1. Keep the TrueNAS-managed app stopped.
2. Leave `/mnt/Apps/AppsData/ObsidianVault` untouched.
3. Restore or point the compatibility source path back to the previous verified source and its
   preserved `.env`/deployment YAML.
4. Rebuild the managed image tag from that source.
5. Start the app through TrueNAS and verify health and the authenticated list request.

`/data` is derived. A rollback to code with a different semantic signature may trigger the normal
compatibility rebuild or require an explicit stopped-service rebuild after inspection. Do not promise
or assume an automatic application rollback.

## Networking, security, and ChatGPT compatibility

TrueNAS Compose publishes `8765:8000` without a loopback-only host address. VaultBridge is therefore
reachable according to the TrueNAS host interfaces, routing, and firewall configuration. Use
`127.0.0.1` only from the TrueNAS host; use `TRUENAS_IP` for LAN examples.

The API key authenticates protected routes but does not provide TLS. VaultBridge does not terminate
HTTPS. For remote or public access, put an HTTPS reverse proxy in front of it or use a VPN/private
network. This runbook does not add proxy configuration.

- protect `.env` and use a long random API key;
- never expose or share the `/vault` dataset as an API substitute;
- treat `/data` as derived state, not an authoritative backup;
- do not expose resolved secrets through logs, environment dumps, or Compose output;
- treat the built-in limiter as process-local loop/abuse protection, not a distributed or
  trusted-proxy-aware edge limiter.

Existing ChatGPT Actions continue to work through the unversioned compatibility routes and stable
operation IDs. New integrations should prefer `/api/v1`. HTTPS and public/private connectivity are
deployment concerns outside VaultBridge; this guide does not redesign the Action schema.

## Operational quick reference

Primary TrueNAS-managed Custom App:

| Task | Action |
|---|---|
| logs | Apps UI **View Logs**, or `docker logs --tail 100 obsidian-chatgpt` |
| liveness | `curl -fsS http://127.0.0.1:8765/health/live` |
| readiness | `curl -i http://127.0.0.1:8765/health/ready` |
| diagnostics | `curl -fsS http://127.0.0.1:8765/health` |
| stop/start/restart | use the Apps UI; restart means Stop, then Start |
| image rebuild | stop in UI, `docker build --tag "$app_image" .`, start in UI |
| index check | stop in UI, run the isolated `docker compose ... index check`, start in UI |
| index rebuild | stop in UI, rebuild only after diagnosis, start in UI |
| source update | backup, stop, update Git/bundle source, rebuild managed image, start, verify |

Shell-managed Compose only:

| Task | Command |
|---|---|
| stop | `docker compose -f compose.truenas.yml stop obsidian-api` |
| start | `docker compose -f compose.truenas.yml start obsidian-api` |
| restart | `docker compose -f compose.truenas.yml restart obsidian-api` |
| rebuild image/start | `docker compose -f compose.truenas.yml up -d --build obsidian-api` |

Always run commands from `/mnt/Apps/AppsData/ObsidianChatGPT`. Never start the shell-managed stack
when the TrueNAS-managed Custom App exists.
