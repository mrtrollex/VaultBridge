# Managed workspaces and features

Open **Settings** or **Integrations** from the Dashboard or administrator account at the configured HTTPS address.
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
3. Check the imported settings and select **Apply on next restart**. When the restart prompt
   appears, restart VaultBridge using the host or container controls. Reload Settings and check
   the values. The prompt disappears once the changes take effect. For a guided upgrade,
   reopen the wizard and verify **Upgrade complete**, workspace access and existing clients.
   Older release guides use the button labels from their respective images.

If the import conflicts with another change or its result is uncertain, load the latest settings
and review them. This check neither repeats the import nor schedules changes. If the import
preview remains, verify the paths and confirm the mount allowlist again before retrying.

## Everyday changes

With a running, imported workspace and no pending changes, use **Save changes** to apply display
names and the Dashboard **Quick Capture** switch immediately. The next Dashboard or Integrations
load reflects the new values. The switch leaves workspace write permissions and machine access
unchanged. A request to capture from an old tab still checks the current switch on the server.

Other edits, including file watching and automatic indexing, take effect on restart. If you combine
these with a name or Quick Capture change, the entire edit waits for the same restart. **Undo**
cancels unsaved edits. You can save several times before restarting once. The editor shows the
saved values when you return.

If changes were already waiting for approval, or you change access rules or workspace bindings,
check all pending changes and select **Apply on next restart** separately. This also applies when
enabling a semantic index restores REST semantic search or the MCP `related_notes` tool, including
through a machine key already scheduled for activation. Settings identifies the workspace and
the access that would become available.

If the Dashboard cannot check the result of a change, editing pauses. **Check again** reads the latest state
without repeating the request. Copy any conflicting edits before loading the latest settings.
A failed restore or access decision can leave earlier changes scheduled. The Dashboard never
restarts the service.

If startup rejects the changes, the current settings stay in effect. Correct the problem before
retrying or use **Advanced → Discard pending changes**. To recover settings, choose
**Advanced → Restore settings**, check the values and apply them on restart. Recovery keeps retired
identities retired and limits machine grants to current authority. A provisioned key stays with
the installation.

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
workspace. Find paths, capabilities, attachment and detachment under **Advanced** in Settings.

Display names and policy edits preserve the workspace ID. Settings lists added and removed IDs.
Successful activation permanently retires each removed ID and leaves Markdown on disk.
A different vault needs a new ID and separate machine authorization.
Unqualified machine requests continue to target the original default ID.

## Machine access

Integrations preserves operator-supplied current and previous keys. On fresh installations without
operator-supplied keys, save the import, then open **Generate a machine key** in Integrations.
Enter your administrator password and copy the key before leaving the page or making other changes.
Only its verifier is saved. If the key never appears or you lose it before activation, choose
**Replace key** and enter your password again. If you return to an unscheduled key you already
copied, choose **I saved the key** in Integrations.
Select **Apply on next restart** and restart before using the key over REST or MCP HTTP. Administrator cookies authorize
the private configuration and account routes. MCP stdio retains its local trust boundary.

An upgrade keeps the effective Host and Origin rules of an already enabled MCP HTTP transport
using externally managed credentials. Fresh enablement, re-enablement after an active disable,
and changes to the allowlists require exact Host and Origin entries under **Advanced**. Keep the proxy,
forwarded-header trust and host mounts under operator control.

Upgrades carry a workspace-specific REST and MCP ceiling derived from the previous effective settings
and tool inventory. Under **Advanced → Review inherited access**, you can explicitly retain access
or dismiss the review. Both choices keep existing grants. Opening Integrations records no decision.
To expand access, open **Advanced**, select the workspace and operation grants, verify the administrator
password and approve the selection. Select **Apply on next restart** and restart to apply the expanded access.

MCP section updates require both write access for `update_note_section` and the `read_note`
capability in the same workspace. Each grant belongs to the confirmed vault and semantic storage
binding. Removing a workspace from saved settings clears its grants, including for a workspace
that was never active.

## State recovery

Keep `APP_STATE_PATH` and `APP_STATE_GUARD_PATH` mounted and configured across container replacements.
Back up the stopped application database after activation and after other configuration decisions.
Keep the independent continuity record outside SQLite rollback snapshots. A restored database must
match the latest configuration seal for local account recovery to succeed. Restoring a pre-import
or superseded configuration database leaves protected operations closed. If the continuity record
is missing or unreadable, keep the service stopped and preserve the available state files. Locate
the trusted continuity record and its matching database backup before retrying password recovery.
