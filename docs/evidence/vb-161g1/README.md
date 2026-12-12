# VB-161G1 local qualification, 2026-12-12

Base HEAD 5cec2ed2d4bf1aaa470712c698de61d499fac587 plus the uncommitted packet delta.
[Release notes and open gates](../../V200_RC1.md). No publication, remote CI run or appliance test.

## Fixtures and identity

All hashes below use SHA-256. Build input hashes cover the app tree (without Python
caches), Dockerfile, requirements.txt and .dockerignore. Map slash paths to lowercase
raw-byte hashes, serialize sorted compact JSON in UTF-8 and hash again. All 99 candidate
and 103 development app files were read back from Linux/amd64 containers and matched.
Both local builds used python:3.12-slim at 5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016.

- Published v1.6.0, GitHub release published 2026-12-07T15:14:02Z, neither draft nor
  prerelease. Peeled tag and OCI revision 932b762898a76721b5f2b50dd510544827165405.
  Live Buildx manifest and cached RepoDigest agreed on
  `ghcr.io/mrtrollex/vaultbridge@sha256:f1f94e9e0d51b2225a88045b742695635527fc4ed062d7d5ead82ccf09f7d497`.
  Verified OCI source https://github.com/mrtrollex/VaultBridge and version v1.6.0.
- Development fixture built from git archive of ADR 0013 commit
  82776688ac6bb015ae1eac6813573711cb59019f, same four build inputs.
  Input dccee333d177274a6708fd2a118f33e5353b3fa0660c101778753e00ce4b4c13.
  Local image sha256:5bb024dff680fc850499801b64821c28e849e4e6973e16c3ebbb7b2cb51f9020.
- Candidate input f67ef4e61d18fb77749f12d4c0d7469a736a76b9768db5294596e643b4c2c71b.
  Docker build from checkout, inspected local image
  sha256:c1c4a0d8075994ea3cd8c268e3a5d452cfb230a524b1a16535273464f838969d.
  Platform manifest f57366e80f6e4e61585424aff9888ab296fb8e970f4ac9beb5131171e73ed94a.
  OCI source as above, version v2.0.0-rc.1. No revision label on uncommitted input.
  Neither local identity is a registry publication digest.

## Stopped upgrade and rollback

Disposable Docker volumes at /vault, /data, /state, /continuity, /operator and /backup.
Application UID/GID 568. Separate runs for each historical fixture, no network for app
probes. Both used implicit default, explicit SEMANTIC_DATA_PATH=/data, current and previous
random keys, watcher and MCP HTTP/writes false, Quick Capture true. The first seed omitted
the data override and found no database at /data. That run was discarded.

1. Run each historical app.main.app with TestClient and the deterministic two-dimensional
   backend from tests/vb161b_startup_measurement.py in place of FastEmbedder. Use the same
   backend through rollback. This measures embedding calls without model inference.
   Source.md and Edit.md contained respectively "# Original" and "# Before", each with LF.
   Both keys read Source.md. Anonymous listing returned 401. Ready with two notes, two embeddings.
2. Exit the process. Preserve the 32768-byte database, 32768-byte SHM and zero-byte WAL.
   Original database hashes in release/development order were
   b9aecd8fbde80cd8a34672cd5ec53eb38484afb94de1e9ea5a528718f21b5ea1 and
   a683c9c1eee2bf4d1a59b2a3a4a01e99af03d8a0325b510a5a35d81603ea7f75.
   Direct startup with residual sidecars returned 503. On fresh rehearsals open a separate
   copy of each full set, require SQLite integrity_check ok, close and require no sidecars.
   Move the originals aside and stage the standalone copy before candidate startup.
3. Issue upgrade proof for the corresponding baseline, claim and log in. Import the preview
   with its mounts and token, activate and reopen in a new container. Both previews retained
   the flags above and automatic indexing. Both candidates ready with two notes, zero embedding
   calls. Repeat both key reads and anonymous denial. Authenticated capture of "After" with
   content "New" succeeded. Simulate an external Markdown edit to Edit.md ("# Updated" with LF).
4. With writers stopped, require exact Source.md bytes and hash all three Markdown files.
   Preserve the candidate database set. Restore the original set and verify main DB bytes.
   Reopen each prior image with the same environment and mounts. Ready with three indexed
   notes, two changed/new embeddings, both keys accepted and all three hashes unchanged.
5. The separate test_implicit_warm_index_reuse_preservation_rebuild_and_rollback case changes
   chunk size to 400, checks 503 and unchanged DB bytes, denies in-place rebuild, uses the
   existing implicit CLI rebuild owner on an empty confirmed destination and restores the
   original binding. No explicit-space CLI rebuild or real-model compatibility claim.

## Storage and authority

