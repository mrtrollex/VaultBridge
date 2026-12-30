# Web Dashboard

<a id="administrator-application-v200"></a>

## Administrator application

With a configured canonical `ACCOUNT_HTTPS_ORIGIN`, open `/ui/` over that HTTPS origin, including
the deployment's proxy prefix. Use the local administrator setup or login. The private library
operations under `/ui/account/api/` require the live administrator cookie and session-bound CSRF
header. REST and MCP HTTP still require independent machine authorization. The account and
configuration forms remain available under `/ui/account/` for administration and recovery.

Home shows the latest modified files and the Inbox/Captures folder. A single readable workspace
is selected automatically. With several, choose the workspace for navigation, select the desired
search scope and confirm the capture destination separately. Search supports literal and semantic
matching, minimum semantic score and bounded Query. In Query the search box supplies literal text.
Optional JSON accepts `semantic_text`, `tags`, `metadata`, `paths` and `relationships` using the existing
Knowledge Query fields. Coverage identifies incomplete searches.

Open **Settings** or **Integrations** directly from the sidebar or the mobile menu. The same
menu lets you return to the library and switch themes. In **Settings**, expand **Account**
to sign out or manage your password. Expand **Advanced** for live service and index status.
If search availability is unknown, the status check could not verify it.
Integrations provides the REST base URL, MCP HTTP endpoint and Web
Clipper Dashboard URL including the proxy prefix. Copy the URL manually if the browser blocks
clipboard access. Verify connectivity from the client. See [managed settings](VB161D_MANAGED_SETTINGS.md)
for permissions and activation.

Press **/** to search or **C** for Quick Capture outside form fields. Escape closes a dialog.
For Web Clipper, open `/ui/#quick-capture` and paste the copied clip in the clip field. Capture
requires the feature to be enabled and the chosen workspace to allow capture and writes.
Home hides the shortcut when the feature is off or the selected workspace policy prevents capture.
No recurring unlock is needed. If a save is unconfirmed, check the reported capture ID in
`Inbox/Captures` before reconciling. Promotion remains a CLI operation. Switching away from
the tab clears protected views and unsaved drafts. Only the theme preference is stored locally.

The reader formats a bounded Markdown subset. Raw Markdown remains available, embedded resources
stay inert, and unresolved links remain text. Relative Markdown links stay within the same
workspace. External HTTP(S) links open only on explicit navigation.
