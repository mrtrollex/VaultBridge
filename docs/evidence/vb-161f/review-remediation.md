# VB-161F independent review dispositions

Use remediation.json for the repair snapshot, commands and direct results. Its focused
input digest uses the same algorithm as README.md, with the input list in remediation.json.
The older qualification.json remains attached to its original source. Rehashing the retained
438-file Linux copy reproduced its digest. Comparing those inputs showed changes only to
the Community package and the two affected test modules. The app, Dockerfile, Compose
files and dependencies are byte-identical. The original image checks still apply to that
image. The repair adds one parameterized test definition (1821 total).

## HIGH - Compose storage confirmation

On the Ubuntu WSL native Docker daemon, the original one-off confirmation matched on
ext4 and failed on a 9p bind. Both containers used identical source paths. See
[the serving procedure](../../VB161F_DEPLOYMENT.md#confirm-the-actual-storage).
The disposable path is restricted to verified Linux filesystem identities. A mount-bound
receipt can be established and used within one live container. It cannot provide durable
managed continuity when that mount is lost.

The local probe used the retained image ID with the repository Compose file, isolated
project and container names, no published ports and synthetic paths. It set a non-root
UID/GID, read-only vault, separate ext4 data, state, continuity and read-only operator
mounts. The version-1 default workspace allowed reads with indexing disabled. For each
source type the probe performed these steps.

1. Record both mounted paths with the documented disposable command. Compare with
   the same command executed in the actual serving holder. Assert that the production
   registry rejects the mount-bound disposable receipt.
2. Use the matching file for ext4. For 9p install the verified serving observation in
   the operator directory. Assert the production storage checks admit the workspace.
   Initialize synthetic upgrade state and start the image Uvicorn entry point via
   docker exec in the holder. Verify liveness without Set-Cookie and authenticated
   GET /notes/list returning 200 with the expected fixture. Requests ran inside the
   container. No production proxy or semantic readiness claim is made.
3. Restart the Docker container. Compare the entire observation and check the old
   receipt with SpaceRegistry.from_settings using verify_storage=True. The ext4
   identity matched. The 9p identity changed and the old receipt was rejected.
4. Stop the holder. Substitute an empty directory at the original synthetic host path
   and check that a new container rejects it under the previous receipt in both cases.

## MEDIUM - Community watcher

The original basic render produced explicit false in a fresh managed preview. The form
now defaults to true. A pre-default saved-values migration retains true and false and
restores false for missing or null historical values. Local tests run the migration on
upstream fixtures, render with the upstream library and check the administrator preview
and saved import for new installs, explicit disables and upgrades. The read-only fixture
keeps its restriction. Image and package versions remain unchanged. The migration range
is preparation for the next local candidate only. No installed appliance was tested.

## MEDIUM - Quick Capture replay

A controlled clock reproduced 200, 200, 409 for the same payload at seconds zero, zero
and one. The browser test fixes the timestamp at the adapter and checks exact original
bytes after successful replay, a title conflict and a timestamp-only conflict. It also
checks malformed input and a single remaining Markdown file. Production capture and
uncertain-save handling are unchanged.
