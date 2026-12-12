# VB-161D review remediation

| Finding | Disposition | Regression coverage |
| --- | --- | --- |
| HIGH. A draft replacement could inherit grants from the reused workspace ID. | Grants record the confirmed vault and semantic storage binding. A successful save prunes grants for removed or changed bindings. Runtime REST and MCP authorization requires the binding to match, and previous revision recovery intersects grants only for the same binding. | Approve a draft, save a rename and policy change, remove the draft, attach a different vault under its ID, activate and restart. Check REST workspace discovery and reads, plus MCP tool discovery and calls. |
| HIGH. Password recovery could reopen legacy authority from a pre-import backup. | Recovery can rotate the account epoch and revoke sessions after validating the external continuity record and its configuration seal. Missing, unreadable, malformed, or mismatched continuity keeps the store closed. The local command directs the operator to recover the trusted record and matching database. | Restore a pre-import database after activation and test missing and unreadable guards. Restore a matching managed backup and recover the account while preserving active settings. |
| HIGH. Managed activation disabled working historical MCP HTTP wildcard configurations. | Import records whether an enabled external-key transport can retain its original rules. Rule changes require exact entries. Disabling the transport clears the inherited approval so a future enablement requires exact rules. | Call MCP HTTP with historical loopback Host and Origin values before import and after activation. Reject an unapproved wildcard change and verify that re-enablement with wildcard settings stays closed. |
| MEDIUM. State lookup rejected valid custom bindings because it checked synthetic defaults. | The initial lookup checks the physical state directories and cache boundary. Once continuity is established, it checks overlap against validated legacy or managed binding paths before completing the lookup or updating state metadata. | Start with custom vault and index paths, place app state under the synthetic default, import, activate, and restart with stale legacy settings. |

The [initial qualification](qualification.json) retains its original source attribution, including
the Compose, catalog and read-only mount probes. The
[remediation qualification](remediation-qualification.json) records the affected runs against
the corrected source on Windows and native WSL.

The earlier Windows Chromium loopback-proxy failure, its isolated successful rerun, and the
successful full managed rerun remain recorded under the checkout's ignored `.agent` directory.