- Complete /vault and /data linux-filesystem receipts matched on initial observation,
  Docker restart and recreation for both volume pairs. Hashes of stripped CLI output
  8a2d5e64e3a71cbaed0870daadb4dc363957e79cf31824fc7a8173c1e493c11c and
  31997cce4919bc8b52a27640302053fc1f7984a468c5925760a3ee2be409dcb2.
  A separate /proc linux-mount control changed across restart and recreation. Verification
  rejected stale evidence and /tmp as a mounted root. A first malformed control also
  requested an absent /vault and was corrected. Runtime tests cover replacement directories,
  lost mounts and placeholders. Host dataset checks remain essential.
- Fresh writable and Docker read-only vaults, one Source.md ("# Original", no LF), same
  explicit flags. Each claimed, imported, activated and reopened. Administrator read 200,
  capture 200 with two files or 403 with only the original, respectively.
- Explicit version 1 from published image, default Project at /vault with /data, read allow,
  write deny, indexing disabled, markdown_link dialect and read_note/relationships capabilities.
  Imported and activated on a read-only mount. Actual image CMD (Uvicorn) served initial,
  restarted and recreated containers with identical receipts. Both keys read Source.md
  each time. Initial probe expected indexed readiness and generic 403. The disabled-index
  contract requires live 200 and ready 503. Listing returned 409 capability_unavailable
  on the prior image and at all three candidate checks. No application changes.
- Workspace and account suites cover inherited loopback transport rules, exact new rules,
  denied batch/capture/edit expansion, new-workspace denial, matching backup recovery,
  saved and live session revocation, missing/unreadable continuity and obsolete seals.
- Only stable matching identities are practical for unattended persistence. Docker volumes
  do not prove host bind, ZFS or appliance behavior. Mount-bound managed deployments
  cannot rely on reboot recovery. This blocks recommending those installations.

## Proxy and browser

A disposable WSL TLS reverse proxy forwarded to loopback Uvicorn with only 127.0.0.1
trusted. It stripped forwarded input, set HTTPS and a synthetic client address, and
preserved Host. The 13 Chromium E2E cases passed using the existing disposable certificate
exception, including /proxy navigation, account transitions, protected reads, capture and
unpacked Web Clipper. [Desktop 1360x900](reader.png) and [mobile 320x740](mobile-reader.png)
show synthetic content. The mobile exposure is a resized browser viewport.

A separate HTTPX probe trusted the exact disposable certificate. Invalid proof 403,
claim 200, repeat 409. Session-backed spaces without CSRF 401, with CSRF 200.
Cookie alone on machine listing 401. Replayed sessions after logout and forced expiry
(stored expiry set to zero) each returned 401. Authenticated MCP bad Host 421 and bad
Origin 403. The native trusted-transport test separately denies untrusted scheme spoofing.
No public proxy, browser trust-store deployment or physical device was qualified.

## Workflow and local checks

Reviewed publish-ghcr.yml and ran release contract tests. Executed its Bash validation
with synthetic GitHub responses for v2.0.0-rc.1. True/true passed, false/false and
true/false failed as required. Release event SHA or dispatch SHA must equal the peeled tag.
Publish checks out and rechecks the verified SHA. Owner approval of that SHA stays external.
Ruff, four-worker pytest, Chromium, compile and Compose precede push. Metadata requests
only full SemVer with latest=false. Stable aliases require a non-prerelease. OCI labels use
repository URL, verified SHA and release tag. The build digest feeds manifest inspection.
Actual metadata action output and registry readback remain G2 checks.

[Focused runs](runs.json) record command, platform and raw input fingerprints using
the same hash algorithm. Windows ran in place on NTFS before documentation edits,
367 passed and four symlink privilege skips. The 48 release tests passed again after
the documentation changes. First Linux copy omitted documentation (seven failures),
second omitted truenas-install.yml (one link failure). Complete git-visible copy on
native WSL storage passed 369 with two PowerShell skips covered on Windows.
No failing assertions were removed. The 794-file hash includes both screenshots and
the temporary README containing "Evidence pending" plus CRLF, before runs.json and
manifest.json existed. Managed validation and the review packet bind final evidence.

## First managed attempt

WSL uses a separate Docker daemon from Docker Desktop. Managed build exited 255
with SIGBUS in the Go runtime. The subsequent smoke results against stale WSL
agent-check (1.6.0) are excluded. Prior delta
7f4ae1d5d624341b840df288b7f2086eedf36ac45163875a4f29f90f15118658,
raw tracked f1a0f4ad53ab88cfd91fbfbfcb98a22bbe57af87818fd09424f1836f546e29dd.
The original report remains local in .agent/g1-failed-validation.json.
A standalone rebuild in WSL reported 2.0.0-rc.1. Only this record and its
manifest changed before repeating managed validation, including correcting
the line-wrapped base digest above. The packet owns the final result.
