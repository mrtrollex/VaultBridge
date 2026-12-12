# Managed workspaces and features

Open **Settings** or **Integrations** from the administrator account at the configured HTTPS address.
Use the same [local account setup](VB161C_ACCOUNT.md) and operator-confirmed
[storage identity file](VB161B_STORAGE.md) for all service entry points.

## Import and activate

1. Keep the existing deployment and storage paths in place. Configure the two persistent app-state
   directories and the HTTPS origin. For a new store, use `python -m app.account_admin initialize fresh`
   or `initialize upgrade`. For an upgrade from the VB-161B/VB-161C development baseline, pass
   `--previous development`. The upgrade command defaults to the v1.6.0 release inventory.
2. In Settings, review the resolved workspaces, effective feature values, allowed mounts and machine
   access. Compare the paths against the host mount configuration. Confirm the allowlist and save
   the import. Existing deployments import the effective process environment, including values
   rendered by Compose or the catalog. An absent value uses the historical default on upgrades.
   A supplied false value takes precedence over the fresh-install default.
3. Review the saved revision. Select **Activate at next restart**, then stop and start the service
   through the existing host or container controls. Check the revision shown as active. A rejected
   candidate remains saved with its validation error, and the previous active configuration remains
   authoritative. Use **Discard saved revision** to return to the active settings or repeat an
   initial import with corrected input.
4. To recover the previous configuration, load it into saved settings, review it and activate it
   through the same restart. Recovery carries forward retired identities and intersects older
   machine grants with current authority. A provisioned machine key stays with the installation.

Configuration changes retain Markdown and compatible semantic indexes in place. Restarting validates
the approved storage identities again. A missing workspace stays unavailable until its expected
storage is restored. An unavailable or detached default fails default readiness, and an unavailable
secondary workspace leaves healthy workspaces serving.

## Workspace mounts and features

Provide approved vault and semantic directories through the existing operator-owned storage identity
file. Confirm each candidate path on the host before exposing it for attachment. The UI lists
verified paths as attachment candidates. It maintains existing paths for imported workspaces.
A read-only vault can use separate writable semantic storage. Automatic indexing and file watching
require eligible semantic storage. The indexing policy and supported capabilities belong to each
workspace.

Display names and policy edits preserve the workspace ID. Detachment retires the ID, removes machine
grants and leaves Markdown on disk. A different vault needs a new ID and separate machine authorization.
Unqualified machine requests continue to target the original default ID.

## Machine access

Integrations preserves operator-supplied current and previous keys. On fresh installations without
operator-supplied keys, the administrator can generate a key and copy it when it appears.
Only its verifier is saved. Reissuing the key before activation replaces the saved verifier.
Activate the revision to use the key over REST or MCP HTTP. Administrator cookies authorize
the private configuration and account routes. MCP stdio retains its local trust boundary.

An upgrade keeps the effective Host and Origin rules of an already enabled MCP HTTP transport
using externally managed credentials. Fresh enablement, re-enablement after an active disable,
and changes to the allowlists require exact Host and Origin entries. Keep the proxy,
forwarded-header trust and host mounts under operator control.

Upgrades carry a workspace-specific REST and MCP ceiling derived from the previous effective settings
and tool inventory. Retaining access, dismissing the review or enabling a feature leaves that ceiling
in place. To expand it, select the listed workspace and operation grants, verify the administrator
password and save the recorded decision. Restart to activate the expanded access.
Each grant belongs to the confirmed vault and semantic storage binding. Removing a workspace
from saved settings clears its grants, including for a workspace that was never active.

## State recovery

Keep `APP_STATE_PATH` and `APP_STATE_GUARD_PATH` mounted and configured across container replacements.
Back up the stopped application database after activation and after other configuration decisions.
Keep the independent continuity record outside SQLite rollback snapshots. A restored database must
match the latest configuration seal for local account recovery to succeed. Restoring a pre-import
or superseded configuration database leaves protected operations closed. If the continuity record
is missing or unreadable, keep the service stopped and preserve the available state files. Locate
the trusted continuity record and its matching database backup before retrying password recovery.
